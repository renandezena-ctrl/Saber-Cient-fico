"""Cache Redis com alternativa em memória quando Redis não está disponível."""
import json
import logging
import time
from typing import Any

from .config import get_settings

log = logging.getLogger(__name__)


class Cache:
    def __init__(self) -> None:
        self._redis = None
        self._mem: dict[str, tuple[float, str]] = {}
        self.backend = "memória"

    async def connect(self) -> None:
        url = get_settings().redis_url
        if not url:
            return
        try:
            import redis.asyncio as redis

            client = redis.from_url(url, decode_responses=True)
            await client.ping()
            self._redis = client
            self.backend = "redis"
        except Exception as exc:  # noqa: BLE001
            log.warning("Redis indisponível (%s); usando cache em memória", exc)

    async def get(self, key: str) -> Any | None:
        if self._redis is not None:
            raw = await self._redis.get(key)
            return json.loads(raw) if raw else None
        item = self._mem.get(key)
        if not item or item[0] < time.time():
            self._mem.pop(key, None)
            return None
        return json.loads(item[1])

    async def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        ttl = ttl or get_settings().cache_ttl_seconds
        raw = json.dumps(value, ensure_ascii=False, default=str)
        if self._redis is not None:
            await self._redis.set(key, raw, ex=ttl)
            return
        if len(self._mem) > 5000:
            self._mem.clear()
        self._mem[key] = (time.time() + ttl, raw)


cache = Cache()
