"""Внешние каталоги: музыка (Deezer) и фильмы (TMDB)."""

import httpx
from fastapi import HTTPException

from app.config import settings

DEEZER = "https://api.deezer.com"
TMDB = "https://api.themoviedb.org/3"
TMDB_IMAGE = "https://image.tmdb.org/t/p/w342"
TIMEOUT = 4  # секунд: по ТЗ поиск должен укладываться в 5
UNAVAILABLE = "Внешний каталог временно недоступен, попробуйте позже"


def fetch(url: str, params: dict | None = None) -> dict:
    """GET-запрос к каталогу. Любой сбой превращается в понятное сообщение."""
    try:
        response = httpx.get(url, params=params, timeout=TIMEOUT)
        response.raise_for_status()
        data = response.json()
    except (httpx.HTTPError, ValueError):
        raise HTTPException(503, UNAVAILABLE) from None
    if "error" in data:  # Deezer сообщает об ошибке с кодом 200
        raise HTTPException(503, UNAVAILABLE)
    return data


def tmdb(path: str, **params) -> dict:
    if not settings.tmdb_api_key:
        raise HTTPException(503, "Каталог фильмов не настроен")
    params |= {"api_key": settings.tmdb_api_key, "language": "ru-RU"}
    return fetch(f"{TMDB}{path}", params)


def track_info(track: dict) -> dict:
    return {
        "external_id": str(track["id"]),
        "title": track["title"],
        "creator": track["artist"]["name"],
        "cover_url": track.get("album", {}).get("cover_medium"),
        "source_url": track.get("link"),
    }


def movie_info(movie: dict) -> dict:
    poster = movie.get("poster_path")
    year = (movie.get("release_date") or "")[:4]
    directors = [
        p["name"] for p in movie.get("credits", {}).get("crew", []) if p["job"] == "Director"
    ]
    return {
        "external_id": str(movie["id"]),
        "title": f"{movie['title']} ({year})" if year else movie["title"],
        "creator": ", ".join(directors)[:300],
        "cover_url": f"{TMDB_IMAGE}{poster}" if poster else None,
        "source_url": f"https://www.themoviedb.org/movie/{movie['id']}",
    }


def search(item_type: str, query: str) -> list[dict]:
    if item_type == "track":
        found = fetch(f"{DEEZER}/search", {"q": query, "limit": 20})["data"]
        return [track_info(t) for t in found]
    return [movie_info(m) for m in tmdb("/search/movie", query=query)["results"][:20]]


def get_details(item_type: str, external_id: str) -> dict:
    """Сведения берутся из каталога на сервере: клиент присылает только номер."""
    if item_type == "track":
        return track_info(fetch(f"{DEEZER}/track/{external_id}"))
    return movie_info(tmdb(f"/movie/{external_id}", append_to_response="credits"))


def track_preview(external_id: str) -> str:
    """Ссылки на фрагменты Deezer быстро устаревают, поэтому берутся при каждом запуске."""
    url = fetch(f"{DEEZER}/track/{external_id}").get("preview")
    if not url:
        raise HTTPException(404, "У этого трека нет фрагмента")
    return url
