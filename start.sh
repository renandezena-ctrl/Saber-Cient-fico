#!/bin/sh
# Sobe a API (interna) e o site (porta pública $PORT). Se um dos dois parar, o contêiner encerra e a hospedagem reinicia.
set -e
ROOT=$(cd "$(dirname "$0")" && pwd)
cd "$ROOT/backend"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 &
API=$!
cd "$ROOT/web"
HOSTNAME=0.0.0.0 node server.js &
WEB=$!
while kill -0 $API 2>/dev/null && kill -0 $WEB 2>/dev/null; do sleep 5; done
echo "Um dos processos terminou; encerrando o contêiner." >&2
kill $API $WEB 2>/dev/null || true
exit 1
