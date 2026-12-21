"""Patentes: Espacenet (EPO OPS, chave gratuita) e fontes sem API pública de busca."""
import time
from urllib.parse import quote_plus

from ..models import Record, SearchQuery
from ..textutil import clean_list, plain_terms, to_year
from .base import Connector

OPS = "https://ops.epo.org/3.2"


def _txt(v):
    if isinstance(v, dict):
        return v.get("$")
    if isinstance(v, list):
        return _txt(v[0]) if v else None
    return v


def _as_list(v):
    return v if isinstance(v, list) else ([v] if v else [])


class Espacenet(Connector):
    id = "espacenet"
    name = "Espacenet (EPO)"
    description = "Mais de 150 milhões de documentos de patentes do mundo, via Open Patent Services do EPO."
    homepage = "https://worldwide.espacenet.com/"
    api_docs = "https://developers.epo.org/ops-v3-2/apis"
    terms_url = "https://www.epo.org/en/service-support/ordering/fair-use"
    content = "patentes"
    access = "chave gratuita"
    key_env = ["EPO_OPS_KEY", "EPO_OPS_SECRET"]
    rate_per_second = 1
    _token: tuple[str, float] | None = None

    def external_search_url(self, q: str) -> str:
        return f"https://worldwide.espacenet.com/patent/search?q={quote_plus(q)}"

    async def token(self) -> str:
        if self._token and self._token[1] > time.time():
            return self._token[0]
        r = await self.post(f"{OPS}/auth/accesstoken", data={"grant_type": "client_credentials"},
                            auth=(self.settings.epo_ops_key, self.settings.epo_ops_secret))
        d = r.json()
        self._token = (d["access_token"], time.time() + int(d.get("expires_in", 1200)) - 60)
        return self._token[0]

    async def _search(self, query: SearchQuery) -> list[Record]:
        q = plain_terms(query.q)
        cql = {"title": f'ti="{q}"', "author": f'in="{q}"', "affiliation": f'pa="{q}"'}.get(query.field, f'ta="{q}"')
        if query.year_from or query.year_to:
            cql += f' and pd within "{query.year_from or 1900} {query.year_to or 2100}"'
        r = await self.get(f"{OPS}/rest-services/published-data/search/biblio", params={"q": cql, "Range": f"1-{query.limit}"},
                           headers={"Authorization": f"Bearer {await self.token()}", "Accept": "application/json"})
        return self.parse(r.json())

    def parse(self, data: dict) -> list[Record]:
        sr = data.get("ops:world-patent-data", {}).get("ops:biblio-search", {}).get("ops:search-result", {})
        out = []
        for ed in _as_list(sr.get("exchange-documents")):
            doc = ed.get("exchange-document", ed)
            bib = doc.get("bibliographic-data", {})
            number = f"{doc.get('@country', '')}{doc.get('@doc-number', '')}{doc.get('@kind', '')}"
            titles = _as_list(bib.get("invention-title"))
            title = next((_txt(t) for t in titles if isinstance(t, dict) and t.get("@lang") == "en"), None) or _txt(titles) or number
            parties = bib.get("parties", {})
            inventors = [_txt(i.get("inventor-name", {}).get("name")) for i in _as_list(parties.get("inventors", {}).get("inventor"))
                         if i.get("@data-format") == "epodoc"]
            applicants = [_txt(a.get("applicant-name", {}).get("name")) for a in _as_list(parties.get("applicants", {}).get("applicant"))
                          if a.get("@data-format") == "epodoc"]
            pubref = _as_list(bib.get("publication-reference", {}).get("document-id"))
            date = next((_txt(d.get("date")) for d in pubref if d.get("date")), None)
            abstract = " ".join(_txt(p) or "" for a in _as_list(doc.get("abstract")) if a.get("@lang", "en") == "en" for p in _as_list(a.get("p"))) or None
            ipc = [_txt(c) for c in _as_list(bib.get("classifications-ipcr", {}).get("classification-ipcr"))]
            url = f"https://worldwide.espacenet.com/patent/search?q=pn%3D{number}"
            out.append(Record(title=title, authors=[i for i in inventors if i], abstract=abstract, year=to_year(date),
                              publisher=", ".join(a for a in applicants if a) or None, keywords=clean_list(ipc)[:8], url=url,
                              doc_type="patente", other_ids={"patente": number}, sources=self.hit(url, number)))
        return out


class _LinkOnly(Connector):
    """Fonte sem API pública de busca: oferece apenas link direto para a busca no site oficial."""

    access = "sem API oficial"
    default_enabled = False
    link_only = True
    search_url = ""

    def configured(self) -> bool:
        return False

    def external_search_url(self, q: str) -> str:
        return self.search_url.format(q=quote_plus(q))

    async def _search(self, query: SearchQuery) -> list[Record]:
        return []


class GooglePatents(_LinkOnly):
    id = "googlepatents"
    name = "Google Patents"
    description = "Busca de patentes do Google (mais de 120 milhões de publicações)."
    homepage = "https://patents.google.com/"
    api_docs = "https://console.cloud.google.com/marketplace/product/google_patents_public_datasets/google-patents-public-data"
    content = "patentes"
    via = "Sem API oficial de busca. Acesso programático oficial apenas via BigQuery (patents-public-data), com projeto e faturamento no Google Cloud."
    search_url = "https://patents.google.com/?q={q}"


class Patentscope(_LinkOnly):
    id = "patentscope"
    name = "WIPO PATENTSCOPE"
    description = "Pedidos internacionais PCT e coleções nacionais da Organização Mundial da Propriedade Intelectual."
    homepage = "https://patentscope.wipo.int/"
    api_docs = "https://www.wipo.int/patentscope/en/data/products.html"
    content = "patentes"
    via = "O web service da WIPO é um produto por assinatura paga; sem ele, a busca é feita no site oficial."
    search_url = "https://patentscope.wipo.int/search/en/result.jsf?query={q}"


class INPI(_LinkOnly):
    id = "inpi"
    name = "INPI (Brasil)"
    description = "Instituto Nacional da Propriedade Industrial — patentes depositadas no Brasil."
    homepage = "https://www.gov.br/inpi/"
    api_docs = "https://busca.inpi.gov.br/pePI/"
    content = "patentes"
    via = "O INPI não disponibiliza API pública de busca; a consulta é feita no sistema pePI. Dados brasileiros também aparecem no Espacenet (código BR)."
    search_url = "https://busca.inpi.gov.br/pePI/jsp/patentes/PatenteSearchBasico.jsp"
