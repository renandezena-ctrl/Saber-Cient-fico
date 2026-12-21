---
title: SABER CIENTÍFICO
emoji: 🔬
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 10000
pinned: false
short_description: Busca federada em bases científicas
---

# SABER CIENTÍFICO

**Todo o conhecimento científico em um só lugar.**

Plataforma de pesquisa bibliográfica federada: uma única busca consulta em paralelo as APIs oficiais de bases nacionais e internacionais, elimina duplicações e mostra em quais bases cada documento foi encontrado.

| Camada | Tecnologia |
|---|---|
| Frontend | Next.js 15 (App Router), React 19, TypeScript |
| Backend | Python 3.12, FastAPI, httpx assíncrono |
| Banco de dados | PostgreSQL (histórico, biblioteca, testes de conexão) |
| Pesquisa local | OpenSearch (índice dos documentos já recuperados) |
| Cache | Redis (TTL de 1 h por consulta e por fonte) |
| IA | Claude (opcional) + vocabulários oficiais (MeSH, PubChem, DeCS) |

## Como executar

### Com Docker (completo)

```bash
cp .env.example .env    # preencha CONTACT_EMAIL e as chaves que tiver
docker compose up --build
```

Frontend: http://localhost:3000 · API: http://localhost:8000/docs

### Sem Docker (desenvolvimento)

Sem `DATABASE_URL`, `REDIS_URL` e `OPENSEARCH_URL`, o backend usa SQLite, cache em memória e desativa o índice local.

```bash
cd backend && pip install -r requirements-dev.txt && uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend && npm install && npm run dev
```

### Versão HTML (sem servidor)

O arquivo [`docs/index.html`](docs/index.html) é uma versão completa do site em **um único arquivo HTML**. Ele não precisa de servidor, cartão de crédito nem instalação: o próprio navegador consulta as APIs oficiais e abertas de PubMed, PMC, Cochrane (via PubMed), Europe PMC, SciELO (via Crossref), OpenAlex, Crossref, Semantic Scholar, DOAJ, BDTD, ClinicalTrials.gov, PubChem e ChEMBL. Ele junta os resultados repetidos e mostra em quais bases cada documento aparece.

- **No computador:** baixe o arquivo e abra-o com dois cliques.
- **Na internet, de graça (GitHub Pages):** no repositório, vá em *Settings → Pages*. Em *Build and deployment*, escolha *Deploy from a branch*, a branch `main` e a pasta `/docs`, e clique em *Save*. Em 1 ou 2 minutos o site fica em `https://SEU-USUARIO.github.io/NOME-DO-REPOSITORIO/`.

Ficam de fora desta versão: as funções de IA, as bases que exigem chave ou assinatura (que aparecem como link para a busca no site oficial) e o histórico em banco de dados (a seleção e o histórico ficam salvos no navegador).

### Publicar na internet sem cartão (Hugging Face Spaces)

O Hugging Face Spaces hospeda gratuitamente, sem cartão de crédito, o mesmo `Dockerfile` da raiz (o cabeçalho deste README já traz a configuração do Space).

1. Crie uma conta em https://huggingface.co/join e confirme o e-mail.
2. Crie um Space em https://huggingface.co/new-space: nome `saber-cientifico`, SDK **Docker**, modelo **Blank**, hardware **CPU basic (free)**, visibilidade **Public**.
3. Gere um token com permissão de escrita em https://huggingface.co/settings/tokens (tipo **Write**).
4. No GitHub, em *Settings → Secrets and variables → Actions*:
   - aba **Secrets**: crie `HF_TOKEN` com o token;
   - aba **Variables**: crie `HF_SPACE` com `seu-usuario-hf/saber-cientifico`.
5. Em *Actions → Publicar no Hugging Face → Run workflow*. A cada push na `main` o Space é atualizado.
6. O site fica em `https://seu-usuario-hf-saber-cientifico.hf.space` (o primeiro build leva de 5 a 10 min).

Chaves opcionais (`NCBI_API_KEY`, `SEMANTIC_SCHOLAR_API_KEY`, `ANTHROPIC_API_KEY`, `CONTACT_EMAIL` …) vão em *Settings → Variables and secrets* do Space, nunca no código. Limitações do plano gratuito: o Space dorme após 48 h sem acesso; o banco é SQLite em `/tmp` (histórico e biblioteca são apagados quando o Space reinicia); sem Redis e OpenSearch (o site usa cache em memória e a busca federada funciona sem eles).

### Publicar na internet (Render)

O repositório traz um `render.yaml` (Blueprint) que cria, no plano gratuito do Render, o site (frontend e API numa só imagem, pelo `Dockerfile` da raiz), um PostgreSQL e um cache Redis (Key Value).

1. Crie uma conta em https://render.com entrando com o GitHub.
2. Clique em **New → Blueprint**, escolha este repositório e clique em **Apply**.
3. Preencha (opcional) `CONTACT_EMAIL` e as chaves quando o Render pedir.
4. Ao terminar (5 a 15 min no primeiro deploy), o site fica em `https://saber-cientifico.onrender.com` ou num endereço parecido, mostrado no painel.

Limitações do plano gratuito do Render: o site hiberna após ~15 min sem acesso e leva cerca de 1 min para acordar; o PostgreSQL gratuito expira depois de 30 dias (migre para um plano pago para manter os dados); o OpenSearch não está incluído (a busca federada funciona sem ele).

### Testes

```bash
cd backend && pytest                          # 16 testes offline (parsers validados com respostas reais capturadas)
python -m scripts.testar_conexoes             # teste ao vivo de todas as fontes -> relatorio_conexoes/relatorio.md
```

A página **/bases** também executa os testes ao vivo e grava o resultado no PostgreSQL.

## Estado das integrações (teste ao vivo em 21/12/2026)

| Fonte | Acesso | Situação | Observação |
|---|---|---|---|
| PubMed | API aberta (E-utilities) | ✅ integrada | efetch XML com resumo, MeSH, tipos de publicação |
| PubMed Central | API aberta | ✅ integrada | esummary |
| Europe PMC | API aberta | ✅ integrada | inclui preprints e patentes europeias |
| SciELO | via Crossref | ✅ integrada | prefixo DOI 10.1590 (SciELO Brasil); o SciELO não publica API REST de busca |
| OpenAlex | API aberta (CC0) | ✅ integrada | também alimenta tendências e publicações recentes |
| Crossref | API aberta | ✅ integrada | |
| Semantic Scholar | API aberta | ⚠️ instável sem chave | o pool público responde HTTP 429 com frequência; com `SEMANTIC_SCHOLAR_API_KEY` (gratuita) fica estável |
| DOAJ | API aberta | ✅ integrada | |
| BDTD (IBICT) | API aberta (VuFind) | ✅ integrada | teses e dissertações |
| PubChem | API aberta (PUG REST) | ✅ integrada | compostos |
| ChEMBL | API aberta | ✅ integrada | moléculas e documentos |
| ClinicalTrials.gov | API aberta (v2) | ✅ integrada | |
| Cochrane | via PubMed | ✅ integrada | filtro *Cochrane Database Syst Rev*; a Cochrane Library não tem API pública |
| CORE | chave gratuita | 🔑 pronta, requer `CORE_API_KEY` | |
| BVS / LILACS | chave (BIREME) | 🔑 pronta, requer `BVS_API_KEY` | parser no formato iAHx, **não validado ao vivo** (sem chave) |
| Espacenet (EPO OPS) | chave gratuita | 🔑 pronta, requer `EPO_OPS_KEY/SECRET` | **não validado ao vivo** |
| Scopus, Web of Science, Dimensions | credencial institucional | 🔑 prontas, **não validadas ao vivo** | ativar apenas com autorização da instituição |
| Embase | contrato institucional | 🔗 link externo | sem API sem contrato |
| Google Patents | sem API oficial | 🔗 link externo | alternativa oficial: BigQuery `patents-public-data` (faturado) |
| WIPO PATENTSCOPE | web service pago | 🔗 link externo | |
| INPI | sem API pública | 🔗 link externo | patentes BR aparecem no Espacenet |

Nenhuma fonte é raspada (*scraping*): quando não existe API, a plataforma oferece o link direto para a busca oficial.

## Funcionalidades

- **Pesquisa integrada**: palavras-chave, título, DOI, PMID, autor, instituição, periódico, molécula, descritor; operadores AND/OR/NOT; período; categoria científica; escolha de bases. Botão **PESQUISAR EM TODAS AS BASES**.
- **Deduplicação**: união por DOI, PMID, PMCID, NCT, IDs químicos/patentes e título+ano, preservando todas as fontes de origem.
- **Resultados**: título, autores, resumo, DOI, periódico, ano, editora, palavras-chave, bases de origem e link para o original; filtros, ordenação, exportação RIS/BibTeX.
- **16 categorias científicas**, cada uma com termos e descritores MeSH aplicados às buscas.
- **Ferramentas de IA** (página própria para cada módulo): estratégia de busca (MeSH), sinônimos (MeSH/PubChem/DeCS), palavras-chave, resumos, comparação, análise crítica (delineamento e nível de evidência), tendências (OpenAlex), apoio à revisão e referências ABNT/Vancouver/APA.
  - Sem `ANTHROPIC_API_KEY`: métodos determinísticos (vocabulários oficiais, extração, heurísticas declaradas).
  - Com a chave: o Claude redige **somente** a partir dos registros recuperados, cita cada afirmação com [n], e o sistema sinaliza citações inexistentes.
- **Biblioteca de referências** persistida no PostgreSQL.

## Conformidade

- Limite de requisições por fonte (ex.: o NCBI compartilha 2,5 req/s entre PubMed, PMC, Cochrane e MeSH), nova tentativa respeitando `Retry-After` e cache de 1 h.
- Identificação por `User-Agent` e `mailto`/`email`, como pedem NCBI, OpenAlex e Crossref.
- Somente metadados e resumos fornecidos pelas APIs; o texto completo é acessado no site do editor.
