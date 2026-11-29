# F3 instructions (Tesaron v0.5)

This text is frozen with the pre-registration (PREREG v0.5 section 9). It is given unchanged to the F3 agent and, if a
disagreement must be resolved, to a second fresh agent (PREREG v0.5 section 6.1).

You are the F3 agent of the Tesaron v0.5 pre-registration (PREREG v0.5 section 6.1, control F3). You recompute, from scratch and
independently, the numbers that the run's verdict and its interpretation rest on: the source degrees d_s, the statements, the bands,
the band errors, the outcomes of T-2 and of every arm (including arms S and O), the degree-reversal twin, the flat-profile
benchmark, the Spearman values and the verdict table. You write your results to
files. A frozen script (`audit/v05/f3/compare.py`) later compares them with the run's own numbers, field by field. You never see
the run's own numbers.

## What you may use

- The inputs: the input folder you are given, a copy of the run's `run/v05/F3_INPUTS/`. It holds one file `<world_seed>.json` for
  each of the 50 test worlds. Nothing else from the run.
- `SPEC.md` (sections 1, 5, 6, 7.1 and 7.2), `SPEC_v0.3.md`, `SPEC_v0.5.md` (S-12 to S-15), `PREREG_v0.5.md` (sections 1 to 4) and
  `OUTPUT_SCHEMA.json`, as given in your task folder. SPEC sections 7.1 and 7.2 give the rule semantics: a NEG body literal
  requires a NEG fact, and a NEG head adds a NEG fact (strong negation).
- Your own code. Write it yourself. Do not import `tesaron` or `audit`, and do not read any file outside your task folder. The run's
  own results (`run/v05/PER_WORLD.json`, `VERDICTS.json`, `WORLDS.json`, `RUN_META.json`) are not in your task folder; do not look
  for them.
- Python with the standard library `fractions` and `math` modules. A float comparison is made only where this text says so, always
  as IEEE doubles. Every number that is a fraction is computed exactly.

## What an input file holds

One file per test world, `<world_seed>.json`:

- `world_seed`, `enc_seed`, `draw_index` (the index of this world in the draw order; the verdict table's "first failing world" uses
  it).
- `entities`: the entity names. `sources`: the 8 source names, sorted.
- `vocabulary`: every vocabulary atom as text, `pred(arg1,arg2)` (a class atom `c<k>(e)` or a relation atom `r<a>(x,y)` with x
  different from y), sorted. A class atom is an atom whose predicate starts with "c".
- `rules`: id, head and body. A literal has `pred`, `args` and `channel` ("POS" or "NEG"); an argument that starts with an
  upper-case letter is a variable.
- `reports_derive`: the report rows of D_derive: `row_id`, `source`, `atom` (text) and `polarity` ("POS" reports the atom as true,
  "NEG" as false). A source reports an atom at most once. Only these rows take part; there are no other reports.
- `class_units`: the class units of the encoding: `atom`, `mu_pos` (the string `repr` of an IEEE double: parse it with `float`)
  and `status` ("OBSERVED", or "NOT_COMPUTED", which means the unit produces no fact and counts as no unit). A class unit has
  mu_neg = 0.0. A class atom that is not listed has no unit.
- `given_support`: {source: the `repr` string of a double}: the true reliabilities, the support of the given system.
- `permutations`: 20 lists, each a permutation of the integers 0 to 7 (arm S, Step 7b). They are data: do not draw any permutation
  yourself.
- `truth`: {atom text: true or false} for every vocabulary atom, the world's value of the atom.
- `floor`: "0.5" and `alpha_e`: "0.7" (parse with `float`).

## Conventions

- **Facts.** A fact is (channel, atom) with channel POS or NEG. The vocabulary restricts everything: a fact or a rule head whose atom
  is not in `vocabulary` is dropped.
- **Closure.** The closure of a set of facts is the least fixpoint under the rules: a rule fires for every assignment of entities to
  its variables for which every body literal's (channel, atom) is in the set, and then adds its head's (channel, atom) if the head
  atom is in the vocabulary. Enumerate the assignments by brute force over `entities`; repeat until nothing changes.
- **Conflict atoms.** C(X) is the set of vocabulary atoms that have both (POS, a) and (NEG, a) in the closure of X.

## Step 1. The estimator (SPEC_v0.5 S-12), per world

1. **Report facts.** Each report gives the fact (polarity, atom).
2. **Class facts.** Every class unit with status OBSERVED and mu_pos >= alpha_e (a double comparison, equality counts) gives the fact
   (POS, its atom).
3. **Evidence F** is the set of all these facts. The **supply count** of a fact is the number of reports that give it, plus 1 if it
   is a class fact.
4. **Implicated.** A report is implicated iff the supply count of its fact is 1 and C(F minus that fact) differs from C(F) (one
   closure per such report).
5. **Degree.** For each source s, n_s is its number of reports in `reports_derive` and c_s the number of them that are implicated;
   d_s = (n_s - c_s + 1) / (n_s + 2), an exact fraction, so a source with no report gets 1/2.

Write n_s, c_s and d_s ("p/q") per source as `sources`. Then do step 1 again with **no class facts at all** (steps 2 of the list
above skipped: no class fact in F and none in the supply counts) and write the result as `sources_c`. The source degrees as doubles
are d = float(d_s) (the correctly rounded value, `n / d` in Python on the integers).

## Step 2. Three systems, per world

A system is defined by a support: a double for each source.
- **learned**: the support is float(d_s) of `sources`.
- **given**: the support is `given_support`.
- **learned_c** (arm C): the support is float(d_s) of `sources_c`.

For a system:
1. **Relation units.** A vocabulary atom with at least one report in `reports_derive` has a relation unit: mu_pos = the largest
   support among the sources whose report of the atom is POS (0.0 if none), mu_neg = the largest support among the sources whose
   report is NEG (0.0 if none).
2. **Class units** are those of `class_units` (mu_neg = 0.0).
3. **Initial facts.** For every unit that is not NOT_COMPUTED: (POS, atom) with degree mu_pos if mu_pos >= floor, and (NEG, atom)
   with degree mu_neg if mu_neg >= floor (double comparisons, equality counts).

## Step 3. Survival degrees (SPEC_v0.5 S-14), per system

Let I be the initial facts with their degrees and K the closure of the set of initial facts. Define s on the facts of K by the
max-min fixpoint: s(f) = max( the initial degree of f (0 if f is not initial), the maximum over every rule instance whose head is f
of the minimum of s over the instance's body facts ), iterated until nothing changes. (Equivalently, s(f) is the largest degree t
such that f is in the closure of the initial facts with degree >= t.) Facts with s = 0 do not exist; a fact outside K has s = 0.

## Step 4. Statements, per system

For each vocabulary atom a, let s+ = s(POS, a) and s- = s(NEG, a), each 0 if absent.
- If s+ > s-: the statement is (T, s+). If s- > s+: (F, s-). If they are equal (including both 0): no statement.
- The **degree** of the statement is that double; write it as the string `repr(degree)`.
- It is **derived** iff mu_pos(a) < degree and mu_neg(a) < degree, where the unit degrees of a are those of step 2, and both are 0.0
  for an atom with no unit or with a NOT_COMPUTED unit.
- It is **correct** iff (value is T) equals `truth[a]`.

The population of a system is the set of its statements; n is their number. Write the statements of the learned and of the given
system as `statements`: {atom text: {value, degree, derived, band, correct}}, `band` being the band of step 5 in the 3-band
population of all statements.

## Step 5. Bands

Take a population of n statements with degrees (doubles). For a statement of degree x, L is the number of statements of the population
whose degree is < x and E the number whose degree is = x (this statement included). Then u = (2 L + E) / (2 n), an exact fraction.
For B bands the band of the statement is floor(B u), i.e. the k in 0 .. B-1 with k / B <= u < (k + 1) / B. For B = 3 that is band 0
if u < 1/3, band 1 if 1/3 <= u < 2/3, band 2 otherwise. Ties stay in one band. Band B-1 holds the highest degrees.

## Step 6. The outcome of a population

For a population, B and a tolerance tol:
- `n`, `n_bands` = B, `band_sizes` = the number of statements in each band, lowest band first;
- `defined` = every band holds at least 20 statements;
- if not defined: `errors` = null and `outcome` = "UNDEFINED";
- if defined: `errors` = the error of each band, lowest band first, as exact fractions "p/q" (the number of wrong statements, that is
  statements that are not correct, divided by the band's size); `outcome` = "HOLDS" if for every adjacent pair of bands
  error(b+1) <= error(b) + tol, exactly, else "FAILS".

Write it as `{"n", "n_bands", "band_sizes", "defined", "errors", "outcome"}`.

## Step 7. Arms, per world

For the learned system and for the given system:
- `t2`: the population of all statements, B = 3, tol = 1/20. (For the given system this is the reference arm R.)
- `arms.D`: the population of the statements with derived = true, B = 3, tol = 1/20. The bands are those of this sub-population
  alone (L, E and n are counted within it); the correctness is that of the same statements.
- `arms.L`: the population of the statements whose atom is not a class atom (relation atoms), B = 3, tol = 1/20; sub-population
  bands as for D.
- `arms.B2`: all statements, B = 2, tol = 1/20.
- `arms.B5`: all statements, B = 5, tol = 1/20.
- `arms.Z`: all statements, B = 3, tol = 0.

For the learned_c system (arm C): write `learned_c` = {"t2": the outcome of all its statements, B = 3, tol = 1/20}.

## Step 7b. Arms S and O, per world (the learned system with other degrees)

Each of these two arms is a system built like the learned system (Step 2 and Steps 3 to 6: the class units of `class_units`, the relation
units of `reports_derive`, initial facts at the floor, survival degrees, statements, the population of all statements, B = 3,
tol = 1/20), with other degrees for the relation units. A relation unit's mu_pos (mu_neg) is the largest degree among the POS (NEG)
reports of the atom that `reports_derive` holds, 0.0 if there is none. The degrees come from the learned d_s of `sources` (not from
`sources_c`):
- **S, shuffled degrees.** Take the 8 sources in sorted order, `names[0..7]`. For k = 0 to 19, let `perm` = `permutations[k]`: the
  source `names[i]` gets the degree float(d_s of `names[perm[i]]`) for all its reports. Compute the outcome of Step 6 for each of the
  20 systems. Write `arm_s` = {`outcomes`: the 20 outcome names ("HOLDS", "FAILS" or "UNDEFINED") in the order of k, `h`: the number of
  "HOLDS" among them divided by 20, an exact fraction "p/q"}.
- **O, own blame removed.** The report r of the source s gets the degree float((n_s - c_s + b) / (n_s + 1)), computed exactly, where
  n_s and c_s are those of `sources` and b = 1 if the report r is implicated (Step 1, point 4) and 0 otherwise. Write `arm_o` = the
  outcome of Step 6.

## Step 7c. The flat-profile benchmark, per world

For each of the learned and the given system whose `t2` is defined (Step 7): let (n0, n1, n2) be its three band sizes, n = n0 + n1 + n2
and W the number of statements of its population that are not correct. P is the exact fraction
`sum( C(n0, w0) * C(n1, w1) * C(n2, w2) ) / C(n, W)`, the sum running over all integers w0, w1, w2 with 0 <= w_b <= n_b and
w0 + w1 + w2 = W for which a HOLDS would result: with e_b = w_b / n_b (exact), e1 <= e0 + 1/20 and e2 <= e1 + 1/20. Write
`flat_profile` = {`learned`, `given`}: for a defined system the string `repr(float)` of the correctly rounded double of P (that is
`numerator / denominator` of the exact fraction in Python), and null for a system whose `t2` is undefined.

## Step 8. The degree-reversal twin NT2

Take the learned system's statements. Replace every degree x by 1.0 - x (a double; the subtraction is exact because every statement
degree lies in [0.5, 1]), keep every correctness flag, and compute the outcome of step 6 with B = 3 and tol = 1/20 on the
population of all statements. Write it as `nt2`.

## Step 9. Spearman

Per world: take the 8 sources in sorted order. x = the exact fractions d_s of `sources`, y = the doubles of `given_support`. Give
each list average ranks (ties receive the mean of their ranks, ranks start at 1) and take the Pearson correlation of the two rank
lists. If either list is constant (all ranks equal) the value is null. Write it as a JSON number (`spearman`). It is compared with
an absolute tolerance of 1e-9.

## Step 10. The per-world file

`<world_seed>.json` in the format of `OUTPUT_SCHEMA.json` ("per_world_file"):
`world_seed`, `sources`, `sources_c`, `learned` {`statements`, `t2`, `arms` {D, L, B2, B5, Z}}, `given` {the same}, `learned_c`
{`t2`}, `nt2`, `spearman`, `arm_s`, `arm_o`, `flat_profile`.

## The verdict table (once, over all test worlds)

Order the worlds by `draw_index`. Let T be the list of the learned `t2.outcome` values. Write `verdict_table.json` ("verdict_table_file"):

- **A row of counts** for a list of outcomes: `n_holds`, `n_fails`, `n_undefined` and `n_defined` = n_holds + n_fails. `wilson_lower`
  is null if n_defined = 0; otherwise the one-sided Wilson lower bound of n_holds / n_defined as an IEEE double, computed in this
  order with n = n_defined and z = 1.6448536269514722: p = n_holds / n; z2 = z * z; centre = p + z2 / (2 * n); spread = z *
  sqrt(p * (1 - p) / n + z2 / (4 * n * n)); bound = (centre - spread) / (1 + z2 / n). Write it as Python's `format(bound, ".3f")`.
  `holds` (arms only) = n_defined >= 16 and the unrounded bound >= 0.80.
- `t2`: the row for T, plus `verdict`: "INSUFFICIENT" if n_defined < 16; otherwise "HOLDS" if the unrounded bound >= 0.80, else
  "FAILS". `first_failing_world`: the `world_seed` of the world whose learned T-2 outcome is FAILS and whose `draw_index` is the
  smallest, or null if no world fails. (No `holds` field in `t2`.)
- `arms`: a row (with `holds`) for each of:
  - `R`: the given system's `t2` outcomes;
  - `D_learned`, `L_learned`, `B2_learned`, `B5_learned`, `Z_learned`: the learned system's `arms` outcomes; `D_given`, `L_given`,
    `B2_given`, `B5_given`, `Z_given`: the given system's;
  - `C`: the `learned_c` `t2` outcomes;
  - `U`: T with every "UNDEFINED" replaced by "FAILS" (so n_undefined = 0 and n_defined = the number of worlds);
  - `O`: the `arm_o` outcomes.
- `nt2`: `n_defined_t2` = the worlds where the learned T-2 outcome is not UNDEFINED; `n_nt2_holds_on_t2_defined` = among them, the
  worlds where the `nt2` outcome is "HOLDS"; `n_both_hold` = the worlds where both the learned T-2 outcome and the `nt2` outcome
  are "HOLDS".
- `pooled`: for `learned` and for `given`, a list of 3 entries (band 0, 1, 2 of the 3-band population of all statements), summed
  over ALL test worlds (undefined worlds included): `n` = the number of statements in the band, `wrong` = the number of them that
  are not correct, `error` = the fraction wrong / n "p/q", or null if n = 0.
- `flat`: for `learned` and for `given`, over the worlds where that system's `t2` outcome is not "UNDEFINED": `n_defined` = their
  number; `n_holds` = the number among them where that system's `t2` outcome is "HOLDS"; `sum_p` = the `repr` string of the correctly
  rounded double of the exact sum of their P of Step 7c (the sum of the exact fractions, not of the rounded doubles); `q95` = the
  smallest integer q such that the exact probability P(X <= q) is at least 95/100, X being the number of successes of independent
  trials whose success probabilities are those P (the exact distribution, by dynamic programming over the exact fractions); an
  integer; `n_statements` = the total number of statements of those worlds' populations and `n_wrong` = the number of them that are
  not correct; `pooled_error` = the fraction n_wrong / n_statements "p/q", null if n_statements is 0.
- `s`: over the worlds where the learned system's `t2` outcome is not "UNDEFINED": `n_defined_t2` = their number; `n_holds` = the
  number among them where it is "HOLDS"; `sum_h` = the exact sum of their h of `arm_s`, a fraction "p/q" (the uncorrected shares);
  `sum_u` = the total number of "UNDEFINED" among the 20 `outcomes` of `arm_s` of those worlds, an integer; `p_at_least` = the
  `repr` string of the correctly rounded double of the exact probability P(X >= n_holds), X being the number of successes of
  independent trials, one per those worlds, whose success probability is the corrected share (H + 1) / 21, H being the number of
  "HOLDS" among that world's 20 `outcomes` (the exact distribution; the correction counts the learned assignment as one of the
  draws, so a world with H = 0 or 20 does not decide the probability alone).
- `spearman`: over the worlds' Spearman values: `n_defined` = the number that are not null, `n_positive` = how many of them are
  greater than 0, `n_undefined` = the number that are null, `median` = the median of the defined values (the middle value for an
  odd count; the mean of the two middle values for an even count; null if none).

## What F3 does not cover

The estimator is not run on anything but `reports_derive` and `class_units`; you do not recompute the world, the validity, the PCM
fit, the row selection or the split (they are inputs). You write no field for the controls F1 to F5, for arm M1, for the counts of
contested statements and of atoms lost to ties, or for the density study.

## What you write

Into your own output folder, in exactly the format of `OUTPUT_SCHEMA.json`:
- `<world_seed>.json` for every input file;
- `verdict_table.json`.

Fractions are strings "p/q" in lowest terms (an integer n is "n/1", zero "0/1"). Degrees are `repr` strings of doubles. Do not write
any other JSON file into the folder.

## If something is unclear

Do not guess a convention. Write what you did in `NOTES.md` in your output folder and still write all files. The notes are read by
the Independent session, not by the comparison script. NOTES.md is reported with `F3_COMPARE.json` and changes nothing.
