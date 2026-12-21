import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { AI_MODULES } from "@/lib/aiModules";
import { Module } from "./Module";

export default async function Page({ params }: { params: Promise<{ modulo: string }> }) {
  const { modulo } = await params;
  const m = AI_MODULES.find((x) => x.slug === modulo);
  if (!m) notFound();
  return (
    <>
      <div className="page-head">
        <div className="container">
          <div className="crumbs"><Link href="/">Início</Link> › <Link href="/ia">Ferramentas de IA</Link> › {m.name}</div>
          <h1>{m.name}</h1>
          <p>{m.desc}</p>
        </div>
      </div>
      <div className="container">
        <Suspense fallback={null}>
          <Module slug={m.slug} input={m.input} />
        </Suspense>
      </div>
    </>
  );
}
