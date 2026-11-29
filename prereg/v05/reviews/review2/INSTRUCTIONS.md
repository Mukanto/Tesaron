# Blind review 2 (targeted) of a pre-registration and its code: Tesaron v0.5, draft 3

You are an independent reviewer. You did not write this pre-registration or this code, and you have not seen any
discussion of them except the earlier blind review in `review1/`. Work only with the files in this task folder.

**Running code.** You may run Python, but only with this interpreter:
`C:\Users\user\AppData\Local\Python\pythoncore-3.14-64\python.exe` (Python 3.14.2, NumPy 2.4.1).
- Run it only on a scratch copy inside `out/scratch/`. Copy `repo/` there first and make the copy writable.
- When you run anything, set these environment variables:
  - `TRUTH_GATE_DIR` to this folder's `truthgate/` directory;
  - `TESARON_SKIP_GIT_TESTS=1`, so that the tests that need git are skipped instead of starting git;
  - `PYTHONDONTWRITEBYTECODE=1`;
  - `TMP`, `TEMP` and `TMPDIR` to a folder inside `out/scratch/`.
- Run the v0.5 runner (`audit/v05/runner/run_v05.py`) only in `dev` mode, with `--out` inside `out/scratch/`. Do not run
  `test` or `reproduce`, and do not create `run/`.
- You may rerun the density study (`audit/v05/density.py`, about 9 minutes) with `--out` inside `out/scratch/`.
- Do not run `audit/v05/gate/certify.py`, `audit/v05/runner/prefreeze_check.py`, `audit/v05/runner/clone_verify.py`,
  `audit/v05/runner/freeze.py`, or anything else that calls git. The gate certificate is given as a file.

## What you review

- **`repo/prereg/PREREG_v0.5.md`:** draft 3, not frozen. Its §10 ends with a table, "Repairs after blind review 1",
  listing how each finding of review 1 was handled, and a table of changes from the plan.
  - The author's decisions in §1 (decisions 1–8) are not under review as decisions. Decision 8 was made after review 1:
    "The verdict comes from T-2. A HOLDS shows that the system's confidence does not conflict with its accuracy." Do not
    judge that decision; judge whether the text and the code carry it out correctly and honestly.
  - The designer's choices are under review, among them: leaving out G1–G7a; the arms; dropping an equal-degrees arm;
    the gate's low-rate control in place of a second minus world; reading a flat error profile as consistent with the
    claim under decision 8.
- **`review1/REVIEW1.md` and `review1/REVIEW1.json`:** the first blind review, of draft 2.
- **The code:** `repo/audit/v05/` (stage 1 at the top level, unchanged since the density study; stage 2 and the repairs
  in `runner/`, `indep/`, `f3/`, `gate/`), `repo/prereg/v05/DENSITY_STUDY.json`, `repo/tests/test_v05_*.py` and
  `repo/tests/test_v05s2_*.py`. `repo/SPEC_v0.5.md`, `repo/SPEC_v0.3.md` and `repo/SPEC.md` are the specs. The gate
  certificate `repo/audit/v05/gate/t2.cert.json` was regenerated after the repairs.

## Context files (read what you need)

- **`repo/prereg/v05/PLAN.md`:** the plan, committed before any code.
- **`repo/REPORT_v0.3.md` and `repo/REPORT_v0.4.md`:** the predecessors (v0.4 holds studies D and P).
- **The gate and the protocol:** `truthgate/docs/GATE.md`, `truthgate/protocol/PROTOCOL.md`,
  `truthgate/protocol/CHECKLIST.md`.

## What to do

1. **Check the repairs.** For every finding of review 1 (R1-1 … R1-18), decide whether draft 3 and the code fixed it:
   fixed / partly fixed / not fixed / made worse. Give the evidence: the section, or the file and line.
2. **Look for new defects that the repairs introduced,** and for anything review 1 missed in the parts the repairs
   touched. In particular:
   - arm S (the permutations and their seeds, h_w, the Poisson-binomial probability), arm O, arm M1, the flat-profile
     benchmark (the exact sum and q₉₅), the counts of contested statements and ties;
   - the new fixed sentences and the meaning table of §4, against decision 8 and the code (`runner/report.py`);
   - F5 at the distinct degrees, the test function without a default truth, the synthetic given support in the tests
     and the sentinel test;
   - the F3 materials for the new fields, and the three classes of the compare map;
   - the gate's low-rate control, and whether the certificate is FALSIFIABLE for reasons related to the claim;
   - the pre-freeze check's status-line rule, and the rule in §8 for changes to stage-1 files.
3. **Judge readiness:** is the pre-registration ready to freeze once your blocking and major findings, if any, are
   fixed?

## Output

Write two files to `out/`:

- **`REVIEW2.md`:**
  - a table of the review-1 findings with your status for each and the evidence;
  - new findings, ordered by severity, each with an id (R2-1, R2-2, …), the passage, the reason and a concrete fix;
    severity: **blocking** (do not freeze in this state), **major** (fix before the freeze), **minor** (clarity);
  - start with the counts and end with a short readiness judgment;
  - if you ran code, list the commands and their results in an appendix.
- **`REVIEW2.json`:** `{"counts": {...}, "repairs": [{"id", "status", "evidence"}], "findings": [{"id", "severity",
  "where", "quote", "reason", "fix"}], "readiness": "..."}`.

## Rules

- Read and write only inside this task folder, except for the one interpreter named above. No network, no git, no other
  agents.
- Do not edit the inputs. Work on copies in `out/scratch/`.
- **Blindness.** On any v0.5 world, development worlds included, do not compute, print or report any of:
  - the correctness of a statement (its comparison with the world's truth);
  - a band error, or a T-2, arm, twin or benchmark outcome or HOLDS count;
  - any comparison of the learned source degrees with the true reliabilities.

  Design quantities are fine: degrees, statements, band sizes, definedness, the estimator's counts and degrees, the
  controls F1–F5, the density study, the counts of contested statements and ties, and anything on synthetic correctness
  (as in the gate study and the tests). If you see a forbidden value by accident, say so in the review without
  repeating it.
- Be concrete. Say "unclear" when you cannot decide. Do not pad.

## Suite on a copy of `repo/`

The designer ran the full suite in the original repository: 947 tests, OK. On a copy of this folder's `repo/` with the
interpreter and environment variables above (`TRUTH_GATE_DIR` set to the original Truth_Gate checkout, whose
`truth_gate/`, `kapi/` and `protocol/` are the files in `truthgate/`): 947 tests, OK, 99 skipped, in about 13 minutes.
