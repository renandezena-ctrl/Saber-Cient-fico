// Proxy em tempo de execução para o backend FastAPI (mesma origem para o navegador, sem CORS).
export const dynamic = "force-dynamic";

const BACKEND = () => process.env.BACKEND_URL || "http://localhost:8000";

async function proxy(req: Request, ctx: { params: Promise<{ path: string[] }> }) {
  const { path } = await ctx.params;
  const url = new URL(req.url);
  const target = `${BACKEND()}/api/${path.map(encodeURIComponent).join("/")}${url.search}`;
  const headers: Record<string, string> = {};
  const ct = req.headers.get("content-type");
  if (ct) headers["content-type"] = ct;
  try {
    const res = await fetch(target, {
      method: req.method,
      headers,
      body: req.method === "GET" || req.method === "HEAD" ? undefined : await req.arrayBuffer(),
      cache: "no-store",
      signal: AbortSignal.timeout(300_000), // buscas federadas e IA podem levar dezenas de segundos
    });
    const out = new Headers();
    for (const h of ["content-type", "content-disposition"]) {
      const v = res.headers.get(h);
      if (v) out.set(h, v);
    }
    return new Response(res.body, { status: res.status, headers: out });
  } catch (e) {
    return Response.json({ detail: `Serviço de busca indisponível (${(e as Error).name})` }, { status: 502 });
  }
}

export { proxy as GET, proxy as POST, proxy as DELETE, proxy as PUT };
