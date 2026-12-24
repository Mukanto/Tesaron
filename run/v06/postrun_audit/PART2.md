# Part 2: the results, the report and the provenance

`PART1.md` was finished and set read-only before `part2/` was opened (SHA-256 `13ef3bdeeceb285422549d137b93e5fd3e6da94433b0fa928cae9494bf297c2a`). "Draft" is `REPORT_v0.6_DRAFT.md`.
"Audit arms" are my own computations on the run's 30 worlds from `F3_INPUTS/` (`out/scratch/code/extras.py`): post hoc, no result of the study.

**The verdict stands.** I recomputed it from the inputs with a third, separate program, and every value agrees. The findings concern what the draft says about it.

| Id | Severity | Location | Claim | Failure scenario | Verdict impact |
|---|---|---|---|---|---|
| B1 | High (a sentence is false) | Draft §1, first bullet | "learns … from three quarters of the atom clusters … and **scores the claims of the remaining quarter (four folds, each held out once)**" does not describe what is scored. | Of the 26,605 scored claims, 10,990 (41%) are on atoms of the held-out fold. 9,600 (36%) are on class atoms, which belong to no fold; the 60 OC claims of a world are scored in all four passes. 6,015 (23%, all in D) are on relation atoms of **other** folds, whose reports, where there are any, trained the degrees. A reader takes 0.686 as a held-out result, although OC, which carries 68% of the distance from 0.50, is never held out. §8 of the draft says so for OC, so the draft contradicts itself. | None. |
| B2 | Medium | Draft §7, bullets 1 and 3 | **"H1 is supported, and clearly"** reads the size of the test as strength of the system. The arm without learning passes the same test with a **larger** t. | Same statistic, same 30 worlds: arm E (equal degrees) mean 0.636, t = 26.9; L mean 0.686, t = 25.7. Audit arms: L's degrees inverted 0.622, t = 18.4; the **true reliabilities inverted** 0.594, t = 14.6, and all 30 worlds above 0.50. The draft gives E's level, but not that the verdict itself does not separate L from E or from a system that ranks its sources backwards. | None on the verdict; it is A1 of Part 1, confirmed on the run's worlds. |
| B3 | Medium | Draft §1 ("the learned degrees against shuffled ones (H3)"), §5 (the ΔHeterogeneity sentence), §7 bullet 4 | **0.013 is not the difference between the learned and a random assignment.** Arm S swaps degrees inside matched pairs only and keeps the learned order between the pairs. Neither the run's report nor the draft says this. | Audit arm: L's degrees permuted over all eight sources (20 permutations per fold) give 0.654. L − that = 0.032 (OR 0.091; positive in 27 of 30 worlds); S − that = 0.020. So 0.020 of the printed ΔHeterogeneity of 0.037 is learned order that S retains. A reader concludes that correct assignment adds 0.013. The conclusion "not established" stays right: opportunity and coverage can explain either number. | None (descriptive). |
| B4 | Medium | Draft §7 bullet 2 ("OR is at 0.621"); `REPORT.txt`, block 3 and the structural reports | **The OR value is a mixture that the report does not show.** For the negative claims, two thirds of OR, the learned scores order nothing. | Run's worlds, arm L: AUC 0.886 for the 2,982 positive OR claims, 0.495 for the 6,216 negative ones (68%). With random degrees: 0.836 and 0.388. The gap comes from the reporting rates (0.75 for true base atoms, 0.03 for false atoms) and the max over reporters. A reader of "0.621" expects some ordering in both kinds. | None. |
| B5 | Low | Draft §5, "The highest-scored claims"; §7 bullet 7 | **The summary is less than §3.3 (V1) defines,** and the output file is not named. V1 asks for U4's summary (SD, median, quartiles) and says that a mean over worlds can hide a world with a strong deterioration. | The table holds means only. "The highest scores had fewer errors than their component in all three components" is true of the means; in OR the set was not better in 3 of the 30 worlds. The file with the counts (`HIGHEST_SCORED.json`) is neither named nor in the results commit. | None. |
| B6 | Low | Draft §4, §9; PREREG §6.1 (register), §8 steps 10.3 and 13.7 | **Records that the PREREG wants named are missing.** | Not in the draft: the register line with role, folder and time; `COMPARE_1.json`, `INPUT_CHECK_1.json`, `PRR_RESULT.json`, `FINAL_RECORD.md`, the transcript with its SHA-256 before and after the removal of identifiers; the record of the release of the salt. A reader cannot check §4 of the draft from what it names. | None. |
| B7 | Low | Draft §8 and §5; PREREG §9, "Sentences of the run's own report", 1 and 2 | **The replacements are made, but not exactly as announced.** | §8 says that one sentence is replaced. It also keeps the second half of the old sentence as a new one ("The plasmode's boundary rate … comes from synthetic scores."), which §9 does not contain. The sentence beside the identity of the means (no. 2) is added without saying that it comes from §9. | None. |
| B8 | Low | Draft §2 ("F1 to F8 passed"; "`report` was called only after that"); §4, row "Values compared" | **Three statements have no record where the draft points.** | The run package records seven pre-run checks and `f6_ok`; F1–F5, F7 and F8 follow only from the code, which gives no valid outcome if one fails. No log shows when `report` was called or whether a file was read between 17:29:23Z and 17:30:01Z; this belongs in §9 (attested). The count 143,884 comes from an extra comparison of the Independent session, not from `compare.py`. | None. |
| B9 | Low | Draft §10, "A process argument" | **The deviation has no time.** | Before the results commit, a salt in a process argument is a breach of confidentiality; after it, it is nothing. The draft does not say which. The other deviation is dated (17:00:04Z). | None expected: the draft speaks of a local process. |
| B10 | Low | Draft §7 bullet 5 | **"As in v0.5, a clear ordering on average"** compares two measures. PREREG §2 says that no AUC on v0.5 worlds was computed by anyone; v0.5 showed pooled band errors that fall (0.507, 0.367, 0.179). | A reader takes it that v0.5 had a macro-AUC result. | None. |
| B11 | Low | Draft §7 bullet 5 | **The band criterion is summarized from the in-sample version only.** §8 says that this version gives no evidence about unseen data. | "In some worlds" describes 4 failures in 30. In the cross-fitted rows, which §7 leaves out, HOLDS are 11 of 18, 8 of 17, 12 of 18 and 10 of 17 evaluable worlds, and 12 or 13 worlds per fold are undefined. | None. |

## Part 1 against the run

- A1 confirmed (B2), A2 confirmed (B3), A3 confirmed (B4). A8 confirmed: the ≥ 5/≥ 5 subset is all 30 worlds, so its numbers repeat the main ones and test nothing.
- A4 closed for this run: my own PCM (centres from the prototypes, η = 2σ², m = 2) gives all 1,800 class degrees within 2.9 · 10⁻¹⁵. A5 closed: my scores start from my own d_s and equal the run's.
- A6: no world was rejected; |H| lay between 19 and 300, so the truth-based validity rule excluded nothing. A7, A10: did not occur.

## 1. The run's report

- **Numbers:** I rendered 164 numeric lines with my own code: 34 of blocks 1 to 7 from `RESULTS.json`, 130 of the further analyses from my own recomputation. All 164 stand in `REPORT.txt` character by character.
  This includes the parts that PRR does not cover: E_min/E_max, in-sample and true-reliability arms, pooled AUC, the three masks, contested atoms, ≥ 5/≥ 5, T-2-L, T-2-Flat, T-2-S, the cross-fitted rows, the structure counts.
- **Rounding** (three, two and four decimals), the counts, the outcome (t = 25.6895 ≥ 1.6991, exact comparison) and the marked row (supported, T-2 fails: 26 HOLDS, 28 needed) are right. No discordance: the bound is 0.674.
- **Fixed sentences:** all verbatim those of the PREREG. Two lines restate it in other words: the ΔHeterogeneity sentence and the K0 note. The order of the blocks is that of §4.

## 2. The draft

- **Quotations:** every quoted line equals a line of `REPORT.txt`, except the replaced limitation (B7). Left out are only the first line, the headings, the replaced sentence and the "=>" of the table; the applicable row is named.
- **Numbers of the draft's own text:** lowest 0.581, highest 0.759, OR 2 of 30 and D 7 of 30 at or below 0.50, E above 0.50 in every world, 0.584 in 10 worlds, 0.460, the table of the highest-scored claims, 9,197 of 9,198 OR scores equal to a source degree, all hashes, ids and times: right. The p of the PRR agent (8.427925584491927e-22) stands in none of my files; mine is 8.4279255844922e-22.
- **§4, §8 step 14:** all blocks, the further analyses, the limitations and the six attested points are there. Open: the two placeholders ⟨STATUS⟩ and ⟨AUDIT⟩, and B6.

## 3. Provenance

- **Manifests:** in the clone v0.6 (with coverage), v0.5, v0.3 and v0.2 verify ("FREEZE OK"). I recomputed the core hash from the file table: `534d49f5…3855eea6`. One commit touches the v0.6 manifest.
- **Commits after the freeze:** `efc3842` changes only `FREEZE_RECORD.md` (the old bytes are its prefix); `2a34bf1` adds only `SALT.json` and `SALT_RECORD.json`; `861591b` adds only the run's files. Each file under `run/v06/` is touched by one commit.
  Nothing else changed since the freeze, and `audit/`, `tesaron/`, `tests/` are the same as at the gate certificate.
- **Files:** `part2/run/v06/` equals the clone (44 files), and so does the freeze record. All 38 entries of `RUN_MANIFEST.json` hold. The PREREG I read in Part 1 differs from the frozen one only by the parts given in `part2/prereg_later/`.
- **This session's records:** the SHA-256 of `SALT_RECORD.json`, the salt's digest, the manifest hash and the 4,329 bytes of the run log are equal. The published log has no later line, so its final hash equals the prefix hash.
- **Run log:** 40 events, unbroken numbers, one `started`, `package_started` and `written` with the manifest's hash. The chain check saw public `main` = `efc3842`, so the salt commit was not on it.
- `run_v06 report` in the clone passes its checks and prints `REPORT.txt`; `highest_scored.py` gives the bytes of `HIGHEST_SCORED.json`; `check_inputs.py` gives the bytes of `INPUT_CHECK_1.json`.

| Event | UTC, 2026-12-24 | Source |
|---|---|---|
| Freeze commit `48e0037` | 15:31:12 | git, freeze record |
| Public `main` seen, draw | 16:55:40, 16:55:41 | salt record |
| Addendum commit `efc3842` | 16:59:00 | git |
| Release check | 16:59:41 | `RELEASE_CHECK.md` |
| Salt commit `2a34bf1` | 17:00:04 | git |
| Start, `written` | 17:07:24, 17:29:23 | run log |
| Receipt | 17:30:01 | receipt record |
| Results commit `861591b` | 17:31:33 | git |
| `reproduce` | 17:31:58 to 17:52:42 | `part2/reproduce/` |

The order is the prescribed one. All times are local clocks of one machine.

## 4. What the recomputation does not cover

- **Seeds:** all 1,473 derived with my own code from core hash and salt: equal in value, k and order; no collision (every k = 0).
- **Arrays:** the 30 split permutations and the 10,000 × 30 bootstrap array drawn with NumPy from my seeds: equal, with their provenance.
- **Worlds:** the 30 attempts generated with the frozen code from my seeds: generation, validity, vocabulary, rules, report rows, class units, truth map and the world and encoding hashes are equal. **This shows determinism, not correctness.**
- **Beyond that, with my own code:** the truth map is the least model of the base facts and classes under the positive rules; |H| agrees; the class degrees agree (above); the observed reporting rates are 0.7503 and 0.0301 (set: 0.75 and 0.03),
  and 76.1% of the reports are correct (76.2% expected). I did not write the generator again.
- **Everything PRR covers,** also once more: 2,284 comparisons of values and objects with `RESULTS.json`, no difference; p differs by 3 · 10⁻³⁵.

## 5. What I could not check

- When and in what order the commits were **pushed**, and that the freeze was public before the draw: git holds commit times only.
- That the salt was drawn once, that nobody computed the result before the start, that no real AUC was seen before the freeze, that the agents named are all. These rest on records.
- The agent's `PRR_RESULT.json` and its transcript were not in my folder; I saw the final record and `COMPARE_1.json`, whose hashes agree. I did not run `reproduce`; its record is consistent.
- The plasmode numbers (HB, K0) come from sealed files that I did not open. The verification tools hashed these files in the clone; nothing of their content was read.
- This audit was made by an agent of the same model family that designed and coded the study.
