"""Форматы запросов и ответов API (с проверкой входных данных)."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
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
    likes_count: int
    liked: bool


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
    likes_count: int
    comments_count: int


class CollectionPageOut(CollectionOut):
    items: list[ItemOut]
    can_edit: bool
    is_owner: bool
    liked: bool


class UserPageOut(ProfileOut):
    followers_count: int
    following_count: int
    is_following: bool


class LikeOut(BaseModel):
    liked: bool
    likes_count: int


class CommentIn(BaseModel):
    text: Annotated[str, Field(max_length=1000), AfterValidator(required_text)]


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    created_at: datetime
    author: ProfileOut
    is_hidden: bool  # скрытые комментарии получает только администратор


class UsernameIn(BaseModel):
    username: str = Field(min_length=1, max_length=30)


class NotificationOut(BaseModel):
    id: int
    type: Literal["follow", "like", "comment", "invite"]
    actor: ProfileOut
    collection_slug: str | None
    collection_title: str | None
    is_read: bool
    created_at: datetime


class ReportIn(BaseModel):
    """Жалоба на подборку или на комментарий (ровно на что-то одно)."""

    collection: str | None = None
    comment_id: int | None = None
    reason: Annotated[str, Field(max_length=500), AfterValidator(required_text)]

    @model_validator(mode="after")
    def one_target(self):
        if (self.collection is None) == (self.comment_id is None):
            raise ValueError("Укажите подборку или комментарий")
        return self


class TagOut(BaseModel):
    name: str
    collections_count: int


class SearchOut(BaseModel):
    collections: list[CollectionOut]
    users: list[ProfileOut]
    tags: list[TagOut]


class ReasonIn(BaseModel):
    reason: Annotated[str, Field(max_length=500), AfterValidator(required_text)]


class AdminUserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    display_name: str
    role: str
    is_blocked: bool
    created_at: datetime


class AdminUserPageOut(AdminUserOut):
    bio: str
    block_reason: str | None
    followers_count: int
    comments_count: int
    reports_count: int
    collections: list[CollectionOut]


class ReportStatusIn(BaseModel):
    status: Literal["resolved", "rejected"]


class AdminReportOut(BaseModel):
    id: int
    reason: str
    status: Literal["open", "resolved", "rejected"]
    created_at: datetime
    reporter: str
    collection_slug: str | None
    collection_title: str | None
    collection_hidden: bool
    comment_id: int | None
    comment_text: str | None
    comment_hidden: bool
    author: str | None  # чей контент


class LogOut(BaseModel):
    id: int
    admin: str | None
    action: str
    target: str
    reason: str
    created_at: datetime


class StatsOut(BaseModel):
    users: int
    blocked_users: int
    collections: int
    tracks: int
    movies: int
    images: int
    comments: int
    open_reports: int
