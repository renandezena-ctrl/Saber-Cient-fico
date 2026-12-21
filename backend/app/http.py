"""Cliente HTTP compartilhado com limitação de taxa por fonte."""
import asyncio
import time

import httpx

from .config import get_settings

_client: httpx.AsyncClient | None = None


def client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        s = get_settings()
        _client = httpx.AsyncClient(
            timeout=s.request_timeout,
            follow_redirects=True,
            headers={"User-Agent": s.user_agent + (f" mailto:{s.contact_email}" if s.contact_email else "")},
        )
    return _client


async def close() -> None:
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


class RateLimiter:
    """Garante um intervalo mínimo entre requisições a uma mesma fonte."""

    def __init__(self, per_second: float) -> None:
        self.interval = 1.0 / per_second
        self._lock = asyncio.Lock()
        self._last = 0.0

    async def wait(self) -> None:
        async with self._lock:
            delta = time.monotonic() - self._last
            if delta < self.interval:
                await asyncio.sleep(self.interval - delta)
            self._last = time.monotonic()


async def limited_get(limiter: "RateLimiter", url: str, **kw) -> httpx.Response:
    """GET respeitando o limite da fonte, com nova tentativa em 429/503 (Retry-After ou recuo)."""
    for attempt in range(3):
        await limiter.wait()
        r = await client().get(url, **kw)
        if r.status_code in (429, 503) and attempt < 2:
            try:
                delay = min(float(r.headers.get("Retry-After", "")), 10.0)
            except ValueError:
                delay = 1.5 * (attempt + 1)
            await asyncio.sleep(delay)
            continue
        break
    r.raise_for_status()
    return r


# O NCBI limita o E-utilities por IP (3 req/s sem chave): o limitador é compartilhado por PubMed, PMC, Cochrane e MeSH.
NCBI_EUTILS = RateLimiter(2.5)
