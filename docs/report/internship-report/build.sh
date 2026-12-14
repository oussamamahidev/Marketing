#!/usr/bin/env bash
set -euo pipefail
report_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$report_dir"
python3 tools/validate.py
mkdir -p build
if command -v tectonic >/dev/null 2>&1; then
  tectonic --untrusted --keep-logs --keep-intermediates --outdir build main.tex
elif command -v latexmk >/dev/null 2>&1; then
  latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex
else
  echo 'Install Tectonic or latexmk/BibTeX, or upload the source ZIP to Overleaf.' >&2
  exit 1
fi
python3 tools/validate.py --pdf build/main.pdf --build-log build/main.log

