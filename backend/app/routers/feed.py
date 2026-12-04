"""Ленты подборок и поиск."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Collection, Follow, Item, Tag, User, collection_tags, item_tags
from app.schemas import CollectionOut, SearchOut
from app.security import optional_user
from app.serializers import public_query, summaries

router = APIRouter(prefix="/api", tags=["feed"])

PAGE_SIZE = 24


@router.get("/feed", response_model=list[CollectionOut])
def feed(
    kind: Literal["public", "following", "recommended"] = "public",
    page: int = Query(1, ge=1, le=1000),
    user: User | None = Depends(optional_user),
    db: Session = Depends(get_db),
):
    """public — новые; following — авторы из подписок; recommended — популярные чужие."""
    if kind != "public" and user is None:
        raise HTTPException(401, "Войдите в аккаунт")
    query = public_query()
    order = [Collection.id.desc()]
    if kind != "public":
        followed = select(Follow.followed_id).where(Follow.follower_id == user.id)
        if kind == "following":
            query = query.where(Collection.owner_id.in_(followed))
        else:
            query = query.where(
                Collection.owner_id != user.id, Collection.owner_id.not_in(followed)
            )
            order.insert(0, Collection.likes_count.desc())
    query = query.order_by(*order).offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE)
    return summaries(db, query)


@router.get("/search", response_model=SearchOut)
def search(q: str = Query(min_length=1, max_length=100), db: Session = Depends(get_db)):
    """Поиск подборок (название, описание, теги), пользователей и тегов."""
    text = q.strip().lstrip("#")
    if not text:
        return {"collections": [], "users": [], "tags": []}

    def matches(column):
        return column.icontains(text, autoescape=True)  # % и _ ищутся как обычные символы

    tag_ids = select(Tag.id).where(matches(Tag.name))
    by_tag = select(collection_tags.c.collection_id).where(collection_tags.c.tag_id.in_(tag_ids))
    by_item_tag = (
        select(Item.collection_id)
        .join(item_tags, item_tags.c.item_id == Item.id)
        .where(item_tags.c.tag_id.in_(tag_ids))
    )
    collections = public_query().where(
        or_(
            matches(Collection.title),
            matches(Collection.description),
            Collection.id.in_(by_tag),
            Collection.id.in_(by_item_tag),
        )
    )
    users = select(User).where(
        ~User.is_blocked,
        User.role == "user",
        or_(matches(User.username), matches(User.display_name)),
    )
    # Теги показываются только из публичных подборок, чтобы не раскрывать приватные.
    public_ids = public_query().with_only_columns(Collection.id)
    tags = (
        select(Tag.name, func.count().label("collections_count"))
        .join(collection_tags, collection_tags.c.tag_id == Tag.id)
        .where(matches(Tag.name), collection_tags.c.collection_id.in_(public_ids))
        .group_by(Tag.name)
        .order_by(func.count().desc(), Tag.name)
        .limit(20)
    )
    return {
        "collections": summaries(db, collections.order_by(Collection.id.desc()).limit(PAGE_SIZE)),
        "users": db.scalars(users.order_by(User.username).limit(PAGE_SIZE)).all(),
        "tags": [row._asdict() for row in db.execute(tags)],
    }
