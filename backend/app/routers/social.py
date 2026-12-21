"""Подписки, лайки, комментарии, сохранение, соавторы, уведомления и жалобы."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.access import can_view, get_editable, get_owned, get_visible, lock
from app.database import get_db
from app.models import (
    Collaborator,
    Collection,
    CollectionLike,
    Comment,
    Follow,
    Item,
    ItemLike,
    Notification,
    Report,
    User,
)
from app.routers.collections import append_item
from app.routers.items import get_item
from app.routers.users import find_user
from app.schemas import (
    CommentIn,
    CommentOut,
    ItemOut,
    LikeOut,
    MoveIn,
    NotificationOut,
    ProfileOut,
    ReportIn,
    UsernameIn,
)
from app.security import current_user, optional_user

router = APIRouter(prefix="/api", tags=["social"])


def add_link(db: Session, model, **values) -> bool:
    """Добавляет связь (лайк, подписку). False, если она уже есть."""
    query = insert(model).values(**values).on_conflict_do_nothing()
    # RETURNING вернёт строку только если вставка действительно произошла.
    return db.execute(query.returning(*model.__table__.primary_key)).first() is not None


def remove_link(db: Session, model, key: tuple) -> None:
    link = db.get(model, key)
    if link:
        db.delete(link)
        db.commit()


def notify(
    db: Session, user_id: int, actor: User, kind: str, collection_id: int | None = None
) -> None:
    if user_id == actor.id:
        return
    if kind != "comment":  # повторные «отписался и подписался» не копятся
        db.execute(
            delete(Notification).where(
                Notification.user_id == user_id,
                Notification.actor_id == actor.id,
                Notification.type == kind,
                Notification.collection_id.is_not_distinct_from(collection_id),
            )
        )
    db.add(Notification(user_id=user_id, actor_id=actor.id, type=kind, collection_id=collection_id))


# --- Подписки ---


@router.put("/users/{username}/follow", status_code=204)
def follow(username: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    target = find_user(db, username)
    if target.id == user.id:
        raise HTTPException(422, "Нельзя подписаться на себя")
    if add_link(db, Follow, follower_id=user.id, followed_id=target.id):
        notify(db, target.id, user, "follow")
    db.commit()


@router.delete("/users/{username}/follow", status_code=204)
def unfollow(username: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    remove_link(db, Follow, (user.id, find_user(db, username).id))


# --- Лайки ---


def like_state(db: Session, model, column, target_id: int, liked: bool) -> dict:
    count = db.scalar(select(func.count()).select_from(model).where(column == target_id))
    return {"liked": liked, "likes_count": count}


@router.put("/collections/{slug}/like", response_model=LikeOut)
def like_collection(slug: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    collection = get_visible(db, slug, user)
    if add_link(db, CollectionLike, user_id=user.id, collection_id=collection.id):
        notify(db, collection.owner_id, user, "like", collection.id)
    db.commit()
    return like_state(db, CollectionLike, CollectionLike.collection_id, collection.id, True)


@router.delete("/collections/{slug}/like", response_model=LikeOut)
def unlike_collection(slug: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    collection = get_visible(db, slug, user)
    remove_link(db, CollectionLike, (user.id, collection.id))
    return like_state(db, CollectionLike, CollectionLike.collection_id, collection.id, False)


@router.put("/items/{item_id}/like", response_model=LikeOut)
def like_item(item_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = get_item(db, item_id, user)
    if add_link(db, ItemLike, user_id=user.id, item_id=item.id):
        notify(db, item.collection.owner_id, user, "like", item.collection_id)
    db.commit()
    return like_state(db, ItemLike, ItemLike.item_id, item.id, True)


@router.delete("/items/{item_id}/like", response_model=LikeOut)
def unlike_item(item_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = get_item(db, item_id, user)
    remove_link(db, ItemLike, (user.id, item.id))
    return like_state(db, ItemLike, ItemLike.item_id, item.id, False)


# --- Комментарии ---


@router.get("/collections/{slug}/comments", response_model=list[CommentOut])
def comments(slug: str, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    collection = get_visible(db, slug, user)
    query = select(Comment).join(Comment.author).where(Comment.collection_id == collection.id)
    if user is None or user.role != "admin":
        query = query.where(~Comment.is_hidden, ~User.is_blocked)
    query = query.order_by(Comment.id)
    return db.scalars(query).all()


@router.post("/collections/{slug}/comments", response_model=CommentOut, status_code=201)
def add_comment(
    slug: str,
    data: CommentIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    collection = get_visible(db, slug, user)
    comment = Comment(collection_id=collection.id, author=user, text=data.text)
    db.add(comment)
    notify(db, collection.owner_id, user, "comment", collection.id)
    db.commit()
    return comment


@router.delete("/comments/{comment_id}", status_code=204)
def delete_comment(
    comment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    comment = db.get(Comment, comment_id)
    if comment is None or comment.author_id != user.id:
        raise HTTPException(404, "Комментарий не найден")
    db.delete(comment)
    db.commit()


# --- Сохранение чужого элемента ---


@router.post("/items/{item_id}/save", response_model=ItemOut, status_code=201)
def save_item(
    item_id: int,
    data: MoveIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Копирует элемент в свою подборку. Личная заметка автора не копируется."""
    source = get_item(db, item_id, user)
    source_id = source.collection_id
    target = get_editable(db, data.collection, user)
    # Копия ссылается на тот же файл. Пока она не записана, оригинал нельзя удалить,
    # иначе файл удалится как никем не используемый.
    lock(db, source_id, target.id)
    source = db.get(Item, item_id, populate_existing=True)
    if source is None:
        raise HTTPException(404, "Элемент не найден")
    if source.collection_id != source_id:
        raise HTTPException(409, "Карточка перенесена, обновите страницу")
    fields = ("type", "title", "creator", "cover_url", "source_url", "external_id")
    copy = Item(**{f: getattr(source, f) for f in fields}, tags=list(source.tags))
    return append_item(db, target, copy)


# --- Соавторы ---


@router.get("/collections/{slug}/collaborators", response_model=list[ProfileOut])
def collaborators(slug: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    collection = get_editable(db, slug, user)
    query = (
        select(User)
        .join(Collaborator, Collaborator.user_id == User.id)
        .where(Collaborator.collection_id == collection.id)
        .order_by(User.username)
    )
    return db.scalars(query).all()


@router.post("/collections/{slug}/collaborators", status_code=204)
def invite(
    slug: str,
    data: UsernameIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    collection = get_owned(db, slug, user)
    guest = find_user(db, data.username.strip().lstrip("@"))
    if guest.id == user.id:
        raise HTTPException(422, "Вы уже владелец подборки")
    if add_link(db, Collaborator, collection_id=collection.id, user_id=guest.id):
        notify(db, guest.id, user, "invite", collection.id)
    db.commit()


@router.delete("/collections/{slug}/collaborators/{username}", status_code=204)
def remove_collaborator(
    slug: str, username: str, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    """Владелец убирает соавтора, либо соавтор выходит сам."""
    collection = get_visible(db, slug, user)
    target = db.scalar(select(User).where(User.username == username.lower()))
    if user.id != collection.owner_id and (target is None or target.id != user.id):
        raise HTTPException(403, "Это может сделать только владелец подборки")
    if target:
        remove_link(db, Collaborator, (collection.id, target.id))


# --- Уведомления ---


def my_notifications(user: User):
    """Уведомления пользователя, кроме действий заблокированных."""
    blocked = select(User.id).where(User.is_blocked)
    return select(Notification).where(
        Notification.user_id == user.id, Notification.actor_id.not_in(blocked)
    )


@router.get("/notifications", response_model=list[NotificationOut])
def notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    result = []
    for note in db.scalars(my_notifications(user).order_by(Notification.id.desc()).limit(100)):
        collection = note.collection_id and db.get(Collection, note.collection_id)
        # Название не раскрывается, если доступ к подборке уже закрыт.
        visible = collection and can_view(db, collection, user)
        result.append(
            {
                "id": note.id,
                "type": note.type,
                "actor": db.get(User, note.actor_id),
                "collection_slug": collection.slug if visible else None,
                "collection_title": collection.title if visible else None,
                "is_read": note.is_read,
                "created_at": note.created_at,
            }
        )
    return result


@router.get("/notifications/unread")
def unread_count(user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = my_notifications(user).where(~Notification.is_read)
    return {"count": db.scalar(select(func.count()).select_from(query.subquery()))}


@router.post("/notifications/read", status_code=204)
def mark_read(user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.execute(update(Notification).where(Notification.user_id == user.id).values(is_read=True))
    db.commit()


# --- Жалобы ---


@router.post("/reports", status_code=201)
def report(data: ReportIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    entry = Report(reporter_id=user.id, reason=data.reason)
    if data.collection is not None:
        entry.collection_id = get_visible(db, data.collection, user).id
    else:
        comment = db.get(Comment, data.comment_id)
        collection = comment and db.get(Collection, comment.collection_id)
        if comment is None or comment.is_hidden or not can_view(db, collection, user):
            raise HTTPException(404, "Комментарий не найден")
        entry.comment_id = comment.id
    db.add(entry)
    db.commit()
    return {"id": entry.id}
