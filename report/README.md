# ENSIAS engineering internship report

The English report for Oussama Mahi covers Maroc Affiliate and the AI Marketing Assistant. Its evidence date is 14 December 2026. The submission layout is the PDF under output. Use the Word file for editing or review. Word reflows the text and uses static indexes, raster images, editable text formulas and a small numeric table in place of the PDF bar chart. Update the LaTeX sources for the final version.

## Before submission

1. Confirm the official title and complete the four fields for dates, academic year and both supervisors in metadata.tex.
2. Confirm company facts, personal contribution and the school's preferred cover with the supervisors. No official logo or dedication was supplied.
3. Review internal source excerpts, synthetic records and diagrams with the host before any external upload. The report contains no deployment secrets. The project remains local.
4. Keep the simulated and historical labels. The accounts, campaign outcomes and generated content in the demonstration have no evidentiary value as real commercial results.

## Compile the report

The portable archive output/Overleaf.zip has main.tex at its root and contains the exact assets it needs. Once authorized, choose New Project, Upload Project in Overleaf, select that ZIP, set main.tex and pdfLaTeX and recompile. Edit metadata.tex there. No shell escape, API key or diagram plugin is required. The full project includes additional editable diagrams and supporting evidence which the portable archive intentionally omits.

For a local build, use TeX Live with latexmk, pdfLaTeX, BibTeX, recommended and extra LaTeX packages, English language support and Latin Modern fonts. The checked environment used TeX Live 2025. Run the following commands inside report.

    make pdf
    python3 -m pip install python-docx==1.2.0 Pillow
    make word

Use an isolated Python environment for optional tools. The PDF uses numbered IEEE-style references with the ieeetr BibTeX style. Compilation resolves the references automatically. Word generation reads the resulting auxiliary files and the diagram PNGs. It is tailored to this report's structure and equations. Recheck the Word copy after editing formulas, captions, indexes, tables or image counts. The distributed portable archive is a snapshot. To update it after edits, run python3 scripts/overleaf.py from this directory.

## Figures

All required image files are supplied. Re-rendering is optional. The source and exports directories are separate for each format. PlantUML sources contain styling and PNG resolution information. To regenerate locally from report, use a Java runtime, PlantUML 1.2025.4, Node 22, npm and Python with PyMuPDF. Keep the original source folder backed up when editing architecture definitions. The generator writes both the Eraser definitions and the local SVG views from scripts/architectures.mjs. Direct edits to the generated Eraser files would be overwritten.

    export PLANTUML_JAR=/absolute/path/to/plantuml.jar
    npm install --no-save --package-lock=false @viz-js/viz@3.32.0
    python3 -m pip install PyMuPDF==2.2
    make diagrams
    make pdf

The twenty Eraser definitions were kept offline. Their PDF, PNG and SVG exports marked -local use a local Graphviz layout of the same nodes, boundaries and labelled edges. Icons and layout can differ. Native import and export remain unverified. No external upload was performed.

For an authorized native rendering, create an Eraser file, open the canvas, insert a Diagram-as-Code block and choose Cloud Architecture. Paste the contents of a single .eraserdiagram file from diagrams/eraser/sources, starting with the direction line. Check the parsed connections, labels and icon names. Select the rendered diagram, choose Export Selection and export SVG or a high-resolution PNG at 3x. Save it separately using the same ARCH number with a native suffix. Compare against evidence/diagram-manifest.md. Keep the original local versions unless the corresponding LaTeX inclusion and provenance statement are updated. See [architecture syntax](https://docs.eraser.io/architecture-diagram-syntax) and [export options](https://docs.eraser.io/export).

## Reproduce local observations

Run from the application repository root in a separate local checkout with Docker Compose, locked Python dependencies, Node 22, Chrome and frontend dependencies installed. The demo rejects live providers. Launch only the dedicated demo for campaign actions. The normal API on port 8000 supplies its public documentation. The stack launch commands below are for reproduction. The observed stacks were already running.

    ./scripts/dev-up.sh --frontend
    ./scripts/demo.sh up
    curl -fsS http://127.0.0.1:8000/health/ready
    curl -fsS http://127.0.0.1:5174/health/ready
    .venv/bin/python -B demo/check.py
    python3 report/scripts/capture-screenshots.py
    python3 report/scripts/benchmark.py
    PYTHONPATH=. .venv/bin/python -B report/scripts/check-missing-approval.py

The check seeds a saved diagnosis for yesterday UTC and creates a thread. Capture creates another demo campaign, approves and publishes it paused to the local substitute, and creates a thread. Synthetic rows remain in the demo database. Keep a copy of the original evidence before capture. Dates, UUIDs, number of rows and timing results will change. Capture overwrites the screenshot manifest and PNGs. Benchmark overwrites its JSON. Update the narrative separately when replacing historical evidence. Swagger may require access to its static assets.

For the recorded automated checks see evidence/test-results.md. Run the infrastructure selection on a Docker-capable host with no custom database variables targeting persistent resources. Frontend commands run from frontend. No upload, deployment, paid inference or live mutation is required for any report build.

## Evidence map

- repository-analysis.md and inspection.tsv document the analysis boundary, digests, API paths and SQL mappings.
- implementation-status.md evaluates the core roadmap and proposed extensions.
- requirements-traceability.md covers the twelve acceptance questions in Chapters 1 and 4.
- test-results.md, python-results.tsv and frontend-results.txt preserve outcomes without private fixture parameters.
- benchmark-results.json records individual timings in milliseconds.
- code-evidence.md gives the source lines for all seven Python excerpts.
- screenshot-manifest.md and diagram-manifest.md record visual provenance.
- limitations.md and quality-review.md record remaining conditions and checks.
