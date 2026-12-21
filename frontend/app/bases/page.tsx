"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { SourceInfo } from "@/lib/types";

type Test = { source: string; ok: boolean; status: string; results: number; latency_ms: number; message?: string };

export default function Bases() {
  const [src, setSrc] = useState<SourceInfo[] | null>(null);
  const [tests, setTests] = useState<Record<string, Test>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const load = () => api<SourceInfo[]>("/api/sources").then(setSrc).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);

  async function testAll() {
    setBusy("all");
    try {
      const r = await api<Test[]>("/api/sources/test", { method: "POST" });
      setTests(Object.fromEntries(r.map((t) => [t.source, t])));
      load();
    } catch (e) { setErr((e as Error).message); }
    setBusy(null);
  }
  async function testOne(id: string) {
    setBusy(id);
    try {
      const t = await api<Test>(`/api/sources/${id}/test`, { method: "POST" });
      setTests((p) => ({ ...p, [id]: t }));
    } catch (e) { setErr((e as Error).message); }
    setBusy(null);
  }

  const groups: [string, (s: SourceInfo) => boolean][] = [
    ["APIs abertas", (s) => s.access === "aberta"],
    ["Chave gratuita (cadastro)", (s) => s.access === "chave gratuita"],
    ["Credencial institucional", (s) => s.access === "credencial institucional" && !s.link_only],
    ["Sem API pública de busca (link para o site oficial)", (s) => s.link_only],
  ];
  return (
    <>
      <div className="page-head">
        <div className="container">
          <div className="crumbs"><Link href="/">Início</Link> › Bases de dados</div>
          <h1>Bases de dados e status das integrações</h1>
          <p>Transparência sobre cada fonte: como é acessada, se está configurada e o resultado do último teste real de conexão.</p>
          <button className="btn primary" onClick={testAll} disabled={!!busy}>{busy === "all" ? "Testando todas…" : "Testar todas as conexões agora"}</button>
        </div>
      </div>
      <div className="container">
        {err && <div className="alert err">{err}</div>}
        {!src && !err && <div className="loading"><span className="spinner" /> Carregando…</div>}
        {src && groups.map(([title, f]) => (
          <section className="card" key={title}>
            <h2>{title}</h2>
            <div className="table-wrap">
              <table>
                <thead><tr><th>Base</th><th>Conteúdo</th><th>Configuração</th><th>Último teste</th><th></th></tr></thead>
                <tbody>
                  {src.filter(f).map((s) => {
                    const t = tests[s.id];
                    const lc = t ? { ok: t.ok, status: t.status, latency_ms: t.latency_ms, results: t.results, message: t.message, checked_at: "agora" } : s.last_check;
                    return (
                      <tr key={s.id}>
                        <td>
                          <a href={s.homepage} target="_blank" rel="noopener noreferrer"><strong>{s.name}</strong></a>
                          <div className="muted" style={{ fontSize: ".82rem" }}>{s.description}</div>
                          {s.via && <div style={{ fontSize: ".8rem", color: "#6b4200" }}>Via: {s.via}</div>}
                          <div style={{ fontSize: ".8rem" }}>
                            <a href={s.api_docs} target="_blank" rel="noopener noreferrer">Documentação da API</a>
                            {s.terms_url && <> · <a href={s.terms_url} target="_blank" rel="noopener noreferrer">Termos de uso</a></>}
                            {s.rate_per_second && !s.link_only ? <span className="muted"> · limite aplicado: {s.rate_per_second} req/s</span> : null}
                          </div>
                        </td>
                        <td>{s.content}</td>
                        <td>
                          {s.link_only ? <span className="st st-link">link externo</span> : s.configured ? <span className="st st-ok">ativa</span> : <span className="st st-nc">requer {s.requires.join(" + ")}</span>}
                          {s.optional_keys.length > 0 && <div className="muted" style={{ fontSize: ".78rem" }}>Opcional: {s.optional_keys.join(", ")}</div>}
                        </td>
                        <td>
                          {lc ? (
                            <>
                              <span className={lc.ok ? "st st-ok" : lc.status === "falha" ? "st st-erro" : "st st-nc"}>{lc.status}</span>
                              <div className="muted" style={{ fontSize: ".78rem" }}>
                                {lc.results} resultados · {lc.latency_ms} ms · {lc.checked_at === "agora" ? "agora" : new Date(lc.checked_at).toLocaleString("pt-BR")}
                              </div>
                              {lc.message && <div style={{ fontSize: ".78rem" }}>{lc.message}</div>}
                            </>
                          ) : <span className="muted">não testada</span>}
                        </td>
                        <td>
                          {s.link_only ? (
                            s.external_search_example && <a className="btn small" href={s.external_search_example.replace(/aspirin/, "")} target="_blank" rel="noopener noreferrer">Abrir ↗</a>
                          ) : (
                            <button className="btn small" disabled={!!busy} onClick={() => testOne(s.id)}>{busy === s.id ? "…" : "Testar"}</button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>
        ))}
        <section className="card">
          <h2>Como ativar mais bases</h2>
          <p>Defina as credenciais no arquivo <code>.env</code> do backend e reinicie o serviço. As bases comerciais (Scopus, Web of Science, Dimensions, Embase) só devem ser ativadas com autorização da sua instituição, respeitando os contratos de licença.</p>
        </section>
      </div>
    </>
  );
}
