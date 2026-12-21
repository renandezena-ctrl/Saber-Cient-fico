"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useSelection, recId } from "@/lib/selection";
import type { Rec } from "@/lib/types";
import { RecordCard } from "./RecordCard";

export function RecentList({ category, limit = 6 }: { category?: string; limit?: number }) {
  const [recs, setRecs] = useState<Rec[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const sel = useSelection();
  useEffect(() => {
    const p = new URLSearchParams({ limit: String(limit) });
    if (category) p.set("category", category);
    api<{ records: Rec[] }>(`/api/recent?${p}`)
      .then((d) => setRecs(d.records))
      .catch((e) => setErr(e.message));
  }, [category, limit]);
  if (err) return <div className="alert err">Não foi possível carregar as publicações recentes: {err}</div>;
  if (!recs)
    return (
      <div className="loading">
        <span className="spinner" /> Consultando publicações dos últimos 45 dias no OpenAlex…
      </div>
    );
  if (!recs.length) return <p className="muted">Nenhuma publicação recente encontrada.</p>;
  const ids = new Set(sel.map(recId));
  return (
    <div>
      {recs.map((r) => (
        <RecordCard key={recId(r)} r={r} selected={ids.has(recId(r))} />
      ))}
      <p className="muted">Fonte: OpenAlex (CC0), ordenado por data de publicação.</p>
    </div>
  );
}
