# Notes to the independent recomputation of Tesaron v0.7

## A. Part 1 (written before `inputs/part2_records/` was opened)

**PAIRS.json**
- SHA-256: `6da5ce97f60c5c59a4f65155da44c7db8ef59707387255231e9f8084a294649a`
- Time of writing: 2026-12-27T23:29:42+03:00
- From here on it is not changed.

Before this point I saw the file names of the part 2 folder once, in a listing of the task folder. No file in it was opened.

### A.1 What I did
- `code/core.py` holds the definitions: tables, class fit, closure, learning by S-12, max-min scores, AUCs, G, M, Δ.
- `code/part1.py` computes the twenty pairs from the tables. `code/finalize1.py` checks the form of the result and writes `PAIRS.json` once.
- Python 3.14.2, NumPy 2.4.1, always with `-B` and `PYTHONDONTWRITEBYTECODE=1`.

### A.2 How I read the definitions
1. **Report facts in B.** Every report gives its signed claim with the degree of its source. If two sources report the same signed claim, its initial score is the larger degree: each report is one way to obtain the claim, and the score is the maximum over the ways (max-min, S-14). The texts do not say this in one sentence for two agreeing reporters.
2. **No threshold for reports in B.** The floor of 0.50 in S-14 belongs to v0.5. For v0.7 the specification says that the scorer in B has no threshold.
3. **Class facts.** In A a class fact enters if its membership is at least 0.7. In B every positive membership enters with its value as score. The membership of an entity is taken at the mean of its eight feature rows (WORLD_SPEC 2.6: "At each entity mean").
4. **Class fit.** Centers start at the prototypes. Both are updated together. The fit stops at the first update whose largest displacement is below 10⁻⁶, and the updated centers are used. Usable means converged within 1,000 updates and centers at least 2 apart ("The collapse threshold is 2").
5. **Order of floating-point operations.** `u = 1/(1+(x−v)·(x−v)/(2σ²))`, weight `u·u`, center `Σ(weight·x)/Σ(weight)`, plain sums one after the other in the order of the feature table ("fixed summation order and no reassociation"). See A.3.
6. **Learning without rules.** Same reports, same class facts, empty rule set. The class facts then have no effect, because no report is about a class.
7. **OR and D.** Distinct signed relation claims in B's closure. OR: reported in B with that sign. D: all others. A claim that is reported and also derived is in OR.
8. **Correct.** A POS claim is correct if the atom is in `true_atoms`, a NEG claim if it is not.
9. **Degrees in G** are compared as exact fractions, in the scores as binary64 numbers.
10. **Mean of M over the assignments.** All 40,320 permutations of the eight positions, equal degrees counted as often as they occur. The assignment itself is one of them.

### A.3 One point that the texts leave open, and what it touches
In exact arithmetic the two centers are mirror images, because every world has eight entities near each prototype with the same offsets. All far memberships are then equal. In binary64 the last digits depend on the way of summing, so the far memberships of the two observed classes can be equal or differ in the last digit, in either direction. These values are the scores of the weak statements in D (WORLD_SPEC 4.3), so ties between weak statements can turn into wins or losses.

- **Touched:** `M_L` and `M_r`, both by the same amount.
- **Not touched:** eligibility, all degrees, accuracies, G, Δ, C2, C4, K. In all twenty pairs every degree lies between the far and the near memberships, so comparisons between weak statements are the same under every assignment and cancel in Δ. `code/check1.py` asserts this with exactly tied far memberships.
- How many of the twenty pairs get another `M_L` or `M_r` under another reading (values in `scratch/part1_details.json`, field `variants`):

| Way of summing | centers after the last update | centers before the last update |
|---|---|---|
| one after the other (used here) | 0 | 5 |
| NumPy `sum` (pairwise) | 16 | 11 |
| correctly rounded sum (`fsum`) | 16 | 16 |

I cannot decide from the texts which of these the system uses. If the records differ from `PAIRS.json` in `M` only, this is the first place to look.

### A.4 How I checked the program
- **Hand-made examples** of WORLD_SPEC 8.1, 8.2 and 8.3 (degrees, conflict sets, AUCs, M, Δ, G), and one own example for S-12 with two suppliers and a surviving conflict: `code/check_fixtures.py`. All agree.
- **The tables:** 840 reports per world, the eight report counts, no atom twice from one source, truth consistent with the eight rules, the same reliabilities in A and B.
- **A second way** for all twenty pairs, `code/check1.py`, which imports nothing from `core.py` and uses no NumPy. It learns by the local parity tests of WORLD_SPEC 9.2 instead of removing reports, takes the statements of B from the arrangements instead of a general closure, and scores with ranks of exact fractions. Every field of all twenty pairs is the same. The two ways share my readings above, and the second has its own copy of the class fit with the same order of operations.
- **The test module** `code/ttest.py`, checked before part 2: the upper tail at each of the 44 pinned critical values gives back its level to about 15 digits; two different series for p agree to 50 digits; small examples by hand.

## B. Part 2 (written after the records were opened)

### B.1 What I did
- `code/part2.py` reads the records, checks them, makes the three tests with `code/ttest.py` and writes `TESTS.json`. Its log is `scratch/part2_log.txt`.
- **Records:** 1,000 files, the indices 0 to 999 each once, every file name fits its index, all seeds different, one code hash and one run id in all of them. The number of eligible records is in `TESTS.json`.
- **Every eligible record:** C2 and K recomputed from `degrees` and `accuracies`, C4 from `delta`. I also recomputed G for L, 0 and r, and checked that the parts in `delta` fit each other and fit `M`. No difference in any record.
- **The tests:** exact fractions, the critical values taken from the field `hex`. The level of K follows from the main claim as PREREG §4 says. `mean`, `variance` and `passes` were computed a second time from power sums over a common denominator; p was computed by two different series. All the same.

### B.2 The twenty pairs against their records
The SHA-256 of all 160 tables is the one in the records. Eligibility, degrees with and without rules, accuracies, `G_L`, `G_0`, `G_r`, `Delta_L`, `Delta_r`, `C2`, `C4` and `K` are the same in all twenty pairs.

**Differences: `M_L` and `M_r` in eight pairs.** `PAIRS.json` was not changed.

| Pair | `M_L` in PAIRS.json | `M_L` in the record | `M_r` in PAIRS.json | `M_r` in the record |
|---|---|---|---|---|
| 0 | 2047663/3312960 | 340093/552160 | 3794923/5066880 | 21442987/28712320 |
| 200 | 95737/161809 | 575345/970854 | 222689/328176 | 223001/328176 |
| 400 | 148226863/225080064 | 147907147/225080064 | 162648407/225080064 | 162328691/225080064 |
| 450 | 70240523/116282880 | 70530571/116282880 | 224717039/348848640 | 225587183/348848640 |
| 650 | 1187491397/1602817800 | 47321825/64112712 | 604706653/801408900 | 602483767/801408900 |
| 800 | 147449987/261213768 | 735651169/1306068840 | 4121239/6340140 | 2056739/3170070 |
| 900 | 2403153737/3502459848 | 799519111/1167486616 | 872414701/1167486616 | 2612647699/3502459848 |
| 950 | 15801157/23536128 | 268435793/400114176 | 278945803/400114176 | 278761927/400114176 |

**Where they come from.** They are the open point of A.3, and nothing else that I can find:
- `code/explain_m.py` computes M for the three possible orders of the two far memberships of B (below, equal, above). In all twenty pairs the record is exactly one of these three, for `M_L` and `M_r` together. In the eight pairs it is another one than mine.
- I then tried other ways of summing in my own class fit. If the weighted sum is a NumPy matrix product (`w.T @ x`) and the weights are summed along the axis, the order of the record comes out in all twenty pairs. I tried this only after seeing the records. It shows that a usual way of summing gives the values of the records; it does not show what the program of the study does. The texts say only "fixed summation order".
- `Delta_L` and `Delta_r` are the same in these eight pairs, as A.3 expected. No test uses M itself, so the difference does not reach C2, C4 or K.

### B.3 Corrections and open points
1. A.3 says that `check1.py` asserts the unchanged Δ under tied far memberships. It asserts this for the learned degrees only. For the true reliabilities the reason given there is the same, and the comparison in B.2 shows it.
2. **For the texts:** M(d), and the printed AUCs of D and D (weak) if they are computed in the same way, depend on the last binary digit of the class fit. The specification does not fix the operations far enough to repeat these values from the texts alone. In exact arithmetic the weak statements are tied.
3. **What this recomputation does not cover:** for the 980 other pairs I had no tables, so their degrees, accuracies and Δ are taken from the records and only checked for consistency. The seeds could not be checked against the schedule, because the salt is not in the folder.
4. The components OC, OR (positive, negative, single source), D (weak, other), ALL and the arms `count`, `equal` and `no_class` in the records were not recomputed; the task does not ask for them.
