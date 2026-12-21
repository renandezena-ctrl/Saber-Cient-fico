"""DOAJ — Directory of Open Access Journals. https://doaj.org/api/docs"""
from urllib.parse import quote

from ..models import Record, SearchQuery
from ..textutil import clean_list, norm_doi, to_year
from .base import Connector

_FIELDS = {"title": "bibjson.title", "author": "bibjson.author.name", "doi": "doi", "journal": "bibjson.journal.title",
           "affiliation": "bibjson.author.affiliation", "subject": "bibjson.keywords"}


class DOAJ(Connector):
    id = "doaj"
    name = "DOAJ"
    description = "Diretório de periódicos de acesso aberto revisados por pares (mais de 10 milhões de artigos)."
    homepage = "https://doaj.org/"
    api_docs = "https://doaj.org/api/docs"
    terms_url = "https://doaj.org/terms/"
    rate_per_second = 2

    def build(self, query: SearchQuery) -> str:
        q = query.q.strip()
        if query.field in _FIELDS:
            s = f'{_FIELDS[query.field]}:"{q}"' if query.field != "doi" else f'doi:"{norm_doi(q) or q}"'
        else:
            s = f"({q})"
        terms = self.cat_terms(query)
        if terms:
            s += " AND (" + " OR ".join(f'"{t}"' for t in terms) + ")"
        if query.year_from or query.year_to:
            s += f" AND bibjson.year:[{query.year_from or 1800} TO {query.year_to or 3000}]"
        return s

    async def _search(self, query: SearchQuery) -> list[Record]:
        r = await self.get(f"https://doaj.org/api/search/articles/{quote(self.build(query), safe='')}",
                           params={"pageSize": query.limit, "page": 1})
        return self.parse(r.json())

    def parse(self, data: dict) -> list[Record]:
        out = []
        for res in data.get("results", []):
            b = res.get("bibjson", {})
            doi = next((norm_doi(i.get("id")) for i in b.get("identifier", []) if (i.get("type") or "").lower() == "doi"), None)
            link = next((l.get("url") for l in b.get("link", []) if l.get("url")), None)
            url = link or (f"https://doi.org/{doi}" if doi else f"https://doaj.org/article/{res.get('id')}")
            j = b.get("journal", {})
            out.append(Record(
                title=b.get("title") or "", authors=[a.get("name") for a in b.get("author", []) if a.get("name")],
                abstract=b.get("abstract"), doi=doi, journal=j.get("title"), year=to_year(b.get("year")),
                publisher=j.get("publisher"), keywords=clean_list(b.get("keywords", [])), url=url, open_access=True,
                language=(j.get("language") or [None])[0], sources=self.hit(url, res.get("id")),
            ))
        return out
