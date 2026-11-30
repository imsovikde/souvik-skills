# Demo build note - readable-pdf

This example proves the skill end to end. It rebuilds the TAB-10 explainer
from its Markdown source using only this skill's own template and scripts.

## Source

- `TAB-10-Explained-Simply-Beginner-to-Advanced.md` - the explainer source,
  341 lines, unchanged from `~/workspace/your_files/`.
- `bionic-terms.json` - the 13 Bionic terms (10 method names, 3 definition
  words), written with `<b class="bio">` lead-ins.
- `highlight-rows.json` - the 2 highlighted table rows (`86.49`, `Advanced`).

## Build command

```bash
python skills/readable-pdf/scripts/build-readable-pdf.py \
  --input skills/readable-pdf/examples/TAB-10-Explained-Simply-Beginner-to-Advanced.md \
  --out-dir <out-dir> \
  --title "TAB-10, Explained Simply: Beginner to Advanced" \
  --metadata "Explainer | TAB-10 scoring system | CBSE Class 11 Physics (042) Half-Yearly 2026-27 | For Rohit | 30 November 2026" \
  --verdict "A plain-language guide to the TAB-10 score behind the 41 predicted questions: what the score means, the maths behind it, and how the ranking works. Written for a reader with no STEM background. Read it in 3 passes: 10 minutes for the score and the ranking, 30 minutes for all 10 checks, 60 minutes to explain it to someone else." \
  --footer-left "TAB-10 Explained Simply | CBSE Class 11 Physics (042)" \
  --palette science \
  --katex-dir <path-to-katex-0.19.1> \
  --fonts-dir <path-to-fonts> \
  --bionic-terms skills/readable-pdf/examples/bionic-terms.json \
  --highlight-rows skills/readable-pdf/examples/highlight-rows.json
```

Run under a Python with `markdown`, `Pillow` and `WeasyPrint` installed, and
with `node` on PATH. The demo was built 30 November 2026 with KaTeX 0.19.1,
WeasyPrint 70.0, palette `science`.

## Results (verified 30 November 2026)

- PDF: 9 pages, A4, 97,753 bytes.
- SHA-256: `5435aa1ad591276192fbc92ca580ecf04480db2e051a590b5b61afdee915eea4`
- HTML: 210,337 bytes, SHA-256 `3c5eeca9cf8ec4acda669d46fe971eeaa039602b154f820ea9cdb5fedd6ff7bf`.
- Equations: 13 display plus 100 inline, KaTeX render errors 0.
- Bionic: 51 lead-ins (33 terms plus 18 heading lead words).
- Highlights: 15 `hl` blocks (13 display equations plus 2 table rows), 0
  `hl-warn`, 15.1 percent of words highlighted.
- Page fills: 99.8, 99.2, 96.2, 99.2, 94.3, 97.1, 99.8, 98.1 percent flowing,
  33.2 percent final. Gates pass (flowing at least 78, final at least 25).
- Verifier: `verify-readable-pdf.py` exits 0, 9 checks, 0 failed, 0 skipped.
- Raster inspection at 150 DPI, pages 1, 2, 4, 8, 9 seen: bold contrast good,
  Bionic lead-ins visible, highlighter blocks clean, KaTeX crisp, no
  overflow, no box glyph, no blank page.

## Fonts

Font binaries are NOT vendored in this repository. The build resolves the
four Montserrat/Quicksand woff2 files and the 21 KaTeX woff2 files from a
sibling `fonts/` directory next to the output HTML (see the skill's font
contract). Place your own `fonts/` directory there when rebuilding; without
it the build falls back to system fonts and the log says so.

## Differences from the original explainer PDF

The original explainer PDF (SHA-256 `2664c737...`, 97,601 bytes) was built
with a one-off script. This demo rebuilds the same source through the skill
and differs in two deliberate improvements only:

1. Bionic lead-ins use `<b class="bio">` instead of plain `<b>`, so the
   verifier can count them exactly.
2. Heading Bionic is generic (first word of every h2/h3) instead of a
   hand-written list, so all 18 headings carry a lead-in, including the 10
   Check headings, instead of only 12.

Content, numbers, scores and wording are unchanged. Page fills are identical
to the original build.
