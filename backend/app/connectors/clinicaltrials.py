"""ClinicalTrials.gov API v2 — https://clinicaltrials.gov/data-api/api"""
from urllib.parse import quote_plus

from ..models import Record, SearchQuery
from ..textutil import clean_list, to_year
from .base import Connector


class ClinicalTrials(Connector):
    id = "clinicaltrials"
    name = "ClinicalTrials.gov"
    description = "Registro oficial da NLM/NIH com mais de 500 mil estudos clínicos de todo o mundo."
    homepage = "https://clinicaltrials.gov/"
    api_docs = "https://clinicaltrials.gov/data-api/api"
    terms_url = "https://clinicaltrials.gov/about-site/terms-conditions"
    content = "ensaios clínicos"
    rate_per_second = 3

    def external_search_url(self, q: str) -> str:
        return f"https://clinicaltrials.gov/search?term={quote_plus(q)}"

    async def _search(self, query: SearchQuery) -> list[Record]:
        if query.field in ("doi", "pmid", "journal"):
            return []
        p: dict = {"pageSize": query.limit, "format": "json"}
        q = query.q.strip()
        if query.field == "title":
            p["query.titles"] = q
        elif query.field == "author":
            p["query.spons"] = q  # investigadores/patrocinadores
        elif query.field == "affiliation":
            p["query.spons"] = q
        elif query.field == "molecule":
            p["query.intr"] = q
        else:
            p["query.term"] = q
        if query.year_from or query.year_to:
            rng = f"AREA[StartDate]RANGE[{query.year_from or 1900}-01-01,{query.year_to or 2100}-12-31]"
            p["query.term"] = f"{p['query.term']} AND {rng}" if "query.term" in p else rng
        r = await self.get("https://clinicaltrials.gov/api/v2/studies", params=p)
        return self.parse(r.json())

    def parse(self, data: dict) -> list[Record]:
        out = []
        for s in data.get("studies", []):
            ps = s.get("protocolSection", {})
            idm = ps.get("identificationModule", {})
            nct = idm.get("nctId")
            st = ps.get("statusModule", {})
            design = ps.get("designModule", {})
            spons = ps.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("name")
            officials = [o.get("name") for o in ps.get("contactsLocationsModule", {}).get("overallOfficials", []) if o.get("name")]
            conds = ps.get("conditionsModule", {})
            interventions = [i.get("name") for i in ps.get("armsInterventionsModule", {}).get("interventions", []) if i.get("name")]
            summary = ps.get("descriptionModule", {}).get("briefSummary")
            meta = f"Status: {st.get('overallStatus')}; Fase: {', '.join(design.get('phases', []) or ['N/A'])}; Tipo: {design.get('studyType')}"
            url = f"https://clinicaltrials.gov/study/{nct}"
            out.append(Record(
                title=idm.get("officialTitle") or idm.get("briefTitle") or nct, authors=officials,
                abstract=(summary + "\n\n" if summary else "") + meta, publisher=spons,
                year=to_year((st.get("startDateStruct") or {}).get("date")),
                keywords=clean_list(conds.get("conditions", []) + conds.get("keywords", []) + interventions), url=url,
                doc_type="ensaio clínico", other_ids={"nct": nct}, sources=self.hit(url, nct),
            ))
        return out
