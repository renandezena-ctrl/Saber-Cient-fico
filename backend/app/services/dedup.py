"""Deduplicação por DOI, PMID, PMCID, NCT e título+ano, preservando todas as fontes."""
import re

from ..models import Record
from ..textutil import clean_list, norm_doi, norm_title


def record_keys(r: Record) -> list[str]:
    keys = []
    if d := norm_doi(r.doi):
        keys.append("doi:" + d)
    if r.pmid:
        keys.append("pmid:" + r.pmid.strip())
    if r.pmcid:
        keys.append("pmcid:" + r.pmcid.upper().replace("PMC", "").strip())
    for k in ("nct", "pubchem_cid", "chembl", "patente"):
        if r.other_ids.get(k):
            keys.append(f"{k}:{r.other_ids[k].upper()}")
    t = norm_title(r.title or "")
    if len(t) > 25:
        keys.append(f"title:{t[:120]}:{r.year or ''}")
    return keys


def _merge(a: Record, b: Record) -> Record:
    a.authors = a.authors if len(a.authors) >= len(b.authors) else b.authors
    if len(b.abstract or "") > len(a.abstract or ""):
        a.abstract = b.abstract
    for f in ("doi", "pmid", "pmcid", "journal", "year", "publisher", "url", "language"):
        if not getattr(a, f) and getattr(b, f):
            setattr(a, f, getattr(b, f))
    if a.open_access is None or (b.open_access and not a.open_access):
        a.open_access = b.open_access
    if a.doc_type == "artigo" and b.doc_type != "artigo":
        a.doc_type = b.doc_type
    a.keywords = clean_list(a.keywords + b.keywords)
    a.other_ids = {**b.other_ids, **a.other_ids}
    seen = {s.source for s in a.sources}
    a.sources += [s for s in b.sources if s.source not in seen]
    return a


def deduplicate(records: list[Record]) -> list[Record]:
    """União por identificadores compartilhados (union-find)."""
    parent = list(range(len(records)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner: dict[str, int] = {}
    for i, r in enumerate(records):
        for k in record_keys(r):
            if k in owner:
                parent[find(i)] = find(owner[k])
            else:
                owner[k] = i
    groups: dict[int, Record] = {}
    for i, r in enumerate(records):
        root = find(i)
        groups[root] = _merge(groups[root], r) if root in groups else r.model_copy(deep=True)
    out = list(groups.values())
    for r in out:
        ks = record_keys(r)
        r.key = ks[0] if ks else "title:" + norm_title(r.title)[:80]
    return out


_WORD = re.compile(r"[a-zà-ú0-9]{3,}", re.I)


def rank(records: list[Record], q: str) -> list[Record]:
    terms = {t.lower() for t in _WORD.findall(q) if t.upper() not in ("AND", "OR", "NOT")}
    for r in records:
        title = (r.title or "").lower()
        abstract = (r.abstract or "").lower()
        score = 3.0 * sum(t in title for t in terms) + 1.0 * sum(t in abstract for t in terms)
        score += 1.5 * (len(r.sources) - 1)  # encontrado em várias bases
        score += 0.5 if r.abstract else 0
        score += 0.3 if r.doi else 0
        r.score = round(score, 2)
    return sorted(records, key=lambda r: (r.score, r.year or 0), reverse=True)
