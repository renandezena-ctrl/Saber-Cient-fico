"""Categorias científicas e os termos usados para filtrar as buscas.

Os termos em inglês são usados nas APIs internacionais; os descritores MeSH
filtram as bases da NLM (PubMed/PMC) com vocabulário controlado verificável.
"""
from pydantic import BaseModel


class Category(BaseModel):
    slug: str
    name: str
    description: str
    terms: list[str]  # termos livres (inglês) combinados com OR
    mesh: list[str] = []  # descritores MeSH
    subtopics: list[str] = []
    openalex_fields: list[int] = []  # campos ASJC usados pelo OpenAlex (primary_topic.field.id)


CATEGORIES: list[Category] = [
    Category(slug="farmacia", openalex_fields=[30], name="Farmácia", description="Prática farmacêutica, assistência e atenção farmacêutica.",
             terms=["pharmacy", "pharmacist"], mesh=["Pharmacy", "Pharmaceutical Services"],
             subtopics=["atenção farmacêutica", "farmácia clínica", "farmacovigilância", "farmácia hospitalar"]),
    Category(slug="ciencias-farmaceuticas", openalex_fields=[30], name="Ciências Farmacêuticas", description="Pesquisa básica e aplicada sobre fármacos e medicamentos.",
             terms=["pharmaceutical sciences", "drug development"], mesh=["Pharmaceutical Preparations", "Drug Development"],
             subtopics=["biofarmácia", "farmacocinética", "biodisponibilidade", "estabilidade de fármacos"]),
    Category(slug="tecnologia-farmaceutica", openalex_fields=[30], name="Tecnologia Farmacêutica", description="Formulação, pré-formulação, formas farmacêuticas e processos.",
             terms=["pharmaceutical technology", "drug formulation", "dosage form"], mesh=["Technology, Pharmaceutical", "Drug Compounding", "Dosage Forms"],
             subtopics=["pré-formulação", "dissolução", "liberação controlada", "excipientes"]),
    Category(slug="industria-farmaceutica", openalex_fields=[30], name="Indústria Farmacêutica", description="Produção, qualidade, regulação e boas práticas de fabricação.",
             terms=["pharmaceutical industry", "good manufacturing practice", "quality by design"], mesh=["Drug Industry", "Quality Control"],
             subtopics=["boas práticas de fabricação", "validação de processos", "assuntos regulatórios", "QbD"]),
    Category(slug="quimica", openalex_fields=[16], name="Química", description="Química geral, orgânica, inorgânica e físico-química.",
             terms=["chemistry", "chemical synthesis"], mesh=["Chemistry"],
             subtopics=["síntese orgânica", "catálise", "química verde", "físico-química"]),
    Category(slug="quimica-analitica", openalex_fields=[16], name="Química Analítica", description="Métodos analíticos, validação e instrumentação.",
             terms=["analytical chemistry", "chromatography", "mass spectrometry", "method validation"], mesh=["Chemistry Techniques, Analytical", "Chromatography, High Pressure Liquid"],
             subtopics=["HPLC", "espectrometria de massas", "validação analítica", "quimiometria"]),
    Category(slug="quimica-medicinal", openalex_fields=[30, 16], name="Química Medicinal", description="Planejamento, síntese e otimização de moléculas bioativas.",
             terms=["medicinal chemistry", "structure-activity relationship", "drug design"], mesh=["Chemistry, Pharmaceutical", "Structure-Activity Relationship", "Drug Design"],
             subtopics=["SAR", "docking molecular", "planejamento racional", "pró-fármacos"]),
    Category(slug="medicina", openalex_fields=[27], name="Medicina", description="Pesquisa clínica e biomédica.",
             terms=["medicine", "clinical research"], mesh=["Medicine", "Clinical Medicine"],
             subtopics=["ensaios clínicos", "medicina baseada em evidências", "epidemiologia", "diagnóstico"]),
    Category(slug="farmacologia", openalex_fields=[30], name="Farmacologia", description="Mecanismos de ação, efeitos e interações de fármacos.",
             terms=["pharmacology", "pharmacodynamics", "pharmacokinetics"], mesh=["Pharmacology", "Pharmacokinetics"],
             subtopics=["farmacodinâmica", "farmacocinética", "interações medicamentosas", "farmacogenômica"]),
    Category(slug="toxicologia", openalex_fields=[30], name="Toxicologia", description="Efeitos adversos de substâncias químicas e avaliação de risco.",
             terms=["toxicology", "toxicity"], mesh=["Toxicology", "Toxicity Tests"],
             subtopics=["genotoxicidade", "ecotoxicologia", "avaliação de risco", "toxicologia clínica"]),
    Category(slug="biotecnologia", openalex_fields=[13, 24], name="Biotecnologia", description="Biofármacos, engenharia genética e bioprocessos.",
             terms=["biotechnology", "biopharmaceutical", "bioprocess"], mesh=["Biotechnology", "Biological Products"],
             subtopics=["anticorpos monoclonais", "bioprocessos", "edição gênica", "vacinas"]),
    Category(slug="engenharia-quimica", openalex_fields=[15], name="Engenharia Química", description="Processos, operações unitárias e scale-up.",
             terms=["chemical engineering", "process engineering", "scale-up"], mesh=["Chemical Industry"],
             subtopics=["operações unitárias", "reatores", "scale-up", "modelagem de processos"]),
    Category(slug="ciencias-dos-materiais", openalex_fields=[25], name="Ciências dos Materiais", description="Polímeros, biomateriais, cerâmicos e compósitos.",
             terms=["materials science", "biomaterials", "polymers"], mesh=["Biocompatible Materials", "Polymers"],
             subtopics=["biomateriais", "polímeros", "caracterização de materiais", "compósitos"]),
    Category(slug="ciencias-biologicas", openalex_fields=[13, 24], name="Ciências Biológicas", description="Biologia celular, molecular, microbiologia e genética.",
             terms=["biology", "molecular biology", "microbiology"], mesh=["Biology", "Molecular Biology", "Microbiology"],
             subtopics=["biologia molecular", "microbiologia", "genética", "bioquímica"]),
    Category(slug="nanotecnologia", openalex_fields=[25, 30], name="Nanotecnologia", description="Nanomateriais, nanomedicina e nanocarreadores.",
             terms=["nanotechnology", "nanoparticles", "nanomedicine"], mesh=["Nanotechnology", "Nanoparticles", "Nanomedicine"],
             subtopics=["nanopartículas lipídicas", "nanocarreadores", "nanotoxicologia", "lipossomas"]),
    Category(slug="ia-na-ciencia", openalex_fields=[17], name="Inteligência Artificial aplicada à ciência", description="Aprendizado de máquina, modelagem preditiva e descoberta assistida.",
             terms=["artificial intelligence", "machine learning", "deep learning"], mesh=["Artificial Intelligence", "Machine Learning"],
             subtopics=["descoberta de fármacos por IA", "QSAR", "aprendizado profundo", "processamento de linguagem natural"]),
]

BY_SLUG = {c.slug: c for c in CATEGORIES}


def category_terms(slug: str | None) -> list[str]:
    cat = BY_SLUG.get(slug or "")
    return cat.terms if cat else []
