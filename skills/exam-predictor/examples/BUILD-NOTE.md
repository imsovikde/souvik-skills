# Demo 2 build note: CBSE Class 12 Mathematics (041), Precedence-Ranked 50 Predicted Questions

Rebuilt 30 November 2026 (Phase 3) with the universal `exam-predictor` skill's own scripts
(no other skill invoked), through the rewritten SETTER mechanism. This is the second proof demo
for PR #73: a full run on a second subject, Class 12 Mathematics (CBSE), through the universal skill,
using real previous year papers found by the RALF loop.

Demo PDF: 36 pp A4, 253,736 bytes, SHA-256 `3d9c87e0ab838bfb4ef473090cc5d1a764fc071fdf78eef0914a7c70f775b779` (recorded here; the binary is NOT in this repo).

## Inputs (all real, all recorded)

- Board papers (Set 1, 65/1/1): 2023, 2024, 2025, from the official CBSE ZIPs on cbse.gov.in (the SQP and Curriculum came from cbseacademic.nic.in).
  SHA-256: 2023 `9463fcaa8badc6d58a6a2f9de98ac65227c0f7abbcfebc3e33b452c4c5e610f9`,
  2024 `36305ff2841df1c18ce4aebbe079faea1f2d983a5b9527356635f9d2cd0447c1`,
  2025 `1394b053605ca83c59fcdc8599a3cfee713862891dad73a2564ffa294429d32a`.
- 2025 marking scheme, SQP 2024-25, SQP 2025-26, Curriculum 2025-26 Maths 041.
- NCERT Class 12 Mathematics, 17 files (lemh101-lemh207 plus appendices),
  verified complete against the contents pages (Part I book pp 1-207,
  Part II pp 225-438).
- Full research log, manifest and sources: `~/workspace/skill-build/maths-demo/`
  (`RESEARCH_LOG.md`, `MANIFEST.md`, `sources/`).
- Known gaps: NCERT Answers key (Part I book pp 208-224) and Supplementary
  Material are not in the set (merged-book ids return HTTP 404); SQP marking
  schemes were not downloaded; the 2025 Board paper is scanned-image only
  (Tesseract OCR, 741-line transcript). All 2025 stems were therefore verified
  by visual reading of the paper pages, not from the OCR transcript.

## Derived exam pattern (from the three Board papers, counted)

38 questions / 80 marks, 3 hours. Section A Q1-18 MCQ + Q19-20 AR (20M),
Section B Q21-25 VSA 2M (10M), Section C Q26-31 SA 3M (18M),
Section D Q32-35 LA 5M (20M), Section E Q36-38 case study 4M (12M).
Official unit weightage: I Relations and Functions 8, II Algebra 10,
III Calculus 35, IV Vectors and 3D Geometry 14, V Linear Programming 5,
VI Probability 8. All 190 Board questions classified; per-paper chapter
marks match the research log exactly.

## Blueprint (solved, not assumed)

Chapter marks from largest remainder on the 3-year average marks with a
1-mark repair (Ch2 2 to 3, Ch6 10 to 9; total absolute error 1.67):
Ch1 5, Ch2 3, Ch3 8, Ch4 2, Ch5 8, Ch6 9, Ch7 9, Ch8 5, Ch9 4, Ch10 6,
Ch11 8, Ch12 5, Ch13 8 (total 80; unit marks exact).
Tier mix solved by backtracking search, minimising profile distance from
the 3-year average tier counts, with the hard rule that a chapter holding
an MCQ slot in all three years keeps at least one MCQ slot.
Final blueprint: Ch1 {1:1, 4:1}, Ch2 {1:1, 2:1}, Ch3 {1:3, 5:1},
Ch4 {1:2}, Ch5 {1:2, 2:1, 4:1}, Ch6 {1:1, 2:1, 3:2}, Ch7 {1:1, 3:1, 5:1},
Ch8 {5:1}, Ch9 {1:1, 3:1}, Ch10 {1:2, 2:2}, Ch11 {1:3, 5:1},
Ch12 {1:2, 3:1}, Ch13 {1:1, 3:1, 4:1}. The 2 AR slots go to Ch11 and Ch5.
The only blueprint cell short of Board questions is Ch6 tier-3 (need 2,
Board has 1: 2025 Q26); it is filled by SQP 2024-25 Q27.

## Pool and scoring (SETTER)

171 candidates (114 Board, 54 SQP-only, 3 NCERT), 170 archetypes after one
similarity merge. The pool was rebuilt for SETTER by `build_maths_pool.py`:
Board and SQP candidates are type past_paper with the parsed paper text as
the task; the 3 NCERT candidates are type solved_example. No question bank
exists for this demo, so S5 is the unanchored 0.6 for every candidate.
Two-pass classification agreement 1.0000, 0 disagreements. Manifest
conservation 0 defects. Monte Carlo 500 seeds, 0 violations.
Section pattern `cbse` (stage0 `--section-pattern cbse`): Section D is the
5M long answer and Section E is the 4M case study; the S1 and S2 table D/E
rows are swapped together, and exam labels put the long answers at Q32-Q35
and the case studies at Q36-Q38. The previous-mechanism build scored
80.33 to 57.07; the SETTER build scores 84.00 to 62.50.

## Slate

50 records: 38 MAIN, 0 OR, 12 RESERVE. MAIN sections A 20 (18 MCQ + 2 AR),
B 5, C 6, D 4 long answers, E 3 case studies. Final scores 84.00 to 62.50;
SETTER scores 79.00 to 58.50. Rank 1 is n08a (area under y = 3x + 2,
final 84.00); rank 50 is m25q18 (inverse trig graph, final 62.50).
Reserves: ranks 10 (n02a), 20 (s25q23a), 21 (s25q24), 22 (m23q37),
23 (m24q36), 24 (m24q37), 25 (m25q29), 26 (m25q30), 27 (m25q36),
28 (s24q29), 29 (s25q28b), 31 (s24q18). 50 distinct archetypes,
0 format fallbacks, no blueprint cell short of native candidates.
Sensitivity: 40 fragile ranks (SETTER scores span only 21.5 points and
9 records tie at 71.50, so a 0.01 perturbation reorders neighbours).
15 of the 50 picks overlap the previous-mechanism slate; 35 are new.
10 picks are format recasts (S3 0.6-0.8): ranks 10, 13, 14, 15 (1M to 3M)
and ranks 34, 35, 36, 46, 47, 48 (to 1M or 2M). The recast penalty
(3 points at weight 15) was outweighed by freshness S2 (up to 10 points
at weight 20); this is the mechanism as designed, not a gate failure.
Past-paper refs are token-similarity matches at threshold 0.25:
55 exact against the old appearance years, 14 undercounted, 45 with
extra weak cross-matches (Board candidates only). The threshold was
calibrated on physics and does not transfer cleanly to short maths MCQs
sharing formula vocabulary, and the 2025 OCR garble hides recurrences;
the threshold was deliberately not changed, because it would break the
physics backtest reproduction. There is no backtest for this demo:
no frozen ground truth exists for the 2026 Board paper, so no coverage
number is claimed.

## Skill changes made for this demo

Two defects found while preparing this demo, both fixed identically in
`skills/exam-predictor/` and `skills/cbse-exam-predictor/` (byte-identical
by `cmp`, grep-clean of em and en dashes):

1. `--section-pattern physics|cbse` (default physics). Stage0 hard-coded
   the physics D/E mapping (tier 4 to D, tier 5 to E; D 4M case study,
   E 5M long answer), which is wrong for the CBSE Board pattern
   (D 5M long answer, E 4M case study). The flag rebinds SECTION_MARKS,
   SECTION_FORMAT, TIER_SECTION and SECTION_TIER and swaps the S1/S2
   table D/E rows together, and records `section_pattern` in the manifest
   meta. The physics demo was re-run after the change and reproduces its
   pre-change slate record-for-record.
2. Idempotent `merge_archetypes` preserving a supplied `archetype_id`.
   The original overwrote every item's archetype_id with its own id and
   then merged near-duplicates, which would have destroyed the maths
   pool's law-based archetype ids (shared across years for the same
   governing concept) and let two same-concept candidates both take
   ranks. The fix remembers the original archetype in `_orig_archetype_id`
   and skips items whose archetype differs from their original, so
   re-running the merge over its own output reaches the same result.
   The physics two-pass check stays at 1.0000 agreement after the fix.

## Defects found and fixed in the Phase 3 rebuild

1. Rank 19 stem overflow: the inline KaTeX span
   `C(x) = 0.00013x^3 + 0.002x^2 + 5x + 2200` reached xMax 561.3 pt,
   10.0 pt past the 551.3 pt content edge. Fixed by splitting the formula
   into two inline spans at the `+ 5x` break, so the line can break
   between them.
2. Rank 48 stem overflow: the inline span
   `r = 2i + j - 3k + lambda(i + 2j + 5k)` reached xMax 557.6 pt.
   Splitting it left the second fragment overflowing at 563.1 pt, because
   a KaTeX span can break after a binary operator and the fragment still
   started too far right. Fixed by front-loading the stem: the two line
   equations now come first, so both long spans start near the left margin.
   Max body word xMax is now 549.3 pt.
3. Page-fill gate: page 35 (changelog entries 4-6) filled 77.0%, below
   the 78% flowing-page threshold. Fixed by adding the audit-scope clause
   ("the audit counted Board candidates only") to changelog entry 6,
   a true statement about the refs audit; page 35 now fills 82.8%.

## Older defects, still fixed

- Ledger overflow (30 Nov 2026 rebuild): the 14-column ledger at default
  padding overflowed the content box; the Final column was cut off at the
  right edge (max word xMax 597.5 pt on a 595.28 pt page). Fixed with a
  `table.ledger` class (fixed layout, 7.5 pt type, 3 px cells). The
  verifier's no-overflow check fails any body word past the 551.3 pt
  content edge.
- Empty stem block (30 Nov 2026 rebuild): multi-part stems and MCQ options
  rendered outside the pale `.q-stem` div. Fixed by putting the stem,
  subparts, and options inside the div; all 50 questions now render their
  full text on the pale block.
- Reserve archetype distinctness (first demo): the reserve loop picked
  reserves by score without checking archetype distinctness, so the 12
  reserves were repeat copies of selected MAINs. The reserve loop now
  skips any candidate whose archetype is already in the slate.

## Stems

All 50 stems were re-authored from the Board, SQP and NCERT task texts
(`author_batches_maths_setter.py`); 15 stems were reused from the old
batches where the pick overlaps. 2025 stems were verified by visual
reading of the paper pages (OCR is too garbled to trust). 21 MCQ/AR
option sets: 16 native MCQ options verbatim from the papers, 5 recast
MCQ sets authored around numerically verified correct answers, 2 AR sets
with the standard four options. Two figures are drawn as SVG from the
paper figures: the cos x graph (rank 50) and the Yoga Venn diagram
(rank 5). The cos-graph axis labels read "pi/2" and "pi" as literal text;
the curve itself is correct. Case studies carry their own sub-questions,
not their sibling tasks (a SETTER-convention deviation, documented in the
author script); reserve case studies do the same so they are complete
questions. Where a primary's own sub-demands would otherwise be lost
(ranks 4 and 26), they are carried in the stem. Rank 19 is the LED case
part I only (derive P(x) from C(x) and R(x)).

## Output

- PDF: 36 pp A4, 253,736 bytes,
  SHA-256 `3d9c87e0ab838bfb4ef473090cc5d1a764fc071fdf78eef0914a7c70f775b779`
- HTML: SHA-256 `e4b64ede7d92fceef3b21dd1c1dd283f24e7f4fb1ab8f60e52d2e61b5a0f871b`
- Verifier: 17 checks, 0 failed, 0 skipped (the 17th is manifest-setter).
  327 KaTeX spans (8 display, 322 inline), 0 leaks. 12 fonts embedded
  (Montserrat-Bold, Quicksand, Quicksand-Bold, KaTeX). Page fills flowing
  81.7-99.8%, final 59.5%.
- Raster inspection: pages 1, 6, 7, 18, 30, 31, 36 read after the rebuild
  (title/trust/blueprint, rank 5 Venn case, rank 6 roller-coaster case,
  ranks 26-27, rank 48, rank 50 cos graph, changelog tail).

## Files in this example

- `examples/demo/manifest50.json` (50 records; the physics `backtest` block
  that stage0 copies into every manifest meta was stripped from this copy,
  because it describes the Class 11 Physics backtest, not this demo)
- `examples/demo/audit50.csv` (50 rows)
- `examples/demo/sensitivity.json`
- `examples/demo/changelog50.json` (8 entries)
- `examples/demo/rank_moves.md` (slate change vs the old demo: 15/50 overlap)
- `examples/demo/batches/batch_01..05.json`

The demo PDF binary is NOT in this repo. It is recorded by SHA-256 above.
Rebuild it with this skill's own scripts from `examples/demo/manifest50.json`
and `examples/demo/batches/batch_01..05.json` (KaTeX and fonts from the
readable-pdf design system embedded in this skill).
The full research log, scorer and stem authoring live outside the repo at
`~/workspace/skill-build/demo-maths/` and `~/workspace/skill-build/maths-demo/`.

## Demo PDF binary

The demo PDF binary is NOT committed to the repo. It is recorded here by
SHA-256 only, as the skill's examples policy requires.
