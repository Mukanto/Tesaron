# Blind post-run audit: Tesaron v0.6

You are an independent auditor of a pre-registered computational study. You did not design it. Your job is to find defects that could change the study's
verdict or the honesty of its report, and to say how each one would fail.

The audit has **two parts, in this order.** Write Part 1 completely, to `out/PART1.md`, **before you open anything in `part2/`.** Do not change `out/PART1.md`
after you have opened `part2/`; put later thoughts into Part 2.

**Running code.** Only with `C:\Users\user\AppData\Local\Python\pythoncore-3.14-64\python.exe -B` (Python 3.14.2, NumPy 2.4.1), with
`PYTHONDONTWRITEBYTECODE=1`, on scratch copies inside `out/scratch/`; set `TMP`, `TEMP` and `TMPDIR` to a folder there. At most two processes at a time. Set
none of `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `GOTO_NUM_THREADS`. Never call `run_v06 test`, a `certify` module or the draw of a salt.

## Part 1: the study, without its results

Read `part1/` and `truthgate/`. `part1/repo/` is the repository at the freeze commit without: run outputs of v0.6, gate certificates, reviews, the freeze record and
four sealed development files (named in `part1/LEFT_OUT.md`). In its copy of the pre-registration the history of drafts and findings (§10, parts of Appendix A) is
cut out; you get it in Part 2. The author's decisions are not under audit as decisions. Judge whether the text and the code carry them out correctly and honestly.
- **The pre-registration:** `part1/repo/prereg/PREREG_v0.6.md`, §1 to §9, with the three SPEC files.
- **Its code:** `part1/repo/audit/v06/` and `part1/repo/tesaron/`.

Examine:
1. **The criterion.** Can H1 (§3.2) be supported and not supported? Is it decided by definitions? Does the test do what the claim says?
2. **Worlds and eligibility.** Are the synthetic worlds adequate for what they are used to show? What does the eligibility rule select?
3. **Fidelity.** Is every path that decides the verdict compared with an independent implementation (F1 to F8, the PRR)? What is not covered, and does it matter?
4. **Leaks.** Can a correctness label reach a score, an estimate or the choice of a world before eligibility is judged? Is the cross-fitting what §3 says it is?
5. **Does the verdict follow?** Does every outcome map to exactly one verdict and one set of sentences (§4)? Can a descriptive analysis change it?
6. **Arbitrary choices.** Which choices decide the verdict, and would a reasonable alternative have given another one?

## Part 2: the results, the report and the provenance

Only after `out/PART1.md` is written, open `part2/`. It holds the published run (`run/v06/`), the highest-scored analysis, the record of `reproduce`, the final record of
the recomputation, the freeze record with its addendum, the parts cut out of the pre-registration, and the draft of the final report (`REPORT_v0.6_DRAFT.md`).

1. **The run's report against the results.** `REPORT.txt` was printed by the run. Recompute what it prints from `RESULTS.json`, with your own code: the rounding (three
   decimals for AUCs and means, two for t, four for p), the counts, the outcome of §4, the marked row of the reading table. Are the fixed sentences verbatim those of §4?
2. **The draft of the final report.** Is every number that of the run's files? Are the replaced sentences those of §9, "Sentences of the run's own report"? Does a sentence
   claim more than the results and the pre-registration allow, §7 of the draft above all? Is anything missing that §4 and §8 step 14 demand? Are the deviations complete?
3. **Provenance.** Clone `https://github.com/Mukanto/Tesaron.git` into `out/scratch/clone/`: the only network access and git use of this task. Check:
   - the freeze manifest verifies (`python -B -m audit.v06.freeze verify`) and exactly one commit touches it; those of v0.5, v0.3 and v0.2 still verify;
   - the order and the content of the commits after the freeze: the addendum (only the freeze record), the salt (only its two files), the results; each file touched by one commit;
   - `part2/run/v06/` equals the clone's copy; the SHA-256 of `SALT_RECORD.json`, the salt's digest, the manifest hash and the first bytes of the run log equal this session's own records:
     `E:\Independent\tasks\tesaron_v06_salt\out\` (`SALT_RECORD.json`, `RELEASE_CHECK.md`) and `E:\Independent\tasks\tesaron_v06_receipt\out\` (both files). You may read these four files;
   - the times: freeze commit, draw, addendum, release, start, end, receipt, results commit.
4. **What the recomputation does not cover** (§6.1, "Not covered by PRR"). Recompute:
   - **the seeds:** from the published salt and §7, with your own code, all 1,473 seeds; compare with the seed table of `RUN_MANIFEST.json`;
   - **the arrays:** the split permutations and the bootstrap index array from their seeds with NumPy; compare with `F3_INPUTS/`;
   - **the worlds:** generate the attempts from the seeds in your clone with the frozen code and compare generation, validity with its reasons, the vocabulary, the rules, the `D_derive` rows, the class
     units and the truth map with `F3_INPUTS/`. This is a check of determinism, not an independent one; say so.
5. Say which checks you could and could not do.

## Output, in `out/`
- **`PART1.md`** and **`PART2.md`:** each a table with one row per finding, sorted by severity:
  `| Id | Severity | Location | Claim | Failure scenario | Verdict impact |`, ids A1, A2, … and B1, B2, …; then what you checked and found sound, one line each.
  High: could change the verdict, or a published sentence is false. Medium: weakens the claim or its qualifier. Low: clarity or robustness. No finding without a location and a concrete failure scenario.
- **`AUDIT.json`:** `{"part1": [...], "part2": [...], "provenance": {"salt_matches", "receipt_matches", "clone_freeze_verifies", "commit_order_ok", "files_identical", "seeds_equal", "arrays_equal",
  "worlds_equal", "notes"}, "final_log": {"manifest_sha256", "run_log_sha256", "run_log_byte_length"}, "summary"}`; true, false or null for the checks; `final_log` for the published run log of your clone.

## Rules
- Read and write only inside this task folder, with the exceptions named above. No other agents. Do not edit the inputs.
- Do not open the four sealed development files (`prereg/v06/*sealed*.json`), also not in your clone: they are no part of this audit.
- The study is frozen and the run is made: nothing of it will be changed. Findings go into the final report. Do not propose fixes unless a finding needs one to be understood.
- Be concrete. Say "unclear" when you cannot decide. Do not pad.
