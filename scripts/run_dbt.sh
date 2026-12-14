#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p data/interim
export MAVIH_DBT_DB="${MAVIH_DBT_DB:-data/interim/mavih-dbt.duckdb}"
source_database="${MAVIH_DB:-data/processed/mavih.duckdb}"
if [ "$source_database" -ef "$MAVIH_DBT_DB" ]; then
  echo "Select a dbt database path distinct from MAVIH_DB." >&2
  exit 2
fi
cp "$source_database" "$MAVIH_DBT_DB"
exec "${MAVIH_DBT_BIN:-.venv-dbt/bin/dbt}" --log-path dbt/logs build --project-dir dbt --profiles-dir dbt
