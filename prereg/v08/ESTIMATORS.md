# Tesaron v0.8: the two estimators (S-13, S-14)

Governed by [`../PREREG_v0.8.md`](../PREREG_v0.8.md) and frozen with it, 2026-12-28.

Both replace step 5 and 6 of S-12 (`SPEC_v0.5.md`). They read what S-12 reads: the reports of world A, the class facts admitted there (membership ≥ 0.7) and the rules. They read no truth, no reliability and nothing of world B.

## Checks

A **statement** is a report (source, atom, polarity) or an admitted class fact. The two classes are complementary: a fact for `c0(x)` says that `c1(x)` is false.

A **check** is one of
1. an unordered pair of different reports on the same relation atom; it holds if the polarities are equal;
2. one statement for each of the three atoms of a grounded exclusive-or constraint, r1(x,y) = r0(x,y) xor c1(x) or r4(x,y) = r2(x,y) xor r3(x,y), x ≠ y; it holds if the three can be true together.

Every selection of statements that fits is a check of its own. Class atoms are not reported, so a check of the second kind has two or three reports. A report that stands in no check says nothing about its source.

## S-13: the plain count

For source s let T be the number of checks in which s takes part, each counted once, and H the number of those that hold.

d_s = (H + 1) / (T + 2), an exact fraction. A source without a check gets 1/2.

*Difference to S-12:* S-12 counts a report without any check as clean. In the worlds of v0.7 every checked report stands in exactly one check and the reports of a check come from different sources. There S-13 is S-12 with the unchecked reports left out; in general the two differ.

## S-14: the weighted count

Every source has a parameter q; all class facts together have one more. All start at 3/4. Errors are treated as independent. One step computes all new q from the old ones:

- For a check with members j let t_j = 2q_j − 1 and P_j the product of the t of the other members.
  - The check holds, so the number of wrong members is even: w_j = (1 − q_j)(1 − P_j) / (1 + t_j P_j).
  - The check is violated, so it is odd: w_j = (1 − q_j)(1 + P_j) / (1 − t_j P_j).
- new q = (Σ (1 − w) + 1) / (n + 2), over the n memberships of the source (or of the class facts).

It stops after the first step in which no q changes by 10⁻¹² or more, and at the latest after 50,000 steps; the q of that last step are used in both cases. d_s = q_s rounded to 10⁻⁹, as a fraction.

*Relation to S-13:* S-13 calls every member of a violated check wrong and every member of a check that holds right. S-14 replaces this by a probability, computed from the outcome of the check and the current q of all its members. The probabilities of one check need not add up to a whole number of errors.

**Numerics.** binary64, round to nearest, ties to even, products and differences in the order written.
- Every occurrence in a check is a membership of its own, also for a class fact that stands in several checks.
- A new q is `(math.fsum(1.0 - w for every membership) + 1.0) / (n + 2)`. `fsum` makes the result independent of the order of the terms.
- The stopping rule looks at the largest absolute change of all nine unrounded q, the one of the class facts included.
- d_s is the integer nearest to the binary64 product q_s · 10⁹ (ties to even), divided by 10⁹, kept as a fraction.
- The limit of 50,000 steps is a part of the definition. It bounds the computation: some small hand-made examples still changed by 10⁻¹² or more after 3,000,000 steps. How many pairs end at the limit is reported. None of the 1,000 exploration pairs did: the slowest needed 12,153 steps, the median pair 404, so no exploration number depends on the limit. (Rule fixed 2026-12-28, before the gate; until then the limit was 200,000 steps and an error.)

**Bounds.** A source has at most 119 reports, each in at most one check of these worlds. With +1 and +2 every degree of S-13 and S-14 therefore lies between 1/121 and 120/121.

**The class fit** stays that of the frozen package. Its center update is `(w.T @ x) / w.sum(axis=0)`; the order of the sums inside the matrix product belongs to the library, so the last digit of a membership can differ on another processor. In these worlds all low memberships are below 0.0078 and all high ones above 0.9992, outside the bounds above. Such a digit can therefore change only the order among claims whose score is a low membership, in the same way under every assignment of the degrees: it can touch the printed M and AUCs, not G or Δ.

## Example, by hand

Entities e0, e1, e2; admitted class fact c1(e0).

| Report | Check |
|---|---|
| s0: r2(e0,e1) true; s1: r3(e0,e1) true; s2: r4(e0,e1) true | A: true xor true is false, so r4 contradicts: **violated** |
| s0: r0(e0,e1) true; s1: r1(e0,e1) false | B, with c1(e0): true xor true is false: **holds** |
| s0: r2(e1,e0) true; s2: r2(e1,e0) true | C, the same atom: **holds** |
| s1: r3(e1,e2) true | none |

| Source | H of T | S-13 | S-12, for comparison |
|---|---|---|---|
| s0 | 2 of 3 | 3/5 | 3/5 |
| s1 | 1 of 2 | 1/2 | 3/5: the unchecked report counts as clean |
| s2 | 1 of 2 | 1/2 | 1/2 |
| others | 0 of 0 | 1/2 | 1/2 |

First step of S-14, all q = 3/4, all t = 1/2:
- A, violated, P = 1/4: w = (1/4 · 5/4) / (7/8) = 5/14
- B, holds, P = 1/4: w = (1/4 · 3/4) / (9/8) = 1/6
- C, holds, P = 1/2: w = (1/4 · 1/2) / (5/4) = 1/10

| | new q |
|---|---|
| s0 | (9/14 + 5/6 + 9/10 + 1) / 5 = 709/1050 |
| s1 | (9/14 + 5/6 + 1) / 4 = 13/21 |
| s2 | (9/14 + 9/10 + 1) / 4 = 89/140 |
| class facts | (5/6 + 1) / 3 = 11/18 |
| others | 1/2 |

**The end:** the stopping rule is met after 99 steps, and all degrees round to 1/2, where S-13 gives s0 3/5. In a world of v0.7, with about 320 checks, this did not happen as a whole. Single sources can end below 1/2: at least one did in 402 of the 1,000 exploration pairs with S-14 and in 443 with S-13, although every true reliability is at least 0.58.
