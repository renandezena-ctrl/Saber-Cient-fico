"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { downloadRefs } from "@/components/download";
import { api } from "@/lib/api";
import { toggleSelection } from "@/lib/selection";
import type { Rec } from "@/lib/types";

type Item = { id: number; collection: string; note?: string; record: Rec; created_at: string };
type Ref = { html: string; text: string };

export default function Referencias() {
  const [items, setItems] = useState<Item[] | null>(null);
  const [style, setStyle] = useState("abnt");
  const [refs, setRefs] = useState<Ref[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const load = () => api<Item[]>("/api/library").then(setItems).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  useEffect(() => {
    if (!items?.length) { setRefs([]); return; }
    api<Ref[]>("/api/references/format", { json: { records: items.slice(0, 50).map((i) => i.record), style } }).then(setRefs).catch(() => {});
  }, [items, style]);
  // ABNT e APA ordenam alfabeticamente; Vancouver mantém a ordem de citação
  const order = refs.map((r, i) => ({ r, i, item: items![i] }));
  if (style !== "vancouver") order.sort((a, b) => a.r.text.localeCompare(b.r.text, "pt-BR"));
  async function remove(id: number) {
    await api(`/api/library/${id}`, { method: "DELETE" });
    load();
  }
  return (
    <>
      <div className="page-head">
        <div className="container">
          <div className="crumbs"><Link href="/">Início</Link> › Referências</div>
          <h1>Minha biblioteca de referências</h1>
          <p>Organize as publicações salvas e gere a lista de referências em ABNT, Vancouver ou APA, ou exporte para Zotero, Mendeley e EndNote (RIS/BibTeX).</p>
          <div className="row" style={{ maxWidth: 700 }}>
            <label>Estilo
              <select value={style} onChange={(e) => setStyle(e.target.value)}>
                <option value="abnt">ABNT NBR 6023:2018</option>
                <option value="vancouver">Vancouver</option>
                <option value="apa">APA 7ª edição</option>
              </select>
            </label>
            <button className="btn" disabled={!refs.length} onClick={() => navigator.clipboard.writeText(order.map((o, k) => (style === "vancouver" ? `${k + 1}. ` : "") + o.r.text).join("\n\n"))}>Copiar lista</button>
            <button className="btn" disabled={!items?.length} onClick={() => downloadRefs(items!.map((i) => i.record), "ris")}>RIS</button>
            <button className="btn" disabled={!items?.length} onClick={() => downloadRefs(items!.map((i) => i.record), "bibtex")}>BibTeX</button>
          </div>
        </div>
      </div>
      <div className="container">
        {err && <div className="alert err">{err}</div>}
        {items && !items.length && <div className="alert info">Sua biblioteca está vazia. Salve documentos a partir da página de detalhes ou da seleção.</div>}
        {order.length > 0 && (
          <section className="card">
            {order.map((o, k) => (
              <div className="ref-item" key={o.item.id}>
                <p dangerouslySetInnerHTML={{ __html: (style === "vancouver" ? `${k + 1}. ` : "") + o.r.html }} />
                <button className="btn small" onClick={() => navigator.clipboard.writeText(o.r.text)}>Copiar</button>{" "}
                <button className="btn small" onClick={() => toggleSelection(o.item.record)}>Selecionar/desmarcar</button>{" "}
                <button className="btn small" onClick={() => remove(o.item.id)}>Remover</button>
              </div>
            ))}
          </section>
        )}
      </div>
    </>
  );
}
