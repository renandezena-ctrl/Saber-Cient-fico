"""Utilidades de normalização de texto e identificadores."""
import html
import re
import unicodedata

_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")
BOOL_OPS = re.compile(r"\b(AND|OR|NOT)\b")


def strip_tags(text: str | None) -> str | None:
    if not text:
        return None
    # desescapa antes (algumas fontes enviam "&lt;b&gt;") e remove as tags resultantes
    out = _WS.sub(" ", html.unescape(_TAG.sub(" ", html.unescape(text)))).strip()
    return out or None


def norm_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    d = doi.strip().lower()
    d = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", d)
    return d if d.startswith("10.") else None


def norm_title(title: str) -> str:
    t = unicodedata.normalize("NFKD", title.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", t)


def to_year(value) -> int | None:
    if value is None:
        return None
    m = re.search(r"(1[5-9]\d\d|20\d\d)", str(value))
    return int(m.group(1)) if m else None


def plain_terms(q: str) -> str:
    """Remove operadores booleanos e símbolos para APIs que não os aceitam."""
    q = BOOL_OPS.sub(" ", q)
    q = re.sub(r'[()"\[\]]', " ", q)
    return _WS.sub(" ", q).strip()


def clean_list(values) -> list[str]:
    seen, out = set(), []
    for v in values or []:
        if not v:
            continue
        v = _WS.sub(" ", str(v)).strip()
        if v and v.lower() not in seen:
            seen.add(v.lower())
            out.append(v)
    return out
