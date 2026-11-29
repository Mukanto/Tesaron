# Blind review 2 (targeted): Tesaron v0.5 pre-registration (draft 3) and code

**Counts.**
- Repairs of review 1 (18 findings): 16 fixed, 2 partly fixed, 0 not fixed, 0 made worse.
- New findings: 0 blocking, 1 major, 8 minor (9 findings).

**Blindness.** I computed, printed and reported no correctness of any statement, no band error, no T-2, arm, twin or
benchmark outcome or HOLDS count, and no comparison of learned source degrees with true reliabilities on any v0.5 world.
What I ran on development worlds is truth-free: definedness, band sizes, statement and report counts, implicated reports,
the permutations of arm S, the gate's synthetic flags. The v0.5 tests ran with their synthetic truth and synthetic given
support. The report sentences were checked on hand-made per-world results that contain no world. I saw no forbidden value
by accident. Commands are in the appendix.

---

## 1. Repairs of review 1

| Id | Status | Evidence |
|---|---|---|
| R1-1 (blocking) | fixed | Decision 8 removes the attribution to learning: §1 (lines 18–19, 30–31), §3.3 (line 162), the HOLDS sentence and the meaning table (§4, lines 228–231, 254–259; `runner/report.py:21–26, 72–86`) no longer say "learned from rule consistency". §2 lists the three mechanisms (lines 67–77) and "The tautology question" says T-2 is partly decided by the architecture (lines 117–119). Arm S exists (§3.4 lines 184, 194–202; `runner/variants.py:34–49`, `runner/pipeline.py:120–124`, `report.py:135–144`) with a fixed sentence (§4 line 247). I-10 (line 283). The equal-degrees arm is dropped with a truth-free reason (lines 190–192). New issues in S: R2-2. |
| R1-2 (major) | fixed | Arm O as review 1 proposed it (§3.4 line 185; `variants.py:53–61`; `pipeline.py:125–126`); §2 lists in-sample blame (lines 83–86); I-11. Its reading is overstated: R2-3. |
| R1-3 (major) | partly fixed | The flat-profile benchmark is implemented exactly (`runner/arms.py:224–283`; `report.py:116–132`; P_w by the multivariate hypergeometric sum, q₉₅ from the exact Poisson-binomial distribution) and F3 recomputes it (INSTRUCTIONS_F3 Step 7c and the `flat` block). §2's flat-profile paragraph (lines 94–100) replaces the wrong sentence; I-12. But the fixed follow-up sentence that carries the reading asserts the claim with every verdict: R2-1. |
| R1-4 (major) | fixed | The end-to-end tests build with `synthetic_build`, a sentinel given support (`tests/test_v05s2_common.py:26–39, 84`); the F3 inputs of a test run carry it (`tests/test_v05s2_run.py:396–406`); a guarded run fails if `spearman_of` reads the world's reliabilities (`:408–418`); §2 discloses the earlier computation (line 62). I found no other test path that pairs d_s with the true reliabilities. The guard has a gap: R2-6. |
| R1-5 (major) | partly fixed | §6.3 now says that noise and zeros are refused by the domain rule and that an in-domain flat profile is not a violation under decision 8 (lines 352–355), which removes the case for an in-domain null. No component gates the aggregate rule, and the new low-rate control cannot hold on any defined sample, so it does not check what §6.3 says it checks: R2-4. |
| R1-6 (major) | fixed | Meaning rows reworded to "not demonstrated" language, R "insufficient worlds" merged into "not demonstrated", the comparative row dropped (§4 lines 254–262; `report.py:72–86`, keyed by `given_row["holds"]`, which includes the 16-world minimum); "computed after the verdict" is gone (no match in `audit/v05` or the PREREG). The report constants equal the PREREG text verbatim (appendix, command 4). |
| R1-7 (minor) | fixed | §2: P-R1, P-R4 and v0.4's inference (line 57 and lines 87–88); shared seeds and truth of the development worlds (line 60); stage-2 tests (line 59); the given system's band sizes and "44 of the 100 worlds" (line 61). |
| R1-8 (minor) | fixed | §6.1 F5 (line 301); `runner/controls.py:61–87` decodes at the grid, at every distinct initial degree ≥ 0.50 and at `nextafter(t, 2.0)`; F5 passed on 10 of 10 development worlds (appendix, command 1). |
| R1-9 (minor) | fixed | §3.1 states the contested-statement rule and the tie rule (lines 131–134); `variants.statement_counts` (`:92–103`) matches `statements.statement_of`; counts in the development output, PER_WORLD and VERDICTS (`pipeline.py:143, 227`; `report.py:160–163`). The optional arm without contested atoms was not added. |
| R1-10 (minor) | fixed | `run_test`, `evaluate_test` and `reproduce` take `truth_of` as a required keyword (`runner/run_v05.py:308, 357, 375`); `world.truth` occurs once, in `main`, after `chain.real_preconditions` (`:416–417`); tests check both (`tests/test_v05s2_run.py:335–362`). |
| R1-11 (minor) | fixed | `IMPLEMENTER_INTERPRETATIONS` names the draft-3 paths (`run_v05.py:70–73`) and the twin sentence with n and m as the code computes them (`:92–95`). I found no other stale entry. |
| R1-12 (minor) | fixed | The "interpretation" class (§6.1 lines 314–326; `f3/compare.py:21–32, 51–56`: `given.statements`, `given.t2`, the table's `arms/R`, `arm_s`, `s`, `flat_profile`, `flat`); §3.1 states the sub-population bands (line 142). |
| R1-13 (minor) | fixed | §10 "Changes from the plan" (lines 485–493). One small omission: R2-9. |
| R1-14 (minor) | fixed | §3.3 names the verdict functions and says `t2.aggregate` is unused (lines 167–169); §8 step 2 gives the rule for stage-1 changes (lines 398–402). The six stage-1 files hash exactly to the density study's `code_sha256`, and the density study reproduces with this tree (appendix, commands 6–7). A gap in the rule: R2-9. |
| R1-15 (minor) | fixed | The status block is one line (line 3), line 4 is empty in both files; `runner/prefreeze_check.py:56–68, 160–182` checks line 3 of each file against its own frozen line (both equal §8 step 6), an empty line 4, and the banned phrases in lines 1–12. The suite run remains an operator step (optional in review 1). |
| R1-16 (minor) | fixed | §8 step 8 (the Independent session confirms the freeze commit on the public remote before it draws the salt) and step 9 (the SHA-256 of `VERDICTS.json` is sent at once and recorded next to the salt). The runner works against this: R2-5. |
| R1-17 (minor) | fixed | Arm M1 (§3.4 line 186; `pipeline.py:86–99, 192–198`; `report.py:147–157`). The generator draws reports last (`tesaron/worlds/generator.py:257–273`), so m = 1 keeps rules, truth, classes and features; at m = 1 the density study had 3 of 103 draws invalid and T-2 defined on 98 (learned) and 99 (given) of 100 worlds, so the arm will be informative. |
| R1-18 (minor) | fixed | `pipeline.build_work` and `build_m1` pass `class_units_of(...)` (`pipeline.py:98, 107–108`), and so do F1 (`controls.py:34`) and the gate (`gate/common.py:70`). The stage-1 density loop is unchanged, as the stage-1 rule requires. |

---

## 2. New findings

### Major

#### R2-1. The flat-profile follow-up sentence asserts the claim with every verdict, including FAILS and "insufficient worlds"

- **Where.** §4 lines 241–246; `audit/v05/runner/report.py:45–48, 217, 241–242`.
- **Passage.** "Then either "The observed ordering goes beyond a flat error profile." (if n_holds > q) or "The observed
  ordering is not distinguishable from a flat error profile: the system's confidence does not conflict with its
  accuracy, but this run does not show that the two go together." (otherwise)." The additional sentences are "printed in
  this order with every verdict" (line 236).
- **Reason.**
  - The second sentence states the content of a HOLDS ("the system's confidence does not conflict with its accuracy")
    whenever n_holds ≤ q₉₅, whatever the verdict.
  - A FAILS run usually has few HOLDS worlds, so it will usually print this sentence right after "T-2 is not
    demonstrated". So do "insufficient worlds" and a run with T-2 defined on no world (then q₉₅ = 0 and n_holds = 0).
  - It is printed even when fewer worlds hold than a flat profile predicts, which is the direction of a real conflict.
  - Synthetic check (appendix, command 5): 40 of 50 worlds hold with every P_w = 0.9. The report prints the FAILS sentence,
    then "45.00 HOLDS were expected … 40 were observed", then "… not distinguishable from a flat error profile: the
    system's confidence does not conflict with its accuracy …". With 10 defined worlds it prints "T-2: insufficient
    worlds …" followed by the same claim.
  - This contradicts §3.3 ("What a FAILS means: the rate was not shown to be at least 0.80") and decision 8, under which
    only a HOLDS shows that confidence does not conflict with accuracy. Once frozen, the wording cannot be changed.
  - Related: at a low base error q₉₅ equals n_defined, so "goes beyond" cannot be printed whatever the data. The sentence
    is honest then, but a reader cannot tell that the comparison had no power.
- **Fix.**
  - Choose the follow-up by the verdict and the benchmark together:
    - HOLDS and n_holds > q₉₅: "The observed ordering goes beyond a flat error profile."
    - HOLDS and n_holds ≤ q₉₅: the current second sentence.
    - FAILS or insufficient worlds: a sentence without the claim, for example "The number of worlds that hold is not
      above what a flat error profile gives." (or the "goes beyond" sentence if n_holds > q₉₅).
  - When q₉₅ = n_defined, append "(at this error rate a flat profile holds on almost every world, so no count could
    exceed it)".
  - Update §4, `report.py`, and `tests/test_v05s2_report.py`. Add a test that no FAILS or insufficient-worlds document
    contains "does not conflict with its accuracy".

### Minor

#### R2-2. Arm S's probability treats the 20-permutation shares as exact; it can print "0"

- **Where.** §3.4 lines 198–202 and §4 line 247; `report.py:135–144, 166–168`; `arms.py:269–272`.
- **Passage.** "h_w is the share of the 20 that HOLD (UNDEFINED counts as not holding)"; "the one-sided Poisson-binomial
  probability of at least n_holds HOLDS when world w holds with probability h_w (printed with three significant digits)".
- **Reason.**
  - h_w is an estimate from 20 of the 8! assignments. The probability uses it as the true chance that world w holds
    under a random assignment.
  - A world that holds with h_w = 0 makes the probability exactly 0, printed "0". Synthetic check (command 5): 50 holding
    worlds, one of them with h_w = 0, gives "one-sided Poisson-binomial probability of at least 50: 0". Yet 0 of 20
    bounds that world's chance only by about 0.14 (95%), not by 0. Worlds with h_w = 1 drop out the same way.
  - The sentence is in the "interpretation" class, and a "0" reads as decisive evidence that the learned assignment beats
    chance. Twenty permutations cannot give that.
  - Smaller points:
    - Undefined permutations count as not holding, while T-2's worlds are selected as defined. This lowers Σ h_w. On 10
      development worlds all 20 permutations were defined, so the effect is small in practice.
    - The identity can be drawn. It was not drawn on 20 development worlds, where one world had 19 distinct supports.
- **Fix.**
  - Use h̃_w = (H_w + 1) / (K + 1) in the probability: the usual permutation correction, which counts the observed
    assignment as one of the draws. Or keep h_w, say "(treating each h_w as exact)", and print values below 0.001 as
    "< 0.001".
  - Report the number of undefined permutations.
  - Change §3.4, §4, `report.py`, INSTRUCTIONS_F3 (the `s` block) and the test agent together.

#### R2-3. Arm O is leave-one-out: it ranks a source's implicated reports above its other reports, a tilt toward FAILS

- **Where.** §2 line 86 ("Arm O removes this."), §3.4 line 185, I-11 (line 284); `variants.py:53–61`.
- **Reason.**
  - Within source s, arm O gives an implicated report (n_s − c_s + 1)/(n_s + 1) and every other report
    (n_s − c_s)/(n_s + 1). So every implicated report ranks 1/(n_s + 1) above the source's unimplicated reports. With no
    own-report information the two would share one degree.
  - Implicated reports are enriched in wrong ones, so within a world arm O tilts wrong statements upward. With equal
    sources a rough calculation puts the tilt at about one seventh of the in-sample effect it removes, in the opposite
    direction. It is smaller, but it is not zero.
  - Truth-free, development worlds 930000–930019 (command 3): of the 341 observed relation statements with an implicated
    report on their own side, 67 move up a band under O and none moves down. Of the other 3,010, 171 move down and 9
    move up.
  - So O does more than remove the in-sample blame. An O FAILS next to a T-2 HOLDS would not show that the HOLDS rests on
    in-sample blame. Arm O was proposed in this form by review 1; the problem is the reading the text gives it.
- **Fix.**
  - In §2, §3.4 and I-11, say that O is a leave-one-out arm. Say that within a source it ranks implicated reports slightly
    above unimplicated ones, so it errs toward FAILS. Its reading is then "the ordering survives with each report's own
    blame removed (conservatively)".
  - Optionally add a cross-fitted variant: split the atoms in two halves and give each half's reports the degrees
    estimated from the other half's counts.

#### R2-4. The gate's low-rate control cannot hold on any defined sample; the certificate shows only that concentrated conflicts are rejected

- **Where.** §6.3 lines 346–355 ("It checks that the per-world rule detects a conflict at a low error rate"; "The
  violations of the claim are `minus` and the low-rate control"); `gate/common.py:141–153`; `gate/t2.cert.json`.
- **Reason.**
  - With k = ⌈0.05 n⌉ wrong statements, all in the top band of size n₂ < n, and band 1 error-free, e₂ = k/n₂ ≥
    n/(20 n₂) > 1/20 = e₁ + 1/20. The control therefore FAILS on every defined sample by arithmetic. On 20 development
    worlds k/n₂ was at least 0.132 (command 3).
  - Its 0 of 100 holds show that the judge implements the inequality. They do not show that the rule detects a conflict
    at a low error rate in the presence of sampling noise. `worsen_top_band` and `minus` are also concentrated top-band
    errors.
  - Noise and zeros pass K5 only through the domain rule. §6.3 says so honestly.
  - No component judges the aggregate rule (`wilson_row`, `verdict_of`, the 16-world minimum). This was review 1's second
    suggestion for R1-5, not taken.
  - So the verdict is FALSIFIABLE under the tool's rules, and it is related to the claim through K2 and K4. But it
    certifies only that gross, concentrated conflicts are rejected.
  - Minor, because under decision 8 no in-domain null exists, and the aggregate arithmetic is checked by F3 and the tests.
  - `minus` held on 1 of 100 samples. The cause is unclear (not checked). It may be a tie group that straddles u = 0.15,
    so that `plus` has very few wrong statements.
- **Fix.**
  - Reword §6.3: the control "rejects any defined world whose wrong statements, however few, all lie among the highest
    degrees; this holds by arithmetic, so it confirms the judge, not its sensitivity".
  - Optionally record sensitivity. Declare a `tested` premise (K3), "moderate conflict": random flags at base rate 0.05,
    with the top band's rate raised by 0.10. The gate requires only a significant drop in the HOLDS rate and writes the
    rate into the certificate. Or add a truth-free table to §2: the per-world HOLDS rate under synthetic moderate
    conflicts on the density study's band sizes.

#### R2-5. The runner prints the verdict before the SHA-256 of VERDICTS.json can be sent

- **Where.** §8 step 9, lines 441–442 ("Immediately after the run, before any result is read, the designer sends the
  SHA-256 of `VERDICTS.json` to the Independent session"); `runner/run_v05.py:424–427`. `main` prints
  `report.print_lines(...)` (the verdict sentence, the additional sentences, the meaning row) to the console at the end of
  `test`.
- **Reason.** The same command that writes the file shows the result. "Before any result is read" then depends on the
  operator not looking at the console, and that is the conduct R1-16 wanted to remove.
- **Fix.** In test mode, print only the output paths and the SHA-256 of `VERDICTS.json`. Print the report lines with a
  separate command (or by reading the file) after the Independent session has recorded the hash. Adjust §8 step 9.

#### R2-6. The sentinel guard does not block `World.params`, which carries the true reliabilities; §2 overstates what the test catches

- **Where.** `tests/test_v05s2_run.py:25` (`BLOCKED = ("truth", "true_atoms", "source_reliabilities", "base_facts",
  "base_classes")`) and `:365–418`; §2 line 62 ("a test fails if a test path pairs d_s with a world's true
  reliabilities").
- **Reason.**
  - `World.params` is a `WorldParams` (`tesaron/worlds/generator.py:96`) whose `source_reliabilities` holds the same
    values. A path that reads `work.world.params.source_reliabilities` passes the guard.
  - The guard also covers only the one guarded run with n_test = 1. A future test that calls `spearman_of` on a work built
    with `build_v05` would not fail. Today's fixtures are all synthetic, so nothing leaks now.
- **Fix.** Add `"params"` to `BLOCKED`, or guard `params.source_reliabilities`. Narrow §2 to "the end-to-end fixtures use
  a sentinel given support, and a guarded run fails if it reads a world's reliabilities after validity".

#### R2-7. Meaning row 1 claims a decomposition that S and the benchmark do not give

- **Where.** §4 line 256; `report.py:73–76`.
- **Passage.** "Why is not tested: arm S and the flat-profile benchmark describe how much the learned degrees, the
  architecture and a flat profile account for."
- **Reason.**
  - Arm S compares the learned assignment with random assignments of the same learned values. Class typicalities, the
    max and the min stay. So it does not isolate "the architecture".
  - At a low base error the benchmark has no power (R2-1).
  - Neither gives a "how much".
- **Fix.** "… arm S describes whether the ordering exceeds what the same degrees, shuffled among the sources, give, and
  the flat-profile benchmark whether it exceeds what a flat error profile gives at this error rate."

#### R2-8. An F3 disagreement in arm S or in the benchmark withdraws the meaning row, which neither selects

- **Where.** §6.1 lines 322–323 ("for an interpretation field, the affected sentences and the meaning row are withdrawn
  and replaced by a note").
- **Reason.** The meaning row is selected by the T-2 verdict and R alone (`report.py:223`). S and the benchmark select
  only their own sentences, so this consequence is broader than needed and not what the class definition implies.
- **Fix.** "… the sentences that the field selects are withdrawn, and the meaning row if the field is R's".

#### R2-9. Small gaps in the stage-1 rule and the table of changes from the plan

- **Where.** §8 step 2, lines 400–402; §10, lines 485–493.
- **Reason.**
  - The stage-1 rule revises the file only "if the chosen m changes". A rerun that keeps m = 4 but changes the
    truth-free figures would leave §2's and §7's numbers stale (medians, quartiles, band sizes, "44 of the 100 worlds",
    "100 of 100 defined"). The pre-freeze check would pass once the new JSON is committed.
  - The plan's §6 "Estimator quality, computed only after the verdict" was dropped. This is recorded in the R1-6 repair
    row, not in the table of changes from the plan.
- **Fix.**
  - Add to §8 step 2: "and the figures of §2 and §7 are updated from the new JSON".
  - Add the plan-§6 row to the table of changes from the plan.

---

## 3. What I checked and found consistent

- **Arm S.** Seeds `seed("perm", 20·d + k)` of the run's seeder; `PCG64(seed).permutation(8)`; source i gets the learned
  d_s of source perm[i] (`variants.py:34–49`); the role `perm` is in `audit/v03/seeds.py`; development seeds 960000 + i
  are disjoint from every development range. The same text is in §3.4, the code, the implementer interpretations and
  INSTRUCTIONS_F3 Step 7b. The F3 inputs carry the permutations as data (`runner/f3_inputs.py:33`).
- **The flat-profile benchmark.** The P_w walk enumerates every (w₀, …, w_{B−1}) with Σ w_b = W and w_b ≤ n_b and applies
  the exact T-2 inequality; q₉₅ is the smallest q with P(X ≤ q) ≥ 95/100 by exact dynamic programming; the pooled error
  is over the defined worlds. Under a flat profile P(n_holds > q₉₅) ≤ 0.05, so "goes beyond" is a valid one-sided
  reading in the direction of ordering.
- **Arm M1.** It builds `build_v05(world_seed, enc_seed, 1)`, applies D5 validity, uses the estimator on class units only,
  and treats an invalid world as UNDEFINED with its reason. It is not in the verdict table, and §6.1 lists it as not
  covered.
- **Counts of contested statements and ties.** They match S-14's statement rule (the survival map holds only facts with
  s > 0). They are truth-free and not covered by F3, as §6.1 says. On 10 development worlds: learned 392 contested and 16
  lost to ties, given 387 and 21.
- **Fixed sentences.** Every constant in `report.py` occurs verbatim in §2 and §4. The meaning table is keyed by
  (verdict, R holds), and no row is printed with "insufficient worlds". The qualifier counts the worlds where both T-2
  and NT2 hold. The decision-8 wording is carried out apart from R2-1 and R2-7.
- **F3.** INSTRUCTIONS_F3 Steps 7b, 7c and the `flat`, `s` blocks suffice to recompute S, O and the benchmark from the
  inputs. OUTPUT_SCHEMA has `arm_s`, `arm_o`, `flat_profile`, `flat` and `s` with the types the run writes (`fr_json`:
  Fractions as "p/q"). `compare.py` compares only schema fields, with the Spearman tolerance, and its three classes equal
  §6.1. The test agent in `tests/test_v05s2_f3.py` agrees with the run on every field.
- **F5.** It decodes at the grid, every distinct initial degree and the next double above each, and it passed on 10 of 10
  development worlds in both systems.
- **The test function.** It has no default truth, and the real truth enters only in `main`, after the chain checks.
- **Pre-freeze status rule.** Both frozen lines in `prefreeze_check.py` equal §8 step 6, and line 4 must be empty. The
  banned-phrase window catches the current draft lines. Lines 5–12 of the PREREG (with "draft" in lower case) and of the
  SPEC pass after the replacement.
- **Stage-1 rule.** The six stage-1 files equal the density study's recorded hashes, and the study reproduces exactly
  apart from timing (commands 6–7). So the repairs triggered no rerun.
- **The designer's choices.**
  - Leaving out G1–G7a: acceptable. The decoder is unchanged and F5 checks its agreement on every test world.
  - The arm set: acceptable.
  - Dropping the equal-degrees arm: justified as undefined by construction. Arm S keeps distinct degrees.
  - The low-rate control instead of a second minus world: acceptable but weak (R2-4).
  - Reading a flat profile as consistent with the claim: this follows from decision 8 and is reported transparently,
    except for R2-1.

## 4. Readiness

**Not ready to freeze in this exact state, but close.** No finding is blocking. R2-1 must be fixed before the freeze:
otherwise a FAILS or insufficient-worlds report would print, in fixed wording, that the system's confidence does not
conflict with its accuracy. The fix is a change to one sentence rule in §4, in `report.py` and in a test, and it touches
no stage-1 file. Once it is made, the pre-registration is ready to freeze. The minor findings are recommended,
especially:
- R2-2 (the S probability);
- R2-3 (the reading of O);
- R2-5 (the runner prints the result before the hash is sent).

The repairs of review 1 are otherwise sound. The code carries out §3, §4 and §6 faithfully, the controls pass on the
development worlds, and the density study still reproduces.

---

## Appendix: commands and results

Interpreter: `C:\Users\user\AppData\Local\Python\pythoncore-3.14-64\python.exe` (Python 3.14.2, NumPy 2.4.1). `repo/` was
copied to `out/scratch/repo/` and made writable. For every run: `TRUTH_GATE_DIR=<task>/truthgate`,
`TESARON_SKIP_GIT_TESTS=1`, `PYTHONDONTWRITEBYTECODE=1`, and `TMP`, `TEMP` and `TMPDIR` set to a folder in `out/scratch/`.
My scripts are in `out/scratch/scripts/` and ran with `-B`. No git was used. `certify.py`, `prefreeze_check.py`,
`clone_verify.py`, `freeze.py`, `test` and `reproduce` were not run.

| # | Command (cwd `out/scratch/repo` unless noted) | Result |
|---|---|---|
| 1 | `python -m audit.v05.runner.run_v05 dev --out ../dev_run/DEV_V05.json --n 10` | exit 0; 10 valid of 10 draws; F1, F2, F4, F5 pass 10/10; defined: learned T2/L/B2/B5/Z 10, D 9; given T2/D/L/B2/Z 10, B5 9; C, NT2, O 10; all 20 S permutations defined on 10/10; M1 valid 10, M1 learned and given T-2 defined 10; contested/ties: learned 392/16, given 387/21; 5.7–47.3 s per world |
| 2 | `python -m unittest discover -s tests -p "test_v05*.py"` | Ran 293 tests, OK (skipped 49: the git tests), 567 s; the temporary folder was empty afterwards |
| 3 | `python -B scripts/truthfree_dev.py <scratch repo> 20` (cwd `out/scratch`; truth-free, worlds 930000–930019, m = 4) | arm O against learned, observed relation statements: with an implicated own-side report 341 (median 15.5 per world), 67 up a band, 0 down; others 3,010, 171 down, 9 up; arm S: 20 distinct supports on 19 worlds, 19 on one, the identity never drawn; gate plus rule: 32–97 synthetic wrong statements per world, none with zero; low-rate control k/n₂ ≥ 0.132 |
| 4 | `python -B scripts/wording.py <scratch repo>` (cwd `out/scratch`) | every wording constant and meaning row of `report.py` occurs verbatim in the PREREG |
| 5 | `python -B scripts/synth_report.py <scratch repo>` (cwd `out/scratch`; hand-made per-world results, no world) | (a) 40/50 hold, P_w = 0.9: FAILS sentence followed by "… not distinguishable …: the system's confidence does not conflict with its accuracy …"; (b) 10 defined: "insufficient worlds" followed by the same; (c) 50/50 hold, one h_w = 0: "one-sided Poisson-binomial probability of at least 50: 0" |
| 6 | SHA-256 of the six stage-1 files against `DENSITY_STUDY.json` `code_sha256` | all six equal |
| 7 | `python -m audit.v05.density --out ../density_rerun/DENSITY_STUDY.json` | exit 0, 573 s; chosen m = 4; compared with the committed JSON without `runtime_seconds`, `seconds` and `median_seconds_per_world`: identical |
