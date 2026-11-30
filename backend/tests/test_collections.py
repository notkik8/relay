"""Подборки и элементы: права, порядок, перенос, теги, каталоги."""

from io import BytesIO

import httpx
from PIL import Image

from app import catalog


def register(client, name):
    data = {"email": f"{name}@example.com", "username": name, "password": "password123"}
    token = client.post("/api/auth/register", json=data).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def create(client, headers, **fields):
    data = {"title": "Осенний вечер"} | fields
    response = client.post("/api/collections", json=data, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["slug"]


def add_link(client, headers, slug, title):
    data = {"type": "image", "url": "https://example.com/a.jpg", "title": title}
    response = client.post(f"/api/collections/{slug}/items", json=data, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def titles(client, headers, slug):
    items = client.get(f"/api/collections/{slug}", headers=headers).json()["items"]
    return [i["title"] for i in items]


def test_visibility_and_rights(client):
    owner, other = register(client, "owner"), register(client, "other")
    private = create(client, owner)
    by_link = create(client, owner, visibility="link")
    public = create(client, owner, visibility="public", tags=["#Осень ", "осень"])

    assert client.get(f"/api/collections/{private}").status_code == 404
    assert client.get(f"/api/collections/{private}", headers=other).status_code == 404
    assert client.get(f"/api/collections/{by_link}").status_code == 200
    assert client.get(f"/api/collections/{public}").json()["tags"] == ["осень"]
    # В профиле видны только публичные подборки.
    assert [c["slug"] for c in client.get("/api/users/owner/collections").json()] == [public]

    url = f"/api/collections/{public}"
    assert client.patch(url, json={"title": "x"}, headers=other).status_code == 403
    assert client.delete(url, headers=other).status_code == 403
    item = add_link(client, owner, public, "a")
    assert client.delete(f"/api/items/{item}", headers=other).status_code == 403
    assert client.post("/api/collections", json={"title": " "}, headers=owner).status_code == 422


def test_order_move_note_delete(client):
    owner = register(client, "owner")
    first, second = create(client, owner), create(client, owner)
    a, b = add_link(client, owner, first, "a"), add_link(client, owner, first, "b")

    url = f"/api/collections/{first}/order"
    assert client.put(url, json={"item_ids": [b, a]}, headers=owner).status_code == 204
    assert titles(client, owner, first) == ["b", "a"]
    assert client.put(url, json={"item_ids": [a]}, headers=owner).status_code == 409

    patch = {"note": "мой кадр", "tags": ["кино"]}
    assert client.patch(f"/api/items/{a}", json=patch, headers=owner).json()["tags"] == ["кино"]

    move = client.post(f"/api/items/{a}/move", json={"collection": second}, headers=owner)
    assert move.status_code == 204
    assert titles(client, owner, second) == ["a"]
    assert client.delete(f"/api/items/{b}", headers=owner).status_code == 204
    assert titles(client, owner, first) == []
    assert client.delete(f"/api/collections/{second}", headers=owner).status_code == 204


def test_upload_is_removed_with_item(client):
    owner = register(client, "owner")
    slug = create(client, owner)
    picture = BytesIO()
    Image.new("RGB", (10, 10)).save(picture, "WEBP")
    item = client.post(
        f"/api/collections/{slug}/images",
        files={"file": ("a.webp", picture.getvalue())},
        data={"title": "кадр"},
        headers=owner,
    ).json()
    assert client.get(item["cover_url"]).status_code == 200
    client.delete(f"/api/items/{item['id']}", headers=owner)
    assert client.get(item["cover_url"]).status_code == 404


def test_catalog(client, monkeypatch):
    owner = register(client, "owner")
    slug = create(client, owner)
    track = {"id": 5, "title": "Song", "artist": {"name": "Band"}, "preview": "https://x/p.mp3"}

    def answer(url, **kwargs):
        body = {"data": [track]} if url.endswith("/search") else track
        return httpx.Response(200, json=body, request=httpx.Request("GET", url))

    monkeypatch.setattr(catalog.httpx, "get", answer)
    found = client.get("/api/catalog/track?q=song", headers=owner).json()
    assert found[0]["creator"] == "Band"
    data = {"type": "track", "external_id": "5"}
    item = client.post(f"/api/collections/{slug}/items", json=data, headers=owner).json()
    assert item["title"] == "Song"
    preview = client.get(f"/api/items/{item['id']}/preview", headers=owner)
    assert preview.json() == {"url": "https://x/p.mp3"}

    def broken(url, **kwargs):
        raise httpx.ConnectError("нет сети")

    monkeypatch.setattr(catalog.httpx, "get", broken)
    assert client.get("/api/catalog/track?q=song", headers=owner).status_code == 503
    # Сама подборка открывается и без каталога.
    assert titles(client, owner, slug) == ["Song"]
