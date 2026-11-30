#!/usr/bin/env sh
set -e

if [ -n "$DATABASE_URL" ] && echo "$DATABASE_URL" | grep -q "postgres"; then
  echo "[NEXORA] Running Alembic migrations on PostgreSQL..."
  alembic upgrade head || echo "[NEXORA] Warning: Alembic migration skipped or already up-to-date."
fi

echo "[NEXORA] Starting FastAPI on port ${PORT:-8000}..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
