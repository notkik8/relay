"""Превращение записей базы в ответы API и общие запросы списков."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Collection, Item, ItemLike, User


def item_out(item: Item, liked: bool = False) -> dict:
    fields = ("id", "type", "title", "creator", "cover_url", "source_url", "note", "likes_count")
    return {f: getattr(item, f) for f in fields} | {
        "tags": sorted(t.name for t in item.tags),
        "liked": liked,
    }


def one_item_out(db: Session, item: Item, user: User) -> dict:
    return item_out(item, db.get(ItemLike, (user.id, item.id)) is not None)


def summary(collection: Collection) -> dict:
    fields = ("slug", "title", "description", "cover", "visibility", "is_hidden", "owner")
    counts = ("items_count", "likes_count", "comments_count")
    return {f: getattr(collection, f) for f in fields + counts} | {
        "tags": sorted(t.name for t in collection.tags)
    }


def list_query():
    """Запрос подборок сразу с авторами и тегами, без запроса на каждую карточку."""
    return select(Collection).options(selectinload(Collection.owner), selectinload(Collection.tags))


def public_query():
    """Только то, что можно показывать всем в лентах и поиске."""
    return list_query().where(
        Collection.visibility == "public",
        ~Collection.is_hidden,
        Collection.owner_id.not_in(select(User.id).where(User.is_blocked)),
    )


def summaries(db: Session, query) -> list[dict]:
    return [summary(c) for c in db.scalars(query)]
