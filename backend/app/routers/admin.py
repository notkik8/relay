"""Панель администратора: пользователи, жалобы, модерация, статистика."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Collection,
    Comment,
    Follow,
    Item,
    ModerationAction,
    Report,
    User,
)
from app.schemas import (
    AdminReportOut,
    AdminUserOut,
    AdminUserPageOut,
    LogOut,
    ReasonIn,
    ReportStatusIn,
    StatsOut,
)
from app.security import admin_user
from app.serializers import list_query, summaries
from app.services import delete_unused_images

# Все адреса раздела доступны только администратору.
router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(admin_user)])

PAGE_SIZE = 50


def log(db: Session, admin: User, action: str, target: str, reason: str = "") -> None:
    db.add(ModerationAction(admin_id=admin.id, action=action, target=target[:300], reason=reason))


def count(db: Session, model, *conditions) -> int:
    return db.scalar(select(func.count()).select_from(model).where(*conditions))


def close_reports(db: Session, condition) -> None:
    """После скрытия или удаления объекта жалобы на него считаются обработанными."""
    db.execute(update(Report).where(condition, Report.status == "open").values(status="resolved"))


# --- Пользователи ---


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "Пользователь не найден")
    return user


def get_ordinary_user(db: Session, user_id: int) -> User:
    user = get_user(db, user_id)
    if user.role == "admin":
        raise HTTPException(403, "Администратора нельзя заблокировать или удалить")
    return user


@router.get("/users", response_model=list[AdminUserOut])
def users(
    q: str = Query("", max_length=100),
    page: int = Query(1, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    query = select(User)
    if q.strip():
        text = q.strip()
        query = query.where(
            or_(
                User.username.icontains(text, autoescape=True),
                User.email.icontains(text, autoescape=True),
            )
        )
    query = query.order_by(User.id).offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE)
    return db.scalars(query).all()


@router.get("/users/{user_id}", response_model=AdminUserPageOut)
def user_details(user_id: int, db: Session = Depends(get_db)):
    user = get_user(db, user_id)
    own_collections = select(Collection.id).where(Collection.owner_id == user.id)
    own_comments = select(Comment.id).where(Comment.author_id == user.id)
    collections = list_query().where(Collection.owner_id == user.id).order_by(Collection.id.desc())
    return AdminUserOut.model_validate(user).model_dump() | {
        "bio": user.bio,
        "block_reason": user.block_reason,
        "followers_count": count(db, Follow, Follow.followed_id == user.id),
        "comments_count": count(db, Comment, Comment.author_id == user.id),
        "reports_count": count(
            db,
            Report,
            or_(Report.collection_id.in_(own_collections), Report.comment_id.in_(own_comments)),
        ),
        "collections": summaries(db, collections),
    }


@router.post("/users/{user_id}/block", status_code=204)
def block(
    user_id: int,
    data: ReasonIn,
    admin: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    user = get_ordinary_user(db, user_id)
    user.is_blocked = True
    user.block_reason = data.reason
    log(db, admin, "Блокировка пользователя", f"@{user.username}", data.reason)
    db.commit()


@router.delete("/users/{user_id}/block", status_code=204)
def unblock(user_id: int, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    user = get_ordinary_user(db, user_id)
    user.is_blocked = False
    user.block_reason = None
    log(db, admin, "Разблокировка пользователя", f"@{user.username}")
    db.commit()


@router.post("/users/{user_id}/delete", status_code=204)
def delete_user(
    user_id: int,
    data: ReasonIn,
    admin: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    """Удаляет учётную запись вместе с подборками, комментариями и файлами."""
    user = get_ordinary_user(db, user_id)
    own = select(Collection.id).where(Collection.owner_id == user.id)
    files = [user.avatar]
    files += db.scalars(select(Collection.cover).where(Collection.owner_id == user.id))
    files += db.scalars(select(Item.cover_url).where(Item.collection_id.in_(own)))
    close_reports(
        db,
        or_(
            Report.collection_id.in_(own),
            Report.comment_id.in_(select(Comment.id).where(Comment.author_id == user.id)),
        ),
    )
    log(db, admin, "Удаление пользователя", f"@{user.username}", data.reason)
    db.delete(user)  # связанные записи удаляет сама база (ON DELETE CASCADE)
    db.commit()
    delete_unused_images(db, files)


# --- Подборки и комментарии ---


def get_collection(db: Session, slug: str) -> Collection:
    collection = db.scalar(select(Collection).where(Collection.slug == slug))
    if collection is None:
        raise HTTPException(404, "Подборка не найдена")
    return collection


def get_comment(db: Session, comment_id: int) -> Comment:
    comment = db.get(Comment, comment_id)
    if comment is None:
        raise HTTPException(404, "Комментарий не найден")
    return comment


def describe_collection(collection: Collection) -> str:
    return f"«{collection.title}» (@{collection.owner.username})"


def describe_comment(comment: Comment) -> str:
    return f"комментарий @{comment.author.username}: {comment.text}"


@router.post("/collections/{slug}/hide", status_code=204)
def hide_collection(
    slug: str,
    data: ReasonIn,
    admin: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    collection = get_collection(db, slug)
    collection.is_hidden = True
    close_reports(db, Report.collection_id == collection.id)
    log(db, admin, "Скрытие подборки", describe_collection(collection), data.reason)
    db.commit()


@router.delete("/collections/{slug}/hide", status_code=204)
def show_collection(slug: str, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    collection = get_collection(db, slug)
    collection.is_hidden = False
    log(db, admin, "Возврат подборки", describe_collection(collection))
    db.commit()


@router.post("/collections/{slug}/delete", status_code=204)
def delete_collection(
    slug: str,
    data: ReasonIn,
    admin: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    collection = get_collection(db, slug)
    files = [collection.cover] + [i.cover_url for i in collection.items]
    close_reports(db, Report.collection_id == collection.id)
    log(db, admin, "Удаление подборки", describe_collection(collection), data.reason)
    db.delete(collection)
    db.commit()
    delete_unused_images(db, files)


@router.post("/comments/{comment_id}/hide", status_code=204)
def hide_comment(
    comment_id: int,
    data: ReasonIn,
    admin: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    comment = get_comment(db, comment_id)
    comment.is_hidden = True
    close_reports(db, Report.comment_id == comment.id)
    log(db, admin, "Скрытие комментария", describe_comment(comment), data.reason)
    db.commit()


@router.delete("/comments/{comment_id}/hide", status_code=204)
def show_comment(comment_id: int, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    comment = get_comment(db, comment_id)
    comment.is_hidden = False
    log(db, admin, "Возврат комментария", describe_comment(comment))
    db.commit()


@router.post("/comments/{comment_id}/delete", status_code=204)
def delete_comment(
    comment_id: int,
    data: ReasonIn,
    admin: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    comment = get_comment(db, comment_id)
    close_reports(db, Report.comment_id == comment.id)
    log(db, admin, "Удаление комментария", describe_comment(comment), data.reason)
    db.delete(comment)
    db.commit()


# --- Жалобы, журнал, статистика ---


def report_out(db: Session, report: Report) -> dict:
    comment = report.comment_id and db.get(Comment, report.comment_id)
    collection_id = comment.collection_id if comment else report.collection_id
    collection = collection_id and db.get(Collection, collection_id)
    target = comment.author if comment else (collection.owner if collection else None)
    return {
        "id": report.id,
        "reason": report.reason,
        "status": report.status,
        "created_at": report.created_at,
        "reporter": db.get(User, report.reporter_id).username,
        "collection_slug": collection.slug if collection else None,
        "collection_title": collection.title if collection else None,
        "collection_hidden": bool(collection and collection.is_hidden),
        "comment_id": comment.id if comment else None,
        "comment_text": comment.text if comment else None,
        "comment_hidden": bool(comment and comment.is_hidden),
        "author": target.username if target else None,
    }


@router.get("/reports", response_model=list[AdminReportOut])
def reports(
    status: Literal["open", "resolved", "rejected"] = "open",
    db: Session = Depends(get_db),
):
    query = select(Report).where(Report.status == status).order_by(Report.id.desc()).limit(100)
    return [report_out(db, r) for r in db.scalars(query)]


@router.post("/reports/{report_id}", status_code=204)
def process_report(
    report_id: int,
    data: ReportStatusIn,
    admin: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    report = db.get(Report, report_id)
    if report is None:
        raise HTTPException(404, "Жалоба не найдена")
    report.status = data.status
    verdict = "принята" if data.status == "resolved" else "отклонена"
    log(db, admin, f"Жалоба {verdict}", f"жалоба №{report.id}: {report.reason}")
    db.commit()


@router.get("/log", response_model=list[LogOut])
def moderation_log(db: Session = Depends(get_db)):
    query = select(ModerationAction).order_by(ModerationAction.id.desc()).limit(100)
    return [
        {
            "id": a.id,
            "admin": a.admin.username if a.admin else None,
            "action": a.action,
            "target": a.target,
            "reason": a.reason,
            "created_at": a.created_at,
        }
        for a in db.scalars(query)
    ]


@router.get("/stats", response_model=StatsOut)
def stats(db: Session = Depends(get_db)):
    return {
        "users": count(db, User),
        "blocked_users": count(db, User, User.is_blocked),
        "collections": count(db, Collection),
        "tracks": count(db, Item, Item.type == "track"),
        "movies": count(db, Item, Item.type == "movie"),
        "images": count(db, Item, Item.type == "image"),
        "comments": count(db, Comment),
        "open_reports": count(db, Report, Report.status == "open"),
    }
