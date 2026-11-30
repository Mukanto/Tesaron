# Blind post-run audit of Tesaron v0.5, Part 2: the results, the report and the provenance

`part2/` was opened only after `out/PART1.md` was complete; PART1.md was not changed afterwards. Besides the task folder, I
read only the two records `E:\Independent\tasks\tesaron_v05_salt\SALT_RECORD.json` and `VERDICTS_HASH_RECORD.json`.

The public repository was cloned once into `out/scratch/clone/`. Git was used only inside that clone, against its own
origin, and the reproduction ran there too.

**Result under audit.**
- **T-2:** 40 HOLDS, 10 FAILS, 0 UNDEFINED; Wilson lower bound 0.693; verdict FAILS ("not demonstrated").
- **R (given degrees):** 49 of 50 HOLDS (Wilson 0.915).
- **Meaning row:** "not demonstrated | holds".

| Id | Severity | Location | Claim | Failure scenario | Verdict impact |
|---|---|---|---|---|---|
| B1 | medium | REPORT §8 ("Arm R separates the first; arm M1 separates the second"), §7 "Sensitivity", §1 (m = 4) | The report treats the change of density as separated and the choice of m as settled. It is neither (Part 1 A2 and A5). | **M1 is confounded:** at m = 1 the encoder draws another D_derive sample of feature rows, so every class typicality differs. M1 therefore changes class evidence as well as reports. **m sits on a knife edge:** m = 4 met the density criterion at exactly 5. On development worlds the next grid value, m = 5, gave 47 of 50 HOLDS (HOLDS) against 40 of 50 at m = 4. The test share is exactly 0.80, the same 40 of 50, and M1 drops the learned system to 20 of 47. A reader of §8 concludes the world change is controlled and density is not a factor in "not demonstrated". | None on the verdict, which follows the frozen rule. It weakens the reading of "not demonstrated" and of §8's limitation. |
| B2 | low | REPORT §5 "The 10 worlds where T-2 fails", §7 "Where the learned system fails …" | The report says it does not show why the ordering breaks, and that is accurate. But the per-world data show a concrete mechanism the report omits: cascades of wrong derived statements at one degree level (Part 1 A3). | **On each of the 10 failing worlds,** one degree level carries 40–78% of the failing band's wrong statements. Example: world 507545918, band 1 at degree 0.8: 70 statements, 56 wrong, 56 derived. **Over all worlds,** 71% of wrong statements are derived, and the largest single-degree group holds a median of 55% of a band's wrong statements. The failures therefore turn on where a few cascading reports fall, not on broad disorder of the degrees. | None. Missing context for "This does not show that the system cannot learn its degrees". |
| B3 | low | REPORT §8 ("its verdict depends on the number of bands and on the tolerance (B2, B5, Z)") | The arms show dependence on the number of bands only. | Z (tolerance 0) leaves the learned verdict where it is: 38 of 50, not holding, like T-2's 40 of 50. No looser tolerance was run. | None. |
| B4 | low | REPORT §7 ("B2 asks only whether the upper half is not more often wrong than the lower half") | The sentence drops the tolerance. | B2 holds when the upper half's error is at most the lower half's plus 1/20 (PREREG §3.4). | None. |
| B5 | low | REPORT §5 failing-worlds table and "With the given degrees, all 10 hold"; §7 "On all 10 worlds where the learned system fails, the given system holds" | These are post hoc, not pre-registered analyses. They are labelled "descriptive" but not "post hoc", and they invite the learned-against-given comparison that PREREG §4 says was not registered. | The "broken step" classification and the per-world pairing with R appear nowhere in PREREG §3–§4. §7 adds "No comparison of the two systems was pre-registered" to only one of the two places. | None. |
| B6 | low | REPORT §4 ("seed derivation, world generation and validity, which the post-run audit recomputes") | This audit recomputed the seed derivation independently. World generation and validity were recomputed only by `reproduce`, which reruns the same code, so they have no independent check (Part 1 A8). | `WORLDS.json` world and encoder seeds and all 1,000 arm-S permutations equal my own hashlib implementation of the formula. The world canonical hashes match only because the same generator reran. | None. |
| B7 | low | REPORT §2 "No pilot" | The paragraph omits that the learned-against-true Spearman was computable before the freeze from the committed density JSON and the public reliability formula (Part 1 A7). | From `DENSITY_STUDY.json` alone: median 0.512, positive on 88 of 100 worlds at m = 4. The run's value is 0.560, positive on 46 of 50. | None. |

## The report against the results: checked and found sound

- I rebuilt the verdict table and the whole `report` block of `VERDICTS.json` from `PER_WORLD.json`, in draw order, with the frozen `build_verdicts`; both are identical. I also recomputed the T-2 and R outcomes and the bands of every world from the per-world statements (0 mismatches).
- The verdict is the one PREREG §3.3 and §4 give. 40 of 50 holds gives a Wilson bound of 0.6927, below 0.80 with at least 16 defined, so FAILS. The first failing world is 713721082 (draw 1), and the FAILS sentence is the one used.
- The follow-up sentences are the ones PREREG §4 selects. With FAILS and 40 > q₉₅ = 36, the follow-up is "above …"; q₉₅ ≠ d, so there is no note. No qualifier is printed, since it applies only to a HOLDS. The meaning row is (FAILS, R holds).
- Every fixed sentence, the expected-verdict paragraph, the meaning row and the limitation sentence appear verbatim in the draft. The limitation appears twice, next to the verdict and in §8. The expected-verdict paragraph appears next to the verdict.
- Every count, bound and descriptive value in the draft equals VERDICTS.json and PER_WORLD.json:
  - the arms table: all 17 rows;
  - the I-table, including B5's 10 of 48 and M1's 20 of 47 and 37 of 48;
  - flat: 30.13 / 30.04, q₉₅ 36, pooled 3256/9231 = 0.353 and 6377/18455 = 0.346;
  - arm S: 32.30, 0 undefined, 0.0158;
  - Spearman: 0.560 and 46 of 50;
  - the pooled band errors;
  - statements per world: 323 (255–832) and 324; smallest band 93 (68) and 94.5 (54);
  - contested and tie counts: 1905 / 69 and 1898 / 76;
  - NT2: 1 and 1;
  - the 10 failing worlds: draws, seeds, band sizes, errors and broken steps; all 10 hold with the given degrees, and in all 10, e₂ < e₀.
- The draft has every element PREREG §4 and §8 step 12 require: the per-world counts, the arms table, the fixed wording, the expected-verdict paragraph, the meaning row in the interpretation section, and the limitation sentence.
- The controls F1, F2, F4 and F5 are recorded as passing on all 50 worlds in PER_WORLD.json. `F3_COMPARE.json` shows 0 disagreements on 50 worlds. The F3 agent's notes describe an independent brute-force cross-check.
- Deviations: the progress lines of `test`, F3 opening PREREG §6, and the three state-dependent tests repaired before the freeze are all disclosed. I found no undisclosed deviation in the files I could read, apart from B5 (post hoc analyses not labelled as such).

## Provenance

| Check | Result |
|---|---|
| Salt, freeze commit and core hash: `SALT.json` against `SALT_RECORD.json` | equal: salt `30d3295f…96be14`, commit `60a988f4…`, core `431ea87a…`; `SALT.json`'s `independent_record_sha256` equals the SHA-256 of `SALT_RECORD.json` (`3646a0bf…`) |
| SHA-256 of `VERDICTS.json` against `VERDICTS_HASH_RECORD.json` | equal: `4099d765…dbb2486c` (recorded 18:33:24Z, head `2ad23b9`) |
| Clone: `python -m audit.v05.runner.freeze verify --coverage` | FREEZE OK (only "WRITABLE" warnings, expected in a clone) |
| Clone: the v0.3 and v0.2 manifests | both FREEZE OK |
| Manifest touched by exactly one commit | `60a988f` only (`git log --full-history`) |
| `run/v05/SALT.json` | one commit, `2ad23b9` |
| WORLDS, PER_WORLD, VERDICTS, RUN_META and all 50 F3_INPUTS files | each touched by exactly one commit, `2e3fa40` |
| Commit order | `60a988f` → `2ad23b9` → `2e3fa40`, each an ancestor of the next (`merge-base --is-ancestor`, exit 0), and all on `origin/main`. Commit times: 18:16:30Z, 18:21:17Z, 18:35:05Z. The salt was drawn at 18:19:50Z, the run reported 18:21:34Z to 18:33:01Z, and the hash was recorded at 18:33:24Z, all in order. |
| Files in `part2/run/v05/` against the clone | all 121 files are tracked in the clone and byte-identical, including F3_COMPARE.json and f3_agent/. `FREEZE_RECORD.md` is identical too. |
| Seeds | world and encoder seeds, draw indices and the arm-S permutations recomputed independently from core and salt: all equal. VERDICTS world hashes equal WORLDS.json. |
| Reproduction | done: `python -m audit.v05.runner.run_v05 reproduce` in the clone at `4163d48` (a descendant of the result commit) printed "REPRODUCED: byte-identical", with VERDICTS.json SHA-256 `4099d765…` on both sides. WORLDS.json, PER_WORLD.json and all 50 F3_INPUTS files are byte-identical too. RUN_META.json differs only in `seconds_per_world` and `seconds_total`. Same code and same machine, so this checks determinism, not independent correctness. |

Not done: an independent re-implementation of world generation and validity (outside this task's scope and tools). I
could not check whether the designer's local runs, other than the recorded one, happened; only transcripts can show that.
