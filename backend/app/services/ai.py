"""Recursos de IA fundamentados em fontes verificáveis.

Toda saída cita as fontes recuperadas ([n]) e registra o método usado.
Com ANTHROPIC_API_KEY, os textos são redigidos pelo Claude a partir apenas dos
registros fornecidos; sem chave, usam-se métodos determinísticos.
"""
import asyncio
import collections
import logging
import re
from datetime import date

import anthropic

from ..config import get_settings
from ..connectors.registry import BY_ID
from ..models import Record, SearchQuery
from . import vocab
from .appraisal import classify
from .citations import format_reference
from .search import federated_search

log = logging.getLogger(__name__)

SYSTEM = """Você é o assistente científico da plataforma SABER CIENTÍFICO e escreve em português do Brasil.
Regras obrigatórias:
1. Use EXCLUSIVAMENTE as fontes numeradas fornecidas pelo usuário. Não use conhecimento externo para afirmar fatos.
2. Toda afirmação factual deve terminar com a citação da fonte no formato [n]. Várias fontes: [1][3].
3. Se a informação necessária não estiver nas fontes, escreva explicitamente: "As fontes recuperadas não informam ...".
4. Nunca invente dados, números, DOIs, autores, títulos ou resultados. Baseie-se apenas em títulos e resumos fornecidos e deixe claro quando o texto completo não foi analisado.
5. Seja preciso, objetivo e use terminologia científica adequada. Use Markdown simples (títulos ##, listas, tabelas)."""


def llm_available() -> bool:
    return bool(get_settings().anthropic_api_key)


def sources_block(records: list[Record], max_abstract: int = 3500) -> str:
    out = []
    for i, r in enumerate(records, 1):
        out.append(
            f"[{i}] {r.title}\nAutores: {', '.join(r.authors[:8]) or 'n/d'}\nPeriódico/fonte: {r.journal or r.publisher or 'n/d'} | Ano: {r.year or 'n/d'} | "
            f"Tipo: {r.doc_type} | DOI: {r.doi or 'n/d'} | PMID: {r.pmid or 'n/d'}\nURL: {r.url or 'n/d'}\nResumo: {(r.abstract or 'não disponível')[:max_abstract]}"
        )
    return "\n\n".join(out)


def source_list(records: list[Record]) -> list[dict]:
    return [{"n": i, "title": r.title, "doi": r.doi, "url": r.url, "year": r.year, "journal": r.journal,
             "bases": [s.source_name for s in r.sources], "vancouver": format_reference(r, "vancouver")["text"]}
            for i, r in enumerate(records, 1)]


def check_citations(text: str, n: int) -> list[str]:
    cited = {int(x) for x in re.findall(r"\[(\d+)\]", text)}
    problems = [f"Citação [{c}] não corresponde a nenhuma fonte fornecida." for c in sorted(cited) if c < 1 or c > n]
    if n and not cited:
        problems.append("O texto gerado não contém citações; trate-o como não verificado.")
    return problems


async def ask_claude(task: str, records: list[Record], max_tokens: int = 16000) -> str:
    s = get_settings()
    client = anthropic.AsyncAnthropic(api_key=s.anthropic_api_key)
    content = f"FONTES RECUPERADAS ({len(records)}):\n\n{sources_block(records)}\n\nTAREFA:\n{task}"
    resp = await client.beta.messages.create(
        model=s.ai_model,
        max_tokens=max_tokens,
        system=SYSTEM,
        thinking={"type": "adaptive"},
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": content}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("O modelo recusou a solicitação.")
    return "".join(b.text for b in resp.content if b.type == "text").strip()


async def _llm_or(fallback: str, task: str, records: list[Record]) -> dict:
    if llm_available() and records:
        try:
            text = await ask_claude(task, records)
            return {"texto": text, "metodo": f"IA generativa ({get_settings().ai_model}) restrita às fontes listadas",
                    "alertas": check_citations(text, len(records)), "fontes": source_list(records)}
        except Exception as exc:  # noqa: BLE001
            log.warning("Falha na IA: %s", exc)
            return {"texto": fallback, "metodo": f"Método determinístico (IA indisponível: {exc.__class__.__name__})",
                    "alertas": [], "fontes": source_list(records)}
    return {"texto": fallback, "metodo": "Método determinístico (configure ANTHROPIC_API_KEY para textos redigidos por IA)",
            "alertas": [], "fontes": source_list(records)}


# ---------------------------------------------------------------- estratégia de busca
async def search_strategy(topic: str) -> dict:
    concepts = []
    for c in vocab.split_concepts(topic):
        en = vocab.translate_glossary(c)
        translated_by = "glossário interno" if en else None
        if not en and llm_available() and re.search(r"[áéíóúãõçâêô]|ção|ções|\bde\b", c, re.I):
            try:
                en = await _translate(c)
                translated_by = "IA (tradução verificada no MeSH)"
            except Exception:  # noqa: BLE001
                en = None
        lookup_term = en or c
        mesh = None
        try:
            mesh = await vocab.mesh_lookup(lookup_term)
        except Exception as exc:  # noqa: BLE001
            log.warning("MeSH indisponível: %s", exc)
        decs = await vocab.decs_lookup(c)
        synonyms = [lookup_term] + ([t for t in (mesh or {}).get("entry_terms", []) if len(t) < 60][:8])
        concepts.append({"conceito": c, "termo_ingles": en, "traducao": translated_by, "mesh": mesh, "decs": decs,
                         "sinonimos": list(dict.fromkeys(s for s in synonyms if s))})

    def block(c: dict, fmt: str) -> str:
        syn = c["sinonimos"]
        h = (c["mesh"] or {}).get("heading")
        if fmt == "pubmed":
            items = ([f'"{h}"[Mesh]'] if h else []) + [f'"{s}"[tiab]' for s in syn]
        elif fmt == "europepmc":
            items = ([f'MESH:"{h}"'] if h else []) + [f'"{s}"' for s in syn]
        elif fmt == "scopus":
            return "TITLE-ABS-KEY(" + " OR ".join(f'"{s}"' for s in syn) + ")"
        else:
            items = [f'"{s}"' for s in syn]
        return "(" + " OR ".join(items) + ")"

    strategies = {fmt: " AND ".join(block(c, fmt) for c in concepts) for fmt in ("pubmed", "europepmc", "geral", "scopus")}
    result = {"tema": topic, "conceitos": concepts, "estrategias": strategies,
              "metodo": "Conceitos separados por 'e', vírgula ou AND; sinônimos dos termos de entrada do MeSH (NLM) — fontes verificáveis nos links.",
              "orientacoes": ["Combine sinônimos com OR dentro de cada conceito e conceitos diferentes com AND.",
                              "Use NOT com cautela: pode excluir estudos relevantes.",
                              "Registre data, bases e estratégia para reprodutibilidade (recomendação PRISMA 2020, item 7)."]}
    return result


async def _translate(term: str) -> str:
    s = get_settings()
    client = anthropic.AsyncAnthropic(api_key=s.anthropic_api_key)
    resp = await client.beta.messages.create(
        model=s.ai_model, max_tokens=2000, output_config={"effort": "low"}, thinking={"type": "adaptive"},
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        system="Traduza o conceito científico para o termo técnico em inglês mais provável no MeSH. Responda apenas com o termo.",
        messages=[{"role": "user", "content": term}],
    )
    return "".join(b.text for b in resp.content if b.type == "text").strip().strip('".')[:80]


# ---------------------------------------------------------------- sinônimos
async def synonyms(term: str) -> dict:
    en = vocab.translate_glossary(term) or term
    mesh, pubchem, decs = await asyncio.gather(_safe(vocab.mesh_lookup(en)), _safe(vocab.pubchem_synonyms(en)), _safe(vocab.decs_lookup(term)))
    return {"termo": term, "termo_consultado": en, "mesh": mesh, "pubchem": pubchem, "decs": decs,
            "metodo": "Sinônimos obtidos diretamente dos vocabulários oficiais (MeSH/NLM, PubChem/NIH e DeCS/BIREME quando configurado)."}


async def _safe(coro):
    try:
        return await coro
    except Exception as exc:  # noqa: BLE001
        log.warning("consulta auxiliar falhou: %s", exc)
        return None


# ---------------------------------------------------------------- palavras-chave
# "Check tags" do MeSH: descrevem a população, não o assunto
CHECK_TAGS = {"humans", "animals", "male", "female", "mice", "rats", "adult", "middle aged", "aged", "aged, 80 and over", "young adult",
              "adolescent", "child", "child, preschool", "infant", "infant, newborn", "pregnancy", "cattle", "dogs", "rabbits",
              "swine", "cell line, tumor", "retrospective studies", "prospective studies", "treatment outcome", "cells, cultured"}

async def keyword_suggestions(q: str) -> dict:
    resp = await federated_search(SearchQuery(q=q, sources=["europepmc", "openalex", "pubmed"], limit=25))
    counter: collections.Counter = collections.Counter()
    examples: dict[str, list[int]] = collections.defaultdict(list)
    for i, r in enumerate(resp.records):
        for k in r.keywords:
            kl = k.strip()
            if len(kl) < 3 or kl.lower() in q.lower() or kl.lower() in CHECK_TAGS:
                continue
            counter[kl] += 1
            examples[kl].append(i)
    top = [{"termo": k, "frequencia": n, "exemplos": [{"title": resp.records[i].title, "url": resp.records[i].url} for i in examples[k][:3]]}
           for k, n in counter.most_common(30)]
    corpus = []
    try:
        oa = BY_ID["openalex"]
        corpus = [{"termo": g["key_display_name"], "trabalhos": g["count"]} for g in (await oa.group_by(q, "keywords.id"))[:20]]
    except Exception as exc:  # noqa: BLE001
        log.warning("OpenAlex keywords: %s", exc)
    return {"consulta": q, "dos_resultados": top, "no_openalex": corpus, "documentos_analisados": len(resp.records),
            "metodo": "Frequência de palavras-chave/descritores MeSH nos registros recuperados + agregação do OpenAlex sobre todo o corpus."}


# ---------------------------------------------------------------- tendências
async def trends(q: str, year_from: int | None = None, year_to: int | None = None) -> dict:
    oa = BY_ID["openalex"]
    yt = year_to or date.today().year
    yf = year_from or yt - 20
    f = f"publication_year:{yf}-{yt}"
    years, topics, countries, journals = await asyncio.gather(
        oa.group_by(q, "publication_year", f), _safe(oa.group_by(q, "primary_topic.id", f)),
        _safe(oa.group_by(q, "authorships.countries", f)), _safe(oa.group_by(q, "primary_location.source.id", f)))
    serie = sorted(({"ano": int(g["key"]), "trabalhos": g["count"]} for g in years if str(g["key"]).isdigit()), key=lambda x: x["ano"])
    growth = None
    if len(serie) >= 6:
        a = sum(x["trabalhos"] for x in serie[-6:-3]) or 1
        b = sum(x["trabalhos"] for x in serie[-3:])
        growth = round((b - a) / a * 100, 1)
    return {"consulta": q, "periodo": [yf, yt], "por_ano": serie, "crescimento_ultimos_3_anos_pct": growth,
            "nota": "O ano corrente pode estar incompleto devido ao atraso de indexação.",
            "topicos": [{"nome": g["key_display_name"], "trabalhos": g["count"]} for g in (topics or [])[:12]],
            "paises": [{"pais": g["key_display_name"], "trabalhos": g["count"]} for g in (countries or [])[:12]],
            "periodicos": [{"nome": g["key_display_name"], "trabalhos": g["count"]} for g in (journals or [])[:12]],
            "fonte": "OpenAlex (CC0) — agregações group_by", "url": f"https://openalex.org/works?search={q}"}


# ---------------------------------------------------------------- resumos e análises
def _extractive(r: Record, n: int = 3) -> str:
    if not r.abstract:
        return "Resumo não disponível nas fontes recuperadas."
    sents = re.split(r"(?<=[.!?])\s+", r.abstract)
    if len(sents) <= n:
        return r.abstract
    words = collections.Counter(w.lower() for w in re.findall(r"\w{4,}", r.abstract))
    scored = sorted(range(len(sents)), key=lambda i: -sum(words[w.lower()] for w in re.findall(r"\w{4,}", sents[i])) / (1 + len(sents[i]) ** 0.5))
    keep = sorted(scored[:n])
    return " ".join(sents[i] for i in keep)


async def summarize(records: list[Record]) -> dict:
    fallback = "\n\n".join(f"**[{i}] {r.title}** ({r.year or 's.d.'})\n\n{_extractive(r)} [{i}]" for i, r in enumerate(records, 1))
    task = ("Para cada fonte, escreva um resumo estruturado (Objetivo, Métodos, Principais resultados, Conclusão) com base apenas no resumo "
            "fornecido, citando [n]. Depois, uma síntese de 3 a 5 linhas do conjunto.")
    return await _llm_or(fallback, task, records)


def comparison_table(records: list[Record]) -> list[dict]:
    rows = []
    for i, r in enumerate(records, 1):
        c = classify(r)
        rows.append({"n": i, "titulo": r.title, "ano": r.year, "periodico": r.journal or r.publisher, "tipo": r.doc_type,
                     "delineamento": c["delineamento"], "nivel_evidencia": c["nivel_evidencia"], "amostra": c["amostra"],
                     "acesso_aberto": r.open_access, "bases": [s.source_name for s in r.sources], "doi": r.doi})
    return rows


async def compare(records: list[Record]) -> dict:
    table = comparison_table(records)
    fallback = "Comparação estruturada baseada em metadados e padrões textuais dos resumos (ver tabela)."
    task = ("Compare as publicações: objetivos, delineamento, população/modelo, intervenções, desfechos e conclusões. "
            "Apresente uma tabela comparativa e depois convergências, divergências e lacunas, citando [n] em cada ponto.")
    out = await _llm_or(fallback, task, records)
    out["tabela"] = table
    return out


async def critical_analysis(records: list[Record]) -> dict:
    appraisals = [{"n": i, "titulo": r.title, **classify(r)} for i, r in enumerate(records, 1)]
    fallback = "\n".join(
        f"- [{a['n']}] {a['titulo']}: {a['delineamento']}" + (f" (nível {a['nivel_evidencia']})" if a["nivel_evidencia"] else "")
        + ". Ausentes no resumo: " + (", ".join(c["criterio"] for c in a["checklist"] if not c["presente"]) or "nenhum item") + "."
        for a in appraisals)
    task = ("Faça uma análise crítica da literatura fornecida: para cada fonte, avalie delineamento, risco de viés aparente, validade interna "
            "e externa, limitações e força da evidência (com base apenas no resumo; indique quais itens exigem o texto completo). "
            "Conclua com a força global da evidência e lacunas de pesquisa. Cite [n].")
    out = await _llm_or(fallback, task, records)
    out["avaliacoes"] = appraisals
    out["aviso"] = "A avaliação a partir de resumos é preliminar. Para revisões sistemáticas, use ferramentas validadas (RoB 2, ROBINS-I, AMSTAR 2, GRADE) no texto completo."
    return out


async def review_support(records: list[Record], question: str | None) -> dict:
    by_design: dict[str, list[int]] = collections.defaultdict(list)
    for i, r in enumerate(records, 1):
        by_design[classify(r)["delineamento"]].append(i)
    years = [r.year for r in records if r.year]
    fallback = "## Estrutura sugerida para a revisão\n\n" + (f"**Pergunta:** {question}\n\n" if question else "") + \
        f"Corpus: {len(records)} documentos" + (f", publicados entre {min(years)} e {max(years)}" if years else "") + ".\n\n" + \
        "\n".join(f"### {d}\n" + "\n".join(f"- {records[i - 1].title} [{i}]" for i in idx) for d, idx in by_design.items())
    task = ("Redija um rascunho de revisão bibliográfica" + (f" para a pergunta: '{question}'" if question else "") +
            ". Estrutura: Introdução, Síntese por eixos temáticos, Discussão (convergências/divergências), Lacunas e Conclusão. "
            "Cada afirmação deve citar [n]. Não extrapole além dos resumos.")
    out = await _llm_or(fallback, task, records)
    out["agrupamento"] = {d: idx for d, idx in by_design.items()}
    return out
