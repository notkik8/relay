"""Профили пользователей."""

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.images import delete_image, save_image
from app.models import Collection, User
from app.routers.collections import summary
from app.schemas import CollectionOut, MeOut, ProfileIn, ProfileOut
from app.security import current_user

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


@router.get("/{username}", response_model=ProfileOut)
def get_profile(username: str, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == username.lower()))
    if user is None or user.is_blocked:
        raise HTTPException(404, "Пользователь не найден")
    return user


@router.get("/{username}/collections", response_model=list[CollectionOut])
def get_user_collections(username: str, db: Session = Depends(get_db)):
    """Публичные подборки пользователя (видны и гостю)."""
    user = get_profile(username, db)
    query = select(Collection).where(
        Collection.owner_id == user.id,
        Collection.visibility == "public",
        ~Collection.is_hidden,
    )
    return [summary(c) for c in db.scalars(query.order_by(Collection.id.desc()))]
