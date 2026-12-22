# Post-run recomputation (PRR) instructions — Tesaron v0.6

> Approved by the author on 2026-12-21 (part 3c-2, step A: decisions K1–K4, P1–P6, Q-A1 (a), Q-A2 (a)); corrected after the
> independent review K4 (PREREG v0.6 §9, the repair round); frozen with the pre-registration. The file keeps the name F3
> (author's decision K1; A48).

This text is given unchanged to the PRR agent, to every fresh agent started after an incomplete PRR, and, when a disagreement
must be resolved, to a second fresh agent (PREREG v0.6 §6.1). PRR is not the in-run control F3 of the §6.1 table: F3 compares
claim scores inside the run; PRR recomputes after the run.

You are the PRR agent. You recompute, from scratch and independently, the numbers that the run's verdict and its printed blocks
rest on: the attempt statuses, the eligibility of every attempt and the selection of the worlds; for every selected world the
fold split, the S-12 estimates, the claim scores, the component AUCs and the world values; the t statistic and the decision;
the mirror identity; the bootstrap lower bound; the component summaries; the equal arm E; the matched within-pair S arm and H3;
the H2 decomposition; and, when fewer than 30 worlds were selected, the partial-sample report. You write your results to files. A
frozen script (`audit/v06/f3/compare.py`) later compares them with the run's own numbers, field by field. You never see the
run's own numbers.

## 1. What you may use

- **The inputs:** the folder `inputs/` of your task folder, a copy of the run's `F3_INPUTS/` (section 3). Nothing else from
  the run. The run's `RESULTS.json`, `REPORT.txt`, `RUN_STATUS.json`, `WORLDS.json` and logs are not in your task folder; do
  not look for them.
- **The texts:** this file, `OUTPUT_SCHEMA.json` and `PREREG_v0.6.md`. Read §3, §4 and §6.1 of the PREREG for the meaning of
  the quantities. This text defines the computation; if it and the PREREG seem to differ, follow this text and write the point
  in `NOTES.md`.
- **Your own code.** Write it yourself. Do not import `tesaron`, `audit` or any other code of the project, and do not read any
  file outside your task folder.
- **Python with the standard library only:** `fractions`, `math`, `json`, `hashlib`, `itertools`, `functools`, `collections`,
  and for file access, text parsing and the command line `os`, `pathlib`, `glob`, `re` and `sys`. No NumPy, no `random`, no
  `statistics`, no `decimal`, no third-party package.

## 2. The trust boundary

Two kinds of things enter your computation. Keep them apart.

1. **Given inputs (inherited; you do not recompute them).** Their provenance is the run's; other checks guard it (the seed
   and chain checks of the run, and the post-run audit, which recomputes generation and validity). You check their form
   (section 3.6) and use them as they are:
   - whether an attempt's world was generated (`generation_failed`) and whether it passed validity (`invalid`, with the
     validity reason string);
   - the encoder's row selection: the `D_derive` report rows;
   - the shared PCM fit: the class units (status, μ⁺, μ⁻);
   - the reference truth value of every vocabulary atom (the source of the correctness labels);
   - the split permutation of every valid attempt and the bootstrap index array (the output of the run's random-number
     streams, given as data with their provenance);
   - the result of the in-run F6 check (`f6_ok`), which decides whether the S-dependent quantities exist (section 10).
2. **Recomputed results (your output).** Everything else: the fold assignment, the universes, the groups, the labels of the
   claims, eligibility, the attempt statuses `eligible` and `ineligible`, the selection, every estimate, score, AUC, world value,
   statistic, decision, summary, interval and count of section 6 to 12. None of these is in your inputs: you derive every one
   of them from the given inputs and the rules of this text.

## 3. The input folder

### 3.1 Files

- `MANIFEST.json`: `{"format": "tesaron-v0.6-prr-inputs-1", "files": {file name: SHA-256}}`, the SHA-256 being the lowercase
  hexadecimal digest of the file's bytes. It lists every other file of the folder.
- `RUN.json`: the constants of the run: `n_required` (30), `max_attempts` (64), `n_folds` (4), `alpha_e` ("0.7", the repr of
  a double), `t_crit` ("0x1.b2f9fd22b609ap+0", the hexadecimal form of the binary64 critical value), `bootstrap_replicates`
  (10000) and `f6_ok` (true or false).
- `attempt_NN.json`: one file per attempt the run made, NN the two-digit attempt index (00, 01, …), contiguous from 00.
- `BOOTSTRAP.json`: present only if the run selected `n_required` worlds.

### 3.2 An attempt file

Always: `attempt` (the index, an integer) and `stage_status`:
- `"generation_failed"`: nothing else (except `validity_reason`: null).
- `"invalid"`: `validity_reason`, a string. Nothing else.
- `"valid"`: the world passed generation and validity; `validity_reason` is null and the file holds:
  - `sources`: the 8 source names, sorted.
  - `vocabulary`: every vocabulary atom as text, `pred(arg1,arg2)` or `pred(arg)`, without spaces. A **class atom** is an atom
    whose predicate starts with "c"; every other atom is a **relation atom**.
  - `rules`: a list of rules `{"id", "head", "body"}`; a literal is `{"pred", "args", "channel"}` with channel "POS" or "NEG";
    an argument that starts with an upper-case letter is a variable, any other argument a constant.
  - `reports`: the `D_derive` report rows `{"row_id" (a string), "source", "atom" (text), "polarity" ("POS" reports the atom
    as true, "NEG" as false)}`. Only these rows take part; there are no other reports.
  - `class_units`: `{"atom", "status" ("OBSERVED" or "NOT_COMPUTED"), "mu_pos", "mu_neg"}`, the two degrees as the repr strings
    of doubles (parse them with `float`). A class atom that is not listed has no unit. A unit with status NOT_COMPUTED produces
    no fact.
  - `truth`: `{atom text: true or false}` for every vocabulary atom.
  - `split_permutation`: `{"provenance": {"role": "split", "attempt", "seed" (a decimal string)}, "values": [integers]}`.

### 3.3 The bootstrap file

`BOOTSTRAP.json`: `{"provenance": {"role": "bootstrap", "index": 0, "seed" (a decimal string)}, "n_rows": 10000, "n_cols": 30,
"rows": [10000 lists of 30 integers]}`. Row b is resample b of the selected worlds: entry k of the row is the position (0 to 29,
in selection order, section 6.4) of the world drawn k-th. Positions repeat (resampling is with replacement).

### 3.4 The seeds are provenance only

You never use a seed. The two arrays are data: you do not draw, regenerate or verify a random number, and you do not check
that an array follows from its seed (that step is not covered, section 14).

### 3.5 Text forms

- **Atom text:** `pred(a1,…,ak)`, exactly as in `vocabulary`.
- **Claim text:** the polarity, one space, the atom text: `"POS r2(e1,e3)"`, `"NEG c0(e4)"`.
- **Order of atoms:** by predicate, then by the argument list element by element (a list that is a prefix of a longer one comes
  first), every string compared by Unicode code point (Python's default string order).
- **Order of sources:** the order of `sources` (sorted by code point). "Source k" is the k-th source of this order, k = 0 … 7.
- **Order of row ids:** by code point.

### 3.6 The input checks

Before any computation, check and record in `INPUT_CHECKS.json` (section 15.2):
1. **manifest:** every file listed in `MANIFEST.json` exists, has the listed SHA-256, and the folder holds no other file than
   these and `MANIFEST.json`.
2. **attempt_files:** the attempt files are `attempt_00.json` … `attempt_{M-1}.json` with M ≤ `max_attempts`, each `attempt`
   field equal to its file index.
3. Per valid attempt:
   - **split_permutation:** `values` is a list of exactly n distinct integers 0 … n − 1, n being the number of relation atoms
     of the vocabulary, and the provenance role is "split" with the attempt's index;
   - **reports:** every report's atom is a relation atom of the vocabulary, every source is one of `sources`, the row ids are
     distinct;
   - **truth:** `truth` has exactly the vocabulary atoms as keys;
   - **rules:** every variable of a rule's head occurs in its body;
   - **sources:** exactly 8 distinct names, in sorted order.
4. **bootstrap:** if `BOOTSTRAP.json` is present, it has exactly 10000 rows of exactly 30 integers each, every integer between 0
   and 29, and the provenance role is "bootstrap" with index 0. Its presence must agree with your selection: present iff you
   selected `n_required` worlds (section 6.4).

A failed check does not stop you: compute everything you can and write both files. Name the failed check, the input file it
concerns and the attempt in `INPUT_CHECKS.json`.

## 4. Number conventions

- **Exact rationals.** Every AUC, macro-AUC, world value, mean, variance, median, quartile, proportion, difference, distance,
  z rank, bootstrap replicate and bound is an exact fraction (Python `fractions.Fraction`). Write it as the string `"p/q"` in
  lowest terms with q ≥ 1: an integer n is `"n/1"`, zero `"0/1"`, a negative value `"-p/q"`.
- **Doubles (IEEE binary64).** A double is written as the shortest decimal string that reads back as the same double (Python's
  `repr`): `"0.75"`, `"1.0"`, `"1e-05"`. An infinite t is written `"inf"` or `"-inf"`. NaN never occurs; if it does, it is an
  error of your code. A zero is written `"0.0"`, never `"-0.0"`.
- **The exact value of a double** x is the rational it represents exactly (`Fraction(x)`). Comparisons between doubles are
  exact comparisons of these values.
- **Only these double operations exist in PRR; each is rounded once, to nearest, ties to even:**
  1. float of an exact rational p/q: the double nearest to p/q (Python: `p / q` on integers, or `float(Fraction)`);
  2. the square root of a double (`math.sqrt`);
  3. the E-arm degree c = (x[3] + x[4]) / 2 (section 9): the sum of two doubles, rounded, then divided by 2, rounded;
  4. max, min and comparisons of doubles (exact).
  No other arithmetic on doubles is allowed, and no algebraic rewriting that changes this order.
- **p** is the only quantity computed by a numerical method (section 8.2); the list above does not bind the inner steps of that
  method.
- **Integers** are plain JSON integers. **Booleans** are JSON true/false. An undefined value is null.

## 5. Facts, closure and scores

- **Facts.** A fact is a triple (channel, pred, args): channel "POS" or "NEG", the atom's predicate and its argument list. A
  fact is a claim; its text is the claim text of section 3.5. The vocabulary restricts everything: a fact or a rule head whose
  atom is not a vocabulary atom is dropped.
- **Rule semantics.** A literal (channel, pred, args) is satisfied by the fact with the same channel and the atom obtained by
  substituting the variables. A NEG body literal needs a NEG fact; a NEG head adds a NEG fact (strong negation).
- **Ground instances.** For a set X of facts and a rule, a ground instance is a substitution of the rule's variables by
  constants under which every body literal is a fact of X and the head atom is a vocabulary atom: (head fact, list of body
  facts). The same head and body reached through different rules or substitutions are different instances.
- **Closure.** The closure of X is the least set that contains X and the head of every ground instance over it: repeat "add the
  head of every ground instance over the current set" until nothing is added. (Enumerate substitutions over the facts present,
  never over all entities.)
- **Initial degrees.** A degree map gives each initial fact a double > 0.
- **Scores (max–min fixed point).** For initial degrees I with closure K (the closure of the set of facts of I): every fact f of K
  starts at s(f) = I(f) if f is initial and 0.0 otherwise; then, for every ground instance (h, B) over K, s(h) becomes
  max(s(h), min of s(b) over B); repeat over all instances until no score changes. The result is the score of every claim of K.
  (Equivalently s(f) is the largest λ such that f is in the closure of the initial facts with degree ≥ λ, PREREG §3.1.) Only
  max and min of given doubles occur.

### 5.1 The units of one evaluation fold

For a degree map δ (a double > 0 for each source) and the evaluation reports R of a fold:
- **class channels:** for every class unit whose status is not NOT_COMPUTED and whose atom is a vocabulary atom: the fact (POS,
  atom) with degree μ⁺ if μ⁺ > 0.0, and the fact (NEG, atom) with degree μ⁻ if μ⁻ > 0.0;
- **relation channels:** for every (polarity, atom) reported in R: the fact (polarity, atom) with degree = the largest δ(s) over
  the sources s that report it in R.
These are the initial degrees I(δ, R). Since every δ(s) > 0, the set of initial facts, and so the closure, does not depend on
δ: it is the fold's **universe** U (section 6.2).

## 6. Step 1: the attempts and the selection

### 6.1 The fold split (every valid attempt)

Take the relation atoms of the vocabulary in the order of section 3.5: a_0, …, a_{n−1}. With `values` the split permutation,
the atom a_{values[j]} gets fold j mod 4, for j = 0 … n − 1. Every report goes to the fold of its atom. For fold f = 0 … 3: the
**evaluation reports** R_f are the reports of fold f; the **training reports** T_f are the reports of the three other folds.
Write `assignment`: {atom text: fold} for every relation atom.

### 6.2 Universe, groups and labels (every valid attempt, every fold)

- **Universe U_f:** the closure of the initial facts of section 5.1 with R = R_f.
- **Groups** (exactly one per claim of U_f, independent of every degree):
  - **OC:** a POS fact of a class atom whose class unit exists, has status OBSERVED and μ⁺ > 0.0;
  - **OR:** a fact of a relation atom with at least one report of the same polarity and atom in R_f;
  - **D:** every other claim.
- **Label:** (POS, a) is correct iff `truth[a]` is true; (NEG, a) is correct iff `truth[a]` is false.

Write per fold `claims`: {claim text: {"group", "correct"}} for every claim of U_f.

### 6.3 Eligibility (every valid attempt)

The attempt is **eligible** iff in every fold f each of OC, OR and D holds at least one correct and at least one wrong claim of
U_f. `failures`: the list of [fold, group] that lack a correct or a wrong claim, by fold, then in the order OC, OR, D (empty for
an eligible attempt).

### 6.4 Statuses, selection and the stop rule

Go through the attempts in index order. The status of an attempt is `generation_failed` or `invalid` from its file, otherwise
`eligible` or `ineligible` by section 6.3. The **selected worlds** are the first `n_required` eligible attempts, in attempt order;
their positions 0, 1, … in this order are the **selection order**.
- `n_attempts` = the number of attempt files; `n_eligible` = the number of selected worlds; `counts` = the number of attempts with
  each of the four statuses.
- `stop_rule_holds` is true iff either the n_required-th eligible attempt is the last attempt file, or fewer than `n_required`
  attempts are eligible and `n_attempts` = `max_attempts`.
- **Outcome:** with `n_required` selected worlds: `"supported"` if the decision of section 7.3 rejects, else `"not_supported"`;
  with fewer: `"not_enough_eligible_worlds"`. (PRR never sees an invalid run.)

## 7. Step 2: the learned arm L of a selected world (every fold)

### 7.1 S-12 on the training folds (SPEC_v0.5 S-12)

With T = T_f:
1. **Evidence F:** the report facts (polarity, atom) of T, plus the **class facts**: (POS, atom) for every class unit with status
   OBSERVED and μ⁺ ≥ α_e (a double comparison, equality counts; α_e = float("0.7")).
2. **Supply count** of a fact of F: the number of reports of T that give it, plus 1 if it is a class fact.
3. **Conflict atoms** C(X): the atoms that have both a POS and a NEG fact in the closure of X.
4. **Implicated:** a report of T is implicated iff the supply count of its fact is 1 and C(F minus that fact) differs from C(F)
   (one closure per such report).
5. For each source s: n_s = its reports in T, c_s = its implicated reports, d_s = (n_s − c_s + 1)/(n_s + 2), exact.
6. The degree of s in arm L: δ_L(s) = float(d_s).

Write `s12`: `sources` {source: {"n_s", "c_s", "d_s", "degree"}} and `implicated` (the implicated row ids in code-point order).

### 7.2 Scores and AUCs

- **Scores:** the max–min scores of section 5 with I(δ_L, R_f). Their claim set must equal U_f and every score must be > 0.0;
  if not, write the attempt and fold in `NOTES.md` and go on.
- **AUC of a component g:** over the correct claims c and the wrong claims w of g in U_f: `wins` = the number of pairs (c, w)
  with s(c) > s(w), `ties` = the number with s(c) = s(w), `n_correct`, `n_wrong`; AUC = (2·wins + ties)/(2·n_correct·n_wrong),
  exact; null if n_correct or n_wrong is 0 (never 1/2).
- **Fold macro-AUC:** (AUC_OC + AUC_OR + AUC_D)/3, exact; null if a component is null.
- **World value:** M_L = (sum of the four fold macros)/4. **World components:** for each g, (sum of the four folds' AUC_g)/4.

## 8. Step 3: H1, the mirror identity and the bootstrap

### 8.1 The statistic (only with `n_required` selected worlds)

With v_0 … v_{N−1} the world values M_L of the selected worlds in selection order (N = 30):
- `n` = N, `df` = N − 1, `mean` = (Σ v)/N, `variance` = Σ (v − mean)² / (N − 1), all exact.
- `degenerate` = (variance = 0), decided exactly.
- **Not degenerate:** `t_squared` = N·(mean − 1/2)²/variance (exact); t = math.sqrt(float(t_squared)), negated if mean < 1/2.
- **Degenerate:** `t_squared` = null; t = +inf if mean > 1/2, −inf if mean < 1/2, 0.0 if mean = 1/2.

### 8.2 p

p = P(T_df ≥ t) for Student's t with df degrees of freedom, from the unrounded t. Degenerate: p = 0.0 for t = +inf, 1.0 for
t = −inf, 0.5 for t = 0.0. Otherwise use any method that is mathematically equal to the upper tail and accurate for every t,
also very near 0. For example, with the regularized incomplete beta function I:
- |t| ≤ 1: with y = t²/(df + t²), computed in this form and never as 1 − df/(df + t²): p = ½ − ½·I_y(½, df/2) for t > 0 and
  p = ½ + ½·I_y(½, df/2) for t < 0;
- |t| > 1: with x = df/(df + t²): p = ½·I_x(df/2, ½) for t > 0 and p = 1 − ½·I_x(df/2, ½) for t < 0.

The second form alone is not enough: near t = 0 the double x is almost 1, the small difference 1 − x is lost, and p is wrong by
more than the tolerance. The absolute error of p must be far below 10⁻¹²: the comparison allows an absolute difference of at
most 10⁻¹² (PREREG §6.1), and p is the only field with a tolerance. p is finite and lies in [0, 1]. The decision never uses p.

### 8.3 The decision

The critical value is the double C = float.fromhex("0x1.b2f9fd22b609ap+0"), taken as its exact rational value
3826093921775693/2251799813685248. Degenerate: reject iff mean > 1/2. Otherwise: reject iff mean > 1/2 and t_squared ≥ C²
(exact). Write `crit` as the string `"0x1.b2f9fd22b609ap+0"`.

### 8.4 The mirror identity (every selected world)

For every fold and component, replace every score s by 1 − s, an exact rational (1 minus the exact value of the double), and
compute the reversed AUC from the reversed scores (section 7.2), the reversed fold macro and the reversed world value M_rev.
- `status`: "PASS" iff every reversed AUC equals 1 − AUC (null iff the AUC is null), every reversed macro equals 1 − macro,
  every M_rev equals 1 − M_L, and, with `n_required` selected worlds, t_rev = −t as doubles (+inf with −inf, 0.0 with 0.0);
  "FAIL" otherwise; "NOT_EVALUABLE" with no selected world.
- `t_rev`: with `n_required` selected worlds, the t of section 8.1 computed from the M_rev values (written like t); null
  otherwise.

### 8.5 The bootstrap (only with `n_required` selected worlds and `BOOTSTRAP.json`)

For row b of the index array, the replicate is (Σ_k v_{row[k]})/30, exact, v in selection order. Sort the 10,000 replicates
ascending (1-based, no interpolation): `lower_bound` = the 500th. `discordant` = ((lower_bound > 1/2) ≠ reject).

**No usable array.** If you selected `n_required` worlds and `BOOTSTRAP.json` is absent, or does not hold 10,000 rows of 30
integers between 0 and 29, write null for `bootstrap` and for `h2.intervals` (section 11), record the failed check (section 3.6,
item 4) and compute everything else.

## 9. Step 4: the equal arm E (every selected world, every fold)

Let x[0] ≤ … ≤ x[7] be the eight doubles δ_L(s) sorted ascending. The common degree is c = (x[3] + x[4]) / 2 in binary64 (the sum
rounded once, then the division by 2 rounded once). Every source gets c. Compute the scores with I(c, R_f), the component AUCs
and the macro as in section 7.2, and over the four folds M_E and the E world components.

## 10. Step 5: the S arm and H3 (only if `f6_ok` is true)

If `f6_ok` is false, compute nothing of this section: every S field, every H3 field, ΔH3, ΔHeterogeneity and their summaries,
the identity of the means and the ΔHeterogeneity interval are null (or absent where the schema says so). ΔH2 and its interval
are computed. PRR does not recompute F6 and does not judge it.

### 10.1 The key features of a fold (sources in the order of section 3.5)

- n_s = the number of reports of s in T_f.
- M_s = the number of reports of s in T_f whose fact has supply count 1 in the evidence of section 7.1 (class facts counted).
- **At-one degrees** for a map σ: the initial facts of section 5.1 with R = R_f, but every class channel with a positive degree
  at 1.0, and every relation fact at the largest σ(s) over its reporters in R_f.
- base = the scores with σ = 1.0 for every source. For each source s, low_s = the scores with σ(s) = 0.5 and 1.0 for every other
  source (their claim sets must equal U_f). kOR_s and kD_s = the number of claims of OR and of D with low_s(claim) < base(claim).
- rOC_s: the rule with id "R1" (there must be exactly one); take every ground instance of it over U_f whose head is an OC claim;
  it has exactly one body fact of a relation atom, its premise; the premise's reporters are the sources with a report of the
  same polarity and atom in R_f. If they are exactly one source s, the head counts for s. rOC_s = the number of distinct heads
  counted for s.

Write `features`: {"M", "n", "rOC", "kOR", "kD"}, each a list of 8 integers in source order.

### 10.2 The matching

- **z ranks:** for each feature, the average rank of each source (1-based: the number of values smaller than the source's
  value, plus (the number of values equal to it, its own included, + 1)/2), then z = (rank − 1)/7, exact. A constant feature
  gives 1/2 to every source.
- **Distance:** d(s, t) = ¼|z_M,s − z_M,t| + ¼|z_n,s − z_n,t| + ⅙|z_rOC,s − z_rOC,t| + ⅙|z_kOR,s − z_kOR,t| + ⅙|z_kD,s −
  z_kD,t|, exact.
- **Canonical order of the 105 perfect matchings:** the lowest unpaired source is paired with each higher unpaired source in
  increasing order, and the rest is matched in the same way, depth first. The pairs of a matching are listed in the order they
  were formed.
- **The matching:** the first matching in this order whose total distance (the sum of its four pair distances) is the smallest.

Write `matching` (4 pairs of source names, in formation order, the lower source first), `pair_distances` (the 4 distances in
the same order) and `total_distance`.

### 10.3 The 16 permutations and the S arm

For choice c = 0 … 15: pair j of the matching (j = 0 … 3) is swapped iff bit j of c is set (bit 0 is the least significant;
c = 0 is the identity). In a swapped pair the two sources exchange their degrees δ_L; all other sources keep theirs. Compute the
scores of the fold with these degrees (I(δ_c, R_f); the claim set must equal U_f), the component AUCs and the macro.
`permutations`: the 16 entries {"OC", "OR", "D", "macro"} in the order of c. `mean`: the exact mean over the 16 of each
component AUC and of the macro.

### 10.4 Per world

M_S = (sum of the four folds' `mean.macro`)/4; S world components = (sum of the four folds' `mean.g`)/4;
`delta_h3` = {"macro": M_L − M_S, g: L world component g − S world component g}.

## 11. Step 6: H2

Per selected world and level (macro: the world values; OC, OR, D: the world components):
ΔH2 = L − E, ΔH3 = L − S, ΔHeterogeneity = S − E, exact (`"H2"`, `"H3"`, `"Het"`). If `f6_ok` is false, only ΔH2; H3 and Het
are null.
- **Summaries** (section 12) over the selected worlds, per level and quantity.
- **Identity of the means** (only if `f6_ok` is true and at least one world is selected): per level, true iff the mean of ΔH2
  equals the mean of ΔH3 plus the mean of ΔHeterogeneity, exactly.
- **Intervals** (only with `n_required` selected worlds and a usable `BOOTSTRAP.json`; otherwise null): with the same rows as section 8.5 applied to the
  worlds' macro ΔH2 (and, if `f6_ok` is true, macro ΔHeterogeneity): the replicates sorted ascending, the pair (250th, 9750th).
  None per component and none for ΔH3.

## 12. Summary statistics (PREREG §4, U4)

For a list of exact values: sort ascending; `n`; `mean` = exact sum / n; `variance` = Σ(x − mean)²/(n − 1) (exact; n ≥ 2);
`sd` = math.sqrt(float(variance)) (a double); `median` = the middle value for odd n, the mean of the two middle values for even
n; with h = (n + 1) // 2 (integer division), `q1` = the median of the first h sorted values and `q3` = the median of the last h
(n = 30: the 8th and the 23rd value). n = 0: every field but n is null. n = 1: variance and sd are null; mean, median, q1 and
q3 equal the value.

- **Block 3 (`components`):** for OC, OR and D, the summary of the L world components over the selected worlds.
- **H3 (`h3`):** the summaries of `delta_h3` over the selected worlds for macro, OC, OR and D.

## 13. Step 7: the partial-sample report (only with fewer than `n_required` selected worlds)

- `eligibility_rate` = n_eligible / n_attempts, exact (null if n_attempts = 0).
- `validity_reasons`: {validity reason: the number of invalid attempts with it}.
- `ineligible_components`: for each of OC, OR and D, the number of ineligible attempts whose `failures` contain that group at
  least once.
- **Contested atoms (L arm only)**, per selected world: in each fold, an atom a is contested if both (POS, a) and (NEG, a) are
  in U_f; its type is "D|OC" if their groups are D and OC, "D|OR" if D and OR (in either polarity); any other pair of groups is
  not counted. An atom of one of the two types whose two claims have the same label is left out and counted in
  `n_inconsistent` (the four folds together). Every other atom of the two types contributes 1 if the correct claim's L score is
  higher than the wrong claim's, 1/2 if equal, 0 if lower. Pool the four folds:
  per type, `n_atoms` = the number of contributing atoms and `proportion` = (sum of contributions)/n_atoms (exact), null if
  n_atoms = 0.
- `partial.contested`: per type, `summary` (section 12) over the worlds with a non-null proportion, and `n_evaluable` = their
  number.

With `n_required` selected worlds these fields are null: the contested atoms are then part of the "Further descriptive
analyses", which PRR does not cover.

## 14. What PRR does not compute

Do not compute, draw or write anything for:
- **seed derivation** and the step from a seed to a random array (NumPy's PCG64 `permutation` and `integers`): the two arrays
  are given;
- **world generation and validity:** `generation_failed`, `invalid` and the validity reason strings are given (the post-run
  audit recomputes them);
- **the encoder's PCM fit and row selection:** the class units and the `D_derive` rows are given;
- **the controls F1–F8 of the run**, F6 and its fixture included: `f6_ok` is given and never recomputed;
- **the Further descriptive analyses** (PREREG §3.3 after H2): the E_min and E_max arms, the in-sample arm, the
  true-reliability arm, the pooled AUC, the source-path-sensitive and assignment-sensitive subsets, the safety wall, the
  ≥ 5/≥ 5 sensitivity, T-2 in all its forms, and the contested atoms in a run with `n_required` selected worlds;
- **the structure reports**, the second-best matching distance and the number of matchings included;
- **the Interpretation section** (the H1 × T-2 row), HB, the K0 diagnostic and every text block without a computed value;
- **the printed form:** the rounding to three, two or four decimals, the "p < 0.0001" form and the wording of the fixed
  sentences (the post-run audit reads them against §4 and the run's `RESULTS.json`);
- **an invalid run** (outcome 1): it has no inputs for PRR.

Do not round any value, do not render any sentence, and do not compute a quantity this text does not ask for.

## 15. What you write

Into your own output folder `output/`:

### 15.1 `PRR_RESULT.json`

One JSON object in exactly the format of `OUTPUT_SCHEMA.json` (`prr_result_file`), with:
- `format`: "tesaron-v0.6-prr-result-1";
- `inputs_manifest_sha256`: the SHA-256 of the bytes of `MANIFEST.json`;
- `f6_ok`: the value of `RUN.json`;
- `attempts` (section 6), `selection` and `outcome` (6.4);
- `worlds`: one entry per selected world, in selection order (sections 7 to 11 and 13);
- `h1` (8.1–8.3; null with fewer than `n_required` worlds), `mirror` (8.4), `bootstrap` (8.5; null with fewer, or
  without a usable array), `components` (12), `h3` (12; null if `f6_ok` is false), `h2` (11), `partial` (13; null with `n_required` worlds).

### 15.2 `INPUT_CHECKS.json`

In the format `input_checks_file`: the SHA-256 of `MANIFEST.json`, and every check of section 3.6 with true or false and, for a
false one, the input file, the attempt and a short reason. The list is complete: `manifest`, `attempt_files` and `bootstrap`, and
for every valid attempt `split_permutation`, `reports`, `truth`, `rules` and `sources`; one entry for a check that passes, and one
entry per file concerned for a check that fails. A record with a missing entry counts as no record. These checks are not compared
with the run; a failed one is examined by the Independent session (PREREG §6.1).

### 15.3 Nothing else

Write no other JSON file. The run's `RESULTS.json` has the same format as your `PRR_RESULT.json`; the script compares them
exactly, field by field, at every depth, except p (section 8.2).

## 16. If something is unclear

Do not guess a convention. Write what you did in `NOTES.md` in your output folder and still write both JSON files. The notes are
read by the Independent session, not by the comparison script, and change nothing by themselves.
