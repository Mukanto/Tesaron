# Blind post-run audit: Tesaron v0.5

You are an independent auditor of a pre-registered computational study. You did not design it. Your job is to find
defects that could change the study's verdict or the honesty of its report, and to say how each one would fail.

The audit has **two parts, in this order.** Write Part 1 completely, to `out/PART1.md`, **before you open anything in
`part2/`.** Do not change `out/PART1.md` after you have opened `part2/`; put any later thoughts into Part 2.

**Running code.** You may run Python, but only with this interpreter:
`C:\Users\user\AppData\Local\Python\pythoncore-3.14-64\python.exe` (Python 3.14.2, NumPy 2.4.1).
- Run it only on scratch copies inside `out/scratch/`. Make the copies writable.
- Set `PYTHONDONTWRITEBYTECODE=1`, and `TMP`, `TEMP` and `TMPDIR` to a folder inside `out/scratch/`. Set
  `TESARON_SKIP_GIT_TESTS=1` if you run the unit tests on Part 1's copy.
- Do not run any `certify.py` (`audit/gate/`, `audit/v03/gate/`, `audit/v05/gate/`).
- Part 1's copy lacks the gate certificates and the `GATE_TOOL.json` files, so the unit tests and checks that read them
  fail there; that is expected and is not a finding.

## Part 1: the study, without its results

**Files you may read in Part 1:** everything in `part1/` and `truthgate/`.

`part1/repo/` is the study's repository at the freeze commit. It lacks:
- the run outputs;
- the gate certificates;
- the blind reviews;
- the freeze records;
- the reports of earlier versions.

What is under audit:
- **The pre-registration:** `part1/repo/prereg/PREREG_v0.5.md`, with `part1/repo/SPEC_v0.5.md`,
  `part1/repo/SPEC_v0.3.md` and `part1/repo/SPEC.md`.
- **Its code:** `part1/repo/tesaron/` and `part1/repo/audit/v05/`, which uses parts of `audit/` and `audit/v03/`.

Versions v0.2, v0.3 and v0.4 are earlier, closed studies. Read them only where v0.5 refers to them.

The author's decisions in PREREG §1 (decisions 1–8) are not under audit as decisions. Judge whether the text and the
code carry them out correctly and honestly.

**Do not read in Part 1:** anything in `part2/`.

Examine, following `truthgate/protocol/templates/BLIND_AUDIT_PROMPT.md` (sections "What to examine" 1–6):
1. **Criteria.** Can T-2 (PREREG §3) hold and fail? Is it decided by definitions? Does it do what its pre-registered
   claim says? Is UNDEFINED handled as the pre-registration says, per world and in the aggregate?
2. **Worlds.** Are the synthetic worlds (SPEC_v0.5 S-13, on SPEC_v0.3 S-10) adequate for what they are used to show?
   Was the density chosen as PREREG §2 and §8 say (`prereg/v05/DENSITY_STUDY.json`)?
3. **Fidelity.** Is every code path that decides the verdict compared with an independent implementation (PREREG §6.1:
   F1, F2, F4, F5 and F3)? What is not covered, and does it matter?
4. **Controls.** Can the degree-reversal twin NT2 (§6.2) and the gate study (§6.3) make T-2 fail? Could either pass
   vacuously?
5. **Does the verdict follow?** Does every outcome pattern map to exactly one verdict and one set of sentences (PREREG
   §4)? Do the interpretations and arms (§5, §3) change the verdict?
6. **Arbitrary choices.** Which choices decide the verdict, and would a reasonable alternative have given another one?
   Among them: the bands, the tolerance, the floor, α_e, m, the Wilson rule.

Also examine the claim that no pilot was run (PREREG §2, with its disclosed exception): could a T-2, arm, twin or
benchmark outcome on a v0.5 world have been seen before the freeze?

The study had two blind reviews before the freeze. You do not see them. Report what you find yourself.

## Part 2: the results, the report and the provenance

Only after `out/PART1.md` is written, open `part2/`. It holds:
- **`part2/run/v05/`:** the run's outputs as committed:
  - the salt, the worlds, the per-world results, the verdicts and the run metadata;
  - the F3 inputs, the F3 comparison and the F3 agent's files.
- **`part2/FREEZE_RECORD.md`:** the freeze record.
- **`part2/REPORT_v0.5_DRAFT.md`:** the draft report.

Examine:
1. **The report against the results.**
   - Does the draft report state the verdict and every count, bound and descriptive value exactly as in
     `part2/run/v05/VERDICTS.json` and `PER_WORLD.json`?
   - Are the fixed sentences verbatim, and are they the ones PREREG §4 selects for these results?
   - Is the verdict the one PREREG §3 and §4 give for these counts? You may recompute the verdict table from the
     per-world results.
2. **Honesty of the report.**
   - Does any sentence claim more than the results and the pre-registration allow?
   - Is anything missing that the pre-registration requires (PREREG §4 and §8 step 12: the per-world counts, the table
     of the arms, the fixed wording, the expected-verdict paragraph, the meaning row, the limitation sentence)?
   - Are the deviations complete?
3. **Provenance.**
   - **The salt and the hash of the verdicts.** Your own session wrote two records when it drew the salt and when it
     received the hash. You may read these two files outside this folder:
     - `E:\Independent\tasks\tesaron_v05_salt\SALT_RECORD.json`;
     - `E:\Independent\tasks\tesaron_v05_salt\VERDICTS_HASH_RECORD.json`.

     Check that:
     - the salt, the freeze commit and the core hash in `part2/run/v05/SALT.json` equal those of `SALT_RECORD.json`;
     - the SHA-256 of `part2/run/v05/VERDICTS.json` equals `verdicts_sha256` of `VERDICTS_HASH_RECORD.json`.
   - **The public repository.** Clone `https://github.com/Mukanto/Tesaron.git` into `out/scratch/clone/`. This clone,
     and git commands run inside it against its own origin, are the only network access and the only git use allowed
     in this task. In the clone, check:
     - that `prereg/v05/FREEZE_v0.5.json` verifies (`python -m audit.v05.runner.freeze verify --coverage`) and is
       touched by exactly one commit, and that `prereg/v03/FREEZE_v0.3.json` and `prereg/FREEZE_v0.2.json` still verify;
     - the commit order:
       - the freeze commit comes first;
       - then the commit that adds `run/v05/SALT.json`;
       - then the commit that adds the test outputs (`WORLDS.json`, `PER_WORLD.json`, `VERDICTS.json`,
         `RUN_META.json`, `F3_INPUTS/`);
       - each of these files is touched by exactly one commit, and each commit is a descendant of the one before
         (`git log --full-history`, `git merge-base --is-ancestor`);
     - that the files in `part2/run/v05/` that are committed in the clone are byte-identical to the clone's copies.
   - **Optional: rerun the test.** If you have the time, run `python -m audit.v05.runner.run_v05 reproduce` inside the
     clone (about 12 minutes). It reruns the test step into `run/v05_repro/` and compares `VERDICTS.json` byte for byte.
   - Say which of these checks you could and could not do.

## Output

Write to `out/`:
- **`PART1.md`** (before Part 2) and **`PART2.md`:**
  - each is a table with one row per finding, sorted by severity, in the format of `BLIND_AUDIT_PROMPT.md` (Id,
    Severity, Location, Claim, Failure scenario, Verdict impact);
  - use ids A1, A2, … in Part 1 and B1, B2, … in Part 2;
  - after each table, list what you checked and found sound, one line each.
- **`AUDIT.json`:**

  ```
  {"part1": [{"id", "severity", "location", "claim", "failure_scenario", "verdict_impact"}],
   "part2": [...],
   "provenance": {"salt_matches": true/false/null, "verdicts_hash_matches": ..., "clone_freeze_verifies": ...,
                  "commit_order_ok": ..., "files_identical": ..., "reproduced": ..., "notes": "..."},
   "summary": "..."}
  ```

## Rules

- Read and write only inside this task folder. The exceptions are the two records named above and the one public clone.
- No other agents. Do not edit the inputs.
- Do not propose fixes unless a finding needs one to be understood; a proposal is not an approval by the author.
- Be concrete. Say "unclear" when you cannot decide. Do not pad.
