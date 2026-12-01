---
name: exam-predictor
description: Predict ranked exam questions from previous year papers, the textbook, and the blueprint using the SETTER scoring mechanism (NCERT-first signals, freshness, and bank anchors), and compile a readable questions-only PDF.
---

# Exam Predictor

Predict exam questions by pure calculation. Give this skill previous year question papers (at least 3 years), the textbook, and the blueprint when one exists. It ranks at least 50 questions by calculated precedence and compiles a readable, questions-only PDF. It works for any subject, any board, and any exam that uses written question papers.

Read `references/exam-predictor.md` before running a prediction. It holds the full mechanism system, the classification taxonomy, and the output contract.

## When to use

Use `$exam-predictor` when the user wants a ranked prediction of what will come in an exam, with every rank backed by counted evidence and a point breakdown. Do not use it for tutoring, for writing answers, or for any exam that has no written question papers.

## Inputs (all required unless marked optional)

1. Previous year question papers: at least 3 years, required. Halt and report the exact missing years when fewer than 3 are provided. More years improve the freshness and rotation signals.
2. The textbook: required. When provided, verify it page by page against its contents page before use. When not provided, run BOOK RECOVERY below and do not proceed on fragments.
3. The blueprint or exam pattern: optional but strongly preferred. When provided, it is ground truth for slot counts, mark tiers, sections, and formats. When not provided, first try the official sources in INPUT RECOVERY below; only then derive the pattern from the previous year papers and print the derivation with counts.
4. A short prompt naming the exam, subject, class, and year. That is the whole trigger.

## Input recovery (RALF loop)

When an input is not provided, retrieve it from the official source before any other source, in this order. Record every URL used and hash every file (SHA-256) in the manifest.

1. Previous year papers and the official blueprint: the board's own site first. For CBSE, Board papers are the official ZIPs at `https://www.cbse.gov.in/cbsenew/question-paper/<YYYY>/<CLASS>/<SUBJECT>.zip`, marking schemes at `https://www.cbse.gov.in/cbsenew/Marking-Scheme/<YYYY>/<CLASS>/<SUBJECT>.zip`, Sample Question Papers at `https://cbseacademic.nic.in/web_material/SQP/ClassXII_2025_26/Maths-SQP.pdf` (same pattern for other classes, subjects, and years), and the Curriculum (the official blueprint) at `https://cbseacademic.nic.in/web_material/CurriculumMain26/SrSec/Maths_SrSec_2025-26.pdf` (same pattern, year parts change with the cycle). For any other board, use that board's official question-paper and curriculum pages.
2. The textbook: publisher site first, then the board or official textbook site, then established archives. For NCERT books, the files live at `https://ncert.nic.in/textbook/pdf/<code>.pdf` (for example `lemh101.pdf`); the textbook portal page itself is JavaScript-driven and lists no chapter links, so locate the chapter URLs from the index and download each file from ncert.nic.in itself, verifying by content. If HTTPS returns an empty reply, plain HTTP to the same host is acceptable: same files, verified by content.
3. A school or regional internal blueprint (for example a Kendriya Vidyalaya half-yearly blueprint) is NOT published on any public site. Never claim to have fetched one. Ask the user for the file; the skill cannot proceed on a school-internal exam without it. In the Class 11 Physics demo the blueprint came from the user (`11_BP_HY_Physics_2026-27.pdf`), not from any site.

Verify every retrieved file against the publisher's stated page count, the contents page, and the edition year. If no complete verified copy exists after three widening rounds, STOP and report exactly what was found, what is missing, and what the user must provide. Never proceed on a partial book. Never invent a chapter from summaries.

## Pipeline

Run the pipeline in order. Every number in the PDF comes from the manifest. Nothing is hand-typed. Never hand-edit a score, a stem, or a point.

1. `scripts/stage0_ingest_and_score.py`: ingest and hash every input (SHA-256 logged), repair extraction corruption, build the candidate pool from the textbook inventory plus the previous year papers, classify every candidate twice, compute all seven SETTER signal values plus the N1 cluster-richness tie-breaker in Python, select the slate, and write the manifest JSON and the candidate audit CSV. It takes `--section-pattern physics|cbse` (default physics): the cbse pattern makes Section D the 5M long-answer section and Section E the 4M case-study section, swapping the S1 and S2 table D and E rows; use it for CBSE Board papers.
2. Author the ranked questions in stateful batches of 10 (ranks 1 to 10, 11 to 20, and so on), each batch a JSON file with complete stems, sub-parts, stacked options, provenance, and point breakdowns. Never template or abbreviate a stem.
3. `scripts/build_predictor_pdf.py`: build the PDF deterministically from the manifest and batches. The fonts directory must sit next to the output HTML as `fonts/`; the build fails loudly when a font is not resolvable and never falls back to system fonts. Local KaTeX only, with throwOnError. A failed formula stops the build.
4. `scripts/verify_predictor.py`: run every gate. Refuse to conclude until all gates print PASS with 0 defects.

## Scoring (summary; the formulas live in references)

SETTER core, weights sum to exactly 100.00: S1 NCERT source 30.00, S2 freshness 20.00, S3 format fit 15.00, S4 setter rotation 5.00, S5 bank anchor 10.00, S6 fact kind 10.00, S7 task completeness 10.00. Score equals the sum of rounded signal points, never the rounded unrounded total. Signal 6 applies only to 1-mark slots; for other slots its weight moves to signal 1. SETTER v2 adds one frozen tie-breaker on top of the base score: N1 cluster richness, weight 2.00, equal to 2.00 times min(cluster size, 8) / 8 for the candidate's (chapter, subtopic) cluster. The final score is the SETTER score (base plus N1) capped at 100.00. Minimum 50 ranked questions: blueprint slots first, then RESERVE ranks to reach 50, labelled RESERVE and never presented as exam slots.

Backtest (1 Dec 2026, SETTER v2, actual CBSE Class 11 Physics Half-Yearly paper, frozen ground truth): global coverage 12/41 = 29.3% (primaries plus siblings; primaries only 11/41 = 26.8%), per-(chapter, section) coverage 6/41 = 14.6% on the 624-item pool and 4/41 = 9.8% on the widened 698-item pool, marks 26/97, ceiling 32/41 = 78.0% (624-item pool) and 39/41 = 95.1% (widened pool, extended truth). Target 75% (31/41) not reached. The backtest number is an upper bound, not a guarantee for a future paper, because the signals and weights were selected using this paper; a future paper set by a different teacher, or the same teacher with a different emphasis, will score lower.

## Classification (the most important part)

Every candidate carries all 11 taxonomy fields from the references file: chapter, chapter title, source, fact kind, format fit, task type, archetype id, paper refs, completeness, inventory ref, and NCERT section key. No field may be blank. Classify every selected question twice, independently, in two separate passes. Where the passes disagree, re-open the source and decide with a written reason. Report the agreement rate and every disagreement. A disagreement that cannot be resolved by a source is a STOP defect.

## Output

A questions-only PDF: zero answers, zero solutions, zero answer keys, zero solution hints. Header banner, Section 1 blueprint and mechanisms, Section 2 ranked ledger, Section 3 ranked questions with point breakdowns, Section 4 reconstruction map, Section 5 methodology appendix, Section 6 changelog, and a plain-language trust page on page 2 ending with the honest line last. The honest verification statement appears verbatim: "This is a precedence prediction, not a guarantee. What was verified to 100% is: 100% of blueprint slots covered, 100% of scores recomputed and conserved, 100% of stems checked against sources, 100% of classifications double-checked. No method can guarantee that all 50 stems will appear verbatim on the private exam paper." Never write "100% will come" or any verbatim-guarantee claim.

## Design lock

Quicksand body and Montserrat headings, four separate @font-face rules, local woff2 files only, primary #114B5F, accent #2C5E8A. Stems bold Quicksand 700 #0F2B3D on #E6F2F5. Scoring muted 8.5pt #6B7280. Bionic lead-ins, first 3 letters only, never inside maths, counted. Highlighter, 4 kinds only, density cap 1 per about 150 words. Page fill: flowing pages at least 78%, final page at least 25%, A4.

## Stop conditions

Halt and report, do not guess: fewer than 3 previous year papers; the book cannot be verified complete after three RALF rounds; the blueprint re-extraction contradicts the official matrix; the local KaTeX copy is unavailable; a gate cannot pass after three genuine fix attempts; the rerun changes the slate and the reason cannot be traced to a specific signal value.

## Verification

Run `node scripts/test_predictor.cjs` (verifier self-test plus kernel smoke test). A clean rerun of the pipeline from the saved scripts must reproduce the manifest exactly. Record the rerun command and result in the audit report.
