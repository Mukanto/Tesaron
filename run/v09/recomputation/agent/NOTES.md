# Notes on the recomputation of Tesaron v0.9

## A. Part 1 (written before the folder `inputs/part2_records` was opened, listed or searched)

**PAIRS.json**
- SHA-256: `e0b06ecd6b4a17f9b6e89c22d4db3512804a8dfb2ee3aebabb013b40a531adb1`
- written 2026-12-30 08:52:17 +03:00; not changed after that.
- A trial run into `scratch/PAIRS_try1.json` just before it gave the same bytes.

**Programs** (Python 3.14.2, NumPy 2.4.1, `-B`, `PYTHONDONTWRITEBYTECODE=1`)
- `code/core.py`: reading, class fit, checks, estimators, weights, ρ, accuracies, closure, scores, G, M, Δ.
- `code/part1.py`: the twenty pairs -> `PAIRS.json`.
- `code/second.py`: a second way for every stage, imports nothing of `core.py`.
- `code/selftest.py`: the examples by hand, and `core.py` against `second.py`.

### How I read the definitions

1. **Class fit.** Fitted on the 160 feature rows of a world, both centers updated at the same time as `(w.T @ x) / w.sum(axis=0)` with w = u². The iteration ends after the first update that moves no center by 10⁻⁶ or more; the centers of that update are used. The texts do not say in one sentence where the membership of an *entity* is taken. I take it at the mean of its eight rows, because WORLD_SPEC §2.6 says "at each entity mean the nearby class has u > 0.9992"; that bound would be false for a mean over the memberships of the rows. "Collapsed" = centers closer than 2.
2. **Last digits of low memberships.** The low memberships of the two classes are equal in exact arithmetic (the rows are symmetric), but can differ in the last binary digit. They are compared as computed, without any rounding. This can move M, by the same amount under each assignment, so not Δ (PREREG §8 names this).
3. **OR and D.** A claim is (relation atom, sign). OR: every claim that at least one source reports. D: every claim that a rule derives and nobody reports with that sign. Correct: the sign agrees with the truth of B. Eligible: OR and D each have a correct and a wrong claim. In B both class facts with u > 0 enter, with u as score.
4. **Scores.** Direct support: the degree of the reporter. Derived support: the minimum over the two premises, a reported premise counting with the largest degree among its reporters. The score is the maximum over all supports. r0, r2 and r3 are never derived, so one application of the rules is the closure.
5. **M and the mean over the assignments.** M = (AUC of OR + AUC of D)/2; the mean in Δ goes over all 40,320 permutations, those that give the same vector counted each time.
6. **ρ.** n_s is counted in the reports of A; it is the same in B (checked). `c_num/c_den` as it stands in the table.
7. **`at_limit`.** True if the 50,000th step was reached and still changed a parameter by 10⁻¹² or more. `steps` counts the last step, the one that met the stopping rule.
8. **Checks.** A class fact is shared by its checks in S-14RF as well as in S-16F ("S-14RF is S-14F on the rule checks alone"). F counts the facts that stand in at least one check. In S-16F the facts take part exactly as in S-14F; the weights touch only agreements on common atoms.
9. **Order of the checks.** Statements sorted by row id as strings, class facts first with the empty id, then the checks. Within one fact the order is that of the row ids, so the products R and W are determined.
10. **G** compares the nearest binary64 numbers of the degrees, also for ρ; the accuracies stay exact.

### How I checked my program (before part 2)

- `selftest.py hand`: the example of `ESTIMATOR_S16F.md` §3 (both columns), the weights example of PREREG §6 (v = 1/2; 207/280, 177/245, 13/21, 53/84), the table of weights and the one-step example of `ESTIMATORS_v0.9.md` §4, the example of `ESTIMATORS_v0.8.md` (first step; end after 99 steps with all degrees 1/2), ρ of `WORLD_SUPPLEMENT.md` §11 (107/170). All as in the texts.
- `selftest.py pairs`, all twenty pairs: the structure (131 checks per source, 91 of them rule checks, 40 common atoms in each of the four pairs of `pairs.tsv`, 14 checks per fact, truth obeys the rules); the checks by a direct search; the degrees by sums over the patterns of errors with logarithms (difference below 5.0·10⁻¹⁰, which is the rounding to 10⁻⁹; the same numbers of steps); the weights from the estimated copied share (exact); M and the scores by a separate forward chainer and a rank-based AUC, for the identity and 150 random assignments per arm (exact); G (exact); equal degrees give Δ = 0; reversed degrees give −G.
- `selftest.py pairs full`: for the pairs 0, 350, 700 and 950 the mean over all 40,320 assignments by the slow way, for the three arms (exact).
- No degree of an arm lies among the low or high class memberships in these pairs.
- All fractions of `PAIRS.json` are in lowest terms; C2 and C4 follow from the written G and Δ.

## B. Part 2 (written after the records were opened)

**Programs:** `code/part2.py` (everything below; it checks the SHA-256 of `PAIRS.json` before and after), `code/tables_check.py` (an extra, see 6). A detailed report is in `scratch/part2_report.json`. `part2.py` was run twice, with the same bytes in `PAIRS_PUBLISHED.json` and `TESTS.json`.

1. **The twenty pairs with the published degrees.** No degree of S-14RF or S-16F and no ρ differs from the record: the largest difference is exactly 0. So there is no pair with a difference above 10⁻⁸, and none in which an order or a tie of two sources is different. `PAIRS_PUBLISHED.json` therefore holds the same values as `PAIRS.json`.
2. **Differences between my twenty pairs and their records: none.** 1,320 comparisons, all exact: eligibility, ρ, accuracies, degrees, steps, `at_limit`; G, M, Δ, C2, C4 once with my degrees and once with the published ones; the AUCs of OR and D. The difference of M that PREREG §8 allows did not occur in these pairs.
3. **Records.** 1,000 files, the indices 0 to 999, each once, the file name agrees with the index. Eligible: 1,000; dropped: 0.
4. **All eligible records.** C2 computed again from `degrees` and `accuracies`, C4 from `delta`: no difference. Also without a difference: G of the three arms, M in `delta` against M, and Δ = M − `mean_m`.
5. **Tests.** Mean, variance and the decision in exact fractions; the critical value is the exact binary64 number of the file (the decimal and the hexadecimal form are the same number, and the upper tail of t at each of the eleven values is 0.04 within 10⁻¹⁷). p from the finite sum for whole degrees of freedom with 400 decimal digits; an incomplete beta series in binary64 gives the same to more than ten digits. The result is in `TESTS.json`.
6. **Extra:** the 160 tables of part 1 have the SHA-256 values that the records name under `on`.

**How I read part 2:** the claim is true if both tests pass and at most ten pairs were dropped (PREREG §4). `critical` is written as the binary64 number.

**What this does not show.** ρ, the degrees, the scores and Δ were recomputed from tables for twenty pairs only; for the other 980 pairs C2 and C4 rest on the degrees, accuracies and Δ of the records. My two ways were written by the same person from the same reading of the texts.

**To be open about it:** when I looked at the form of the first record, the beginning of its `off` part was printed as well. Nothing under `off` was used.

**Open points:** none. The membership of an entity (A, reading 1) is not defined in one sentence in the texts I had; my reading gives the values of the records.
