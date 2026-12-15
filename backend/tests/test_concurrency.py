"""Одновременные изменения одной подборки и список «Мои подборки» после скрытия."""

import threading

from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Item
from tests.test_collections import add_link, create, register, titles
from fastapi.testclient import TestClient
from app.main import app


def run_parallel(calls):
    barrier = threading.Barrier(2, timeout=1.5)

    def before_flush(session, ctx, inst):
        try:
            barrier.wait()
        except threading.BrokenBarrierError:
            pass

    event.listen(Session, "before_flush", before_flush)
    out = [None, None]
    try:
        ts = [threading.Thread(target=lambda i=i: out.__setitem__(i, calls[i]())) for i in range(2)]
        [t.start() for t in ts]
        [t.join() for t in ts]
    finally:
        event.remove(Session, "before_flush", before_flush)
    return out


def test_two_reorders(client):
    h = register(client, "owner")
    slug = create(client, h)
    a, b, c, d = [add_link(client, h, slug, t) for t in "ABCD"]
    c1, c2 = TestClient(app), TestClient(app)
    r = run_parallel([
        lambda: c1.put(f"/api/collections/{slug}/order", json={"item_ids": [b, a, c, d]}, headers=h).status_code,
        lambda: c2.put(f"/api/collections/{slug}/order", json={"item_ids": [a, b, d, c]}, headers=h).status_code,
    ])
    res = "".join(titles(client, h, slug))
    assert res in ("BACD", "ABDC")


def test_two_adds(client):
    h = register(client, "owner")
    slug = create(client, h)
    add_link(client, h, slug, "A")
    c1, c2 = TestClient(app), TestClient(app)
    run_parallel([lambda: add_link(c1, h, slug, "E"), lambda: add_link(c2, h, slug, "F")])
    with Session(engine) as s:
        pos = sorted(s.scalars(select(Item.position)))
    assert len(set(pos)) == len(pos)


def test_hidden_not_in_mine(client):
    from tests.test_admin import make_admin
    owner, co = register(client, "owner"), register(client, "coauthor")
    slug = create(client, owner)
    assert client.post(f"/api/collections/{slug}/collaborators", json={"username": "coauthor"}, headers=owner).status_code == 204
    assert len(client.get("/api/collections/mine", headers=co).json()) == 1
    admin = make_admin(client)
    assert client.post(f"/api/admin/collections/{slug}/hide", json={"reason": "Нарушение правил"}, headers=admin).status_code == 204
    assert client.get("/api/collections/mine", headers=co).json() == []
    assert len(client.get("/api/collections/mine", headers=owner).json()) == 1
