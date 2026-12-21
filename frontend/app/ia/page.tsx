import Link from "next/link";
import { serverApi } from "@/lib/api";
import { AI_MODULES } from "@/lib/aiModules";

export const metadata = { title: "Ferramentas de IA" };
export const dynamic = "force-dynamic";

export default async function IA() {
  const st = await serverApi<{ llm: boolean; modelo: string | null }>("/api/ai/status", 60);
  return (
    <>
      <div className="page-head">
        <div className="container">
          <div className="crumbs"><Link href="/">Início</Link> › Ferramentas de IA</div>
          <h1>Ferramentas de inteligência artificial</h1>
          <p>Recursos de apoio à pesquisa fundamentados exclusivamente em fontes verificáveis: cada resultado indica o método usado e as referências de origem.</p>
          {st && (
            <div className={st.llm ? "alert info" : "alert warn"}>
              {st.llm
                ? "Redação por IA generativa ativa: os textos são gerados somente a partir dos registros recuperados, com citações [n]."
                : "IA generativa não configurada (ANTHROPIC_API_KEY). As ferramentas funcionam com métodos determinísticos e vocabulários oficiais; resumos e análises usam extração e heurísticas transparentes."}
            </div>
          )}
        </div>
      </div>
      <div className="container grid">
        {AI_MODULES.map((m) => (
          <Link key={m.slug} className="tile" href={`/ia/${m.slug}`}>
            <h3>{m.name}</h3>
            <p>{m.desc}</p>
            <p style={{ marginTop: 8 }}><span className="badge">{m.input === "selecao" ? "usa a seleção" : `entrada: ${m.input}`}</span></p>
          </Link>
        ))}
      </div>
    </>
  );
}
