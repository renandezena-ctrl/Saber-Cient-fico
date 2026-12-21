"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { downloadRefs } from "@/components/download";
import { RecordCard } from "@/components/RecordCard";
import { SearchBox } from "@/components/SearchBox";
import { SourcesPanel } from "@/components/SourcesPanel";
import { api } from "@/lib/api";
import { readSelection, recId, toggleSelection, useSelection } from "@/lib/selection";
import { FIELD_LABELS, type Category, type SearchField, type SearchResponse } from "@/lib/types";

const PAGE = 20;

export function Results() {
  const sp = useSearchParams();
  const q = sp.get("q") || "";
  const field = (sp.get("campo") || "all") as SearchField;
  const from = sp.get("de") || "";
  const to = sp.get("ate") || "";
  const cat = sp.get("cat") || "";
  const bases = sp.get("bases") || "";
  const [limit, setLimit] = useState(10);
  const [data, setData] = useState<SearchResponse | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [cats, setCats] = useState<Category[]>([]);
  const [fType, setFType] = useState("");
  const [fSrc, setFSrc] = useState("");
  const [fOA, setFOA] = useState(false);
  const [sort, setSort] = useState("rel");
  const [page, setPage] = useState(1);
  const sel = useSelection();

  useEffect(() => {
    api<Category[]>("/api/categories").then(setCats).catch(() => {});
  }, []);

  useEffect(() => {
    if (!q) return;
    setLoading(true);
    setErr(null);
    setData(null);
    setPage(1);
    api<SearchResponse>("/api/search", {
      json: {
        q, field, limit,
        year_from: from ? Number(from) : null,
        year_to: to ? Number(to) : null,
        category: cat || null,
        sources: bases ? bases.split(",") : null,
      },
    })
      .then(setData)
      .catch((e) => setErr(e.message))
      .finally(() => setLoading(false));
  }, [q, field, from, to, cat, bases, limit]);

  const filtered = useMemo(() => {
    if (!data) return [];
    let r = data.records.filter((x) => (!fType || x.doc_type === fType) && (!fSrc || x.sources.some((s) => s.source === fSrc)) && (!fOA || x.open_access));
    if (sort === "new") r = [...r].sort((a, b) => (b.year || 0) - (a.year || 0));
    if (sort === "old") r = [...r].sort((a, b) => (a.year || 9999) - (b.year || 9999));
    if (sort === "bases") r = [...r].sort((a, b) => b.sources.length - a.sources.length || b.score - a.score);
    return r;
  }, [data, fType, fSrc, fOA, sort]);

  const types = useMemo(() => Array.from(new Set(data?.records.map((r) => r.doc_type) || [])), [data]);
  const srcs = useMemo(() => data?.sources.filter((s) => s.status === "ok" && s.count > 0) || [], [data]);
  const selIds = new Set(sel.map(recId));
  const pageRecs = filtered.slice((page - 1) * PAGE, page * PAGE);
  const pages = Math.ceil(filtered.length / PAGE);

  function selectPage() {
    const cur = new Set(readSelection().map(recId));
    pageRecs.filter((r) => !cur.has(recId(r))).forEach(toggleSelection);
  }

  return (
    <>
      <div className="page-head">
        <div className="container">
          <div className="crumbs">
            <Link href="/">Início</Link> › Resultados
          </div>
          <SearchBox compact initial={{ q, field, from, to, cat }} categories={cats} key={`${q}|${field}|${from}|${to}|${cat}`} />
        </div>
      </div>
      <div className="container results-layout">
        {!q && <div className="alert info">Digite um termo para pesquisar em todas as bases.</div>}
        {loading && (
          <div className="card loading">
            <span className="spinner" />
            <div>
              <strong>Pesquisando simultaneamente nas bases integradas…</strong>
              <br />
              <span className="muted">Cada base é consultada pela sua API oficial, respeitando os limites de requisição. Isso pode levar alguns segundos.</span>
            </div>
          </div>
        )}
        {err && <div className="alert err">Falha na pesquisa: {err}</div>}
        {data && (
          <>
            <div className="card">
              <div className="stats">
                <div className="stat">
                  <b>{data.total_unique}</b>
                  <span>documentos únicos</span>
                </div>
                <div className="stat">
                  <b>{data.total_raw}</b>
                  <span>registros recebidos</span>
                </div>
                <div className="stat">
                  <b>{data.duplicates_merged}</b>
                  <span>duplicações eliminadas</span>
                </div>
                <div className="stat">
                  <b>{data.sources.filter((s) => s.status === "ok").length}</b>
                  <span>bases responderam</span>
                </div>
              </div>
              <p className="muted" style={{ marginTop: 10, marginBottom: 0 }}>
                Consulta: <strong>{q}</strong> em <em>{FIELD_LABELS[field]}</em>
                {from || to ? ` · período ${from || "…"}–${to || "…"}` : ""}
                {cat ? ` · categoria ${cats.find((c) => c.slug === cat)?.name || cat}` : ""}. Duplicatas unidas por DOI, PMID, PMCID, NCT e
                título+ano.
              </p>
            </div>
            <SourcesPanel sources={data.sources} />
            <div className="toolbar">
              <label>
                Tipo{" "}
                <select value={fType} onChange={(e) => { setFType(e.target.value); setPage(1); }}>
                  <option value="">Todos</option>
                  {types.map((t) => (
                    <option key={t}>{t}</option>
                  ))}
                </select>
              </label>
              <label>
                Base{" "}
                <select value={fSrc} onChange={(e) => { setFSrc(e.target.value); setPage(1); }}>
                  <option value="">Todas</option>
                  {srcs.map((s) => (
                    <option key={s.source} value={s.source}>
                      {s.name} ({s.count})
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <input type="checkbox" style={{ width: "auto" }} checked={fOA} onChange={(e) => setFOA(e.target.checked)} /> Acesso aberto
              </label>
              <label>
                Ordenar{" "}
                <select value={sort} onChange={(e) => setSort(e.target.value)}>
                  <option value="rel">Relevância</option>
                  <option value="new">Mais recentes</option>
                  <option value="old">Mais antigos</option>
                  <option value="bases">Nº de bases</option>
                </select>
              </label>
              <label>
                Por base{" "}
                <select value={limit} onChange={(e) => setLimit(Number(e.target.value))}>
                  {[10, 25, 50].map((n) => (
                    <option key={n}>{n}</option>
                  ))}
                </select>
              </label>
              <span className="spacer" />
              <button className="btn small" onClick={selectPage}>Selecionar página</button>
              <button className="btn small" onClick={() => downloadRefs(filtered, "ris")}>Exportar RIS</button>
              <button className="btn small" onClick={() => downloadRefs(filtered, "bibtex")}>BibTeX</button>
              <Link className="btn small primary" href="/selecao">
                Usar seleção ({sel.length})
              </Link>
            </div>
            <p className="muted">{filtered.length} documentos após filtros.</p>
            {pageRecs.map((r, i) => (
              <RecordCard key={recId(r)} r={r} index={(page - 1) * PAGE + i + 1} selected={selIds.has(recId(r))} />
            ))}
            {pages > 1 && (
              <div className="toolbar" style={{ justifyContent: "center" }}>
                <button className="btn small" disabled={page === 1} onClick={() => { setPage(page - 1); window.scrollTo(0, 0); }}>
                  ‹ Anterior
                </button>
                <span>
                  Página {page} de {pages}
                </span>
                <button className="btn small" disabled={page === pages} onClick={() => { setPage(page + 1); window.scrollTo(0, 0); }}>
                  Próxima ›
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </>
  );
}
