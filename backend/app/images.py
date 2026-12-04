"""Проверка и сохранение загруженных изображений."""

from io import BytesIO
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps

from app.config import settings

MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 40_000_000  # защита от «бомб» с огромным разрешением
FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


def save_image(file: UploadFile) -> str:
    """Сохраняет картинку и возвращает её адрес вида /media/<имя>."""
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Файл больше 10 МБ")
    try:
        image = Image.open(BytesIO(data))
        image_format = image.format
        if image_format not in FORMATS or image.width * image.height > MAX_PIXELS:
            raise ValueError
        # Картинка пересохраняется заново: посторонние данные и EXIF отбрасываются.
        image = ImageOps.exif_transpose(image)
        if image_format == "JPEG":
            image = image.convert("RGB")
        name = f"{uuid4().hex}.{FORMATS[image_format]}"
        folder = Path(settings.media_dir)
        folder.mkdir(parents=True, exist_ok=True)
        image.save(folder / name, image_format)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(422, "Нужно изображение JPEG, PNG или WebP") from None
    return f"/media/{name}"


def delete_image(url: str | None) -> None:
    if url and url.startswith("/media/"):
        (Path(settings.media_dir) / Path(url).name).unlink(missing_ok=True)
