import json
from typing import Any

import redis.asyncio as redis

from app.config import Settings


class QueueClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client = redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            decode_responses=True,
        )

    async def publish_ingest(self, payload: dict[str, Any]) -> str:
        return await self._client.xadd(self.settings.redis_stream_key, {"payload": json.dumps(payload)})

    async def ping(self) -> bool:
        try:
            return bool(await self._client.ping())
        except Exception:
            return False

    async def close(self) -> None:
        await self._client.aclose()
