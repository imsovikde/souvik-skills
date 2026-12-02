# TAB-10, Explained Simply: Beginner to Advanced

**For General Reader. No STEM background needed. Read it in 3 passes: 10 minutes, then 30, then 60.**

- **Pass 1 (10 min):** read sections 1, 2 and 5 only. You will understand the score and the ranking.
- **Pass 2 (30 min):** add section 3. You will understand all 10 mechanisms.
- **Pass 3 (60 min):** add sections 4 and 6, then do the self-test in section 7. You will be able to explain the whole system to someone else. That is the test of advanced.

---

## 1. The big idea in one paragraph

Every question in your exam paper gets a **score out of 100**. A higher score means the question looks more likely to appear. The score is built from **10 checks**. Each check looks at the evidence in a different way and gives some points. Add the 10 point values together and you get the score. The 41 questions are then put in order, highest score first. Rank 1 is the most likely, Rank 41 the least. Nothing is typed in by hand: a computer program reads the past papers, the blueprint and the NCERT book, and works out every score from those facts. The same facts always give the same score.

---

## 2. The one master formula

### 2.1 What the letters mean

| Symbol | Plain meaning |
|---|---|
| $q_i$ | One question, number $i$ (1 to 41) |
| $s_{i,m}$ | The result of check $m$ for question $i$. Always a number between 0 and 1. Think of it as a percentage: 0.80 means the question passes that check 80%. |
| $W_m$ | How many points check $m$ is worth at most. The 10 weights add up to exactly 100. |
| $\text{pts}_{i,m}$ | The points question $i$ actually gets from check $m$. |
| $\text{round}(x, 2)$ | Round $x$ to 2 decimal places, for example 17.876 becomes 17.88. |

### 2.2 The formula

Each check gives points like this:

$$\text{pts}_{i,m} = \text{round}(W_m \cdot s_{i,m},\, 2)$$

In words: **points = weight times result, rounded to 2 decimals.** A check worth 25 points with a result of 0.80 gives $25 \times 0.80 = 20.00$ points.

The total score is the sum of all 10:

$$\text{TAB-10 Score}(q_i) = \sum_{m=1}^{10} \text{pts}_{i,m}$$

In words: **add the 10 point values. That is the score out of 100.**

### 2.3 The 10 weights (they add up to exactly 100)

| Check | Plain name | Max points $W_m$ |
|---|---|---|
| 1 | Repeat counting | 25.0 |
| 2 | Blueprint matching | 14.0 |
| 3 | Similarity checking | 12.5 |
| 4 | Past-paper weighting | 11.5 |
| 5 | Mark value and depth | 10.5 |
| 6 | Uncertainty allowance | 9.0 |
| 7 | Number-change safety | 5.5 |
| 8 | Step-mark matching | 4.5 |
| 9 | Trap spotting | 4.0 |
| 10 | Coverage balancing | 3.5 |
| **Total** | | **100.0** |

Why these weights? The biggest weight (25) goes to the strongest evidence: whether the question actually repeated in past papers. The smallest weights go to fine-tuning checks. The order of the weights is the order of trust.

### 2.4 Worked example: Rank 1 (the top question)

Rank 1 is Q31, Chapter 2, 5 marks, score **86.49**. Here is exactly how 86.49 is built:

| Check | $s$ (result) | $W$ (weight) | Points $= W \times s$ |
|---|---|---|---|
| 1 Repeat counting | 0.7152 | 25.0 | 17.88 |
| 2 Blueprint matching | 1.0000 | 14.0 | 14.00 |
| 3 Similarity checking | 1.0000 | 12.5 | 12.50 |
| 4 Past-paper weighting | 0.8252 | 11.5 | 9.49 |
| 5 Mark value and depth | 0.9648 | 10.5 | 10.13 |
| 6 Uncertainty allowance | 0.7789 | 9.0 | 7.01 |
| 7 Number-change safety | 0.9055 | 5.5 | 4.98 |
| 8 Step-mark matching | 1.0000 | 4.5 | 4.50 |
| 9 Trap spotting | 0.6250 | 4.0 | 2.50 |
| 10 Coverage balancing | 1.0000 | 3.5 | 3.50 |
| **Total** | | **100.0** | **86.49** |

Check it yourself: $17.88 + 14.00 + 12.50 + 9.49 + 10.13 + 7.01 + 4.98 + 4.50 + 2.50 + 3.50 = 86.49$. Every score in the PDF is built exactly like this. If any row is wrong, the total is wrong, and the verification catches it.

---

## 3. The 10 mechanisms, one by one

Read each one in the same pattern: **what it asks, the equation, what the number means, why you can trust it.**

### Check 1. Repeat counting (25 points) — the most important check

**What it asks:** how often has this kind of question appeared in the three past papers?

**The equation:**

$$P_{\text{rep}} = \frac{\tilde{k} + \alpha_0 \cdot \pi_0}{N + \alpha_0}, \qquad \pi_0 = 0.15 + 0.47 \cdot \mu_0$$

**Read it slowly:**

- $\tilde{k}$ is how many times the question type appeared (a soft count: a near-match counts partly, an exact match counts fully).
- $N$ is how many papers could have contained it. Chapters 1 to 5 appear in all 3 papers, so $N = 3$. Chapter 6 appears in only 1.5 papers' worth, so $N = 1.5$. Chapters 7 and 8 appear in none, so $N = 0$.
- $\pi_0$ is a starting guess from the NCERT book and past KVS papers, kept between 0.15 and 0.62. It stops a brand-new chapter from scoring zero just because it has no past papers.
- $\alpha_0 = 2.0$ is the strength of that starting guess. Bigger $\alpha_0$ means the guess matters more; 2.0 is gentle.

**Example:** a question type that appeared in all 3 papers ($\tilde{k} = 3$, $N = 3$, $\pi_0 = 0.5$) gives $P_{\text{rep}} = (3 + 2 \times 0.5) / (3 + 2) = 4/5 = 0.80$, worth $25 \times 0.80 = 20.00$ points. A type that never appeared ($\tilde{k} = 0$) still gets $(0 + 1) / 5 = 0.20$, worth 5 points, because the starting guess keeps it alive.

**Why trust it:** it is a count, not an opinion. You can open the three papers and count the same matches yourself.

### Check 2. Blueprint matching (14 points) — the gate

**What it asks:** does this question fit a real slot in the official blueprint table?

**The equation:**

$$s_2 = T_{\text{mig}} \cdot \mathbb{I}(\text{the cell exists})$$

**Read it slowly:**

- $\mathbb{I}(\text{the cell exists})$ is 1 if the blueprint has a slot for this chapter and mark, and 0 if it does not. A question with no slot scores 0 here, no matter how good it is. That is why it is called a gate.
- $T_{\text{mig}}$ is 1.00 if the question already fits its slot. If a 5-mark question had to be shortened into a 3-mark question to fit, $T_{\text{mig}}$ is 0.85 to 0.94, a small penalty for the change.

**Why trust it:** the blueprint is the school's own table. There are exactly 33 compulsory slots (70 marks) plus 8 OR alternatives (27 marks). A question that does not fit the table cannot appear in that slot.

### Check 3. Similarity checking (12.5 points) — the meaning matcher

**What it asks:** how close is this question in meaning to the questions in the past papers?

**The equation:**

$$\sigma_{\text{cross}} = \frac{\text{sigmoid}\big(\tau \cdot (c^+ - \theta_0)\big) - \text{sigmoid}(-\tau \cdot \theta_0)}{\text{sigmoid}\big(\tau \cdot (1 - \theta_0)\big) - \text{sigmoid}(-\tau \cdot \theta_0)}, \qquad \tau = 8.0,\ \theta_0 = 0.45$$

**Read it slowly:**

- $c^+$ is how similar two questions are, from 0 (nothing alike) to 1 (identical). It is measured from the physics ideas, variables and symbols in the question, not from the exact words.
- $\text{sigmoid}(x) = 1 / (1 + e^{-x})$ is a curve that turns any number into a number between 0 and 1. It is steep in the middle and flat at the ends, so small differences near the middle matter and tiny differences at the extremes do not.
- $\theta_0 = 0.45$ is the cut-off: below it, similarity counts as 0. $\tau = 8.0$ sets how sharp the cut-off is.
- The whole fraction is just a rescaling so that identical questions score exactly 1 and unrelated questions score exactly 0.

Then the check itself is:

$$s_3 = \frac{\tilde{k}}{N} \quad \text{(chapters with past papers)}, \qquad s_3 = 0.783 \cdot \max \sigma_{\text{cross}} \quad \text{(chapters 7 and 8)}$$

The number 0.783 means: in the past, 90 out of 115 NCERT-style questions (78.3%) matched a past paper or KVS question. For chapters with no past papers, the score is that rate times the best similarity found.

**Why trust it:** two questions that test the same law with different numbers are recognised as the same kind of question, even when the words differ. And the OR pairs use this too: two alternatives in the same slot must score below 0.72 similarity, so they test different ideas.

### Check 4. Past-paper weighting (11.5 points) — the NCERT memory

**What it asks:** how strongly does the NCERT book and the KVS region point at this question?

**The equation:**

$$\mu_0 = \text{sigmoid}\big(\gamma_0 + \gamma_1 \cdot I_{\text{SolvedEx}} + \gamma_2 \cdot I_{\text{InTextDeriv}} + \gamma_3 \cdot I_{\text{BackEx}} + \gamma_4 \cdot I_{\text{PtP}} + \gamma_5 \cdot f_{\text{KVS}}\big)$$

**Read it slowly:**

- Each $I$ is a switch: 1 if the question comes from that NCERT source, 0 if not. Solved Example, in-text derivation, back exercise, Points to Ponder.
- Each $\gamma$ (gamma) is a weight saying how much that source matters. Solved Examples count more than a passing mention.
- $f_{\text{KVS}}$ is how often the KVS Delhi region asked this kind of question.
- The sigmoid squeezes the total into a number between 0 and 1.

**Why trust it:** exam questions are usually built from the NCERT book. A question that is a Solved Example or a named derivation has a track record; a question from nowhere does not.

### Check 5. Mark value and depth (10.5 points) — the worth check

**What it asks:** is this question worth its marks, and does it make the student think?

**The equation:**

$$U = 0.45 \cdot \frac{m'}{5} + 0.30 \cdot \mathcal{H} + 0.25 \cdot (\text{subsumption})$$

**Read it slowly:**

- $m'$ is the marks (1 to 5). $\frac{m'}{5}$ turns marks into a 0-to-1 number. A 5-mark question gets the full 0.45; a 1-mark question gets only 0.09 from this part.
- $\mathcal{H}$ is the depth score: harder thinking (multi-step working, calculus or vectors, a graph plus a number, a trap to avoid) scores higher than plain recall.
- Subsumption means: if learning this question also teaches you the equations for other questions, it scores higher, because one question covers more ground.

**Why trust it:** a 5-mark question that needs three steps of thinking is worth more exam time than a 1-mark fact, and the score reflects that.

### Check 6. Uncertainty allowance (9 points) — the explorer

**What it asks:** should we give some points to questions from chapters we know little about?

**The equation:**

$$\text{UCB} = \text{clip}\Big(z^T \hat{\theta} + \beta \cdot \sqrt{z^T A^{-1} z},\, 0,\, 1\Big)$$

**Read it slowly:**

- $z$ is the question written as a list of numbers (its features: chapter, law, traps, marks).
- $z^T \hat{\theta}$ is the predicted score from what we already know. Think of it as the best guess.
- $\sqrt{z^T A^{-1} z}$ measures how uncertain that guess is. Chapters 7 and 8 have no past papers, so their uncertainty is large.
- $\beta$ sets how much extra credit uncertainty earns. The $\text{clip}(\dots, 0, 1)$ keeps the result between 0 and 1.
- In plain words: **a question we know little about gets a bonus for being unknown**, so new chapters are not buried at the bottom just because they have no history.

**Why trust it:** without this, Chapters 7 and 8 could never rank well, even though they carry 15 of the 70 marks. With it, they get a fair chance, but the bonus is capped, so an unknown question still cannot beat a proven repeat.

### Check 7. Number-change safety (5.5 points) — the strong question test

**What it asks:** if the examiner changes the numbers, does the question still work?

**The equation:**

$$\mathcal{I}_{\text{inv}} = \exp(-\eta \cdot \text{risk}) \cdot \big(0.70 + 0.30 \cdot I_{\text{symbolic}}\big)$$

**Read it slowly:**

- $\text{risk}$ is the chance that changing a number flips the answer into a different case (for example, friction holding versus slipping). High risk shrinks the score, because $\exp(-\text{something big})$ is a small number.
- $I_{\text{symbolic}}$ is 1 if the question is solved with symbols first and numbers put in at the end. Such questions survive any number change, so they earn the extra 0.30.
- $\eta$ sets how harshly risk is punished.

**Why trust it:** examiners reuse question shapes with new numbers. A question that only works with one exact number is fragile; a question that works with any numbers is strong.

### Check 8. Step-mark matching (4.5 points) — the marking-scheme check

**What it asks:** does the question's step-by-step mark split match how KVS actually marks?

**The equation:**

$$R = \exp\big(-D_{\text{KL}}(w \, \| \, w^*)\big)$$

**Read it slowly:**

- $w$ is how this question's marks split across steps (law, diagram, derivation, final number). $w^*$ is how KVS splits the marks for that mark level (for a 5-mark question, roughly 20% law, 10% diagram, 40% derivation, 30% number).
- $D_{\text{KL}}$ measures how different the two splits are. If they are identical, $D_{\text{KL}} = 0$ and $R = \exp(0) = 1$, full points. If they differ a lot, $R$ shrinks towards 0.
- $\exp(-x)$ is the same idea as in Check 7: a bigger difference means a smaller score.

**Why trust it:** a question whose working naturally earns marks in the same steps the examiner awards is a realistic exam question.

### Check 9. Trap spotting (4 points) — the separator

**What it asks:** does this question separate students who understand from students who guess?

**The equation:**

$$\mathcal{T} = \text{sigmoid}\big(a \cdot (1.2 - b)\big) \cdot \big(0.40 + 0.60 \cdot D_{\text{KL}}^{\text{norm}}\big)$$

**Read it slowly:**

- $a$ is how sharply the question separates strong and weak students. $b$ is how hard it is. The term $(1.2 - b)$ rewards questions that are hard but not impossible.
- $D_{\text{KL}}^{\text{norm}}$ measures how differently a beginner and an expert answer. The five known traps are: look-alike symbols (torque vs moment of inertia), the lift that moves at steady speed (so acceleration is zero), spring work going as $1/k$, the sign change on rebound, and friction that adjusts itself instead of always being at its maximum.
- A question built around a real trap scores higher, because it tests understanding, not memory.

**Why trust it:** the five traps are not invented. Each one is a mistake students actually make in the KV papers, verified from the past papers.

### Check 10. Coverage balancing (3.5 points) — the no-repeat check

**What it asks:** does this question add something new to the paper, or does it repeat what is already covered?

**The equation:**

$$s_{10} = \Delta_f^{\text{norm}} \quad \text{(main question)}, \qquad s_{10} = \Delta_f^{\text{norm}} \cdot (1 - \sigma_{\text{cross}}) \quad \text{(OR alternative)}$$

**Read it slowly:**

- $\Delta_f^{\text{norm}}$ is how much new ground this question covers that earlier-picked questions do not. Picking questions one by one, each new pick must add something.
- For an OR alternative, the gain is multiplied by $(1 - \sigma_{\text{cross}})$: if the alternative is very similar to its main question, the multiplier is near 0 and it earns almost nothing. That forces the two alternatives to test different ideas.

**Why trust it:** without this, the top 41 could be 41 versions of the same favourite topic. With it, the paper spreads across chapters and ideas.

---

## 4. How the ranking works, end to end

Five steps, in order. Nothing else happens.

1. **Count.** For every candidate question, count how often its kind appeared in Papers 1, 2 and 3, and note its NCERT source.
2. **Match.** Put each candidate into a blueprint slot (chapter + marks). A candidate with no slot is out.
3. **Score.** Run the 10 checks above. Add the points. That is the score out of 100.
4. **Pick.** Fill the 33 compulsory slots first, highest score first, keeping 12 MCQs and 4 Assertion-Reason questions in Section A. Then fill the 8 OR slots with the best different idea in each slot.
5. **Sort.** Put the 41 picked questions in score order, Rank 1 to Rank 41. That order is the order in the PDF.

The OR rule in one line: **the two questions in one slot must test different ideas**, checked by similarity below 0.72, and the higher-scoring one is the main question.

---

## 5. Why you can trust this, and where the limits are

**Reasons to trust it:**

- Every number comes from real sources you can open: three past papers, the official blueprint table, the NCERT book.
- The weights add up to exactly 100, and every score is the sum of its 10 points. You verified Rank 1 yourself in section 2.4.
- The same facts always give the same score. No hand-typing, no guessing.
- It was checked three times: at build time, in a full v2 audit that found 85 mistakes, and in a final v3 verification that found 43 more. A final granular check ran 538 checks and found 0 defects.
- The fragile ranks are flagged in the PDF, not hidden: Rank 10, Rank 12, Rank 26 and Rank 35 can move if a score changes by a tiny amount.

**Honest limits (know these too):**

- Chapters 7 and 8 have no past school papers, so their scores rest on the NCERT book and the KVS prior, not on observed repeats.
- The 78.3% figure (90 of 115 NCERT-style questions matching a past paper) is as reported in the earlier audit, not re-counted in v3.
- The examiner's exact numbers are private. A question can appear with different numbers and still be the same question.
- This is the strongest prediction the evidence supports, not a promise that every question will appear exactly as written.

---

## 6. Your fast ladder: beginner to advanced

| Level | Time | What you can do after it |
|---|---|---|
| Beginner | 10 min | Explain the score, the weights and the ranking in your own words. |
| Intermediate | 30 min | Explain any one mechanism and work out a score from its $s$ values. |
| Advanced | 60 min | Explain all 10 mechanisms, derive a score from scratch, and spot why a rank is fragile. |

**The 10-minute drill:** cover the weights table and say, out loud, "25 for repeats, 14 for the blueprint, 12.5 for similarity, and the rest add up to 100." Then explain Rank 1's total from section 2.4 without looking.

**The 30-minute drill:** pick Check 1 and Check 3. Work out $P_{\text{rep}}$ for a question that appeared twice in 3 papers, and explain what similarity 0.72 means for an OR pair.

**The 60-minute drill:** take any rank in the PDF, read its 10 point values, divide each by its weight to get the $s$ values, and say in one sentence per check why that $s$ is high or low. If you can do that for 3 ranks, you are advanced.

---

## 7. Self-test (answers in brackets, upside down in your head)

1. A check worth 14 points has $s = 0.85$. How many points? [11.90]
2. Why does a question with no blueprint slot score 0 on Check 2? [The gate: $\mathbb{I} = 0$ kills the whole check.]
3. Two OR alternatives have similarity 0.90. What happens to the second one's Check 10 score? [It is multiplied by $1 - 0.90 = 0.10$, so it earns almost nothing.]
4. A Chapter 7 question has no past papers. Which two checks keep it alive? [Check 1, through the starting guess $\pi_0$, and Check 6, the uncertainty bonus.]
5. All 10 weights add up to what? [100.00]

---

## 8. Symbol glossary (keep this page open while you read)

| Symbol | Meaning |
|---|---|
| $\sum$ | Add everything that follows, over the range given below it. |
| $\text{round}(x, 2)$ | Round $x$ to 2 decimal places. |
| $\text{sigmoid}(x) = \frac{1}{1 + e^{-x}}$ | A curve that turns any number into a number between 0 and 1. |
| $\exp(x) = e^{x}$ | The exponential. $\exp(0) = 1$; $\exp(-\text{big})$ is near 0. |
| $\mathbb{I}(\dots)$ | 1 if the statement inside is true, 0 if it is false. |
| $\text{clip}(x, 0, 1)$ | Keep $x$ between 0 and 1; cut off anything outside. |
| $D_{\text{KL}}$ | How different two distributions are. 0 means identical. |
| $\sigma$ (sigma) | A similarity score between 0 and 1. |
| $\mu_0$ (mu-naught) | A starting guess, from NCERT and KVS history. |
| $\tau$ (tau), $\theta_0$ (theta-naught) | Sharpness and cut-off of the similarity curve. |
| $\alpha_0$ (alpha-naught) | How strongly the starting guess counts. Here, 2.0. |
| $\eta$ (eta), $\beta$ (beta), $\gamma$ (gamma) | Small tuning numbers: how harshly risk is punished, how much uncertainty is rewarded, how much each NCERT source counts. |
| $z^T \hat{\theta}$ | A predicted score from what is already known. $z$ is the question as numbers, $\hat{\theta}$ is what past data taught. |
| $\Delta_f$ (delta-f) | How much new ground a question adds. |

---

*Source of every number in this file: the TAB-10 v3 verification (final PDF, 34 pages, SHA-256 `5c3bd39a…`). Rank 1 point values are copied from the v3 ledger: 17.88, 14.00, 12.50, 9.49, 10.13, 7.01, 4.98, 4.50, 2.50, 3.50 = 86.49.*
