"""PubMed, PubMed Central e Cochrane (via PubMed) — NCBI E-utilities.

Documentação: https://www.ncbi.nlm.nih.gov/books/NBK25501/
Limite: 3 req/s por IP sem chave, 10 req/s com NCBI_API_KEY (limitador compartilhado).
"""
import xml.etree.ElementTree as ET

from ..http import NCBI_EUTILS
from ..models import Record, SearchQuery
from ..textutil import clean_list, to_year
from .base import Connector

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

_FIELD_TAGS = {
    "title": "[ti]", "author": "[au]", "doi": "[doi]", "pmid": "[uid]",
    "affiliation": "[ad]", "journal": "[ta]", "subject": "[mh]",
}


def build_term(query: SearchQuery, category_terms: list[str], extra: str | None = None) -> str:
    q = query.q.strip()
    if query.field == "molecule":
        term = f"({q}[nm] OR {q}[tiab])"
    elif query.field in _FIELD_TAGS:
        tag = _FIELD_TAGS[query.field]
        term = f'"{q}"{tag}' if query.field in ("title", "doi", "journal", "affiliation") else f"{q}{tag}"
    else:
        term = f"({q})"
    if category_terms:
        term += " AND (" + " OR ".join(f'"{t}"[tiab] OR "{t}"[mh]' for t in category_terms) + ")"
    if query.year_from or query.year_to:
        term += f' AND ("{query.year_from or 1800}"[dp] : "{query.year_to or 3000}"[dp])'
    if extra:
        term += f" AND {extra}"
    return term


class _NCBI(Connector):
    rate_per_second = 2.5
    optional_key_env = ["NCBI_API_KEY", "CONTACT_EMAIL"]
    terms_url = "https://www.ncbi.nlm.nih.gov/home/about/policies/"
    db = "pubmed"

    def __init__(self) -> None:
        super().__init__()
        self.limiter = NCBI_EUTILS  # limite por IP compartilhado entre PubMed, PMC, Cochrane e MeSH

    def _params(self, **kw) -> dict:
        p = {"db": self.db, "tool": "saber_cientifico", **kw}
        if self.settings.contact_email:
            p["email"] = self.settings.contact_email
        if self.settings.ncbi_api_key:
            p["api_key"] = self.settings.ncbi_api_key
        return p

    async def esearch(self, term: str, retmax: int) -> list[str]:
        r = await self.get(f"{EUTILS}/esearch.fcgi", params=self._params(term=term, retmax=retmax, retmode="json", sort="relevance"))
        return r.json().get("esearchresult", {}).get("idlist", [])


class PubMed(_NCBI):
    id = "pubmed"
    name = "PubMed"
    description = "Base da National Library of Medicine (EUA) com mais de 37 milhões de citações biomédicas."
    homepage = "https://pubmed.ncbi.nlm.nih.gov/"
    api_docs = "https://www.ncbi.nlm.nih.gov/books/NBK25501/"
    filter_clause: str | None = None

    def external_search_url(self, q: str) -> str:
        from urllib.parse import quote_plus
        return f"https://pubmed.ncbi.nlm.nih.gov/?term={quote_plus(q)}"

    async def _search(self, query: SearchQuery) -> list[Record]:
        ids = await self.esearch(build_term(query, self.cat_terms(query), self.filter_clause), query.limit)
        if not ids:
            return []
        r = await self.get(f"{EUTILS}/efetch.fcgi", params=self._params(id=",".join(ids), retmode="xml"))
        return self.parse_efetch(r.text)

    def parse_efetch(self, xml_text: str) -> list[Record]:
        root = ET.fromstring(xml_text)
        out = []
        for art in root.findall(".//PubmedArticle"):
            cit = art.find("MedlineCitation")
            a = cit.find("Article")
            pmid = cit.findtext("PMID")
            title = "".join(a.find("ArticleTitle").itertext()).strip() if a.find("ArticleTitle") is not None else ""
            parts = []
            for ab in a.findall("Abstract/AbstractText"):
                txt = "".join(ab.itertext()).strip()
                label = ab.get("Label")
                parts.append(f"{label}: {txt}" if label else txt)
            authors = []
            for au in a.findall("AuthorList/Author"):
                if au.findtext("CollectiveName"):
                    authors.append(au.findtext("CollectiveName"))
                elif au.findtext("LastName"):
                    authors.append(f"{au.findtext('LastName')}, {au.findtext('ForeName') or au.findtext('Initials') or ''}".strip(", "))
            doi = pmc = None
            for aid in art.findall("PubmedData/ArticleIdList/ArticleId"):
                if aid.get("IdType") == "doi":
                    doi = aid.text
                elif aid.get("IdType") == "pmc":
                    pmc = aid.text
            if not doi:
                for e in a.findall("ELocationID"):
                    if e.get("EIdType") == "doi":
                        doi = e.text
            year = to_year(a.findtext("Journal/JournalIssue/PubDate/Year") or a.findtext("Journal/JournalIssue/PubDate/MedlineDate")
                           or a.findtext("ArticleDate/Year"))
            kws = [k.text for k in cit.findall("KeywordList/Keyword")] + [m.findtext("DescriptorName") for m in cit.findall("MeshHeadingList/MeshHeading")]
            ptypes = [p.text or "" for p in a.findall("PublicationTypeList/PublicationType")]
            doc_type = "revisão" if any("Review" in p for p in ptypes) else ("ensaio clínico" if any("Clinical Trial" in p for p in ptypes) else "artigo")
            url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
            out.append(Record(
                title=title, authors=authors, abstract="\n".join(parts) or None, doi=doi, pmid=pmid, pmcid=pmc,
                journal=a.findtext("Journal/Title"), year=year, keywords=clean_list(kws), url=url,
                doc_type=doc_type, language=a.findtext("Language"), sources=self.hit(url, pmid),
                other_ids={"publication_types": "; ".join(ptypes)} if ptypes else {},
            ))
        return out


class Cochrane(PubMed):
    id = "cochrane"
    name = "Cochrane (revisões sistemáticas)"
    description = "Revisões sistemáticas da Cochrane Database of Systematic Reviews, indexadas no PubMed."
    homepage = "https://www.cochranelibrary.com/"
    api_docs = "https://www.ncbi.nlm.nih.gov/books/NBK25501/"
    via = "PubMed (filtro: periódico Cochrane Database Syst Rev). A Cochrane Library não oferece API pública de busca."
    filter_clause = '"Cochrane Database Syst Rev"[ta]'

    def external_search_url(self, q: str) -> str:
        from urllib.parse import quote_plus
        return f"https://www.cochranelibrary.com/search?searchBy=6&searchText={quote_plus(q)}"

    async def _search(self, query: SearchQuery) -> list[Record]:
        recs = await super()._search(query)
        for r in recs:
            r.doc_type = "revisão sistemática"
            if r.doi:
                r.url = f"https://www.cochranelibrary.com/cdsr/doi/{r.doi}/full"
                r.sources = self.hit(r.url, r.pmid)
        return recs


class PMC(_NCBI):
    id = "pmc"
    name = "PubMed Central (PMC)"
    description = "Repositório de texto completo gratuito da NLM com milhões de artigos de acesso aberto."
    homepage = "https://www.ncbi.nlm.nih.gov/pmc/"
    api_docs = "https://www.ncbi.nlm.nih.gov/books/NBK25501/"
    db = "pmc"

    async def _search(self, query: SearchQuery) -> list[Record]:
        term = build_term(query, self.cat_terms(query)).replace("[mh]", "[mesh]")
        ids = await self.esearch(term, query.limit)
        if not ids:
            return []
        r = await self.get(f"{EUTILS}/esummary.fcgi", params=self._params(id=",".join(ids), retmode="json"))
        return self.parse_summary(r.json())

    def parse_summary(self, data: dict) -> list[Record]:
        res = data.get("result", {})
        out = []
        for uid in res.get("uids", []):
            d = res.get(uid, {})
            ids = {i.get("idtype"): i.get("value") for i in d.get("articleids", [])}
            pmcid = ids.get("pmcid") or f"PMC{uid}"
            pmcid = pmcid.replace("pmc-id: ", "").split(";")[0].strip()
            url = f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/"
            out.append(Record(
                title=d.get("title", "").strip(), authors=[a.get("name") for a in d.get("authors", []) if a.get("name")],
                doi=ids.get("doi"), pmid=(ids.get("pmid") or None) if ids.get("pmid") not in ("0", "") else None,
                pmcid=pmcid, journal=d.get("fulljournalname") or d.get("source"), year=to_year(d.get("pubdate")),
                url=url, open_access=True, sources=self.hit(url, pmcid),
            ))
        return out
