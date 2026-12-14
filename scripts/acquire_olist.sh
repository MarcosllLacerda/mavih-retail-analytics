#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ "$#" -gt 0 ]; then
  exec .venv/bin/python -m mavih.cli import-olist "$@"
fi
temporary=$(mktemp -d)
archive="$temporary/olist.zip"
curl --fail --show-error --location --retry 2 --max-time 180   https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce   --output "$archive"
.venv/bin/python -m mavih.cli import-olist "$archive"
