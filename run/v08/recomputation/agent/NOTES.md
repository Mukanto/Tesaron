# Notes on the independent recomputation of Tesaron v0.8

## 1. PAIRS.json

- Written 2026-12-28 20:20:06 +03:00, after part 1 was finished and checked, before `inputs/part2_records/` was opened. Not changed since (the file is set to read-only).
- SHA-256: `dd9ac6ce522e3c90c842329ae7ec2e9290a229d3238b55bf6ad67d96686a9b6f`

**One slip against the order of the instruction.** My very first command, sent together with the reading of `INSTRUCTIONS.md`, listed the task folder and counted the files under each folder of `inputs/`, so also under `inputs/part2_records/`. It printed one number for that folder (1000 files); no file name and no content was shown, and no file was opened. After that the folder was not touched until PAIRS.json was written.

## 2. How I read the definitions (written before part 2)

1. **Class fit.** `x` is the column of all 128 coordinates in the order of the table. Start at −2 and 2; u = 1/(1 + (x−v)²/(2σ²)) with 2σ² = 0.125; both centers are updated at once by `(w.T @ x) / w.sum(axis=0)`, w = u². It ends with the first update whose largest shift is below 10⁻⁶, and the centers *after* that update are used. The class facts are the memberships, by the same formula, of the mean of the eight rows of an entity (WORLD_SPEC §2.6, "at each entity mean").
2. **Facts.** A: membership ≥ 0.7 is admitted. B: every membership > 0 is a fact with this score.
3. **Checks.** For r1 = r0 xor c1 the third statement is an admitted class fact of the first entity, for `c0` as "c1 is false".
4. **S-13.** A check counts once for a source even if the source had two reports in it. This does not occur here.
5. **S-14.** The change is the largest absolute one over all nine unrounded values. `at_limit` is true only if step 50,000 is reached without the stopping rule being met; `steps` counts the last step made, whose values are used.
6. **Claims of B.** OR: signed relation claims with at least one report of that sign. D: signed relation claims that a rule derives and nobody reports with that sign. Each signed claim counts once; it is correct if its sign agrees with `true_atoms`.
7. **Scores.** Degree → nearest binary64. Support by a report: the degree of its source. Support by a rule: the minimum over its premises, a premise reported by several sources having the maximum of their degrees. The score of a claim is the maximum over all its supports, for claims in OR also over the derived ones.
8. **AUCs and M.** Comparison of the binary64 scores, ties one half, exact fraction; M is the plain mean of the AUC of OR and that of D.
9. **Mean over the assignments.** All 40,320 permutations of the eight positions, equal degrees counted as different positions, identity included.
10. **G** compares the exact fractions (for S-14 the rounded ones), over the 28 unordered pairs.
11. **"With more than ten dropped pairs there is no verdict"** (PREREG §4) is kept in the program of part 2: it stops in that case.

## 3. What I did in part 1 and how I checked it

- `output/code/recompute.py` computes PAIRS.json. The mean over the assignments is a full enumeration on ranks of the scores, in integers.
- `output/code/test_example.py`: the hand example of ESTIMATORS.md. Checks, S-13, all values of the first step of S-14, the 99 steps and the final 1/2 agree.
- `output/code/check_part1.py` computes the twenty pairs a second time in another way and shares only the table reader: checks by direct search and a truth table; S-14 by sums over the error patterns; claims by a separately written forward application; scores as floats and AUCs by sorting, for all 40,320 assignments; class fit with exactly rounded sums. Eligibility, S-13, accuracies, G, Δ, C2, C4, D2, D4 are identical in all twenty pairs. The degrees of S-14 differ by at most 10⁻⁹ and the numbers of steps are equal. Log: `output/scratch/check_part1.log`.
- The same program confirmed on the tables what the texts promise: 840 reports per world, 91 to 119 per source, truth obeys the rules, every report of A in at most one check, the reports of a check from different sources, all memberships below 0.0078 or above 0.9992. Every world A has 320 checks.
- **M depends on the last digit of the class fit.** With exactly rounded sums instead of the matrix product, M differs in 14 of the twenty pairs, in all three arms; the memberships differ by less than 5·10⁻¹⁶ relatively. The two far memberships of B (of the `c0` side and the `c1` side) are equal in exact arithmetic by the symmetry of the features; in binary64 they come out equal or one last digit apart, which decides the ties among claims scored by them. G, Δ and the four values are not affected. PAIRS.json holds M with the matrix product, as ESTIMATORS.md describes the frozen fit (NumPy 2.4.1, Python 3.14.2, this machine).
- `output/code/tstat.py` and `test_tstat.py`: the t-tests, tried on invented numbers before part 2; the tail function agrees with closed forms for 1 to 3 degrees of freedom, with numerical integration, and gives back the level at all 44 pinned critical values.

Everything above was written before the folder of the records was opened (2026-12-28 20:20:25 +03:00).

## 4. Part 2

- `output/code/part2.py` was written before the records were opened. After the first record had been looked at, only further checks of the records were added (last point of the next list); the tests and the decision in `tstat.py` were not touched.
- **Records:** 1,000 files, indices 0 to 999, each once, file name and index agree. The numbers of eligible and dropped pairs are in TESTS.json.
- **C2 and D2 from `degrees` and `accuracies`, C4 and D4 from `delta`:** equal to the record in every eligible pair. G of S-13, S-14 and r as well.
- Added: in every record M, Δ, their parts of OR and D and the means over the assignments fit together; the core, code and plan hashes are the same in all records; no seed occurs twice; the 160 tables of part 1 have the SHA-256 that their records state.
- **The tests:** exact fractions, critical values from the file by their hexadecimal form. t and p were computed with 120 decimal digits and then rounded to binary64. `mean`, `variance` and the decisions are exact.

## 5. The twenty pairs against their records

**No difference.** Eligibility, the degrees of S-13, S-14 and r, the steps and the end at the limit, the accuracies, G, M, Δ, C2, C4, D2 and D4 are identical in all twenty pairs. The tolerance of 10⁻⁸ for S-14 was not needed, and the difference of M that PREREG §8 names did not occur. It would have been possible: see the point on M in section 3. That M agrees rests on the same matrix product, and probably the same library and processor.

## 6. Checks of part 2

`output/code/check_part2.py`:
- computes the four values, means, variances, t, p and decisions again (G from the sorted degrees, means and variances by `statistics`, p by numerical integration): agrees with TESTS.json, t to 10⁻¹² and p to 10⁻¹⁰ relatively;
- changes one value at a time in copies of the records (twelve changes) and confirms that `part2.py` reports each. The copies were removed; TESTS.json is the one from the real records.

## 7. Open points

- The slip of section 1 (number of files in `part2_records` seen before part 1).
- What this recomputation cannot see: for the pairs outside part 1 the degrees, accuracies and Δ are taken from the records; only their combination and the tests were computed again. The generator and the origin of the tables were not examined.
- The first run of `test_tstat.py` stopped at a check of my own that was too strict: it did not expect the level 0.025, which the file of critical values also holds. The check was corrected; nothing else depended on it.
- `check_part1.py` ran in the background; the tool that started it kept a copy of the last lines of its log in its own temporary folder outside this one. My programs wrote only into `output/`.
