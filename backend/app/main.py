"""Точка входа серверной части."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.limits import LimitRequests
from app.routers import admin, auth, catalog, collections, feed, items, social, users

app = FastAPI(title="Relay", docs_url="/api/docs", openapi_url="/api/openapi.json")
app.add_middleware(LimitRequests, limit=settings.db_connections)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(collections.router)
app.include_router(items.router)
app.include_router(catalog.router)
app.include_router(feed.router)
app.include_router(social.router)
app.include_router(admin.router)

Path(settings.media_dir).mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=settings.media_dir), name="media")


@app.get("/api/health")
def health():
    return {"status": "ok"}
