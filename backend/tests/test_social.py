"""Социальные функции."""

from tests.test_collections import add_link, create, register, titles


def test_follow_feed_and_profile(client):
    anna, boris = register(client, "anna"), register(client, "boris")
    public = create(client, boris, visibility="public")
    create(client, boris, visibility="link")

    def slugs(kind, headers=None):
        return [c["slug"] for c in client.get(f"/api/feed?kind={kind}", headers=headers).json()]

    assert slugs("public") == [public]
    assert slugs("following", anna) == [] and slugs("recommended", anna) == [public]
    assert client.get("/api/feed?kind=following").status_code == 401

    for _ in range(2):
        assert client.put("/api/users/boris/follow", headers=anna).status_code == 204
    assert slugs("following", anna) == [public] and slugs("recommended", anna) == []
    profile = client.get("/api/users/boris", headers=anna).json()
    assert profile["followers_count"] == 1 and profile["is_following"]
    assert client.put("/api/users/anna/follow", headers=anna).status_code == 422
    assert client.get("/api/notifications/unread", headers=boris).json() == {"count": 1}
    client.post("/api/notifications/read", headers=boris)
    assert client.get("/api/notifications/unread", headers=boris).json() == {"count": 0}
    client.delete("/api/users/boris/follow", headers=anna)
    assert slugs("following", anna) == []


def test_likes_comments_reports(client):
    anna, boris = register(client, "anna"), register(client, "boris")
    slug = create(client, boris, visibility="public")
    item = add_link(client, boris, slug, "кадр")

    for _ in range(2):
        like = client.put(f"/api/collections/{slug}/like", headers=anna).json()
    assert like == {"liked": True, "likes_count": 1}
    assert client.put(f"/api/items/{item}/like", headers=anna).json()["likes_count"] == 1
    url = f"/api/collections/{slug}/comments"
    comment = client.post(url, json={"text": "Отлично"}, headers=anna).json()
    assert client.post(url, json={"text": "  "}, headers=anna).status_code == 422

    page = client.get(f"/api/collections/{slug}", headers=anna).json()
    assert page["liked"] and page["items"][0]["liked"]
    assert page["likes_count"] == 1 and page["comments_count"] == 1
    assert client.get(url).json()[0]["text"] == "Отлично"

    report = {"comment_id": comment["id"], "reason": "спам"}
    assert client.post("/api/reports", json=report, headers=boris).status_code == 201
    both = report | {"collection": slug}
    assert client.post("/api/reports", json=both, headers=boris).status_code == 422
    # Чужой комментарий удалить нельзя, свой можно.
    assert client.delete(f"/api/comments/{comment['id']}", headers=boris).status_code == 404
    assert client.delete(f"/api/comments/{comment['id']}", headers=anna).status_code == 204
    kinds = {n["type"] for n in client.get("/api/notifications", headers=boris).json()}
    assert kinds == {"like", "comment"}
    assert client.delete(f"/api/collections/{slug}", headers=boris).status_code == 204


def test_save_and_collaborators(client):
    anna, boris = register(client, "anna"), register(client, "boris")
    shared = create(client, boris)
    item = add_link(client, boris, shared, "кадр")
    mine = create(client, anna)
    save = {"collection": mine}
    # Из приватной подборки без приглашения ничего взять нельзя.
    assert client.post(f"/api/items/{item}/save", json=save, headers=anna).status_code == 404

    url = f"/api/collections/{shared}/collaborators"
    assert client.post(url, json={"username": "anna"}, headers=anna).status_code == 404
    assert client.post(url, json={"username": "anna"}, headers=boris).status_code == 204
    add_link(client, anna, shared, "от соавтора")
    assert client.delete(f"/api/collections/{shared}", headers=anna).status_code == 403
    assert client.post(f"/api/items/{item}/save", json=save, headers=anna).status_code == 201
    assert titles(client, anna, mine) == ["кадр"]
    note = client.get("/api/notifications", headers=anna).json()[0]
    assert note["type"] == "invite" and note["collection_slug"] == shared

    assert client.delete(f"{url}/anna", headers=anna).status_code == 204
    assert client.get(f"/api/collections/{shared}", headers=anna).status_code == 404
    assert client.get("/api/notifications", headers=anna).json()[0]["collection_title"] is None


def test_search(client):
    boris = register(client, "boris")
    public = create(client, boris, title="Дождь", visibility="public", tags=["Осень"])
    create(client, boris, title="Секрет", tags=["осенний"])

    found = client.get("/api/search?q=%23осен").json()
    assert [c["slug"] for c in found["collections"]] == [public]
    assert found["tags"] == [{"name": "осень", "collections_count": 1}]
    assert client.get("/api/search?q=бор").json()["users"] == []
    assert client.get("/api/search?q=bor").json()["users"][0]["username"] == "boris"
    assert client.get("/api/search?q=%25").json()["collections"] == []
