"""Semantic Scholar Academic Graph API — https://api.semanticscholar.org/api-docs/graph"""
from ..models import Record, SearchQuery
from ..textutil import clean_list, norm_doi, plain_terms
from .base import Connector

API = "https://api.semanticscholar.org/graph/v1"
FIELDS = "title,authors,abstract,year,venue,externalIds,url,journal,fieldsOfStudy,openAccessPdf,publicationTypes,citationCount"


class SemanticScholar(Connector):
    id = "semanticscholar"
    name = "Semantic Scholar"
    description = "Motor de busca acadêmico do Allen Institute for AI com mais de 200 milhões de artigos."
    homepage = "https://www.semanticscholar.org/"
    api_docs = "https://api.semanticscholar.org/api-docs/graph"
    terms_url = "https://www.semanticscholar.org/product/api/license"
    optional_key_env = ["SEMANTIC_SCHOLAR_API_KEY"]
    rate_per_second = 0.9  # pool compartilhado sem chave: ~1 req/s

    def headers(self) -> dict:
        k = self.settings.semantic_scholar_api_key
        return {"x-api-key": k} if k else {}

    async def _search(self, query: SearchQuery) -> list[Record]:
        if query.field in ("doi", "pmid"):
            pid = f"DOI:{norm_doi(query.q) or query.q.strip()}" if query.field == "doi" else f"PMID:{query.q.strip()}"
            r = await self.get(f"{API}/paper/{pid}", params={"fields": FIELDS}, headers=self.headers())
            return self.parse({"data": [r.json()]})
        q = plain_terms(query.q)
        terms = self.cat_terms(query)
        if terms:
            q += " " + terms[0]
        p = {"query": q, "limit": query.limit, "fields": FIELDS}
        if query.year_from or query.year_to:
            p["year"] = f"{query.year_from or ''}-{query.year_to or ''}"
        r = await self.get(f"{API}/paper/search", params=p, headers=self.headers())
        return self.parse(r.json())

    def parse(self, data: dict) -> list[Record]:
        out = []
        for d in data.get("data") or []:
            ext = d.get("externalIds") or {}
            url = d.get("url")
            pts = d.get("publicationTypes") or []
            out.append(Record(
                title=d.get("title") or "", authors=[a.get("name") for a in d.get("authors") or [] if a.get("name")],
                abstract=d.get("abstract"), doi=norm_doi(ext.get("DOI")), pmid=ext.get("PubMed"),
                pmcid=f"PMC{ext['PubMedCentral']}" if ext.get("PubMedCentral") else None,
                journal=(d.get("journal") or {}).get("name") or d.get("venue") or None, year=d.get("year"),
                keywords=clean_list(d.get("fieldsOfStudy") or []), url=url,
                open_access=bool(d.get("openAccessPdf")),
                other_ids={k: v for k, v in {"s2": d.get("paperId"), "cited_by": str(d["citationCount"]) if d.get("citationCount") is not None else None,
                                              "oa_url": (d.get("openAccessPdf") or {}).get("url")}.items() if v},
                doc_type="revisão" if "Review" in pts else ("ensaio clínico" if "ClinicalTrial" in pts else "artigo"),
                sources=self.hit(url, d.get("paperId")),
            ))
        return out
