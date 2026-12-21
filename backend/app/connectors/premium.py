"""Bases comerciais: ativadas somente com credenciais e autorização da instituição."""
from urllib.parse import quote_plus

from ..models import Record, SearchQuery
from ..textutil import clean_list, norm_doi, plain_terms, to_year
from .base import Connector
from .patents import _LinkOnly


class Scopus(Connector):
    id = "scopus"
    name = "Scopus (Elsevier)"
    description = "Base multidisciplinar de resumos e citações da Elsevier."
    homepage = "https://www.scopus.com/"
    api_docs = "https://dev.elsevier.com/documentation/ScopusSearchAPI.wadl"
    terms_url = "https://dev.elsevier.com/policy.html"
    access = "credencial institucional"
    key_env = ["ELSEVIER_API_KEY"]
    optional_key_env = ["ELSEVIER_INST_TOKEN"]
    rate_per_second = 2

    async def _search(self, query: SearchQuery) -> list[Record]:
        q = query.q.strip()
        s = {"title": f"TITLE({q})", "author": f"AUTHOR-NAME({q})", "doi": f"DOI({norm_doi(q) or q})", "pmid": f"PMID({q})",
             "affiliation": f"AFFIL({q})", "journal": f"SRCTITLE({q})", "molecule": f"CHEMNAME({q})"}.get(query.field, f"TITLE-ABS-KEY({q})")
        if query.year_from:
            s += f" AND PUBYEAR > {query.year_from - 1}"
        if query.year_to:
            s += f" AND PUBYEAR < {query.year_to + 1}"
        h = {"X-ELS-APIKey": self.settings.elsevier_api_key, "Accept": "application/json"}
        if self.settings.elsevier_inst_token:
            h["X-ELS-Insttoken"] = self.settings.elsevier_inst_token
        r = await self.get("https://api.elsevier.com/content/search/scopus", params={"query": s, "count": query.limit}, headers=h)
        return self.parse(r.json())

    def parse(self, data: dict) -> list[Record]:
        out = []
        for e in data.get("search-results", {}).get("entry", []):
            if "error" in e:
                continue
            url = next((l.get("@href") for l in e.get("link", []) if l.get("@ref") == "scopus"), None)
            out.append(Record(title=e.get("dc:title") or "", authors=[e["dc:creator"]] if e.get("dc:creator") else [],
                              abstract=e.get("dc:description"), doi=norm_doi(e.get("prism:doi")), pmid=e.get("pubmed-id"),
                              journal=e.get("prism:publicationName"), year=to_year(e.get("prism:coverDate")),
                              keywords=clean_list((e.get("authkeywords") or "").split("|")), url=url,
                              open_access=e.get("openaccessFlag"), sources=self.hit(url, e.get("eid"))))
        return out


class WebOfScience(Connector):
    id = "wos"
    name = "Web of Science (Clarivate)"
    description = "Índice de citações multidisciplinar da Clarivate (Web of Science Starter API)."
    homepage = "https://www.webofscience.com/"
    api_docs = "https://developer.clarivate.com/apis/wos-starter"
    terms_url = "https://developer.clarivate.com/terms_of_use"
    access = "credencial institucional"
    key_env = ["WOS_API_KEY"]
    rate_per_second = 1

    async def _search(self, query: SearchQuery) -> list[Record]:
        q = plain_terms(query.q)
        s = {"title": f"TI=({q})", "author": f"AU=({q})", "doi": f"DO=({norm_doi(q) or q})", "pmid": f"PMID=({q})",
             "affiliation": f"OG=({q})", "journal": f"SO=({q})"}.get(query.field, f"TS=({q})")
        if query.year_from or query.year_to:
            s += f" AND PY=({query.year_from or 1900}-{query.year_to or 2100})"
        r = await self.get("https://api.clarivate.com/apis/wos-starter/v1/documents", params={"q": s, "limit": query.limit},
                           headers={"X-ApiKey": self.settings.wos_api_key})
        return self.parse(r.json())

    def parse(self, data: dict) -> list[Record]:
        out = []
        for h in data.get("hits", []):
            ids = h.get("identifiers") or {}
            src = h.get("source") or {}
            url = (h.get("links") or {}).get("record")
            out.append(Record(title=h.get("title") or "", authors=[a.get("displayName") for a in (h.get("names") or {}).get("authors", []) if a.get("displayName")],
                              doi=norm_doi(ids.get("doi")), pmid=ids.get("pmid"), journal=src.get("sourceTitle"),
                              year=src.get("publishYear"), keywords=clean_list((h.get("keywords") or {}).get("authorKeywords", [])),
                              url=url, sources=self.hit(url, h.get("uid"))))
        return out


class Dimensions(Connector):
    id = "dimensions"
    name = "Dimensions"
    description = "Base da Digital Science que conecta publicações, financiamentos, patentes e ensaios clínicos."
    homepage = "https://www.dimensions.ai/"
    api_docs = "https://docs.dimensions.ai/dsl/"
    terms_url = "https://www.dimensions.ai/policies-terms-legal/"
    access = "credencial institucional"
    key_env = ["DIMENSIONS_API_KEY"]
    rate_per_second = 0.5

    async def _search(self, query: SearchQuery) -> list[Record]:
        tok = (await self.post("https://app.dimensions.ai/api/auth.json", json={"key": self.settings.dimensions_api_key})).json()["token"]
        q = plain_terms(query.q).replace('"', '\\"')
        where = []
        if query.year_from:
            where.append(f"year>={query.year_from}")
        if query.year_to:
            where.append(f"year<={query.year_to}")
        dsl = f'search publications {"in title_only " if query.field == "title" else ""}for "{q}"'
        if where:
            dsl += " where " + " and ".join(where)
        dsl += f" return publications[title+doi+pmid+year+authors+journal+abstract+publisher+concepts] limit {query.limit}"
        r = await self.post("https://app.dimensions.ai/api/dsl.json", content=dsl.encode(), headers={"Authorization": f"JWT {tok}"})
        return self.parse(r.json())

    def parse(self, data: dict) -> list[Record]:
        out = []
        for p in data.get("publications", []):
            doi = norm_doi(p.get("doi"))
            url = f"https://doi.org/{doi}" if doi else None
            out.append(Record(title=p.get("title") or "", authors=[f"{a.get('last_name')}, {a.get('first_name')}" for a in p.get("authors", [])],
                              abstract=p.get("abstract"), doi=doi, pmid=p.get("pmid"), journal=(p.get("journal") or {}).get("title"),
                              year=p.get("year"), publisher=p.get("publisher"), keywords=clean_list(p.get("concepts", []))[:10],
                              url=url, sources=self.hit(url, p.get("id"))))
        return out


class Embase(_LinkOnly):
    id = "embase"
    name = "Embase (Elsevier)"
    description = "Base biomédica e farmacológica da Elsevier, forte em farmacovigilância e literatura europeia."
    homepage = "https://www.embase.com/"
    api_docs = "https://dev.elsevier.com/"
    access = "credencial institucional"
    via = "O acesso programático ao Embase depende de contrato institucional com a Elsevier; sem ele, a busca é feita no site com login da instituição."
    search_url = "https://www.embase.com/search/results?query={q}"
