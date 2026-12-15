"""Действия с отдельным элементом подборки."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import catalog
from app.access import can_edit, can_view, get_editable, lock
from app.database import get_db
from app.models import Item, User
from app.schemas import ItemOut, ItemPatch, MoveIn
from app.security import current_user, optional_user
from app.serializers import one_item_out
from app.services import delete_unused_images, get_tags

router = APIRouter(prefix="/api/items", tags=["items"])


def get_item(db: Session, item_id: int, user: User | None) -> Item:
    item = db.get(Item, item_id)
    if item is None or not can_view(db, item.collection, user):
        raise HTTPException(404, "Элемент не найден")
    return item


def get_editable_item(db: Session, item_id: int, user: User) -> Item:
    item = get_item(db, item_id, user)
    if not can_edit(db, item.collection, user):
        raise HTTPException(403, "Нет прав на изменение подборки")
    return item


@router.patch("/{item_id}", response_model=ItemOut)
def update(
    item_id: int,
    data: ItemPatch,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    item = get_editable_item(db, item_id, user)
    item.note = data.note.strip()
    item.tags = get_tags(db, data.tags)
    db.commit()
    return one_item_out(db, item, user)


@router.delete("/{item_id}", status_code=204)
def delete(item_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = get_editable_item(db, item_id, user)
    lock(db, item.collection_id)
    url = item.cover_url
    db.delete(item)
    db.commit()
    delete_unused_images(db, [url])


@router.post("/{item_id}/move", status_code=204)
def move(
    item_id: int,
    data: MoveIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    item = get_editable_item(db, item_id, user)
    target = get_editable(db, data.collection, user)
    if target.id != item.collection_id:
        lock(db, target.id)
        last = db.scalar(select(func.max(Item.position)).where(Item.collection_id == target.id))
        item.collection_id = target.id
        item.position = (last or 0) + 1
        db.commit()


@router.get("/{item_id}/preview")
def preview(
    item_id: int, user: User | None = Depends(optional_user), db: Session = Depends(get_db)
):
    item = get_item(db, item_id, user)
    if item.type != "track":
        raise HTTPException(404, "Фрагмент есть только у треков")
    return {"url": catalog.track_preview(item.external_id)}
