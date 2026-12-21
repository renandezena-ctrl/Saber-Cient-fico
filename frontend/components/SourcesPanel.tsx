import type { SourceResult } from "@/lib/types";

const CLS: Record<string, string> = { ok: "st st-ok", erro: "st st-erro", "não configurada": "st st-nc", "link externo": "st st-link", ignorada: "st st-link" };

export function SourcesPanel({ sources, open = false }: { sources: SourceResult[]; open?: boolean }) {
  const ok = sources.filter((s) => s.status === "ok").length;
  return (
    <details className="card sources-panel" open={open}>
      <summary>
        Fontes consultadas: {ok} responderam · {sources.filter((s) => s.status === "erro").length} com erro ·{" "}
        {sources.filter((s) => s.status !== "ok" && s.status !== "erro").length} indisponíveis sem credencial/API
      </summary>
      <div className="table-wrap" style={{ marginTop: 12 }}>
        <table>
          <thead>
            <tr>
              <th>Base</th>
              <th>Situação</th>
              <th>Registros</th>
              <th>Tempo</th>
              <th>Observação</th>
            </tr>
          </thead>
          <tbody>
            {sources.map((s) => (
              <tr key={s.source}>
                <td>{s.name}</td>
                <td>
                  <span className={CLS[s.status] || "st"}>{s.status}</span>
                </td>
                <td>{s.status === "ok" ? s.count : "—"}</td>
                <td>{s.elapsed_ms ? `${(s.elapsed_ms / 1000).toFixed(1)} s` : "—"}</td>
                <td className="muted">
                  {s.message}{" "}
                  {s.external_url && (
                    <a href={s.external_url} target="_blank" rel="noopener noreferrer">
                      Pesquisar no site oficial ↗
                    </a>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
