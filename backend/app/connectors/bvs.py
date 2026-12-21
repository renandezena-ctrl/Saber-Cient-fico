"""BVS / LILACS — API bibliográfica da BIREME/OPAS/OMS (exige chave emitida pela BIREME).

A busca pública (pesquisa.bvsalud.org) não é uma API; o acesso programático é
concedido pela BIREME mediante solicitação. O parser aceita o formato iAHx
(diaServerResponse) retornado pelo serviço.
"""
from urllib.parse import quote_plus

from ..models import Record, SearchQuery
from ..textutil import clean_list, to_year
from .base import Connector


def _first(v):
    if isinstance(v, list):
        return v[0] if v else None
    return v


class BVS(Connector):
    id = "bvs"
    name = "BVS / LILACS"
    description = "Biblioteca Virtual em Saúde (BIREME/OPAS) com a base LILACS da América Latina e Caribe."
    homepage = "https://bvsalud.org/"
    api_docs = "https://api.bvsalud.org/"
    terms_url = "https://bvsalud.org/en/about-the-portal/"
    access = "chave gratuita"
    key_env = ["BVS_API_KEY"]
    rate_per_second = 1

    def external_search_url(self, q: str) -> str:
        return f"https://pesquisa.bvsalud.org/portal/?q={quote_plus(q)}"

    async def _search(self, query: SearchQuery) -> list[Record]:
        q = query.q.strip()
        if query.field == "title":
            q = f'ti:("{q}")'
        elif query.field == "author":
            q = f'au:("{q}")'
        terms = self.cat_terms(query)
        if terms:
            q += " AND (" + " OR ".join(terms) + ")"
        params = {"q": q, "count": query.limit, "lang": "pt", "format": "json"}
        if query.year_from or query.year_to:
            params["fq"] = f"da:[{query.year_from or 1800} TO {query.year_to or 3000}]"
        r = await self.get("https://api.bvsalud.org/bibliographic/v1/", params=params, headers={"apikey": self.settings.bvs_api_key})
        return self.parse(r.json())

    def parse(self, data: dict) -> list[Record]:
        resp = data.get("diaServerResponse", [data])[0].get("response", {})
        out = []
        for d in resp.get("docs", []):
            title = _first(d.get("ti_pt")) or _first(d.get("ti_es")) or _first(d.get("ti_en")) or _first(d.get("ti")) or ""
            abstract = _first(d.get("ab_pt")) or _first(d.get("ab_es")) or _first(d.get("ab_en")) or _first(d.get("ab"))
            did = d.get("id")
            url = _first(d.get("ur")) or f"https://pesquisa.bvsalud.org/portal/resource/pt/{did}"
            out.append(Record(
                title=title, authors=d.get("au") or [], abstract=abstract, doi=_first(d.get("doi")),
                journal=_first(d.get("ta")) or _first(d.get("fo")), year=to_year(_first(d.get("da"))),
                keywords=clean_list((d.get("mh") or []) + (d.get("kw") or [])), url=url,
                language=_first(d.get("la")), sources=self.hit(url, did),
                other_ids={"base": ", ".join(d.get("db") or [])} if d.get("db") else {},
            ))
        return out
