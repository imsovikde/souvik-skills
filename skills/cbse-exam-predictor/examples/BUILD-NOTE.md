# Demo 1 Build Note: CBSE Class 11 Physics, 50 ranked questions

## Notice: SETTER v2 rebuild (second improvement round, 1 Dec 2026)

This demo was rebuilt through the SETTER v2 skill (7 base signals S1-S7
plus the frozen N1 cluster-richness tie-breaker at 2.00; the 5.00
diversity bonus is dropped, D and O frozen at 0.00). Every score, rank,
gate result, and backtest number below is the SETTER v2 build's record.
The SETTER v1 numbers (36 pages, 228,745 bytes, SHA
f19262f178d50c4a2570ba88b053d498c64a600f3089768410c2fef734dedc95) are
superseded; they remain in git history. The previous-mechanism numbers
(46 pages, 271,862 bytes, SHA
863a6335892c170fb11bdc637ef8cfa405219306ca5015f61ecb18c53c5f9849) are
likewise superseded.

## Deliverable

- `CBSE_Class_11_Physics_HY2026_Precedence_50Q_Questions.pdf` (user-facing copy; the demo PDF binary is NOT in this repo, it is recorded here by SHA-256 only)
- 35 pages, A4, 230,117 bytes (rebuilt 1 December 2026 under SETTER v2; was 36 pages under SETTER v1)
- PDF SHA-256: `946912e06d758c82b335f31af894a2675eca0db1924ff017849e8828e7c9551e`
- HTML SHA-256: `b126fe8bcb2e47fa37f84a99edf8d3f4ae3b111d1ad78916825bd91b14df9e7a`
- Built with the cbse-exam-predictor skill's own scripts (stage0_ingest_and_score.py, build_predictor_pdf.py, verify_predictor.py) on 1 December 2026.
- The v3 41-question PDF is NOT overwritten. This is a new 50-rank paper.

## Inputs

- Candidate pool: `~/workspace/skill-build/new-mechanism/pool.json` (624 candidates, 7 archetypes merged)
- Blueprint: `~/workspace/skill-build/demo-physics/blueprint_setter.json`, extracted from the blueprint PDF `~/workspace/cbse-physics-hy2026-tab10/sources/11_BP_HY_Physics_2026-27.pdf` (33 base + 8 OR = 41 slots, 97 printed marks)
- Past papers: Paper 1, Paper 2, Paper 3 Corrected texts from `~/workspace/cbse-physics-hy2026-tab10/extracted/` (98 questions)
- Question bank: KV Gole Market bank text (216 questions, SHA-256 `fef90d326227bf9320b3975b3546f1e1fecb5b7680eba4fff6c040f77826f558`; 178 pool items anchored)
- Frozen ground truth: `~/workspace/skill-build/new-mechanism/backtest_match.json` (do not edit)
- NCERT Class 11 Physics book in `~/workspace/ncert-physics-11/`
- Section pattern: physics (Section D = 4M case study, Section E = 5M long answer), recorded as `section_pattern: physics` in the manifest meta

## Method: SETTER v2

- Weights: S1 30, S2 20, S3 15, S4 5, S5 10, S6 10, S7 10 (sum 100). S6 applies only to 1M slots; its weight moves to S1 otherwise. N1 cluster richness 2.00: 2.00 x min(items sharing (chapter, subtopic), 8) / 8, NCERT items only. Frozen diversity D = 0.00 and OR-complement O = 0.00; the v1 diversity bonus is gone. Final score = min(100.00, setter_score); the SETTER score itself is uncapped (base max 100 + N1 max 2).
- Stage0 `select` is a constrained optimisation (one primary per blueprint cell, no archetype twice, OR archetype differs from its MAIN twin, format-eligible unless none exists, chapter marks equal the blueprint): deterministic greedy in order E, D, C, B, A, chapter ascending, MAIN before OR, marginal-gain pick, then a swap local search to a local optimum. Siblings by topical token-Jaccard similarity (same chapter, different archetype); reserves to 50 with distinct archetypes.
- Paper years are NOT recorded for Papers 1-3, so paper sequence 1, 2, 3 is used as the recency order. This choice is stated in the manifest meta and in the PDF methodology appendix.
- Batches authored from the slate inventory plus sibling tasks, lightly reworded to question form. 12 MCQ option sets (correct option = inventoried NCERT fact), 4 Assertion-Reason questions with the standard four options, 4 schematic SVG figures (ranks 38, 39, 45, 50). 25 records have 0 siblings and render as single-part questions. Known artefact: some sibling subparts restate their primary. The parallelogram-law figure (rank 39) has its viewBox cropped to the diagram content (see defect 11 below); the diagram itself is unchanged in size.

## Results

- Final score range 100.00 to 90.00; SETTER score range 90.00 to 101.75. 6 records score over 100.00 (5 primaries and the top reserve) and are capped to a final of 100.00.
- The 41 primaries are identical to the frozen v2 slate (same candidates, cells, siblings; 0 diffs). Role label differs only in name ("OR" vs "OR_TWIN").
- 36 of the 50 v1 candidates carried over; 14 new candidates enter and 14 leave. Ranks 6 and 7 are near-duplicate MCQs on the conservation of momentum (N4-TEXT-019 ch 4 ref 4.7; N6-TEXT-006 ch 6 ref 6.4) - a slate property, not an authoring choice.
- Backtest against the frozen ground truth (same match rule: same physics task, wording may differ; same topic alone is not a match):
  - Global, primaries + siblings: 12/41 = 29.3%, marks 26/97
  - Global, primaries only: 11/41 = 26.8%, marks 23/97
  - Per (chapter, section): 6/41 = 14.6%, marks 11/97
  - Same-role coverage: 6
  - Hit slots (global): Q04, Q10, Q14, Q16, Q17-OR, Q18, Q20, Q20-OR, Q22-OR, Q23, Q25, Q32
  - Hit slots (per-section): Q04, Q14, Q16, Q18, Q22-OR, Q23
  - Target 75% (31/41) not reached; ceiling 32/41 = 78.0% (39/41 = 95.1% on the widened pool with the extended truth). Calibration: the backtest number is an UPPER BOUND, not a guarantee, because the design was informed by this paper; a future paper set by a different teacher, or the same teacher with a different emphasis, will score lower.
- Sensitivity: 46 fragile ranks (move more than 2 positions under signal perturbation). Explained by the compressed 11.75-point SETTER range over 50 ranks.
- Monte Carlo, 500 seeds: 0 violations.

## Gates

- G1 blueprint: 33 MAIN = 70M, 8 OR = 27M, 41 slots, 97 printed marks. PASS.
- G2 weights sum 100.00. PASS.
- G3 conservation: 0 defects across all 50 records. PASS.
- G4 questions only: 0 forbidden-pattern hits in 50 stems/options/subparts. PASS.
- G5 dashes: 0 em/en dashes in HTML and PDF. PASS.
- G6 KaTeX: build log 220 segments (6 display, 214 inline), 0 errors; verifier counts 220 spans (8 display, 215 inline), 0 leaks. PASS.
- G7 fonts: 12 fonts embedded. PASS.
- G8 stems checked against sources: the v1 0.45 token-overlap fidelity check was NOT re-run on the v2 batches. What was checked in this rebuild: 36 stems are verbatim v1 carry-overs (fidelity established in the v1 build); the 14 fresh stems and 6 re-authored subparts were written from the NCERT inventory tasks and sibling tasks by the same method; the author script asserts subpart count equals sibling count, MCQ/AR questions carry 4 options, no em/en dashes, and balanced `$` delimiters. The 0.45 check remains to be re-run if the fresh stems need a fresh fidelity verdict.
- G9 classification two-pass: 1.0000, 0 disagreements. PASS.
- G10 sensitivity + Monte Carlo: 46 fragile ranks, 0 violations. PASS (diagnostic).
- V1 verifier: 17 checks, 0 failed, 0 skipped (the 17th is check_manifest_setter). PASS.
- V2 fills: flowing 84.4-99.8%, final 89.7%. PASS.
- V3 pages: 35, A4. PASS.
- V4 raster inspection: pages 1, 24, 34 read after the rebuild. Title, trust page, blueprint table, Rank #38/#39 questions with figures (parallelogram figure on the same page as its stem), changelog tail all render correctly. PASS.
- V5 honest statement present verbatim. PASS.
- V6 no demo PDF binary in the repo tree (checked at the end of the build). PASS.
- V7 no-overflow: max body word xMax 547.8 pt inside the 551.3 pt content edge. PASS.
- V8 highlights: 8 highlighted stems, 320/18559 words 1.7%; bionic 57 lead-ins. PASS.

## Defects found and fixed during earlier demos

1. Trust page defect (core build script): "The first %d questions" used n_main (33) instead of n_main + n_or (41). Fixed in both skill folders and the core copy. The rendered PDF now reads "The first 41 questions fill the exam pattern exactly: 33 main questions and 8 alternate (OR) questions. The next 9 are reserves."
2. Template path defect (core build script): DEFAULT_TEMPLATE resolved to scripts/assets/template.html, which does not exist; the template lives at <skill>/assets/template.html. Fixed by preferring the parent directory when it holds assets/. Fixed identically in both skill folders and the core copy.
3. Final-page fill 23.3% (below the 25% verifier threshold) on the first build: fixed by supplying a real 7-entry changelog (generated from the computed numbers) instead of the default single-row changelog. Final fill is now 86.4%.
4. Ledger overflow (core build script + template): the 14-column ledger at default padding overflowed the content box; the Final column was cut off at the right edge (max word xMax 582.6 pt on a 595.28 pt page). Fixed with a `table.ledger` class (fixed layout, 7.5 pt type, 3 px cells). The verifier gained a 16th check, no-overflow, which fails any body word past the 551.3 pt content edge.
5. Empty stem block (core build script): multi-part stems rendered as an empty pale `.q-stem` div with the (a), (b), (c) parts unhighlighted below it. The earlier build note called this the locked design; that was wrong, it was a builder defect. Fixed by putting the stem, subparts, and options inside the `.q-stem` div. All 50 questions now render their full text on the pale block; verified by comparing the 50 question texts (whitespace-stripped) and the 51 ledger rows against the pre-fix build: identical.
6. Thin final page: after the ledger compaction the document dropped to 46 pages and the final page held one changelog row (7.7% fill, below the 25% gate). Fixed by recording the four genuine changes of this rebuild as changelog entries (defects 4-5, the verifier check, and the retrieval ladder); final fill is now 63.6%.

## Defects found and fixed in the 30 Nov 2026 SETTER rebuild

7. Page-fill gate: page 31 at 73.5% on the first SETTER build (Rank #50 block split). Fixed by shrinking SVG_50 to 440x204. Content-side fix only; no skill-core edit.
8. Verifier no-overflow on three KaTeX spans. Fixed by rewording rank 22 option (d) into two sentences, front-loading rank 42 stem ("Given a vector..."), and shortening rank 48 subpart ("given Young's modulus..."). KaTeX source spaces do not narrow relations (verified empirically). Content-side fixes only.
9. Section-pattern gap (skill change, both skills identically): stage0 hardcoded the physics D/E mapping (D = 4M case, E = 5M LA), which is wrong for the CBSE Board pattern (D = 5M LA, E = 4M case) used by the Class 12 Mathematics demo. Added `--section-pattern physics|cbse` to stage0; the cbse pattern swaps the D/E marks, formats, tier mapping, and S1/S2 table rows together, and the D/E display format follows the pattern. The physics re-run with the patched skill reproduces the pre-change slate record-for-record (verified: records identical, backtest identical, only the manifest meta gains `section_pattern: physics`).

## Defects found and fixed in the 1 Dec 2026 SETTER v2 rebuild

10. Page-fill gate, page 24 at 75.1% (below the 78% flowing gate): the rank-39 parallelogram-law figure (560x260) did not fit the ~152 pt left on the page and was pushed to page 25. Fixed by cropping the figure's viewBox to the diagram content (70 60 390 180, box 390x180, 135 pt); the diagram renders at exactly its v1 size. Content-side fix only; no skill-core edit.
11. Page-fill gate, page 34 at 76.2% after defect 10 was fixed: the changelog entry listing all 14 new and 14 dropped candidate IDs ran to a ~240 pt table row that did not fit the space left on the page. Fixed by moving the full lists to rank_moves.md (already the entry's cited evidence) and keeping only the counts in the changelog. Content-side fix only; the document dropped from 36 to 35 pages and the final page now fills to 89.7%.

## Cosmetic notes (not defects)

- Bionic terms: 0 term matches, 57 heading lead-ins. The bionic-terms list does not match this document's wording; the verifier's bionic check passes on the heading lead-ins.

## Files in this example

- `examples/demo/manifest50.json`
- `examples/demo/audit50.csv`
- `examples/demo/sensitivity.json`
- `examples/demo/backtest.json`
- `examples/demo/rank_moves.md`
- `examples/demo/changelog50.json`
- `examples/demo/batches/batch_01..05.json`

The demo PDF binary is NOT in this repo. It is recorded by SHA-256 above.
Rebuild it with this skill's own scripts from `examples/demo/manifest50.json`
and `examples/demo/batches/batch_01..05.json` (KaTeX and fonts from the
readable-pdf design system embedded in this skill).
