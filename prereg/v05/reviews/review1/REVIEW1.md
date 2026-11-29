# Blind review 1: Tesaron v0.5 pre-registration (draft 2) and code

**Counts:** 1 blocking, 5 major, 12 minor (18 findings).

Blindness: I computed no correctness of any statement, no band error, no T-2, arm, twin or HOLDS count, and no comparison
of learned degrees with true reliabilities on any v0.5 world. One exception was outside my control and is reported in
R1-4: the v0.5 test suite, which I ran as allowed, computes such a comparison internally into temporary files. I did not
open them, and the temporary folder was empty afterwards. All analyses on development worlds below are truth-free:
degrees, bands, statement counts, report counts. The flat-error figures use synthetic flags only. Commands are in the
appendix.

---

## Blocking

### R1-1. T-2 cannot tell learned degrees from the system's structure; a HOLDS is expected whatever the source degrees are

- **Passage.**
  - §2, "The tautology question": "**T-2 is not decided by definition.** The estimator never sees the truth or the
    reliabilities".
  - The expected-verdict paragraph: "Whether the system can learn its own degrees from rule conflicts is the open part."
  - §4 HOLDS wording: "… with source degrees learned from consistency with the rules."
  - §4 meaning row 1: "With source degrees learned from rule consistency, the system's more confident statements are not
    less accurate …".
- **Reason.** Three mechanisms order correctness by degree for *any* assignment of degrees to sources. They need no
  learning.
  1. **Max over agreeing reporters.**
     - A relation unit's degree is the max over its reporting sources (A-2).
     - By the generator, a true base fact has about 3.4 `D_derive` reporters and a false atom about 0.13 (§2's own
       numbers). Agreement therefore marks truth.
     - With any distinct source degrees, the max over several reporters is larger than a single draw. So degree rises
       with agreement, and agreement means correct.
     - Truth-free check on development worlds 930000–930019 (m = 4), observed relation statements: the Spearman
       correlation between a statement's degree and the number of reports on its side is 0.428 (median; range
       0.32–0.52) with the learned d_s. It is **0.412** (0.30–0.53) when the same d_s values are randomly permuted among
       the sources.
     - Multi-reporter statements exceed single-reporter ones in mean degree by 0.049 (learned) and 0.046 (permuted).
     - The link is structural. Which source got which learned degree hardly matters to it.
  2. **Min over premises.**
     - Derived statements are about half of the population: median 151 of 330 statements per world, truth-free.
     - Their degree is the min over their premises. A min over more premises is lower for any degrees.
     - More premises means more chances that one of them is wrong. A false conclusion needs a false premise (v0.4 D-R5:
       0 soundness exceptions).
  3. **Class typicalities.** §2 itself calls them "ordered by construction". The estimator does not touch them.

  The design reasons about these mechanisms only for the reference arm. No arm separates "the estimator learned
  something" from "the system's structure orders correctness". So a HOLDS cannot answer the question the pre-registration
  calls the open part. Yet the HOLDS sentence and the meaning table attribute the ordering to the learned degrees.

  Two places require exactly this and the draft does not answer them: the protocol's checklist item "Directional
  hypotheses are identified: generic unmodelled error does not by itself produce the predicted direction", and rule 15
  ("Add an arm that separates the named cause").

  The control is feasible and informative. Permuting the learned d_s among the sources moves about half of the
  statements to another band: the share in the same band is 0.46–0.53 (median over 20 development worlds) for reversed,
  equal and permuted degrees. So such an arm differs from T-2 and is not a copy of it.
- **Fix.** Add the control in stage-2 code (`runner/arms.py`, `runner/pipeline.py`), so that the stage-1 files whose
  hashes the density study records stay unchanged.
  - **Arm S (shuffled source degrees).**
    - On every test world, use K = 20 random permutations of the 8 learned d_s values over the 8 sources. Seed them from
      the salted role `perm`, which `audit/v03/seeds.py` already defines (for example i = 20·draw + k).
    - Re-encode with each permutation and compute T-2.
    - Report h_w (the share of the K permutations that HOLD) and Σ_w h_w over the defined worlds.
  - **Arm E (equal degrees).** Give every source the median learned d_s.
  - **A pre-registered rule that ties the reading to S.** For example: the attribution in the HOLDS sentence ("with
    source degrees learned from consistency with the rules") and meaning row 1 are printed only if n_holds exceeds Σ h_w
    by a one-sided 5% test. The test could be a Poisson-binomial test of n_holds against the h_w, or a paired sign test
    over worlds. Otherwise the sentence says that the same ordering appears with the learned degrees assigned to sources
    at random.
  - **Or** make the comparison of the learned system with S the primary test.
  - **Text.** Add S and E to §3.4, §4, §5 (a new interpretation: "the ordering comes from what the estimator learned"
    against "from the system's structure") and §6.1/F3 (instructions, schema and compare map).
  - In §2, list mechanisms 1–3 under the tautology question.

---

## Major

### R1-2. In-sample circularity: a blamed report lowers its own statement's degree

- **Passage.** PLAN §2: "Counterfactual per report … A report is blamed only if a conflict depends on it". The
  population is all statements built from the same `D_derive` reports (§3.1).
- **Reason.** The same reports set the source degrees and are then scored. A conflict implies a false premise (the
  decoder has the true rules), so implicated reports are enriched in wrong reports. Each implicated report lowers its own
  source's d_s, and with it its own statement. That puts wrong statements into lower bands mechanically, even in a world
  where all sources were equally reliable.
  - Truth-free on development worlds 930000–930019: median 39 implicated reports per world.
  - A median of 15.5 observed statements per world have an implicated report on their own side. That is about 4% of all
    statements and about 10% of the observed relation statements.
  - Derived statements that rest on blamed reports come on top of these.
  - The text does not mention this in-sample use.
- **Fix.**
  - Add a no-verdict arm O (own blame removed): report r of source s gets d_s^(−r) = (n_s − c_s + [r implicated]) /
    (n_s + 1), that is S-12 with r left out of its source's counts. A relation unit's μ⁺ and μ⁻ are the max of these
    per-report degrees; everything else is as in T-2.
  - Report O next to T-2 (learned), and add it to F3.
  - State in §2 that the learned degrees are evaluated in-sample, and list self-blame among the factors toward HOLDS.

### R1-3. The per-world rule passes a flat error profile when errors are rare; the aggregate then measures noise, not ordering

- **Passage.**
  - §2, "Where the error is nearly flat across bands, a world fails often".
  - §6.3, "T-2's power to reject a flat error profile lies in the aggregate rule (§3.3)".
  - §4, the qualifier "the detector did not separate on <m> worlds".
- **Reason.** "Not less often correct, within 1/20" is met by a flat profile. Whether sampling noise then makes a world
  fail depends on the base error rate p, which nobody knows before the run.
  - I took the 100 band-size triples of the density study (m = 4, learned) and drew synthetic flags, wrong with
    probability p independent of degree. The per-world HOLDS rate r and the chance that the aggregate HOLDS at 50
    defined worlds were:

    | p | r | P(aggregate HOLDS) |
    |---|---|---|
    | 0.02 | 0.99 | 1.00 |
    | 0.05 | 0.93 | 0.86 |
    | 0.08 | 0.85 | 0.19 |
    | 0.10 | 0.80 | 0.04 |
    | 0.15 | 0.74 | 0.004 |

  - So below roughly 8% statement error, T-2 HOLDS with degrees that carry no information at all.
  - The twin catches this only as a parenthesis. It does not change the verdict or the meaning text.
  - Band sizes are also very uneven because of ties, for example 53/148/98 and 90/322/236 on development worlds. This
    changes the noise from world to world.
- **Fix.**
  - **Pre-register a flat-profile benchmark,** computed after the run from each world's band sizes and its number of
    wrong statements: P_w = P(HOLDS) when the wrong statements are spread over the statements at random (an exact
    multivariate hypergeometric sum, which F3 can recompute).
  - Report Σ_w P_w next to n_holds, and print the pooled base error of each system next to the verdict.
  - **Make the reading depend on it.** If n_holds does not exceed the one-sided 95% Poisson-binomial quantile of the
    P_w, the HOLDS sentence is followed by "the observed ordering is not distinguishable from a flat error profile at
    this error rate", and meaning row 1 is not printed.
  - Either give the twin count a threshold with the same effect, or replace it by the benchmark.
  - Correct the two sentences quoted above: they hold only for base errors above about 0.1.

### R1-4. The v0.5 test suite computes learned-versus-true-reliability Spearman values on development worlds ("no pilot" broken)

- **Passage.**
  - §2, "No pilot": "nobody computes, reads, prints, stores or reports … an estimator-versus-reliability comparison on
    any v0.5 world, development worlds included".
  - §2, plan/spec/code row: "… never correctness".
- **Reason.**
  - `tests/test_v05s2_common.py:50–62` (`make_run`) runs `run_v05.run_test` on development worlds 930000 and 930001
    with a synthetic truth function.
  - However, `world_result` calls `pipeline.spearman_of(work)` (`audit/v05/runner/pipeline.py:92–98`). That function
    reads `work.context.support`, the true reliabilities, whatever truth function is passed. The real Spearman values
    and their median are written into the temporary `PER_WORLD.json` and `VERDICTS.json`.
  - `tests/test_v05s2_run.py` uses the same path with n_test = 1 and 2.
  - The test F3 agent computes the same value again from the real `given_support` (`tests/test_v05s2_f3.py:220`), and
    the compare script checks that the two agree.
  - The designer's 895-test run therefore computed and stored these values, and so did my run of the v0.5 tests. Nothing
    was printed, and the temporary folder was empty after my run.
- **Fix.**
  - Give `spearman_of` the reliabilities as an argument that only the real runner passes, or run the end-to-end tests
    with a synthetic `replace(context, support=…)`.
  - Overwrite `given_support` in the F3 inputs with synthetic values before the test agent runs.
  - Add a test that fails if a test path compares d_s with a world's true reliabilities (for example a sentinel support).
  - Amend §2 to disclose what was computed, on which worlds, and that nobody read it, if that is so.

### R1-5. The gate is FALSIFIABLE because the malformed-input rule refuses the vacuity probes, not because of the claim

- **Passage.** §6.3: "Malformed input is not judged: the judge returns FAILS when a degree lies outside (0, 1] or a flag is
  not 0 or 1 … Without this rule the gate's noise probe found T-2 not falsifiable". The code is
  `audit/v05/gate/common.py:114–139`.
- **Reason.**
  - K5's noise probe draws N(0, 1) degrees and flags. Its zero probe sets degrees to 0. `well_formed` rejects both, so
    in `t2.cert.json` noise and zeros hold 0 of 100 for that reason alone.
  - Without the rule, the zero probe would abstain (one tie group) and the noise probe would hold about 0.6.
  - GATE.md lists exactly this as a known weakness ("A criterion written to recognise the generic probes … can evade
    K5").
  - The certificate's vacuity check is therefore passed by a domain filter. The real weakness of the per-world criterion
    against an in-domain flat profile (R1-3) is not tested anywhere.
- **Fix.**
  - Declare an in-domain `null` world in `t2_study.py`: plus's real degrees, with flags wrong at a fixed rate
    independent of degree (for example two null worlds, at 0.05 and 0.15). Then K5_HOLDS_ON_NULL tests the claim inside
    the domain.
  - Add a criterion that judges the aggregate rule (50 sampled development band structures, the Wilson bound with the
    16-world minimum), so that the gate certifies the rule that carries the verdict.
  - Say in §6.3 that noise and zeros are refused by the domain check. If the per-world criterion fails against a
    low-rate null, record that in the certificate; do not filter it out.

### R1-6. The fixed wording and the meaning table claim more than the rule shows

- **Passage.** §4 meaning table (and `audit/v05/runner/report.py:55–67`, `:138`):
  - "not demonstrated | holds: … the system cannot learn them from rule conflicts here";
  - "not demonstrated | fails: Ordering fails even with the given degrees";
  - "HOLDS | fails: Learned degrees order better than true reliabilities".
  - Also the Spearman sentence: "(descriptive, computed after the verdict)".
- **Reason.**
  - "Cannot learn" and "fails" contradict the draft's own rule that a FAILS "does not show that the per-world rate is
    below 0.80".
  - "R fails" in the table is in fact "R did not reach the bound". The code also maps R with fewer than 16 defined
    worlds to the same row.
  - "Order better" is a comparative claim, but no paired comparison of learned against R was pre-registered.
  - In the code, the Spearman value is computed in `world_result` before `build_verdicts`, not after the verdict.
- **Fix.**
  - Reword in the not-demonstrated language. For example, row 2: "Ordering holds with the given degrees; with the
    learned degrees it was not demonstrated here. This does not show that the system cannot learn its degrees."
  - Row 3: "Ordering was demonstrated with neither the learned nor the given degrees."
  - Row 4: "T-2 holds with the learned degrees; with the given degrees it was not demonstrated. No comparison of the
    two was pre-registered."
  - Add a row for R insufficient.
  - Either pre-register a paired test (for example McNemar on the per-world outcomes) or drop the comparative claim.
  - Drop "computed after the verdict", or compute the Spearman values after `build_verdicts`.
  - Together with R1-1, remove the attribution to learned degrees from the HOLDS sentence unless arm S separates.

---

## Minor

### R1-7. §2's account of what was known is incomplete in three places

- **Passage.** §2: the factors list, the "plan, spec, code" row, and the density row. PLAN §0: "No v0.5 world reuses a
  seed of v0.3, D or P".
- **Reason.**
  1. **The factors toward FAILS omit the most direct prior evidence about a conflict-based learner.**
     - P-R1: only 0.215 of newly admitted wrong facts take part in a conflict.
     - P-R4: the conflict cut removed about two correct facts for every wrong one.
     - v0.4's own inference: "any decoder that detects wrong evidence through conflicts is limited to the exposed fifth".
     - P is listed in the table, but not as a factor.
  2. **The development worlds reuse earlier seeds.**
     - The development worlds 930000+ (smoke test, gate, tests) use v0.3's development seeds and encoder seeds.
     - q enters only report generation, so they have the same rules, truth, classes and features as the worlds whose
       facts Study D read. Only the reports differ.
     - PLAN's sentence is therefore false for the development worlds.
  3. **Two rows are out of date or ambiguous.**
     - The "plan, spec, code" row describes only the stage-1 tests. Stage-2 tests run at m = 4 with synthetic truth (and
       see R1-4).
     - "a smallest band of median 102 (minimum 53)" is the learned system's figure. The given system's is 98.5
       (minimum 64).
- **Fix.**
  - Add P-R1, P-R4 and the v0.4 inference to the factors toward FAILS, and the mechanisms of R1-1 and R1-2 to the
    factors toward HOLDS.
  - Correct or qualify the PLAN sentence in §2 or §10, or move the development worlds to a fresh range.
  - Update the two rows.

### R1-8. F5 checks the decoder only at the 10 grid levels; statement degrees lie between them

- **Passage.** §6.1 F5, "for each grid α (0.95, …, 0.50)"; `audit/v05/runner/controls.py:225–239`.
- **Reason.**
  - S-14 and §1 claim that a statement's degree is the highest α at which the unchanged decoder still makes it.
  - The degrees are d_s fractions and typicalities, which are off-grid.
  - The claim holds in theory: the closure at α equals the closure at the smallest initial degree ≥ α, so POS is in
    the closure iff s⁺ ≥ α. But F5 never runs the decoder at a statement's own degree.
- **Fix.** Run F5 at every distinct initial degree ≥ 0.50 and at `math.nextafter(t, 2)` for each, in both systems (about
  25 levels per world).

### R1-9. Contested atoms and ties are handled silently

- **Passage.** S-14 statement rule: "(T, s⁺) if s⁺ > s⁻ …"; `audit/v05/statements.py:96–102`.
- **Reason.**
  - When both channels survive, the statement takes degree s⁺ whatever s⁻ is. Truth-free: a median of 34.5 such
    statements per development world, about 10% of the population.
  - Tied learned d_s (on 23 of 100 density worlds) make s⁺ = s⁻ on some contested atoms and remove their statements.
    Continuous reliabilities almost never do. The populations of the two systems therefore differ in a structured way.
- **Fix.**
  - State the rule for contested atoms in §3.1.
  - Report per system the number of contested statements and of atoms lost to ties (truth-free).
  - Optionally add a no-verdict arm without contested atoms.

### R1-10. A one-line pilot path exists

- **Passage.** `audit/v05/runner/run_v05.py:255–259` and `:306–307`: `run_test(…, sd=None, truth_of=default_truth_of, …)`.
- **Reason.** `run_test` uses the real truth by default, accepts any seed function and does no chain check itself; only
  `main` does. `run_test("dev", None, out, sd=seeder("dev"))` produces real T-2 outcomes on development worlds.
- **Fix.** Remove the default `truth_of`, or let `run_test` call `chain.real_preconditions` whenever the real truth is
  used.

### R1-11. Stale implementer interpretations are written into RUN_META.json and the development output

- **Passage.** `audit/v05/runner/run_v05.py:68–72` (draft-1 paths) and `:89–94`: "n = the worlds where T-2 is defined and
  NT2's outcome is HOLDS … n_both_hold … not used for the sentence or the qualifier".
- **Reason.** `report.py:127–134` now uses n_both for the qualifier and the sentence's m. The record contradicts the code.
- **Fix.** Update both entries.

### R1-12. F3: R selects the printed meaning but maps to "none"; sub-population bands are not stated in §3.4

- **Passage.** `audit/v05/f3/compare.py:44–46`; §6.1 "the arm … fields map to 'none'"; §3.4 arms D and L.
- **Reason.**
  - The given system's T-2 (R) chooses the meaning row printed with the verdict (`report.py:138`). Even so, an F3
    disagreement in R triggers no second agent.
  - §3.4 does not say that D's and L's bands are computed within the sub-population. Only the implementer
    interpretations and `INSTRUCTIONS_F3.md` say so.
- **Fix.**
  - Map `given/t2` and `arms/R` to an "interpretation" class that triggers the same resolution without touching the
    verdict.
  - State the sub-population bands in §3.4.

### R1-13. Deviations from the plan are not tabulated

- **Passage.** PLAN §7: "seeds from v0.3's salted formula with new role names"; PREREG §7: "roles `world-test` and
  `enc-test`" (v0.3's role names). PLAN header: "A change after a number has been seen is a deviation and is reported as
  one."
- **Reason.**
  - The role names went back to v0.3's. The seeds still differ, because the core hash and the salt do.
  - Arms B2, B5, Z, C and U, NT2 and F1–F5 were added after the plan. §10 lists changes from v0.3, not from the plan.
- **Fix.** Add a "changes from the plan" table to §10.

### R1-14. Stage-1 files are hash-locked: a dead aggregate, and no rule for review fixes that touch them

- **Passage.** `audit/v05/t2.py:227–243`; §6.3, the density study reproduction; §8 step 5.
- **Reason.**
  - `t2.aggregate` returns `holds` with n_defined > 0 and no 16-world minimum: 13 of 13 gives a bound of 0.828. The
    runner uses `arms.wilson_row` and `report.verdict_of`, which are correct, but a reader of the frozen `t2.py` sees a
    different rule.
  - Any review fix in a stage-1 file changes the density study's `code_sha256`, so the study must be rerun. The choice
    of m = 4 sits exactly on the criterion (median 5/1), and §8 does not say what happens then.
- **Fix.**
  - Say in §6 which functions carry the verdict.
  - Add to §8: if a stage-1 file, or anything the density study imports, changes, the study is rerun and its rule is
    applied again before the freeze, with only truth-free quantities read.
  - Implement the fixes of R1-1 and R1-2 in stage 2.

### R1-15. The pre-freeze status check covers line 3 only; the suite run is not enforced

- **Passage.** §8 step 6, "this file's status block is replaced by …"; `audit/v05/runner/prefreeze_check.py:158–176`.
- **Reason.**
  - The status block is lines 3–4. Line 4 ("The gate certificate and the blind reviews follow; …") would survive a
    freeze unnoticed.
  - "The full test suite … must pass" is an operator step.
- **Fix.**
  - Replace and check lines 3–4, or move line 4 into §10.
  - Optionally let the pre-freeze check record a suite run.

### R1-16. Freeze → salt → test: "public" and "first run counts" rest on conduct

- **Passage.** §8 steps 8–10; `audit/run_v02.py:150–156`, `check_pushed`.
- **Reason.**
  - The runner checks ancestry against the local remote-tracking ref. `git update-ref` sets that ref without a push,
    and the chain tests do exactly this.
  - Nothing records a test run that is later discarded. The freeze-before-salt order itself is secure: the salt names
    the freeze commit.
- **Fix.**
  - Have the operator send the SHA-256 of `VERDICTS.json` to the Independent session at once after the run, recorded
    next to the salt.
  - Have the Independent session confirm that the freeze commit is visible on the public remote before it draws the
    salt.

### R1-17. One change at a time: the density change could be separated cheaply

- **Passage.** §2 expected verdict, "an outcome cannot be attributed to one of them alone"; §5 I-9, "a different m is a
  different world set".
- **Reason.** q enters only report generation, and reliabilities come from their own stream. The same test seeds at
  m = 1 therefore give worlds with the same rules, truth, classes and features. A paired no-verdict arm at m = 1 would
  separate the world change from the system change, which protocol rule 8 asks for.
- **Fix.** Either add such an arm (learned and given, definedness reported), or state why it is left out.

### R1-18. The estimator receives the true-reliability relation units (they are not read)

- **Passage.** `audit/v05/runner/pipeline.py:65`, `estimate_support(reports, enc_given.units, …)`; the module docstring
  of `estimator.py` (the cone proof).
- **Reason.**
  - `units` includes the given encoding's relation units, whose degrees are the true reliabilities. `_evidence` reads
    only class units, so the estimator is truth-free; I checked this by reading the code, and a test checks it.
  - Defence in depth would pass class units only. Arm C already filters units in the same place.
  - The cone proof is correct. Its precise form is that every derivation of a cone fact from F uses only cone facts.
    The docstring says that some derivation does, which suffices but is looser.
- **Fix.**
  - In `pipeline.build_work`, the gate and the density outer loop (stage 2 / future), pass `{a: u for a, u in
    units.items() if kind_of(a) == KIND_CLS}`.
  - Optionally tighten the docstring when stage 1 is next touched.

---

## What I checked and found consistent

- **The estimator.**
  - S-12 is implemented as specified: evidence, supply count, conflicts, implicated reports, the Laplace degree and the
    re-encoding identities.
  - The cone shortcut is provably equal to the definition, and F1 runs brute force on every test world.
  - It is truth-free by inspection and by the support-replacement test.
- **Degrees and statements.** The survival degree equals the highest α at which the decoder makes the statement (in
  theory; F5 only on the grid, R1-8). The cut sweep is asserted equal to the max–min fixpoint, and F2 recomputes it over
  the brute-force closure.
- **The test rules match §3.**
  - Bands: u = (2L+E)/(2n), exact, with doubles compared.
  - MIN_BAND 20, tolerance 1/20 exact, UNDEFINED rule.
  - Wilson bound with z = 1.6448536269514722 and the 16-world minimum (`report.verdict_of`).
  - Arms R, D, L, B2, B5, Z, C and U, and the pooled errors.
  - NT2: exact 1 − x (Sterbenz).
  - The Spearman value with average ranks.
- **Seeds and worlds.**
  - Seeds: v0.3's formula with the salted roles `world-test` and `enc-test`; real seeds ≥ 1 000 000.
  - Validity: D5 via `check_valid_v03_run(calibration=False)`.
  - Replacement with a cap of 200 draws.
  - Controls run before any correctness, and the run writes only at the end.
- **The density study.**
  - It is computed as its docstring says and is truth-free.
  - §2 and §7 numbers verified: medians 1, 1.5, 2, 4, 5, 6; at m = 4, median n_s 36, |C(F)| 38, 8 distinct d_s on 77 of
    100 worlds, defined 100 of 100 in both systems, median 350 statements, quartiles 3.625 / 5 / 6.5; 100 of 100 draws
    valid.
  - The choice rule gives m = 4.
  - It reproduces exactly apart from timing.
- **Power.** 45 of 50 are needed; P = 0.962, 0.616, 0.219, 0.048 at r = 0.95, 0.90, 0.85, 0.80. With 40 defined worlds,
  37 are needed; P = 0.86, 0.42, 0.13.
- **F3 and the freeze tools.**
  - `INSTRUCTIONS_F3.md` is sufficient for a fresh agent to recompute every §6.1 field.
  - The F3 Wilson formula equals `audit.aggregate.wilson_lower`.
  - The compare map equals the §6.1 text, apart from R1-12.
  - The pre-freeze check covers the five items of §6.3.
  - The clone check covers the v0.5, v0.3 and v0.2 manifests.
  - The chain checks match §8 step 9, apart from the local ref (R1-16).

## Readiness

**Not ready to freeze.** R1-1 must be fixed first. As drafted, a HOLDS is expected from the system's structure whatever
the learned degrees are, so the verdict cannot speak to the question the draft itself calls open.

Once R1-1 and the major findings R1-2 to R1-6 are fixed, the draft is in good shape for blind review 2 and the freeze.
The fixes are: a no-learning control with a pre-registered reading, the own-blame-free arm, a flat-profile benchmark, a
test suite free of reliability comparisons, an in-domain null or aggregate gate, and the reworded meaning table. The
code otherwise implements §3 and §6 faithfully, and the freeze machinery is sound. All the fixes fit in stage-2 files and
the text, so the density study's hashes stay valid.

---

## Appendix: commands and results

Interpreter: `C:\Users\user\AppData\Local\Python\pythoncore-3.14-64\python.exe` (Python 3.14.2, NumPy 2.4.1).

**Setup.**
- `repo/` was copied to `out/scratch/repo/` and made writable.
- Environment for repository code: `TRUTH_GATE_DIR=<task>/truthgate`, `TESARON_SKIP_GIT_TESTS=1`,
  `PYTHONDONTWRITEBYTECODE=1`, and `TMP`/`TEMP`/`TMPDIR=out/scratch/tmp`.
- My own analysis scripts (`out/scratch/scripts/`) ran with `-I`, which ignores `PYTHONDONTWRITEBYTECODE`. They wrote
  `__pycache__` folders inside `out/scratch/repo/` only; I deleted them. `repo/` was not touched.

| # | Command (cwd `out/scratch/repo` unless noted) | Result |
|---|---|---|
| 1 | `python -I scripts/density_check.py repo/prereg/v05/DENSITY_STUDY.json` (cwd `out/scratch`) | §2/§7 figures confirmed (see "checked" list); learned smallest band median 102 (min 53), given 98.5 (min 64); 44 of 100 worlds have per-world median c_s < 5 |
| 2 | `python -m audit.v05.density --out ../density_rerun/DENSITY_STUDY.json` | exit 0, about 544 s; compared with the committed JSON without `runtime_seconds`, `seconds`, `median_seconds_per_world`: identical |
| 3 | `python -m audit.v05.runner.run_v05 dev --out ../dev_run/DEV_V05.json --n 10` | exit 0; F1, F2, F4, F5 pass 10/10; defined: learned T2/L/B2/B5/Z 10/10, D 9/10; given T2/D/L/B2/Z 10/10, B5 9/10; C 10/10; NT2 10/10; 4.0–18.8 s per world |
| 4 | `python -m unittest discover -s tests -p "test_v05*.py"` | Ran 241 tests, OK (skipped 47), 387 s. Computes the Spearman values of R1-4 into temporary files (not opened; temporary folder empty afterwards) |
| 5 | `python -I scripts/power_synth.py repo/prereg/v05/DENSITY_STUDY.json` (synthetic flags only) | power figures as in "checked"; flat-profile table of R1-3 |
| 6 | `python -I scripts/null_support.py <scratch repo> 20` (truth-free, development worlds 930000–930019, m = 4) | per world (median): 330.5 statements, 30.5 class, 151 derived, 34.5 contested, 165.5 observed relation (126.5 single-reporter, 37 multi-reporter), 22.5 distinct degrees; same-band share against learned: reversed 0.463, equal 0.453, permutations 0.484/0.508/0.528 |
| 7 | `python -I scripts/mult_degree.py <scratch repo> 20` (truth-free) | Spearman(degree, reports on its side), observed relation statements: learned 0.428, permuted 0.412; mean degree multi − single: 0.049, 0.046 |
| 8 | `python -I scripts/self_blame.py <scratch repo> 20` (truth-free) | median 39 implicated reports; median 15.5 observed statements with an implicated report on their side (median share 0.04 of all statements) |

The test step, reproduce, `certify.py`, `prefreeze_check.py`, `clone_verify.py` and `freeze.py` were not run. No git was
used.
