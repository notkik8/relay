"""Профили пользователей."""

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.images import delete_image, save_image
from app.models import Collection, Follow, User
from app.schemas import CollectionOut, MeOut, ProfileIn, ProfileOut, UserPageOut
from app.security import current_user, optional_user
from app.serializers import public_query, summaries

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/me", response_model=MeOut)
def get_me(user: User = Depends(current_user)):
    return user


@router.patch("/me", response_model=MeOut)
def update_me(data: ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.display_name = data.display_name
    user.bio = data.bio
    db.commit()
    return user


@router.put("/me/avatar", response_model=MeOut)
def update_avatar(
    file: UploadFile, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    old = user.avatar
    user.avatar = save_image(file)
    db.commit()
    delete_image(old)
    return user


def find_user(db: Session, username: str) -> User:
    user = db.scalar(select(User).where(User.username == username.lower()))
    if user is None or user.is_blocked:
        raise HTTPException(404, "Пользователь не найден")
    return user


def count_follows(db: Session, column, user_id: int, other) -> int:
    """Подписчики или подписки без учёта заблокированных."""
    query = select(func.count()).join_from(Follow, User, other == User.id)
    return db.scalar(query.where(column == user_id, ~User.is_blocked))


@router.get("/{username}", response_model=UserPageOut)
def get_profile(
    username: str,
    viewer: User | None = Depends(optional_user),
    db: Session = Depends(get_db),
):
    user = find_user(db, username)
    return ProfileOut.model_validate(user).model_dump() | {
        "followers_count": count_follows(db, Follow.followed_id, user.id, Follow.follower_id),
        "following_count": count_follows(db, Follow.follower_id, user.id, Follow.followed_id),
        "is_following": viewer is not None and db.get(Follow, (viewer.id, user.id)) is not None,
    }


@router.get("/{username}/collections", response_model=list[CollectionOut])
def get_user_collections(username: str, db: Session = Depends(get_db)):
    """Публичные подборки пользователя (видны и гостю)."""
    user = find_user(db, username)
    query = public_query().where(Collection.owner_id == user.id)
    return summaries(db, query.order_by(Collection.id.desc()))
