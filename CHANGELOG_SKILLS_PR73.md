# Changelog for PR #73: exam-predictor + cbse-exam-predictor

Two new self-contained skills that rank exam questions by precedence from
previous year papers, a textbook, and the blueprint, using the SETTER
scoring mechanism (Setter-Model Exam Targeting and Estimation Routine).
Both skills work after a bare
`npx @imsovikde/skills install <name>` with nothing else installed: the
readable-pdf design system (template, build script, KaTeX render script,
verifier logic, font contracts) is embedded inside each skill folder,
adapted and attributed. No other skill is invoked or imported.

SETTER replaced the first mechanism (TAB-10) after that mechanism scored
5/41 (12.2%) against the actual CBSE Class 11 Physics Half-Yearly
2026-27 paper. SETTER models a human KV teacher setting a half-yearly
paper: the candidate pool is a complete NCERT inventory (every solved
example, exercise, derivation, text fact and figure, Chapters 1-8) plus
past papers and the question bank, scored by seven signals and selected
one candidate per blueprint cell, largest marks first.

## Added

### `exam-predictor` (universal, any subject)

- SKILL.md, references/exam-predictor.md (SETTER core, 11-field
  classification taxonomy, two-pass rule, attribution),
  assets/template.html, scripts/stage0_ingest_and_score.py (SETTER
  scorer, deterministic, stdlib only),
  scripts/build_predictor_pdf.py, scripts/render_math.cjs,
  scripts/verify_predictor.py (17 checks, including the SETTER manifest
  check and the no-overflow check), scripts/test_predictor.cjs,
  agents/openai.yaml, .claude-plugin/plugin.json (version 0.19.0).
- Example: a full demo on CBSE Class 12 Mathematics (041), 50 ranked
  questions, 36 pp A4. `examples/BUILD-NOTE.md` records the demo PDF by
  SHA-256; the binary is not in the repo.

### `cbse-exam-predictor` (CBSE Class 11-12)

- Same structure as `exam-predictor`, with the CBSE-specific layers
  (exam pattern, blueprint derivation, unit weightage, section mapping,
  NCERT lineage, retrieval ladder) in references/cbse-exam-predictor.md.
- Example: a rerun of the CBSE Class 11 Physics (042) Half-Yearly
  2026-27 case, 50 ranked questions, 36 pp A4.
  `examples/BUILD-NOTE.md` records the demo PDF by SHA-256; the binary
  is not in the repo.

## Shared core (identical in both skills, by design)

- SETTER scoring: seven signals, weights sum 100 per slot. S1 NCERT
  source 30, S2 freshness 15, S3 format fit 15, S4 setter rotation 10,
  S5 bank anchor 10, S6 fact kind 10 (1M slots only; the weight moves
  to S1 for other slots), S7 task completeness 10. Score is the sum of
  round(W * s, 2), not round of the unrounded sum. Selection order is
  E, D, C, B, A (largest marks first); OR twins use a different
  archetype from the MAIN in the same cell; no archetype twice.
- Classification: 11-field taxonomy, two-pass check, agreement rate
  reported. Minimum 50 ranked questions (blueprint slots first, then
  RESERVE ranks to reach 50). Reserves are interleaved with blueprint
  slots by final score in display order; slot_role RESERVE marks them
  as not exam slots.
- Output: readable-pdf design lock, questions only, trust page, honest
  verification statement verbatim (a prediction, never a guarantee).

## Repo surfaces

- `.claude-plugin/marketplace.json`: two entries (indices 21 and 22;
  readable-pdf is at index 20), category "Exam Preparation".
- `codex-plugin.json`: two entries (indices 21 and 22).
- `README.md`: seven slots per skill.
- `release-please-config.json`: two extra-files entries per skill
  (plugin version + plugin.json version).
- `package.json`: `test:exam-predictor` and `test:cbse-exam-predictor`
  in the test chain; `skills/*/examples/**` added to `files`.

## Fixes carried into the SETTER rebuild (in the shared core, applied identically to both skills)

1. Trust page used n_main instead of n_main + n_or for the blueprint
   slot count. Fixed in `build_predictor_pdf.py`.
2. Default template path resolved to `scripts/assets/template.html`,
   which does not exist; the template lives at `<skill>/assets/`.
   Fixed by preferring the parent directory when it holds `assets/`.
3. Exam labels sorted MAINs by mark tier, which mis-numbers Maths
   (5M long answers are Section D Q32-35, 4M case studies are Section E
   Q36-38). Fixed to sort by exam-section order (A, B, C, D, E) from
   the record's `exam_section` field, falling back to mark tier.
4. Reserve loop picked reserves without checking archetype
   distinctness, so reserves repeated selected MAINs (the Maths pool
   carries the same archetype in several papers). Fixed to skip any
   candidate whose archetype is already in the slate.
5. Section 2 ledger table overflowed the A4 content box (maths max
   word xMax 597.5pt, past the page edge). Fixed with a fixed-layout
   `table.ledger` (7.5pt, 3px cells). Verifier gained the no-overflow
   check (16th check at the time; the SETTER manifest check is 17th).
6. Multi-part stems rendered as an empty highlight block with the
   (a)(b)(c) parts outside it. Fixed by putting stem, subparts and
   options inside the `.q-stem` highlight div.
7. `--section-pattern physics|cbse` (default physics) rebinds the D/E
   section mapping and swaps the S1/S2 table D/E rows together, so the
   same core scores both patterns correctly.

## Demo results (SETTER)

### Demo 1: CBSE Class 11 Physics (042) Half-Yearly 2026-27

- 50 records: 33 MAIN, 8 OR, 9 RESERVE. Final scores 84.00 to 53.73,
  strictly decreasing, 0 ties.
- Conservation defects 0. Two-pass classification 1.0000.
  Sensitivity: 43 fragile ranks (synthetic ties in the demo pool,
  diagnostic not failure). Monte Carlo 500 seeds, 0 violations.
- Backtest against the actual paper (frozen ground truth, same match
  rule as the 5/41 comparison): global coverage 11/41 = 26.8%
  (primaries plus siblings; primaries only 9/41 = 22.0%),
  per-(chapter, section) coverage 5/41 = 12.2%, ceiling 32/41 = 78.0%.
  Marks: global 26/97 = 26.8%, per-section 11/97 = 11.3%. Target 50%
  (21/41) not reached. The backtest number is an upper bound, not a
  guarantee for a future paper, because the signal weights were tuned
  on this paper.
- PDF: 36 pp A4, 228,745 bytes,
  SHA-256 `f19262f178d50c4a2570ba88b053d498c64a600f3089768410c2fef734dedc95`.
  HTML SHA-256 `4ec3901c4fbb8ef964c66fc7947e948c052aeb1ee132fbaccae849c6dc378515`.
- Verifier: 17 checks, 0 failed, 0 skipped. 205 KaTeX spans, 0 leaks.
  12 fonts embedded. Page fills flowing 80.1-99.8%, final 40.3%.

### Demo 2: CBSE Class 12 Mathematics (041)

- 50 records: 38 MAIN, 0 OR, 12 RESERVE. Final scores 84.00 to 62.50.
  SETTER 79.00 to 58.50. 50 distinct archetypes, 0 format fallbacks.
- Conservation defects 0. Two-pass classification 1.0000.
  Sensitivity: 40 fragile ranks. Monte Carlo 500 seeds, 0 violations.
  15/50 picks overlap the previous mechanism's slate; 35 are new.
- Blueprint derived from Board 2023/2024/2025 papers (38 questions,
  80 marks) and solved to the official unit weightage (I 8, II 10,
  III 35, IV 14, V 5, VI 8). No maths backtest: no frozen ground truth
  exists for the 2026 Board paper, so no coverage number is claimed.
- PDF: 36 pp A4, 253,736 bytes,
  SHA-256 `3d9c87e0ab838bfb4ef473090cc5d1a764fc071fdf78eef0914a7c70f775b779`.
  HTML SHA-256 `e4b64ede7d92fceef3b21dd1c1dd283f24e7f4fb1ab8f60e52d2e61b5a0f871b`.
- Verifier: 17 checks, 0 failed, 0 skipped. 327 KaTeX spans (8 display,
  322 inline), 0 leaks. 12 fonts embedded. Page fills flowing
  81.7-99.8%, final 59.5%.

## Checks

- Preflight passes for both new skills.
- `npm run validate:skills` passes.
- `npm test` passes (with `/tmp/pybin/python` on PATH).
- `npm run build` passes.
- `npm pack --dry-run` includes every skill file (259 files, 2.1 MB).
- No new em/en dashes in the diff. Weights sum 100.00. Frontmatter
  parses under Python yaml and js-yaml. No AI trailers. No demo PDF
  binary in the tree.
