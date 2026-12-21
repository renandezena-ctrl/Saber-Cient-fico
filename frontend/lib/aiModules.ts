export const AI_MODULES = [
  { slug: "estrategia", name: "Construção de estratégias de busca", desc: "Transforma um tema em estratégia booleana com descritores MeSH e sinônimos para PubMed, Europe PMC, Scopus e outras bases.", input: "tema" },
  { slug: "sinonimos", name: "Sinônimos científicos", desc: "Termos de entrada do MeSH, sinônimos do PubChem e descritores DeCS para um conceito ou molécula.", input: "termo" },
  { slug: "palavras-chave", name: "Sugestão de palavras-chave", desc: "Palavras-chave e descritores mais frequentes na literatura recuperada sobre o tema.", input: "tema" },
  { slug: "resumo", name: "Resumos de artigos", desc: "Resumos estruturados das publicações selecionadas, com citação de cada fonte.", input: "selecao" },
  { slug: "comparar", name: "Comparação de publicações", desc: "Tabela comparativa de delineamento, nível de evidência e achados das publicações selecionadas.", input: "selecao" },
  { slug: "analise-critica", name: "Análise crítica da literatura", desc: "Delineamento, nível de evidência e itens metodológicos presentes ou ausentes nos resumos.", input: "selecao" },
  { slug: "tendencias", name: "Tendências científicas", desc: "Evolução anual de publicações, tópicos, países e periódicos líderes (OpenAlex).", input: "tema" },
  { slug: "revisao", name: "Apoio à revisão bibliográfica", desc: "Organiza a seleção por delineamento e redige um rascunho de revisão com citações.", input: "selecao" },
  { slug: "referencias", name: "Organização de referências", desc: "Gera referências ABNT, Vancouver e APA e exporta RIS/BibTeX da seleção.", input: "selecao" },
] as const;
