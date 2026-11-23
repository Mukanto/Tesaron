# Blind post-run audit of Tesaron v0.3: Part 2 (results, report, provenance)

Opened only after `out/PART1.md` was complete; `out/PART1.md` was not changed afterwards.

Read: `part2/` (the run's outputs as committed, the freeze record and the draft report), the salt record
`E:\Independent\tasks\tesaron_v03_salt\SALT_RECORD.json` (read only), and one public clone of
`https://github.com/Mukanto/Tesaron.git` in `out/scratch/clone/`. In the clone I used only `git clone`,
`git log --full-history` and `git merge-base --is-ancestor`. Code ran only on scratch copies (`out/scratch/p2/` and
`out/scratch/repo1/`), with the named interpreter. The blind reviews in the clone (`prereg/v03/reviews/`) were not opened.

## Findings

| Id | Severity | Location | Claim | Failure scenario | Verdict impact |
|---|---|---|---|---|---|
| B1 | low | `REPORT_v0.3_DRAFT.md` §5, "T-1's structure", second bullet | The designer's cross-tabulation misstates the median number of sources spanned on the failing worlds. | The structure fields of the 14 FAILS worlds (`RESULTS.json`) are 1, 1, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5: the median is 3, not 3.5. The range 1–5 is right, and the holding worlds (0–4, median 2) are right. | None: descriptive, made after the run. The direction (failing worlds span more sources) is unchanged. |
| B2 | low | `REPORT_v0.3_DRAFT.md` §5 table, row "Default configuration (α₀, k₀) feasible" | The row is mislabelled. Its value, 35 of 50, is the pre-registered arm at (α₀, 0) (PREREG §3.2, `default_feasible` in `audit/v03/per_world.py`), not (α₀, k₀). | Recomputed from `outputs_results/*.json` under the main τ: (0.7, 0) is feasible on 35 worlds and (0.7, 5) on 26. A reader of the row would take the k₀ default to be feasible on 35. | None. |
| B3 | low | `REPORT_v0.3_DRAFT.md` §7, "In most failing worlds (10 of 14), no world-false class atom was admitted inside the feasible range. Wrong class evidence is therefore not needed for a failure in these worlds." (also §5) | The stated reason does not support the conclusion for 3 of the 10 worlds. The structure field counts only class atoms that become T inside the range. | In 493984890, 929432979 and 392347110 a world-false class atom is already T-encoded at α_max, so it is in I over the whole feasible range. There R1, R2 and R5 can combine it with relation evidence admitted at lower α. The conclusion happens to hold: my counterfactual (not pre-registered, `out/scratch/p2_counterfactual.py`) drops every world-false T class atom and keeps the run's feasible sets, and all 14 failing worlds still violate T-1. My own closure reproduced the run's verdict lists, new_false and n_q at every feasible point of these worlds first. | None. The sentence should rest on the 7 worlds with no world-false T class atom at any feasible α, or say that it is a post-hoc reading. |
| B4 | low | `REPORT_v0.3_DRAFT.md` §2 row "No pilot"; `FREEZE_RECORD.md` row "No pilot"; Part 1 A4 | The report repeats an absolute claim that the test suite contradicts: "no T-1 or G8 outcome and no new_false value of a v0.3 world was read, printed or stored before the freeze". | The pre-freeze test run (591 tests passed, FREEZE_RECORD) includes `RealStepsInATempFolderTests`. That test writes `RESULTS.json` and `VERDICTS.json`, with T-1 and G8 outcomes and new_false values, for 2 v0.3 test worlds generated with a made-up core and salt (seeds ≥ 1 000 000) into a temporary folder. It reads only their hashes and then deletes them. | None on the verdict: the worlds are not the run's, and the values were not read. The sentence should be qualified (for example "no outcome was read or reported; the unit tests wrote outcomes of made-up-seed worlds to temporary files that no one read"). |

No finding of medium or high severity. The verdict table, every count, bound and descriptive value that the report takes from
`VERDICTS.json`, and every fixed sentence, are correct (below).

## Checked and found sound

**The report against the results**
- Verdict table recomputed from the per-world outcomes in `RESULTS.json`, which equal those in `outputs_results/*.json`:
  - G1–G7a: HOLDS 50/0/0;
  - T-1: FAILS, 21 HOLDS / 14 FAILS / 15 UNDEFINED, Wilson bound 0.461, first failing world 127381466 (draw 3).

  This equals `VERDICTS.json` and the report's §3 table. Every verdict is the one §3.3 and §4 give for those counts.
- Fixed wording: every sentence the report quotes in §3 and §5 is verbatim the `text` of `VERDICTS.json`, checked
  programmatically. That covers G1–G6, G7a with the all_true sentence and the qualifier, T-1 with its structure and
  draw-sensitivity sentences, the G8 sentence, the expected-verdict paragraph and the limitation sentence. They also follow
  PREREG §4.
- PREREG §8 step 13 is met: the table, the fixed wording, the expected-verdict paragraph and the limitation sentence (in §3
  and §8) are present.
- T-1 and every T-1 arm recomputed by my own code (standard library) from the run's stored exact metrics and τ:
  - the pre-registered T-1, I-2, I-6, I-7, I-8, I-9, the 20 draw-sensitivity outcomes and default feasibility;
  - 0 mismatches on 50 worlds.

  The report's counts are right: I-2 5/45/0, I-6 22/14/14, I-7 22/23/5, I-8 20/27/3, I-9 21/14/15 (equal to T-1 on every
  world), UNDEFINED as FAILS 21/50 with bound 0.312, and draw sensitivity 0 HOLDS / 20 FAILS / 0 insufficient with 31–45
  defined.
- τ recomputed from `CAL_WORLDS.json` and equal to `TAU.json`:
  - main 39/49, 0/1, 43/44, 11/16;
  - I-6, I-7 and I-8 (D1 on draws 0–9);
  - all 20 alternative sets.

  τ_d = 0 because exactly 3 of the 40 calibration worlds have a deviation above 0, as the report's §8 says.
  `cal_worlds_sha256` in `TAU.json` matches.
- Detector diagnostic:
  - N1a, N1b and N2–N6 FAIL on 50 worlds;
  - N7 HOLDS on 3 (392347110, 479649863, 632991533), which is the G7a qualifier;
  - NT FAILS on 35 and is UNDEFINED on exactly the 15 worlds where T-1 is undefined.
- Descriptive arms as reported:
  - G8: 32/18/0, bound 0.524, 6 single-atom-only, hyp_count 10 / 21.5 / 78, whole grid 6;
  - all_true: 31 worlds, by α 31 / 8 / 3;
  - G7b: 43; cross-seed agreement: 3761/4065 and 2525/2706.
- Structure statements in §5, other than B1:
  - undefined worlds: 7 with no feasible k = 0 point, 7 with one, and 1 (193452299) with three equal points; its three
    points have identical metrics, so no increase is hidden by the equal uncertainty;
  - world-false class atoms spanned on 4 of 21 holding and 4 of 14 failing worlds;
  - largest increase on failing worlds from 124/2205 to 39/136.
- Honesty: the report says that FAILS does not show a rate below 0.80, that the cross-tabulation is post hoc and
  descriptive, that G1–G7a are checks of construction, that G7a was narrowed and all_true scores on 31 of 50 worlds, and that
  the run does not show what causes the failures. It claims no combined verdict.
- Deviations: the two F3 deviations (the cover note and the scripts outside `out/`) are listed. I found no other deviation
  from §8 steps 7–12 in the records or the clone, apart from the wording of B4.
- F3: re-running the frozen `audit/v03/f3_compare.py` on the copies in `part2/run/v03/` and `f3_agent/` gives a
  `F3_COMPARE.json` byte-identical to the committed one, with 0 disagreements. The agent's `code/f3.py` imports only the
  standard library.

**Provenance**
- Salt: `run/v03/SALT.json` and `SALT_RECORD.json` have the same salt (`a3cf5b65…c5dad3`), the same freeze commit
  (`5de2da80…90bf59`) and the same core hash (`2bfd7ec1…2d67a8`). The record's SHA-256 (`711603fc…8c8f03`) equals the value
  in SALT.json and in the freeze record, and the record is read-only. The core hash is the same in `TAU.json`,
  `CAL_WORLDS.json`, `TEST_WORLDS.json`, `RESULTS.json`, `VERDICTS.json` and the clone's manifest, which lists 177 files.
- Clone, manifests: in the clone, `python -m audit.freeze verify prereg/v03/FREEZE_v0.3.json` gives `FREEZE OK`, and so
  does `prereg/FREEZE_v0.2.json` (only "WRITABLE" warnings, expected in a clone). Exactly one commit touches each manifest:
  5de2da8 for v0.3 and 8b09a6f for v0.2.
- Clone, commit order: freeze 5de2da8, then salt 898cc13, then calibration 6cd2408 (CAL_WORLDS.json and TAU.json), then
  test outputs ecef50f (TEST_WORLDS.json, RESULTS.json, VERDICTS.json, outputs_input/, outputs_results/).
  - Each of these files is touched by exactly one commit (`git log --full-history`).
  - Each commit is a strict descendant of the one before (`git merge-base --is-ancestor`, and not the other way round).
  - The history is linear. The later commit 5ffa46a adds F3_COMPARE.json, f3_agent/ and RUN_RECORD.md.
- Clone, file identity: all 283 files in `part2/run/v03/` are committed in the clone and byte-identical to its copies, and
  the clone has no other file in `run/v03/`. `part2/FREEZE_RECORD.md` is identical to the clone's. The draft report is not
  in the clone (expected).
- Part 1 basis: every file of `part1/repo/` is byte-identical to the clone's HEAD. The 19 manifest files missing from
  `part1/` are exactly the gate certificates and the two GATE_TOOL.json files that were withheld.
- Seeds, recomputed from core and salt by the §7 formula, equal every world, encoder and aux seed in `TEST_WORLDS.json`
  (draws 0–51) and `CAL_WORLDS.json` (main set and 20 alternative sets), rejected draws included.
- Worlds: the frozen code regenerates the 50 test and 40 main calibration worlds with the recorded world hash, encoding hash
  and |H|, and finds each one valid under D5. The 3 rejected draws (test 0 and 31, calibration 18) are rejected for
  |H| < 10 (6, 9 and 7).
- Independent rerun of the test step: I called the frozen `run_test` directly (without the git checks, which this task
  does not allow), with the committed salt and calibration files, into `out/scratch/rerun_v03/`. It ran 581 s, recomputed
  the calibration and every τ, and passed F1, F2 and F4. All 183 outputs are byte-identical to the committed ones:
  TEST_WORLDS.json, RESULTS.json, VERDICTS.json (SHA-256 `a63bad63…66bd153`, as the report says) and the 180 per-world
  files.

## Later thoughts on Part 1

- **A1 (draw dependence)** did not matter here: T-1 FAILS under the main τ, under all 20 further draws and under I-7.
- **A2 (floor)** decided nothing: I-9 equals T-1 on every world.
- **A3 (UNDEFINED)** cannot lift a FAILS. With UNDEFINED counted as FAILS the share is 21/50.
- **A5 (the H closure in F3)** did not arise: the agent used two closure algorithms, checked SPEC §8's H assertions and had
  0 disagreements.
- **A7 (G7a)** came out as predicted: HOLDS, with the qualifier on 3 worlds.
- **The main τ_s (39/49 ≈ 0.796)** is near the top of the Q-40 range on development data (0.736–0.800). This plausibly
  explains why 7 test worlds have no feasible k = 0 point and why the default (α₀, 0) is feasible on only 35, at the low end
  of the development range 33–47. This is draw variability, not a defect, and it did not decide the verdict.

## What I could not check

- When each commit was pushed, and the author's approvals: the clone shows commit order and content, not push times.
- The designer's own reproduction run and the F3 transcript. My rerun, above, reproduces the outputs, but it is not that
  run.
- The gate certificates: not examined, by choice. They are gate outputs, and the report's gate row was outside the listed
  checks.
