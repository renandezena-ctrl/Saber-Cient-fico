from datetime import date

from app.models import Record, SourceHit
from app.services.appraisal import classify
from app.services.citations import abnt, apa, split_name, to_bibtex, to_ris, vancouver
from app.services.dedup import deduplicate, rank
from app.services.search import select_connectors


def rec(src, **kw):
    return Record(sources=[SourceHit(source=src, source_name=src)], **kw)


def test_dedup_merges_by_doi_pmid_and_keeps_sources():
    rs = [rec("pubmed", title="A study", doi="10.1/ABC", pmid="1", abstract="short"),
          rec("openalex", title="A study", doi="https://doi.org/10.1/abc", abstract="a much longer abstract text", keywords=["x"]),
          rec("europepmc", title="A study (EPMC)", pmid="1", journal="J"),
          rec("crossref", title="Different", doi="10.2/zzz")]
    out = deduplicate(rs)
    assert len(out) == 2
    merged = next(r for r in out if r.doi)
    m = next(r for r in out if {s.source for s in r.sources} >= {"pubmed", "openalex", "europepmc"})
    assert m.abstract == "a much longer abstract text" and m.journal == "J" and m.keywords == ["x"]


def test_dedup_by_title_and_year():
    t = "Solid lipid nanoparticles of curcumin for oral delivery"
    out = deduplicate([rec("a", title=t, year=2020), rec("b", title=t.upper() + ".", year=2020), rec("c", title=t, year=2021)])
    assert len(out) == 2


def test_rank_prefers_multi_source():
    a = rec("x", title="curcumin nanoparticles")
    b = rec("y", title="curcumin nanoparticles")
    b.sources.append(SourceHit(source="z", source_name="z"))
    assert rank([a, b], "curcumin")[0] is b


def test_names_and_citations():
    assert split_name("Silva, João Pedro") == ("Silva", ["João", "Pedro"])
    assert split_name("Maria Souza Filho") == ("Souza Filho", ["Maria"])
    r = Record(title="Título do artigo", authors=["Silva, João Pedro", "Ana Costa"], journal="Revista X", year=2023, doi="10.1590/abc")
    a = abnt(r, date(2026, 3, 5))
    assert a.startswith("SILVA, J. P.; COSTA, A.") and "<b>Revista X</b>, 2023." in a and "Acesso em: 5 mar. 2026." in a
    assert vancouver(r).startswith("Silva JP, Costa A. Título do artigo. Revista X. 2023. doi:10.1590/abc")
    assert apa(r).startswith("Silva, J. P., & Costa, A. (2023). Título do artigo. <i>Revista X</i>. https://doi.org/10.1590/abc")
    assert "@article{Silva2023" in to_bibtex([r]) and "TY  - JOUR" in to_ris([r])


def test_abnt_et_al_over_three():
    r = Record(title="T", authors=["A B", "C D", "E F", "G H"], year=2020)
    assert abnt(r).startswith("B, A. et al.")


def test_appraisal():
    r = Record(title="Metformin and cancer: a systematic review and meta-analysis", abstract="We pooled 20 RCTs (n = 5000). 95% CI.")
    c = classify(r)
    assert c["nivel_evidencia"] == 1 and c["amostra"] == "5000"


def test_default_connectors_exclude_link_only():
    ids = {c.id for c in select_connectors(None)}
    assert "pubmed" in ids and "googlepatents" not in ids and "inpi" not in ids
