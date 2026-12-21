"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { recId, toggleSelection, useSelection } from "@/lib/selection";
import type { Rec } from "@/lib/types";

type Ref = { style: string; html: string; text: string };
const NAMES: Record<string, string> = { abnt: "ABNT NBR 6023:2018", vancouver: "Vancouver (ICMJE/NLM)", apa: "APA 7ª edição" };

export default function Documento() {
  const [r, setR] = useState<Rec | null>(null);
  const [refs, setRefs] = useState<Ref[]>([]);
  const [msg, setMsg] = useState("");
  const sel = useSelection();
  useEffect(() => {
    try {
      const d = sessionStorage.getItem("saber:documento");
      if (d) setR(JSON.parse(d));
    } catch {}
  }, []);
  useEffect(() => {
    if (!r) return;
    Promise.all(["abnt", "vancouver", "apa"].map((style) => api<Ref[]>("/api/references/format", { json: { records: [r], style } }).then((x) => x[0])))
      .then(setRefs)
      .catch(() => {});
  }, [r]);
  if (!r)
    return (
      <div className="container section">
        <div className="alert info">Nenhum documento aberto. <Link href="/">Faça uma pesquisa</Link> e clique em “Detalhes e referência”.</div>
      </div>
    );
  const selected = sel.some((x) => recId(x) === recId(r));
  async function save() {
    const res = await api<{ duplicado: boolean }>("/api/library", { json: { record: r } });
    setMsg(res.duplicado ? "Já estava na sua biblioteca." : "Salvo na biblioteca de referências.");
  }
  const rows: [string, React.ReactNode][] = [
    ["Autores", r.authors.join("; ") || "—"],
    ["Periódico / fonte", r.journal || "—"],
    ["Ano", r.year || "—"],
    ["Editora / instituição", r.publisher || "—"],
    ["Tipo", r.doc_type],
    ["DOI", r.doi ? <a href={`https://doi.org/${r.doi}`} target="_blank" rel="noopener noreferrer">{r.doi}</a> : "—"],
    ["PMID", r.pmid ? <a href={`https://pubmed.ncbi.nlm.nih.gov/${r.pmid}/`} target="_blank" rel="noopener noreferrer">{r.pmid}</a> : "—"],
    ["PMCID", r.pmcid ? <a href={`https://pmc.ncbi.nlm.nih.gov/articles/${r.pmcid}/`} target="_blank" rel="noopener noreferrer">{r.pmcid}</a> : "—"],
    ["Acesso aberto", r.open_access === true ? "Sim" : r.open_access === false ? "Não" : "Não informado"],
    ["Idioma", r.language || "—"],
    ...Object.entries(r.other_ids || {}).map(([k, v]) => [k, /^https?:/.test(v) ? <a href={v} target="_blank" rel="noopener noreferrer">{v}</a> : v] as [string, React.ReactNode]),
  ];
  return (
    <>
      <div className="page-head">
        <div className="container">
          <div className="crumbs"><Link href="/">Início</Link> › Documento</div>
          <span className="badge type">{r.doc_type}</span>
          <h1 style={{ marginTop: 8 }}>{r.title}</h1>
          <p>
            <a className="btn primary" href={r.url || (r.doi ? `https://doi.org/${r.doi}` : "#")} target="_blank" rel="noopener noreferrer">Acessar o original ↗</a>{" "}
            <button className="btn" onClick={() => toggleSelection(r)}>{selected ? "Remover da seleção" : "Adicionar à seleção"}</button>{" "}
            <button className="btn" onClick={save}>Salvar na biblioteca</button> <span className="muted">{msg}</span>
          </p>
        </div>
      </div>
      <div className="container">
        <section className="card">
          <h2>Resumo</h2>
          <p style={{ whiteSpace: "pre-line" }}>{r.abstract || "Resumo não disponibilizado pelas bases consultadas."}</p>
          {r.keywords.length > 0 && (
            <>
              <h3>Palavras-chave e descritores</h3>
              <p>{r.keywords.map((k) => <Link key={k} className="chip" href={`/pesquisa?q=${encodeURIComponent(k)}`}>{k}</Link>)}</p>
            </>
          )}
        </section>
        <section className="card">
          <h2>Metadados</h2>
          <div className="table-wrap"><table><tbody>{rows.map(([k, v]) => <tr key={k}><th style={{ width: 200 }}>{k}</th><td>{v}</td></tr>)}</tbody></table></div>
        </section>
        <section className="card">
          <h2>Encontrado nas bases</h2>
          <ul>{r.sources.map((s) => <li key={s.source}><a href={s.url || "#"} target="_blank" rel="noopener noreferrer">{s.source_name}</a>{s.native_id ? <span className="muted"> — id {s.native_id}</span> : null}</li>)}</ul>
        </section>
        <section className="card">
          <h2>Como citar</h2>
          {refs.map((x) => (
            <div key={x.style} className="ref-item">
              <strong>{NAMES[x.style]}</strong>
              <p dangerouslySetInnerHTML={{ __html: x.html }} />
              <button className="btn small" onClick={() => navigator.clipboard.writeText(x.text)}>Copiar</button>
            </div>
          ))}
          <p className="muted">Confira volume, número e páginas no original: nem todas as APIs fornecem esses campos.</p>
        </section>
      </div>
    </>
  );
}
