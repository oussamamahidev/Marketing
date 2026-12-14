# Maroc Affiliate — English LaTeX internship report

Open `main.tex`. The full manuscript has exactly four numbered main chapters, front matter, an unnumbered introduction/conclusion, references and three lettered appendices.

## Personal information

Edit **metadata.tex** for university/program, official company, full name, supervisors, internship dates and academic year. These are unfilled at your request. Replace the reserved acknowledgments and add the company's approved factual profile. Technical prose is already written; no personal contribution or company history was invented.

## Compile

Upload the source ZIP to Overleaf, select `main.tex` and use pdfLaTeX. The report uses common packages, BibTeX/natbib and no shell escape. Overleaf should run bibliography processing automatically.

Locally, install Tectonic or a TeX distribution with latexmk/BibTeX, then run:

```bash
python3 tools/validate.py
bash build.sh
```

Direct alternatives:

```bash
mkdir -p build
tectonic --untrusted --keep-logs --keep-intermediates --outdir build main.tex
# Or:
latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex
```

Tectonic may download public packages/fonts. The compiler is not bundled. A checksum-verified temporary official Tectonic 0.17.0 was used for this delivery without installing system packages.

## Architecture diagrams

Eight native Eraser sources cover the six required views plus actor capabilities and assistant SSE. See [diagram documentation](diagrams/README.md) for evidence, explanation, placement and integration.

**Eraser rendering/export was unavailable; no exports are fabricated.** The PDF displays labeled pending-export frames. Open each `.eraserdiagram` in Eraser/the extension. In a web editor select the first-line type and paste the remaining DSL. Export matching PDF or clear PNG files into `figures/architecture/`, then recompile. The figure macro replaces the frames. Use `python3 tools/validate.py --strict-figures` when exports must be present.

## Evidence

The manuscript distinguishes implemented code, simulated identity/provider tests, real local infrastructure and blocked live acceptance. No production readiness, paid publication, model accuracy or commercial uplift is invented. Code snippets are copied and registered in `tools/source-excerpts.json`.

The broader repository analysis is `../PROJECT_UNDERSTANDING.md`; the report compiles independently without embedding private application configuration.

## Files

- `main.tex`, `preamble.tex`, `metadata.tex`: assembly, style and editable fields.
- `chapters/`, `frontmatter/`, `appendices/`: complete report text.
- `references.bib`: consulted official/local primary references.
- `diagrams/eraser/` and `diagrams/manifest.json`: editable source/evidence.
- `tools/excerpts/`: six copied code excerpts; `tools/validate.py`: offline checks.
- `BUILD_STATUS.md`: actual compilation and remaining manual items.

Application source, .env, credentials, provider tokens and compiler binaries are excluded from the source ZIP.

