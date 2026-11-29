# Blind review 1 of a pre-registration and its code: Tesaron v0.5

You are an independent reviewer. You did not write this pre-registration or this code, and you have not seen any
discussion of them. Work only with the files in this task folder.

**Running code.** You may run Python, but only with this interpreter:
`C:\Users\user\AppData\Local\Python\pythoncore-3.14-64\python.exe` (Python 3.14.2, NumPy 2.4.1).
- Run it only on a scratch copy inside `out/scratch/`. Copy `repo/` there first and make the copy writable.
- When you run anything, set these environment variables:
  - `TRUTH_GATE_DIR` to this folder's `truthgate/` directory;
  - `TESARON_SKIP_GIT_TESTS=1`, so that the tests that need git are skipped instead of starting git;
  - `PYTHONDONTWRITEBYTECODE=1`.
- Run the v0.5 runner (`audit/v05/runner/run_v05.py`) only in `dev` mode, with `--out` inside `out/scratch/`. Do not run
  `test` or `reproduce`, and do not create `run/`.
- You may rerun the density study (`audit/v05/density.py`, about 9 minutes) with `--out` inside `out/scratch/`.
- Do not run `audit/v05/gate/certify.py`, `audit/v05/runner/prefreeze_check.py`, `audit/v05/runner/clone_verify.py`,
  `audit/v05/runner/freeze.py`, or anything else that calls git. The gate certificate is given as a file.
- The designer ran the full suite in the original repository: 895 tests, OK. The count on a copy of this folder's `repo/`
  with `TESARON_SKIP_GIT_TESTS=1` is given at the end of this file.

## What you review

- **`repo/prereg/PREREG_v0.5.md`:** the v0.5 pre-registration, draft 2, not frozen. §10 lists what changed from v0.3 and
  between the drafts. The author's decisions listed in its §1 (the ordering form of reading (b); a system that learns
  the source degrees; the principle of consistency with the rules; the report density chosen blind; full
  pre-registration; all statements tested) are not under review as decisions. Judge whether the text and the code carry
  them out correctly and honestly. Choices the text labels as the designer's (for example leaving out G1–G7a, the arms,
  three bands, the minimum band size, α_e, the Laplace rate) are under review.
- **`repo/prereg/v05/PLAN.md`:** the plan, committed before any code.
- **`repo/SPEC_v0.5.md`:** the system and world changes S-12 to S-15. `repo/SPEC.md` (v0.2) and `repo/SPEC_v0.3.md` stay
  valid for everything else.
- **`repo/audit/v05/`:** the v0.5 code:
  - stage 1, top level: the worlds, the estimator, the statements and survival degrees, T-2, the density study;
  - stage 2, subpackages: `runner/` (the runner, the pipeline, the controls, the arms, the twin, the fixed wording, the
    chain checks, the freeze, pre-freeze and clone tools), `indep/` (the independent controls), `f3/` (instructions,
    schema, compare script), `gate/` (the gate study, its helpers, the driver and the certificate `t2.cert.json`).

  It reuses parts of the v0.2–v0.4 audit layers in `repo/audit/`. `repo/tesaron/` is the system's core, unchanged.
- **`repo/prereg/v05/DENSITY_STUDY.json`:** the density study's output.
- **`repo/tests/test_v05_*.py` and `repo/tests/test_v05s2_*.py`:** the v0.5 tests.

## Context files (read what you need)

- **`repo/REPORT_v0.3.md`, `repo/prereg/PREREG_v0.3.md`, `repo/REPORT_v0.4.md`:** the predecessors. v0.4 holds the
  diagnosis study D whose result §2 of the pre-registration discusses.
- **`repo/README.md`:** what the system is.
- **`truthgate/docs/GATE.md`:** the gate's reference.
- **The protocol:** `truthgate/protocol/PROTOCOL.md`, `truthgate/protocol/CHECKLIST.md` and
  `truthgate/protocol/templates/PREREG_TEMPLATE.md`.

## What to look for

Find defects that would make the results uninterpretable, biased, or weaker than claimed. Cover at least these:

1. **Pre-registration against code.**
   - Does the code implement §3 exactly: statements and degrees, the bands, the minimum band size, the tolerance, the
     UNDEFINED rule, the Wilson aggregate with its 16-world minimum, every arm of §3.4, and the twin?
   - Do the seeds and roles, world validity and replacement, and the fixed wording of §4 match the text?
   - Is the order freeze → salt → test enforced by the code, not left to the operator?
2. **The system change (S-12).**
   - Does the estimator do what S-12 says? Is the "cone" shortcut provably equal to the definition, and is the proof in
     its docstring right?
   - Is it truly free of the truth and the true reliabilities?
3. **The degrees and statements (S-14).**
   - Does the survival degree equal the highest α at which the unchanged decoder makes a statement (F5)?
   - Is the statement rule (T, F or none) sound when both channels are present?
4. **The worlds and the density study (S-13, S-15).**
   - Is the study computed as its docstring says, truth-free, and does it support the numbers printed in §2 and §7?
   - Was the plan's choice rule applied correctly?
5. **Can T-2 fail? Is it decided by construction?**
   - The text argues that T-2 is not decided by definition while the reference arm is close to tautological (§2).
     Judge this. Look in particular for ways in which the learned degrees could order correctness by construction,
     without the system learning anything.
   - Do the twin and the gate's minus world violate the claim? Is the gate's rule for malformed input (§6.3) sound, or
     does it make the certificate FALSIFIABLE for a reason unrelated to the claim?
   - Is the per-world test too weak or too strict for the aggregate to mean what §3.3 and §4 say?
6. **"No pilot" (§2).**
   - Can any code path compute and expose the correctness of a statement, a band error, a T-2, arm or twin outcome, or
     an estimator-versus-reliability comparison on v0.5 worlds before the freeze? Think of the dev runner, the density
     study, the gate study, and the tests.
7. **What was known (§2).** Is the account of what was seen before the plan (studies D and P, the design fact) honest
   and complete, and does the expected-verdict paragraph reflect it?
8. **F3.**
   - Could a fresh agent recompute everything §6.1 lists from the blind inputs and `INSTRUCTIONS_F3.md` alone?
   - Is the field-to-test map of `f3/compare.py` the one in §6.1? Are the "not covered" items complete?
9. **Blindness and forking paths after the freeze.** Could anything be adjusted with knowledge of results: the
   multiplier, the worlds, replacement, UNDEFINED handling, the arms, reruns?
10. **The pre-freeze and freeze tools.** Do they check what §6.3 and §8–§9 say: the frozen headers, the density
    study's reproduction, the v0.2 and v0.3 manifests, the manifest paths, and the clone verification?
11. **Power and wording** (§3.3, §4, §7). Are the numbers right? Is the fixed wording honest about what a verdict means?
12. **Anything else** a skeptical methods reviewer would raise. Check the protocol's checklist against the draft.

## Output

Write two files to `out/`:

- **`REVIEW1.md`:**
  - **Findings,** ordered by severity. Each one has:
    - an id (R1-1, R1-2, …);
    - the passage: the section and a quote, or the file and line;
    - the reason;
    - a concrete fix.
  - Severity levels:
    - **blocking:** do not freeze in this state;
    - **major:** fix before the freeze;
    - **minor:** clarity.
  - Start with the counts. End with a short readiness judgment: is the pre-registration ready to freeze once your
    blocking and major findings are fixed?
  - If you ran code, list the commands and their results in an appendix.
- **`REVIEW1.json`:** `{"counts": {...}, "findings": [{"id", "severity", "where", "quote", "reason", "fix"}],
  "readiness": "..."}`.

## Rules

- Read and write only inside this task folder, except for the one interpreter named above. No network, no git, no other
  agents.
- Do not edit the inputs. Work on copies in `out/scratch/`.
- **Blindness.** On any v0.5 world, development worlds included, do not compute, print or report any of:
  - the correctness of a statement (its comparison with the world's truth);
  - a band error, or a T-2, arm or twin outcome or HOLDS count;
  - any comparison of the learned source degrees with the true reliabilities.

  Design quantities are fine: degrees, statements, band sizes, definedness, the estimator's counts and degrees, the
  controls F1–F5, the density study, and anything on synthetic correctness (as in the gate study and the tests). If you
  see a forbidden value by accident, say so in the review without repeating it.
- Be concrete. Say "unclear" when you cannot decide. Do not pad.

## Suite on a copy of `repo/`

The designer ran the suite on a copy of this folder's `repo/` with the interpreter and environment variables above
(`TRUTH_GATE_DIR` set to the original Truth_Gate checkout, whose `truth_gate/`, `kapi/` and `protocol/` are the files in
`truthgate/`): 895 tests, OK, 97 skipped, in about 11 minutes.
