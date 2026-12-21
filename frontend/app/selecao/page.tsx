"use client";
import Link from "next/link";
import { useState } from "react";
import { downloadRefs } from "@/components/download";
import { RecordCard } from "@/components/RecordCard";
import { api } from "@/lib/api";
import { clearSelection, recId, useSelection } from "@/lib/selection";

const TOOLS = [
  ["resumo", "Resumir"], ["comparar", "Comparar"], ["analise-critica", "Análise crítica"], ["revisao", "Apoio à revisão"], ["referencias", "Gerar referências"],
];

export default function Selecao() {
  const sel = useSelection();
  const [msg, setMsg] = useState("");
  async function saveAll() {
    let n = 0;
    for (const r of sel) {
      const res = await api<{ duplicado: boolean }>("/api/library", { json: { record: r } });
      if (!res.duplicado) n++;
    }
    setMsg(`${n} novas referências salvas na biblioteca.`);
  }
  return (
    <>
      <div className="page-head">
        <div className="container">
          <div className="crumbs"><Link href="/">Início</Link> › Seleção</div>
          <h1>Publicações selecionadas ({sel.length})</h1>
          <p>Use a seleção nas ferramentas de IA, gere referências ou salve na sua biblioteca. Máximo de 50 itens.</p>
          <p>
            {TOOLS.map(([k, v]) => <Link key={k} className="btn" style={{ marginRight: 6, marginBottom: 6 }} href={`/ia/${k}`}>{v}</Link>)}
          </p>
          <p>
            <button className="btn" disabled={!sel.length} onClick={saveAll}>Salvar todas na biblioteca</button>{" "}
            <button className="btn" disabled={!sel.length} onClick={() => downloadRefs(sel, "ris")}>Exportar RIS</button>{" "}
            <button className="btn" disabled={!sel.length} onClick={() => downloadRefs(sel, "bibtex")}>Exportar BibTeX</button>{" "}
            <button className="btn" disabled={!sel.length} onClick={clearSelection}>Limpar seleção</button> <span className="muted">{msg}</span>
          </p>
        </div>
      </div>
      <div className="container">
        {!sel.length && <div className="alert info">Nenhuma publicação selecionada. Marque a caixa ao lado dos resultados de uma <Link href="/">pesquisa</Link>.</div>}
        {sel.map((r, i) => <RecordCard key={recId(r)} r={r} index={i + 1} selected />)}
      </div>
    </>
  );
}
