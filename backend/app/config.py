"""Настройки приложения. Значения берутся из переменных окружения."""

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://relay:relay@localhost:5432/relay"
    # Ключ подписи токенов входа. Значения по умолчанию нет намеренно.
    jwt_secret: str = Field(min_length=32)
    token_hours: int = 24
    # Соединений с базой. Столько же запросов обрабатывается одновременно.
    db_connections: int = 40
    media_dir: str = "media"
    tmdb_api_key: str = ""


settings = Settings()
