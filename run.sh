#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ "${1:-}" == "--preview" ]]; then shift; exec python3 app.py --preview "$@"; fi
python3 -m venv .venv
.venv/bin/python -m pip install --no-cache-dir -r requirements.txt
exec .venv/bin/python app.py --parquet "$@"
