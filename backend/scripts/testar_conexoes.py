"""Testa cada fonte com uma consulta real e gera um relatório (Markdown + JSON).

Uso: python -m scripts.testar_conexoes [consulta]
"""
import asyncio
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from app.connectors.base import NotConfigured
from app.connectors.registry import CONNECTORS
from app.models import SearchQuery
from app.services.search import _error_message


async def test(c, q: str) -> dict:
    t = time.monotonic()
    base = {"id": c.id, "fonte": c.name, "acesso": c.access, "via": c.via}
    if c.link_only:
        return {**base, "status": "LINK EXTERNO (sem API pública de busca)", "ok": False, "resultados": 0, "ms": 0, "detalhe": c.via}
    try:
        recs = await asyncio.wait_for(c.search(SearchQuery(q=c.health_query if q == "-" else q, limit=3)), 40)
        ms = int((time.monotonic() - t) * 1000)
        ex = recs[0] if recs else None
        return {**base, "status": "INTEGRADA" if recs else "SEM RESULTADOS", "ok": bool(recs), "resultados": len(recs), "ms": ms,
                "detalhe": (f"{ex.title[:90]} | DOI {ex.doi or '-'} | ano {ex.year or '-'} | resumo {'sim' if ex.abstract else 'não'}") if ex else ""}
    except NotConfigured as e:
        return {**base, "status": "NÃO CONFIGURADA (requer credencial)", "ok": False, "resultados": 0, "ms": 0, "detalhe": f"Defina {e}"}
    except Exception as e:  # noqa: BLE001
        return {**base, "status": "FALHA", "ok": False, "resultados": 0, "ms": int((time.monotonic() - t) * 1000), "detalhe": _error_message(e)}


async def main() -> None:
    q = sys.argv[1] if len(sys.argv) > 1 else "-"
    res = await asyncio.gather(*(test(c, q) for c in CONNECTORS))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [f"# Relatório de conexões — {now}", "", f"Consulta: `{q if q != '-' else 'consulta padrão de cada fonte (aspirin)'}`", "",
             "| Fonte | Acesso | Status | Resultados | Tempo (ms) | Detalhe |", "|---|---|---|---|---|---|"]
    for r in res:
        lines.append(f"| {r['fonte']} | {r['acesso']} | {r['status']} | {r['resultados']} | {r['ms']} | {r['detalhe'].replace('|', '/')} |")
    ok = sum(r["ok"] for r in res)
    lines += ["", f"**{ok} de {len(res)} fontes integradas e respondendo nesta execução.**"]
    out = Path(__file__).resolve().parent.parent / "relatorio_conexoes"
    out.mkdir(exist_ok=True)
    (out / "relatorio.md").write_text("\n".join(lines), encoding="utf-8")
    (out / "relatorio.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    asyncio.run(main())
