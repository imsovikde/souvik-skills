# Rank moves: skill SETTER slate vs reference SETTER slate (30 Nov 2026)

The 41 primaries, their blueprint cells, and their sibling parts are identical to the
reference slate in `~/workspace/skill-build/new-mechanism/setter_manifest.json`.
What moves is the precedence rank, for three traceable reasons, and nothing else:

1. The 9 RESERVE ranks interleave into the 1-50 order. A primary below a reserve
   drops by the number of reserves ranked above it.
2. Tie-break rule: the reference ranks equal SETTER scores by (chapter, section);
   the skill ranks by selection score, then unrounded SETTER score, then S1 points,
   then S2 points, then candidate id. SETTER scores are bunched (100.00 to 88.00
   over the 50 ranks), so ties are common and the tie-break decides the order.
3. Score scale: the reference stored setter_score WITH the 5.00 diversity bonus
   (up to 105.00); the skill stores setter_score WITHOUT the bonus and adds it
   separately, with final_score capped at 100.00. Selection is unaffected: every
   one of the 41 primaries earned the bonus in both runs.

Reserve ranks: #28 N4-DER-005 (100.00), #33 N4-EX-019 (99.00), #34 N7-TEXT-012 (99.00), #37 N6-DER-001 (98.00), #38 N2-TEXT-018 (98.00), #40 N5-DER-003 (97.50), #42 N3-EX-019 (97.00), #43 N4-EX-002 (97.00), #44 N4-EX-003 (97.00)

| candidate | ref rank | new rank | reserves above | residual (tie-break) |
|---|---|---|---|---|
| N5-DER-007 | 1 | 1 | 0 | +0 |
| N6-DER-003 | 2 | 2 | 0 | +0 |
| N5-DER-004 | 3 | 3 | 0 | +0 |
| N4-TEXT-019 | 4 | 4 | 0 | +0 |
| N8-TEXT-013 | 5 | 5 | 0 | +0 |
| N5-DER-001 | 8 | 6 | 0 | -2 |
| N7-EX-007 | 9 | 7 | 0 | -2 |
| N2-TEXT-015 | 6 | 8 | 0 | +2 |
| N4-TEXT-030 | 7 | 9 | 0 | +2 |
| N4-EX-021 | 10 | 10 | 0 | +0 |
| N8-DER-002 | 16 | 11 | 0 | -5 |
| N5-TEXT-007 | 11 | 12 | 0 | +1 |
| N5-TEXT-017 | 12 | 13 | 0 | +1 |
| N6-TEXT-017 | 13 | 14 | 0 | +1 |
| N7-TEXT-011 | 14 | 15 | 0 | +1 |
| N7-TEXT-013 | 15 | 16 | 0 | +1 |
| N3-EX-012 | 17 | 17 | 0 | +0 |
| N4-EX-014 | 18 | 18 | 0 | +0 |
| N1-DER-001 | 19 | 19 | 0 | +0 |
| N7-DER-002 | 23 | 20 | 0 | -3 |
| N8-DER-001 | 24 | 21 | 0 | -3 |
| N3-TEXT-010 | 20 | 22 | 0 | +2 |
| N6-TEXT-002 | 21 | 23 | 0 | +2 |
| N7-TEXT-001 | 22 | 24 | 0 | +2 |
| N1-EX-003 | 25 | 25 | 0 | +0 |
| N3-DER-001 | 26 | 26 | 0 | +0 |
| N6-EX-015 | 27 | 27 | 0 | +0 |
| N1-TEXT-001 | 28 | 29 | 1 | +0 |
| N2-TEXT-001 | 29 | 30 | 1 | +0 |
| N2-TEXT-003 | 30 | 31 | 1 | +0 |
| N8-TEXT-005 | 31 | 32 | 1 | +0 |
| N7-DER-004 | 32 | 35 | 3 | +0 |
| N6-DER-004 | 33 | 36 | 3 | +0 |
| N6-DER-006 | 34 | 39 | 5 | +0 |
| N3-DER-005 | 35 | 41 | 6 | +0 |
| N2-DER-001 | 36 | 45 | 9 | +0 |
| N3-EX-014 | 37 | 46 | 9 | +0 |
| N8-DER-003 | 38 | 47 | 9 | +0 |
| N8-EX-001 | 39 | 48 | 9 | +0 |
| N5-EX-011 | 40 | 49 | 9 | +0 |
| N2-DER-004 | 41 | 50 | 9 | +0 |

Primaries that moved: 29 of 41. 15 of the 41 moved on the tie-break (residual +1 or +2
for 10 of them, -2, -3 or -5 for 5); the other 26, including the 12 that did not move at
all, have residual 0, so their whole move is reserve interleave.
