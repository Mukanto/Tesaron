"""Deliberate changes of the gate's code, one at a time, each on a copy of the code in a temporary folder; the named
test has to catch every one. The code of the project is only read.

    python -B tests\\mutations_gate.py [--work DIR] [--jobs N]

First every named test has to pass on an unchanged copy. Then each change is made and its test run again; "caught" means
that the test fails. The exit code is 1 if a change is not caught, a text to change is not there exactly once or a test
does not pass on the unchanged copy. The tests run at idle priority; their lock on the namespace `gate` holds in every
copy.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # v09
sys.path.insert(0, str(ROOT))

import locate  # noqa: E402  (names the repository for the copies, which do not stand in it)

PACKAGES = ("facts", "sharing", "worlds", "finding", "gatetest")
MODULES = ("locate.py", "run_gate.py")
HELPERS = ("gate_common.py", "large_common.py", "worlds_common.py")

P, E, J = "gatetest/pools.py", "gatetest/experiments.py", "gatetest/judge.py"
L, I, X, R = "gatetest/learning.py", "gatetest/identities.py", "gatetest/examples.py", "run_gate.py"
RECORDS = "test_gate_values.Records"
LIMITS = "test_gate_judge.Limits"
EVERY = "test_gate_judge.EveryLine.test_every_single_line"
GENERATOR = "test_gate_judge.Generator"
SET = "test_gate_judge.CompleteSet"
BROKEN = "test_gate_identities.Broken"
RESUMPTION = "test_gate_driver.Resumption"

# (what, file, old, new, the test that has to fail)
CHANGES = (
    ("the personal reliabilities instead of rho", P, "dict(zip(adapter.SOURCES, pair.reference_on, strict=True))",
     "dict(zip(adapter.SOURCES, pair.reference_off, strict=True))", "test_gate_values.Rho.test_rho_of_against_formula"),
    ("N1 over the eligible pairs only", E,
     '        found = {("N1", "G"): values.raw_g(pair.on, degrees)}\n'
     '        version = _evaluate(pair.on, {"s16f": degrees, "rho": rho}, ways, direct_mean)\n'
     '        if version.eligible:\n',
     '        found = {}\n'
     '        version = _evaluate(pair.on, {"s16f": degrees, "rho": rho}, ways, direct_mean)\n'
     '        if version.eligible:\n'
     '            found["N1", "G"] = values.raw_g(pair.on, degrees)\n',
     f"{RECORDS}.test_an_ineligible_pair_keeps_its_raw_g"),
    ("N1 with s14f", E, 'learned = facts_learn.learn(adapted, "s16f", ways)',
     'learned = facts_learn.learn(adapted, "s14f", ways)', f"{RECORDS}.test_n1"),
    ("the version without copying in N1", E, '    with timer("adapt"):\n        adapted = as_adapted(',
     '    from dataclasses import replace as other\n    pair = other(pair, on=pair.off)\n'
     '    with timer("adapt"):\n        adapted = as_adapted(', f"{RECORDS}.test_n1"),
    ("the limit 39", J, "LIMIT = gate.LIMIT", "LIMIT = 39", f"{LIMITS}.test_38_and_39_false_passes"),
    ("5 instead of 4 standard errors", J, "    ok, z = gate.drift(total, squares, n)\n",
     "    gate.DRIFT = 5\n    ok, z = gate.drift(total, squares, n)\n", f"{LIMITS}.test_drift_at_the_limit"),
    ("the drift of N7 skipped", J,
     "lines += [_false_passes(holding, condition, column), _drift_line(holding, condition, column)]",
     'lines += [_false_passes(holding, condition, column)] + '
     '([] if condition == "N7" else [_drift_line(holding, condition, column)])', f"{LIMITS}.test_drift_at_the_limit"),
    ("the joint decision binding", J, "    lines.append(generator_line(",
     '    lines.append(_line("N7", "required", "joint", not any(r["conditions"]["N7"]["joint"] '
     'for r in by_pool["normal"])))\n    lines.append(generator_line(',
     f"{LIMITS}.test_the_joint_decision_is_not_binding"),
    ("equal rho split in N6", P,
     "    values = sorted(set(rho.values()))\n    other = dict(zip(values, reversed(values)))\n"
     "    return {source: other[value] for source, value in rho.items()}\n",
     "    names = sorted(rho, key=rho.__getitem__)\n"
     "    return {s: rho[t] for s, t in zip(names, reversed(names))}\n",
     "test_gate_values.Reversal.test_two_equal_values"),
    ("the start changed only in the last iteration", L,
     '    with replaced(iteration, "START", np.array(start, dtype=float)), anchor_limits() as seen:\n'
     '        outcome = second.run(adapted, "s16f")\n',
     '    with anchor_limits() as seen:\n        anchor = second.run(adapted, "s14rf").degrees\n'
     '    with replaced(iteration, "START", np.array(start, dtype=float)), anchor_limits() as seen:\n'
     '        outcome = second.run(adapted, "s16f", anchor=anchor)\n',
     "test_gate_values.Starts.test_anchor_and_last_iteration_begin_at_the_start"),
    ("the weights left in the identity", I,
     'with replaced(first, "weight_s16", _one), replaced(second, "weight_s16", _one):', "if True:",
     f"{BROKEN}.test_weights_of_one"),
    ("the hand-made fixture not computed", E,
     'made_by_hand = {"weights": examples.weights(), "one_check": examples.one_check()}',
     'made_by_hand = {"weights": {"holds": True}, "one_check": [{"holds": True}] * 2}',
     f"{RECORDS}.test_record_holds_the_hand_made_numbers"),
    ("the hand-made fixture not judged", J, "holds.get(name) is True", "holds.get(name) is not False", EVERY),
    ("agreement with S-14 not asked", X, "largest <= CLOSE_ONE_CHECK and ", "",
     "test_gate_identities.HandMade.test_disagreement_with_s14_fails"),
    ("N7 keeps rho whatever the coin", E, "gate.n7_vector(arms.of_reliability(rho), coin, order)",
     "gate.n7_vector(arms.of_reliability(rho), 0, order)", f"{RECORDS}.test_normal"),
    ("N3 with rho instead of the report count", E, '"N3", "G"): values.raw_g(pair.on, count_degrees)',
     '"N3", "G"): values.raw_g(pair.on, rho)', f"{RECORDS}.test_normal"),
    ("the identity of N6 for eligible pairs only", E, 'holds = {"N6": g_n6 == -g_rho}',
     'holds = {"N6": g_n6 == -g_rho} if eligible else {}',
     f"{RECORDS}.test_the_identity_of_n6_holds_for_every_proposed_pair"),
    ("T needs C2 only", J, '("T", "C4", True), ', "", "test_gate_judge.EveryLine.test_the_binding_lines"),
    ("a broken identity passes", J, "broken == 0 and checked == wanted and checked > 0",
     "checked == wanted and checked > 0", EVERY),
    ("an identity not checked in every pair passes", J, "broken == 0 and checked == wanted and checked > 0",
     "broken == 0", EVERY),
    ("an experiment without a decision passes", J, "undecided == 0 and passes <= LIMIT", "passes <= LIMIT",
     f"{LIMITS}.test_no_decision_fails"),
    ("the mark of raw Delta at 0.0014", J, "MARK = Fraction(12, 10_000)", "MARK = Fraction(14, 10_000)",
     f"{LIMITS}.test_the_mean_of_raw_delta"),
    ("a doubled experiment accepted", J, 'failures.append(f"doubled experiment: {name}")', "pass",
     f"{SET}.test_missing_doubled_foreign"),
    ("records of other code in one set", J, '_COMMON = ("code_sha256", ', "_COMMON = (",
     f"{SET}.test_one_code_setting_n_and_versions"),
    ("the sizes of the large tests not checked", J, 'if large["sizes"] != sizes:', "if False:",
     f"{GENERATOR}.test_sizes"),
    ("the files of worlds not checked", J, "if not ours or theirs != ours:", "if False:",
     f"{GENERATOR}.test_the_files_of_worlds"),
    ("a missing large item accepted", J, "        if missing:\n            problems.append(",
     "        if False:\n            problems.append(", f"{GENERATOR}.test_result_and_entries"),
    ("a failed large entry accepted", J, "        if failed:\n", "        if False:\n",
     f"{GENERATOR}.test_result_and_entries"),
    ("no two-way pair passes", J, "first == [True]", "first != [False]", EVERY),
    ("the two ways are not compared", E,
     "    return (first.eligible, first.values, first.holds, first.moved) == ",
     "    return True or (first.eligible, first.values, first.holds, first.moved) == ",
     "test_gate_driver.TwoWays.test_n1"),
    ("D compared with the same version", I, "== d_claims(pair.off.B, numbers)", "== d_claims(pair.on.B, numbers)",
     f"{BROKEN}.test_d_claims"),
    ("S-14RF compared with itself", E, 'degrees["s14rf"] == degrees["s14rf_off"]',
     'degrees["s14rf"] == degrees["s14rf"]', f"{BROKEN}.test_s14rf_of_the_two_versions"),
    ("a record of other code is taken over", R, "if kapi.is_done(path, expected, pool, number):",
     "if path.is_file():", f"{RESUMPTION}.test_a_record_of_other_code_or_n_is_refused"),
    ("merge accepts records of other code", R, 'if first["code_sha256"] != code_hashes():', "if False:",
     "test_gate_driver.Merge.test_incomplete_and_mixed_sets"),
    ("code loaded late goes unnoticed", R, "        if unnamed:\n", "        if False:\n",
     f"{RESUMPTION}.test_new_code_in_the_process_stops"),
)


def build_base(target: Path) -> None:
    """A copy of what the named tests need."""
    code = target / "v09"
    for name in PACKAGES:
        shutil.copytree(ROOT / name, code / name, ignore=shutil.ignore_patterns("__pycache__"))
    for name in MODULES:
        shutil.copy(ROOT / name, code / name)
    (code / "tests").mkdir()
    for path in [ROOT / "tests" / name for name in HELPERS] + sorted((ROOT / "tests").glob("test_gate_*.py")):
        shutil.copy(path, code / "tests" / path.name)
    shutil.copytree(ROOT / "tests" / "data", code / "tests" / "data")


def run_tests(base: Path, tests: list) -> int:
    environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "TESARON_FROZEN": str(locate.REPOSITORY)}
    environment.pop("TESARON_SLOW", None)
    priority = getattr(subprocess, "IDLE_PRIORITY_CLASS", 0)
    return subprocess.run([sys.executable, "-B", "-m", "unittest", *tests], cwd=base / "v09" / "tests",
                          env=environment, capture_output=True, creationflags=priority).returncode


def try_change(work: Path, number: int) -> tuple:
    """(number, "caught", "NOT caught" or "text not found")."""
    _, file, old, new, test = CHANGES[number]
    base = work / f"change_{number:02d}"
    shutil.copytree(work / "base", base)
    path = base / "v09" / file
    text = path.read_bytes().decode("utf-8")
    if text.count(old) != 1:
        return number, "text not found"
    path.write_bytes(text.replace(old, new).encode("utf-8"))
    code = run_tests(base, [test])
    shutil.rmtree(base)
    return number, "caught" if code else "NOT caught"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="deliberate changes of the gate")
    parser.add_argument("--work", type=Path, help="an empty or missing folder for the copies")
    parser.add_argument("--jobs", type=int, default=2)
    arguments = parser.parse_args(argv)
    if not 1 <= arguments.jobs <= 3:
        parser.error("1 to 3 jobs")
    work = arguments.work or Path(tempfile.mkdtemp(prefix="mutations_gate_"))
    work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()):
        parser.error("the work folder is not empty")
    build_base(work / "base")
    named = sorted({change[4] for change in CHANGES})
    if run_tests(work / "base", named):
        print("a named test does not pass on the unchanged copy")
        return 1
    print(f"unchanged copy: {len(named)} named tests pass", flush=True)
    failures = 0
    with ThreadPoolExecutor(arguments.jobs) as pool:
        for number, outcome in pool.map(lambda n: try_change(work, n), range(len(CHANGES))):
            what, test = CHANGES[number][0], CHANGES[number][4]
            failures += outcome != "caught"
            print(f"{number + 1:2d}. {outcome:<10} {what}  [{test}]", flush=True)
    shutil.rmtree(work / "base")
    print(f"{len(CHANGES) - failures} of {len(CHANGES)} changes caught")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
