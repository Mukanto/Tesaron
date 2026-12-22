# Tesaron v0.5: report

**Status: final, after the blind post-run audit** (§9). The verdict and the numbers are those of the run
(`run/v05/VERDICTS.json`). The audit changed none of them. It led to six corrections of this report's own statements
and to the post hoc observations in §5 and §7, marked as such (§9).

- **Author:** Hazar Şimşek (theory and decisions). Design, verification and this report: Claude (main session).
  Code: `kodlayici` (Sonnet 5.5). Blind reviews, the salt, the record of the verdicts' hash, F3 and the post-run audit:
  the separate "Independent" session and fresh agents started there.
- **Pre-registration:** [`prereg/PREREG_v0.5.md`](prereg/PREREG_v0.5.md), draft 4, with
  [`SPEC_v0.5.md`](SPEC_v0.5.md), frozen at commit `60a988f`. Both headers read "FROZEN". The manifest is
  `prereg/v05/FREEZE_v0.5.json`; the freeze record is [`prereg/v05/FREEZE_RECORD.md`](prereg/v05/FREEZE_RECORD.md).
- **Relation to earlier versions:** v0.2 and v0.3 are closed and their verdicts stand. v0.4 holds two descriptive
  studies ([`REPORT_v0.4.md`](REPORT_v0.4.md)). No file of an earlier version was changed. The v0.2 and v0.3 manifests
  still verify.

## 1. What was tested

Thesis A-7 of the architecture has two readings: (a) admitting weaker evidence should not cost accuracy (v0.2–v0.4),
and (b) **confidence and accuracy go together**. v0.5 tests reading (b) (PREREG v0.5 §1, decision 1).

- **The form (decision 2): an ordering, not calibration.**
  - A statement's degree is the highest α at which the unchanged decoder still makes it: the min-carried
    possibilistic degree, with a floor of 0.50.
  - T-2 asks whether statements of higher degree are not less often correct than statements of lower degree.
- **The system learns its source degrees (decisions 3 and 4).**
  - The source reliabilities are no longer given to the system. It estimates them from rule consistency (SPEC_v0.5
    S-12) [corrected: §10, C1].
  - The evidence is the reports of D_derive and the class facts with μ⁺ ≥ 0.7.
  - A report is implicated if it is supplied by its source alone and removing it changes the conflict set.
  - The estimated degree is d_s = (n_s − c_s + 1)/(n_s + 2).
- **The worlds.**
  - They are v0.3's worlds, with the report rates multiplied by m (SPEC_v0.5 S-13).
  - A truth-free density study chose m = 4 before the pre-registration was written (decision 5;
    `prereg/v05/DENSITY_STUDY.json`).
- **T-2, the one test with a verdict (decision 7).**
  - **Per world:** all statements are split into three degree bands by midrank, each band with at least 20 statements.
    The world HOLDS if e₁ ≤ e₀ + 1/20 and e₂ ≤ e₁ + 1/20, where e_b is the share of wrong statements in band b.
  - **Over the 50 test worlds:** T-2 holds if the one-sided Wilson lower bound of the share of HOLDS worlds is at least
    0.80, with at least 16 defined worlds. With 50 defined worlds this needs 45 HOLDS.
- **What a HOLDS would mean (decision 8):** "the system's confidence does not conflict with its accuracy". It would not
  attribute the ordering to the learning.
- **Arms without a verdict.** R (the given degrees, i.e. the true reliabilities), and D, L, B2, B5, Z, C, U, O, S and
  M1, with the flat-profile benchmark and the degree-reversal twin NT2 (§5, §6).

## 2. How the run was protected

| Step | Record |
|---|---|
| No pilot | No correctness of a statement, band error, or T-2, arm, twin or benchmark outcome was read, printed or reported on any v0.5 world before the freeze, with one exception disclosed in PREREG v0.5 §2 (R1-4): before draft 3, two end-to-end tests computed the Spearman correlation between learned degrees and true reliabilities on development worlds 930000 and 930001 and wrote it to temporary files that nobody opened. The end-to-end tests use a synthetic truth function and, since draft 3, a synthetic given support. One more point, found by the post-run audit (A7, B7): the committed density study (`prereg/v05/DENSITY_STUDY.json`) stores the learned d_s of its 100 development worlds, and the reliabilities follow from the seeds by a public formula. So the learned-versus-true Spearman could have been computed before the freeze from committed files. To the designer's knowledge nobody did. The audit computed it afterwards and reports a median of 0.512, positive on 88 of 100 worlds. No T-2, arm, twin or benchmark outcome can be read from committed files without running the generator with the truth. That nobody looked at an outcome rests on the participants' account. |
| Blind reviews | two, before the freeze (`prereg/v05/reviews/`). Review 1: 1 blocking, 5 major, 12 minor; the blocking finding (the architecture can order correctness without any learning) led to the author's decision 8 and to arms S and O and the flat-profile benchmark. Review 2: 0 blocking, 1 major, 8 minor; judged ready to freeze once its major finding was repaired. Every finding was repaired (PREREG v0.5 §10). |
| Gate | Truth_Gate v0.5.1: one certificate (T-2), FALSIFIABLE |
| Freeze | commit `60a988f`; manifest 225 files, core hash `431ea87a…484b202a`; verified in a fresh clone; pushed with the author's approval |
| Salt | drawn by the Independent session at 2026-11-29T18:19:50Z, after it saw the public `main` at `8c01d6b` and confirmed in a public clone that the freeze commit is its ancestor; commit `2ad23b9` |
| Test | `py -m audit.v05.runner.run_v05 test` on `2ad23b9`, 2026-11-29T18:21:34Z to 18:33:01Z: 50 valid worlds in 50 draws; F1, F2, F4 and F5 agreed on all 50 worlds before any correctness was computed |
| Hash before reading | the runner printed no result. The SHA-256 of `VERDICTS.json` (`4099d765…dbb2486c`) was sent to the Independent session, which recorded it at 18:33:24Z (`VERDICTS_HASH_RECORD.json`). The report lines were printed only after that. |
| Result | commit `2e3fa40`, pushed with the author's approval |
| Reproduction | `run_v05 reproduce` in a fresh clone of the public repository at `2e3fa40` reproduced `VERDICTS.json` byte for byte (`REPRODUCED: byte-identical`), and with it `WORLDS.json`, `PER_WORLD.json` and every F3 input; `RUN_META.json` differs only in its timings |
| F3 | a fresh agent in the Independent session (task `tesaron_v05_f3`) recomputed, from blind inputs and the frozen instructions, d_s, the statements, the bands, the band errors, every per-world outcome of T-2, of the arms R, D, L, B2, B5, Z, C, U, S and O and of the twin, the flat-profile benchmark, the Spearman values and the verdict table. The frozen comparison (`audit/v05/f3/compare.py`) found 0 disagreements on 50 worlds (`run/v05/F3_COMPARE.json`; the agent's files in `run/v05/f3_agent/`). What F3 does not cover is listed in §4. |
| Post-run audit | a fresh agent in the Independent session (task `tesaron_v05_postrun`), blind to the results in its first part (the order is confirmed by its transcript). Part 1: 2 high, 2 medium and 7 low findings; Part 2: 1 medium and 6 low. No finding changes the verdict, and the audit rebuilt the verdict table and the report block from the per-world results with the same result. Every provenance check passed. It recomputed the seeds and the arm-S permutations independently, and it reran the test in a public clone, which reproduced `VERDICTS.json` byte for byte (§9). |

Each commit was pushed with the author's approval before the next step ran. The real mode ran once; the first complete
run is the result.

## 3. Verdict (the pre-registered rule, PREREG v0.5 §3, §4)

| Test | Verdict | HOLDS | FAILS | UNDEFINED | Wilson lower bound |
|---|---|---|---|---|---|
| **T-2** (learned degrees) | **not demonstrated** | 40 | 10 | 0 | 0.693 (threshold 0.80) |

The share of HOLDS worlds is 40/50 = 0.80. The pre-registered rule asks for a one-sided lower bound of at least 0.80,
which needs at least 45 HOLDS out of 50.

**The fixed wording, as the runner printed it** (`run/v05/VERDICTS.json`, `report`):

> T-2 is not demonstrated: 40 of 50 defined worlds hold (Wilson lower bound 0.693, threshold 0.80); this does not show
> that the per-world rate is below 0.80; 0 undefined; the first failing world is 713721082.
>
> With the given degrees (true reliabilities; reference arm, no verdict), 49 of 50 defined worlds hold (Wilson lower
> bound 0.915).
>
> The degree-reversal twin held on 1 of the 50 worlds where T-2 is defined; T-2 and the twin both held on 1 of them.
>
> Against a flat error profile (the same band sizes and numbers of wrong statements, placed at random), 30.13 HOLDS
> were expected over the 50 defined worlds (95% quantile 36); 40 were observed; the pooled statement error is 3256/9231
> (0.353).
>
> The number of worlds that hold is above what a flat error profile gives.
>
> With the learned degrees shuffled among the sources (20 permutations per world), 32.30 HOLDS were expected over the
> 50 worlds where T-2 is defined, with 0 undefined permutations (one-sided Poisson-binomial probability of at least 40,
> with each world's share corrected to (H + 1)/21: 0.0158).
>
> Learned source degrees against true reliabilities (descriptive): median Spearman correlation 0.560 over 50 worlds
> where it is defined; positive on 46 of them.

**Printed next to the verdict** (PREREG v0.5 §2):

> Expected verdict: none. No pilot was run on v0.5 worlds before the freeze (PREREG v0.5 §2). Known factors point both
> ways (PREREG v0.5 §2). Study D favoured (b) with given degrees, which the reference arm tests without a verdict; (b)
> was formulated after that result. A HOLDS says that the system's confidence does not conflict with its accuracy; it
> does not say why. The architecture alone (the max over agreeing reporters, the min over premises, class
> typicalities) can order correctness whatever the learned degrees are, and at a low base error a flat error profile
> also holds. Arm S and the flat-profile benchmark describe this without a verdict. v0.5 changes the system, the worlds
> and the test together (PREREG v0.5 §10); arm M1 separates the change of worlds.

**Printed next to the verdict and in §8:**

> These results come from synthetic worlds generated by code written by the same model family that designed and coded
> the system. The decoder was given the true rules. They say nothing about natural-language input or about
> calibration.

## 4. Controls

- **Fidelity controls before the verdict.**
  - **F1:** the estimator against the brute-force definition of S-12.
  - **F2:** the survival map, the statements and the bands against an independent max–min fixpoint.
  - **F4:** the encoding with the learned support against v0.3's independent PCM loop.
  - **F5:** decoder agreement at the grid, at every distinct degree and at the next double above each.
  - All four agreed exactly on all 50 test worlds before any correctness was computed.
- **F3** (blind recomputation after the run): 0 disagreements on 50 worlds, in every field of the frozen schema.
  - The agent wrote that it did not have to guess any convention.
  - It also checked its own closure, implicated flags and survival maps against the literal brute-force definitions
    on all 50 worlds, with 0 differences (`run/v05/f3_agent/NOTES.md`).
  - F3 does not cover:
    - the seed derivation, which the post-run audit recomputed independently;
    - world generation and validity, which the audit reran only with the same code (a check of determinism, not an
      independent check; audit A8, B6);
    - the row selection and split;
    - arm M1;
    - the counts of contested statements and ties;
    - the wording of the fixed sentences (PREREG §6.1).
- **Detector control NT2** (every degree x replaced by 1 − x before banding):
  - it held on 1 of the 50 defined worlds;
  - T-2 and NT2 both held on 1 world.
  - The qualifier of PREREG §4 applies only to a HOLDS verdict, so it is not printed.
- **Gate.** The T-2 certificate is FALSIFIABLE: on synthetic worlds with known correctness the judge accepts a system
  whose errors are concentrated in the lowest band, rejects the reversed system, and rejects both controls (a worsened
  top band and a low-rate conflict among the highest degrees).

## 5. Arms (reported, never part of a verdict)

Each arm applies T-2's per-world and aggregate rule to a changed system or a changed rule. "Holds" in the last column
uses T-2's aggregate rule (Wilson lower bound ≥ 0.80 with at least 16 defined worlds), without a verdict.

| Arm | What changes | System | HOLDS | FAILS | UNDEFINED | Wilson lower bound | Holds |
|---|---|---|---|---|---|---|---|
| T-2 | — | learned | 40 | 10 | 0 | 0.693 | no (verdict: not demonstrated) |
| R | the given degrees (true reliabilities) | given | 49 | 1 | 0 | 0.915 | yes |
| D | derived statements only | learned | 32 | 18 | 0 | 0.524 | no |
| D | derived statements only | given | 34 | 12 | 4 | 0.622 | no |
| L | relation statements only | learned | 37 | 13 | 0 | 0.628 | no |
| L | relation statements only | given | 49 | 1 | 0 | 0.915 | yes |
| B2 | two bands | learned | 50 | 0 | 0 | 0.949 | yes |
| B2 | two bands | given | 50 | 0 | 0 | 0.949 | yes |
| B5 | five bands | learned | 10 | 38 | 2 | 0.129 | no |
| B5 | five bands | given | 27 | 23 | 0 | 0.425 | no |
| Z | no tolerance | learned | 38 | 12 | 0 | 0.649 | no |
| Z | no tolerance | given | 45 | 5 | 0 | 0.808 | yes |
| C | no class facts in the estimator | learned | 40 | 10 | 0 | 0.693 | no |
| U | UNDEFINED counted as FAILS | learned | 40 | 10 | 0 | 0.693 | no |
| O | each report's own blame removed (leave one out; conservative) | learned | 37 | 13 | 0 | 0.628 | no |
| M1 | the same seeds at m = 1 (48 valid worlds; 2 invalid, H too small) | learned | 20 | 27 | 3 | 0.314 | no |
| M1 | the same seeds at m = 1 | given | 37 | 11 | 2 | 0.658 | no |

**Arm S** (the learned degrees shuffled among the sources, 20 seeded permutations per world):
- 32.30 HOLDS were expected over the 50 defined worlds, against 40 observed;
- 0 permutations were undefined;
- the one-sided probability of at least 40, with each world's share corrected to (H + 1)/21, is 0.0158.

**Flat-profile benchmark** (the same band sizes and numbers of wrong statements, placed at random; exact multivariate
hypergeometric P_w per world, Poisson-binomial over the worlds):

| System | Expected HOLDS | 95% quantile | Observed | Pooled statement error |
|---|---|---|---|---|
| learned | 30.13 | 36 | 40 | 6512/18462 = 0.353 |
| given | 30.04 | 36 | 49 | 6377/18455 = 0.346 |

**Pooled band errors** (all statements of all 50 worlds, by band; lowest degree first):

| System | Band 0 | Band 1 | Band 2 |
|---|---|---|---|
| learned | 3122/6156 = 0.507 | 2325/6342 = 0.367 | 1065/5964 = 0.179 |
| given | 3311/6176 = 0.536 | 2278/6146 = 0.371 | 788/6133 = 0.128 |

**Other descriptive values.**
- **Statements per world:** learned median 323 (min 255, max 832); smallest band median 93 (min 68). Given: median
  324, smallest band median 94.5 (min 54).
- **Contested statements and atoms lost to ties:** learned 1905 and 69; given 1898 and 76 (summed over the worlds).
- **Learned degrees against true reliabilities:** median Spearman 0.560, positive on 46 of 50 worlds.

**The 10 worlds where T-2 fails** (post hoc and descriptive; not pre-registered):
- In 8 of them, the middle band has more errors than the lowest band by more than 1/20.
- In the other 2, the highest band has more errors than the middle band by more than 1/20.
- In all 10, the highest band has fewer errors than the lowest band.
- With the given degrees, all 10 hold. No comparison of the learned and the given system was pre-registered (PREREG
  §4).
- **Concentration of errors** (found by the post-run audit, B2 and A3; recomputed by the designer from
  `PER_WORLD.json`):
  - All statements at one degree form a tie group, and a tie group falls wholly into one band.
  - In each of the 10 worlds, one such group carries 40% to 90% of the wrong statements of the band where the ordering
    breaks. In 7 of the 10, most of that group's wrong statements are derived.
  - Over all 50 worlds, 71% of the wrong statements are derived (4601 of 6512).
  - The largest single-degree group holds a median of 55% of a band's wrong statements.
  - A few wrong reports can thus decide where a world's errors fall.

| Draw | World | Band sizes | e₀ | e₁ | e₂ | Broken step |
|---|---|---|---|---|---|---|
| 1 | 713721082 | 97, 116, 99 | 0.258 | 0.379 | 0.071 | 0→1 |
| 3 | 284939720 | 89, 92, 95 | 0.539 | 0.130 | 0.211 | 1→2 |
| 6 | 50922516 | 99, 73, 109 | 0.303 | 0.384 | 0.110 | 0→1 |
| 22 | 139523861 | 77, 79, 101 | 0.325 | 0.443 | 0.248 | 0→1 |
| 25 | 759888968 | 129, 101, 135 | 0.233 | 0.287 | 0.148 | 0→1 |
| 33 | 205610088 | 143, 149, 133 | 0.357 | 0.450 | 0.226 | 0→1 |
| 35 | 507545918 | 117, 137, 135 | 0.462 | 0.796 | 0.319 | 0→1 |
| 42 | 831600772 | 79, 85, 100 | 0.241 | 0.435 | 0.140 | 0→1 |
| 43 | 283159245 | 89, 74, 92 | 0.539 | 0.108 | 0.228 | 1→2 |
| 48 | 936282086 | 103, 100, 90 | 0.320 | 0.450 | 0.133 | 0→1 |

## 6. Interpretations (PREREG v0.5 §5)

| No. | Interpretation used | Opposite reading | Arm | Result of the arm (learned degrees) |
|---|---|---|---|---|
| I-1 | (b) in the ordering form | calibration | none (author decision) | not tested |
| I-2 | all statements | derived statements only | D | 32 of 50 (does not hold) |
| I-3 | the estimator's effect shows in all statements | only relation statements carry it | L | 37 of 50 (does not hold); given degrees 49 of 50 |
| I-4 | three bands | two or five bands | B2, B5 | B2 50 of 50 (holds); B5 10 of 48 (does not hold) |
| I-5 | tolerance 1/20 | no tolerance | Z | 38 of 50 (does not hold) |
| I-6 | class facts anchor the estimator | report facts only | C | 40 of 50 (does not hold) |
| I-7 | UNDEFINED excluded | UNDEFINED as FAILS | U | 40 of 50 (no world undefined) |
| I-8 | learned degrees | given degrees | R | 49 of 50 (holds) |
| I-9 | m = 4 | the v0.3 density (m = 1) | M1 | 20 of 47 (does not hold); given degrees 37 of 48 |
| I-10 | a HOLDS is about the system's confidence as a whole | about what the estimator learned | S | expected 32.30, observed 40, probability 0.0158 |
| I-11 | degrees learned in-sample | each report's own blame removed | O | 37 of 50 (does not hold) |
| I-12 | a flat error profile satisfies T-2 | higher degree must be more often correct | flat-profile benchmark | expected 30.13, 95% quantile 36, observed 40 |

Two opposite readings give a share that holds: I-8 (the given degrees, arm R) and I-4 with two bands (arm B2). Under
every other opposite reading the learned system does not hold either. None of these arms has a verdict.

**What the outcome means** (the row of PREREG §4 for "T-2 not demonstrated, R holds"):

> With the given degrees the system's confidence does not conflict with its accuracy; with the learned degrees this
> was not demonstrated here. This does not show that the system cannot learn its degrees.

## 7. What the results show and what they do not

- **The verdict.** With the degrees the system learns, T-2 is not demonstrated:
  - 40 of 50 worlds hold, a share of exactly 0.80;
  - the pre-registered rule needed 45;
  - this does not show that the per-world rate is below 0.80.
- **The reference arm.** With the true reliabilities, 49 of 50 worlds hold, with no verdict. On all 10 worlds where the
  learned system fails, the given system holds (post hoc, §5). No comparison of the two systems was pre-registered.
- **The pooled band errors** fall from the lowest to the highest band with both systems (learned 0.507, 0.367, 0.179).
  Where the learned system fails, the ordering most often breaks between the lowest and the middle band (8 of 10
  worlds; post hoc, §5).
- **Against a flat error profile and against shuffled degrees.**
  - The learned system's 40 HOLDS are above the flat profile's 95% quantile (36).
  - They are above what the same degrees shuffled among the sources give (expected 32.30; probability 0.0158
    [note: §10, C2]).
  - Both are descriptive.
- **Sensitivity.**
  - Only the two-band arm (B2) holds with the learned degrees. B2 asks whether the upper half's error is at most the
    lower half's plus 1/20.
  - At the v0.3 density (M1), 20 of 47 worlds hold with the learned degrees. M1 also redraws the class evidence (§8).
- **The verdict sits at the threshold** (post hoc; post-run audit A1, A2).
  - The share of HOLDS worlds is exactly 0.80. The pre-registered rule asks for a one-sided lower bound of 0.80, that
    is, 45 of 50.
  - The density was chosen by a truth-free rule ("median of the per-world median c_s at least 5"). At m = 4 that median
    is exactly 5, so the rule was met with no margin (44 of the 100 study worlds lie below 5; at m = 5 the median is 6).
  - On the 50 development worlds (930000–930049; not the test worlds), the post-run audit ran the frozen code with the
    truth after the run, and the designer reran it:
    - at m = 4, 40 of 50 hold with the learned degrees (Wilson 0.693);
    - at m = 5, 47 of 50 hold (Wilson 0.859), which would pass the rule;
    - with two bands at m = 4, 49 of 50 hold.
  - The verdict follows the frozen rule, and these observations do not change it. They say that "not demonstrated"
    rests on the threshold and on pre-registered choices (the number of bands, the density, the one-sided bound) for
    which reasonable alternatives would have given HOLDS on development worlds.
- **What this run does not show.**
  - It does not show that the system cannot learn its degrees.
  - It does not show why the ordering breaks on the failing worlds.
  - It does not show that confidence and accuracy go together in the sense of calibration, which was not tested
    (I-1).
- Whether and how reading (b) of A-7 should change after this result is the author's decision; this report does not
  make it.

## 8. Limitations

> These results come from synthetic worlds generated by code written by the same model family that designed and coded
> the system. The decoder was given the true rules. They say nothing about natural-language input or about
> calibration.

- **The estimator** learns from the same reports it then weighs (in-sample). Arm O removes each report's own blame,
  conservatively, and does not hold either.
- **v0.5 changes three things together:** the system (learned degrees), the worlds (m = 4) and the test (T-2).
  - Arm R separates the first.
  - Arm M1 does not cleanly separate the second (post-run audit A5, B1). At m = 1 the world's features, rules, truth
    and reliabilities stay the same, but the encoder draws its sample anew, so the class evidence changes as well as
    the reports. The frozen expected-verdict paragraph says that "arm M1 separates the change of worlds"; that
    overstates it.
- **T-2 is an ordering with a tolerance.** It is not calibration. It compares three band averages only (§10, C4).
  - Its outcome here depends on the number of bands: B2 holds and B5 does not.
  - No tolerance above 1/20 was run. With no tolerance (Z), the learned system does not hold either (audit B3).
  - The tolerance applies to each pair of adjacent bands, so the highest band's error may exceed the lowest band's by
    up to 1/10 in a world that holds (audit A6). This matters for a HOLDS at a low base error, not for this run.
- **The unit of error is not the statement** (audit A3). One wrong report can produce many wrong derived statements at
  one degree, and they fall into one band together (§5). The argument of PREREG §2 that one statement moves a band's
  error by at most 1/20 therefore understates how much a single report can move it.
- **The flat-profile benchmark places wrong statements independently** (audit A4). Real errors cluster in tie groups,
  so the benchmark overstates how often a clustered but degree-independent error profile would hold. "Above a flat
  error profile" is therefore conservative [corrected: §10, C3]; a "not above" sentence could have been printed where a clustered flat
  profile is exceeded. Only "above" was printed here.
- **The real run's numbers come from 50 worlds.** The Wilson bound is one-sided, at about 95%.

## 9. Deviations and the post-run audit

- **Before the freeze.** Three unit tests that assumed the draft state were made state-independent while the freeze
  was prepared. No code under `audit/` or `tesaron/` changed (`prereg/v05/FREEZE_RECORD.md`).
- **The `test` command's output.** PREREG §8 step 9 says that `test` prints "only the output paths and that SHA-256".
  The runner also printed progress lines: the count of valid worlds drawn, and "controls pass on world <seed>" for
  each world. They carry no correctness, band error or outcome.
- **F3's reading list.** Besides the sections its instructions name (PREREG §1–§4), the F3 agent also opened PREREG
  §6, the controls. That section holds no run number. The agent said so in its notes, and nothing in its files
  depends on it. The designer's check of its transcript found no path outside its task folder other than the allowed
  interpreter, no git and no network use, and its inputs unchanged.

### The post-run audit

A fresh agent in the Independent session audited the study in two parts (task `tesaron_v05_postrun`; agent
`af781ebffe7103647`). Its instructions and outputs are in `run/v05/postrun_audit/`.
- **Part 1** covered the repository at the freeze commit, without the results, the reviews, the certificates or the
  freeze records.
- **Part 2** covered the results, the freeze record and the draft of this report.
- Its transcript confirms the order: `PART1.md` was written before anything in `part2/` was opened and was not changed
  afterwards.

No finding changes the verdict. The findings, and what was done:

| Id | Severity | Finding | Action |
|---|---|---|---|
| A1 | high | The verdict is decided by pre-registered choices with reasonable alternatives: the share is near 0.80, the one-sided bound needs 45 of 50, and on development worlds two bands give 49 of 50 | reported in §7 (post hoc); the verdict follows the frozen rule |
| A2 | high | m = 4 met the truth-free density rule with no margin; on development worlds m = 5 gives 47 of 50 | checked by the designer (the density JSON; a rerun on development worlds), reported in §7 |
| A3 | medium | The unit of error is not the statement: one wrong report produces many wrong derived statements in one tie group and one band | recomputed on the test worlds and reported in §5 and §8 |
| A4 | medium | The flat-profile benchmark ignores the clustering of errors, so "above" is conservative and "not above" could mislead | reported in §8; this run printed "above" |
| A5 | low | Arm M1 also redraws the encoder's sample and the class evidence | the report's claim is corrected in §8 (B1) |
| A6 | low | The adjacent tolerance lets the top band's error exceed the bottom band's by up to 1/10 in a world that holds | reported in §8; no effect on this FAILS |
| A7 | low | The learned-versus-true Spearman was computable before the freeze from committed files | disclosed in §2 (B7) |
| A8 | low | World generation, truth, validity and row selection have no independent implementation; F3 takes the truth as input | stated in §4 (B6) |
| A9 | low | A FAILS sentence could print a bound of "0.800" | no effect here (0.693); noted for a later version |
| A10 | low | `.3g` drops trailing zeros in a printed probability | no effect here (0.0158); noted for a later version |
| A11 | low | NT2 is not an exact reversal for a tie group at u = 1/3 or 2/3 | no effect on the verdict (the qualifier applies only to HOLDS); noted for a later version |
| B1 | medium | The report treated the density as separated by M1 and m as settled | corrected in §7 and §8 |
| B2 | low | The report omitted the concentration of errors in single-degree groups on the failing worlds | added to §5, recomputed by the designer (the designer's range for the failing worlds is 40% to 90%; the audit wrote 40% to 78%) |
| B3 | low | "depends on the number of bands and on the tolerance" was not shown for the tolerance | corrected in §8 |
| B4 | low | The description of B2 dropped the tolerance | corrected in §7 |
| B5 | low | The failing-worlds analysis and the pairing with R were not labelled post hoc | labelled in §5, with the note that no comparison was pre-registered |
| B6 | low | "which the post-run audit recomputes" overstated what the audit recomputed | corrected in §4 |
| B7 | low | The no-pilot paragraph omitted A7 | corrected in §2 |

**Provenance**, all checked by the audit in a fresh public clone and against the records of the Independent session:
- the salt, the freeze commit and the core hash equal those of the salt record;
- the SHA-256 of `VERDICTS.json` equals the hash recorded before the report was printed;
- the v0.5, v0.3 and v0.2 manifests verify;
- the manifest, `SALT.json` and every test output are each touched by exactly one commit, in the order freeze →
  salt → result;
- all 121 run files are byte-identical to the clone's;
- the seeds and the arm-S permutations, recomputed independently, are equal;
- the rerun of the test reproduced `VERDICTS.json`, `WORLDS.json`, `PER_WORLD.json` and every F3 input byte for byte.

**The audit's own process.**
- The agent stopped once on an API usage limit and was resumed.
- To judge the arbitrary choices it ran the frozen code with the truth on development worlds after the run, which its
  instructions allowed.
- Once, in its last step, it ran `git status` in its Part 1 copy, outside the allowed clone. It is a read-only command,
  and it returned "not a git repository".
- Its inputs were unchanged. Besides its task folder it read only the two records it was allowed.

## 10. Corrections (2026-12-22)

These corrections change wording only. The verdict and every number stay as they are. The original sentences stay in
place and are marked; the audit's findings in §9 are quoted as the auditor wrote them. The defects were found by two
reviews by a model of another family (GPT-6.3 Astra). The designer checked them against the code and the definitions and
reproduced the numerical examples with v0.5's own functions on synthetic flags.

- **C1 (§1, what the system learns).** The learned degree is not an estimate of a source's reliability. It is the
  smoothed share of the source's reports that are not individually responsible for a conflict (`prereg/v05/PLAN.md` §2).
  Conflicts include direct contradictions between sources, which need no rule, and a report confirmed by another source
  is not blamed. The signal is therefore not rule consistency alone; it also uses agreement among sources. How much of
  it comes from the rules was not measured in v0.5.
- **C2 (§3, §7, the probability 0.0158).** This is a descriptive summary, not a randomization test. It treats each
  world's corrected share as exact, and the correction (H + 1)/21 counts the observed assignment as a success in every
  world, also in those where it failed. The comparison of 40 with 32.30 stands as reported.
- **C3 (§8, "conservative").** The claim does not hold in general. Clustered, degree-independent errors can also make a
  HOLDS more likely. Example: tie groups of 10, 10, 11, 11, 13 and 13 statements, with 34 wrong statements that fill
  three whole groups. T-2 then always holds, while independent placement of the same 34 gives 0.38. The direction of the
  effect on the real worlds was not measured. The benchmark also does not show direction: errors that rise slightly from
  band to band can exceed it. The direction is seen in the pooled band errors (§7).
- **C4 (§8, inside a band).** T-2 cannot see a reversal inside a band. With band errors of 40%, 20% and 10%, T-2 holds
  even if the wrong statements of the top band are its most confident ones. A HOLDS is a statement about the three
  averages only.
