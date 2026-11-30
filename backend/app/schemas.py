"""Форматы запросов и ответов API (с проверкой входных данных)."""

from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    HttpUrl,
    field_validator,
)


class RegisterIn(BaseModel):
    email: EmailStr
    username: str = Field(pattern=r"^[a-zA-Z0-9_]{3,30}$")
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def not_reserved(cls, value: str) -> str:
        if value.lower() == "me":  # адрес /api/users/me занят
            raise ValueError("Это имя занято")
        return value


class LoginIn(BaseModel):
    login: str = Field(min_length=1, max_length=254)  # почта или имя пользователя
    password: str = Field(min_length=1, max_length=128)


class ProfileIn(BaseModel):
    display_name: str = Field(max_length=60)
    bio: str = Field(default="", max_length=500)

    @field_validator("display_name", "bio")
    @classmethod
    def strip(cls, value: str) -> str:
        return value.strip()

    @field_validator("display_name")
    @classmethod
    def not_empty(cls, value: str) -> str:
        if not value:
            raise ValueError("Имя не может быть пустым")
        return value


class ProfileOut(BaseModel):
    """Публичный профиль: без почты."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str
    bio: str
    avatar: str | None


class MeOut(ProfileOut):
    email: str
    role: str


class TokenOut(BaseModel):
    token: str
    user: MeOut


def normalize_tags(tags: list[str]) -> list[str]:
    """«#Осень », «осень» -> один тег «осень»."""
    names = dict.fromkeys(t.strip().lstrip("#").lower() for t in tags)
    names.pop("", None)
    if len(names) > 10 or any(len(n) > 30 for n in names):
        raise ValueError("Не больше 10 тегов по 30 символов")
    return list(names)


def required_text(value: str) -> str:
    if not value.strip():
        raise ValueError("Поле не может быть пустым")
    return value.strip()


Tags = Annotated[list[str], AfterValidator(normalize_tags)]
Title = Annotated[str, Field(max_length=100), AfterValidator(required_text)]
Visibility = Literal["public", "link", "private"]
ItemType = Literal["track", "movie", "image"]


class CollectionIn(BaseModel):
    title: Title
    description: str = Field(default="", max_length=1000)
    visibility: Visibility = "private"
    tags: Tags = []


class CatalogItemIn(BaseModel):
    type: Literal["track", "movie"]
    external_id: str = Field(pattern=r"^[0-9]{1,20}$")


class ImageLinkIn(BaseModel):
    type: Literal["image"]
    url: HttpUrl
    title: Title


class ItemPatch(BaseModel):
    note: str = Field(default="", max_length=1000)
    tags: Tags = []


class MoveIn(BaseModel):
    collection: str  # код подборки, куда переносим


class OrderIn(BaseModel):
    item_ids: list[int]


class CatalogResult(BaseModel):
    external_id: str
    title: str
    creator: str
    cover_url: str | None
    source_url: str | None


class ItemOut(BaseModel):
    id: int
    type: ItemType
    title: str
    creator: str
    cover_url: str | None
    source_url: str | None
    note: str
    tags: list[str]


class CollectionOut(BaseModel):
    slug: str
    title: str
    description: str
    cover: str | None
    visibility: Visibility
    is_hidden: bool
    tags: list[str]
    owner: ProfileOut
    items_count: int


class CollectionPageOut(CollectionOut):
    items: list[ItemOut]
    can_edit: bool
    is_owner: bool
