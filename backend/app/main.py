"""SABER CIENTÍFICO — API (FastAPI)."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import http
from .cache import cache
from .config import get_settings
from .db import init_db
from .routers.api import router
from .services.index import search_index

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await cache.connect()
    await search_index.connect()
    yield
    await http.close()


app = FastAPI(title="SABER CIENTÍFICO API", description="Todo o conhecimento científico em um só lugar.", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins.split(","), allow_methods=["*"], allow_headers=["*"])
app.include_router(router)


@app.get("/api/health")
async def health():
    s = get_settings()
    return {"status": "ok", "banco": s.database_url.split(":")[0], "cache": cache.backend,
            "indice": "opensearch" if search_index.enabled else "desativado", "documentos_indexados": await search_index.count()}
