"""Offline document checks; no application/provider calls or remote rendering."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit("FAIL: " + message)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict-figures", action="store_true")
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--build-log", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    paths = [p for p in root.rglob("*.tex") if "build" not in p.relative_to(root).parts]
    documents = {path: path.read_text() for path in paths}
    chapters = [root / "chapters" / f"chapter{n}.tex" for n in range(1, 5)]
    require(all(path.exists() for path in chapters), "Missing main chapter")
    require(
        sum(len(re.findall(r"\\chapter\{", documents[path])) for path in chapters) == 4,
        "Exactly four numbered main chapters are required",
    )
    require(not (root / "chapters/chapter5.tex").exists(), "Unexpected fifth chapter")
    require(
        [len(re.findall(r"^\\section\{", documents[path], re.M)) for path in chapters]
        == [8, 8, 11, 12],
        "Required chapter section counts differ",
    )
    citations: set[str] = set()
    labels: list[str] = []
    refs: set[str] = set()
    figures = []
    for path, text in documents.items():
        if path.name == "preamble.tex":
            continue
        for names in re.findall(r"\\cite[pt]?\{([^}]+)\}", text):
            citations.update(name.strip() for name in names.split(","))
        labels.extend(re.findall(r"\\label\{([^}]+)\}", text))
        labels.extend(re.findall(r"label=\{([^}]+)\}", text))
        refs.update(re.findall(r"\\(?:ref|pageref)\{([^}]+)\}", text))
        for kind, target in re.findall(r"\\(input|lstinputlisting)(?:\[[^]]*\])?\{([^}]+)\}", text):
            candidate = root / (target + ".tex" if kind == "input" else target)
            require(candidate.is_file(), f"Missing included file {target}")
        figures.extend(re.findall(r"\\reportfigure\{([^}]+)\}\{([^}]+)\}\{([^}]+)\}", text))
    require(len(labels) == len(set(labels)), "Duplicate explicit label")
    all_labels = set(labels) | {item[2] for item in figures}
    require(refs <= all_labels, "Unresolved source references: " + str(refs - all_labels))
    bib_keys = set(re.findall(r"@\w+\{([^,]+),", (root / "references.bib").read_text()))
    require(citations <= bib_keys, "Missing bibliography entry")
    manifest = json.loads((root / "diagrams/manifest.json").read_text())
    require(len(manifest) == 8 and len(figures) == 8, "Expected eight figures")
    require(
        {item["id"] for item in manifest} == {item[0] for item in figures},
        "Figure/source manifest mismatch",
    )
    allowed = {
        "cloud-architecture-diagram",
        "flow-chart",
        "sequence-diagram",
        "entity-relationship-diagram",
    }
    pending = []
    for item in manifest:
        content = (root / "diagrams" / item["source"]).read_text()
        require(content.splitlines()[0] == item["type"], "Incorrect Eraser header")
        require(item["type"] in allowed, "Unsupported Eraser type")
        require(content.count("{") == content.count("}"), "Unbalanced diagram braces")
        require(
            not re.search(r"^(?:graph TD|flowchart |@startuml)", content, re.M),
            "Non-Eraser diagram syntax",
        )
        exported = any(
            (root / "figures/architecture" / (item["id"] + ext)).is_file()
            for ext in (".pdf", ".png")
        )
        if not exported:
            pending.append(item["id"])
    excerpts = json.loads((root / "tools/source-excerpts.json").read_text())
    require(len(excerpts) == 6, "Expected six copied excerpts")
    for item in excerpts:
        require((root / "tools/excerpts" / item["name"]).is_file(), "Missing excerpt")
    if args.build_log:
        log = args.build_log.read_text(errors="replace")
        require(
            not re.search(
                r"(?:LaTeX Error:|Citation .*undefined|Reference .*undefined|"
                r"There were undefined|multiply defined|Overfull \\hbox)",
                log,
            ),
            "Compilation log contains unresolved references, errors or overflow",
        )
    if args.pdf:
        require(args.pdf.is_file() and args.pdf.stat().st_size > 1000, "Missing PDF")
        if shutil.which("pdfinfo"):
            info = subprocess.run(
                ["pdfinfo", str(args.pdf)], check=True, capture_output=True, text=True
            ).stdout
            require("A4" in info, "PDF is not A4")
            pages = re.search(r"Pages:\s+(\d+)", info)
            print("PDF pages:", pages.group(1) if pages else "not parsed")
        if shutil.which("pdftotext"):
            text = subprocess.run(
                ["pdftotext", str(args.pdf), "-"], check=True, capture_output=True, text=True
            ).stdout
            numbers = re.findall(r"^CHAPTER\s+(\d+)\s*$", text.replace("\f", "\n"), re.M)
            require(numbers == ["1", "2", "3", "4"], "PDF main chapter numbering differs")
            require("??" not in text, "PDF contains unresolved reference markers")
    print("PASS: four main chapters, required sections, includes, labels and bibliography")
    print("PASS: eight native diagram sources and six code excerpt files")
    print("NOTE: offline structure checks do not constitute Eraser rendering")
    if pending:
        print("PENDING: Eraser exports:", ", ".join(pending))
    require(not args.strict_figures or not pending, "Required Eraser exports are missing")


if __name__ == "__main__":
    main()
