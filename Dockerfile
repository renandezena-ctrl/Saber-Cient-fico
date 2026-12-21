# Imagem única (frontend + backend) para hospedagens de um só serviço, como o Render.
# O Next.js atende na porta $PORT e repassa /api/* ao FastAPI em 127.0.0.1:8000.
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ .
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM python:3.12-slim
COPY --from=web /usr/local/bin/node /usr/local/bin/node
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 \
    BACKEND_URL=http://127.0.0.1:8000 HOSTNAME=0.0.0.0 PORT=10000 \
    DATABASE_URL=sqlite+aiosqlite:////tmp/saber.db
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/app backend/app
COPY backend/scripts backend/scripts
COPY --from=web /web/.next/standalone web/
COPY --from=web /web/.next/static web/.next/static
COPY --from=web /web/public web/public
COPY start.sh .
# Hospedagens como o Hugging Face rodam o contêiner sem ser root: o cache do Next precisa ser gravável.
RUN mkdir -p web/.next/cache && chmod -R a+rwX web/.next
EXPOSE 10000
CMD ["sh", "start.sh"]
