# Blind post-run audit of Tesaron v0.3: Part 1 (design, without results)

Read: `INSTRUCTIONS.md`, `part1/` (the repository at the freeze commit) and `truthgate/` (the protocol and the blind-audit
template). Nothing in `part2/` was opened, listed or searched before this file was complete. No forbidden file (gate
certificate, revision log, result, earlier audit) was seen; `part1/` does not contain them.

Code was run only with the named interpreter, on a writable copy `out/scratch/repo1/`: small read-only scripts over the
committed design-study JSON files, a probe on development worlds (`out/scratch/h_reflexive_probe.py`, world truth and unit
keys only, no metric, no decoder) and a subset of the unit tests (see the process note at the end).

## Findings

| Id | Severity | Location | Claim | Failure scenario | Verdict impact |
|---|---|---|---|---|---|
| A1 | medium | PREREG §7 (τ rule Q-40), §3.2 draw-sensitivity arm, §5 I-7; `prereg/v03/TAU_RULE_STUDY.json` (Q-40 `stability_median` 0.788, `stability_min` 0.32); `prereg/v03/POWER_STUDY.json` | T-1's verdict is decided by a single calibration draw, although the feasible α sets that define T-1's pairs change between equally valid draws and the Wilson margin is a few worlds. | With 42 defined worlds the rule needs 38 HOLDS (38/42: bound 0.804, HOLDS; 37/42: 0.775, FAILS). Across Q-40 draws the per-world feasible α set has median Jaccard stability 0.79 (one development world 0.32), n defined ranges 34–47, and τ_d is 0 in 16 of 40 draws and 1/77–1/47 in the rest. A draw that moves α_min from 0.65 to 0.50 on a few worlds adds pairs that cross the weakest sources and the class-only step 0.55→0.50; three or four worlds changing outcome move the bound across 0.80. | Could change T-1 HOLDS↔FAILS under another, equally valid draw. The 20-draw arm shows this but is descriptive and cannot change the verdict. (Disclosed in §2 and §7; listed here because it is the arbitrary choice most likely to decide T-1.) |
| A2 | medium | PREREG §1 (T-1 claim), §2 (v0.2 results known), §3.2 T-1 tolerance (R1-1), §7, §10; `audit/v03/checks.py:152-169` | Every v0.3 rule change that bears on T-1 was made with v0.2's T-1 FAILS and its mechanism known; one of them, the one-atom floor max(δ, 1/n_q), is one-directional: every pair that holds under δ holds under the floor, and some pairs that fail under δ hold. | A world whose only violating pair has q with n_q = 12 and one extra wrong conclusion (increase 1/12 = 0.083) FAILS under δ = 0.05 (v0.2, I-9) and HOLDS under v0.3. The floor is active wherever n_q < 20, which on development worlds is the median case for every q above α 0.65 (median n_q 12 at 0.80, 13.5 at 0.75, 19 at 0.70; `NQ_STUDY.json`). | Cannot change the computed verdict. A T-1 HOLDS that is FAILS under I-9 (or under I-8) rests on a tolerance chosen after a failure and does not support the thesis on the new worlds by itself. The expected-verdict paragraph names only I-8; the report should state the I-9 and I-8 verdicts next to a HOLDS. |
| A3 | medium | PREREG §3.3 (UNDEFINED excluded), §3.2 T-1 UNDEFINED, §5 I-3, §7 power (1–10 worlds with no feasible α, 34–47 defined) | UNDEFINED is outcome-informative: a world is UNDEFINED for T-1 when nothing is feasible or when the level below its only feasible α already breaks τ_s, τ_t or τ_d, i.e. when admitting weaker evidence already damaged fidelity, consistency or deviation. These worlds leave the share, so a HOLDS describes only worlds where weaker evidence stayed within the bounds. | 50 test worlds, 8 UNDEFINED, 40 of 42 defined HOLD: bound 0.866, HOLDS. Counted as FAILS, the same data give 40/50, bound 0.693. | Cannot change the registered verdict (the "UNDEFINED as FAILS" arm is descriptive). Weakens the qualifier of a HOLDS; the report should print the arm next to it. |
| A4 | low | PREREG §2 "No pilot" and the row on development seeds; `tests/test_v03_dev_run.py:345-418` (`RealStepsInATempFolderTests`); `audit/v03/run_v03.py:544-563`; `audit/v03/redact.py` | The frozen development runner cannot print or write a T-1 or G8 outcome (see "The no-pilot question" below), but the claim that nobody read, printed or stored one is a process claim that the frozen tree cannot establish, and the test suite itself stores T-1 and G8 outcomes of v0.3 worlds outside the development seed ranges. | `RealStepsInATempFolderTests` runs the real `run_calibrate` and `run_test` with core `"c"*64` and salt `"5"*64`: 5 calibration and 2 test v0.3 worlds with seeds in 1 000 000–1 000 999 999, and writes `RESULTS.json` and `VERDICTS.json` (per-world T-1 and G8 outcomes, new_false at every point) into a temporary folder, which it only hashes and then deletes. Anyone who called `evaluate_world_v03` or `run_test` with a made-up core during development would have seen outcomes, and nothing in the repository would show it. Earlier versions of the runner and of the redaction module are not in the frozen tree. | None on the computed verdict. "Prospective for everyone" rests on the participants' account, not on a check. §2's "written and tested on development seeds below 1 000 000" is not literally true (harmless: these seeds use another core and salt). |
| A5 | low | `audit/v03/f3/INSTRUCTIONS_F3.md` step 2 ("H ... with a brute-force closure"); SPEC §1, §7.2; `tesaron/decoder/datalog.py:201`; PREREG §6.1 (resolution of an F3 disagreement) | The F3 instructions do not say that an out-of-vocabulary atom (a reflexive r(x,x), produced by R3+R4) must be dropped during the closure, so that it never fires a rule. Tesaron drops it at once. SPEC §7.2 can be read as filtering only the returned fixpoint. | On 12 of the first 60 valid development worlds (930000 upward), a closure that keeps reflexive atoms until the end gives a different H (for example R4 firing on r_a(x,x) ∧ r_b(x,z)). An F3 agent who reads §7.2 that way disagrees on new_true, consistency and uncertainty there. If the second agent reads it the same way, §6.1 takes the run's code to be wrong, and T-1 and G7a get no verdict. SPEC §1 ("discarded wherever they arise") and SPEC §8's H soundness assertion make this unlikely. | Could change T-1 and G7a to "no verdict", but only if two fresh agents make the same reading. Low probability. |
| A6 | low | `tesaron/decoder/decode.py:38-51` (DecoderOutput full/verdict); `audit/per_world.py:139-154` (`grid_listing`); PREREG §6.1 "Not covered" list (claimed complete, §10) | The step from the decoder's facts and statuses (which F1 compares) to the full and verdict value lists (which F3 receives as input) has no independent implementation, and it is not in the "not covered" list. | An error in that step, for example verdict counting HYPOTHESIS facts at k > 0, or a swapped channel index, would pass F1 (facts and statuses equal) and F3 (metrics recomputed from the same lists). By inspection the code is correct (POS = 0, NEG = 1; verdict keeps OBSERVED and DERIVED), and at k = 0 verdict equals full. | None found. The coverage statement is incomplete. |
| A7 | low | PREREG §3.2 G7a, §2 tautology bullet, §6.2 N7; `audit/oracle.py`; `audit/v03/checks.py:96-121` | G7a's outcome is effectively fixed before the run, and its anchor adds nothing. On a valid world the oracle has new_true = 1 and new_false = 0 at every α, so "the oracle scores > 0 at some α" is the same as "the oracle is feasible at some α", which is G7a's definedness condition. FAILS needs all_false to be feasible. That requires deviation(all_false), which is the share of T-encoded atoms among the decided encoded atoms, to be ≤ τ_d, and fidelity(all_false), the share of world-false atoms in I, to be ≥ τ_s. In practice this needs an α with no T-encoded atom in I. | In S2's 40 draws × 30 development worlds, no judged baseline ever scored (`ALL_TRUE_STUDY.json`). The detector N7 misses about 7% of worlds (those with no world-false H atom), so a G7a HOLDS will carry the qualifier on a few worlds. | Cannot change G7a. A G7a HOLDS carries no information beyond §2's statement. §2 discloses most of this; the equivalence of the anchor with definedness is not stated. |
| A8 | low | SPEC_v0.3 S-10; SPEC §2 (`support_degrees_from_world`); `tesaron/worlds/generator.py:253-275`; `tesaron/encoder/core.py:55-57` | In v0.3 worlds a report's support degree equals its source's true reliability, and source errors are independent. Class evidence can err only as a false T on a partner class of the two overlap entities (μ⁻ ≡ 0). Lowering α therefore admits evidence in exact order of its true error rate. | A T-1 HOLDS here says nothing about miscalibrated evidence. For example, a 0.60-reliable source carried with support 0.90 would enter at α = 0.90 with about 40% wrong polarity, and the graded admission that T-1 credits would not exist. | None on the verdict. This is the scope of the claim; the limitation sentence names synthetic worlds but not this idealisation. |

## Checked and found sound

- T-1 judge (`audit/v03/checks.py` `judge_t1`, `t1_pairs_floor`, `t1_tolerance`) implements §3.2 exactly: all feasible k = 0 pairs with uncertainty(q) < uncertainty(p); tolerance max(1/20, 1/n_q) at q; δ when n_q = 0; UNDEFINED iff fewer than two distinct uncertainty values among feasible points.
- n_q is counted the same way in `decided_outside_count` and `compute_metrics_exact`, and does not depend on k.
- Uncertainty at k = 0 does not increase as α falls: interface facts are monotone in α, and positive two-channel Datalog is monotone. T-1's pairs are therefore α-ordered.
- The floor does not make T-1 vacuous on development data. Over the power study's 1703 world-draws with at least two feasible α, n_q at α_min is at least 9 (median 28). No world had every q with n_q ≤ 2.
- T-1 can hold and fail. Two extra wrong derived atoms at q fail a pair for any n_q ≤ 40; with none, every pair holds. new_false is computed outside I and over the whole vocabulary, so T-1 is not decided by definition.
- Wilson rule: 38 of 42 and 45 of 50 are needed. No (h, n) with 16 ≤ n ≤ 50 lies within 4·10⁻⁴ of 0.80, so floating-point order cannot flip a verdict. The size at r = 0.80 is 0.023–0.062 for n = 34–50, so §3.3's "0.02–0.06" is correct to rounding.
- Verdict mapping (§3.3, §4): every count pattern gives exactly one verdict. A T-1 FAILS always has a failing world, because all HOLDS with n ≥ 16 gives a bound ≥ 0.855.
- The fixed wording in `audit/v03/aggregate.py` and `audit/aggregate.py` is §4's, verbatim. This covers the deterministic sentences, the G1 parts, the G7a sentence with its parenthesis rule and level format, the T-1 HOLDS and FAILS sentences, the structure sentence (even-median note, n = 0 form), the draw-sensitivity sentence, the HOLDS-only sentence, the insufficient sentence, the G8 sentence, the limitation sentence and the expected-verdict paragraph.
- Q-40 (index 3 of the sorted 40, duplicates kept) is implemented in `audit/v03/tau.py` and `rule_taus`. D1 is used for I-7 (k = 0) and I-8 (k₀) on the first 10 worlds. I-8 is v0.2's rule: α counts as feasible if some k is feasible, u and new_false are taken at k = 0, and the tolerance is δ only. This is equivalent to v0.2's pairing of grid points.
- I-2, I-6, I-9, the draw-sensitivity arm (NO_TAU counts as insufficient), "UNDEFINED as FAILS" and default feasibility at (α₀, 0) are implemented as §3.2 says.
- G7a judges exactly echo, all_false, all_unknown and all_both, with a shape check. The all_true arm is scored by the same code. G1–G6 are v0.2's judges. UNDEFINED is possible only for G6, G7a and T-1, each by its own stated condition.
- Controls:
  - N1a, N1b, N2, N3, N5 and N6 make their tests fail by construction.
  - N4 can fail only through its three pinned subprocess hashes. It can HOLD on worlds without abduction ties; the diagnostic reports this.
  - N7 fails through all_false whenever some H atom is world-false.
  - NT exceeds the floor whenever n_q at the lowest-uncertainty feasible point is ≥ 3 (≥ 9 on development data).
- F1, F2 and F4 run on all test worlds and on the 40 main calibration worlds before any check (`run_all_controls`). Any disagreement stops the run and writes only `STOPPED.json`.
- The F3 instructions agree with the code on every field F3 recomputes:
  - the metrics, n_q, τ and the feasible set;
  - the front order, and G7a with its oracle and echo;
  - T-1 with the floor, and the structure fields (reliabilities compared as decimals);
  - the verdict table, and the Wilson formula and format.

  Unit degrees are written at full precision (`to_jsonable_keep`), so F3 compares the run's exact doubles.
- `f3_compare.py` compares fields type-strictly, counts missing and extra files and fields, and maps fields to tests as §6.1 says.
- Seeds match §7: the formula, the roles, and the indices (perm 3d + p, n2 2d and 2d + 1). The real range, 1 000 000–1 000 999 999, is disjoint from the development ranges (930000–979999).
- World validity follows D5: a 200-draw cap, calibration validity at (α₀, 0), and replacement. A draw-sensitivity set that fails gets no τ and does not stop the run, as §7 says.
- `audit/v03/worlds.py` implements S-10:
  - 8 sources, with reliabilities from a separate stream, PCG64(SeedSequence([s, 0x7E5A03])), drawn from U(0.55, 0.97) and rounded to 3 decimals;
  - q_true 0.1875 and q_false 0.0075, overlap fraction 0.8, radius 3.0.

  The reliability draws do not shift the generator's stream: the number of draws does not depend on ρ.
- The numbers PREREG prints match the committed studies:
  - power study: 34–47 defined (median 42); 1–10 worlds with no feasible α; default feasible on 33–47 (median 42.5); P(HOLDS | r) 0.90 / 0.50 / 0.17 / 0.04; τ_d = 0 in 16 of 40 draws;
  - n_q study: medians 12 / 19 / 28 at α 0.80 / 0.70 / 0.60; 18 796 pairs, none with a falling denominator;
  - S2: stability median 0.79;
  - all_true study: 22 worlds at α 0.95 / 0.90 / 0.85; a source ≥ 0.95 on 6 of 30 worlds and ≥ 0.90 on 20.
- The design studies (S1, S1b, S2, power, all_true, n_q) drop new_true and new_false at once (`four_metrics`, `_score_positive` only for baselines) and store no T-1 or G8 quantity.
- The D4 smoke test prints only definedness for T-1 and G8. The gate's T-1 plus world replaces new_false by 1/10 in the same expression that reads it, and keeps only n_q.
- Real-mode write discipline: everything is held in memory and written at the end. `reproduce` compares VERDICTS.json hashes, and `env_info` holds no timestamp.
- Unit-test subset: `test_v03_run`, `test_v03_f3`, `test_wisdom`, `test_baselines`, `test_v03_worlds` and `test_v03_g7a` (130 tests) pass on the Part 1 copy with git off PATH. `test_metrics` was not importable with my invocation; this is not a finding.

## The no-pilot question (PREREG §2)

Could the development runner have shown a T-1 or G8 outcome on a v0.3 world before the freeze? **Not through the frozen
runner.**
- Its only output path is `run_dev`, whose documents pass `redact.redact_checked`. That function redacts by key, and
  every key in those documents that depends on the system's new_false or new_true is redacted:
  - T-1 and G8 outcomes, the NT twin and the structure arm;
  - the draw-sensitivity arm, I-2 to I-9 and G7b;
  - `hyp`/`n_hypotheses`, UNDEFINED-as-FAILS and the G8 summary;
  - the T-1 table row, which is collapsed.
- What remains does not depend on the system's new_false:
  - the G1–G7a outcomes and their twins (N7 scores baselines, not the system);
  - all_true, definedness, default feasibility, cross-seed agreement, n_q and τ.
- A crash prints code lines (`format_tb`) and a message filtered for fractions and `new_`.
- The D4 smoke test, the gate study and the design studies are sealed in the same way.

What the frozen tree cannot show is A4: whether anyone ran the unredacted functions directly, and what earlier versions of the
runner printed.

## Process note

The unit-test subset was run with git removed from PATH, so no git command could run. Its tests created and deleted
temporary folders under the system temp folder (`C:\Users\user\AppData\Local\Temp`). That is outside the task folder, and
I did not intend it. After that I pointed TMP and TEMP to `out/scratch/tmp/`.
