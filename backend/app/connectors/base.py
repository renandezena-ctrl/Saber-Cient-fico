"""Contrato comum dos conectores de fontes bibliográficas."""
from __future__ import annotations

import hashlib
import json
from abc import ABC, abstractmethod
from typing import ClassVar, Literal

import httpx

from ..cache import cache
from ..categories import category_terms
from ..config import Settings, get_settings
from ..http import RateLimiter, client, limited_get
from ..models import Record, SearchQuery, SourceHit

Access = Literal["aberta", "chave gratuita", "credencial institucional", "sem API oficial"]


class NotConfigured(Exception):
    """A fonte exige credencial que não foi informada."""


class Connector(ABC):
    id: ClassVar[str]
    name: ClassVar[str]
    description: ClassVar[str]
    homepage: ClassVar[str]
    api_docs: ClassVar[str]
    content: ClassVar[str] = "artigos"
    access: ClassVar[Access] = "aberta"
    via: ClassVar[str | None] = None  # quando a integração passa por outra API oficial
    terms_url: ClassVar[str | None] = None
    rate_per_second: ClassVar[float] = 5.0
    key_env: ClassVar[list[str]] = []  # variáveis obrigatórias
    optional_key_env: ClassVar[list[str]] = []
    health_query: ClassVar[str] = "aspirin"
    default_enabled: ClassVar[bool] = True  # entra no "pesquisar em todas as bases"
    link_only: ClassVar[bool] = False  # sem API pública: apenas link para a busca oficial

    def __init__(self) -> None:
        self.limiter = RateLimiter(self.rate_per_second)

    @property
    def settings(self) -> Settings:
        return get_settings()

    def configured(self) -> bool:
        return all(getattr(self.settings, k.lower(), None) for k in self.key_env)

    def external_search_url(self, q: str) -> str | None:
        return None

    async def get(self, url: str, **kw) -> httpx.Response:
        return await limited_get(self.limiter, url, **kw)

    async def post(self, url: str, **kw) -> httpx.Response:
        await self.limiter.wait()
        r = await client().post(url, **kw)
        r.raise_for_status()
        return r

    async def search(self, query: SearchQuery) -> list[Record]:
        if not self.configured():
            raise NotConfigured(", ".join(self.key_env))
        key = "src:" + self.id + ":" + hashlib.sha256(
            json.dumps(query.model_dump(exclude={"sources"}), sort_keys=True).encode()
        ).hexdigest()
        cached = await cache.get(key)
        if cached is not None:
            return [Record(**r) for r in cached]
        records = await self._search(query)
        for r in records:
            if not r.sources:
                r.sources = [SourceHit(source=self.id, source_name=self.name, url=r.url)]
        await cache.set(key, [r.model_dump() for r in records])
        return records

    @abstractmethod
    async def _search(self, query: SearchQuery) -> list[Record]: ...

    # utilidades -----------------------------------------------------------
    def hit(self, url: str | None, native_id: str | None = None) -> list[SourceHit]:
        return [SourceHit(source=self.id, source_name=self.name, url=url, native_id=native_id)]

    @staticmethod
    def cat_terms(query: SearchQuery) -> list[str]:
        return category_terms(query.category)

    def info(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "homepage": self.homepage,
            "api_docs": self.api_docs,
            "terms_url": self.terms_url,
            "content": self.content,
            "access": self.access,
            "via": self.via,
            "configured": self.configured(),
            "requires": self.key_env,
            "optional_keys": self.optional_key_env,
            "default_enabled": self.default_enabled,
            "link_only": self.link_only,
            "rate_per_second": self.rate_per_second,
        }
