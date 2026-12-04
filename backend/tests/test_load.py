"""Много одновременных запросов не должны исчерпывать соединения с базой."""

import asyncio
import time

import httpx

from app.main import app
from tests.test_collections import register


def test_many_simultaneous_requests(client):
    headers = register(client, "anna")

    async def burst():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
            requests = [http.get("/api/feed", headers=headers) for _ in range(200)]
            return await asyncio.gather(*requests, return_exceptions=True)

    started = time.perf_counter()
    responses = asyncio.run(burst())
    assert all(getattr(r, "status_code", None) == 200 for r in responses)
    assert time.perf_counter() - started < 10
