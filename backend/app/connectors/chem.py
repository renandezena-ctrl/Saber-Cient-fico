"""PubChem (PUG REST) e ChEMBL (API de dados) — moléculas, medicamentos e bioatividade."""
from urllib.parse import quote

import httpx

from ..models import Record, SearchQuery
from ..textutil import clean_list, norm_doi, plain_terms, to_year
from .base import Connector

PUG = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
PROPS = "Title,IUPACName,MolecularFormula,MolecularWeight,CanonicalSMILES,InChIKey,XLogP"


class PubChem(Connector):
    id = "pubchem"
    name = "PubChem"
    description = "Banco de dados químico aberto do NIH com mais de 110 milhões de compostos."
    homepage = "https://pubchem.ncbi.nlm.nih.gov/"
    api_docs = "https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest"
    terms_url = "https://www.ncbi.nlm.nih.gov/home/about/policies/"
    content = "compostos químicos"
    rate_per_second = 4  # política: até 5 req/s

    async def _search(self, query: SearchQuery) -> list[Record]:
        name = plain_terms(query.q)
        if not name or query.field in ("author", "doi", "pmid", "affiliation", "journal"):
            return []
        names = [name]
        try:
            ac = await self.get(f"https://pubchem.ncbi.nlm.nih.gov/rest/autocomplete/compound/{quote(name)}/json", params={"limit": 3})
            names = (ac.json().get("dictionary_terms") or {}).get("compound") or names
        except httpx.HTTPError:
            pass
        cids: list[int] = []
        for n in names[:3]:
            try:
                r = await self.get(f"{PUG}/compound/name/{quote(n)}/cids/JSON")
                cids += r.json().get("IdentifierList", {}).get("CID", [])[:2]
            except httpx.HTTPStatusError:
                continue
        cids = list(dict.fromkeys(cids))[: min(query.limit, 5)]
        if not cids:
            return []
        r = await self.get(f"{PUG}/compound/cid/{','.join(map(str, cids))}/property/{PROPS}/JSON")
        return self.parse(r.json())

    def parse(self, data: dict) -> list[Record]:
        out = []
        for p in data.get("PropertyTable", {}).get("Properties", []):
            cid = str(p.get("CID"))
            url = f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}"
            smiles = p.get("CanonicalSMILES") or p.get("ConnectivitySMILES") or p.get("SMILES")
            desc = "; ".join(f"{k}: {v}" for k, v in [("Nome IUPAC", p.get("IUPACName")), ("Fórmula", p.get("MolecularFormula")),
                                                       ("Massa molar (g/mol)", p.get("MolecularWeight")), ("SMILES", smiles),
                                                       ("InChIKey", p.get("InChIKey")), ("XLogP", p.get("XLogP"))] if v is not None)
            out.append(Record(
                title=p.get("Title") or f"CID {cid}", abstract=desc, url=url, doc_type="composto",
                publisher="PubChem / NCBI", other_ids={"pubchem_cid": cid, **({"inchikey": p["InChIKey"]} if p.get("InChIKey") else {})},
                sources=self.hit(url, cid),
            ))
        return out


CHEMBL = "https://www.ebi.ac.uk/chembl/api/data"


class ChEMBL(Connector):
    id = "chembl"
    name = "ChEMBL"
    description = "Base curada do EMBL-EBI de moléculas bioativas, alvos, mecanismos e documentos de química medicinal."
    homepage = "https://www.ebi.ac.uk/chembl/"
    api_docs = "https://chembl.gitbook.io/chembl-interface-documentation/web-services/chembl-data-web-services"
    terms_url = "https://www.ebi.ac.uk/about/terms-of-use/"
    content = "moléculas e documentos"
    rate_per_second = 4

    async def _search(self, query: SearchQuery) -> list[Record]:
        q = plain_terms(query.q)
        out: list[Record] = []
        if query.field in ("all", "molecule", "subject"):
            r = await self.get(f"{CHEMBL}/molecule/search.json", params={"q": q, "limit": 3 if query.field != "molecule" else query.limit})
            out += self.parse_molecules(r.json())
        if query.field != "molecule":
            params = {"q": q, "limit": query.limit}
            r = await self.get(f"{CHEMBL}/document/search.json", params=params)
            docs = self.parse_documents(r.json())
            if query.year_from:
                docs = [d for d in docs if not d.year or d.year >= query.year_from]
            if query.year_to:
                docs = [d for d in docs if not d.year or d.year <= query.year_to]
            out += docs
        return out

    def parse_molecules(self, data: dict) -> list[Record]:
        out = []
        for m in data.get("molecules", []):
            cid = m.get("molecule_chembl_id")
            props = m.get("molecule_properties") or {}
            struct = m.get("molecule_structures") or {}
            syn = [s.get("molecule_synonym") for s in m.get("molecule_synonyms") or []]
            url = f"https://www.ebi.ac.uk/chembl/explore/compound/{cid}"
            desc = "; ".join(f"{k}: {v}" for k, v in [("Fase clínica máxima", m.get("max_phase")), ("Primeira aprovação", m.get("first_approval")),
                                                       ("Fórmula", props.get("full_molformula")), ("Massa molar", props.get("full_mwt")),
                                                       ("SMILES", struct.get("canonical_smiles"))] if v not in (None, ""))
            out.append(Record(title=m.get("pref_name") or cid, abstract=desc, keywords=clean_list(syn)[:10], url=url,
                              doc_type="composto", publisher="ChEMBL / EMBL-EBI", year=m.get("first_approval"),
                              other_ids={"chembl": cid}, sources=self.hit(url, cid)))
        return out

    def parse_documents(self, data: dict) -> list[Record]:
        out = []
        for d in data.get("documents", []):
            cid = d.get("document_chembl_id")
            doi = norm_doi(d.get("doi"))
            url = f"https://www.ebi.ac.uk/chembl/explore/document/{cid}"
            out.append(Record(
                title=d.get("title") or cid, authors=[a.strip() for a in (d.get("authors") or "").split(",") if a.strip()],
                abstract=d.get("abstract"), doi=doi, pmid=str(d["pubmed_id"]) if d.get("pubmed_id") else None,
                journal=d.get("journal_full_title") or d.get("journal"), year=to_year(d.get("year")), url=url,
                doc_type="patente" if d.get("doc_type") == "PATENT" else "artigo", other_ids={"chembl": cid},
                sources=self.hit(url, cid),
            ))
        return out
