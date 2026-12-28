"""Deliberate changes of the code, one at a time, each of which a named test must catch
(from `v08\\`: python -B tests/mutations.py).

`paths.py`, `counting` and `tests` are copied into a temporary folder in `v08\\` and the copy is changed; the files
themselves are not touched. For every change the named test must pass on the unchanged copy and fail on the changed one,
and not because the changed copy cannot be imported.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

V08 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V08))

import paths  # noqa: E402,F401  (names the repository for the copies, which do not stand in it)

CHECKS, PLAIN, WEIGHTED, LEARN = (f"counting/{name}.py" for name in ("checks", "plain", "weighted", "learn"))

CHANGES = (  # (what, file, old, new, test)
    ("truth table: c0 taken as c1", CHECKS, "CLASSES.index(pred)) for pred in preds]",
     "1 - CLASSES.index(pred)) for pred in preds]", "test_checks.Checks.test_class_fact"),
    ("truth table: x equal to y grounded", CHECKS, "permutations(adapted.entities, len(variables))",
     "product(adapted.entities, repeat=len(variables))", "test_checks.Checks.test_no_constraint_with_x_equal_y"),
    ("truth table: mixed parity accepted", CHECKS, "or len(parities) != 1:", "or not parities:",
     "test_checks.Rules.test_changed_rule_sets_are_refused"),
    ("scan: c1 left out of r1", CHECKS, "r1.value == r0.value ^ fact.value", "r1.value == r0.value",
     "test_checks.Checks.test_class_fact"),
    ("scan: class facts admitted from 0.5", CHECKS, "_ADMITTED = 0.7", "_ADMITTED = 0.5",
     "test_checks.Checks.test_admission_threshold"),
    ("scan: rules not looked at", CHECKS, "_require_the_two_constraints(adapted.rules)\n", "pass\n",
     "test_checks.Rules.test_changed_rule_sets_are_refused"),
    ("S-13: H and T swapped", PLAIN, "Fraction(held[s] + 1, total[s] + 2)", "Fraction(total[s] + 1, held[s] + 2)",
     "test_hand.Example.test_s13"),
    ("S-13: a check counted once per member", PLAIN, "{m.owner for m in check.members} - {checks.CLASS_FACTS}",
     "[m.owner for m in check.members if m.owner != checks.CLASS_FACTS]",
     "test_hand.SmallWorlds.test_two_reports_of_one_source"),
    ("S-13 second way: several checks allowed", PLAIN, "if any(n != 1 for n in times.values()):", "if False:",
     "test_ways.HandMade.test_s13"),
    ("S-13 second way: one source twice allowed", PLAIN, "if len(set(owners)) != len(owners):", "if False:",
     "test_ways.HandMade.test_s13"),
    ("S-13 second way: an unchecked implicated report allowed", PLAIN, "if not implicated <= set(times):",
     "if False:", "test_ways.HandMade.test_s13"),
    ("S-14: 1 + P_j in the held case", WEIGHTED, "(1.0 - q) * (1.0 - product_of_others)",
     "(1.0 - q) * (1.0 + product_of_others)", "test_hand.SmallWorlds.test_pair_held"),
    ("S-14: q with + 1 instead of + 2", WEIGHTED, "(len(terms) + 2)", "(len(terms) + 1)",
     "test_hand.SmallWorlds.test_pair_held"),
    ("S-14: stop at 1e-6", WEIGHTED, "change = max(abs(new[name] - q[name]) for name in q)",
     "change = 1e-6 * max(abs(new[name] - q[name]) for name in q)", "test_hand.Stop.test_stop_and_rounding"),
    ("S-14: degrees rounded to 1e-6", WEIGHTED, "SCALE = 10 ** 9", "SCALE = 10 ** 6",
     "test_hand.Stop.test_stop_and_rounding"),
    ("patterns: parities swapped", WEIGHTED, "for odd in (0, 1)]", "for odd in (1, 0)]",
     "test_hand.Example.test_s14_first_step"),
    ("patterns: the third member of a pair may be wrong", WEIGHTED, "(q, (1.0,), 1.0 - q, (0.0,))",
     "(q, (0.75,), 1.0 - q, (0.25,))", "test_hand.SmallWorlds.test_pair_held"),
    ("patterns: q with + 1 instead of + 2", WEIGHTED, "(a.memberships + 2)", "(a.memberships + 1)",
     "test_hand.SmallWorlds.test_pair_held"),
    ("patterns: stop at 1e-6", WEIGHTED, "change = np.abs(new - q).max()", "change = 1e-6 * np.abs(new - q).max()",
     "test_records.Records.test_s14_second_way"),
    ("limit: first way one step short", WEIGHTED, "range(1, MAX_STEPS + 1):\n        new = formula_step",
     "range(1, MAX_STEPS):\n        new = formula_step", "test_hand.Limit.test_at_the_boundary"),
    ("limit: second way one step short", WEIGHTED, "range(1, MAX_STEPS + 1):\n        new = pattern_step",
     "range(1, MAX_STEPS):\n        new = pattern_step", "test_hand.Limit.test_at_the_boundary"),
    ("limit: at_limit always False, first way", WEIGHTED, "for s in adapted.sources}, MAX_STEPS, True)",
     "for s in adapted.sources}, MAX_STEPS, False)", "test_hand.Limit.test_the_q_of_the_last_step_are_used"),
    ("limit: at_limit always False, second way", WEIGHTED, "enumerate(adapted.sources)}, MAX_STEPS, True)",
     "enumerate(adapted.sources)}, MAX_STEPS, False)", "test_hand.Limit.test_the_q_of_the_last_step_are_used"),
    ("limit: q of the step before the last, first way", WEIGHTED,
     "change = max(abs(new[name] - q[name]) for name in q)\n        q = new\n",
     "change = max(abs(new[name] - q[name]) for name in q)\n"
     "        q = new if change < TOLERANCE or step < MAX_STEPS else q\n",
     "test_hand.Limit.test_the_q_of_the_last_step_are_used"),
    ("limit: q of the step before the last, second way", WEIGHTED,
     "change = np.abs(new - q).max()\n        q = new\n",
     "change = np.abs(new - q).max()\n        q = new if change < TOLERANCE or step < MAX_STEPS else q\n",
     "test_hand.Limit.test_the_q_of_the_last_step_are_used"),
    ("limit: applied in the first way only", WEIGHTED, "range(1, MAX_STEPS + 1):\n        new = pattern_step",
     "range(1, 10 ** 7):\n        new = pattern_step", "test_hand.Limit.test_at_the_boundary"),
    ("class fit: an unusable fit accepted", LEARN, "if not adapted.fit.usable:", "if False:",
     "test_learn.Fit.test_an_unusable_class_fit_is_refused"),
    ("both: checks not compared", LEARN, "if not checks.same_checks(", "if False and not checks.same_checks(",
     "test_learn.Differ.test_checks"),
    ("both: s14 compared within 1", LEARN, "> CLOSE for s in values)", "> 1 for s in values)",
     "test_learn.Differ.test_s14_beyond_the_tolerance"),
    ("result: the degrees can be changed", LEARN, "MappingProxyType({s: values[s] for s in sorted(values)})",
     "{s: values[s] for s in sorted(values)}",
     "test_learn.Call.test_the_result_names_its_estimator_and_cannot_be_changed"),
    ("paths: the parent folder before the variable", "paths.py", "if named else here.parent",
     "if named and not (here.parent / 'v07').is_dir() else here.parent",
     "test_paths.Paths.test_the_variable_comes_first"),
    ("paths: the markers not looked at", "paths.py",
     "missing = [name for name in MARKERS if not (root / name).is_dir()]", "missing = []",
     "test_paths.Paths.test_neither"),
)


def copy_to(folder: Path) -> None:
    shutil.copyfile(V08 / "paths.py", folder / "paths.py")
    for package in ("counting", "tests"):
        shutil.copytree(V08 / package, folder / package, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))


def run(folder: Path, test: str) -> subprocess.CompletedProcess:
    environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run([sys.executable, "-B", "-m", "unittest", f"tests.{test}"], cwd=folder, capture_output=True,
                          text=True, env=environment, timeout=600)


def main() -> int:
    missed = 0
    with tempfile.TemporaryDirectory(prefix="_tmp_", dir=V08) as temporary:
        folder = Path(temporary)
        for what, name, old, new, test in CHANGES:
            copy_to(folder)
            if run(folder, test).returncode != 0:
                raise RuntimeError(f"{test} fails on the unchanged copy")
            text = (folder / name).read_text(encoding="utf-8")
            if text.count(old) != 1:
                raise RuntimeError(f"'{old}' does not occur exactly once in {name}")
            (folder / name).write_bytes(text.replace(old, new).encode("utf-8"))
            result = run(folder, test)
            summary = result.stderr.strip().splitlines()[-1]
            caught = result.returncode != 0 and "_FailedTest" not in result.stderr
            missed += not caught
            print(f"{what} | {name} | {test} | {'caught' if caught else 'MISSED'} | {summary}", flush=True)
    print(f"{len(CHANGES)} changes, {len(CHANGES) - missed} caught")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
