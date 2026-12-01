---
name: cbse-exam-predictor
description: Predict ranked CBSE Class 11 and 12 exam questions from previous year papers, NCERT textbooks, and the blueprint using the SETTER scoring mechanism (NCERT-first signals, freshness, and bank anchors), and compile a readable questions-only PDF.
---

# CBSE Exam Predictor

Predict CBSE Class 11 and 12 exam questions by pure calculation. Give this skill previous year question papers (at least 3 years), the NCERT textbook, and the blueprint when one exists. It ranks at least 50 questions by calculated precedence and compiles a readable, questions-only PDF. It works for any CBSE Class 11 or 12 subject with an NCERT textbook, from the same code; the subject enters through the inputs, never through a hard-coded subject.

Read `references/cbse-exam-predictor.md` before running a prediction. It holds the full mechanism system, the classification taxonomy, the NCERT lineage rules, and the output contract.

## When to use

Use `$cbse-exam-predictor` when the user wants a ranked prediction of what will come in a CBSE Class 11 or 12 exam, with every rank backed by counted evidence and a point breakdown. Do not use it for tutoring, for writing answers, for non-CBSE exams, or for any exam that has no written question papers. For non-CBSE exams, use `$exam-predictor` instead.

## Inputs (all required unless marked optional)

1. Previous year papers: at least 3 years, required. Halt and report the exact missing years when fewer than 3 are provided. More years improve the freshness and rotation signals.
2. The NCERT textbook: required, rationalised edition matching the exam year. When provided, verify it page by page against its contents page before use. When not provided, run BOOK RECOVERY below and do not proceed on fragments.
3. The blueprint: optional but strongly preferred. When provided, it is ground truth for slot counts, mark tiers, sections, and formats. When not provided, first try the official CBSE sources in INPUT RECOVERY below; only then fall back to the CBSE default pattern (sections A to E, mark tiers 1 to 5, Section A as MCQs plus Assertion-Reason, case studies in the case-study section, long answers in the final section) and mark every derived cell as derived, not official.
4. A short prompt naming the exam, subject, class, and year. That is the whole trigger.

## Input recovery (RALF loop)

When an input is not provided, retrieve it from the official CBSE source before any other source, in this order. Record every URL used and hash every file (SHA-256) in the manifest.

1. Board previous year papers: the official ZIPs at `https://www.cbse.gov.in/cbsenew/question-paper/<YYYY>/<CLASS>/<SUBJECT>.zip` (for example `2025/XII/MATHEMATICS.zip`). Marking schemes at `https://www.cbse.gov.in/cbsenew/Marking-Scheme/<YYYY>/<CLASS>/<SUBJECT>.zip`.
2. Sample Question Papers and the Curriculum (the official blueprint): `https://cbseacademic.nic.in/web_material/SQP/ClassXII_2025_26/Maths-SQP.pdf` and `https://cbseacademic.nic.in/web_material/CurriculumMain26/SrSec/Maths_SrSec_2025-26.pdf` (same pattern for other subjects and years; the year parts change with the cycle).
3. NCERT textbooks: `https://ncert.nic.in/textbook/pdf/<code>.pdf` (for example `lemh101.pdf`). The textbook portal page is JavaScript-driven and lists no chapter links, so locate the chapter URLs from the index and download each file from ncert.nic.in itself, verifying by content. If HTTPS returns an empty reply, plain HTTP to the same host is acceptable: same files, verified by content.
4. A school or regional internal blueprint (for example a Kendriya Vidyalaya half-yearly blueprint) is NOT published on any public site. Never claim to have fetched one. Ask the user for the file; the skill cannot proceed on a school-internal exam without it. In the Class 11 Physics demo the blueprint came from the user (`11_BP_HY_Physics_2026-27.pdf`), not from any site.

Verify every retrieved file against the publisher's stated page count, the contents page, and the edition year. If no complete verified copy exists after three widening rounds, STOP and report exactly what was found, what is missing, and what the user must provide. Never proceed on a partial book. Never invent a chapter from summaries.

## Pipeline

Run the pipeline in order. Every number in the PDF comes from the manifest. Nothing is hand-typed. Never hand-edit a score, a stem, or a point.

1. `scripts/stage0_ingest_and_score.py`: ingest and hash every input (SHA-256 logged), repair extraction corruption, build the candidate pool from the NCERT inventory plus the previous year papers, classify every candidate twice, compute all seven SETTER signal values plus the N1 cluster-richness tie-breaker in Python, select the slate, and write the manifest JSON and the candidate audit CSV. It takes `--section-pattern physics|cbse` (default physics): the cbse pattern makes Section D the 5M long-answer section and Section E the 4M case-study section, swapping the S1 and S2 table D and E rows; use it for CBSE Board papers.
2. Author the ranked questions in stateful batches of 10 (ranks 1 to 10, 11 to 20, and so on), each batch a JSON file with complete stems, sub-parts, stacked options, provenance, and point breakdowns. Never template or abbreviate a stem.
3. `scripts/build_predictor_pdf.py`: build the PDF deterministically from the manifest and batches. The fonts directory must sit next to the output HTML as `fonts/`; the build fails loudly when a font is not resolvable and never falls back to system fonts. Local KaTeX only, with throwOnError. A failed formula stops the build.
4. `scripts/verify_predictor.py`: run every gate. Refuse to conclude until all gates print PASS with 0 defects.

## Scoring (summary; the formulas live in references)

SETTER core, weights sum to exactly 100.00: S1 NCERT source 30.00, S2 freshness 20.00, S3 format fit 15.00, S4 setter rotation 5.00, S5 bank anchor 10.00, S6 fact kind 10.00, S7 task completeness 10.00. Score equals the sum of rounded signal points, never the rounded unrounded total. Signal 6 applies only to 1-mark slots; for other slots its weight moves to signal 1. SETTER v2 adds one frozen tie-breaker on top of the base score: N1 cluster richness, weight 2.00, equal to 2.00 times min(cluster size, 8) / 8 for the candidate's (chapter, subtopic) cluster. The final score is the SETTER score (base plus N1) capped at 100.00. Minimum 50 ranked questions: blueprint slots first, then RESERVE ranks to reach 50, labelled RESERVE and never presented as exam slots.

Backtest (1 Dec 2026, SETTER v2, actual CBSE Class 11 Physics Half-Yearly paper, frozen ground truth): global coverage 12/41 = 29.3% (primaries plus siblings; primaries only 11/41 = 26.8%), per-(chapter, section) coverage 6/41 = 14.6% on the 624-item pool and 4/41 = 9.8% on the widened 698-item pool, marks 26/97, ceiling 32/41 = 78.0% (624-item pool) and 39/41 = 95.1% (widened pool, extended truth). Target 75% (31/41) not reached. The backtest number is an upper bound, not a guarantee for a future paper, because the signals and weights were selected using this paper; a future paper set by a different teacher, or the same teacher with a different emphasis, will score lower.

## Classification (the most important part)

Every candidate carries all 11 taxonomy fields from the references file: chapter, chapter title, source, fact kind, format fit, task type, archetype id, paper refs, completeness, inventory ref, and NCERT section key. No field may be blank. The source and ref fields use NCERT categories only: Solved Example number, Exercise number, Derivation section, text fact, and Figure number. Where a source does not exist for a question, say so and do not invent one. Classify every selected question twice, independently, in two separate passes. Where the passes disagree, re-open the source and decide with a written reason. Report the agreement rate and every disagreement. A disagreement that cannot be resolved by a source is a STOP defect.

## Output

A questions-only PDF: zero answers, zero solutions, zero answer keys, zero solution hints. Header banner, Section 1 blueprint and mechanisms, Section 2 ranked ledger, Section 3 ranked questions with point breakdowns, Section 4 reconstruction map, Section 5 methodology appendix, Section 6 changelog, and a plain-language trust page on page 2 ending with the honest line last. The honest verification statement appears verbatim: "This is a precedence prediction, not a guarantee. What was verified to 100% is: 100% of blueprint slots covered, 100% of scores recomputed and conserved, 100% of stems checked against sources, 100% of classifications double-checked. No method can guarantee that all 50 stems will appear verbatim on the private exam paper." Never write "100% will come" or any verbatim-guarantee claim.

## Design lock

Quicksand body and Montserrat headings, four separate @font-face rules, local woff2 files only, primary #114B5F, accent #2C5E8A. Stems bold Quicksand 700 #0F2B3D on #E6F2F5. Scoring muted 8.5pt #6B7280. Bionic lead-ins, first 3 letters only, never inside maths, counted. Highlighter, 4 kinds only, density cap 1 per about 150 words. Page fill: flowing pages at least 78%, final page at least 25%, A4.

## Stop conditions

Halt and report, do not guess: fewer than 3 previous year papers; the book cannot be verified complete after three RALF rounds; the blueprint re-extraction contradicts the official matrix; the local KaTeX copy is unavailable; a gate cannot pass after three genuine fix attempts; the rerun changes the slate and the reason cannot be traced to a specific signal value.

## Verification

Run `node scripts/test_predictor.cjs` (verifier self-test plus kernel smoke test). A clean rerun of the pipeline from the saved scripts must reproduce the manifest exactly. Record the rerun command and result in the audit report.
