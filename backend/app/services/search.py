"""Orquestra a busca simultânea em todas as bases selecionadas."""
import asyncio
import logging
import time

import httpx

from ..connectors.base import Connector, NotConfigured
from ..connectors.registry import BY_ID, CONNECTORS
from ..models import Record, SearchQuery, SearchResponse, SourceResult
from ..textutil import strip_tags
from .dedup import deduplicate, rank

log = logging.getLogger(__name__)
TIMEOUT = 25.0


def _error_message(exc: Exception) -> str:
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        hint = {401: "credencial inválida", 403: "acesso negado", 404: "nenhum resultado / recurso não encontrado",
                429: "limite de requisições atingido", 400: "consulta não aceita pela fonte"}.get(code, "erro HTTP")
        return f"HTTP {code}: {hint}"
    if isinstance(exc, (httpx.TimeoutException, asyncio.TimeoutError)):
        return "tempo esgotado"
    if isinstance(exc, httpx.HTTPError):
        return f"falha de conexão ({exc.__class__.__name__})"
    return f"{exc.__class__.__name__}: {exc}"[:300]


async def run_connector(c: Connector, query: SearchQuery) -> tuple[SourceResult, list[Record]]:
    start = time.monotonic()
    ext = c.external_search_url(query.q)
    if c.link_only:
        return SourceResult(source=c.id, name=c.name, status="link externo", message=c.via, external_url=ext), []
    try:
        recs = [_clean(r) for r in await asyncio.wait_for(c.search(query), TIMEOUT)]
        ms = int((time.monotonic() - start) * 1000)
        return SourceResult(source=c.id, name=c.name, status="ok", count=len(recs), elapsed_ms=ms, external_url=ext), recs
    except NotConfigured as exc:
        return SourceResult(source=c.id, name=c.name, status="não configurada", message=f"Requer: {exc}", external_url=ext), []
    except Exception as exc:  # noqa: BLE001
        ms = int((time.monotonic() - start) * 1000)
        if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 404:
            return SourceResult(source=c.id, name=c.name, status="ok", count=0, elapsed_ms=ms, external_url=ext), []
        log.warning("Fonte %s falhou: %r", c.id, exc)
        return SourceResult(source=c.id, name=c.name, status="erro", elapsed_ms=ms, message=_error_message(exc), external_url=ext), []


def _clean(r: Record) -> Record:
    """Remove marcação HTML/JATS que algumas fontes incluem em títulos e resumos."""
    r.title = strip_tags(r.title) or r.title
    if r.abstract:
        r.abstract = "\n".join(x for x in (strip_tags(line) for line in r.abstract.split("\n")) if x) or None
    return r


def select_connectors(ids: list[str] | None) -> list[Connector]:
    if ids:
        return [BY_ID[i] for i in ids if i in BY_ID]
    return [c for c in CONNECTORS if c.default_enabled or c.configured()]


async def federated_search(query: SearchQuery) -> SearchResponse:
    connectors = select_connectors(query.sources)
    results = await asyncio.gather(*(run_connector(c, query) for c in connectors))
    # inclui as fontes sem API como links externos, para transparência
    if not query.sources:
        for c in CONNECTORS:
            if c not in connectors:
                results.append(await run_connector(c, query))
    statuses = [r[0] for r in results]
    raw = [rec for _, recs in results for rec in recs]
    unique = rank(deduplicate(raw), query.q)
    return SearchResponse(query=query, total_raw=len(raw), total_unique=len(unique),
                          duplicates_merged=len(raw) - len(unique), sources=statuses, records=unique)
