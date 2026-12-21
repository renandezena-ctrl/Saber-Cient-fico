"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AiResult, type AiOut } from "@/components/AiResult";
import { BarChart } from "@/components/BarChart";
import { downloadRefs } from "@/components/download";
import { api } from "@/lib/api";
import { recId, removeFromSelection, useSelection } from "@/lib/selection";

/* eslint-disable @typescript-eslint/no-explicit-any */
type Any = any;

const ENDPOINT: Record<string, string> = {
  estrategia: "/api/ai/strategy", sinonimos: "/api/ai/synonyms", "palavras-chave": "/api/ai/keywords", tendencias: "/api/ai/trends",
  resumo: "/api/ai/summarize", comparar: "/api/ai/compare", "analise-critica": "/api/ai/critical", revisao: "/api/ai/review",
};

export function Module({ slug, input }: { slug: string; input: string }) {
  const sp = useSearchParams();
  const sel = useSelection();
  const [text, setText] = useState(sp.get("q") || "");
  const [question, setQuestion] = useState("");
  const [yf, setYf] = useState("");
  const [yt, setYt] = useState("");
  const [out, setOut] = useState<Any>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  async function run() {
    setBusy(true); setErr(null); setOut(null);
    try {
      let body: Any;
      if (input === "selecao") body = { records: sel, ...(slug === "revisao" ? { question: question || null } : {}) };
      else if (slug === "sinonimos") body = { term: text };
      else if (slug === "tendencias") body = { q: text, year_from: yf ? Number(yf) : null, year_to: yt ? Number(yt) : null };
      else body = { topic: text };
      if (slug === "referencias") {
        const styles = await Promise.all(["abnt", "vancouver", "apa"].map((s) => api<Any[]>("/api/references/format", { json: { records: sel, style: s } })));
        setOut({ abnt: styles[0], vancouver: styles[1], apa: styles[2] });
      } else setOut(await api(ENDPOINT[slug], { json: body }));
    } catch (e) { setErr((e as Error).message); }
    setBusy(false);
  }
  useEffect(() => { if (sp.get("q") && input !== "selecao") run(); /* execução direta via link */ // eslint-disable-next-line
  }, []);

  const needSel = input === "selecao";
  const minSel = slug === "comparar" ? 2 : 1;
  return (
    <>
      <section className="card">
        {needSel ? (
          <>
            <h2>Publicações selecionadas ({sel.length})</h2>
            {!sel.length && <div className="alert info">Selecione publicações nos resultados de uma <Link href="/">pesquisa</Link> (caixa à esquerda de cada item).</div>}
            <ol>{sel.map((r) => <li key={recId(r)}>{r.title} <span className="muted">({r.year || "s.d."})</span> <button className="btn link small" onClick={() => removeFromSelection(recId(r))}>remover</button></li>)}</ol>
            {slug === "revisao" && <label className="form">Pergunta de pesquisa (opcional)<input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ex.: Nanopartículas lipídicas aumentam a biodisponibilidade oral da curcumina?" /></label>}
          </>
        ) : (
          <div className="form">
            <label>{slug === "sinonimos" ? "Termo, conceito ou molécula" : "Tema de pesquisa"}
              <input value={text} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === "Enter" && text.trim() && run()}
                placeholder={slug === "estrategia" ? "Ex.: nanopartículas e curcumina, câncer de mama" : slug === "sinonimos" ? "Ex.: paracetamol" : "Ex.: solid lipid nanoparticles"} />
            </label>
            {slug === "tendencias" && <div className="row"><label>Ano inicial<input type="number" value={yf} onChange={(e) => setYf(e.target.value)} placeholder="20 anos atrás" /></label><label>Ano final<input type="number" value={yt} onChange={(e) => setYt(e.target.value)} /></label></div>}
          </div>
        )}
        <p style={{ marginTop: 12 }}>
          <button className="btn primary" disabled={busy || (needSel ? sel.length < minSel : text.trim().length < 2)} onClick={run}>{busy ? "Processando…" : "Executar"}</button>
          {slug === "comparar" && sel.length < 2 && <span className="muted"> Selecione ao menos 2 publicações.</span>}
        </p>
      </section>
      {busy && <div className="loading"><span className="spinner" /> Consultando as fontes…</div>}
      {err && <div className="alert err">{err}</div>}
      {out && <Output slug={slug} out={out} />}
    </>
  );
}

function Output({ slug, out }: { slug: string; out: Any }) {
  const sel = useSelection();
  if (slug === "estrategia")
    return (
      <>
        <section className="card">
          <h2>Estratégias prontas</h2>
          {Object.entries(out.estrategias as Record<string, string>).map(([k, v]) => (
            <div key={k} style={{ marginBottom: 14 }}>
              <strong>{{ pubmed: "PubMed / PMC", europepmc: "Europe PMC", geral: "Genérica (OpenAlex, DOAJ, CORE, BVS)", scopus: "Scopus / Embase" }[k] || k}</strong>
              <pre className="code">{v}</pre>
              <button className="btn small" onClick={() => navigator.clipboard.writeText(v)}>Copiar</button>{" "}
              {k === "pubmed" && <a className="btn small" href={`https://pubmed.ncbi.nlm.nih.gov/?term=${encodeURIComponent(v)}`} target="_blank" rel="noopener noreferrer">Abrir no PubMed ↗</a>}{" "}
              {k === "geral" && <Link className="btn small" href={`/pesquisa?q=${encodeURIComponent(v)}`}>Pesquisar em todas as bases</Link>}
            </div>
          ))}
        </section>
        <section className="card">
          <h2>Conceitos identificados</h2>
          <div className="table-wrap"><table><thead><tr><th>Conceito</th><th>Termo em inglês</th><th>Descritor MeSH</th><th>Sinônimos usados</th></tr></thead>
            <tbody>{out.conceitos.map((c: Any) => (
              <tr key={c.conceito}><td>{c.conceito}</td><td>{c.termo_ingles || "—"}{c.traducao && <div className="muted" style={{ fontSize: ".78rem" }}>{c.traducao}</div>}</td>
                <td>{c.mesh ? <a href={c.mesh.url} target="_blank" rel="noopener noreferrer">{c.mesh.heading} ({c.mesh.ui})</a> : <span className="muted">não encontrado — digite o termo em inglês</span>}</td>
                <td>{c.sinonimos.join("; ")}</td></tr>))}</tbody></table></div>
          <p className="method">{out.metodo}</p>
          <ul>{out.orientacoes.map((o: string) => <li key={o}>{o}</li>)}</ul>
        </section>
      </>
    );
  if (slug === "sinonimos")
    return (
      <section className="card">
        <h2>Sinônimos de “{out.termo}”</h2>
        {out.termo_consultado !== out.termo && <p className="muted">Consultado como: {out.termo_consultado}</p>}
        <h3>MeSH (NLM)</h3>
        {out.mesh ? (<><p><a href={out.mesh.url} target="_blank" rel="noopener noreferrer"><strong>{out.mesh.heading}</strong> ({out.mesh.ui})</a></p><p className="muted">{out.mesh.scope_note}</p><p>{out.mesh.entry_terms.map((t: string) => <span className="chip" key={t}>{t}</span>)}</p></>) : <p className="muted">Sem descritor MeSH correspondente.</p>}
        <h3>PubChem</h3>
        {out.pubchem ? <><p><a href={out.pubchem.url} target="_blank" rel="noopener noreferrer">CID {out.pubchem.cid}</a></p><p>{out.pubchem.synonyms.map((t: string) => <span className="chip" key={t}>{t}</span>)}</p></> : <p className="muted">Não é um composto registrado no PubChem.</p>}
        <h3>DeCS (BIREME)</h3>
        {out.decs ? <pre className="code">{JSON.stringify(out.decs.descritores, null, 2)}</pre> : <p className="muted">Disponível quando BVS_API_KEY estiver configurada.</p>}
        <p className="method">{out.metodo}</p>
      </section>
    );
  if (slug === "palavras-chave")
    return (
      <section className="card">
        <h2>Nos {out.documentos_analisados} documentos recuperados</h2>
        <div className="table-wrap"><table><thead><tr><th>Termo</th><th>Frequência</th><th>Exemplos</th></tr></thead>
          <tbody>{out.dos_resultados.map((k: Any) => <tr key={k.termo}><td><Link href={`/pesquisa?q=${encodeURIComponent(k.termo)}`}>{k.termo}</Link></td><td>{k.frequencia}</td>
            <td style={{ fontSize: ".82rem" }}>{k.exemplos.map((e: Any) => <div key={e.title}><a href={e.url} target="_blank" rel="noopener noreferrer">{e.title}</a></div>)}</td></tr>)}</tbody></table></div>
        <h2 style={{ marginTop: 18 }}>No corpus completo do OpenAlex</h2>
        <p>{out.no_openalex.map((k: Any) => <span className="chip" key={k.termo}>{k.termo} ({k.trabalhos.toLocaleString("pt-BR")})</span>)}</p>
        <p className="method">{out.metodo}</p>
      </section>
    );
  if (slug === "tendencias")
    return (
      <section className="card">
        <h2>Publicações por ano — “{out.consulta}”</h2>
        <BarChart data={out.por_ano.map((d: Any) => ({ x: d.ano, y: d.trabalhos }))} label={`Trabalhos indexados por ano (${out.periodo[0]}–${out.periodo[1]}). ${out.nota}`} />
        {out.crescimento_ultimos_3_anos_pct !== null && <p><strong>Variação dos últimos 3 anos em relação aos 3 anteriores:</strong> {out.crescimento_ultimos_3_anos_pct > 0 ? "+" : ""}{out.crescimento_ultimos_3_anos_pct}%</p>}
        {[["Tópicos principais", "topicos", "nome"], ["Países", "paises", "pais"], ["Periódicos", "periodicos", "nome"]].map(([t, k, n]) => (
          <div key={k}><h3>{t}</h3><div className="table-wrap"><table><tbody>{out[k].map((x: Any) => <tr key={x[n]}><td>{x[n]}</td><td style={{ textAlign: "right" }}>{x.trabalhos.toLocaleString("pt-BR")}</td></tr>)}</tbody></table></div></div>
        ))}
        <p className="method">Fonte: <a href={out.url} target="_blank" rel="noopener noreferrer">{out.fonte}</a></p>
      </section>
    );
  if (slug === "referencias")
    return (
      <section className="card">
        {(["abnt", "vancouver", "apa"] as const).map((s) => (
          <div key={s} style={{ marginBottom: 18 }}>
            <h2>{{ abnt: "ABNT NBR 6023:2018", vancouver: "Vancouver", apa: "APA 7ª ed." }[s]}</h2>
            {out[s].map((r: Any, i: number) => <p key={i} className="ref-item" dangerouslySetInnerHTML={{ __html: (s === "vancouver" ? `${i + 1}. ` : "") + r.html }} />)}
            <button className="btn small" onClick={() => navigator.clipboard.writeText(out[s].map((r: Any, i: number) => (s === "vancouver" ? `${i + 1}. ` : "") + r.text).join("\n\n"))}>Copiar lista</button>
          </div>
        ))}
        <button className="btn" onClick={() => downloadRefs(sel, "ris")}>Exportar RIS</button> <button className="btn" onClick={() => downloadRefs(sel, "bibtex")}>Exportar BibTeX</button>
      </section>
    );
  return (
    <>
      {out.aviso && <div className="alert warn">{out.aviso}</div>}
      {(out.tabela || out.avaliacoes) && (
        <section className="card">
          <h2>{out.tabela ? "Tabela comparativa" : "Avaliação por publicação"}</h2>
          <div className="table-wrap"><table>
            <thead><tr><th>#</th><th>Publicação</th><th>Delineamento</th><th>Nível de evidência</th><th>Amostra</th>{out.avaliacoes && <th>Itens ausentes no resumo</th>}{out.tabela && <th>Ano / periódico</th>}</tr></thead>
            <tbody>{(out.tabela || out.avaliacoes).map((r: Any) => (
              <tr key={r.n}><td>[{r.n}]</td><td>{r.titulo}</td><td>{r.delineamento}</td><td>{r.nivel_evidencia ?? "—"}</td><td>{r.amostra ?? "—"}</td>
                {out.avaliacoes && <td style={{ fontSize: ".82rem" }}>{r.checklist.filter((c: Any) => !c.presente).map((c: Any) => c.criterio).join("; ") || "—"}</td>}
                {out.tabela && <td>{r.ano ?? "—"} · {r.periodico ?? "—"}</td>}</tr>))}</tbody>
          </table></div>
          <p className="method">Nível de evidência adaptado do Oxford CEBM (1 = mais alto). Classificação automática a partir do título e do resumo; confirme no texto completo.</p>
        </section>
      )}
      <AiResult out={out as AiOut} />
    </>
  );
}
