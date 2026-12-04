"""Тесты работают с настоящей PostgreSQL. Все таблицы в тестовой базе пересоздаются."""

import os
import tempfile

import pytest

TEST_URL = os.environ.get("TEST_DATABASE_URL")
if not TEST_URL:
    pytest.exit("Задайте TEST_DATABASE_URL (отдельная пустая база: она будет очищаться)", 1)

os.environ["DATABASE_URL"] = TEST_URL
os.environ["JWT_SECRET"] = "test-secret-test-secret-test-secret"
os.environ["MEDIA_DIR"] = tempfile.mkdtemp()

from fastapi.testclient import TestClient  # noqa: E402

from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    return TestClient(app)
