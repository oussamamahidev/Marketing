from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
out = root / "output"
out.mkdir(exist_ok=True)
patterns = ["*.tex", "*.bib", "frontmatter/*.tex", "chapters/*.tex",
            "assets/screenshots/*.png", "assets/excerpts/*.txt", "diagrams/*/exports/*.pdf"]
with ZipFile(out / "Overleaf.zip", "w", ZIP_DEFLATED) as archive:
    for pattern in patterns:
        for path in sorted(root.glob(pattern)):
            archive.write(path, path.relative_to(root))
