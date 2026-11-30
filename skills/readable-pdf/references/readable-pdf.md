# Readable PDF - Design System

The durable design system for the `readable-pdf` skill. Read this before
building any PDF with the skill. The companion `SKILL.md` is the workflow;
this file is the rules the workflow enforces.

## 1. Purpose and promise

A readable PDF is a document a stranger can understand fast, including a
reader with no background in the subject. The design serves one goal: the eye
lands on what matters first, and the text never fights the reader.

Every PDF built with this skill has the same five properties:

1. One idea per block.
2. The verdict first.
3. Bionic reading, balanced.
4. Semantic highlighting, exactly four kinds.
5. Perfect maths, rendered with local KaTeX.

If a change would make the page prettier but harder to scan, do not make it.
If a change would add a second background colour, a card, a badge or a
decorative box, do not make it. Clean beats clever.

## 2. Reading structure

### 2.1 The header

Every document opens with a full-bleed header containing, in order:

1. The title as an `h1` in Montserrat Bold, 15.5 to 16.5pt.
2. A one-line metadata bar: document kind, subject, audience, date.
3. A 2 to 3 sentence executive verdict. It states the point, the method in
   one clause, and how to use the document. The reader knows the point before
   reading the body.

### 2.2 The 3-pass ladder

Structure the body so it can be read in three passes:

- **Pass 1, 10 minutes:** the header verdict plus the first two sections.
  After this pass the reader can state the point and the shape of the answer
  in their own words.
- **Pass 2, 30 minutes:** add the mechanism sections. After this pass the
  reader can explain any one mechanism and work out a result from its inputs.
- **Pass 3, 60 minutes:** add the trust section, the drills and the
  self-test. After this pass the reader can explain the whole document to
  someone else.

State the passes at the top of the document, in the header verdict or just
below it, so the reader can choose how much time to spend.

### 2.3 One idea per block

- Section intros are 2 to 3 lines.
- Paragraphs carry one idea. A paragraph that needs a second idea is two
  paragraphs.
- Comparisons and multi-attribute rules go in tables, not in prose.
- Sentences are short. A sentence over 25 words earns a second look; split
  it unless the extra length is a quoted formula or a figure.
- End every substantive document with a self-test of 3 to 5 questions with
  answers, and a glossary of the symbols or terms used. A reader who can
  answer the test has understood the document.

## 3. Typography

Headings are Montserrat, body text is Quicksand. The two fonts do different
jobs and must never be swapped.

| Role | Font | Weight | Size | Line height |
| --- | --- | --- | --- | --- |
| Title (h1) | Montserrat | 700 | 15.5 to 16.5pt | 1.24 |
| Section (h2) | Montserrat | 700 | 11.6pt | 1.3 |
| Subsection (h3) | Montserrat | 700 | 10pt | 1.3 |
| Body | Quicksand | 400 | 9.6 to 9.8pt | 1.55 to 1.60 |
| Table cell | Quicksand | 400 | 9.0pt | 1.40 |
| Table header | Montserrat | 700 | 9.0pt | 1.40 |
| Footer | Quicksand | 400 | 8.5pt | 1.45 |
| Muted note | Quicksand | 400 | 8.2pt | 1.45 |

Bold text uses Quicksand 700 in colour `#111827`. The rule is explicit in
CSS: `b, strong { font-family: 'Quicksand', 'Inter', sans-serif;
font-weight: 700; color: #111827; }`.

### 3.1 The four `@font-face` rules

Declare exactly four separate `@font-face` blocks: Montserrat 600,
Montserrat 700, Quicksand 400, Quicksand 700. Never combine weights into a
single `font-weight: 400 700` range, and never point a combined range at
`local('Inter')` or `local('Quicksand')`: Chromium binds the 400 regular face
to the whole range and bold text renders in regular weight.

Each block lists a `local()` stack first, then a `url()` to a sibling `fonts/`
directory when woff2 files are available at build time:

```css
@font-face {
  font-family: 'Montserrat';
  src: url('fonts/Montserrat-Bold.woff2') format('woff2'),
       local('Montserrat Bold'), local('URWGothic-Demi'),
       local('TeXGyreAdventor-Bold'), local('Inter Display Bold');
  font-weight: 700;
  font-style: normal;
}
```

The four files are `Montserrat-SemiBold.woff2`, `Montserrat-Bold.woff2`,
`Quicksand-Regular.woff2`, `Quicksand-Bold.woff2`. KaTeX brings its own 21
woff2 files; they are resolved by the inlined KaTeX CSS, not by these rules.

## 4. Domain palettes

Pick one palette for the whole document, matching the subject. All palettes
pair with `--text: #1F2937` and `--bg: #FFFFFF`, for contrast of at least
4.5 to 1.

| Domain | `--primary` | `--accent` |
| --- | --- | --- |
| Science, Healthcare and Education | `#114B5F` Deep Forest Teal | `#2C5E8A` Slate Blue |
| Legal, Banking and Regulatory | `#7A1C24` Deep Burgundy | `#1E3A5F` Slate Navy |
| Finance, Corporate and Strategy | `#0F2C59` Oxford Navy | `#1B6B93` Teal Slate |
| Technology and Engineering | `#1E293B` Charcoal Indigo | `#2563EB` Royal Cobalt |
| Minimalist Executive Briefs | `#18181B` Obsidian Slate | `#1E3A8A` Deep Navy |

Science is the default. Do not invent a new palette without a reason written
in the build note. Headings use `--primary` (h2) and `--accent` (h3). Links
use `--accent`. The full-bleed header background is `--primary` with white
text.

## 5. Flat canvas and the highlight exception

The universal reset applies to the whole document:

```css
* { border: none; border-radius: 0; box-shadow: none; background: transparent; outline: none; }
```

No bordered cards, no pill badges, no walls of prose, no decorative boxes.
Only four selectors may declare borders or backgrounds in the base system:
`th`, `td`, `hr` and `.full-bleed-header`.

The highlight exception adds exactly three more: `.hl`, `.hl-warn` and
`tr.hl td`. This is a documented exception, in the same spirit as the
`.q-stem` exception in the TAB-10 question PDFs. No other selector declares
a background. If a new element needs a background, it must be one of the four
highlight kinds in section 7, applied through `.hl` or `.hl-warn`, and the
build note must say so.

## 6. Bionic reading

Bionic reading means bolding the first 1 to 3 letters of key words so the eye
catches the shape of the word before reading the whole word. It is a reading
aid, not decoration. Applied badly it is noise; applied well it is invisible
until the reader notices they are reading faster.

### 6.1 The algorithm

A Bionic lead-in is a `<b class="bio">` element wrapping 1 to 3 leading
letters of a word, with the rest of the word immediately after it in plain
text. Example: `<b class="bio">Rep</b>eat counting`,
`<b class="bio">Sim</b>ilarity checking`.

Apply Bionic only to words in these four classes:

1. **Method names.** The named methods, checks or mechanisms of the
   document, at every occurrence. Example: the 10 TAB-10 check names.
2. **Defined terms, first use.** A term at the sentence where it is defined,
   once. Example: `<b class="bio">Sco</b>re out of 100`.
3. **Section-heading lead words.** The first word of every h2 and h3, once
   per heading. Example: `<b class="bio">How</b> the ranking works`.
4. **Key figures, first use.** A figure the whole document turns on, at its
   defining sentence, once. Example: `The biggest <b class="bio">wei</b>ght
   (25)`.

### 6.2 Hard limits

- At most 3 letters bolded, never more. A word of 3 letters or fewer is
  bolded whole (`<b class="bio">How</b>`).
- Never a function word in the body: never bold the first letters of the,
  and, of, to, a, in, on, for, with, is, are. Heading lead words are the
  only exception, because a heading has no other word to carry the eye.
- Never inside maths. A KaTeX expression is never touched by Bionic.
- Never a whole sentence, never a whole phrase, never two Bionic words next
  to each other in the same sentence unless they are a method name pair the
  document itself pairs.
- Never bold a word twice in the same paragraph for classes 2 and 4; once
  is the point.

### 6.3 Counting

The build script counts every Bionic application and prints the counts by
class: method names, defined terms, heading lead words, key figures. The
verifier recounts from the HTML and fails if any `<b class="bio">` wraps
more than 3 letters, wraps a space, or appears inside a KaTeX span. A Bionic
count of zero is allowed only for a document with no method names and no
headings to carry it; the build note must say so.

## 7. Semantic highlighting

Highlighting marks meaning, not importance in general. There are exactly
four kinds. Three share one cool tint on purpose: one highlighter, not
three. The fourth is warm so a warning can never be mistaken for a formula.

| Kind | Class | Colour | Use it on |
| --- | --- | --- | --- |
| Formula | `.hl` | `#E6F2F5` pale teal-blue | Every display equation block. |
| Definition | `.hl` | `#E6F2F5` pale teal-blue | The sentence or block that defines a term, once per term. |
| Key result | `.hl` | `#E6F2F5` pale teal-blue | A total row, a final score, a verdict number. One per table at most. |
| Caution | `.hl-warn` | `#FDF0E6` pale warm peach | A warning, a limit, a trap, a "do not" rule. |

The warm tint `#FDF0E6` is chosen because it reads as "pay attention" without
the alarm of red, and dark text on it keeps contrast above 4.5 to 1. Do not
swap it for yellow: yellow fails the calm of the rest of the page.

### 7.1 Authoring convention

In the Markdown source, a callout paragraph is a blockquote whose first words
are a bold label:

```markdown
> **Key result:** the total is 86.49 out of 100.
> **Definition:** a score is the sum of its 10 point values.
> **Caution:** Chapters 7 and 8 have no past papers, so their scores rest on the book.
```

The build script turns `Key result`, `Definition` and `Formula` callouts
into `<div class="hl callout">` blocks, and `Caution` callouts into
`<div class="hl-warn callout">` blocks. Display equations are highlighted
automatically; the author never marks them by hand.

Table rows are highlighted by a config list of substrings
(`--highlight-rows`): a row containing a listed substring gets
`class="hl"`. Each substring must match exactly one row, or the build fails.
Example: the Rank 1 total row, matched by `86.49`.

### 7.2 Density cap

- At most 1 highlight per 150 words of body text.
- Never two highlights adjacent to each other with fewer than 20 words
  between them.
- Never a whole paragraph highlighted. A highlight is a block (an equation,
  a callout, a table row), never a `<p>` element.
- Never highlight decoration: no highlight on a heading, a footer, a page
  number or a metadata line.

The verifier enforces the cap, the adjacency rule and the no-paragraph rule,
and reports the highlight counts by kind.

## 8. Tables

Booktabs style. Full width, collapsed borders, no vertical lines.

- `th, td`: left aligned, top vertical, padding `5.5px 8px`, 9.0pt,
  line height 1.40.
- `th`: Montserrat 700, `border-bottom: 2px solid var(--primary)`,
  `color: var(--primary)`, background `#E6F2F5`.
- `td`: `border-bottom: 1px solid rgba(0,0,0,0.10)`.
- `tr`: `break-inside: avoid`, so a row never splits across pages.
- `thead`: `display: table-header-group`, so a long table repeats its header
  on the next page.
- Rows are atomic, 5 to 8 lines max. A row over 10 to 12 lines is pushed
  whole to the next page by the renderer and leaves a gap of 40mm or more at
  the bottom of the current page. Split multi-part entries into separate
  rows, for example Clause 1A and Clause 1B.

## 9. Page setup

- `@page { size: A4; margin: 16mm 17mm 18mm 17mm; background: #FFFFFF; }`
  (the base quicksand template uses 15mm 16mm; the proven math-heavy values
  are 16mm 17mm 18mm 17mm, and this skill keeps the proven values).
- Footer bottom-right: `"Page " counter(page) " of " counter(pages)`,
  Quicksand 8.5pt, colour `#4B5563`.
- Footer bottom-left: the short document title, same style. Never an
  attribution to a tool or a model. The old template text "Document Reference
  | Prepared by Gemini" is stale and must not be copied.
- `h2 + p, h3 + p { break-after: avoid; }`: a heading never sits alone at the
  bottom of a page with its first paragraph on the next page.
- Screen preview: `body { max-width: 900px; margin: 0 auto; padding: 32px 40px; }`
  under `@media screen` only.

## 10. Maths contract

Maths is rendered with local KaTeX, pre-rendered at build time. There is no
other maths path in this skill.

- KaTeX 0.19.1 or newer, installed locally (`npm install katex`) or pointed
  at with `--katex-dir`. Never a CDN link, never a network fetch at build
  time.
- `scripts/render_math.cjs` calls `katex.renderToString(tex,
  { throwOnError: true, displayMode: ... })` and strips the MathML
  `<annotation>` element. One render error stops the build.
- Display equations (`$$...$$`) become centred `<div class="math-display hl">`
  blocks. Inline maths (`$...$`) becomes `<span class="math-inline">`.
- The build asserts no `$` remains unextracted and no `@@` placeholder
  remains unsubstituted.
- The verifier scans the PDF text for raw LaTeX substrings (`\frac`, `\vec`,
  `\text`, `\sum`, `\sqrt`, `\int`, `\mathrm`) and fails on any hit. It also
  fails on any `http` or `https` in the HTML outside the MathML and SVG
  namespace URLs, which are not links.
- KaTeX equations extract jumbled in the PDF text layer (positioned spans);
  that is expected. Judge maths by raster inspection, not by the text layer.

## 11. Font contract

- Document fonts are Montserrat and Quicksand, from local woff2 files in a
  sibling `fonts/` directory when available, with the `local()` stacks from
  section 3.1 as fallback. Never a Google Fonts `@import` or `<link>`, never
  a network fetch at build time.
- If the woff2 files are absent, the build still runs and falls back to
  system fonts, but the build log must say so and the PDF is not called
  final typography until the fonts are present.
- The verifier asserts the families, not just embedding: a built PDF must
  embed Montserrat and Quicksand, and KaTeX_Main when the document contains
  rendered maths. A fallback-font build fails the fonts check, even if every
  font in it is embedded. This is what stops a silently wrong-looking PDF
  from passing as a finished one.
- Never vendor font binaries into the skill repository. The skill ships the
  `@font-face` rules; the builder supplies the files.

## 12. Page-fill gates

- Flowing pages: at least 78 percent vertical fill. Aim for at least 85.
- Final page: at least 25 percent.
- A single-page document is held to 85 percent, like a flowing page.
- Fill is measured by rendering each page to PNG at 150 DPI and scanning for
  dark pixels inside a window inset 25mm top and bottom. The build script
  prints the fill of every page.
- If a page fails, split tall table rows first, then adjust `@page` margins
  (16mm 17mm 18mm 17mm, plus or minus 1mm) and cell padding (5.5px 8px to
  7px 9px), then re-run. Never shrink the font to force a fill.

## 13. Verification checklist

Before any PDF built with this skill is delivered, all of these hold:

1. `verify-readable-pdf.py` exits 0 on the built HTML and PDF pair.
2. KaTeX render errors: 0. Display and inline counts reported and sane.
3. Raw LaTeX substrings in PDF text: 0. Em dashes and en dashes: 0.
   External URLs in the document: 0.
4. Bionic counts reported by class; no lead-in longer than 3 letters; none
   inside maths.
5. Highlight counts reported by kind; density at most 1 per 150 words; no
   adjacent highlights; no highlighted paragraph.
6. Fonts embedded. A4 size. Page count reported. No blank page.
7. Pages raster-inspected at 150 DPI: header, one equation page, one table
   page, one Bionic-heavy page, the final page. Bold contrast crisp, Bionic
   lead-ins visible, highlighter blocks clean, equations crisp, no overflow,
   no box glyph.

## 14. What the skill never does

- No network calls at build time or at read time.
- No telemetry, analytics, usage pings, crash reporting or tracking endpoints.
- No secrets, no credentials, no vendor wiring.
- No hand-editing of scores, stems or figures in the PDF. A figure changes
  only by changing the source and rebuilding.
- No claim the document cannot support. A prediction is stated as a
  prediction, with its evidence and its limits, in the trust section.

## 15. TLDR rule

Every substantive response that delivers a PDF built with this skill ends with
a short TLDR: what was done, what was found, what the user needs to do next.

## 16. Provenance

Adapted from the user's own local `quicksand-montserrat-pdf` skill (Quicksand
and Montserrat PDF Architect: flat canvas, booktabs tables, domain palettes,
page-fill verification) and the verified TAB-10 explainer build of 29 to 30
November 2026: 9 pages, 13 display equations plus 100 inline segments, 0
KaTeX errors, Bionic lead-ins counted at 45 (10 method names times 3, 3
definition words, 12 section-heading lead words), highlighter `#E6F2F5` on
all 13 equation blocks, the Rank 1 total row and the fast-ladder Advanced
row, page fills 94.3 to 99.8 percent flowing and 33.2 percent final.

This skill keeps those proven values and adds three things the source build
did not have as rules: the Bionic algorithm of section 6, the four-kind
highlight taxonomy of section 7, and the deterministic verifier. It also
changes two details deliberately: Bionic lead-ins use `<b class="bio">`
instead of plain `<b>` so the verifier can count them exactly, and the
caution highlight uses the warm tint `#FDF0E6` instead of sharing the cool
tint.
