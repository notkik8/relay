"""Кто может смотреть и изменять подборки."""

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Collaborator, Collection, User


def is_collaborator(db: Session, collection: Collection, user: User | None) -> bool:
    return user is not None and db.get(Collaborator, (collection.id, user.id)) is not None


def can_view(db: Session, collection: Collection, user: User | None) -> bool:
    if user and (user.id == collection.owner_id or user.role == "admin"):
        return True
    if collection.is_hidden or collection.owner.is_blocked:
        return False
    return collection.visibility != "private" or is_collaborator(db, collection, user)


def can_edit(db: Session, collection: Collection, user: User) -> bool:
    """Добавлять и менять элементы могут владелец и соавторы."""
    if user.id == collection.owner_id:
        return True
    return not collection.is_hidden and is_collaborator(db, collection, user)


def lock(db: Session, *collection_ids: int) -> None:
    """Изменения состава и порядка одной подборки выполняются по очереди.

    Строки подборок блокируются до конца транзакции, поэтому второй запрос
    читает позиции уже после фиксации первого. Несколько подборок блокируются
    по возрастанию id, чтобы два встречных запроса не ждали друг друга вечно.
    """
    query = select(Collection.id).where(Collection.id.in_(collection_ids))
    db.execute(query.order_by(Collection.id).with_for_update())


def get_visible(db: Session, slug: str, user: User | None) -> Collection:
    collection = db.scalar(select(Collection).where(Collection.slug == slug))
    # Чужая приватная подборка неотличима от несуществующей.
    if collection is None or not can_view(db, collection, user):
        raise HTTPException(404, "Подборка не найдена")
    return collection


def get_editable(db: Session, slug: str, user: User) -> Collection:
    collection = get_visible(db, slug, user)
    if not can_edit(db, collection, user):
        raise HTTPException(403, "Нет прав на изменение подборки")
    return collection


def get_owned(db: Session, slug: str, user: User) -> Collection:
    """Настройки и удаление доступны только владельцу."""
    collection = get_visible(db, slug, user)
    if collection.owner_id != user.id:
        raise HTTPException(403, "Это может сделать только владелец подборки")
    return collection
