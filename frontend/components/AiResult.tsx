import { markdown } from "@/lib/markdown";

type Fonte = { n: number; title: string; doi?: string; url?: string; year?: number; journal?: string; bases: string[]; vancouver: string };
export type AiOut = { texto: string; metodo: string; alertas: string[]; fontes: Fonte[] };

export function AiResult({ out }: { out: AiOut }) {
  return (
    <section className="card ai-out">
      <p className="method">
        <strong>Método:</strong> {out.metodo}
      </p>
      {out.alertas?.length > 0 && (
        <div className="alert warn">
          {out.alertas.map((a) => (
            <p key={a}>{a}</p>
          ))}
        </div>
      )}
      <div className="prose" dangerouslySetInnerHTML={{ __html: markdown(out.texto) }} />
      <h3>Fontes verificáveis</h3>
      <ol className="fontes">
        {out.fontes.map((f) => (
          <li key={f.n} id={`fonte-${f.n}`}>
            {f.vancouver}{" "}
            {(f.url || f.doi) && (
              <a href={f.doi ? `https://doi.org/${f.doi}` : f.url} target="_blank" rel="noopener noreferrer">
                abrir original
              </a>
            )}
            <span className="muted"> — bases: {f.bases.join(", ")}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}
