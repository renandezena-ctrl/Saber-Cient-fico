import { Suspense } from "react";
import { Results } from "./Results";

export const metadata = { title: "Resultados da pesquisa" };

export default function Page() {
  return (
    <Suspense fallback={<div className="container loading"><span className="spinner" /> Carregando…</div>}>
      <Results />
    </Suspense>
  );
}
