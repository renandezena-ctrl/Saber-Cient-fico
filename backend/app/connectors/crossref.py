"""Crossref REST API — https://api.crossref.org/swagger-ui/index.html

SciELO Brasil é consultado pela mesma API, restrito ao prefixo DOI 10.1590
(registrado pela SciELO/FapUNIFESP no Crossref).
"""
from urllib.parse import quote, quote_plus

from ..models import Record, SearchQuery
from ..textutil import clean_list, norm_doi, plain_terms, strip_tags, to_year
from .base import Connector

API = "https://api.crossref.org"


class Crossref(Connector):
    id = "crossref"
    name = "Crossref"
    description = "Registro oficial de DOIs com metadados de mais de 160 milhões de publicações."
    homepage = "https://www.crossref.org/"
    api_docs = "https://api.crossref.org/swagger-ui/index.html"
    terms_url = "https://www.crossref.org/documentation/retrieve-metadata/rest-api/tips-for-using-the-crossref-rest-api/"
    optional_key_env = ["CONTACT_EMAIL"]
    rate_per_second = 5
    extra_filter: str | None = None

    async def _search(self, query: SearchQuery) -> list[Record]:
        p: dict = {"rows": query.limit}
        if self.settings.contact_email:
            p["mailto"] = self.settings.contact_email
        if query.field == "doi":
            doi = norm_doi(query.q) or query.q.strip()
            r = await self.get(f"{API}/works/{quote(doi, safe='/')}", params={k: v for k, v in p.items() if k == "mailto"})
            return self.parse({"message": {"items": [r.json()["message"]]}})
        q = plain_terms(query.q)
        terms = self.cat_terms(query)
        key = {"author": "query.author", "affiliation": "query.affiliation", "journal": "query.container-title",
               "title": "query.bibliographic"}.get(query.field, "query")
        p[key] = q
        if terms:
            p["query"] = (p.get("query", "") + " " + " ".join(terms)).strip()
        f = []
        if query.year_from:
            f.append(f"from-pub-date:{query.year_from}")
        if query.year_to:
            f.append(f"until-pub-date:{query.year_to}")
        if self.extra_filter:
            f.append(self.extra_filter)
        if f:
            p["filter"] = ",".join(f)
        r = await self.get(f"{API}/works", params=p)
        return self.parse(r.json())

    def parse(self, data: dict) -> list[Record]:
        out = []
        for it in data.get("message", {}).get("items", []):
            doi = norm_doi(it.get("DOI"))
            parts = ((it.get("issued") or {}).get("date-parts") or [[None]])[0]
            authors = []
            for a in it.get("author", []):
                if a.get("family"):
                    authors.append(f"{a['family']}, {a.get('given', '')}".strip(", "))
                elif a.get("name"):
                    authors.append(a["name"])
            url = f"https://doi.org/{doi}" if doi else it.get("URL")
            typ = it.get("type", "")
            out.append(Record(
                title=strip_tags((it.get("title") or [""])[0]) or "", authors=authors,
                abstract=strip_tags(it.get("abstract")), doi=doi,
                journal=(it.get("container-title") or [None])[0], year=to_year(parts[0] if parts else None),
                publisher=it.get("publisher"), keywords=clean_list(it.get("subject", [])), url=url,
                language=it.get("language"),
                doc_type={"dissertation": "tese", "posted-content": "preprint", "book-chapter": "capítulo"}.get(typ, "artigo"),
                sources=self.hit(url, doi),
            ))
        return out


class SciELO(Crossref):
    id = "scielo"
    name = "SciELO"
    description = "Scientific Electronic Library Online — periódicos de acesso aberto da América Latina (coleção Brasil)."
    homepage = "https://www.scielo.org/"
    api_docs = "https://www.crossref.org/documentation/retrieve-metadata/rest-api/"
    via = "Crossref REST API, filtro prefix:10.1590 (DOIs registrados pela SciELO Brasil). A busca pública do SciELO não tem API REST documentada."
    extra_filter = "prefix:10.1590"

    def external_search_url(self, q: str) -> str:
        return f"https://search.scielo.org/?q={quote_plus(q)}"

    def parse(self, data: dict) -> list[Record]:
        recs = super().parse(data)
        for r in recs:
            r.open_access = True
        return recs
