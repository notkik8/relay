"""Таблицы базы данных."""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    MetaData,
    String,
    Table,
    Text,
    func,
    select,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    column_property,
    mapped_column,
    relationship,
)


class Base(DeclarativeBase):
    # Единые имена ограничений, чтобы миграции могли на них ссылаться.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


def fk(target: str, **kwargs):
    """Внешний ключ: при удалении родителя запись удаляется вместе с ним."""
    return mapped_column(ForeignKey(target, ondelete="CASCADE"), **kwargs)


def created_column():
    return mapped_column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('user', 'admin')", name="role"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    username: Mapped[str] = mapped_column(String(30), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(60))
    bio: Mapped[str] = mapped_column(String(500), default="")
    avatar: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10), default="user")
    is_blocked: Mapped[bool] = mapped_column(default=False)
    block_reason: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = created_column()


collection_tags = Table(
    "collection_tags",
    Base.metadata,
    Column("collection_id", ForeignKey("collections.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)

item_tags = Table(
    "item_tags",
    Base.metadata,
    Column("item_id", ForeignKey("items.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(30), unique=True)


class Collection(Base):
    __tablename__ = "collections"
    __table_args__ = (
        CheckConstraint("visibility IN ('public', 'link', 'private')", name="visibility"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # Случайный код в адресе страницы, чтобы подборку «по ссылке» нельзя было подобрать.
    slug: Mapped[str] = mapped_column(String(16), unique=True)
    owner_id: Mapped[int] = fk("users.id", index=True)
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(String(1000), default="")
    cover: Mapped[str | None] = mapped_column(String(255))
    visibility: Mapped[str] = mapped_column(String(10), default="private")
    is_hidden: Mapped[bool] = mapped_column(default=False)  # скрыта модератором
    created_at: Mapped[datetime] = created_column()

    owner: Mapped[User] = relationship()
    tags: Mapped[list[Tag]] = relationship(secondary=collection_tags)
    items: Mapped[list["Item"]] = relationship(
        order_by="(Item.position, Item.id)", passive_deletes="all"
    )


class Item(Base):
    __tablename__ = "items"
    __table_args__ = (CheckConstraint("type IN ('track', 'movie', 'image')", name="type"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    collection_id: Mapped[int] = fk("collections.id", index=True)
    type: Mapped[str] = mapped_column(String(10))
    # Копия сведений из каталога: подборка открывается, даже если каталог недоступен.
    title: Mapped[str] = mapped_column(String(300))
    creator: Mapped[str] = mapped_column(String(300), default="")
    cover_url: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    external_id: Mapped[str | None] = mapped_column(String(50))
    note: Mapped[str] = mapped_column(String(1000), default="")
    position: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = created_column()

    tags: Mapped[list[Tag]] = relationship(secondary=item_tags)
    collection: Mapped[Collection] = relationship(viewonly=True)


class Follow(Base):
    __tablename__ = "follows"
    __table_args__ = (CheckConstraint("follower_id <> followed_id", name="not_self"),)

    follower_id: Mapped[int] = fk("users.id", primary_key=True)
    followed_id: Mapped[int] = fk("users.id", primary_key=True, index=True)


class CollectionLike(Base):
    __tablename__ = "collection_likes"

    user_id: Mapped[int] = fk("users.id", primary_key=True)
    collection_id: Mapped[int] = fk("collections.id", primary_key=True, index=True)


class ItemLike(Base):
    __tablename__ = "item_likes"

    user_id: Mapped[int] = fk("users.id", primary_key=True)
    item_id: Mapped[int] = fk("items.id", primary_key=True, index=True)


class Collaborator(Base):
    __tablename__ = "collaborators"

    collection_id: Mapped[int] = fk("collections.id", primary_key=True)
    user_id: Mapped[int] = fk("users.id", primary_key=True, index=True)


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    collection_id: Mapped[int] = fk("collections.id", index=True)
    author_id: Mapped[int] = fk("users.id")
    text: Mapped[str] = mapped_column(String(1000))
    is_hidden: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = created_column()

    author: Mapped[User] = relationship()


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint("type IN ('follow', 'like', 'comment', 'invite')", name="type"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id", index=True)  # кому
    actor_id: Mapped[int] = fk("users.id")  # от кого
    type: Mapped[str] = mapped_column(String(10))
    collection_id: Mapped[int | None] = fk("collections.id")
    is_read: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = created_column()


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (CheckConstraint("status IN ('open', 'resolved', 'rejected')", name="status"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    reporter_id: Mapped[int] = fk("users.id")
    # Жалоба остаётся в истории модерации и после удаления объекта.
    collection_id: Mapped[int | None] = mapped_column(
        ForeignKey("collections.id", ondelete="SET NULL")
    )
    comment_id: Mapped[int | None] = mapped_column(ForeignKey("comments.id", ondelete="SET NULL"))
    reason: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(10), default="open")
    created_at: Mapped[datetime] = created_column()


class ModerationAction(Base):
    """Журнал действий администратора: что сделано и по какой причине."""

    __tablename__ = "moderation_actions"

    id: Mapped[int] = mapped_column(primary_key=True)
    admin_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(50))
    target: Mapped[str] = mapped_column(String(300))  # описание текстом: объект могут удалить
    reason: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = created_column()

    admin: Mapped[User | None] = relationship()


def count_of(model, *conditions):
    """Счётчик, который база вычисляет вместе с самой записью."""
    query = select(func.count()).select_from(model).where(*conditions)
    return column_property(query.correlate_except(model, User).scalar_subquery())


Collection.items_count = count_of(Item, Item.collection_id == Collection.id)
Collection.likes_count = count_of(CollectionLike, CollectionLike.collection_id == Collection.id)
# Скрытые комментарии и комментарии заблокированных не считаются.
Collection.comments_count = count_of(
    Comment,
    Comment.collection_id == Collection.id,
    ~Comment.is_hidden,
    Comment.author_id.not_in(select(User.id).where(User.is_blocked)),
)
Item.likes_count = count_of(ItemLike, ItemLike.item_id == Item.id)
