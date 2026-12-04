"""Регистрация, вход и профиль."""

from io import BytesIO

from PIL import Image

ANNA = {"email": "anna@example.com", "username": "Anna", "password": "password123"}


def auth_header(client):
    token = client.post("/api/auth/register", json=ANNA).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_register_and_login(client):
    created = client.post("/api/auth/register", json=ANNA)
    assert created.status_code == 201
    assert created.json()["user"]["username"] == "anna"
    assert "password_hash" not in created.json()["user"]

    assert client.post("/api/auth/register", json=ANNA).status_code == 409
    for login in ("anna", "ANNA@example.com"):
        ok = client.post("/api/auth/login", json={"login": login, "password": "password123"})
        assert ok.status_code == 200
    bad = client.post("/api/auth/login", json={"login": "anna", "password": "wrong"})
    assert bad.status_code == 401


def test_invalid_input(client):
    for patch in ({"email": "not-mail"}, {"username": "a b"}, {"password": "short"}):
        assert client.post("/api/auth/register", json=ANNA | patch).status_code == 422


def test_profile(client):
    headers = auth_header(client)
    assert client.get("/api/users/me").status_code == 401
    broken = {"Authorization": "Bearer broken"}
    assert client.get("/api/users/me", headers=broken).status_code == 401

    profile = {"display_name": "Анна", "bio": "Кино и музыка"}
    assert client.patch("/api/users/me", json=profile, headers=headers).status_code == 200
    public = client.get("/api/users/anna").json()
    assert public["display_name"] == "Анна"
    assert "email" not in public


def test_avatar(client):
    headers = auth_header(client)
    picture = BytesIO()
    Image.new("RGB", (10, 10)).save(picture, "PNG")

    def upload(name, data):
        return client.put("/api/users/me/avatar", files={"file": (name, data)}, headers=headers)

    saved = upload("a.png", picture.getvalue())
    assert saved.status_code == 200
    assert client.get(saved.json()["avatar"]).status_code == 200
    assert upload("a.png", b"<script></script>").status_code == 422
    assert upload("a.png", b"0" * (10 * 1024 * 1024 + 1)).status_code == 413
