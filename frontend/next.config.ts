import type { NextConfig } from "next";

// O navegador chama /api/*; a rota app/api/[...path] repassa ao backend (BACKEND_URL, lido em tempo de execução).
const config: NextConfig = {
  output: "standalone",
};

export default config;
