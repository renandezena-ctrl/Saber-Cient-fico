import Link from "next/link";

export const metadata = { title: "Sobre, políticas e licenças" };

export default function Sobre() {
  return (
    <>
      <div className="page-head">
        <div className="container">
          <div className="crumbs"><Link href="/">Início</Link> › Sobre</div>
          <h1>Sobre o SABER CIENTÍFICO</h1>
          <p>Todo o conhecimento científico em um só lugar: uma plataforma de busca federada que consulta as APIs oficiais das bases e consolida os resultados.</p>
        </div>
      </div>
      <div className="container">
        <section className="card">
          <h2>Como funciona</h2>
          <ol>
            <li>Sua consulta é traduzida para a sintaxe de cada base (campos, operadores booleanos, período e categoria).</li>
            <li>As bases são consultadas em paralelo pelas APIs oficiais, cada uma com seu limite de requisições respeitado e cache de 1 hora.</li>
            <li>Os registros são normalizados e as duplicações eliminadas por DOI, PMID, PMCID, NCT e título+ano, mantendo a lista de todas as bases onde o documento foi encontrado.</li>
            <li>Os resultados são ordenados por relevância (termos no título e resumo, número de bases e completude dos metadados).</li>
          </ol>
        </section>
        <section className="card">
          <h2>Direitos autorais, licenças e uso responsável</h2>
          <ul>
            <li>A plataforma exibe apenas metadados e resumos fornecidos pelas próprias APIs. O texto completo é sempre acessado no site do editor ou repositório.</li>
            <li>Os termos de uso de cada base estão listados na página <Link href="/bases">Bases de dados</Link>. Dados do OpenAlex são CC0; metadados do Crossref são de uso livre; dados do NCBI seguem as políticas da NLM.</li>
            <li>Bases comerciais (Scopus, Web of Science, Embase, Dimensions) só são consultadas com credenciais da instituição usuária.</li>
            <li>Fontes sem API pública (Google Patents, WIPO PATENTSCOPE, INPI) não são raspadas: oferecemos links diretos para a busca oficial.</li>
          </ul>
        </section>
        <section className="card">
          <h2>Inteligência artificial</h2>
          <p>Os recursos de IA trabalham somente com os registros recuperados nas bases. Cada afirmação traz a referência [n] da fonte, e o sistema sinaliza citações inexistentes. Sinônimos e descritores vêm do MeSH (NLM), DeCS (BIREME) e PubChem. Resumos gerados a partir de abstracts não substituem a leitura do texto completo.</p>
        </section>
      </div>
    </>
  );
}
