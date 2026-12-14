#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
exec .venv/bin/uvicorn mavih.api:app --host "${MAVIH_HOST:-127.0.0.1}" --port "${PORT:-3000}"
