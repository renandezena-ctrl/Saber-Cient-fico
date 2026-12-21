export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

/** Chamada ao backend pelo proxy /api do Next.js (navegador). */
export async function api<T>(path: string, init?: RequestInit & { json?: unknown }): Promise<T> {
  const { json, ...rest } = init || {};
  const res = await fetch(path, {
    ...rest,
    method: rest.method || (json !== undefined ? "POST" : "GET"),
    headers: { ...(json !== undefined ? { "Content-Type": "application/json" } : {}), ...(rest.headers || {}) },
    body: json !== undefined ? JSON.stringify(json) : rest.body,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const d = await res.json();
      detail = typeof d.detail === "string" ? d.detail : JSON.stringify(d.detail);
    } catch {}
    throw new ApiError(res.status, detail || `Erro ${res.status}`);
  }
  const ct = res.headers.get("content-type") || "";
  return (ct.includes("json") ? res.json() : res.text()) as Promise<T>;
}

/** Chamada direta ao backend a partir de componentes de servidor. */
export async function serverApi<T>(path: string, revalidate = 300): Promise<T | null> {
  const base = process.env.BACKEND_URL || "http://localhost:8000";
  try {
    const res = await fetch(base + path, { next: { revalidate } });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}
