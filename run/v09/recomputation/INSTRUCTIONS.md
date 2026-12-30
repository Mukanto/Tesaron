# Independent recomputation of Tesaron v0.9 (PREREG v0.9 §8, step 7)

You compute the numbers of a study again, from its published material, with your own program. You do not get its program and you do not look for it. Nobody tells you what this run gave. The texts say what was expected from earlier development pairs; that says nothing about this run. If something surprises you, write it down and go on by the texts.

## 1. What is in the folder

| Path | What |
|---|---|
| `PREREG_v0.9.md` | the pre-registration; it governs. You need §3, §4, §8, §9 and Appendix B |
| `ESTIMATOR_S16F.md` | the estimators S-14RF and S-16F, exactly |
| `ESTIMATORS_v0.9.md` | the words and the weight of an agreement (§1, S-16) |
| `ESTIMATORS_v0.8.md` | the checks, S-14, its numerics and its stopping rule |
| `WORLD_SPEC.md` | the world specification of v0.7; you need §2.6 (class fit), §3.9 (scores, ties), §4 (rules, closure). Where it refers to a draft 1 that is not in the folder, the forms below and the definitions in the other texts are enough |
| `WORLD_SUPPLEMENT.md` | what v0.9 changes in the worlds; you need §3, §6 (ρ) and §9 |
| `inputs/critical_values.json` | the pinned critical values: level, degrees of freedom, exact binary64 value |
| `inputs/part1_tables/pair_0000/A/`, `…/B/`, `…/pairs.tsv` | for the pairs 0, 50, …, 950 four tables of each world, and the source pairs with the copying habits |
| `inputs/part2_records/cift_0000.json` … | one record for each of the 1,000 pairs. **Do not open, list or search this folder before part 1 is finished and written**; until then, name `inputs/part1_tables` in every search |

**The tables** are UTF-8, one line per row, fields separated by tabs, no header unless stated:
- `reports`: id, source, atom, polarity (for example `R0000`, `s3`, `r0(e00,e01)`, `POS`);
- `features`: id, entity, coordinate;
- `true_atoms`: the atoms that are true in this world; every other atom is false. Truth of A is there for completeness; no quantity you need uses it;
- `reliabilities`: source, **personal** reliability (the drawn thousandths; the same in A and B). It is not ρ;
- `pairs.tsv`, with a header row: `pair low high active original copier c_num c_den`; the copying share is c = c_num/c_den; `-` where nothing is copied. The estimators never see this table or `reliabilities`; you need both for ρ alone.

The class prototypes are −2.00 (`c0`) and 2.00 (`c1`), the scale of the feature noise is 0.25. The eight rules are those of WORLD_SPEC §4.1, for all ordered pairs of different entities. All worlds here are those **with** copying.

## 2. Part 1: twenty pairs from their tables

For every pair in `part1_tables`, from the tables alone:
1. Whether the pair is eligible. If it is not, nothing else is computed for it.
2. ρ of the eight sources, as exact fractions.
3. The degrees of S-14RF and of S-16F learned on A, as exact fractions (denominator 10⁹ before reduction), the number of steps of each and whether it ended at the limit.
4. The accuracies a(s) in B, as exact fractions.
5. For the arms `s14rf`, `s16f` and `rho`: G, M and Δ with your own degrees, where the mean goes over all 40,320 assignments, exactly.
6. C2 and C4, as exact fractions.

Write `output/PAIRS.json`:
```
{"0": {"eligible": true, "rho": {"s0": "p/q", …}, "s14rf": {…}, "s16f": {…}, "steps": {"s14rf": …, "s16f": …}, "at_limit": {"s14rf": …, "s16f": …}, "accuracy": {…}, "G": {"s14rf": "p/q", "s16f": "p/q", "rho": "p/q"}, "M": {…}, "Delta": {…}, "C2": "p/q", "C4": "p/q"}, "50": {…}, …}
```
Fractions are strings in lowest terms, with a positive denominator; a whole number is written without one. Then write the SHA-256 of `PAIRS.json` and the time into `output/NOTES.md`. **From here on `PAIRS.json` is not changed.**

## 3. Part 2: the published degrees, and the two tests from all records

A record holds, among others, `index`, `eligible` and, under `on`, the values of the worlds with copying: `degrees`, `G`, `M` and `delta` (each with the arms `s14rf`, `s16f`, `rho` and others that you do not need; in `delta` the field `Delta`), `accuracies`, `C2` and `C4`, as fractions. Everything under `off` belongs to worlds without copying; leave it alone.

1. **The twenty pairs with the published degrees.** Compare your degrees and your ρ with those of the records. Then compute G, M and Δ of the three arms, C2 and C4 once more, now with the published degrees of `s14rf` and `s16f` and with your own ρ. Write them into `output/PAIRS_PUBLISHED.json`, for every pair `{"eligible": …, "G": {…}, "M": {…}, "Delta": {…}, "C2": …, "C4": …}`. Note every pair in which a degree differs by more than 10⁻⁸, and every pair in which your degrees and the published ones order two sources differently or differ in a tie.
2. Check that there are 1,000 records with the indices 0 to 999, each once; count the eligible ones.
3. For every eligible record compute C2 again from `degrees` and `accuracies`, and C4 from `delta`, and compare with the record.
4. The two tests of PREREG §4 on the values of the eligible records, in exact fractions, with the critical values of the file, both at 0.04; then the claim.

Write `output/TESTS.json`:
```
{"n": …, "dropped": …, "C2": {"alpha": 0.04, "mean": "p/q", "variance": "p/q", "t": …, "p": …, "critical": …, "passes": …}, "C4": {…}, "claim": …}
```
`passes` and `claim` are the JSON booleans that your computation gives. `variance` is the sample variance with divisor n − 1; `t` and `p` (one-sided, upper tail) are floating-point numbers with at least ten correct digits.

5. Compare your twenty pairs with their records. Write every difference into `output/NOTES.md`; do not change `PAIRS.json`. PREREG §8 names one difference of M that can occur.

## 4. Rules
- Read and write only inside this folder. No network, no git, no other agents, no search in other places of the computer.
- Your programs go into `output/code/`. Python: `C:\Users\user\AppData\Local\Python\pythoncore-3.14-64\python.exe -B` with `PYTHONDONTWRITEBYTECODE=1`; the standard library and NumPy.
- At most four processes at a time.
- If a definition is unclear, write down in `output/NOTES.md` how you read it, before you see part 2.
- Write into `output/NOTES.md` as well: what you did, how you checked your own program, and every open point. `ESTIMATOR_S16F.md` §3 has an example by hand.
- Finish with one short message: done or not done, the paths of your files, any problem. State no numbers and no verdict in it.
