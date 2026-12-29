# Tesaron v0.9: three candidate estimators, two competitors, and the rule that chooses (draft 1, 2026-12-28)

**Status:** definitions only, written before any exploration. No code, no run. They follow the author's decision of 2026-12-28: that two sources say the same is evidence, but the part of it that copying can explain does not count.

**Known when this was written:** a toy (not the generator, measure G only) in which S-15 and S-17 were tried, S-17 in an iterated form with the same solutions. S-16 has never been tried. Nothing was tuned: the numbers 1/100, +2 and the start 3/4 are the first choice made, and stay.

All of them read what S-13 and S-14 read: the reports of world A, the class facts admitted there and the rules. Nobody tells them who copies, how the sources are paired, or that there is copying at all.

## 1. Words

Checks, S-14, its numerics and its stopping rule are those of `prereg/v08/ESTIMATORS.md`. A check of the first kind (two reports on the same relation atom) is called a **same-atom check**, one of the second kind (an exclusive-or rule) a **rule check**.

For two different sources s and t:

| Symbol | Meaning |
|---|---|
| m | number of same-atom checks between s and t |
| h | number of those that hold (the two agree) |
| a | expected share of agreement if both err independently: a = q_s q_t + (1 − q_s)(1 − q_t) |

Here a source reports an atom at most once, so m is the number of atoms that both report. A same-atom check inside one source does not occur; a program that meets one stops with an error.

**The anchor.** q^R are the degrees of S-14 when it sees the rule checks alone, rounded to 10⁻⁹ like every result of S-14. A source without a rule check has q^R = 1/2.

## 2. The three candidates, from simple to complex

### S-15: all or nothing

1. For every pair of sources with m ≥ 1 compute a from q^R and P = Σ_{k=h..m} C(m,k) aᵏ (1−a)^{m−k}: how probable at least h agreements are without copying.
2. If P < 1/100, leave out **all** same-atom checks of this pair, those that are violated too.
3. S-14, from its usual start, on the rule checks and the same-atom checks that are left.

P and the comparison are computed in exact fractions.

### S-16: agreement at a discount, anchored in the rules

1. For every pair with h ≥ 1 compute a from q^R and k = h / (m + 2).
2. Every agreement of this pair gets the weight

   **v = min( 1, [a / (1−a)] / [k / (1−k)] )**

   the odds of agreement that the rules let us expect, divided by the odds that were observed. A disagreement and every rule check have weight 1.
3. S-14, from its usual start, with these weights: a membership in a check of weight v adds v(1 − w) above and v below,

   new q = ( Σ v (1 − w) + 1 ) / ( Σ v + 2 ).

v is computed as an exact fraction and then rounded once to binary64.

### S-17: the same discount, without an anchor

As S-16, but a is computed anew in every step from the current q instead of q^R. In binary64 and in this order: a = q_s·q_t + (1−q_s)·(1−q_t), with s < t; v = min(1, (a·(1−k)) / ((1−a)·k)). The first step uses the start 3/4, so a = 5/8.

**Why this formula.** Suppose one of the two copies the other with probability c on a common atom, and otherwise both report on their own. They then agree with probability c + (1−c)a. Set this equal to the observed share k and solve: c = (k − a)/(1 − a), or 0 if this is negative. An agreement was independent with probability (1−c)a / (c + (1−c)a), and with this c that is exactly v. A disagreement can only be independent, so it counts fully. S-16 therefore estimates for every pair how much is copied, and S-17 does it together with the degrees.

**Why m + 2.** As in S-13 a pair starts with two imagined cases, here two disagreements. A few agreements are then no sign of copying: with a = 5/8 the discount begins only when h/(m+2) is above 5/8, for m = 1, 2, 3 never.

**Numerics of S-16 and S-17.** As S-14: `math.fsum` for both sums, all other operations in the order written, the same stopping rule (largest absolute change of the nine q below 10⁻¹², at the latest after 50,000 steps), the same rounding of the result to 10⁻⁹. If all weights are 1, both are S-14 bit for bit.

**Bounds.** In the worlds of the v0.9 supplement a source stands in at most 131 checks (28 with class facts, 63 with three reports, 40 same-atom). Weights are at most 1, so every degree lies between 1/133 and 132/133. The low class memberships are about 1/129. A degree below them is possible on paper only (all 131 checks violated); the program checks it in every pair and reports the number of cases.

## 3. The competitors

| Name | Definition | Stands for |
|---|---|---|
| S-14 | as in v0.8 | agreement always counts |
| S-14R | S-14 on the rule checks alone; its degrees are q^R | agreement never counts |
| S-15C | S-15 with q = 3/4 for every source instead of q^R, so a = 5/8 for every pair | one common cutoff, no knowledge about the sources |

With 40 common atoms S-15C leaves a pair out from 33 agreements on, with 20 from 18 on.

## 4. Examples by hand

**The weight and the filter,** m = 20 common atoms:

| q^R of the two | a | h | S-15: P | left out | S-16: k | weight v |
|---|---|---|---|---|---|---|
| 3/4, 3/4 | 5/8 | 13 | 0.508 | no | 13/22 | 1 |
| 3/4, 3/4 | 5/8 | 16 | 0.079 | no | 8/11 | 5/8 |
| 3/4, 3/4 | 5/8 | 18 | 0.0067 | yes | 9/11 | 10/27 |
| 3/4, 3/4 | 5/8 | 20 | 0.00008 | yes | 10/11 | 1/6 |
| 9/10, 9/10 | 41/50 | 18 | 0.275 | no | 9/11 | 1 |
| 9/10, 9/10 | 41/50 | 20 | 0.0189 | no | 10/11 | 41/90 |

Two good sources may agree more often before it counts against them.

**One step.** Sources s0 and s1 report six common atoms and agree on all; s0, s1, s2 stand together in one rule check that holds. Let q^R be 3/4 for all. Then a = 5/8, k = 6/8, v = (5/3)/(3/1) = 5/9; P = (5/8)⁶ = 0.0596, so S-15 leaves nothing out. In the first step, all q = 3/4: a rule check that holds gives w = 1/6, an agreement gives w = 1/10.

| | new q of s0 |
|---|---|
| S-14 and S-15 | (6 · 9/10 + 5/6 + 1) / (7 + 2) = 217/270 = 0.804 |
| S-16 and S-17 | (6 · 5/9 · 9/10 + 5/6 + 1) / (6 · 5/9 + 1 + 2) = 29/38 = 0.763 |
| S-14R | (5/6 + 1) / (1 + 2) = 11/18 = 0.611 |

## 5. How one candidate is chosen

On the 1,000 development pairs of the exploration, all with copying, once, before anything is registered:

1. S-15 holds the place.
2. S-16 takes the place if it is **clearly better** than the holder.
3. S-17 takes the place if it is clearly better than the holder of that moment.

**Clearly better:** for G and for Δ the mean over the pairs of (new − holder − 1/100 of the true reliabilities' value) is above zero in a one-sided t test at 0.05 (critical value 1.6464 for 1,000 pairs). Both must pass.

What follows for the claims, with t values over the same pairs, as in v0.8:

| Claim | Enters the pre-registration if |
|---|---|
| Main: at least half in both measures | t ≥ 3 for G − ½G(r) and for Δ − ½Δ(r). Both above 1.75 but one below 3: the author is asked, with the numbers. One below 1.75: no pre-registration, the finding is published as a descriptive report |
| Second: better than S-14, S-14R and S-15C in both measures | t ≥ 3 in all six comparisons. Otherwise it is not written |

The margin 1/100 and the order of the candidates come from GPT-6.3 Astra's view of 2026-12-28. One change to its rule: a candidate is compared with the holder, not with every simpler one. Otherwise a candidate could be clearly better than S-15 and still lose the place to it, because a third one lies in between.

## 6. Weak points known beforehand

- **S-15** is a decision with a probabilistic motive, not a valid test at one per cent: q^R is itself uncertain. It throws away disagreements too.
- **S-16** is only as good as the rules' knowledge of the sources. If q^R is too high, copying is excused; if too low, honest agreement is discounted.
- **S-17** can excuse what it should question: agreement raises the q, and higher q make more agreement expected. It may have more than one solution; the start decides which one is reached.
- **All three** treat every source pair alone. A chain or a group that copies is seen only pair by pair.
- **Delta has a small unearned part here.** The source pairs are the same in both worlds. Giving the two members of a pair similar degrees changes the order of their common claims even if all sources are equally reliable. In a simplified world with equal sources the mean of Delta was +0.0022 for S-14 (t 3.8 at 1,000 pairs), +0.0009 for S-17, +0.0006 for S-15 and S-14R; S-16 was not looked at. The mean of G is exactly zero there. The size will be measured with the real generator and reported.
- **None** finds out who copies from whom, and none adjusts the degree for the fact that a copier's reports are partly those of the original.
