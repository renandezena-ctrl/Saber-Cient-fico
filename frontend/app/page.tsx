import Link from "next/link";
import { Logo } from "@/components/Logo";
import { RecentList } from "@/components/RecentList";
import { SearchBox } from "@/components/SearchBox";
import { serverApi } from "@/lib/api";
import type { Category, SourceInfo } from "@/lib/types";

export const dynamic = "force-dynamic";

const ACCESS_LABEL: Record<string, string> = {
  aberta: "API aberta",
  "chave gratuita": "Chave gratuita",
  "credencial institucional": "Credencial institucional",
  "sem API oficial": "Link externo",
};

export default async function Home() {
  const [cats, sources, featured] = await Promise.all([
    serverApi<Category[]>("/api/categories", 3600),
    serverApi<SourceInfo[]>("/api/sources", 60),
    serverApi<{ destaques: { q: string; categoria: string }[]; mais_pesquisadas: { q: string; vezes: number }[] }>("/api/featured", 60),
  ]);
  const active = (sources || []).filter((s) => s.configured);
  return (
    <>
      <section className="hero">
        <div className="container">
          <Logo size={64} tagline />
          <h1>Pesquise simultaneamente nas principais bases científicas do Brasil e do mundo.</h1>
          <p className="lead">
            Artigos, teses, dissertações, ensaios clínicos, moléculas e patentes reunidos em uma única busca, sem duplicações e com a origem de
            cada registro.
          </p>
          <SearchBox categories={cats || []} />
        </div>
      </section>

      <section className="section">
        <div className="container">
          <div className="section-head">
            <h2>Categorias científicas</h2>
            <Link href="/categorias">Ver todas</Link>
          </div>
          <div className="grid">
            {(cats || []).map((c) => (
              <Link key={c.slug} href={`/categorias/${c.slug}`} className="tile">
                <h3>{c.name}</h3>
                <p>{c.description}</p>
              </Link>
            ))}
          </div>
        </div>
      </section>

      <section className="section" style={{ background: "#fff" }}>
        <div className="container">
          <div className="section-head">
            <h2>Bases de dados integradas</h2>
            <Link href="/bases">Status detalhado e testes de conexão</Link>
          </div>
          {!sources && <div className="alert err">O serviço de busca (backend) não está acessível.</div>}
          <p className="muted">
            {active.length} fontes ativas nesta instalação. As demais aparecem com o motivo: exigem credencial ou não oferecem API pública.
          </p>
          <div className="grid">
            {(sources || []).map((s) => (
              <div key={s.id} className="tile">
                <h3>{s.name}</h3>
                <p>{s.content}</p>
                <p style={{ marginTop: 8 }}>
                  <span className={s.configured ? "st st-ok" : s.link_only ? "st st-link" : "st st-nc"}>
                    {s.configured ? "Integrada" : ACCESS_LABEL[s.access] || s.access}
                  </span>
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <div className="section-head">
            <h2>Pesquisas em destaque</h2>
          </div>
          <p>
            {(featured?.destaques || []).map((f) => (
              <Link key={f.q} className="chip" href={`/pesquisa?q=${encodeURIComponent(f.q)}&cat=${f.categoria}`}>
                {f.q}
              </Link>
            ))}
          </p>
          {featured && featured.mais_pesquisadas.length > 0 && (
            <>
              <h3>Mais pesquisadas nesta plataforma</h3>
              <p>
                {featured.mais_pesquisadas.map((f) => (
                  <Link key={f.q} className="chip" href={`/pesquisa?q=${encodeURIComponent(f.q)}`}>
                    {f.q} ({f.vezes})
                  </Link>
                ))}
              </p>
            </>
          )}
        </div>
      </section>

      <section className="section">
        <div className="container">
          <div className="section-head">
            <h2>Publicações recentes</h2>
            <span className="muted">Farmácia, farmacologia e química</span>
          </div>
          <RecentList />
        </div>
      </section>
    </>
  );
}
