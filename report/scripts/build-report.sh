#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p output
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
if grep -Eq 'Overfull|undefined references|Citation .* undefined|multiply defined' main.log; then
    echo 'Inspect main.log before release' >&2
    exit 1
fi
cp main.pdf output/Maroc_Affiliate_Internship_Report.pdf
