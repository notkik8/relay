"""Регистрация и вход."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import LoginIn, RegisterIn, TokenOut
from app.security import create_token, password_hasher

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut, status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    username = data.username.lower()
    user = User(
        email=data.email.lower(),
        username=username,
        display_name=username,
        password_hash=password_hasher.hash(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # уникальность проверяет сама база
        db.rollback()
        raise HTTPException(409, "Такая почта или имя пользователя уже заняты") from None
    return {"token": create_token(user.id), "user": user}


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    value = data.login.strip().lower()
    user = db.scalar(select(User).where(or_(User.email == value, User.username == value)))
    if user is None or not password_hasher.verify(data.password, user.password_hash):
        raise HTTPException(401, "Неверный логин или пароль")
    if user.is_blocked:
        raise HTTPException(403, "Учётная запись заблокирована")
    return {"token": create_token(user.id), "user": user}
