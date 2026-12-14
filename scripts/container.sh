#!/bin/sh
set -eu
if [ -z "${MAVIH_DB:-}" ] && [ ! -f data/processed/olist.duckdb ] && [ ! -f data/processed/mavih.duckdb ]; then
  python -m mavih.cli demo
fi
exec uvicorn mavih.api:app --host 0.0.0.0 --port "${PORT:-3000}"
