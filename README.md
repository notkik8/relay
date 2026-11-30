# Relay

Сервис персональных медиа-подборок из музыки, фильмов и изображений.
Курсовая работа; требования описаны в ТЗ.

Стек: Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL; React, TypeScript, Tailwind.

## Запуск

Скопируйте `.env.example` в `.env` и задайте `JWT_SECRET`.
Для поиска фильмов нужен `TMDB_API_KEY`: ключ API (v3) из настроек аккаунта на themoviedb.org.
Музыка (Deezer) работает без ключа. Затем:

```bash
docker compose up -d --build
```

Приложение: <http://127.0.0.1:8080>, описание API: <http://127.0.0.1:8080/api/docs>.

Администратор создаётся командой:

```bash
docker compose exec api python -m app.create_admin admin@example.com admin
```

## Разработка

Нужны PostgreSQL, uv и Node.js.

```bash
cd backend
export DATABASE_URL=postgresql+psycopg://relay@localhost:5432/relay
export JWT_SECRET=local-dev-secret-local-dev-secret-123
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

```bash
cd frontend
npm install
npm run dev
```

Тесты (база `relay_test` очищается):

```bash
cd backend
TEST_DATABASE_URL=postgresql+psycopg://relay@localhost:5432/relay_test uv run pytest
```
