# Predictor Core: Mechanism System

Shared core for the `exam-predictor` and `cbse-exam-predictor` skills.
This file is copied identically into both skill folders by design.
Deliberate duplication keeps each skill self contained: neither skill
imports the other, and neither depends on `readable-pdf` or any other
skill. The two folders must never drift apart. Any core fix must be
applied to both copies, with the same wording and the same numbers.

## 1. SETTER core

Weights sum to exactly 100.00:

W = (S1 30.0, S2 20.0, S3 15.0, S4 5.0, S5 10.0, S6 10.0, S7 10.0)

Score definition (never round the unrounded total):

setter_score = sum of round(W_m * s_m, 2) over m = 1 to 7, plus round(2.00 * s_N1, 2)
final_score = min(100.00, setter_score)

Every s_m lies in [0, 1]. Every point value pts_m = round(W_m * s_m, 2).
The SETTER score is the sum of the seven rounded base point values
plus the rounded N1 contribution. N1 is a frozen tie-breaker (weight
2.00, see below), not a bonus added after scoring: the final score is
the SETTER score capped at 100.00, so a question whose SETTER score
exceeds 100.00 still prints a final score out of 100. The SETTER
score always equals the sum of its signal points and any printed
score recomputes exactly from its parts.

### #1 NCERT source, max 30.00

How strongly the NCERT textbook anchors the item, by slot section.
The setter draws 1-mark facts from the text and long answers from
derivations and exercises, so the same source scores differently in
different sections.

Section A: text fact 1.0, figure 0.8, derivation 0.5, exercise 0.5,
solved example 0.4, past paper 0.2, bank 0.3.
Section B: derivation 1.0, exercise 1.0, text fact 0.8, solved
example 0.7, figure 0.7, past paper 0.4, bank 0.5.
Section C: derivation 1.0, exercise 1.0, text fact 0.7, solved
example 0.7, figure 0.6, past paper 0.4, bank 0.5.
Section D: exercise 1.0, text fact 0.9, figure 0.7, solved example
0.6, derivation 0.5, past paper 0.4, bank 0.5.
Section E: derivation 1.0, solved example 0.7, exercise 0.7, text
fact 0.3, figure 0.5, past paper 0.3, bank 0.4.

The D and E rows above are written for the physics section pattern
(D = 4M case study, E = 5M long answer), which is stage0's default.
Under `--section-pattern cbse` the D and E rows swap: in a CBSE Board
paper D is the 5M long-answer section and E is the 4M case-study
section, so the long-answer row (derivation 1.0) scores Section D and
the case-study row (exercise 1.0) scores Section E. The S2 table swaps
the same way; its D and E rows hold identical values, so that swap
changes nothing. The pattern used is recorded as `section_pattern` in
the manifest meta.

Worked example: a text fact in a 1-mark slot, fresh (in 0 papers),
native format, no bank anchor, complete, alone in its (chapter,
subtopic) cluster. S1 30.00, S2 20.00, S3 15.00, S4 5.00, S5 6.00,
S6 9.00, S7 10.00, N1 0.25, setter_score 95.25.

### #2 Freshness, max 20.00

How many of the past papers already carry the item, by slot section.
Sections A and B reward the never-asked: 0 papers 1.0, 1 paper 0.6,
2 papers 0.3, 3 papers 0.1. Sections C, D and E reward the item that
appeared exactly once: 0 papers 0.7, 1 paper 1.0, 2 papers 0.8,
3 papers 0.5. A setter repeats a long question once, not three times,
and never repeats a 1-mark fact verbatim.

### #3 Format fit, max 15.00

1.0 when the item natively fits the slot format, a recast value when
a setter can turn an item of one type into the slot format at a
penalty, 0.0 when the item is ineligible for that section.

Recast table. 1M MCQ: text fact 0.6, figure 0.6, derivation 0.6,
solved example 0.6, exercise 0.6, past paper 0.6. 1M Assertion-Reason:
text fact 0.6, derivation 0.5. 2M: text fact 0.6, figure 0.6,
derivation 0.6, solved example 0.6, exercise 0.6, past paper 0.6.
3M: derivation 0.8, solved example 0.8, exercise 0.8, past paper 0.8.
4M case study: solved example 0.6, exercise 0.6, figure 0.6, text
fact 0.6, derivation 0.3, past paper 0.6. 5M long answer: derivation
0.8, solved example 0.8, exercise 0.8, past paper 0.8. Any type not
listed for a format scores 0.0 there. A candidate with S3 0.0 in its
cell is never selected for that cell, except through the documented
format fallback when a chapter holds no eligible candidate at all.

### #4 Setter rotation, max 5.00

Near-flat, by how many past papers carry the item: 0 papers 1.0,
1 paper 0.9, 2 papers 0.8, 3 papers 0.7. The evidence says the setter
repeats famous items from all three papers, so recency barely
matters. This signal orders near-ties; it never dominates a slate.

### #5 Bank anchor, max 10.00

Graded by the question bank rank of the best-matching bank question:
rank 25 or better 1.0, rank 50 or better 0.9, rank 100 or better 0.8,
any lower rank 0.7, absent from the bank 0.6. A task the bank does not
carry at all scores 0.6, which is a weak anchor, not a zero: most of
a fresh paper is absent from the bank.

### #6 Fact kind, max 10.00

Applies only to 1-mark slots. The actual paper mixes definitions,
laws, constants, limiting values, discriminations, and properties, so
every fact kind scores the same 0.9. The kind is recorded in the
taxonomy for reporting, not ranked against other kinds. For non-1-mark
slots the signal 6 weight moves to signal 1, so the NCERT source
signal weighs 40.00 and fact kind weighs 0.00 there. The seven
weights still sum to exactly 100.00 for every slot.

Worked example: a derivation in a 3-mark slot, fresh (in 0 papers),
native format, no bank anchor, complete, alone in its (chapter,
subtopic) cluster. S1 40.00 (signal 6 weight moved), S2 14.00,
S3 15.00, S4 5.00, S5 6.00, S6 0.00, S7 10.00, N1 0.25,
setter_score 90.25.

### #7 Task completeness, max 10.00

Complete 1.0, needs a number 0.6, fragment 0.3. A fragment cannot
become a full exam question without invention, so it scores low even
when its source is strong.

### N1 Cluster richness, max 2.00 (frozen tie-breaker)

How many NCERT items share the candidate's (chapter, subtopic)
cluster, where subtopic is the NCERT section key (see section 3,
item 10). s_N1 = min(cluster size, 8) / 8, points = round(2.00 *
s_N1, 2). A lone item scores 0.25; a cluster of 8 or more scores
2.00. Past-paper questions are not NCERT items and do not cluster.

N1 is the only additional signal that survived ablation on the
frozen backtest. The v2 ablation tested ten candidate signals and
two objective terms against the 624-item pool and the frozen ground
truth; N1 alone improved the global coverage (11/41 to 12/41) without
hurting the cell-level number, so it entered the mechanism frozen at
weight 2.00. The dropped candidates, with their ablation reasons:
N2 neighbour density (passes alone at weights 1 and 2 but fails at 3
and 6 and destroys the N1 gain in combination; not robust), N3
conciseness (hurts at every weight tested; task length is confounded
by type), N4 early-page position (hurts at weight 6), N5 prominence
(hurts at weight 6; 0 of 49 true items carry the prominence flag),
N6 number fidelity (hurts at weight 6; true items carry numbers at
the pool base rate), N7/N8 Assertion-Reason pair structure (both hurt
at weight 6; 0 of 49 true items carry an AR-pair ref), N9 rotation
(neutral at weight 1, hurts at 2, 3, 6; Paper-3 same-cell subtopic
agreement is 1/32), N10 rotation (hurts at weight 6), D diversity
term in the objective (neutral alone on slot counts; hurts in
combination with N1; left at 0.0), O OR-complement term (neutral at
every weight tested; D6+O6 together hurt; left at 0.0). Frozen
weights: S1 30.00, S2 20.00, S3 15.00, S4 5.00, S5 10.00, S6 10.00,
S7 10.00, N1 2.00, D 0.0, O 0.0. The frozen mechanism is recorded in
the manifest meta as mechanism_version v2 with frozen_signals
[["N1", 2.0]], frozen_diversity_D 0.0, and frozen_or_complement_O 0.0.

## 2. Pool construction

The candidate pool is the NCERT inventory plus the past-paper
questions, merged by archetype. The inventory is built from the
textbook itself: every solved example, exercise, derivation, text
fact, and figure, each with its exact ref (Example number, Exercise
number, section number, Figure number) and its completeness. The
past-paper questions are parsed from the extracted paper texts, with
section and marks taken from the paper. A question bank, when
provided, is parsed the same way and supplies signal 5 only; it never
adds pool items on its own. Pool items that are near-duplicates of
each other (same chapter, same archetype, high token overlap) are
merged into one archetype before scoring, so the same question cannot
occupy two slate positions under two ids. The merge preserves a
supplied archetype_id: when the pool already carries law-based
archetype ids (shared across years for the same governing concept),
the merge keeps them instead of replacing each item's archetype with
its own id, and re-running the merge over its own output reaches the
same result (idempotent), which is what the two-pass classification
check requires.

## 3. Classification taxonomy

Every candidate and every selected question carries all 11 items
below. No item may be blank or "misc". A blank item is a defect, not a
judgement call.

1. `chapter` (syllabus chapter number) and `chapter_title` (exact book
   title).
2. `source` (solved example, exercise, derivation, text fact, figure,
   past paper, or bank, with the exact inventory ref).
3. `fact_kind` (definition, law, constant, limiting value,
   discrimination, or property; recorded for 1-mark items, noted as
   not applicable otherwise).
4. `format_fit` (the slot formats the item natively fits, plus any
   recast formats from the signal 3 table).
5. `task_type` (derive, prove, numerical, graph, case-analysis,
   recall, or explain, with the evidence quoted from the stem).
6. `archetype_id` (`{chapter}_{concept_hash8}`, sha256 of the
   canonical concept, first 8 hex chars, recomputed in Python).
7. `paper_refs` (the past-paper questions the item matches, with the
   paper number, question number, and token similarity quoted).
8. `completeness` (complete, needs_number, or fragment).
9. `ref` (the exact inventory ref: Example number, Exercise number,
   section number, or Figure number).
10. `section_key` (the NCERT section the item belongs to, which
    defines its N1 cluster: items sharing a (chapter, section key)
    form one cluster).
11. `unit` (syllabus unit number) and `unit_title` (exact book title),
    where the exam organises chapters into units.

Two-pass rule: classify every selected question twice, independently,
in two separate passes (different subagent or different script run
with the classification table hidden on the second pass). Where the two
passes disagree, log the disagreement, re-open the source, and decide
the correct class with a written reason. Report the agreement rate and
every disagreement in the audit report. A disagreement that cannot be
resolved by a source is a STOP defect.

Archetype and orthogonality checks: assert distinct archetype_id values
across the slate and zero duplicate archetypes within any unit. For
every OR pair, assert different archetype_id values and different
governing concepts. If two twins share a concept, the OR pair is
invalid even if their scores differ.

Blueprint-cell check: for every selected question, assert its (unit,
mark_tier, slot_role) matches a positive-capacity cell in the blueprint
matrix and its format matches the section. A question in a
zero-capacity cell is a HIGH defect.

Near-miss check: re-verify the classification of every non-selected
candidate within 2.00 points of a selected question in the same cell.
If a near-miss was misclassified and should have won its cell, the
slate is wrong and selection must re-run. Report the near-miss list
with scores.

## 4. Ranking and slate rules

1. Minimum 50 ranked questions: Rank #01 to Rank #50, in strict
   descending final-score order within each block (see rule 2). If the
   blueprint implies more slots than 50, rank all of them. Never rank
   fewer than 50.
2. Blueprint slots first (MAIN plus OR twins, in exam-slot order), then
   RESERVE ranks to reach 50, filled with the highest-scoring next
   candidates. Reserve ranks are printed with the label RESERVE and are
   never presented as exam slots. The PDF states, next to the first
   reserve rank, that reserve ranks are the next most likely questions
   beyond the blueprint slots.
3. Selection is a constrained optimisation, not a per-cell sort.
   Objective: maximise the sum of candidate SETTER scores over the
   slate, plus D times the number of distinct subtopics covered,
   plus O times the number of OR twins that complement their MAIN.
   Both terms are frozen at zero (D 0.0, O 0.0), so the objective is
   the plain sum of SETTER scores. Constraints: C1 one primary per
   blueprint cell (41 in the physics demo); C2 no archetype twice;
   C3 the OR twin's archetype differs from its MAIN twin; C4 the
   pick is format-eligible (S3 > 0) unless no eligible candidate
   exists in the cell, in which case the pick is flagged
   `format_fallback`; C5 chapter marks equal the blueprint. The
   solver is deterministic greedy in order E, D, C, B, A, chapter
   ascending, MAIN before OR, picking the highest marginal gain at
   each cell, with ties broken by score descending then candidate id
   ascending; then a swap local search to a local optimum. One
   primary per blueprint cell, and the OR twin for a cell is selected
   after its MAIN, from the same chapter and section, with a
   different archetype from the MAIN. No archetype is used twice
   anywhere in the slate, and no candidate is used twice, as a
   primary or as a sibling.
4. N1 tie-breaker: at selection time the candidate's SETTER score
   already includes its N1 cluster-richness points (up to 2.00), so
   a candidate from a richer (chapter, subtopic) cluster wins a
   near-tie. The N1 points are printed next to every rank, and the
   final score is min(100.00, setter_score).
5. Sibling pass: multi-part questions are filled from items topically
   closest to the primary, measured by token Jaccard similarity on
   the task text, same chapter, different archetype. A setter builds
   a multi-part question from related items, not from the
   highest-scoring unrelated ones. Parts by marks: 1M 1 part, 2M
   2 parts, 3M 3 parts, 4M 4 parts, 5M 3 parts.
6. A question leaves the slate ONLY when its repeatability count,
   classification, or blueprint cell is proved wrong by a primary
   source, or when the re-derived pipeline selects a different
   candidate for its cell. Never remove a question because it "feels"
   less likely. Never add a question by hand. A question enters the
   slate ONLY through the pipeline rerun.
7. MAIN/OR canonicalisation: within a pair, the higher-scoring twin is
   MAIN. If a swap happens, both ranks change and both appear in the
   scoring changelog.
8. Ties: no rounded tie may stand. Resolve by unrounded score, then by
   signal 1 points, then by signal 2 points, then by candidate id.
   A tie that survives all four is a defect to report, not a coin toss.
9. Per-rank confidence: each rank carries an evidence class (verified
   repeat, book core, bank anchor) and a stability flag (stable or
   fragile, from the sensitivity analysis). Fragile top-10 ranks are
   flagged in the PDF with their stability note, not hidden.

## 5. Sensitivity rules

Perturb every base signal value by plus or minus 0.01 and plus or
minus 0.02, one signal at a time, and re-run selection. Halve and
double each base signal weight and the N1 weight (1.00 and 4.00) and
re-run selection. Report every rank that moves
by more than 2 positions as FRAGILE, with its stability note printed
in the PDF next to the rank. Run a 500-seed Monte Carlo fuzz over the
kernel inputs and require 0 violations for blueprint conservation,
rank order, OR archetype separation, distinct archetypes, and points
conservation. Re-running selection (not re-sorting) is what makes the
sensitivity result meaningful: the rank scheme is blueprint slots
first, then RESERVE ranks, so a pure score re-sort would report false
moves at the slot boundary.

## 6. Input contract and stop conditions

Inputs: previous year question papers (at least 3 years, required;
halt and report the exact missing years if fewer are provided), the
textbook (required; if not provided, run input recovery, maximum three
widening rounds, then halt), the blueprint or exam pattern (optional
but strongly preferred; if provided it is ground truth; if not, this
skill first tries the official CBSE sources in the retrieval ladder
below, then falls back to the CBSE default pattern and marks every
derived cell as derived). Every input is hashed with SHA-256
and the hashes are logged in the manifest.

### Retrieval ladder (official CBSE sources first)

When an input is not provided, retrieve it from the official CBSE
source before any other source, in this order. Record every URL used
and hash every file (SHA-256) in the manifest.

1. Board previous year papers: the official ZIPs at
`https://www.cbse.gov.in/cbsenew/question-paper/<YYYY>/<CLASS>/<SUBJECT>.zip`
(for example `2025/XII/MATHEMATICS.zip`). Marking schemes at
`https://www.cbse.gov.in/cbsenew/Marking-Scheme/<YYYY>/<CLASS>/<SUBJECT>.zip`.
2. Sample Question Papers and the Curriculum (the official blueprint):
`https://cbseacademic.nic.in/web_material/SQP/ClassXII_2025_26/Maths-SQP.pdf`
and
`https://cbseacademic.nic.in/web_material/CurriculumMain26/SrSec/Maths_SrSec_2025-26.pdf`
(same pattern for other subjects and years; the year parts change with
the cycle).
3. NCERT textbooks: `https://ncert.nic.in/textbook/pdf/<code>.pdf` (for
example `lemh101.pdf`). The textbook portal page is JavaScript-driven
and lists no chapter links, so locate the chapter URLs from the index
and download each file from ncert.nic.in itself, verifying by content.
If HTTPS returns an empty reply, plain HTTP to the same host is
acceptable: same files, verified by content.
4. A school or regional internal blueprint (for example a Kendriya
Vidyalaya half-yearly blueprint) is NOT published on any public site.
Never claim to have fetched one. Ask the user for the file; the skill
cannot proceed on a school-internal exam without it. In the Class 11
Physics demo the blueprint came from the user
(`11_BP_HY_Physics_2026-27.pdf`), not from any site.

Stop conditions: fewer than 3 previous year papers; the book cannot be
verified complete after three recovery rounds; the blueprint
re-extraction contradicts the official matrix; the local KaTeX copy is
unavailable; a gate cannot pass after three genuine fix attempts; the
rerun changes the slate and the reason cannot be traced to a specific
signal value.

Forbidden, always: hand-editing a score, a stem, or a point in the PDF,
Markdown, or HTML; hand-typing a number that must come from the
manifest; adding answers, solutions, answer keys, or solution hints;
fetching fonts, KaTeX, or images from the network; writing "100% will
come" or any verbatim-guarantee claim; using em dashes or en dashes in
prose.

## 7. Output contract

The PDF follows the readable-pdf design lock: Quicksand body and
Montserrat headings, four separate @font-face rules (Montserrat 600
and 700, Quicksand 400 and 700), local woff2 files only, primary
#114B5F, accent #2C5E8A. Question stems bold Quicksand 700, dark
#0F2B3D, on pale #E6F2F5. Scoring as a muted 8.5pt grey #6B7280 strip
under each stem. Bionic lead-ins: first 3 letters of defined terms
only, never inside maths, counted and reported. Highlighter: 4 kinds
only (formula, definition, key result, caution), caution in the warm
tint, density cap 1 highlight per about 150 words. Page 2 is the trust
page "How to read this paper", ending with the honest line last. The
honest verification statement appears verbatim: "This is a precedence
prediction, not a guarantee. What was verified to 100% is: 100% of
blueprint slots covered, 100% of scores recomputed and conserved, 100%
of stems checked against sources, 100% of classifications double-checked.
No method can guarantee that all 50 stems will appear verbatim on the
private exam paper." Questions only: zero answers, zero solutions, zero
answer keys.

## 8. Duplication note

This core is copied identically into both skill folders by design.
Deliberate duplication for self-containment: each skill runs alone,
with no dependency on the other skill or on readable-pdf. The two
folders must never drift apart, and any core fix must be applied to
both. When a fix lands, rebuild both demo proofs and record the new
certification numbers in each skill's BUILD-NOTE.

## 9. CBSE layer (cbse-exam-predictor only)

1. SUBJECTS AND CLASSES: CBSE Class 11 and Class 12, all subjects with NCERT textbooks (Physics, Chemistry, Biology, Mathematics, English, and others as the user requests). The skill works for any of them from the same code; the subject enters through the inputs, never through a hard-coded subject.
2. BOOK: the NCERT textbook for the subject and class (rationalised edition matching the exam year). If the user provides it, verify it page by page against its contents page. If not, run BOOK RECOVERY against ncert.nic.in first, then the official NCERT ebook sources, then established archives.
3. BLUEPRINT DEFAULT: CBSE sections A to E, mark tiers 1 to 5, Section A as MCQs plus Assertion-Reason, case studies in the case-study section, long answers in the final section. When the user provides the official blueprint, it replaces the default exactly. When not provided, the skill derives the pattern from the previous year papers and marks every derived cell as derived.
4. NCERT LINEAGE: the source and ref fields use NCERT categories only: Solved Example number, Exercise number, Derivation section, text fact, and Figure number. Where a source does not exist for a question, the skill says so and does not invent one.
5. TRAP LIST: the subject's diagnostic traps are derived from the previous year papers and the NCERT book, at least 3 traps, each with at least 2 counted occurrences quoted from the papers. Traps are recorded for reporting, not scored.
6. REGRESSION PROOF: the shipped demo reruns the physics case (Class 11 Physics Half-Yearly 2026-27, blueprint, Papers 1 to 3, NCERT Chapters 1 to 8) through this skill. The demo reproduces the SETTER slate or documents exactly why any rank moved, with the signal values that caused the move. A silent rank change is a failed proof. See `examples/BUILD-NOTE.md` for the demo counts, scores, and gate log.

## 10. Attribution

The PDF design system embedded in this skill (Quicksand and Montserrat typography, Bionic reading, semantic highlighting, local KaTeX rendering, deterministic verifier) was first built as the `readable-pdf` skill in the same repository (PR #72) from the verified physics explainer PDF of 29-30 Nov 2026. It is embedded here in full, by design, so this skill runs with no other skill installed.

## 11. Backtest protocol and honest numbers

Backtest the slate against a frozen ground-truth match file built from
the actual exam paper, never against the paper the weights were tuned
on without saying so. Four metrics are reported, and they must never
be conflated. Global coverage: a slot is a hit when at least one match
set is fully contained anywhere in the whole slate (primaries plus
siblings), regardless of chapter and section. Primaries-only coverage:
the same, counting primaries only. Per-section coverage: the set must
be contained in the union of the slot's (chapter, section) cells'
outputs. Same-role coverage: the set must be contained in the output
of the cell with the slot's own role (MAIN or OR). Report all four,
with marks hit out of marks total for the global and per-section
numbers.

Backtest result, 1 Dec 2026, SETTER v2, actual CBSE Class 11 Physics
Half-Yearly paper, frozen ground truth: global coverage 12/41 =
29.3% (hit slots Q04, Q10, Q14, Q16, Q17-OR, Q18, Q20, Q20-OR,
Q22-OR, Q23, Q25, Q32; primaries only 11/41 = 26.8%, hit slots Q04,
Q10, Q14, Q16, Q17-OR, Q18, Q20, Q20-OR, Q22-OR, Q23, Q32),
per-section coverage 6/41 = 14.6% on the 624-item pool (hit slots
Q04, Q14, Q16, Q18, Q22-OR, Q23) and 4/41 = 9.8% on the widened
698-item pool, same-role coverage 6/41 = 14.6%, marks global 26/97 =
26.8%, marks per-section 11/97 = 11.3%, ceiling 32/41 = 78.0% on the
624-item pool (9 slots unmatchable from this pool: Q01, Q02, Q06,
Q07, Q08, Q09, Q13, Q26, Q33-OR) and 39/41 = 95.1% on the widened
pool with extended truth (2 slots unmatchable: Q06, Q33-OR). Target
75% (31/41) NOT reached. The v2 round added one frozen signal (N1)
and widened the pool by 74 systematic NCERT additions; it moved the
global number from 11/41 to 12/41 and the cell number from 5/41 to
6/41 on the original pool.

Calibration, to be stated with every backtest number: The backtest
number is an upper bound, not a guarantee for a future paper, because
the signals and weights were selected using this paper; a future paper
set by a different teacher, or the same teacher with a different
emphasis, will score lower.
