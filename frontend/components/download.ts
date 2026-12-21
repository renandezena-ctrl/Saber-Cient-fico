import { api } from "@/lib/api";
import type { Rec } from "@/lib/types";

export async function downloadRefs(records: Rec[], format: "ris" | "bibtex") {
  const text = await api<string>(`/api/references/export?format=${format}`, { json: { records: records.slice(0, 50) } });
  const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `saber-cientifico.${format === "ris" ? "ris" : "bib"}`;
  a.click();
  URL.revokeObjectURL(a.href);
}
