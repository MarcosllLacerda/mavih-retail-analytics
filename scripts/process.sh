#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
exec .venv/bin/python -m mavih.cli "${1:-demo}"
