"""Одновременные изменения одной подборки и список «Мои подборки» после скрытия."""

import threading
import time
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app.database import engine
from app.main import app
from app.models import Item
from tests.test_collections import add_link, create, register, titles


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
    run_parallel(
        [
            lambda: (
                c1.put(
                    f"/api/collections/{slug}/order", json={"item_ids": [b, a, c, d]}, headers=h
                ).status_code
            ),
            lambda: (
                c2.put(
                    f"/api/collections/{slug}/order", json={"item_ids": [a, b, d, c]}, headers=h
                ).status_code
            ),
        ]
    )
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
    assert (
        client.post(
            f"/api/collections/{slug}/collaborators", json={"username": "coauthor"}, headers=owner
        ).status_code
        == 204
    )
    assert len(client.get("/api/collections/mine", headers=co).json()) == 1
    admin = make_admin(client)
    assert (
        client.post(
            f"/api/admin/collections/{slug}/hide",
            json={"reason": "Нарушение правил"},
            headers=admin,
        ).status_code
        == 204
    )
    assert client.get("/api/collections/mine", headers=co).json() == []
    assert len(client.get("/api/collections/mine", headers=owner).json()) == 1


def run_interleaved(first, second, wait=2.0):
    """Первый запрос останавливается перед записью в БД, пока второй не завершится.

    Если второй запрос ждёт блокировку, которую держит первый, первый продолжает
    работу через `wait` секунд, и запросы выполняются по очереди.
    """
    second_done = threading.Event()
    paused = []

    def before_flush(session, ctx, inst):
        if not paused:  # первая запись в БД принадлежит первому запросу
            paused.append(True)
            second_done.wait(wait)

    event.listen(Session, "before_flush", before_flush)
    out = [None, None]
    try:
        t1 = threading.Thread(target=lambda: out.__setitem__(0, first()))
        t1.start()
        time.sleep(0.3)  # первый успел прочитать данные и остановился
        out[1] = second()
        second_done.set()
        t1.join()
    finally:
        event.remove(Session, "before_flush", before_flush)
    return out


def test_move_during_reorder(client):
    """Перенос карточки из подборки, которую в это же время переставляют."""
    h = register(client, "owner")
    source, target = create(client, h), create(client, h)
    a, b = [add_link(client, h, source, t) for t in "AB"]
    [add_link(client, h, target, t) for t in "XY"]
    c1, c2 = TestClient(app), TestClient(app)
    run_interleaved(
        lambda: c1.put(f"/api/collections/{source}/order", json={"item_ids": [b, a]}, headers=h),
        lambda: c2.post(f"/api/items/{b}/move", json={"collection": target}, headers=h),
    )
    assert titles(client, h, target) == ["X", "Y", "B"]
    with Session(engine) as s:
        rows = s.execute(select(Item.collection_id, Item.position)).all()
    assert len(set(rows)) == len(rows)


@pytest.mark.parametrize("whole_collection", [False, True])
def test_save_copy_during_delete(client, whole_collection):
    """Сохранение копии изображения, оригинал или всю подборку которого в это же время удаляют."""
    owner, reader = register(client, "owner"), register(client, "reader")
    source = create(client, owner, visibility="public")
    mine = create(client, reader)
    picture = BytesIO()
    Image.new("RGB", (10, 10)).save(picture, "WEBP")
    item = client.post(
        f"/api/collections/{source}/images",
        files={"file": ("a.webp", picture.getvalue())},
        data={"title": "кадр"},
        headers=owner,
    ).json()
    c1, c2 = TestClient(app), TestClient(app)
    saved, _ = run_interleaved(
        lambda: c1.post(f"/api/items/{item['id']}/save", json={"collection": mine}, headers=reader),
        lambda: c2.delete(
            f"/api/collections/{source}" if whole_collection else f"/api/items/{item['id']}",
            headers=owner,
        ),
    )
    if saved.status_code == 201:
        assert client.get(saved.json()["cover_url"]).status_code == 200
    else:
        assert saved.status_code == 404
