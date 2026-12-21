"""Подборки: создание, просмотр, изменение, добавление элементов."""

from secrets import token_urlsafe

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app import catalog
from app.access import can_edit, get_editable, get_owned, get_visible, lock
from app.database import get_db
from app.images import save_image
from app.models import Collaborator, Collection, CollectionLike, Item, ItemLike, User
from app.schemas import (
    CatalogItemIn,
    CollectionIn,
    CollectionOut,
    CollectionPageOut,
    ImageLinkIn,
    ItemOut,
    OrderIn,
)
from app.security import current_user, optional_user
from app.serializers import item_out, list_query, summaries, summary
from app.services import delete_unused_images, get_tags

router = APIRouter(prefix="/api/collections", tags=["collections"])


def page(db: Session, collection: Collection, user: User | None) -> dict:
    liked_items = set()
    liked = False
    if user:
        query = (
            select(ItemLike.item_id)
            .join(Item)
            .where(ItemLike.user_id == user.id, Item.collection_id == collection.id)
        )
        liked_items = set(db.scalars(query))
        liked = db.get(CollectionLike, (user.id, collection.id)) is not None
    items = db.scalars(
        select(Item)
        .where(Item.collection_id == collection.id)
        .options(selectinload(Item.tags))
        .order_by(Item.position, Item.id)
    )
    return summary(collection) | {
        "items": [item_out(i, i.id in liked_items) for i in items],
        "can_edit": user is not None and can_edit(db, collection, user),
        "is_owner": user is not None and user.id == collection.owner_id,
        "liked": liked,
    }


@router.get("/mine", response_model=list[CollectionOut])
def my_collections(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Свои подборки и те, где пользователь соавтор."""
    shared = select(Collaborator.collection_id).where(Collaborator.user_id == user.id)
    # Чужая подборка, скрытая модератором или принадлежащая заблокированному
    # автору, недоступна соавтору и не должна попадать в его список.
    shared_visible = and_(
        Collection.id.in_(shared),
        ~Collection.is_hidden,
        Collection.owner_id.not_in(select(User.id).where(User.is_blocked)),
    )
    query = list_query().where(or_(Collection.owner_id == user.id, shared_visible))
    return summaries(db, query.order_by(Collection.id.desc()))


@router.post("", response_model=CollectionPageOut, status_code=201)
def create(data: CollectionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    collection = Collection(
        slug=token_urlsafe(9),
        owner=user,
        title=data.title,
        description=data.description,
        visibility=data.visibility,
        tags=get_tags(db, data.tags),
    )
    db.add(collection)
    db.commit()
    return page(db, collection, user)


@router.get("/{slug}", response_model=CollectionPageOut)
def view(slug: str, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    return page(db, get_visible(db, slug, user), user)


@router.patch("/{slug}", response_model=CollectionPageOut)
def update(
    slug: str,
    data: CollectionIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    collection = get_owned(db, slug, user)
    collection.title = data.title
    collection.description = data.description
    collection.visibility = data.visibility
    collection.tags = get_tags(db, data.tags)
    db.commit()
    return page(db, collection, user)


@router.delete("/{slug}", status_code=204)
def delete(slug: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    collection = get_owned(db, slug, user)
    lock(db, collection.id)  # дождаться копий, которые сохраняют из этой подборки
    files = [collection.cover] + [i.cover_url for i in collection.items]
    db.delete(collection)
    db.commit()
    delete_unused_images(db, files)


@router.put("/{slug}/cover", response_model=CollectionPageOut)
def set_cover(
    slug: str,
    file: UploadFile,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    collection = get_owned(db, slug, user)
    old = collection.cover
    collection.cover = save_image(file)
    db.commit()
    delete_unused_images(db, [old])
    return page(db, collection, user)


def append_item(db: Session, collection: Collection, item: Item) -> dict:
    """Ставит новый элемент в конец подборки."""
    lock(db, collection.id)
    last = db.scalar(select(func.max(Item.position)).where(Item.collection_id == collection.id))
    item.collection_id = collection.id
    item.position = (last or 0) + 1
    db.add(item)
    db.commit()
    return item_out(item)


@router.post("/{slug}/items", response_model=ItemOut, status_code=201)
def add_item(
    slug: str,
    data: CatalogItemIn | ImageLinkIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Трек или фильм из каталога либо изображение по ссылке."""
    collection = get_editable(db, slug, user)
    if isinstance(data, ImageLinkIn):
        url = str(data.url)
        item = Item(type="image", title=data.title, cover_url=url, source_url=url)
    else:
        item = Item(type=data.type, **catalog.get_details(data.type, data.external_id))
    return append_item(db, collection, item)


@router.post("/{slug}/images", response_model=ItemOut, status_code=201)
def upload_image(
    slug: str,
    file: UploadFile,
    title: str = Form(min_length=1, max_length=100),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    collection = get_editable(db, slug, user)
    url = save_image(file)
    return append_item(db, collection, Item(type="image", title=title, cover_url=url))


@router.put("/{slug}/order", status_code=204)
def reorder(
    slug: str,
    data: OrderIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    collection = get_editable(db, slug, user)
    lock(db, collection.id)
    items = {i.id: i for i in collection.items}
    if sorted(data.item_ids) != sorted(items):
        raise HTTPException(409, "Подборка изменилась, обновите страницу")
    for position, item_id in enumerate(data.item_ids, 1):
        items[item_id].position = position
    db.commit()
