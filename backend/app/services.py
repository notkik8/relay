"""Общие действия с тегами и файлами."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.images import delete_image
from app.models import Collection, Item, Tag


def get_tags(db: Session, names: list[str]) -> list[Tag]:
    """Возвращает теги по именам, недостающие создаёт."""
    if not names:
        return []
    db.execute(insert(Tag).values([{"name": n} for n in names]).on_conflict_do_nothing())
    return list(db.scalars(select(Tag).where(Tag.name.in_(names))))


def delete_unused_images(db: Session, urls: list[str | None]) -> None:
    """Удаляет файлы, на которые больше не ссылается ни одна запись. Вызывать после commit."""
    for url in set(urls):
        if not url or not url.startswith("/media/"):
            continue
        used = db.scalar(select(Item.id).where(Item.cover_url == url).limit(1)) or db.scalar(
            select(Collection.id).where(Collection.cover == url).limit(1)
        )
        if not used:
            delete_image(url)
