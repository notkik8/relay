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

## Резервная копия и восстановление

```bash
./scripts/backup.sh backups/2026-11-30
```

```bash
./scripts/restore.sh backups/2026-11-30
```

Копия содержит базу и загруженные изображения. На время копирования сервер останавливается.
Восстановление заменяет текущую базу и перед этим спрашивает подтверждение.

## Развёртывание на сервере (HTTPS)

Нужен Linux-сервер с Docker, доменом и открытыми портами 80 и 443.
В `.env` задайте `RELAY_DOMAIN`, новые `POSTGRES_PASSWORD` и `JWT_SECRET`, затем:

```bash
docker compose --profile https up -d --build
```

Сертификат Caddy получает сам. Обновление программы выполняется той же командой:
данные лежат в томах Docker, изменения базы применяются миграциями.

## Проверка нагрузки

Только на отдельном стенде, так как создаются тестовые данные:

```bash
RELAY_PORT=8099 docker compose -p relaytest up -d --build
```

```bash
cd backend && uv run --with httpx python ../scripts/load_test.py http://127.0.0.1:8099
```

```bash
RELAY_PORT=8099 docker compose -p relaytest down -v
```
