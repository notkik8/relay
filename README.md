# Relay

Relay — сервис персональных подборок из музыки, фильмов и изображений. Главная страница показывает публичные подборки. Пользователи собирают свои доски, подписываются на авторов, комментируют и редактируют подборки вместе.

## Запуск

```bash
docker compose up -d --build --wait
```

Откройте [Relay](http://127.0.0.1:8080).

### Аккаунты

Для регистрации нужны уникальный ник, пароль от 15 символов и проверка Cloudflare Turnstile. После регистрации Relay показывает одноразовый код восстановления. Сохраните его, чтобы можно было сменить пароль. В профиле можно указать имя, добавить аватар и описание. Вход выполняется по нику и паролю.

Для публичной регистрации создайте [виджет Turnstile](https://developers.cloudflare.com/turnstile/get-started/) для домена сайта. Укажите `TURNSTILE_SITE_KEY`, `TURNSTILE_SECRET_KEY` и HTTPS-адрес сайта в `RELAY_PUBLIC_URL` в серверном `.env`. Без пары ключей регистрация закрыта.

Для локальной проверки регистрации используйте тестовые ключи Cloudflare.

```bash
TURNSTILE_SITE_KEY=1x00000000000000000000AA \
TURNSTILE_SECRET_KEY=1x0000000000000000000000000000000AA \
  docker compose up -d --build --wait
```

### Демонстрационные данные

Для просмотра с тестовыми подборками и каталогом без внешних API запустите:

```bash
CATALOG_DEMO=true SEED_DEMO=true docker compose up -d --build --wait
```

### Рабочие каталоги и HTTPS

Скопируйте `.env.example` в `.env` при первом запуске. Для живых каталогов оставьте `CATALOG_DEMO=false` и задайте `TMDB_API_KEY`. Deezer использует публичный API. Чтобы использовать живой Deezer и тестовые фильмы, задайте `TMDB_DEMO=true`. Документация API Relay доступна на `/api/docs`, схема на `/api/v1/openapi.json`.

На Linux-стенде укажите `RELAY_DOMAIN` с DNS-записью на сервер, уникальный `POSTGRES_PASSWORD` из URL-безопасных символов и `SECURE_COOKIES=true`. Затем запустите профиль HTTPS.

```bash
docker compose --profile https up -d --build --wait
docker compose logs api https
```

Caddy получает сертификат при доступных портах 80 и 443. Порт 8080 предназначен для локального HTTP. База и том файлов доступны сервисам внутри Compose.

Для входа в панель модерации создайте администратора интерактивной командой и авторизуйтесь обычной формой входа.

```bash
docker compose exec api python -m app.seed admin relayadmin
```

### Локальная разработка

Потребуются PostgreSQL, Python 3.12 с uv и Node.js. Задайте `DATABASE_URL` для локальной БД. Из `backend/` выполните:

```bash
uv sync --locked
uv run alembic upgrade head
uv run python -m app.seed demo
CATALOG_DEMO=true uv run uvicorn app.main:app --reload
```

Из `frontend/` выполните `npm ci` и `npm run dev`. Vite проксирует API на `127.0.0.1:8000`. Для проверки регистрации в Vite укажите `RELAY_PUBLIC_URL=http://localhost:5173` и тестовые ключи Turnstile при запуске бэкенда.

### Резервная копия

Копия включает дамп PostgreSQL и том изображений. Команда приостанавливает API на период копирования. Восстановление запускайте с новым именем проекта и свободным HTTP-портом.

```bash
./scripts/backup.sh ./backups/relay-01
COMPOSE_PROJECT_NAME=relay-restore RELAY_HTTP_PORT=8081 ./scripts/restore.sh ./backups/relay-01
```

### Проверки

- Из `frontend/` выполните `npm run lint` и `npm run build`.
- Из `backend/` выполните `uv run ruff check app migrations tests` и `uv run pytest`. Для интеграционных тестов задайте `RELAY_TEST_DATABASE_URL`. Нужна отдельная PostgreSQL и право создавать схемы.
- Добавьте большой набор на изолированном стенде командой `docker compose exec api python -m app.seed demo --large`.
- Из `backend/` запустите `uv run python ../scripts/load.py http://127.0.0.1:8080` на стенде с `CATALOG_DEMO=true` и тестовыми ключами Turnstile. Скрипт регистрирует тестовый аккаунт и выводит p95, максимум и число ошибок для каждой операции.
- Матрица требований, эксплуатация и порядок показа описаны в [материалах курсовой](docs/coursework.md).

Браузерный сценарий можно повторить через Playwright на стенде с `CATALOG_DEMO=true`, `SEED_DEMO=true` и тестовыми ключами Turnstile.

```bash
npm install --prefix /tmp/relay-playwright playwright
/tmp/relay-playwright/node_modules/.bin/playwright install chromium
RELAY_PLAYWRIGHT_DIR=/tmp/relay-playwright/node_modules/playwright \
  node scripts/browser-smoke.mjs http://127.0.0.1:8080 /tmp/relay-smoke
```
