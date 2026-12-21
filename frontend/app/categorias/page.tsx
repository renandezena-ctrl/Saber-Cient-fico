import Link from "next/link";
import { serverApi } from "@/lib/api";
import type { Category } from "@/lib/types";

export const metadata = { title: "Categorias científicas" };
export const dynamic = "force-dynamic";

export default async function Categorias() {
  const cats = (await serverApi<Category[]>("/api/categories", 3600)) || [];
  return (
    <>
      <div className="page-head">
        <div className="container">
          <div className="crumbs"><Link href="/">Início</Link> › Categorias</div>
          <h1>Categorias científicas</h1>
          <p>Cada categoria aplica termos e descritores MeSH às buscas, restringindo os resultados à área escolhida.</p>
        </div>
      </div>
      <div className="container grid">
        {cats.map((c) => (
          <Link key={c.slug} href={`/categorias/${c.slug}`} className="tile">
            <h3>{c.name}</h3>
            <p>{c.description}</p>
          </Link>
        ))}
      </div>
    </>
  );
}
