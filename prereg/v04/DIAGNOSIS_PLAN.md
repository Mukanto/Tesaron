# Tesaron v0.4: diagnosis study D (plan, written before the study is run)

**Status: plan.** Written on 2026-11-29, before any code of the study exists and before any of its numbers are seen. It
is committed before the study runs. The study's code (`audit/v04/diagnosis.py`) and its output
(`prereg/v04/DIAGNOSIS_STUDY.json`) follow this plan. A change to the plan after the run is a deviation and is reported
as one.

- **Decision:** the author chose "diagnosis first" for v0.4 (2026-11-29). v0.2's and v0.3's verdicts stand; this study
  changes none of them.
- **Kind:** a design study, descriptive. It has no verdict. Its readings are fixed below so that the mechanism is not
  described after the numbers are seen. It informs the author's next choice: to change the system, to change the test,
  or to stop.
- **Consequence for v0.4's pre-registration:** this study reads T-1 outcomes and new_false values on development worlds
  and, as a labelled post-hoc check, on v0.3's test worlds. v0.4 will therefore not claim "no pilot". Its
  pre-registration will cite this study.

## 1. Why

In v0.3, T-1 failed (21 of 35 defined worlds hold). Three facts, checked in `SPEC.md`, suggest a mechanism, but none of
them shows it:
- a source with reliability ρ reports the wrong polarity with probability 1 − ρ (SPEC §3);
- the decoder treats every admitted interface fact as a crisp `OBSERVED` fact, and derives crisp `DERIVED` facts from
  it (SPEC §6, §7); the weakness of weak evidence is not carried into conclusions;
- the decoder is given the world's true rules, so a world-false conclusion can only be derived from a world-false
  premise (SPEC §8's assertions on H).

The study asks where the new false conclusions come from when α is lowered.

## 2. Definitions

Everything is at k = 0, where `verdict` equals `full` (the pass-1 closure). W(a) is the world value of atom a.

- **I(α):** the atoms whose encoded value at α is not U.
- **Initial facts F0(α):** the interface facts at α (SPEC §6).
- **Wrong initial fact:** (POS, a) with W(a) = F, or (NEG, a) with W(a) = T.
  - **Relation kind:** a is a relation atom. Its **sources at α** are the sources with a report of that polarity on a
    whose support degree is ≥ α.
  - **Class kind:** a is a class atom (always POS, since μ⁻ of a class unit is 0).
  - **Contested at α:** the encoded value of a at α is B (a correct fact on a is admitted as well).
- **False conclusion at α:** an atom a ∉ I(α) whose verdict at α is T or F and differs from W(a). The set is FC(α). Its
  size divided by n(α), the number of atoms ∉ I(α) with verdict T or F, is new_false(α) (SPEC §8; n(α) is v0.3's n_q).
- **Closure without a set X:** the pass-1 closure of F0(α) \ X, computed by the system's own evaluator.

**Attribution of one false conclusion a at α** (two counterfactual closures):
- without all wrong relation facts: does a stay false?
- without all wrong class facts: does a stay false?

This gives four classes: *relation only* (it disappears only when wrong relation facts are removed), *class only*,
*joint* (it disappears when either kind is removed), *redundant* (it disappears only when both kinds are removed).

**Soundness check:** the closure without all wrong facts must contain no false conclusion. Any exception is reported as
an anomaly, and the readings are marked as unreliable.

**A step from α_hi to α_lo** (α_hi > α_lo), for a pair of grid levels:
- **New false conclusions:** ΔFC = FC(α_lo) \ FC(α_hi).
- **Newly admitted wrong facts:** N = the wrong facts in F0(α_lo) \ F0(α_hi), split into relation and class kind.
- **Newly admitted sources:** the sources with α_lo ≤ ρ < α_hi.
- **Class of each a ∈ ΔFC:**
  - *new wrong evidence*: a is not false in the closure of F0(α_lo) \ N;
  - *enabled*: a is still false there. It then rests on wrong facts already admitted at α_hi, made effective by
    correct facts admitted at α_lo.
- **Within new wrong evidence,** the same two counterfactuals restricted to N: without N's relation facts, without N's
  class facts (the four classes above).
- **Lost false conclusions:** FC(α_hi) \ FC(α_lo), split into those that entered I at α_lo and those whose verdict
  became B. (By monotonicity no other case exists. The code checks it.)
- **Accounting identity**, checked on every step: |FC(α_lo)| = |FC(α_hi)| − |lost| + |ΔFC|.
- **Fan-out:** |new wrong evidence conclusions| / |N|, when |N| > 0.
- **Silence:** the share of N that is not contested at α_lo.

## 3. Worlds and pairs

- **Development worlds (main):** the v0.3 development sets of `audit/v03/seeds.py` with the development core:
  - 40 calibration worlds, the first 40 valid ones from seed 930100 upward (the development runner's calibration set),
    for a τ by Q-40 at (α₀ = 0.7, k = 0);
  - 50 test worlds, the first 50 valid ones from seed 930000 upward. These are the test worlds of v0.3's power study
    (whose 40 calibration draws were permutations, not this set).
- **Pairs read:**
  - **T-1 pairs:** every pair (p, q) of feasible k = 0 points under that τ with uncertainty(q) < uncertainty(p). A pair
    is **violating** if new_false(q) − new_false(p) > max(1/20, 1/n(q)) (v0.3's rule).
  - **All adjacent steps:** every pair of adjacent grid levels (0.95→0.90, …, 0.55→0.50) in every world, feasible or not.
- **v0.3 test worlds (post-hoc check):** the 50 test worlds of the v0.3 run, regenerated by the frozen code from the
  committed salt, with the run's main τ (`run/v03/TAU.json`). The same quantities, labelled as made after v0.3's
  results were known.

## 4. Readings, fixed before the run

Each reading is computed on the violating T-1 pairs of the development worlds, pooled (every new false conclusion of
every violating pair counts once per pair). The same readings are reported, as secondary, on all adjacent steps of the
development worlds and on the v0.3 test worlds.

| Id | Quantity | Reading |
|---|---|---|
| D-R1 | share of new false conclusions in class *new wrong evidence* (the rest is *enabled*) | ≥ 0.5: "mainly the wrong evidence that the lower α admits"; < 0.5: "mainly enablement of wrong evidence already admitted" |
| D-R2 | within *new wrong evidence*: the share that disappears without N's relation facts, and the share that disappears without N's class facts | each ≥ 0.5 is read as "driven by that kind"; both may be |
| D-R3 | silence: the share of newly admitted wrong facts that are not contested | ≥ 0.5: "mostly silent: the evidence at hand shows no conflict"; < 0.5: "mostly contested" |
| D-R4 | fan-out per violating pair: median, minimum, maximum | reported only |
| D-R5 | soundness check over every world and level | 0 exceptions expected; any exception is an anomaly |
| D-R6 | numerator and denominator of new_false at p and q, per violating pair | reported only |
| D-R7 | the lowest reliability among the newly admitted sources of each violating pair, and whether the pair admits a class fact | reported only |

Also reported, without a reading: the attribution classes of all false conclusions at every level (static), and the
number of violating pairs, defined worlds and worlds with at least one violating pair.

## 5. What each reading would mean (written before the run; options for the author, not decisions)

- **D-R1 "new wrong evidence" and D-R3 "silent":** lowering α admits wrong evidence that nothing in the evidence at hand
  contradicts, and the crisp decoder turns it into wrong conclusions. The levers left would be: not admitting it (the
  bounds), carrying its degree into the conclusions, or a different test of the thesis.
- **D-R1 "new wrong evidence" and D-R3 "contested":** the wrong evidence arrives with a visible conflict. Resolving
  conflicts by degree could matter.
- **D-R1 "enablement":** the problem is wrong evidence admitted at higher α (strong sources or class atoms) that new
  correct evidence activates. That is a different mechanism from the one in §1.
- **D-R2:** whether the relation channel (sources) or the class channel (overlap entities) drives it.
- **A different pattern on the v0.3 test worlds** from the development worlds would be reported as such. It would weaken
  any reading.

## 6. Conduct

- **Code:** `audit/v04/diagnosis.py`, new; it imports the frozen v0.3 code and changes nothing in `tesaron/`, `audit/`
  outside `audit/v04/`, or `tests/` outside new v0.4 test files. v0.3's manifest keeps verifying. Its `--coverage` walk
  will report the added files, as v0.2's would have after v0.3; this is expected.
- **Unit tests** (`tests/test_v04_diagnosis.py`) on small hand-made worlds: the four attribution classes, the step
  classes, the accounting identity, the soundness check, and that a planted wrong fact is attributed to its source.
- **Smoke test** (`--quick`, 3 worlds): it prints only that every quantity is defined and that the identity and
  soundness checks ran; no share or reading.
- **Full run:** one run, written to `prereg/v04/DIAGNOSIS_STUDY.json` with the code's SHA-256. The designer reads the
  readings only from that file.
