"""Modelos de dados trocados pela API."""
from typing import Literal

from pydantic import BaseModel, Field

SearchField = Literal[
    "all", "title", "author", "doi", "pmid", "affiliation", "journal", "molecule", "subject"
]


class SourceHit(BaseModel):
    source: str  # id do conector
    source_name: str
    url: str | None = None
    native_id: str | None = None


class Record(BaseModel):
    title: str
    authors: list[str] = Field(default_factory=list)
    abstract: str | None = None
    doi: str | None = None
    pmid: str | None = None
    pmcid: str | None = None
    other_ids: dict[str, str] = Field(default_factory=dict)  # nct, chembl, cid, patente...
    journal: str | None = None
    year: int | None = None
    publisher: str | None = None
    keywords: list[str] = Field(default_factory=list)
    url: str | None = None
    doc_type: str = "artigo"  # artigo, tese, ensaio clínico, composto, patente, revisão...
    open_access: bool | None = None
    language: str | None = None
    sources: list[SourceHit] = Field(default_factory=list)
    score: float = 0.0
    key: str | None = None  # chave de deduplicação


class SearchQuery(BaseModel):
    q: str
    field: SearchField = "all"
    year_from: int | None = None
    year_to: int | None = None
    category: str | None = None
    sources: list[str] | None = None  # None = todas as fontes ativas
    limit: int = Field(default=10, ge=1, le=50)  # por fonte


class SourceResult(BaseModel):
    source: str
    name: str
    status: Literal["ok", "erro", "ignorada", "não configurada", "link externo"]
    count: int = 0
    elapsed_ms: int = 0
    message: str | None = None
    external_url: str | None = None


class SearchResponse(BaseModel):
    query: SearchQuery
    total_raw: int
    total_unique: int
    duplicates_merged: int
    sources: list[SourceResult]
    records: list[Record]
