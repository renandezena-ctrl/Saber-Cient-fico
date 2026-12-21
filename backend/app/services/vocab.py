"""Vocabulários controlados verificáveis: MeSH (NLM), DeCS (BIREME) e sinônimos do PubChem."""
import re
from urllib.parse import quote

import httpx

from ..cache import cache
from ..config import get_settings
from ..http import NCBI_EUTILS, RateLimiter, client, limited_get

PUBCHEM = RateLimiter(4)

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

# Glossário mínimo pt→en usado quando não há DeCS nem IA para traduzir conceitos.
GLOSSARIO = {
    "câncer": "neoplasms", "cancer": "neoplasms", "diabetes": "diabetes mellitus", "hipertensão": "hypertension",
    "obesidade": "obesity", "dor": "pain", "inflamação": "inflammation", "infecção": "infection", "antibiótico": "anti-bacterial agents",
    "antibióticos": "anti-bacterial agents", "resistência bacteriana": "drug resistance, bacterial", "vacina": "vaccines", "vacinas": "vaccines",
    "nanopartículas": "nanoparticles", "nanopartícula": "nanoparticles", "lipossomas": "liposomes", "lipossoma": "liposomes",
    "dissolução": "dissolution", "solubilidade": "solubility", "estabilidade": "drug stability", "excipientes": "excipients",
    "comprimidos": "tablets", "comprimido": "tablets", "cápsulas": "capsules", "formulação": "drug compounding", "pré-formulação": "preformulation",
    "liberação controlada": "delayed-action preparations", "biodisponibilidade": "biological availability", "farmacocinética": "pharmacokinetics",
    "toxicidade": "toxicity", "genotoxicidade": "mutagenicity tests", "cromatografia": "chromatography", "espectrometria de massas": "mass spectrometry",
    "validação": "validation study", "plantas medicinais": "plants, medicinal", "fitoterápicos": "phytotherapy", "óleo essencial": "oils, volatile",
    "óleos essenciais": "oils, volatile", "inteligência artificial": "artificial intelligence", "aprendizado de máquina": "machine learning",
    "depressão": "depression", "ansiedade": "anxiety", "alzheimer": "alzheimer disease", "asma": "asthma", "covid-19": "covid-19",
    "dengue": "dengue", "malária": "malaria", "tuberculose": "tuberculosis", "hiv": "hiv infections", "idosos": "aged", "crianças": "child",
    "gestantes": "pregnant women", "adesão": "medication adherence", "interações medicamentosas": "drug interactions",
    "reações adversas": "drug-related side effects and adverse reactions", "farmacovigilância": "pharmacovigilance",
    "atenção farmacêutica": "pharmaceutical services", "anticorpos monoclonais": "antibodies, monoclonal", "biofilme": "biofilms",
    "polímeros": "polymers", "hidrogel": "hydrogels", "hidrogéis": "hydrogels", "cicatrização": "wound healing", "antioxidante": "antioxidants",
    "antioxidantes": "antioxidants", "anti-inflamatório": "anti-inflammatory agents", "analgésicos": "analgesics", "insulina": "insulin",
    "metformina": "metformin", "curcumina": "curcumin", "quercetina": "quercetin", "resveratrol": "resveratrol",
    "ibuprofeno": "ibuprofen", "amoxicilina": "amoxicillin", "omeprazol": "omeprazole", "losartana": "losartan",
    "sinvastatina": "simvastatin", "cafeína": "caffeine", "cannabis": "cannabis", "canabidiol": "cannabidiol",
    "própolis": "propolis", "quitosana": "chitosan", "ciclodextrina": "cyclodextrins", "ciclodextrinas": "cyclodextrins",
    "nanoemulsão": "emulsions", "micelas": "micelles", "dendrímeros": "dendrimers", "neoplasias": "neoplasms",
    "câncer de mama": "breast neoplasms", "doenças cardiovasculares": "cardiovascular diseases", "acidente vascular cerebral": "stroke",
    "insuficiência cardíaca": "heart failure", "sepse": "sepsis", "artrite reumatoide": "arthritis, rheumatoid", "psoríase": "psoriasis",
    "epilepsia": "epilepsy", "parkinson": "parkinson disease", "esquizofrenia": "schizophrenia", "microbiota": "gastrointestinal microbiome",
    "probióticos": "probiotics", "vitamina d": "vitamin d", "ensaio clínico": "clinical trial", "revisão sistemática": "systematic review", "paracetamol": "acetaminophen", "dipirona": "dipyrone", "ácido acetilsalicílico": "aspirin",
}

_SPLIT = re.compile(r"\s*(?:;|,|\+|\be\b|\band\b|\bAND\b)\s*", re.I)


def split_concepts(topic: str) -> list[str]:
    parts = [p.strip(" .\"'()") for p in _SPLIT.split(topic) if p and p.strip(" .\"'()")]
    return parts[:6] or [topic.strip()]


async def mesh_lookup(term: str) -> dict | None:
    key = f"mesh:{term.lower()}"
    if (c := await cache.get(key)) is not None:
        return c or None
    s = get_settings()
    base = {"db": "mesh", "retmode": "json", "tool": "saber_cientifico", **({"api_key": s.ncbi_api_key} if s.ncbi_api_key else {})}
    r = await limited_get(NCBI_EUTILS, f"{EUTILS}/esearch.fcgi", params={**base, "term": f'"{term}"[MeSH Terms] OR {term}[All Fields]', "retmax": 10})
    ids = r.json().get("esearchresult", {}).get("idlist", [])
    if not ids:
        await cache.set(key, {}, 86400)
        return None
    r = await limited_get(NCBI_EUTILS, f"{EUTILS}/esummary.fcgi", params={**base, "id": ",".join(ids)})
    res = r.json()["result"]
    t = term.lower().strip()

    def score(uid: str) -> int:
        terms = [x.lower() for x in res[uid].get("ds_meshterms") or []]
        if not terms:
            return 0
        if terms[0] == t:
            return 100  # descritor principal idêntico
        if t in terms:
            return 80  # termo de entrada idêntico
        if t.rstrip("s") in (x.rstrip("s") for x in terms):
            return 60
        return 10 - ids.index(uid) if t in terms[0] else 0

    best = max(ids, key=score)
    if score(best) == 0:
        await cache.set(key, {}, 86400)
        return None
    d = res[best]
    terms = d.get("ds_meshterms") or []
    ui = d.get("ds_meshui")
    out = {"heading": terms[0] if terms else term, "entry_terms": terms[1:20], "scope_note": d.get("ds_scopenote"), "ui": ui,
           "url": f"https://meshb.nlm.nih.gov/record/ui?ui={ui}" if ui else None, "fonte": "MeSH — National Library of Medicine"}
    await cache.set(key, out, 86400 * 7)
    return out


async def decs_lookup(term: str) -> dict | None:
    """DeCS/MeSH trilíngue (requer BVS_API_KEY)."""
    k = get_settings().bvs_api_key
    if not k:
        return None
    try:
        r = await client().get("https://api.bvsalud.org/decs/v2/search-boolean", params={"bool": f"101 {term}", "lang": "pt"},
                               headers={"apikey": k, "Accept": "application/json"})
        r.raise_for_status()
        data = r.json()
    except (httpx.HTTPError, ValueError):
        return None
    item = (data or [{}])[0] if isinstance(data, list) else data
    tree = (item.get("decsws_response") or [{}])[0] if isinstance(item.get("decsws_response"), list) else item.get("decsws_response", {})
    rec = (tree or {}).get("record_list", {}).get("record", {})
    desc = rec.get("descriptor_list", {})
    if not desc:
        return None
    return {"descritores": desc, "fonte": "DeCS — BIREME/OPAS/OMS", "url": f"https://decs.bvsalud.org/?q={quote(term)}"}


async def pubchem_synonyms(name: str, limit: int = 25) -> dict | None:
    try:
        r = await limited_get(PUBCHEM, f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{quote(name)}/synonyms/JSON")
    except httpx.HTTPError:
        return None
    info = r.json().get("InformationList", {}).get("Information", [{}])[0]
    cid = info.get("CID")
    return {"cid": cid, "synonyms": (info.get("Synonym") or [])[:limit], "url": f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}",
            "fonte": "PubChem — NCBI/NIH"}


def translate_glossary(concept: str) -> str | None:
    return GLOSSARIO.get(concept.lower().strip())
