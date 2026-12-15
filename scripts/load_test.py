"""Проверка времени ответа при 100 одновременных пользователях (п. 5.1.4.1 ТЗ).

Только для отдельного тестового стенда: скрипт создаёт пользователей и подборки.
Запуск из папки backend:
    uv run --with httpx python ../scripts/load_test.py http://127.0.0.1:8099
"""

import asyncio
import random
import sys
import time
from uuid import uuid4

import httpx

USERS = 100
ROUNDS = 5
LIMIT_SECONDS = 2.0


async def timed(results: dict, name: str, request) -> None:
    started = time.perf_counter()
    try:
        ok = (await request).is_success
    except httpx.HTTPError:
        ok = False
    results.setdefault(name, []).append((time.perf_counter() - started, ok))


async def prepare(client: httpx.AsyncClient, number: int) -> tuple[dict, str]:
    """Пользователь с публичной подборкой из 30 изображений."""
    name = f"load_{uuid4().hex[:12]}"
    account = {"email": f"{name}@example.com", "username": name, "password": uuid4().hex}
    response = await client.post("/api/auth/register", json=account)
    response.raise_for_status()
    headers = {"Authorization": f"Bearer {response.json()['token']}"}
    collection = {"title": f"Нагрузка {number}", "visibility": "public"}
    response = await client.post("/api/collections", json=collection, headers=headers)
    response.raise_for_status()
    return headers, response.json()["slug"]


def image(number: int) -> dict:
    return {"type": "image", "url": "https://example.com/a.jpg", "title": f"кадр {number}"}


async def warm_up(client: httpx.AsyncClient) -> None:
    """Заранее открывает по соединению на пользователя, без замера времени.

    Иначе в первые ответы попадает установка 100 соединений TCP и TLS разом,
    то есть время сети, а не обработки запроса.
    """
    responses = await asyncio.gather(*(client.get("/api/health") for _ in range(USERS)))
    for response in responses:
        response.raise_for_status()


async def visitor(client, results, headers, slug, slugs) -> None:
    for number in range(ROUNDS):
        # Пауза имитирует человека, читающего страницу.
        await asyncio.sleep(random.uniform(0.5, 1.5))
        await timed(results, "лента", client.get("/api/feed", headers=headers))
        other = random.choice(slugs)
        await timed(results, "страница", client.get(f"/api/collections/{other}", headers=headers))
        url = f"/api/collections/{slug}/items"
        await timed(results, "добавление", client.post(url, json=image(number), headers=headers))


async def main(base: str) -> None:
    # Открытые при прогреве соединения не должны закрыться до начала замера.
    limits = httpx.Limits(max_connections=USERS, keepalive_expiry=30)
    async with httpx.AsyncClient(base_url=base, timeout=30, limits=limits) as client:
        print("Подготовка данных…")
        people = []
        for number in range(USERS):
            headers, slug = await prepare(client, number)
            for item in range(30):
                url = f"/api/collections/{slug}/items"
                (await client.post(url, json=image(item), headers=headers)).raise_for_status()
            people.append((headers, slug))

        # Большая подборка: 500 элементов (п. 5.1.4.3 ТЗ).
        headers, big = people[0]
        for item in range(30, 500):
            url = f"/api/collections/{big}/items"
            (await client.post(url, json=image(item), headers=headers)).raise_for_status()
        results: dict = {}
        await timed(results, "500 элементов", client.get(f"/api/collections/{big}"))

        print(f"Нагрузка: {USERS} пользователей, {ROUNDS} кругов…")
        slugs = [slug for _, slug in people[1:]]
        await warm_up(client)
        await asyncio.gather(*(visitor(client, results, h, s, slugs) for h, s in people))

    failed = False
    print(f"{'операция':<16}{'запросов':>9}{'p95, с':>9}{'макс, с':>9}{'ошибок':>8}")
    for name, values in results.items():
        times = sorted(t for t, _ in values)
        errors = sum(not ok for _, ok in values)
        p95 = times[max(0, round(len(times) * 0.95) - 1)]
        print(f"{name:<16}{len(times):>9}{p95:>9.2f}{times[-1]:>9.2f}{errors:>8}")
        failed |= errors > 0 or times[-1] > LIMIT_SECONDS
    sys.exit("Требование не выполнено" if failed else 0)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    asyncio.run(main(sys.argv[1]))
