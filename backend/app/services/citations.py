"""Geração de referências (ABNT NBR 6023:2018, Vancouver/ICMJE, APA 7ª ed.) e exportação RIS/BibTeX."""
import html
import re
from datetime import date

from ..models import Record

MESES = ["jan.", "fev.", "mar.", "abr.", "maio", "jun.", "jul.", "ago.", "set.", "out.", "nov.", "dez."]
_PARTICLES = {"da", "de", "do", "das", "dos", "e", "van", "von", "der", "del", "la", "le", "di"}


def split_name(name: str) -> tuple[str, list[str]]:
    """Retorna (sobrenome, [prenomes])."""
    name = re.sub(r"\s+", " ", name).strip()
    if "," in name:
        fam, given = name.split(",", 1)
        return fam.strip(), given.replace(".", " ").split()
    parts = name.split(" ")
    if len(parts) == 1:
        return parts[0], []
    # sobrenomes compostos do tipo "Junior"/"Filho" ficam com o anterior (ABNT)
    if parts[-1].lower().rstrip(".") in ("junior", "júnior", "jr", "filho", "neto", "sobrinho") and len(parts) > 2:
        return " ".join(parts[-2:]), parts[:-2]
    return parts[-1], parts[:-1]


def initials(given: list[str], sep: str = ". ", end: str = ".") -> str:
    ini = [g[0].upper() for g in given if g and g.lower() not in _PARTICLES]
    return (sep.join(ini) + end) if ini else ""


def _is_org(name: str) -> bool:
    return len(name.split()) > 4 or any(w in name.lower() for w in ("group", "consortium", "collaboration", "committee", "grupo"))


def _doi_url(r: Record) -> str | None:
    return f"https://doi.org/{r.doi}" if r.doi else r.url


def abnt(r: Record, accessed: date | None = None) -> str:
    accessed = accessed or date.today()
    names = []
    for a in r.authors:
        if _is_org(a):
            names.append(a.upper())
            continue
        fam, given = split_name(a)
        names.append(f"{fam.upper()}, {initials(given)}".rstrip(", "))
    if len(names) > 3:
        authors = f"{names[0]} et al."
    else:
        authors = "; ".join(names)
    parts = []
    if authors:
        parts.append(authors if authors.endswith(".") else authors + ".")
    title = r.title.rstrip(".")
    if r.doc_type.startswith("tese"):
        parts.append(f"<b>{html.escape(title)}</b>.")
        parts.append(f"{r.year or '[s. d.]'}. Tese/Dissertação" + (f" – {html.escape(r.publisher)}" if r.publisher else "") + f", {r.year or '[s. d.]'}.")
    elif r.journal:
        parts.append(html.escape(title) + ".")
        parts.append(f"<b>{html.escape(r.journal)}</b>, {r.year or '[s. d.]'}.")
    else:
        parts.append(f"<b>{html.escape(title)}</b>.")
        parts.append((html.escape(r.publisher) + ", " if r.publisher else "") + f"{r.year or '[s. d.]'}.")
    if r.doi:
        parts.append(f"DOI: {r.doi}.")
    url = _doi_url(r)
    if url:
        parts.append(f"Disponível em: {url}. Acesso em: {accessed.day} {MESES[accessed.month - 1]} {accessed.year}.")
    return " ".join(parts)


def vancouver(r: Record) -> str:
    names = []
    for a in r.authors:
        if _is_org(a):
            names.append(a)
            continue
        fam, given = split_name(a)
        names.append(f"{fam} {initials(given, sep='', end='')}".strip())
    authors = ", ".join(names[:6]) + (", et al" if len(names) > 6 else "")
    out = (authors + ". " if authors else "") + r.title.rstrip(".") + ". "
    if r.journal:
        out += f"{r.journal}. "
    out += f"{r.year or '[date unknown]'}"
    out += "."
    if r.doi:
        out += f" doi:{r.doi}"
    elif r.url:
        out += f" Available from: {r.url}"
    if r.pmid:
        out += f" PMID: {r.pmid}."
    return out


def apa(r: Record) -> str:
    names = []
    for a in r.authors:
        if _is_org(a):
            names.append(a)
            continue
        fam, given = split_name(a)
        names.append(f"{fam}, {initials(given, sep='. ', end='.')}".rstrip(", "))
    if len(names) > 20:
        authors = ", ".join(names[:19]) + ", . . . " + names[-1]
    elif len(names) > 1:
        authors = ", ".join(names[:-1]) + ", & " + names[-1]
    else:
        authors = names[0] if names else ""
    out = (authors + " " if authors else "") + f"({r.year or 's.d.'}). "
    if r.journal:
        out += f"{r.title.rstrip('.')}. <i>{html.escape(r.journal)}</i>."
    else:
        out += f"<i>{html.escape(r.title.rstrip('.'))}</i>." + (f" {r.publisher}." if r.publisher else "")
    url = _doi_url(r)
    if url:
        out += f" {url}"
    return out


STYLES = {"abnt": abnt, "vancouver": vancouver, "apa": apa}


def format_reference(r: Record, style: str) -> dict:
    h = STYLES[style](r)
    return {"style": style, "html": h, "text": re.sub(r"<[^>]+>", "", html.unescape(h))}


def to_ris(records: list[Record]) -> str:
    lines = []
    for r in records:
        ty = {"tese/dissertação": "THES", "tese": "THES", "patente": "PAT", "composto": "GEN", "ensaio clínico": "GEN"}.get(r.doc_type, "JOUR")
        lines.append(f"TY  - {ty}")
        lines += [f"AU  - {a}" for a in r.authors]
        lines.append(f"TI  - {r.title}")
        for tag, val in (("JO", r.journal), ("PY", r.year), ("PB", r.publisher), ("DO", r.doi), ("UR", r.url), ("AB", r.abstract), ("LA", r.language)):
            if val:
                lines.append(f"{tag}  - {val}")
        if r.pmid:
            lines.append(f"AN  - PMID:{r.pmid}")
        lines += [f"KW  - {k}" for k in r.keywords[:20]]
        lines.append("ER  - \n")
    return "\n".join(lines)


def to_bibtex(records: list[Record]) -> str:
    out = []
    used = set()
    for r in records:
        fam = split_name(r.authors[0])[0] if r.authors else "anon"
        base = re.sub(r"[^A-Za-z]", "", fam) + str(r.year or "")
        key, i = base or "ref", 1
        while key in used:
            i += 1
            key = f"{base}{chr(96 + i)}"
        used.add(key)
        typ = "phdthesis" if r.doc_type.startswith("tese") else ("article" if r.journal else "misc")
        fields = {"title": r.title, "author": " and ".join(r.authors), "journal": r.journal, "year": r.year, "publisher": r.publisher,
                  "doi": r.doi, "url": r.url, "pmid": r.pmid, "keywords": ", ".join(r.keywords[:15]) or None}
        body = ",\n".join(f"  {k} = {{{str(v).replace('{', '').replace('}', '')}}}" for k, v in fields.items() if v)
        out.append(f"@{typ}{{{key},\n{body}\n}}")
    return "\n\n".join(out) + "\n"
