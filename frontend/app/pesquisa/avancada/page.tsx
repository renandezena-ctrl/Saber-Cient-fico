"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Category, SourceInfo } from "@/lib/types";

type Row = { op: "AND" | "OR" | "NOT"; field: string; term: string };
const FIELDS: Record<string, string> = { all: "Todos os campos", title: "Título", author: "Autor", journal: "Periódico", molecule: "Molécula/medicamento" };

export default function Avancada() {
  const router = useRouter();
  const [rows, setRows] = useState<Row[]>([{ op: "AND", field: "all", term: "" }, { op: "AND", field: "all", term: "" }]);
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [cat, setCat] = useState("");
  const [cats, setCats] = useState<Category[]>([]);
  const [sources, setSources] = useState<SourceInfo[]>([]);
  const [chosen, setChosen] = useState<string[]>([]);
  const [single, setSingle] = useState<{ field: string; value: string }>({ field: "doi", value: "" });

  useEffect(() => {
    api<Category[]>("/api/categories").then(setCats).catch(() => {});
    api<SourceInfo[]>("/api/sources").then((s) => {
      setSources(s.filter((x) => !x.link_only));
      setChosen(s.filter((x) => x.configured).map((x) => x.id));
    }).catch(() => {});
  }, []);

  const query = rows
    .filter((r) => r.term.trim())
    .map((r, i) => {
      const t = /\s/.test(r.term.trim()) && !r.term.includes('"') ? `"${r.term.trim()}"` : r.term.trim();
      return (i === 0 ? "" : ` ${r.op} `) + t;
    })
    .join("");
  const fieldOfFirst = rows.find((r) => r.term.trim())?.field || "all";

  function go(q: string, field: string) {
    if (!q) return;
    const p = new URLSearchParams({ q });
    if (field !== "all") p.set("campo", field);
    if (from) p.set("de", from);
    if (to) p.set("ate", to);
    if (cat) p.set("cat", cat);
    const enabled = sources.filter((s) => s.configured).map((s) => s.id);
    if (chosen.length && chosen.length !== enabled.length) p.set("bases", chosen.join(","));
    router.push(`/pesquisa?${p}`);
  }

  return (
    <>
      <div className="page-head">
        <div className="container">
          <div className="crumbs"><Link href="/">Início</Link> › Pesquisa avançada</div>
          <h1>Pesquisa avançada</h1>
          <p>Monte estratégias booleanas, busque por identificadores (DOI, PMID), autores, instituições, periódicos ou moléculas, restrinja o período e escolha as bases.</p>
        </div>
      </div>
      <div className="container">
        <section className="card">
          <h2>Busca por identificador ou campo específico</h2>
          <div className="row">
            <label className="form">
              Campo
              <select value={single.field} onChange={(e) => setSingle({ ...single, field: e.target.value })}>
                <option value="doi">DOI</option>
                <option value="pmid">PMID</option>
                <option value="author">Autor</option>
                <option value="affiliation">Instituição / afiliação</option>
                <option value="journal">Periódico</option>
                <option value="molecule">Molécula / medicamento</option>
                <option value="subject">Assunto (descritor MeSH/DeCS)</option>
              </select>
            </label>
            <label className="form" style={{ flex: "3 1 300px" }}>
              Valor
              <input value={single.value} onChange={(e) => setSingle({ ...single, value: e.target.value })} placeholder="Ex.: 10.1056/NEJMoa060989" />
            </label>
            <button className="btn primary" onClick={() => go(single.value.trim(), single.field)}>Pesquisar</button>
          </div>
        </section>

        <section className="card">
          <h2>Construtor booleano</h2>
          <div className="form">
            {rows.map((r, i) => (
              <div className="bool-row" key={i}>
                <select value={r.op} disabled={i === 0} onChange={(e) => setRows(rows.map((x, j) => (j === i ? { ...x, op: e.target.value as Row["op"] } : x)))}>
                  <option>AND</option>
                  <option>OR</option>
                  <option>NOT</option>
                </select>
                <select value={r.field} disabled={i > 0} title={i > 0 ? "O campo da primeira linha vale para toda a expressão" : ""}
                  onChange={(e) => setRows(rows.map((x, j) => (j === i ? { ...x, field: e.target.value } : x)))}>
                  {Object.entries(FIELDS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                </select>
                <input value={r.term} placeholder={i === 0 ? "Ex.: curcumin" : "Ex.: solid lipid nanoparticles"}
                  onChange={(e) => setRows(rows.map((x, j) => (j === i ? { ...x, term: e.target.value } : x)))} />
                <button className="btn" aria-label="Remover linha" disabled={rows.length < 2} onClick={() => setRows(rows.filter((_, j) => j !== i))}>×</button>
              </div>
            ))}
            <div>
              <button className="btn small" onClick={() => setRows([...rows, { op: "AND", field: "all", term: "" }])}>+ Adicionar termo</button>
            </div>
            <div className="row">
              <label>Ano inicial<input type="number" value={from} onChange={(e) => setFrom(e.target.value)} /></label>
              <label>Ano final<input type="number" value={to} onChange={(e) => setTo(e.target.value)} /></label>
              <label>Categoria
                <select value={cat} onChange={(e) => setCat(e.target.value)}>
                  <option value="">Todas</option>
                  {cats.map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
                </select>
              </label>
            </div>
            <div>
              <strong>Bases</strong>{" "}
              <button className="btn link" onClick={() => setChosen(sources.filter((s) => s.configured).map((s) => s.id))}>todas</button>
              <button className="btn link" onClick={() => setChosen([])}>nenhuma</button>
              <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))", gap: 6, marginTop: 6 }}>
                {sources.map((s) => (
                  <label key={s.id} style={{ opacity: s.configured ? 1 : 0.5 }} title={s.configured ? s.description : `Requer: ${s.requires.join(", ")}`}>
                    <input type="checkbox" style={{ width: "auto" }} disabled={!s.configured} checked={chosen.includes(s.id)}
                      onChange={(e) => setChosen(e.target.checked ? [...chosen, s.id] : chosen.filter((x) => x !== s.id))} /> {s.name}
                  </label>
                ))}
              </div>
            </div>
            <p>Expressão gerada:</p>
            <pre className="code">{query || "—"}</pre>
            <div>
              <button className="btn primary big" disabled={!query} onClick={() => go(query, fieldOfFirst)}>PESQUISAR EM TODAS AS BASES SELECIONADAS</button>
            </div>
            <p className="muted">Bases que não aceitam operadores booleanos (Crossref, Semantic Scholar) recebem os termos sem operadores, como determina a documentação de cada API.</p>
          </div>
        </section>
      </div>
    </>
  );
}
