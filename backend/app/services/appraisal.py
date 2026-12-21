"""Heurísticas transparentes para classificar delineamento e nível de evidência a partir do resumo."""
import re

from ..models import Record

DESIGNS = [  # (rótulo, nível de evidência — adaptado de Oxford CEBM 2011, padrões)
    ("Revisão sistemática com metanálise", 1, r"meta-?analy|metanális"),
    ("Revisão sistemática", 1, r"systematic review|revisão sistemática|cochrane"),
    ("Ensaio clínico randomizado", 2, r"randomi[sz]ed|randomizad|ensaio clínico controlado"),
    ("Ensaio clínico não randomizado", 3, r"clinical trial|non-?randomi|ensaio clínico|phase (i|ii|iii|iv|1|2|3|4)\b"),
    ("Estudo de coorte", 3, r"cohort|coorte|prospective|longitudinal"),
    ("Estudo caso-controle", 4, r"case-?control|caso-?controle"),
    ("Estudo transversal", 4, r"cross-?sectional|transversal|survey|inquérito"),
    ("Relato/série de casos", 4, r"case report|case series|relato de caso"),
    ("Revisão narrativa", 5, r"\breview\b|revisão|overview"),
    ("Estudo in vivo (animal)", 5, r"\brats?\b|\bmice\b|murine|in vivo|animal model|ratos|camundongos"),
    ("Estudo in vitro / laboratorial", 5, r"in vitro|cell line|cultured cells|células|formulation|formulação|nanopart|dissolution|hplc|synthes"),
    ("Estudo computacional", 5, r"in silico|docking|molecular dynamics|machine learning|simulation|qsar"),
]

CHECKS = [
    ("Randomização mencionada", r"randomi[sz]|randomiz"),
    ("Cegamento mencionado", r"blind|cego|mascarad"),
    ("Grupo controle/placebo", r"placebo|control group|grupo controle|comparator"),
    ("Tamanho amostral informado", r"\bn\s*=\s*\d+|\d+\s+(patients|participants|subjects|pacientes|participantes)"),
    ("Análise estatística/IC/p-valor", r"p\s*[<=>]\s*0?\.\d+|95%\s*ci|confidence interval|intervalo de confiança|odds ratio|hazard ratio"),
    ("Limitações discutidas", r"limitation|limitaç"),
    ("Registro de protocolo", r"nct\d{8}|prospero|registered|registrad"),
]


def classify(r: Record) -> dict:
    text = f"{r.title} {r.abstract or ''} {r.other_ids.get('publication_types', '')}".lower()
    design, level = "Não identificado pelo resumo", None
    if r.doc_type == "ensaio clínico" and "nct" in r.other_ids:
        design, level = "Registro de ensaio clínico", 2
    else:
        for label, lvl, pat in DESIGNS:
            if re.search(pat, text):
                design, level = label, lvl
                break
    checks = [{"criterio": c, "presente": bool(re.search(p, text))} for c, p in CHECKS]
    m = re.search(r"\bn\s*=\s*(\d[\d,.]*)|(\d[\d,.]*)\s+(?:patients|participants|subjects|pacientes|participantes)", text)
    sample = (m.group(1) or m.group(2)) if m else None
    return {"delineamento": design, "nivel_evidencia": level, "amostra": sample, "checklist": checks,
            "metodo": "Classificação automática por padrões textuais no título/resumo (heurística; confirmar no texto completo)."}
