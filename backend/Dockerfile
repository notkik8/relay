FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY . .
ENV PATH="/app/.venv/bin:$PATH"
# Перед запуском применяются миграции: данные при обновлении сохраняются.
# Два рабочих процесса: у каждого свой пул из DB_CONNECTIONS (40) соединений, всего 80 из 100 в PostgreSQL.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2"]
