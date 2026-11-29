# F3 notes (Tesaron v0.5)

These notes say how the files were computed. I did not have to guess any convention; the points below are about method
and about cross-checks.

## Code

- `out/code/f3.py` writes the 50 per-world files and `verdict_table.json` (standard library only: `fractions`, `math`,
  `json`). It was run with the Python 3.14.2 interpreter named in COVER.md, with `-I`, `PYTHONDONTWRITEBYTECODE=1`, and
  TMP/TEMP pointing to `out/scratch/tmp`.
- Two full runs gave byte-identical output files.

## Closure: how it is computed, and the check against the literal definition

- To make it fast, the closure is computed by naive fixpoint iteration with indexed joins over the facts rather than by
  looping over every entity assignment. This gives the same set: every rule variable occurs in the body, so the joins
  list exactly the assignments that satisfy the body. Head atoms outside the vocabulary are dropped.
- Implicated reports (Step 1, point 4): C(F minus f) is computed by counter propagation over the ground rule instances
  of closure(F). By monotonicity, closure(F minus f) is a subset of closure(F), so every instance that fires for F minus f
  is among those instances.
- Survival degrees (Step 3): the max-min fixpoint, iterated over the ground instances of K until nothing changes.
- `out/code/verify_bruteforce.py` checks all of this against the literal definitions on every one of the 50 worlds. It
  uses brute force over all assignments of entities to rule variables, repeated until nothing changes, and checks:
  - closure(F), with and without class facts;
  - every implicated flag, with one brute-force closure per singly supplied report, with and without class facts;
  - the closure of the initial facts and the full set of ground instances, for the learned, given and learned_c
    systems;
  - the survival map, by a cut sweep (closure of the facts with degree >= t, t descending) against the max-min fixpoint.

  Result: 0 differences on all 50 worlds (log: `out/scratch/verify_bruteforce.log`, "TOTAL problems 0").

## Second computations of the written numbers

`out/code/validate_outputs.py` checks every output file against the structure of OUTPUT_SCHEMA.json: keys, fraction
strings in lowest terms, degree repr round-trip in [0.5, 1], and the Wilson format. It also recomputes these a second
way from the written statements:
- the bands, by O(n^2) counting of L and E;
- every outcome (t2, D, L, B2, B5, Z, NT2), its band sizes and its errors;
- the flat-profile P, by a different summation order with integer cross-multiplied comparisons, plus a Vandermonde
  check;
- q95 and p_at_least, by a Fraction-based Poisson-binomial dynamic program (the main code uses integer polynomials over
  a common denominator);
- the pooled band counts;
- the Spearman values, in floats, which agree within 1e-12.

Result: 0 errors.

## Small points

- Spearman: the ranks are exact (halves) and Sxy, Sxx and Syy are exact fractions. The value is
  float(Sxy) / sqrt(float(Sxx * Syy)). No world has a constant list (no null) or an exactly zero value. `n_positive` was
  also checked against the exact sign of Sxy.
- The Spearman median, over an even count (50), is (a + b) / 2 in doubles, a and b being the two middle values.
- No arm row has n_holds = 0, so no Wilson bound formats as "-0.000".
- Reading: besides the sections the instructions name, I also opened PREREG_v0.5.md section 6 (lines 297 to 346: the
  fidelity controls and the twin). It is in the task folder and holds no run numbers. Nothing in my computation depends
  on it.
- `out/scratch/run1/` holds the first full run, which is identical to the files in `out/`. It is scratch only.
