#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,notebooks]'
npm --prefix frontend ci --cache "${MAVIH_NPM_CACHE:-$PWD/frontend/.npm-cache}"
npm --prefix frontend run build
