# Rank moves: SETTER v2 slate vs SETTER v1 slate (1 Dec 2026)

The v2 mechanism is the 7 base signals plus the frozen N1 cluster-richness
tie-breaker at 2.00; the 5.00 diversity bonus is gone and the final score is
min(100.00, setter_score). 45 of the 50 v1 candidates carried over; 5 are
new and 5 dropped. No backtest exists for this demo (no frozen ground truth
for the 2026 Board paper).

Notes on the new slate:

- s25q15 changed format: an MCQ in v1 (rank 32), a 2M short answer in v2
  (rank 34) with sibling m23q22 as its subpart. Its stem is reworded to
  short-answer form and its options are dropped.
- s25q24 changed format the other way: a 2M short answer in v1 (rank 21),
  an MCQ in v2 (rank 40) with options authored around the verified answer
  f'(5) = f(5) x f'(0) = 6.
- The 5 new MCQs are recasts with options authored around numerically
  verified answers (v1 rule for recast MCQs): rank 38 kite rate 160 cm/s
  (3-4-5 triangle, (4/5) x 200), rank 40 f'(5) = 6 (f(5) x f'(0)),
  rank 41 distance sqrt(5) units (point (2, -1, 0)), rank 42
  intersection (-2, 1, -1), rank 45 p = 5/3 (dot product 10 - 6p = 0).
- Rank 42 repairs an extraction corruption: the SQP text reads the first
  line as (x - 1)/5 = -y, but the official SQP gives (x - 1)/3 = -y, and
  only 3 makes the lines meet at y = 1 (x = -2, z = -1).
- Rank 45 repairs an extraction corruption: the Board 2023 options are
  unrecoverable from the text, so all four options are authored; the
  17/3 distractor echoes the '17' fragments visible in the extraction.
- m23q38 (case study, rank 10) has a different sibling set in v2, but case
  studies carry the paper's own sub-questions, so no re-authoring was needed.

Reserve ranks (v2): #11 m24q36 (71.75), #12 m24q37 (71.75), #15 m25q29 (71.75), #16 m25q30 (71.75), #17 m25q36 (71.75), #19 s24q29 (71.75), #20 s25q28b (71.75), #22 s24q18 (71.25), #26 m23q05 (68.75), #3 n02a (76.25), #6 s25q23a (72.25), #9 m23q37 (71.75)

| candidate | v1 rank | v2 rank | v1 final | v2 final | v1 setter | v2 setter |
|---|---|---|---|---|---|---|
| n08a | 1 | 1 | 84.00 | 79.25 | 79.00 | 79.25 |
| n04a | 2 | 2 | 82.00 | 77.25 | 77.00 | 77.25 |
| n02a | 10 | 3 | 76.00 | 76.25 | 76.00 | 76.25 |
| s24q22 | 19 | 4 | 72.00 | 72.25 | 72.00 | 72.25 |
| s24q23 | 3 | 5 | 77.00 | 72.25 | 72.00 | 72.25 |
| s25q23a | 20 | 6 | 72.00 | 72.25 | 72.00 | 72.25 |
| m23q30 | 4 | 7 | 76.50 | 71.75 | 71.50 | 71.75 |
| m23q36 | 5 | 8 | 76.50 | 71.75 | 71.50 | 71.75 |
| m23q37 | 22 | 9 | 71.50 | 71.75 | 71.50 | 71.75 |
| m23q38 | 6 | 10 | 76.50 | 71.75 | 71.50 | 71.75 |
| m24q36 | 23 | 11 | 71.50 | 71.75 | 71.50 | 71.75 |
| m24q37 | 24 | 12 | 71.50 | 71.75 | 71.50 | 71.75 |
| m25q26 | 7 | 13 | 76.50 | 71.75 | 71.50 | 71.75 |
| m25q28 | 8 | 14 | 76.50 | 71.75 | 71.50 | 71.75 |
| m25q29 | 25 | 15 | 71.50 | 71.75 | 71.50 | 71.75 |
| m25q30 | 26 | 16 | 71.50 | 71.75 | 71.50 | 71.75 |
| m25q36 | 27 | 17 | 71.50 | 71.75 | 71.50 | 71.75 |
| m25q37 | 9 | 18 | 76.50 | 71.75 | 71.50 | 71.75 |
| s24q29 | 28 | 19 | 71.50 | 71.75 | 71.50 | 71.75 |
| s25q28b | 29 | 20 | 71.50 | 71.75 | 71.50 | 71.75 |
| s24q16 | 30 | 21 | 71.00 | 71.25 | 71.00 | 71.25 |
| s24q18 | 31 | 22 | 71.00 | 71.25 | 71.00 | 71.25 |
| s24q20 | 11 | 23 | 76.00 | 71.25 | 71.00 | 71.25 |
| s25q10 | 12 | 24 | 76.00 | 71.25 | 71.00 | 71.25 |
| s25q18 | 33 | 25 | 71.00 | 71.25 | 71.00 | 71.25 |
| m23q16 | 13 | 27 | 73.50 | 68.75 | 68.50 | 68.75 |
| m25q04 | 14 | 28 | 73.50 | 68.75 | 68.50 | 68.75 |
| s25q16 | 15 | 29 | 73.50 | 68.75 | 68.50 | 68.75 |
| m23q34 | 16 | 30 | 72.50 | 67.75 | 67.50 | 67.75 |
| m24q32 | 17 | 31 | 72.50 | 67.75 | 67.50 | 67.75 |
| s25q33a | 18 | 32 | 72.50 | 67.75 | 67.50 | 67.75 |
| s25q13 | 34 | 33 | 71.00 | 66.25 | 66.00 | 66.25 |
| s25q15 | 32 | 34 | 71.00 | 66.25 | 71.00 | 66.25 |
| m23q27 | 35 | 35 | 70.00 | 65.25 | 65.00 | 65.25 |
| m23q33 | 46 | 36 | 65.00 | 65.25 | 65.00 | 65.25 |
| m24q27 | 47 | 37 | 65.00 | 65.25 | 65.00 | 65.25 |
| s24q28 | 48 | 39 | 65.00 | 65.25 | 65.00 | 65.25 |
| s25q24 | 21 | 40 | 72.00 | 65.25 | 72.00 | 65.25 |
| s24q21 | 38 | 43 | 68.50 | 63.75 | 63.50 | 63.75 |
| m23q02 | 39 | 44 | 67.50 | 62.75 | 62.50 | 62.75 |
| m23q10 | 40 | 46 | 67.50 | 62.75 | 62.50 | 62.75 |
| m24q02 | 41 | 47 | 67.50 | 62.75 | 62.50 | 62.75 |
| m24q18 | 44 | 48 | 67.50 | 62.75 | 62.50 | 62.75 |
| m25q18 | 50 | 49 | 62.50 | 62.75 | 62.50 | 62.75 |
| m24q10 | 49 | 50 | 63.50 | 58.75 | 58.50 | 58.75 |

New in v2 (no v1 rank):

- #26 m23q05 (RESERVE, 68.75)
- #38 s24q26 (MAIN, 65.25)
- #41 s25q29b (MAIN, 65.25)
- #42 s25q35 (MAIN, 65.25)
- #45 m23q08 (MAIN, 62.75)

Dropped from v1 (no v2 rank):

- #36 s24q36 (MAIN, 70.00)
- #37 m23q22 (MAIN, 68.50)
- #42 m24q03 (MAIN, 67.50)
- #43 m24q16 (MAIN, 67.50)
- #45 m24q20 (MAIN, 67.50)
