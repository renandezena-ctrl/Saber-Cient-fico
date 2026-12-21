"""CORE API v3 — https://api.core.ac.uk/docs/v3 (chave gratuita obrigatória)."""
from ..models import Record, SearchQuery
from ..textutil import clean_list, norm_doi
from .base import Connector

_FIELDS = {"title": "title", "author": "authors", "doi": "doi", "journal": "journals"}


class CORE(Connector):
    id = "core"
    name = "CORE"
    description = "Agregador de repositórios institucionais de acesso aberto (mais de 300 milhões de registros)."
    homepage = "https://core.ac.uk/"
    api_docs = "https://api.core.ac.uk/docs/v3"
    terms_url = "https://core.ac.uk/terms"
    access = "chave gratuita"
    key_env = ["CORE_API_KEY"]
    rate_per_second = 1

    async def _search(self, query: SearchQuery) -> list[Record]:
        q = query.q.strip()
        s = f'{_FIELDS[query.field]}:"{q}"' if query.field in _FIELDS else f"({q})"
        terms = self.cat_terms(query)
        if terms:
            s += " AND (" + " OR ".join(f'"{t}"' for t in terms) + ")"
        if query.year_from:
            s += f" AND yearPublished>={query.year_from}"
        if query.year_to:
            s += f" AND yearPublished<={query.year_to}"
        r = await self.get("https://api.core.ac.uk/v3/search/works", params={"q": s, "limit": query.limit},
                           headers={"Authorization": f"Bearer {self.settings.core_api_key}"})
        return self.parse(r.json())

    def parse(self, data: dict) -> list[Record]:
        out = []
        for d in data.get("results", []):
            doi = norm_doi(d.get("doi"))
            url = d.get("downloadUrl") or (f"https://doi.org/{doi}" if doi else f"https://core.ac.uk/works/{d.get('id')}")
            out.append(Record(
                title=d.get("title") or "", authors=[a.get("name") for a in d.get("authors", []) if a.get("name")],
                abstract=d.get("abstract"), doi=doi, journal=((d.get("journals") or [{}])[0] or {}).get("title"),
                year=d.get("yearPublished"), publisher=d.get("publisher"), keywords=clean_list(d.get("fieldOfStudy") and [d["fieldOfStudy"]]),
                url=url, open_access=True, sources=self.hit(f"https://core.ac.uk/works/{d.get('id')}", str(d.get("id"))),
                doc_type="tese" if "thesis" in (d.get("documentType") or "").lower() else "artigo",
            ))
        return out
