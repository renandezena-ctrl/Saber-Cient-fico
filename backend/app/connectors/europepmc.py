"""Europe PMC REST API — https://europepmc.org/RestfulWebService"""
from ..models import Record, SearchQuery
from ..textutil import clean_list, strip_tags, to_year
from .base import Connector

_FIELDS = {"title": "TITLE", "author": "AUTH", "doi": "DOI", "affiliation": "AFF", "journal": "JOURNAL", "molecule": "CHEM", "subject": "KW"}


class EuropePMC(Connector):
    id = "europepmc"
    name = "Europe PMC"
    description = "Literatura de ciências da vida (inclui PubMed, PMC, preprints, patentes europeias e agências)."
    homepage = "https://europepmc.org/"
    api_docs = "https://europepmc.org/RestfulWebService"
    terms_url = "https://europepmc.org/Copyright"
    rate_per_second = 8

    def build(self, query: SearchQuery) -> str:
        q = query.q.strip()
        if query.field == "pmid":
            s = f"EXT_ID:{q} AND SRC:MED"
        elif query.field in _FIELDS:
            s = f'{_FIELDS[query.field]}:"{q}"'
        else:
            s = f"({q})"
        terms = self.cat_terms(query)
        if terms:
            s += " AND (" + " OR ".join(f'"{t}"' for t in terms) + ")"
        if query.year_from or query.year_to:
            s += f" AND PUB_YEAR:[{query.year_from or 1800} TO {query.year_to or 3000}]"
        return s

    async def _search(self, query: SearchQuery) -> list[Record]:
        r = await self.get("https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                           params={"query": self.build(query), "format": "json", "resultType": "core", "pageSize": query.limit})
        return self.parse(r.json())

    def parse(self, data: dict) -> list[Record]:
        out = []
        for d in data.get("resultList", {}).get("result", []):
            src, eid = d.get("source"), d.get("id")
            url = f"https://europepmc.org/article/{src}/{eid}" if src and eid else None
            kws = (d.get("keywordList") or {}).get("keyword", [])
            mesh = [m.get("descriptorName") for m in (d.get("meshHeadingList") or {}).get("meshHeading", [])]
            ji = d.get("journalInfo") or {}
            pt = " ".join((d.get("pubTypeList") or {}).get("pubType", []))
            out.append(Record(
                title=strip_tags(d.get("title")) or "", abstract=strip_tags(d.get("abstractText")),
                authors=[a.get("fullName") for a in (d.get("authorList") or {}).get("author", []) if a.get("fullName")] or
                        [x.strip() for x in (d.get("authorString") or "").rstrip(".").split(",") if x.strip()],
                doi=d.get("doi"), pmid=d.get("pmid"), pmcid=d.get("pmcid"),
                journal=(ji.get("journal") or {}).get("title") or d.get("bookOrReportDetails", {}).get("publisher"),
                year=to_year(d.get("pubYear")), keywords=clean_list(kws + mesh), url=url,
                open_access=d.get("isOpenAccess") == "Y", language=d.get("language"),
                doc_type="preprint" if src == "PPR" else ("patente" if src == "PAT" else ("revisão" if "review" in pt.lower() else "artigo")),
                sources=self.hit(url, eid),
            ))
        return out
