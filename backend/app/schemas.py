"""Форматы запросов и ответов API (с проверкой входных данных)."""

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegisterIn(BaseModel):
    email: EmailStr
    username: str = Field(pattern=r"^[a-zA-Z0-9_]{3,30}$")
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    login: str = Field(min_length=1, max_length=254)  # почта или имя пользователя
    password: str = Field(min_length=1, max_length=128)


class ProfileIn(BaseModel):
    display_name: str = Field(max_length=60)
    bio: str = Field(default="", max_length=500)

    @field_validator("display_name", "bio")
    @classmethod
    def strip(cls, value: str) -> str:
        return value.strip()

    @field_validator("display_name")
    @classmethod
    def not_empty(cls, value: str) -> str:
        if not value:
            raise ValueError("Имя не может быть пустым")
        return value


class ProfileOut(BaseModel):
    """Публичный профиль: без почты."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str
    bio: str
    avatar: str | None


class MeOut(ProfileOut):
    email: str
    role: str


class TokenOut(BaseModel):
    token: str
    user: MeOut
