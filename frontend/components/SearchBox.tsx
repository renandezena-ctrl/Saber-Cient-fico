"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { FIELD_LABELS, type SearchField } from "@/lib/types";

type Props = { initial?: { q?: string; field?: SearchField; from?: string; to?: string; cat?: string }; compact?: boolean; categories?: { slug: string; name: string }[] };

export function SearchBox({ initial = {}, compact = false, categories = [] }: Props) {
  const router = useRouter();
  const [q, setQ] = useState(initial.q || "");
  const [field, setField] = useState<SearchField>(initial.field || "all");
  const [from, setFrom] = useState(initial.from || "");
  const [to, setTo] = useState(initial.to || "");
  const [cat, setCat] = useState(initial.cat || "");
  const [more, setMore] = useState(!!(initial.from || initial.to || initial.cat));

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!q.trim()) return;
    const p = new URLSearchParams({ q: q.trim() });
    if (field !== "all") p.set("campo", field);
    if (from) p.set("de", from);
    if (to) p.set("ate", to);
    if (cat) p.set("cat", cat);
    router.push(`/pesquisa?${p.toString()}`);
  }

  return (
    <form className={compact ? "searchbox compact" : "searchbox"} onSubmit={submit} role="search">
      <div className="search-row">
        <select aria-label="Campo de busca" value={field} onChange={(e) => setField(e.target.value as SearchField)}>
          {Object.entries(FIELD_LABELS).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>
        <input
          aria-label="Termos de busca"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder='Ex.: curcumin AND "solid lipid nanoparticles" NOT review'
        />
      </div>
      {more && (
        <div className="search-more">
          <label>
            Ano inicial
            <input type="number" min={1800} max={2100} value={from} onChange={(e) => setFrom(e.target.value)} />
          </label>
          <label>
            Ano final
            <input type="number" min={1800} max={2100} value={to} onChange={(e) => setTo(e.target.value)} />
          </label>
          {categories.length > 0 && (
            <label>
              Categoria científica
              <select value={cat} onChange={(e) => setCat(e.target.value)}>
                <option value="">Todas</option>
                {categories.map((c) => (
                  <option key={c.slug} value={c.slug}>
                    {c.name}
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>
      )}
      <div className="search-actions">
        <button type="submit" className="btn primary big">
          PESQUISAR EM TODAS AS BASES
        </button>
        <button type="button" className="btn link" onClick={() => setMore(!more)}>
          {more ? "Menos filtros" : "Período e categoria"}
        </button>
        {!compact && <span className="hint">Operadores aceitos: AND, OR, NOT, aspas para frase e parênteses.</span>}
      </div>
    </form>
  );
}
