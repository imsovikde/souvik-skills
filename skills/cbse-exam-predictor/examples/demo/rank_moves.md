# Rank moves: SETTER v2 slate vs SETTER v1 slate (1 Dec 2026)

The v2 mechanism is the 7 base signals plus the frozen N1 cluster-richness
tie-breaker at 2.00; the 5.00 diversity bonus is gone and the final score is
min(100.00, setter_score). 36 of the 50 v1 candidates carried over; 14 are
new and 14 dropped. Backtest: global 12/41 (was 11/41), primaries only
11/41 (was 9/41), per-(chapter, section) 6/41 (was 5/41), same-role 6 (was
4), marks global 26/97 (unchanged), ceiling 32/41 = 78.0% (unchanged).

Notes on the new slate:

- Ranks 6 and 7 are near-duplicate MCQs on the conservation of momentum:
  rank 6 is N4-TEXT-019 (Chapter 4, ref 4.7) and rank 7 is N6-TEXT-006
  (Chapter 6, ref 6.4). Both chapters state the same law, and both scored
  into the top 10 under v2. This is a slate property, not an authoring
  choice: a question enters the slate only through the pipeline.
- Rank 50 subpart 2 (sibling P2-Q03) repairs an extraction corruption: the
  Paper 2 text reads 'X = t - 12t + 5' with a stray '3' on the next line,
  which is the lost superscript of x = t^3 - 12t + 5. v = 3t^2 - 12 = 0 at
  t = 2 s, which is option (b) in the paper.
- The 4 figures travel with their candidates: v1 ranks 18, 26, 45, 50 are
  now ranks 38, 39, 45, 50. The parallelogram-law figure (rank 39) has its
  viewBox cropped to the diagram content (70 60 390 180, box 390x180): the
  diagram itself is unchanged in size, but the box is 135 pt tall instead
  of 195 pt, so it fits the space left on page 24; at full size the page
  filled to only 75.1%, below the 78% flowing page-fill gate.
- 6 shared candidates have a changed sibling (one subpart each re-authored):
  N5-DER-007 (rank 2), N6-DER-003 (rank 3), N8-DER-002 (rank 25),
  N7-DER-004 (rank 41), N3-DER-005 (rank 43), N2-DER-004 (rank 50).

Reserve ranks (v2): #1 N4-DER-005 (100.00), #10 N4-EX-019 (99.25), #12 N6-DER-001 (99.25), #18 N6-DER-012 (98.75), #20 N4-EX-003 (98.50), #21 N5-DER-003 (98.50), #22 N4-EX-006 (98.25), #23 N5-EX-006 (98.25), #24 N5-EX-010 (98.25)

| candidate | v1 rank | v2 rank | v1 final | v2 final | v1 setter | v2 setter |
|---|---|---|---|---|---|---|
| N4-DER-005 | 28 | 1 | 100.00 | 100.00 | 100.00 | 101.75 |
| N5-DER-007 | 1 | 2 | 100.00 | 100.00 | 100.00 | 101.00 |
| N6-DER-003 | 2 | 3 | 100.00 | 100.00 | 100.00 | 101.00 |
| N5-DER-004 | 3 | 4 | 100.00 | 100.00 | 99.50 | 100.75 |
| N4-TEXT-019 | 4 | 6 | 100.00 | 100.00 | 99.00 | 100.25 |
| N7-TEXT-012 | 34 | 8 | 99.00 | 100.00 | 99.00 | 100.00 |
| N8-TEXT-013 | 5 | 9 | 100.00 | 99.50 | 99.00 | 99.50 |
| N4-EX-019 | 33 | 10 | 99.00 | 99.25 | 99.00 | 99.25 |
| N5-DER-001 | 6 | 11 | 100.00 | 99.25 | 98.00 | 99.25 |
| N6-DER-001 | 37 | 12 | 98.00 | 99.25 | 98.00 | 99.25 |
| N2-TEXT-015 | 8 | 13 | 100.00 | 99.25 | 98.00 | 99.25 |
| N2-TEXT-018 | 38 | 14 | 98.00 | 99.25 | 98.00 | 99.25 |
| N7-EX-007 | 7 | 15 | 100.00 | 99.00 | 98.00 | 99.00 |
| N4-TEXT-030 | 9 | 16 | 100.00 | 99.00 | 98.00 | 99.00 |
| N5-TEXT-007 | 12 | 19 | 100.00 | 98.75 | 97.00 | 98.75 |
| N4-EX-003 | 44 | 20 | 97.00 | 98.50 | 97.00 | 98.50 |
| N5-DER-003 | 40 | 21 | 97.50 | 98.50 | 97.50 | 98.50 |
| N8-DER-002 | 11 | 25 | 100.00 | 98.25 | 97.00 | 98.25 |
| N7-TEXT-011 | 15 | 27 | 100.00 | 98.25 | 97.00 | 98.25 |
| N6-TEXT-017 | 14 | 30 | 100.00 | 98.00 | 97.00 | 98.00 |
| N4-EX-021 | 10 | 31 | 100.00 | 97.75 | 97.50 | 97.75 |
| N3-TEXT-010 | 22 | 34 | 100.00 | 97.50 | 96.00 | 97.50 |
| N1-EX-003 | 25 | 35 | 100.00 | 97.25 | 95.50 | 97.25 |
| N3-EX-012 | 17 | 37 | 100.00 | 97.00 | 96.50 | 97.00 |
| N4-EX-014 | 18 | 38 | 100.00 | 97.00 | 96.50 | 97.00 |
| N3-DER-001 | 26 | 39 | 100.00 | 96.75 | 95.50 | 96.75 |
| N6-EX-015 | 27 | 40 | 100.00 | 95.75 | 95.50 | 95.75 |
| N7-DER-004 | 35 | 41 | 99.00 | 95.50 | 94.00 | 95.50 |
| N6-DER-004 | 36 | 42 | 98.50 | 94.75 | 93.50 | 94.75 |
| N3-DER-005 | 41 | 43 | 97.50 | 94.50 | 92.50 | 94.50 |
| N6-DER-006 | 39 | 44 | 98.00 | 94.25 | 93.00 | 94.25 |
| N2-DER-001 | 45 | 45 | 97.00 | 94.00 | 92.00 | 94.00 |
| N5-EX-011 | 49 | 47 | 96.50 | 93.25 | 91.50 | 93.25 |
| N8-EX-001 | 48 | 48 | 97.00 | 93.25 | 92.00 | 93.25 |
| N8-DER-003 | 47 | 49 | 97.00 | 92.50 | 92.00 | 92.50 |
| N2-DER-004 | 50 | 50 | 93.00 | 90.00 | 88.00 | 90.00 |

New in v2 (no v1 rank):

- #5 N7-TEXT-009 (MAIN, 100.00)
- #7 N6-TEXT-006 (MAIN, 100.00)
- #17 N5-TEXT-011 (MAIN, 99.00)
- #18 N6-DER-012 (RESERVE, 98.75)
- #22 N4-EX-006 (RESERVE, 98.25)
- #23 N5-EX-006 (RESERVE, 98.25)
- #24 N5-EX-010 (RESERVE, 98.25)
- #26 N8-EX-003 (OR_TWIN, 98.25)
- #28 N1-EX-002 (MAIN, 98.00)
- #29 N2-TEXT-010 (MAIN, 98.00)
- #32 N7-EX-002 (OR_TWIN, 97.75)
- #33 N1-TEXT-023 (MAIN, 97.75)
- #36 N8-TEXT-008 (MAIN, 97.25)
- #46 N3-DER-007 (OR_TWIN, 94.00)

Dropped from v1 (no v2 rank):

- #13 N5-TEXT-017 (MAIN, 100.00)
- #16 N7-TEXT-013 (MAIN, 100.00)
- #19 N1-DER-001 (MAIN, 100.00)
- #20 N7-DER-002 (OR_TWIN, 100.00)
- #21 N8-DER-001 (OR_TWIN, 100.00)
- #23 N6-TEXT-002 (MAIN, 100.00)
- #24 N7-TEXT-001 (MAIN, 100.00)
- #29 N1-TEXT-001 (MAIN, 100.00)
- #30 N2-TEXT-001 (MAIN, 100.00)
- #31 N2-TEXT-003 (MAIN, 100.00)
- #32 N8-TEXT-005 (MAIN, 100.00)
- #42 N3-EX-019 (RESERVE, 97.00)
- #43 N4-EX-002 (RESERVE, 97.00)
- #46 N3-EX-014 (OR_TWIN, 97.00)
