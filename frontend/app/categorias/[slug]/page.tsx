import Link from "next/link";
import { notFound } from "next/navigation";
import { RecentList } from "@/components/RecentList";
import { SearchBox } from "@/components/SearchBox";
import { serverApi } from "@/lib/api";
import type { Category } from "@/lib/types";

export const dynamic = "force-dynamic";

export default async function CategoriaPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const c = await serverApi<Category>(`/api/categories/${slug}`, 3600);
  if (!c) notFound();
  return (
    <>
      <div className="page-head">
        <div className="container">
          <div className="crumbs"><Link href="/">Início</Link> › <Link href="/categorias">Categorias</Link> › {c.name}</div>
          <h1>{c.name}</h1>
          <p>{c.description}</p>
          <SearchBox compact initial={{ cat: c.slug }} categories={[{ slug: c.slug, name: c.name }]} />
        </div>
      </div>
      <div className="container">
        <section className="card">
          <h2>Subtemas</h2>
          <p>{c.subtopics.map((s) => <Link key={s} className="chip" href={`/pesquisa?q=${encodeURIComponent(s)}&cat=${c.slug}`}>{s}</Link>)}</p>
          <h3>Filtro aplicado nas bases</h3>
          <p className="muted">
            Termos: {c.terms.join(", ")}. Descritores MeSH: {c.mesh.map((m, i) => (
              <span key={m}>{i > 0 && ", "}<a href={`https://meshb.nlm.nih.gov/search?searchInField=termDescriptor&searchType=exactMatch&q=${encodeURIComponent(m)}`} target="_blank" rel="noopener noreferrer">{m}</a></span>
            ))}.
          </p>
          <p>
            <Link className="btn" href={`/ia/tendencias?q=${encodeURIComponent(c.terms[0])}`}>Ver tendências da área</Link>
          </p>
        </section>
        <h2>Publicações recentes em {c.name}</h2>
        <RecentList category={c.slug} limit={8} />
      </div>
    </>
  );
}
