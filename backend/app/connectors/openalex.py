"""OpenAlex — https://docs.openalex.org/ (CC0). Usado também para tendências."""
from urllib.parse import quote

from ..models import Record, SearchQuery
from ..textutil import clean_list, norm_doi, plain_terms
from .base import Connector

API = "https://api.openalex.org"


def rebuild_abstract(inv: dict | None) -> str | None:
    if not inv:
        return None
    pos = {}
    for word, idxs in inv.items():
        for i in idxs:
            pos[i] = word
    return " ".join(pos[i] for i in sorted(pos)) or None


class OpenAlex(Connector):
    id = "openalex"
    name = "OpenAlex"
    description = "Catálogo aberto (CC0) de mais de 250 milhões de trabalhos acadêmicos, autores e instituições."
    homepage = "https://openalex.org/"
    api_docs = "https://docs.openalex.org/"
    terms_url = "https://openalex.org/about"
    optional_key_env = ["OPENALEX_API_KEY", "CONTACT_EMAIL"]
    rate_per_second = 8

    def base_params(self) -> dict:
        p = {}
        if self.settings.openalex_api_key:
            p["api_key"] = self.settings.openalex_api_key
        if self.settings.contact_email:
            p["mailto"] = self.settings.contact_email
        return p

    def filters(self, query: SearchQuery) -> list[str]:
        f = []
        q = plain_terms(query.q).replace(",", " ")
        if query.field == "title":
            f.append(f"title.search:{q}")
        elif query.field == "author":
            f.append(f"raw_author_name.search:{q}")
        elif query.field == "affiliation":
            f.append(f"raw_affiliation_strings.search:{q}")
        elif query.field == "pmid":
            f.append(f"ids.pmid:{query.q.strip()}")
        if query.year_from or query.year_to:
            f.append(f"publication_year:{query.year_from or ''}-{query.year_to or ''}")
        return f

    async def _search(self, query: SearchQuery) -> list[Record]:
        p = self.base_params()
        if query.field == "doi":
            doi = norm_doi(query.q) or query.q.strip()
            r = await self.get(f"{API}/works/https://doi.org/{quote(doi)}", params=p)
            return self.parse({"results": [r.json()]})
        search = query.q.strip()
        terms = self.cat_terms(query)
        if query.field in ("all", "subject", "molecule", "journal"):
            p["search"] = search + (" AND (" + " OR ".join(f'"{t}"' for t in terms) + ")" if terms else "")
        elif terms:
            p["search"] = " OR ".join(f'"{t}"' for t in terms)
        f = self.filters(query)
        if f:
            p["filter"] = ",".join(f)
        p["per-page"] = query.limit
        r = await self.get(f"{API}/works", params=p)
        return self.parse(r.json())

    def parse(self, data: dict) -> list[Record]:
        out = []
        for w in data.get("results", []):
            loc = w.get("primary_location") or {}
            src = loc.get("source") or {}
            ids = w.get("ids") or {}
            pmid = (ids.get("pmid") or "").rsplit("/", 1)[-1] or None
            pmcid = (ids.get("pmcid") or "").rsplit("/", 1)[-1] or None
            doi = norm_doi(w.get("doi"))
            url = (f"https://doi.org/{doi}" if doi else None) or loc.get("landing_page_url") or w.get("id")
            kws = [k.get("display_name") for k in w.get("keywords") or []]
            topic = (w.get("primary_topic") or {}).get("display_name")
            oa = w.get("open_access") or {}
            out.append(Record(
                title=w.get("display_name") or w.get("title") or "",
                authors=[(a.get("author") or {}).get("display_name") for a in w.get("authorships", []) if (a.get("author") or {}).get("display_name")],
                abstract=rebuild_abstract(w.get("abstract_inverted_index")), doi=doi, pmid=pmid, pmcid=pmcid,
                other_ids={"openalex": w.get("id", "").rsplit("/", 1)[-1], **({"oa_url": oa["oa_url"]} if oa.get("oa_url") else {}),
                           **({"cited_by": str(w.get("cited_by_count"))} if w.get("cited_by_count") is not None else {})},
                journal=src.get("display_name"), year=w.get("publication_year"),
                publisher=src.get("host_organization_name"), keywords=clean_list(kws + ([topic] if topic else [])),
                url=url, open_access=oa.get("is_oa"), language=w.get("language"),
                doc_type={"dissertation": "tese", "review": "revisão", "preprint": "preprint"}.get(w.get("type"), "artigo"),
                sources=self.hit(url, w.get("id")),
            ))
        return out

    async def group_by(self, search: str, group: str, extra_filter: str | None = None) -> list[dict]:
        p = {**self.base_params(), "search": search, "group_by": group}
        if extra_filter:
            p["filter"] = extra_filter
        r = await self.get(f"{API}/works", params=p)
        return r.json().get("group_by", [])

    async def recent(self, search: str | None, from_date: str, to_date: str, limit: int = 8, fields: list[int] | None = None) -> list[Record]:
        f = f"from_publication_date:{from_date},to_publication_date:{to_date},has_abstract:true,type:article,primary_location.source.type:journal"
        if fields:
            f += ",primary_topic.field.id:" + "|".join(map(str, fields))
        p = {**self.base_params(), "filter": f, "sort": "publication_date:desc", "per-page": limit}
        if search:
            p["search"] = search
        r = await self.get(f"{API}/works", params=p)
        return self.parse(r.json())
