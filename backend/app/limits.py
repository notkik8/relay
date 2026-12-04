"""Ограничение числа одновременно обрабатываемых запросов."""

import asyncio


class LimitRequests:
    """Пропускает не больше `limit` запросов сразу, остальные ждут в очереди.

    Каждый запрос занимает одно соединение с базой. Если пустить запросов больше,
    чем соединений, они начинают ждать друг друга и падают по таймауту.
    """

    def __init__(self, app, limit: int):
        self.app = app
        self.slots = asyncio.Semaphore(limit)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        async with self.slots:
            await self.app(scope, receive, send)
