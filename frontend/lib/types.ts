export type SourceHit = { source: string; source_name: string; url?: string | null; native_id?: string | null };

export type Rec = {
  title: string;
  authors: string[];
  abstract?: string | null;
  doi?: string | null;
  pmid?: string | null;
  pmcid?: string | null;
  other_ids: Record<string, string>;
  journal?: string | null;
  year?: number | null;
  publisher?: string | null;
  keywords: string[];
  url?: string | null;
  doc_type: string;
  open_access?: boolean | null;
  language?: string | null;
  sources: SourceHit[];
  score: number;
  key?: string | null;
};

export type SourceResult = {
  source: string;
  name: string;
  status: "ok" | "erro" | "ignorada" | "não configurada" | "link externo";
  count: number;
  elapsed_ms: number;
  message?: string | null;
  external_url?: string | null;
};

export type SearchField = "all" | "title" | "author" | "doi" | "pmid" | "affiliation" | "journal" | "molecule" | "subject";

export type SearchQuery = {
  q: string;
  field: SearchField;
  year_from?: number | null;
  year_to?: number | null;
  category?: string | null;
  sources?: string[] | null;
  limit?: number;
};

export type SearchResponse = {
  query: SearchQuery;
  total_raw: number;
  total_unique: number;
  duplicates_merged: number;
  sources: SourceResult[];
  records: Rec[];
};

export type SourceInfo = {
  id: string;
  name: string;
  description: string;
  homepage: string;
  api_docs: string;
  terms_url?: string | null;
  content: string;
  access: string;
  via?: string | null;
  configured: boolean;
  requires: string[];
  optional_keys: string[];
  default_enabled: boolean;
  link_only: boolean;
  rate_per_second: number;
  external_search_example?: string | null;
  last_check?: { ok: boolean; status: string; latency_ms: number; results: number; message?: string; checked_at: string } | null;
};

export type Category = { slug: string; name: string; description: string; terms: string[]; mesh: string[]; subtopics: string[] };

export const FIELD_LABELS: Record<SearchField, string> = {
  all: "Todos os campos",
  title: "Título",
  author: "Autor",
  doi: "DOI",
  pmid: "PMID",
  affiliation: "Instituição",
  journal: "Periódico",
  molecule: "Molécula / medicamento",
  subject: "Assunto (descritor)",
};
