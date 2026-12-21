"""Índice OpenSearch dos documentos já recuperados (busca local, rápida e offline)."""
import json
import logging

import httpx

from ..config import get_settings
from ..models import Record

log = logging.getLogger(__name__)

MAPPING = {
    "settings": {"analysis": {"analyzer": {"folded": {"tokenizer": "standard", "filter": ["lowercase", "asciifolding"]}}}},
    "mappings": {"properties": {
        "title": {"type": "text", "analyzer": "folded"}, "abstract": {"type": "text", "analyzer": "folded"},
        "authors": {"type": "text", "analyzer": "folded"}, "keywords": {"type": "text", "analyzer": "folded", "fields": {"raw": {"type": "keyword"}}},
        "journal": {"type": "text", "fields": {"raw": {"type": "keyword"}}}, "year": {"type": "integer"},
        "doi": {"type": "keyword"}, "pmid": {"type": "keyword"}, "doc_type": {"type": "keyword"},
        "sources": {"type": "object", "enabled": False}, "record": {"type": "object", "enabled": False},
    }},
}


class SearchIndex:
    def __init__(self) -> None:
        self.enabled = False
        self.url = get_settings().opensearch_url
        self.index = get_settings().opensearch_index

    async def connect(self) -> None:
        if not self.url:
            return
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.head(f"{self.url}/{self.index}")
                if r.status_code == 404:
                    (await c.put(f"{self.url}/{self.index}", json=MAPPING)).raise_for_status()
            self.enabled = True
        except Exception as exc:  # noqa: BLE001
            log.warning("OpenSearch indisponível (%s); índice local desativado", exc)

    async def index_records(self, records: list[Record]) -> None:
        if not self.enabled or not records:
            return
        lines = []
        for r in records:
            lines.append(json.dumps({"index": {"_index": self.index, "_id": r.key}}))
            lines.append(json.dumps({"title": r.title, "abstract": r.abstract, "authors": r.authors, "keywords": r.keywords,
                                     "journal": r.journal, "year": r.year, "doi": r.doi, "pmid": r.pmid, "doc_type": r.doc_type,
                                     "record": r.model_dump()}, ensure_ascii=False, default=str))
        try:
            async with httpx.AsyncClient(timeout=15) as c:
                await c.post(f"{self.url}/_bulk", content="\n".join(lines) + "\n", headers={"Content-Type": "application/x-ndjson"})
        except Exception as exc:  # noqa: BLE001
            log.warning("Falha ao indexar: %s", exc)

    async def search(self, q: str, size: int = 20) -> dict:
        body = {"size": size, "query": {"multi_match": {"query": q, "fields": ["title^3", "keywords^2", "abstract", "authors", "journal"]}},
                "aggs": {"anos": {"terms": {"field": "year", "size": 30}}, "tipos": {"terms": {"field": "doc_type"}}}}
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.post(f"{self.url}/{self.index}/_search", json=body)
            r.raise_for_status()
            d = r.json()
        return {"total": d["hits"]["total"]["value"], "records": [h["_source"]["record"] for h in d["hits"]["hits"]],
                "aggregations": {k: v["buckets"] for k, v in d.get("aggregations", {}).items()}}

    async def count(self) -> int | None:
        if not self.enabled:
            return None
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                return (await c.get(f"{self.url}/{self.index}/_count")).json().get("count")
        except Exception:  # noqa: BLE001
            return None


search_index = SearchIndex()
