"""Parsers validados contra respostas reais capturadas das APIs (tests/fixtures)."""
import httpx
import respx

from app.connectors.bdtd import BDTD
from app.connectors.chem import ChEMBL, PubChem
from app.connectors.clinicaltrials import ClinicalTrials
from app.connectors.crossref import Crossref
from app.connectors.doaj import DOAJ
from app.connectors.europepmc import EuropePMC
from app.connectors.ncbi import PubMed
from app.connectors.openalex import OpenAlex, rebuild_abstract
from app.models import SearchQuery


def test_pubmed(fx):
    recs = PubMed().parse_efetch(fx("pubmed_efetch.xml"))
    assert len(recs) == 2
    r = next(r for r in recs if r.pmid == "16531616")
    assert r.doi.lower() == "10.1056/nejmoa060989" and r.year == 2006 and r.abstract and r.authors[0].startswith("Bhatt")
    assert r.url == "https://pubmed.ncbi.nlm.nih.gov/16531616/"


def test_europepmc(fx):
    recs = EuropePMC().parse(fx("europepmc.json"))
    assert recs and all(r.title for r in recs) and recs[0].sources[0].source == "europepmc"


def test_openalex(fx):
    recs = OpenAlex().parse(fx("openalex.json"))
    assert recs and recs[0].title and recs[0].year
    assert rebuild_abstract({"b": [1], "a": [0]}) == "a b"


def test_crossref_doaj_bdtd(fx):
    assert all(r.doi for r in Crossref().parse(fx("crossref.json")))
    assert all(r.open_access for r in DOAJ().parse(fx("doaj.json")))
    b = BDTD().parse(fx("bdtd.json"))
    assert b[0].doc_type == "tese/dissertação" and b[0].authors and b[0].url.startswith("https://bdtd.ibict.br")


def test_trials_and_chemistry(fx):
    t = ClinicalTrials().parse(fx("clinicaltrials.json"))
    assert t[0].other_ids["nct"].startswith("NCT") and t[0].doc_type == "ensaio clínico"
    m = ChEMBL().parse_molecules(fx("chembl_molecules.json"))
    assert m[0].other_ids["chembl"].startswith("CHEMBL")
    p = PubChem().parse(fx("pubchem.json"))
    assert p[0].other_ids["pubchem_cid"] == "2244"


def test_europepmc_query_builder():
    q = EuropePMC().build(SearchQuery(q="curcumin", field="title", year_from=2020, year_to=2024, category="nanotecnologia"))
    assert q.startswith('TITLE:"curcumin"') and "PUB_YEAR:[2020 TO 2024]" in q and '"nanotechnology"' in q


@respx.mock
async def test_connector_http_and_cache(fx):
    route = respx.get("https://api.openalex.org/works").mock(return_value=httpx.Response(200, json=fx("openalex.json")))
    c = OpenAlex()
    q = SearchQuery(q="cache test unique", limit=3)
    a = await c.search(q)
    b = await c.search(q)
    assert len(a) == len(b) and route.call_count == 1  # segunda chamada veio do cache


@respx.mock
async def test_retry_on_429(fx):
    route = respx.get("https://doaj.org/api/search/articles/%28retry%29").mock(
        side_effect=[httpx.Response(429, headers={"Retry-After": "0"}), httpx.Response(200, json=fx("doaj.json"))])
    recs = await DOAJ()._search(SearchQuery(q="retry"))
    assert recs and route.call_count == 2
