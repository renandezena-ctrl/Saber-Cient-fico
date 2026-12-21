"""BDTD (IBICT) — Biblioteca Digital Brasileira de Teses e Dissertações. API REST do VuFind."""
from urllib.parse import quote_plus

from ..models import Record, SearchQuery
from ..textutil import clean_list, plain_terms, to_year
from .base import Connector

API = "https://bdtd.ibict.br/vufind/api/v1/search"
_TYPES = {"title": "Title", "author": "Author", "subject": "Subject"}


class BDTD(Connector):
    id = "bdtd"
    name = "BDTD (IBICT)"
    description = "Teses e dissertações defendidas em instituições brasileiras de ensino e pesquisa."
    homepage = "https://bdtd.ibict.br/"
    api_docs = "https://bdtd.ibict.br/vufind/api/v1/swagger.json"
    terms_url = "https://bdtd.ibict.br/vufind/Content/sobre"
    content = "teses e dissertações"
    rate_per_second = 2

    def external_search_url(self, q: str) -> str:
        return f"https://bdtd.ibict.br/vufind/Search/Results?lookfor={quote_plus(q)}&type=AllFields"

    async def _search(self, query: SearchQuery) -> list[Record]:
        q = query.q.strip() if query.field == "all" else plain_terms(query.q)
        terms = self.cat_terms(query)
        params: list[tuple[str, str]] = [("lookfor", q), ("type", _TYPES.get(query.field, "AllFields")), ("limit", str(query.limit))]
        for f in ("id", "title", "authors", "publicationDates", "urls", "subjects", "summary", "languages", "formats", "institutions"):
            params.append(("field[]", f))
        if query.year_from or query.year_to:
            params.append(("filter[]", f"publishDate:[{query.year_from or 1800} TO {query.year_to or 3000}]"))
        if terms and query.field == "all":
            params[0] = ("lookfor", f"{q} AND ({' OR '.join(terms)})")
        r = await self.get(API, params=params)
        return self.parse(r.json())

    @staticmethod
    def _authors(a) -> list[str]:
        if isinstance(a, dict):
            names = []
            for k in ("primary", "secondary", "corporate"):
                v = a.get(k) or {}
                names += list(v.keys()) if isinstance(v, dict) else [x for x in v if isinstance(x, str)]
            return names
        return [x for x in a or [] if isinstance(x, str)]

    def parse(self, data: dict) -> list[Record]:
        out = []
        for d in data.get("records", []):
            rid = d.get("id")
            url = f"https://bdtd.ibict.br/vufind/Record/{rid}"
            summary = d.get("summary")
            if isinstance(summary, list):
                summary = "\n".join(s for s in summary if isinstance(s, str))
            subjects = [s for group in d.get("subjects", []) for s in (group if isinstance(group, list) else [group])]
            insts = d.get("institutions") or []
            out.append(Record(
                title=d.get("title") or "", authors=self._authors(d.get("authors")), abstract=summary or None,
                year=to_year((d.get("publicationDates") or [None])[0]), keywords=clean_list(subjects), url=url,
                publisher=insts[0] if insts else None, language=(d.get("languages") or [None])[0],
                doc_type="tese/dissertação", open_access=True, sources=self.hit(url, rid),
                other_ids={"texto_completo": d["urls"][0].get("url")} if d.get("urls") and isinstance(d["urls"][0], dict) else {},
            ))
        return out
