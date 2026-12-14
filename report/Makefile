.PHONY: pdf word diagrams
pdf:
	bash scripts/build-report.sh
word: pdf
	python3 scripts/build-docx.py
diagrams:
	bash scripts/generate-diagrams.sh
	node scripts/architectures.mjs
	python3 scripts/render-vectors.py
