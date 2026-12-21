"""Registro de todos os conectores disponíveis."""
from .base import Connector
from .bdtd import BDTD
from .bvs import BVS
from .chem import ChEMBL, PubChem
from .clinicaltrials import ClinicalTrials
from .core import CORE
from .crossref import Crossref, SciELO
from .doaj import DOAJ
from .europepmc import EuropePMC
from .ncbi import PMC, Cochrane, PubMed
from .openalex import OpenAlex
from .patents import INPI, Espacenet, GooglePatents, Patentscope
from .premium import Dimensions, Embase, Scopus, WebOfScience
from .semanticscholar import SemanticScholar

CONNECTORS: list[Connector] = [
    PubMed(), PMC(), EuropePMC(), SciELO(), OpenAlex(), Crossref(), SemanticScholar(), DOAJ(), CORE(), BDTD(), BVS(),
    PubChem(), ChEMBL(), ClinicalTrials(), Cochrane(), GooglePatents(), Patentscope(), Espacenet(), INPI(),
    Scopus(), WebOfScience(), Embase(), Dimensions(),
]
BY_ID: dict[str, Connector] = {c.id: c for c in CONNECTORS}
