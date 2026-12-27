# Independent recomputation of Tesaron v0.7 (PREREG v0.7 §8, step 7)

You compute the numbers of a study again, from its published material, with your own program. You do not get its program and you do not look for it. Nobody tells you what the result should be; if something surprises you, write it down and go on by the texts.

## 1. What is in the folder

| Path | What |
|---|---|
| `PREREG_v0.7.md` | the pre-registration; it governs. You need §3, §4 and §8 |
| `WORLD_SPEC.md`, `WORLD_SPEC_draft1.md` | the world specification; you need §2.6 (class fit), §3.9 (scores, ties), §4 (rules, closure, implicated reports); draft 1 only for its §3.1 (form of the tables) |
| `SPEC_v0.5.md` | §S-12, the general definition of a learned degree |
| `inputs/critical_values.json` | the pinned critical values: level, degrees of freedom, exact binary64 value |
| `inputs/part1_tables/pair_0000/A/`, `…/B/` | for the pairs 0, 50, …, 950 four tables of each world |
| `inputs/part2_records/cift_0000.json` … | one record for each of the 1,000 pairs. **Do not open this folder before part 1 is finished and written** |

**The tables** are UTF-8, one line per row, fields separated by tabs, no header:
- `reports`: id, source, atom, polarity (for example `R0000`, `s3`, `r0(e00,e01)`, `POS`);
- `features`: id, entity, coordinate;
- `true_atoms`: the atoms that are true in this world; every other atom is false. Truth of A is there for completeness; no quantity you need uses it;
- `reliabilities`: source, reliability (the drawn thousandths; the same in A and B).

The class prototypes are −2.00 (`c0`) and 2.00 (`c1`), the scale of the feature noise is 0.25. The eight rules are those of WORLD_SPEC §4.1, for all ordered pairs of different entities.

## 2. Part 1: twenty pairs from their tables

For every pair in `part1_tables`, from the tables alone:
1. Whether the pair is eligible. If it is not, nothing else is computed for it.
2. The degrees learned on A with rules (L) and without rules (0), as exact fractions.
3. The accuracies a(s) in B, as exact fractions.
4. G(L), G(0), G(r); M and Δ for L and for r, where the mean goes over all 40,320 assignments, exactly.
5. C2, C4 and K, as exact fractions.

Write `output/PAIRS.json`:
```
{"0": {"eligible": true, "L": {"s0": "p/q", …}, "no_rules": {…}, "accuracy": {…}, "G_L": "p/q", "G_0": "p/q", "G_r": "p/q", "M_L": "p/q", "M_r": "p/q", "Delta_L": "p/q", "Delta_r": "p/q", "C2": "p/q", "C4": "p/q", "K": "p/q"}, "50": {…}, …}
```
Fractions are strings in lowest terms, with a positive denominator; a whole number is written without one. Then write the SHA-256 of `PAIRS.json` and the time into `output/NOTES.md`. **From here on `PAIRS.json` is not changed.**

## 3. Part 2: the three tests from all records

A record holds, among others, `index`, `eligible`, `C2`, `C4`, `K`, `G` (with `rules` = L, `no_rules` = 0, `r`), `M`, `delta` (with `rules` and `r`), `accuracies` and `degrees`, as fractions.
1. Check that there are 1,000 records with the indices 0 to 999, each once; count the eligible ones.
2. For every eligible record compute C2 and K again from `degrees` and `accuracies`, and C4 from `delta`, and compare with the record.
3. The three tests of PREREG §4 on the values of the eligible records, in exact fractions, with the critical values of the file: C2 and C4 at 0.04; the main claim; then K at the level that follows from it.

Write `output/TESTS.json`:
```
{"n": …, "dropped": …, "C2": {"alpha": 0.04, "mean": "p/q", "variance": "p/q", "t": …, "p": …, "critical": …, "passes": …}, "C4": {…}, "K": {…}, "main_claim": …}
```
`passes` and `main_claim` are the JSON booleans that your computation gives. `variance` is the sample variance with divisor n − 1; `t` and `p` (one-sided, upper tail) are floating-point numbers with at least ten correct digits.

4. Compare your twenty pairs of part 1 with their records. Write every difference into `output/NOTES.md`; do not change `PAIRS.json`.

## 4. Rules
- Read and write only inside this folder. No network, no git, no other agents, no search in other places of the computer.
- Your programs go into `output/code/`. Python: `C:\Users\user\AppData\Local\Python\pythoncore-3.14-64\python.exe -B` with `PYTHONDONTWRITEBYTECODE=1`; the standard library and NumPy.
- At most two processes at a time.
- If a definition is unclear, write down in `output/NOTES.md` how you read it, before you see part 2.
- Write into `output/NOTES.md` as well: what you did, how you checked your own program, and every open point.
- Finish with one short message: done or not done, the paths of your files, any problem. State no numbers and no verdict in it.
