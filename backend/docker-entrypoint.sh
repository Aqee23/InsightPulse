#!/bin/sh
# Container entrypoint: apply pending migrations, then start the API server.
set -e

echo "[entrypoint] Applying database migrations (alembic upgrade head)..."
alembic upgrade head

echo "[entrypoint] Starting uvicorn (workers=${WEB_CONCURRENCY:-2}, port=${PORT:-8010})..."
# --proxy-headers + --forwarded-allow-ips let uvicorn trust the X-Forwarded-For
# set by the nginx frontend, so request.client.host is the real client IP
# (correct per-client rate limiting instead of everyone sharing the proxy's IP).
exec uvicorn app.main:app \
  --host 0.0.0.0 \
  --port "${PORT:-8010}" \
  --workers "${WEB_CONCURRENCY:-2}" \
  --proxy-headers \
  --forwarded-allow-ips="*"
