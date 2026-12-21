import asyncio
import time
from datetime import date, timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..cache import cache
from ..categories import BY_SLUG, CATEGORIES
from ..connectors.base import NotConfigured
from ..connectors.registry import BY_ID, CONNECTORS
from ..db import SavedReference, SearchHistory, SessionLocal, SourceCheck, get_session
from ..models import Record, SearchQuery, SearchResponse
from ..services import ai
from ..services.citations import STYLES, format_reference, to_bibtex, to_ris
from ..services.index import search_index
from ..services.search import _error_message, federated_search

router = APIRouter(prefix="/api")

FEATURED = [
    {"q": "nanopartículas lipídicas sólidas", "categoria": "nanotecnologia"},
    {"q": "machine learning drug discovery", "categoria": "ia-na-ciencia"},
    {"q": "amorphous solid dispersion solubility", "categoria": "tecnologia-farmaceutica"},
    {"q": "antimicrobial resistance new antibiotics", "categoria": "farmacologia"},
    {"q": "quality by design pharmaceutical", "categoria": "industria-farmaceutica"},
    {"q": "HPLC method validation", "categoria": "quimica-analitica"},
]


# ------------------------------------------------------------------ catálogo
@router.get("/categories")
async def categories():
    return CATEGORIES


@router.get("/categories/{slug}")
async def category(slug: str):
    if slug not in BY_SLUG:
        raise HTTPException(404, "Categoria não encontrada")
    return BY_SLUG[slug]


@router.get("/sources")
async def sources(session: AsyncSession = Depends(get_session)):
    sub = select(SourceCheck.source, func.max(SourceCheck.id).label("mid")).group_by(SourceCheck.source).subquery()
    rows = (await session.execute(select(SourceCheck).join(sub, SourceCheck.id == sub.c.mid))).scalars().all()
    last = {r.source: r for r in rows}
    out = []
    for c in CONNECTORS:
        info = c.info()
        chk = last.get(c.id)
        info["last_check"] = ({"ok": chk.ok, "status": chk.status, "latency_ms": chk.latency_ms, "results": chk.results,
                               "message": chk.message, "checked_at": chk.checked_at.isoformat()} if chk else None)
        info["external_search_example"] = c.external_search_url("aspirin")
        out.append(info)
    return out


async def _test_one(cid: str) -> dict:
    c = BY_ID[cid]
    start = time.monotonic()
    if c.link_only:
        res = {"source": cid, "ok": False, "status": "sem API oficial", "results": 0, "latency_ms": 0, "message": c.via}
    else:
        try:
            recs = await asyncio.wait_for(c._search(SearchQuery(q=c.health_query, limit=2)) if c.configured() else c.search(SearchQuery(q=c.health_query, limit=2)), 30)
            ok = len(recs) > 0
            res = {"source": cid, "ok": ok, "status": "integrada" if ok else "sem resultados", "results": len(recs),
                   "message": f"Exemplo: {recs[0].title[:120]}" if recs else "A API respondeu, mas sem registros para a consulta de teste."}
        except NotConfigured as exc:
            res = {"source": cid, "ok": False, "status": "não configurada", "results": 0, "message": f"Defina {exc} no .env"}
        except Exception as exc:  # noqa: BLE001
            res = {"source": cid, "ok": False, "status": "falha", "results": 0, "message": _error_message(exc)}
        res["latency_ms"] = int((time.monotonic() - start) * 1000)
    async with SessionLocal() as s:
        s.add(SourceCheck(source=cid, ok=res["ok"], status=res["status"], latency_ms=res["latency_ms"], results=res["results"], message=res["message"]))
        await s.commit()
    return res


@router.post("/sources/test")
async def test_all():
    return await asyncio.gather(*(_test_one(c.id) for c in CONNECTORS))


@router.post("/sources/{cid}/test")
async def test_source(cid: str):
    if cid not in BY_ID:
        raise HTTPException(404, "Fonte desconhecida")
    return await _test_one(cid)


# ------------------------------------------------------------------ busca
async def _after_search(q: SearchQuery, resp: SearchResponse) -> None:
    await search_index.index_records(resp.records)
    async with SessionLocal() as s:
        s.add(SearchHistory(query=q.q[:1000], field=q.field, total_unique=resp.total_unique,
                            filters={"year_from": q.year_from, "year_to": q.year_to, "category": q.category, "sources": q.sources}))
        await s.commit()


@router.post("/search", response_model=SearchResponse)
async def search(q: SearchQuery, background: BackgroundTasks):
    if not q.q.strip():
        raise HTTPException(422, "Informe um termo de busca")
    resp = await federated_search(q)
    background.add_task(_after_search, q, resp)
    return resp


@router.get("/search/local")
async def local_search(q: str, size: int = 20):
    if not search_index.enabled:
        raise HTTPException(503, "Índice OpenSearch não configurado (OPENSEARCH_URL)")
    return await search_index.search(q, size)


@router.get("/recent")
async def recent(category: str | None = None, limit: int = Query(8, le=20)):
    key = f"recent:{category}:{limit}:{date.today()}"
    if (c := await cache.get(key)) is not None:
        return c
    cat = BY_SLUG.get(category or "")
    # Campo temático do OpenAlex (Farmacologia/Farmacêutica = 30, Química = 16); termos refinam categorias amplas
    search = " OR ".join(f'"{t}"' for t in cat.terms) if cat and cat.slug in ("ia-na-ciencia", "nanotecnologia", "toxicologia", "farmacia") else None
    fields = cat.openalex_fields if cat else [30, 16]
    today = date.today()
    recs = await BY_ID["openalex"].recent(search, (today - timedelta(days=45)).isoformat(), today.isoformat(), limit, fields)
    data = {"fonte": "OpenAlex", "records": [r.model_dump() for r in recs]}
    await cache.set(key, data, 6 * 3600)
    return data


@router.get("/featured")
async def featured(session: AsyncSession = Depends(get_session)):
    rows = (await session.execute(select(SearchHistory.query, func.count().label("n")).group_by(SearchHistory.query)
                                  .order_by(desc("n")).limit(8))).all()
    return {"destaques": FEATURED, "mais_pesquisadas": [{"q": r[0], "vezes": r[1]} for r in rows]}


@router.get("/history")
async def history(session: AsyncSession = Depends(get_session), limit: int = 30):
    rows = (await session.execute(select(SearchHistory).order_by(desc(SearchHistory.id)).limit(limit))).scalars().all()
    return [{"q": r.query, "field": r.field, "filters": r.filters, "total": r.total_unique, "at": r.created_at.isoformat()} for r in rows]


# ------------------------------------------------------------------ referências
class RecordsIn(BaseModel):
    records: list[Record] = Field(min_length=1, max_length=50)


class FormatIn(RecordsIn):
    style: str = "abnt"


@router.post("/references/format")
async def references_format(body: FormatIn):
    if body.style not in STYLES:
        raise HTTPException(422, f"Estilos: {', '.join(STYLES)}")
    return [format_reference(r, body.style) for r in body.records]


@router.post("/references/export", response_class=PlainTextResponse)
async def references_export(body: RecordsIn, format: str = "ris"):
    if format == "ris":
        return PlainTextResponse(to_ris(body.records), media_type="application/x-research-info-systems")
    if format == "bibtex":
        return PlainTextResponse(to_bibtex(body.records), media_type="application/x-bibtex")
    raise HTTPException(422, "Formatos: ris, bibtex")


class SaveIn(BaseModel):
    record: Record
    collection: str = "Minha biblioteca"
    note: str | None = None


@router.get("/library")
async def library(session: AsyncSession = Depends(get_session), collection: str | None = None):
    stmt = select(SavedReference).order_by(desc(SavedReference.id))
    if collection:
        stmt = stmt.where(SavedReference.collection == collection)
    rows = (await session.execute(stmt)).scalars().all()
    return [{"id": r.id, "collection": r.collection, "note": r.note, "record": r.record, "created_at": r.created_at.isoformat()} for r in rows]


@router.post("/library")
async def library_add(body: SaveIn, session: AsyncSession = Depends(get_session)):
    key = body.record.key or body.record.doi or body.record.title
    exists = (await session.execute(select(SavedReference).where(SavedReference.record_key == key,
                                                                 SavedReference.collection == body.collection))).scalar_one_or_none()
    if exists:
        return {"id": exists.id, "duplicado": True}
    ref = SavedReference(collection=body.collection, record_key=key, record=body.record.model_dump(), note=body.note)
    session.add(ref)
    await session.commit()
    return {"id": ref.id, "duplicado": False}


@router.delete("/library/{rid}")
async def library_delete(rid: int, session: AsyncSession = Depends(get_session)):
    await session.execute(delete(SavedReference).where(SavedReference.id == rid))
    await session.commit()
    return {"ok": True}


# ------------------------------------------------------------------ IA
class TopicIn(BaseModel):
    topic: str = Field(min_length=2, max_length=500)


class TermIn(BaseModel):
    term: str = Field(min_length=2, max_length=200)


class TrendIn(BaseModel):
    q: str = Field(min_length=2, max_length=500)
    year_from: int | None = None
    year_to: int | None = None


class ReviewIn(RecordsIn):
    question: str | None = None


@router.get("/ai/status")
async def ai_status():
    return {"llm": ai.llm_available(), "modelo": ai.get_settings().ai_model if ai.llm_available() else None}


@router.post("/ai/strategy")
async def ai_strategy(body: TopicIn):
    return await ai.search_strategy(body.topic)


@router.post("/ai/synonyms")
async def ai_synonyms(body: TermIn):
    return await ai.synonyms(body.term)


@router.post("/ai/keywords")
async def ai_keywords(body: TopicIn):
    return await ai.keyword_suggestions(body.topic)


@router.post("/ai/trends")
async def ai_trends(body: TrendIn):
    return await ai.trends(body.q, body.year_from, body.year_to)


@router.post("/ai/summarize")
async def ai_summarize(body: RecordsIn):
    return await ai.summarize(body.records)


@router.post("/ai/compare")
async def ai_compare(body: RecordsIn):
    if len(body.records) < 2:
        raise HTTPException(422, "Selecione ao menos 2 publicações")
    return await ai.compare(body.records)


@router.post("/ai/critical")
async def ai_critical(body: RecordsIn):
    return await ai.critical_analysis(body.records)


@router.post("/ai/review")
async def ai_review(body: ReviewIn):
    return await ai.review_support(body.records, body.question)
