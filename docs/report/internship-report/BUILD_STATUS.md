# Build and delivery status

Prepared on 24 October 2026.

## Completed

- Full English manuscript with exactly four numbered main chapters.
- Cover, reserved personal acknowledgments, abstract/keywords, contents, figures/tables/acronyms.
- Unnumbered general introduction/conclusion, bibliography and three lettered appendices.
- 31-operation API inventory, exact accounting example, security/reliability and actual limitations.
- 8 native Eraser source files with type headers, evidence/placement register and export instructions.
- 6 copied code excerpts verified exactly against the registered repository source lines.
- All 624 Phase 1 input hashes still matched; no application input was changed.
- PDF compiled successfully: **60 pages, A4**.
- Final bibliography, reference/label checks, shell syntax and offline structure checks passed.
- No unresolved citations/references, duplicate labels, overfull text boxes or final compiler/BibTeX warnings.
- Report validator passes Ruff lint and formatting checks.
- Sample cover/body/appendix pages inspected visually.

## Compilation

Compiler: official portable Tectonic 0.17.0 (temporary /tmp installation).
Release archive: tectonic-0.17.0-x86_64-unknown-linux-musl.tar.gz.
Verified SHA-256: 8533d07f9ccbd7a65824b9e0459041bca34af1eb33daba48f59215593753a3b7.
No system packages installed; no project content uploaded for compilation.
The compiler downloaded public TeX/fonts into a temporary cache.

The final build used:
```text
tectonic --untrusted --keep-logs --keep-intermediates --outdir build main.tex
```

Final local validation used:
```bash
python3 tools/validate.py --pdf build/main.pdf --build-log build/main.log
```

The first build found two overflowing source-path table rows, a duplicate cover-page link and undated-reference warnings. Those were corrected and the report was recompiled. Unknown publication years are explicitly n.d. with actual access dates; they were not invented.

## Deliberate manual completion

1. Edit metadata.tex for the personal/academic/company cover fields, as requested.
2. Replace the acknowledgments and add the official approved company profile/actual personal contributions.
3. Render/review/export the 8 supplied Eraser diagrams. No Eraser renderer or authenticated export was available; none is claimed. The compiled PDF displays 8 clearly labeled pending-export frames. Copy exports to figures/architecture using the documented basenames and recompile.
4. Confirm school-specific formatting/confidentiality requirements before submission.

Offline Eraser header/brace checks are not renderer validation.
The source ZIP can be uploaded to Overleaf; choose main.tex and pdfLaTeX.
The bundled report.pdf is the delivery snapshot; rebuild after edits.

## Scope

Historical application test counts remain dated. No live provider, paid model call, advertisement write, global-control change or production release was performed. Compiling this report does not change application acceptance.

