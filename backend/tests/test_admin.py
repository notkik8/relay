"""Панель администратора."""

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.database import engine
from app.models import User
from tests.test_collections import add_link, create, register


def make_admin(client):
    headers = register(client, "admin")
    with Session(engine) as db:
        db.execute(update(User).where(User.username == "admin").values(role="admin"))
        db.commit()
    return headers


def user_id(client, headers):
    return client.get("/api/users/me", headers=headers).json()["id"]


REASON = {"reason": "нарушение правил"}


def test_only_admin(client):
    boris = register(client, "boris")
    for path in ("users", "users/1", "reports", "log", "stats"):
        assert client.get(f"/api/admin/{path}").status_code == 401
        assert client.get(f"/api/admin/{path}", headers=boris).status_code == 403


def test_block_and_delete_user(client):
    admin, boris = make_admin(client), register(client, "boris")
    slug = create(client, boris, visibility="public")
    add_link(client, boris, slug, "кадр")
    boris_id = user_id(client, boris)

    url = f"/api/admin/users/{boris_id}"
    assert client.get(url, headers=admin).json()["collections"][0]["slug"] == slug
    assert client.post(f"{url}/block", json={"reason": " "}, headers=admin).status_code == 422
    assert client.post(f"{url}/block", json=REASON, headers=admin).status_code == 204
    assert client.get("/api/users/me", headers=boris).status_code == 401
    assert client.get(f"/api/collections/{slug}").status_code == 404
    login = {"login": "boris", "password": "password123"}
    assert client.post("/api/auth/login", json=login).status_code == 403
    assert client.delete(f"{url}/block", headers=admin).status_code == 204
    assert client.get(f"/api/collections/{slug}").status_code == 200

    own = f"/api/admin/users/{user_id(client, admin)}"
    assert client.post(f"{own}/delete", json=REASON, headers=admin).status_code == 403
    assert client.post(f"{url}/delete", json=REASON, headers=admin).status_code == 204
    stats = client.get("/api/admin/stats", headers=admin).json()
    assert stats["users"] == 1 and stats["collections"] == 0 and stats["images"] == 0
    assert client.get("/api/admin/log", headers=admin).json()[0]["reason"] == REASON["reason"]


def test_reports_and_moderation(client):
    admin, anna, boris = make_admin(client), register(client, "anna"), register(client, "boris")
    slug = create(client, boris, visibility="public")
    comments = f"/api/collections/{slug}/comments"
    comment = client.post(comments, json={"text": "ругань"}, headers=anna).json()["id"]
    client.post("/api/reports", json={"comment_id": comment} | REASON, headers=boris)
    client.post("/api/reports", json={"collection": slug} | REASON, headers=anna)

    def open_reports():
        return client.get("/api/admin/reports", headers=admin).json()

    assert {r["author"] for r in open_reports()} == {"anna", "boris"}
    hide = f"/api/admin/comments/{comment}/hide"
    assert client.post(hide, json=REASON, headers=admin).status_code == 204
    assert client.get(comments).json() == []
    assert client.get(comments, headers=admin).json()[0]["is_hidden"]
    assert len(open_reports()) == 1  # жалоба на комментарий закрылась

    url = f"/api/admin/collections/{slug}"
    assert client.post(f"{url}/hide", json=REASON, headers=admin).status_code == 204
    assert client.get(f"/api/collections/{slug}").status_code == 404
    assert client.get("/api/feed").json() == []
    assert client.get(f"/api/collections/{slug}", headers=boris).json()["is_hidden"]
    assert client.delete(f"{url}/hide", headers=admin).status_code == 204
    assert client.post(f"{url}/delete", json=REASON, headers=admin).status_code == 204

    resolved = client.get("/api/admin/reports?status=resolved", headers=admin).json()
    assert len(resolved) == 2
    verdict = {"status": "rejected"}
    report = f"/api/admin/reports/{resolved[0]['id']}"
    assert client.post(report, json=verdict, headers=admin).status_code == 204
