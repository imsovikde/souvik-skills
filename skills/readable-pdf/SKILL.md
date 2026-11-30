---
name: readable-pdf
description: Turn any Markdown document into a beautiful, easy-to-read A4 PDF with balanced Bionic reading and semantic background highlighting of the important things such as equations, definitions, key results and cautions. Use whenever generating a PDF that a reader must understand fast, including explainers, question papers, legal guides, cheat sheets and briefs.
---

# Readable PDF

Make every PDF you generate read like the TAB-10 explainer: plain language, big
typography, the eye landing on what matters first. The reader may have no
background in the subject. The PDF must still be easy.

Read `references/readable-pdf.md` before building. It is the durable design
system. This file is the workflow.

## When to use

Use this skill whenever the user asks for a PDF, or for a document that will
become a PDF: an explainer, a question paper, a legal guide, a cheat sheet, a
brief, a report, a study note. Any subject. If the output is a PDF a human
must read and understand fast, use this skill.

## The promise

Every PDF built with this skill has the same five properties:

1. **One idea per block.** Short paragraphs, short table rows, one idea each.
2. **The verdict first.** A full-bleed header with the title, a metadata line,
   and a 2 to 3 sentence executive verdict. The reader knows the point before
   reading the body.
3. **Bionic reading, balanced.** The first 1 to 3 letters of key words are
   bolded so the eye catches them. Never whole sentences, never more than 3
   letters, never inside maths.
4. **Semantic highlighting.** Important things sit on a pale background:
   equations, definitions, key results, cautions. Exactly four kinds, each
   with its own rule. Nothing else gets a background.
5. **Perfect maths.** Every equation is rendered with local KaTeX. Zero render
   errors, zero raw LaTeX visible in the PDF text.

## Workflow

### 1. Structure the source

Write or take the source as Markdown. Then shape it for the 3-pass reading
structure:

- **Pass 1, 10 minutes:** the header verdict plus the first two sections.
  After this pass the reader can state the point and the ranking in their own
  words.
- **Pass 2, 30 minutes:** add the mechanism sections. After this pass the
  reader can explain any one mechanism and work out a score from its inputs.
- **Pass 3, 60 minutes:** add the trust section, the drills and the self-test.
  After this pass the reader can explain the whole document to someone else.

Keep section intros to 2 to 3 lines. Keep table rows atomic, 5 to 8 lines max.
Never write an em dash or an en dash anywhere; use hyphens, colons, commas or
parentheses. Never use `<code>` in prose; use bold instead.

### 2. Build

```bash
python skills/readable-pdf/scripts/build-readable-pdf.py \
  --input doc.md --out-dir out/ \
  --palette science \
  --katex-dir ./node_modules/katex \
  --fonts-dir ./fonts
```

The build script does the whole pipeline: clean dashes, extract maths,
pre-render with local KaTeX (`throwOnError: true`), convert Markdown to HTML,
apply Bionic lead-ins and highlight classes, assemble the HTML from
`assets/template.html`, and compile the PDF with WeasyPrint. It prints counted
results: display equations, inline segments, Bionic applications, highlights,
page fills. No network fetches at any step. If KaTeX or WeasyPrint is missing,
the script stops and says exactly what to install; never fall back to a
rendered image of an equation or to unrendered LaTeX.

Palettes: `science` (default, `#114B5F` / `#2C5E8A`), `legal`
(`#7A1C24` / `#1E3A5F`), `finance` (`#0F2C59` / `#1B6B93`), `tech`
(`#1E293B` / `#2563EB`), `executive` (`#18181B` / `#1E3A8A`). Pick the one
that matches the subject. Do not invent a new palette without a reason written
in the build note.

### 3. Verify

```bash
python skills/readable-pdf/scripts/verify-readable-pdf.py \
  --html out/doc.html --pdf out/doc.pdf --fill-report out/fill.json
```

The verifier is deterministic and exits non-zero on any failure. Fix every
failure and re-run until it exits 0. Then raster-inspect the rendered pages
at 150 DPI: header, one equation page, one table page, one Bionic-heavy page,
the final page. Confirm bold contrast, visible Bionic lead-ins, clean
highlighter blocks, crisp equations, no overflow, no box glyph, no blank
page.

### 4. Deliver

Hand the user the PDF path, page count, SHA-256 and the counted verification
results. End a substantive response with a short TLDR: what was done, what
was found, what the user needs to do next.

## Gates

All of these must hold before the PDF is delivered:

- Flowing pages at least 78 percent fill, final page at least 25 percent.
  Aim for at least 85 percent flowing.
- KaTeX render errors: 0. Raw LaTeX substrings in PDF text: 0.
- Em dashes and en dashes: 0. External URLs in the document: 0.
- Bionic lead-ins counted and reported; no lead-in longer than 3 letters.
- Highlights counted and reported; density at most 1 highlight per 150 words
  of body; never two highlights adjacent; never a whole paragraph
  highlighted.
- Fonts embedded. A4 size. No blank page.

## Files in this skill

- `references/readable-pdf.md` — the full design system. Read it first.
- `assets/template.html` — the HTML template. Four separate `@font-face`
  rules, flat-canvas reset, booktabs tables, highlight and equation classes.
- `scripts/build-readable-pdf.py` — the deterministic build pipeline.
- `scripts/render_math.cjs` — local KaTeX pre-rendering, called by the build.
- `scripts/verify-readable-pdf.py` — the deterministic verifier, with a
  standalone self-test (`--self-test`).
- `examples/` — a complete demo build from a real document, with its build
  note recording pages, SHA-256, equation counts and page fills.

## Provenance

Adapted from the user's own local `quicksand-montserrat-pdf` skill and the
verified TAB-10 explainer build of 29 to 30 November 2026: 9 pages, 13 display
equations plus 100 inline segments, 0 KaTeX errors, Bionic lead-ins counted
at 45, page fills 94.3 to 99.8 percent flowing and 33.2 percent final. The
skill keeps the proven values and adds the Bionic algorithm, the four-kind
highlight taxonomy and the verifier as first-class rules.
