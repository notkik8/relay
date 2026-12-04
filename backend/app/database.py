"""Подключение к базе данных."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=settings.db_connections,
    max_overflow=0,
)


def get_db() -> Iterator[Session]:
    """Открывает сессию на время одного запроса."""
    with Session(engine) as db:
        yield db
