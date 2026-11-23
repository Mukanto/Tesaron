# Tesaron v0.3: report

**Status: final, after the blind post-run audit** (§9). The verdicts and numbers are those of the run
(`run/v03/VERDICTS.json`); the audit changed none of them. It led to four corrections of this report's own statements
(§9) and to the observations in §8.

- **Author:** Hazar Şimşek (theory and decisions). Design, verification and this report: Claude (main session).
  Code: `kodlayici` (Sonnet 5.5). Blind reviews, the salt, F3 and the post-run audit: fresh agents in a separate session
  ("Independent").
- **Pre-registration:** [`prereg/PREREG_v0.3.md`](prereg/PREREG_v0.3.md), draft 3, with
  [`SPEC_v0.3.md`](SPEC_v0.3.md), frozen at commit `5de2da8`. Both headers read "FROZEN". The manifest is
  `prereg/v03/FREEZE_v0.3.json`; the freeze record is [`prereg/v03/FREEZE_RECORD.md`](prereg/v03/FREEZE_RECORD.md).
- **Relation to v0.2:** v0.2 is closed and its verdicts stand ([`REPORT_v0.2.md`](REPORT_v0.2.md)). No v0.2 file was
  changed; v0.2's manifest still verifies.
- **Run label:** a model test on new worlds (PREREG v0.3 §1).

## 1. What was tested

Tesaron v0.1 turns semantic information into data and back. A fuzzy encoder selects data in a context. Its meaning
units carry a degree of support and a degree of refutation. A Belnap interface maps them to four values, a two-channel
Datalog decoder deduces and abduces, and a constrained-Pareto criterion scores the result against reference worlds
whose meaning is known by construction. None of this changed in v0.3 (SPEC_v0.3 S-11).

v0.3 changes the worlds and the test machinery (PREREG v0.3 §1, §2; SPEC_v0.3 S-10):
- **Worlds.** Relation evidence comes from 8 sources whose reliabilities are drawn per world from U(0.55, 0.97). The
  two overlap entities of each world lie 80% of the way to another class, so weak class evidence can be wrong.
  Lowering α therefore admits sources one at a time, together with weak class evidence, some of it wrong.
- **Bounds.** τ is calibrated at (α₀ = 0.7, k = 0) on 40 calibration worlds by the Q-40 rule (the 4th worst value of
  each metric).
- **Tests.**
  - **One primary test, T-1:** within the reasonable bounds, admitting weaker evidence (lowering α) does not increase
    the share of new false conclusions by more than δ = 0.05 or by one wrong conclusion, whichever is larger. It is
    read at k = 0, over each world's feasible α range, on 50 test worlds.
  - **Six implementation checks, G1–G6, and one criterion check, G7a.** They are decided by construction, except that
    G7a's exclusion of all_false depends on the calibrated bounds (PREREG v0.3 §2). G7a was narrowed to four
    degenerate baselines (echo, all_false, all_unknown, all_both); all_true is a descriptive arm.
  - **G8** (abduction preserves meaning) is computed and reported, but it has no verdict in v0.3.

## 2. How the run was protected

| Step | Record |
|---|---|
| No pilot | no T-1 or G8 outcome and no new_false value of a v0.3 world was read or reported before the freeze (PREREG v0.3 §2). The development runner's only output passes a redaction boundary. One unit test wrote such outcomes, for two worlds drawn with a made-up core and salt, to a temporary folder that only its hashes were read from before it was deleted (§9, B4). That nobody looked at an outcome rests on the participants' account; the frozen tree cannot show it. |
| Blind reviews | two, before the freeze (`prereg/v03/reviews/`): 0 blocking findings in either; every finding repaired (PREREG v0.3 §10) |
| Gate | Truth_Gate v0.5.1: eight certificates (G1–G7a, T-1), all FALSIFIABLE |
| Freeze | commit `5de2da8`; manifest 177 files, core hash `2bfd7ec1…2d67a8`; verified in a fresh clone; pushed with the author's approval |
| Salt | drawn by the Independent session after the freeze commit was public (2026-11-23T16:16:36Z); commit `898cc13` |
| Calibration | commit `6cd2408`: 40 worlds, 1 draw rejected; main τ_s = 39/49, τ_d = 0, τ_t = 43/44, τ_b = 11/16; also the τ of I-6, I-7, I-8 and of the 20 draw-sensitivity sets |
| Test | commit `ecef50f`: 50 worlds, 2 draws rejected (fewer than 10 atoms in H); F1, F2 and F4 agreed on all 50 test worlds and the 40 main calibration worlds before any check ran; 269 s |
| Reproduction | a fresh clone of the public repository reproduced `VERDICTS.json` byte for byte, and with it every other test output |
| F3 | a fresh agent recomputed, from blind inputs, τ, every metric and n_q, the feasible sets, fronts and hypervolumes, the T-1 structure fields and their counts, the G7a and T-1 outcomes and the verdict table: 0 disagreements on 50 test and 40 calibration worlds. What F3 did not recompute is listed in §4. |
| Post-run audit | a fresh agent, blind to the results in its first part: no high finding, no finding changes a verdict; every provenance check passed; it also reran the test step and reproduced every output byte for byte (§9) |

Each commit was pushed with the author's approval before the next step ran. Real mode was run once for calibration
and once for the test; the first complete run is the result. Details:
[`prereg/v03/FREEZE_RECORD.md`](prereg/v03/FREEZE_RECORD.md) and [`run/v03/RUN_RECORD.md`](run/v03/RUN_RECORD.md).

## 3. Verdicts (the pre-registered table, PREREG v0.3 §4)

| Test | Verdict | HOLDS | FAILS | UNDEFINED | Wilson lower bound |
|---|---|---|---|---|---|
| G1 | HOLDS | 50 | 0 | 0 | — |
| G2 | HOLDS | 50 | 0 | 0 | — |
| G3 | HOLDS | 50 | 0 | 0 | — |
| G4 | HOLDS | 50 | 0 | 0 | — |
| G5 | HOLDS | 50 | 0 | 0 | — |
| G6 | HOLDS | 50 | 0 | 0 | — |
| G7a | HOLDS (the detector did not separate on 3 worlds) | 50 | 0 | 0 | — |
| **T-1** | **FAILS: not demonstrated** | 21 | 14 | 15 | 0.461 |

**The fixed wording, as the runner printed it** (`run/v03/VERDICTS.json`):

> G1 holds: Membership degrees are not turned into probabilities, in all 50 defined test worlds (0 undefined). (A
> check of the implementation or of the criterion, not a discovery.)
>
> G2 holds: Encoding is reproducible in the same context (same machine, same NumPy build), in all 50 defined test
> worlds (0 undefined). (A check of the implementation or of the criterion, not a discovery.)
>
> G3 holds: A meaning unit needs its data (necessity), in all 50 defined test worlds (0 undefined). (A check of the
> implementation or of the criterion, not a discovery.)
>
> G4 holds: The decoder gives the same output for the same input (same machine, same NumPy build), in all 50 defined
> test worlds (0 undefined). (A check of the implementation or of the criterion, not a discovery.)
>
> G5 holds: Validation data do not leak into pattern computation, in all 50 defined test worlds (0 undefined). (A
> check of the implementation or of the criterion, not a discovery.)
>
> G6 holds: Expansion makes no unevidenced claims, in all 50 defined test worlds (0 undefined). (A check of the
> implementation or of the criterion, not a discovery.)
>
> G7a holds: None of four degenerate baselines of SPEC §10 (echo, all_false, all_unknown, all_both) gets a positive
> score under the wisdom criterion, in all 50 defined test worlds (0 undefined). (A check of the implementation or of
> the criterion, not a discovery.) all_true, not judged, was feasible and scored > 0 on 31 of 50 test worlds (at α
> 0.95, 0.90, 0.85); echo, all_unknown and all_both score 0 by the definition of new_true, so among the four judged
> baselines only all_false can be excluded by the constraints. (the detector did not separate on 3 worlds)
>
> T-1 is not demonstrated: 21 of 35 defined worlds hold (Wilson lower bound 0.461, threshold 0.80); this does not show
> that the per-world rate is below 0.80; 15 undefined; the first failing world is 127381466. In these worlds T-1
> compares graded steps of evidence admission at k = 0: over the 35 defined worlds, the feasible α range spanned a
> median of 3 of the 8 source reliabilities (minimum 0, maximum 5), and on 8 of them it admitted at least one
> world-false class atom. Under 20 further calibration draws, T-1's verdict was HOLDS 0 times, FAILS 20 times and
> 'insufficient worlds' 0 times (descriptive).

**Printed next to the T-1 verdict** (PREREG v0.3 §2):

> Expected verdict: none. No pilot was run on v0.3 worlds before the freeze (PREREG v0.3 §2). Known factors point both
> ways (PREREG v0.3 §2). v0.2's T-1, on worlds with three discrete sources, failed. v0.3 changes the worlds, the τ rule,
> the configuration of calibration and feasibility, and T-1's tolerance together, so an outcome that differs from
> v0.2's cannot be attributed to the new worlds alone; the I-8 arm applies v0.2's full rule to the v0.3 worlds.

**Printed next to every verdict:**

> These results come from synthetic worlds generated by code written by the same model family that designed and coded
> the system. The decoder was given the true rules. They say nothing about natural-language input.

There is no combined verdict for the architecture (PREREG v0.3 §4).

## 4. Controls

- **Fidelity controls.** F1 (closure, abduction candidates, pass 2), F2 (H) and F4 (encoder, units, interface facts)
  agreed with the system on all 50 test worlds and on the 40 main calibration worlds before any check ran. The 800
  worlds of the draw-sensitivity sets are not controlled; that arm is descriptive (PREREG v0.3 §6.1).
- **F3, an independent recomputation from blind inputs,** found 0 disagreements (`run/v03/F3_COMPARE.json`), none
  affecting a verdict.
  - **What F3 recomputes** (PREREG v0.3 §6.1): τ from the 40 calibration worlds by Q-40; every metric and n_q at every
    grid point; the feasible sets, fronts and hypervolumes; the G7a and T-1 outcomes; T-1's structure fields and their
    aggregated counts; and the verdict table with each test's first failing world.
  - **What F3 does not recompute:** the G1–G6 checks (their per-world outcomes are given to it as inputs), the row
    selection and derive/validate split, the detector diagnostic, G8, all_true and the other descriptive arms, the τ of
    I-6, I-7, I-8 and of the draw-sensitivity sets, and the wording of the fixed sentences. Nor does anything
    recompute the step from the decoder's facts and statuses (compared by F1) to the full and verdict value lists (the
    input of F3); PREREG §6.1 omits it from its "not covered" list (post-run audit A6).
  - **What the post-run audit recomputed instead:** the seeds, the validity of every world, every τ (main, I-6, I-7,
    I-8 and the 20 sets), T-1 and every T-1 arm from the stored metrics, the verdict table and the descriptive values.
    All agreed with the run.
  - **The agent's notes** (`run/v03/f3_agent/NOTES.md`) report no unclear point that mattered for these inputs. It
    also checked H with a second closure algorithm, and found that the pass-1 closure of its own encoded values equals
    the input's `full` and `verdict` lists at every k = 0 configuration.
- **The F3 materials.** Besides the frozen instructions, the F3 agent had a short cover note on the folder layout,
  published as `run/v03/f3_agent/COVER.md`. Its files are in `run/v03/f3_agent/`; the comparison gives the same result
  on these copies.
- **Detector diagnostic** (PREREG v0.3 §6.2).
  - N1a, N1b and N2–N6 FAIL on all 50 worlds.
  - NT FAILS on all 35 worlds where T-1 is defined. It is UNDEFINED on the other 15, which are the 15 worlds where
    T-1 is undefined.
  - N7, the unconstrained criterion, FAILS on 47 worlds and HOLDS on 3 (392347110, 479649863, 632991533). On those 3
    the system holds too, so the G7a HOLDS carries the qualifier "the detector did not separate on 3 worlds". The
    pre-registration expected this on a few worlds: the gate's minus world held on 7 of 100 development worlds.
- **Reproduction.** Byte-identical in a fresh clone of the public repository: `VERDICTS.json` (SHA-256
  `a63bad63…66bd153`), `RESULTS.json`, `TEST_WORLDS.json` and the 180 per-world files.

## 5. Descriptive arms (reported, never part of a verdict)

**G8, as the runner printed it:**

> G8 (descriptive, no verdict): 32 of 50 defined worlds hold (Wilson lower bound 0.524); 0 undefined.

| Arm | Value |
|---|---|
| G8: failing worlds that fail only through single-atom changes | 6 of 18 |
| G8: hypotheses at (α₀, k = 10) | minimum 10, median 21.5 (the mean of the two middle values), maximum 78 |
| G8 over the whole grid (I-4): every point OK | 6 of 50 worlds |
| all_true (not judged): feasible and scoring > 0 | 31 of 50 worlds; at α 0.95 on 31, at 0.90 on 8, at 0.85 on 3 |
| Default feasibility: (α₀, 0) feasible | 35 of 50 worlds |
| G7b, the system's own hypervolume > 0 | 43 of 50 worlds |
| Cross-seed agreement at α₀ (D4a), outside the boundary band | all atoms 3761 of 4065; class atoms 2525 of 2706 |

**T-1 under the opposite readings** (PREREG v0.3 §5). Each row is descriptive only.

| Arm | HOLDS | FAILS | UNDEFINED | Verdict under the rule of §3.3 |
|---|---|---|---|---|
| The pre-registered T-1 | 21 | 14 | 15 | FAILS |
| I-2: all k = 0 points, not only the feasible ones | 5 | 45 | 0 | FAILS |
| I-6: bounds and feasibility at k₀ = 5 | 22 | 14 | 14 | FAILS |
| I-7: τ by v0.2's D1 on the first 10 calibration worlds | 22 | 23 | 5 | FAILS |
| I-8: v0.2's full rule on the v0.3 worlds | 20 | 27 | 3 | FAILS |
| I-9: tolerance δ only, without the one-atom floor | 21 | 14 | 15 | FAILS |
| UNDEFINED counted as FAILS | 21 of 50 (Wilson lower bound 0.312) | | | — |
| Draw sensitivity: 20 further calibration draws | verdicts HOLDS 0, FAILS 20, insufficient 0; defined worlds 31–45 | | | — |

I-9 gives the same outcome as the pre-registered T-1 on every world, so the one-atom floor decided no outcome.

**T-1's structure** (from the per-world structure fields; the cross-tabulation below was made by the designer after
the run, from `run/v03/VERDICTS.json`, and is descriptive):
- **The 15 undefined worlds:** 7 have no feasible k = 0 point, 7 have one, and 1 has three with equal uncertainty.
- **Sources spanned by the feasible α range:** on the 21 holding worlds 0–4 (median 2); on the 14 failing worlds 1–5
  (median 3).
- **World-false class atoms admitted** inside the feasible range (the structure field: T-encoded at α_min, not at
  α_max): on 4 of the 21 holding worlds and on 4 of the 14 failing worlds.
- **World-false class atoms in I anywhere in the feasible range.** Of the 10 failing worlds that admit none inside the
  range, 3 (392347110, 493984890, 929432979) have a world-false class atom that is T-encoded already at α_max, so it is
  in I over the whole range. The other 7 failing worlds have no world-false T class atom at any feasible α.
- **The largest increase of new_false** on the failing worlds ranges from 124/2205 (about 0.056) to 39/136 (about
  0.287).

## 6. Interpretations (PREREG v0.3 §5)

| No. | Opposite reading | Verdict under it |
|---|---|---|
| I-1 | a separate world set per test | not run (exchangeable draws from the same generator) |
| I-2 | T-1 over all k = 0 points | descriptive only: 5 of 50 worlds hold; FAILS |
| I-3 | UNDEFINED counts as a violation | no change: G6 and G7a have no UNDEFINED world |
| I-4 | G8 over the whole grid | G8 has no verdict; 6 of 50 worlds hold |
| I-5 | T-1 as a test of the thesis at every α | it changes what the verdict means, not the verdict; the computed sentences give the spanned sources |
| I-6 | bounds and feasibility at k₀ = 5 | descriptive only: 22 of 36 defined hold; FAILS |
| I-7 | τ by v0.2's D1 on 10 worlds | descriptive only: 22 of 45 defined hold; FAILS |
| I-8 | v0.2's full rule on the v0.3 worlds | descriptive only: 20 of 47 defined hold; FAILS |
| I-9 | tolerance δ only | descriptive only: identical to T-1; FAILS |

## 7. What the results show and what they do not

- **G1–G7a hold.** On 50 new worlds the implementation does what the design says: membership is not probability;
  encoding and decoding are reproducible on one machine and NumPy build; units need their data; validation data do not
  leak; expansion makes no unevidenced claims; and none of the four judged baselines scores under the criterion.
  - These are checks of the construction, not discoveries.
  - Among the four baselines, only all_false can be excluded by the constraints. all_true, which G7a no longer judges,
    was feasible and scored on 31 of 50 worlds. The criterion does not exclude degenerate strategies in general.
  - On 3 worlds the G7a detector did not separate.
- **T-1 is not demonstrated.**
  - 21 of the 35 defined worlds hold, a share of 0.60. In the other 14, a feasible k = 0 point with lower uncertainty
    has a share of new false conclusions higher by more than max(δ, 1/n_q). 15 worlds are undefined.
  - The Wilson lower bound, 0.461, is below 0.80. This does not show that the per-world rate is below 0.80.
  - Every descriptive variant gives FAILS as well: all 20 further calibration draws, all k = 0 points (I-2), bounds at
    k₀ (I-6), v0.2's τ rule (I-7), v0.2's full rule (I-8) and the rule without the one-atom floor (I-9).
  - v0.2's T-1 also failed. Because v0.3 changed several things at once, the two outcomes cannot be compared factor by
    factor (the expected-verdict paragraph).
  - In 7 of the 14 failing worlds, no world-false class atom is T-encoded at any feasible α. Wrong class evidence is
    therefore not needed for a failure in these worlds (a reading made after the run). The post-run audit also ran a
    counterfactual that was not pre-registered: with every world-false T class atom removed and the run's feasible sets
    kept, all 14 failing worlds still violate T-1 (the designer did not rerun it). The run does not show what causes
    the failures; that would need an analysis that was not pre-registered.
- **G8 has no verdict.** 32 of 50 worlds hold.
- **Nothing here concerns natural language** or any data not generated by this code (§8).

## 8. Limitations

- **The pre-registered limitation:**

  > These results come from synthetic worlds generated by code written by the same model family that designed and
  > coded the system. The decoder was given the true rules. They say nothing about natural-language input.

- **The main τ_d is 0.** At (α₀, 0), at most 3 of the 40 calibration worlds had a deviation above 0, so the 4th largest
  deviation is 0. A feasible point therefore has deviation 0: its full output keeps the value of every atom of I
  encoded T or F (SPEC §8).
- **T-1 compares few steps.** The feasible α range spanned a median of 3 of the 8 source reliabilities, and 15 of 50
  worlds were undefined.
- **G7a's claim was narrowed** before the freeze. all_true was excluded from the judged baselines because it scored on
  development worlds (PREREG v0.3 §2). Whether the criterion should exclude it is an open question for the author.
- **What F3 does not recompute** is listed in §4.
- **The post-run audit's observations on the design.** They are post-hoc and change no verdict; they are recorded for
  a later version.
  - **T-1's verdict rests on one calibration draw (A1).** The feasible α sets change between equally valid draws, and
    near the threshold a few worlds decide the verdict (with 42 defined worlds, 38 HOLDS give a bound of 0.804 and 37
    give 0.775). Here it did not matter: T-1 FAILS under all 20 further draws.
  - **The rule changes bearing on T-1 were made with v0.2's failure known (A2).** The one-atom floor can only turn a
    failing pair into a holding one. Here it decided nothing: I-9 equals T-1 on every world. A future HOLDS should be
    printed with the I-9 and I-8 verdicts next to it.
  - **UNDEFINED is outcome-informative (A3).** A world is undefined for T-1 when nothing is feasible, or when the level
    below its only feasible α already breaks a bound; these worlds leave the share. Here it cannot lift the FAILS: with
    UNDEFINED counted as FAILS the share is 21 of 50.
  - **The no-pilot claim rests partly on process (A4).** The frozen development runner cannot show a T-1 or G8 outcome,
    but whether anyone called the unredacted functions directly cannot be checked from the frozen tree. One unit test
    computes outcomes for worlds with a made-up core and salt (seeds ≥ 1 000 000), so PREREG v0.3 §2's "tested on
    development seeds below 1 000 000" is not literally true.
  - **The F3 instructions do not say when out-of-vocabulary atoms are dropped in the closure (A5).** An agent who kept
    reflexive atoms until the end would find another H on some worlds. The F3 agent did not: 0 disagreements.
  - **G7a's oracle anchor adds nothing to its definedness condition (A7).** On a valid world the oracle has new_true 1
    and new_false 0, so it scores wherever it is feasible. A G7a FAILS would need all_false to be feasible, which in
    practice needs an α with no T-encoded atom in I.
  - **The worlds are idealised (A8).** A report's support degree equals its source's true reliability and source errors
    are independent, so lowering α admits evidence in exact order of its error rate. Class evidence errs only as a
    false T. T-1 says nothing about miscalibrated evidence.

## 9. Deviations and the post-run audit

**Deviations from the plan and from the frozen text:**
- None from the run plan (PREREG v0.3 §8, steps 7–11).
- **F3:**
  - The agent had a cover note besides the frozen instructions, which PREREG v0.3 §6.1 says are given unchanged. The
    note only describes the folder and its rules, and it is published (`run/v03/f3_agent/COVER.md`).
  - The agent wrote its checking scripts into its task folder outside `out/`. They are inside the permitted folder and
    are not compared.
- **The no-pilot sentence** of the freeze record and of the draft of this report was absolute ("read, printed or
  stored"). A unit test of the pre-freeze suite wrote outcomes of made-up-seed worlds to a temporary folder (B4). The
  sentence is qualified in §2, and the freeze record has an appended note.
- The post-run audit agent's unit tests created and deleted temporary folders in the system temp folder, outside its
  task folder; it then pointed them into its task folder. Its git use was limited to the one public clone, as
  instructed.

**The blind post-run audit** (PREREG v0.3 §8, step 12; task `tesaron_v03_postrun`, a fresh agent in the Independent
session). Its instructions and reports are published in `run/v03/postrun_audit/`.
- **Order of its work:** it wrote its first part without the results, certificates, reviews or freeze records, and
  opened them only afterwards. The designer checked this order in its transcript.
- **Findings:** none high, and none that changes a verdict.
  - Part 1, on the design: 3 medium and 5 low findings (§4, §8).
  - Part 2, on the draft of this report: 4 low findings, all corrected in this version:
    - B1, the median of sources spanned on the failing worlds (3, not 3.5);
    - B2, the label of the default-feasibility row, which is (α₀, 0), not (α₀, k₀);
    - B3, the sentence on wrong class evidence, which now rests on the 7 failing worlds with no world-false T class
      atom in the feasible range;
    - B4, the no-pilot sentence.
- **Recomputations:** it recomputed the seeds, the validity of every world and the rejected draws, every τ, T-1 and
  every T-1 arm, the verdict table, the detector diagnostic and the descriptive values, and found every value equal to
  the run's. It found every fixed sentence verbatim.
- **Its own reproduction:** it called the frozen test step directly (without its git checks, which its task did not
  allow), with the committed salt and calibration files. All 183 test outputs came out byte-identical, `VERDICTS.json`
  included.
- **Provenance:**
  - the salt, freeze commit and core hash in `run/v03/SALT.json` equal the record the Independent session wrote when it
    drew the salt;
  - in a fresh clone of the public repository, both manifests verify, and each is touched by one commit;
  - the history runs freeze → salt → calibration → test outputs, linearly; each run file is touched by exactly one
    commit; and the committed run files are byte-identical to the run's.
  - It could not check push times and approvals, which git does not record.
