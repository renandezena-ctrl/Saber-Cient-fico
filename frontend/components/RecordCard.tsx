"use client";
import Link from "next/link";
import { useState } from "react";
import { openRecord, recId, toggleSelection } from "@/lib/selection";
import type { Rec } from "@/lib/types";

export function RecordCard({ r, selected, index }: { r: Rec; selected?: boolean; index?: number }) {
  const [open, setOpen] = useState(false);
  const authors = r.authors.length > 6 ? r.authors.slice(0, 6).join("; ") + " et al." : r.authors.join("; ");
  const link = r.url || (r.doi ? `https://doi.org/${r.doi}` : undefined);
  return (
    <article className={selected ? "rec selected" : "rec"}>
      <div className="rec-top">
        <label className="rec-check" title="Selecionar para IA e referências">
          <input type="checkbox" checked={!!selected} onChange={() => toggleSelection(r)} />
        </label>
        <div className="rec-main">
          <div className="rec-meta-top">
            {index !== undefined && <span className="rec-n">{index}</span>}
            <span className="badge type">{r.doc_type}</span>
            {r.open_access && <span className="badge oa">Acesso aberto</span>}
            {r.year && <span className="muted">{r.year}</span>}
          </div>
          <h3>
            {link ? (
              <a href={link} target="_blank" rel="noopener noreferrer">
                {r.title}
              </a>
            ) : (
              r.title
            )}
          </h3>
          {authors && <p className="authors">{authors}</p>}
          <p className="pub">
            {r.journal && <em>{r.journal}</em>}
            {r.publisher && <span> · {r.publisher}</span>}
            {r.doi && (
              <span>
                {" "}
                · DOI:{" "}
                <a href={`https://doi.org/${r.doi}`} target="_blank" rel="noopener noreferrer">
                  {r.doi}
                </a>
              </span>
            )}
            {r.pmid && (
              <span>
                {" "}
                · PMID:{" "}
                <a href={`https://pubmed.ncbi.nlm.nih.gov/${r.pmid}/`} target="_blank" rel="noopener noreferrer">
                  {r.pmid}
                </a>
              </span>
            )}
            {r.other_ids?.nct && <span> · {r.other_ids.nct}</span>}
          </p>
          {r.abstract && (
            <div className={open ? "abstract open" : "abstract"}>
              <p>{r.abstract}</p>
            </div>
          )}
          {r.keywords.length > 0 && (
            <p className="kw">
              {r.keywords.slice(0, 10).map((k) => (
                <span key={k} className="chip">
                  {k}
                </span>
              ))}
            </p>
          )}
          <div className="rec-foot">
            <span className="found">
              Encontrado em:{" "}
              {r.sources.map((s) => (
                <a key={s.source} className="src" href={s.url || "#"} target="_blank" rel="noopener noreferrer">
                  {s.source_name}
                </a>
              ))}
            </span>
            <span className="rec-actions">
              {r.abstract && (
                <button className="btn link" onClick={() => setOpen(!open)}>
                  {open ? "Recolher resumo" : "Ler resumo"}
                </button>
              )}
              <Link className="btn link" href={`/documento?id=${encodeURIComponent(recId(r))}`} onClick={() => openRecord(r)}>
                Detalhes e referência
              </Link>
            </span>
          </div>
        </div>
      </div>
    </article>
  );
}
