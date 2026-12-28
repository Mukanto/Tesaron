"""Deliberate changes of `gatecheck` and `run_gate.py`, one at a time, each of which a named test must catch
(from `v08\\`: python -B tests/gate_mutations.py).

`paths.py`, `counting`, `claims`, `gatecheck`, `run_gate.py` and the test files of the gate are copied into a temporary
folder of the system and the copy is changed; the files themselves are not touched. For every change the named test must
pass on the unchanged copy and fail on the changed one, and not because the changed copy cannot be imported. Three
changes are tried at a time.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

V08 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V08))

import paths  # noqa: E402,F401  (names the repository for the copies, which do not stand in it)

WORKERS = 3
WORLDS, EXPERIMENTS, JUDGE, DRIVER = ("gatecheck/worlds.py", "gatecheck/experiments.py", "gatecheck/judge.py",
                                      "run_gate.py")
FILES = ("tests/__init__.py", "tests/common.py", "tests/claims_stats.py", "tests/gate_common.py",
         "tests/test_gate_worlds.py", "tests/test_gate_records.py", "tests/test_gate_judge.py",
         "tests/test_gate_driver.py")

CONSTRUCTION = "test_gate_worlds.Twins.test_construction"
PLACES = "test_gate_worlds.Twins.test_the_differences_equal_those_in_the_places_of_s14_and_s13"
N1 = "test_gate_records.Decisions.test_n1"
NORMAL = "test_gate_records.Decisions.test_the_normal_pool"
FORMULAS = "test_gate_records.SmallTrialExperiments.test_the_values_of_the_normal_pool_are_those_of_the_formulas"
WITHHELD = "test_gate_records.NoValueOfTheNormalPool.test_an_error_loses_its_message"
LOADED = "test_gate_driver.LoadedModules.test_a_gate_process_loads_the_listed_files"
EVERY_LINE = "test_gate_judge.Judgement.test_every_line_is_there_and_is_met"

CHANGES = (  # (what, file, old, new, test)
    ("A_2 with its own reliabilities", WORLDS, '"A", g, J, pair.reliabilities, mode=MODE_TWIN)',
     '"A", g, J, spec2.draw_reliabilities(streams), mode=MODE_TWIN)', CONSTRUCTION),
    ("A_2 = A_1", WORLDS, 'return Twin(pair, spec2.generate_world(streams, "A", g, J, pair.reliabilities, '
     "mode=MODE_TWIN))", "return Twin(pair, pair.A)", CONSTRUCTION),
    ("A_2 from the streams of the pair", WORLDS, "namespace, prefix + SECOND, log=log)", "namespace, prefix, log=log)",
     CONSTRUCTION),
    ("A_2 without the mode of the twins", WORLDS, "pair.reliabilities, mode=MODE_TWIN))", "pair.reliabilities))",
     CONSTRUCTION),
    ("twin sign of S-13 in G", EXPERIMENTS, '"G_s13": first.G - second.G', '"G_s13": second.G - first.G', PLACES),
    ("twin sign of S-13 in Delta", EXPERIMENTS, 'first.delta["Delta"] - second.delta["Delta"]}',
     'second.delta["Delta"] - first.delta["Delta"]}', PLACES),
    ("the S-14 of the twins in the other places", EXPERIMENTS,
     '{"s13": weighted_2.values, "s14": weighted_1.values,', '{"s13": weighted_1.values, "s14": weighted_2.values,',
     PLACES),
    ("0.04 and 0.05 exchanged in N1, raw", EXPERIMENTS,
     "gate._passed(column(name), verdict.MAIN_ALPHA) for name in raw",
     "gate._passed(column(name), verdict.SECOND_ALPHA_IF_MAIN) for name in raw", N1),
    ("0.05 and 0.04 exchanged in D2 and D4", EXPERIMENTS,
     'gate._passed(column(name), verdict.SECOND_ALPHA_IF_MAIN)) for name in ("D2", "D4"))',
     'gate._passed(column(name), verdict.MAIN_ALPHA)) for name in ("D2", "D4"))', N1),
    ("the twins at 0.04", EXPERIMENTS,
     'passes = {name: gate._passed(column(name), verdict.SECOND_ALPHA_IF_MAIN) for name in ZERO["N8"]}',
     'passes = {name: gate._passed(column(name), verdict.MAIN_ALPHA) for name in ZERO["N8"]}',
     "test_gate_records.Decisions.test_n8"),
    ("the twins' joint test: one of the two", EXPERIMENTS, "else one and two", "else one or two",
     "test_gate_records.Decisions.test_n8"),
    ("main and second instead of main or second", EXPERIMENTS, "main_or_second=found.main or found.second",
     "main_or_second=found.main and found.second", N1),
    ("sums of D2 from D4", EXPERIMENTS, 'gate._zero(column(name)) for name in ZERO["N1"]}',
     'gate._zero(column("D4" if name == "D2" else name)) for name in ZERO["N1"]}', N1),
    ("identity of T not looked at", EXPERIMENTS, '"T": result.C2 == g_r / 2 and result.C4 == delta_r / 2,',
     '"T": True,', "test_gate_records.SmallTrialExperiments.test_normal_identities"),
    ("r not reversed", EXPERIMENTS, '"reversed": gate.n6_vector(arms.of_reliability(r)),',
     '"reversed": arms.of_reliability(r),', FORMULAS),
    ("P2 the other way round", EXPERIMENTS, '("P2", "G"): plain.G - frozen.G', '("P2", "G"): frozen.G - plain.G',
     FORMULAS),
    ("C4 of N6 above zero", EXPERIMENTS, "sum(c4, Fraction(0)) < 0 if c4", "sum(c4, Fraction(0)) > 0 if c4", NORMAL),
    ("a sum of P2 in the record", EXPERIMENTS,
     'return {"passes": {name: gate._passed(column(name), verdict.MAIN_ALPHA) for name in ("G", "Delta")}}',
     'return {"passes": {name: gate._passed(column(name), verdict.MAIN_ALPHA) '
     'for name in ("G", "Delta")}, "sum": str(sum(column("G"), Fraction(0)))}',
     "test_gate_records.NoValueOfTheNormalPool.test_the_record_holds_no_learned_value"),
    ("an error of the computation keeps its message", EXPERIMENTS,
     'values._withholding(lambda: compute(pool, made, "fast", False))', 'compute(pool, made, "fast", False)', WITHHELD),
    ("an error of the slow way keeps its message", EXPERIMENTS,
     "values._withholding(lambda: slow_agrees(pool, made, result))", "slow_agrees(pool, made, result)", WITHHELD),
    ("an error of the observation keeps its message", EXPERIMENTS,
     "values._withholding(lambda: observe(pool, result, estimates))", "observe(pool, result, estimates)", WITHHELD),
    ("an error of the record keeps its message", EXPERIMENTS,
     "return values._withholding(lambda: record_values(pool, number, seeds, observations, agrees))",
     "return record_values(pool, number, seeds, observations, agrees)", WITHHELD),
    ("the slow way compares nothing", EXPERIMENTS, "return _of_every_arm(result) == _of_every_arm(slow)",
     "return True", "test_gate_records.TwoWays.test_n1_and_a_result_that_differs"),
    ("a later result of the slow way hides an earlier one", EXPERIMENTS, "and agrees is not False", "",
     "test_gate_records.TwoWays.test_the_slow_way_is_taken_for_the_first_pairs_alone"),
    ("S-14 at the limit not counted", EXPERIMENTS, "sum(e.at_limit for e in estimates)", "0",
     "test_gate_records.SmallTrialExperiments.test_at_limit"),
    ("the limit 39", JUDGE, "IncompleteSet = gate.IncompleteSet", "IncompleteSet = gate.IncompleteSet\ngate.LIMIT = 39",
     "test_gate_judge.Judgement.test_38_false_passes_pass_and_39_fail"),
    ("a skipped drift line", JUDGE, "for what in ZERO.get(c, ())]", "for what in ZERO.get(c, ())[1:]]", EVERY_LINE),
    ("a skipped false-pass line", JUDGE, '"D4", "second", "main_or_second"),', '"D4", "second"),', EVERY_LINE),
    ("the identities not judged", JUDGE, "if c in IDENTITIES:", "if False:",
     "test_gate_judge.Judgement.test_a_broken_identity"),
    ("a slow way that did not run is taken as met", JUDGE, "first == [True]", "first != [False]",
     "test_gate_judge.Judgement.test_the_two_ways"),
    ("a missing experiment accepted", JUDGE, "if missing:", "if False:",
     "test_gate_judge.CompleteSet.test_missing_doubled_foreign"),
    ("another code accepted in a set", JUDGE, "if record[key] != first[key]]", "if False]",
     "test_gate_judge.CompleteSet.test_one_code_one_setting_one_n_one_set_of_versions"),
    ("a missing condition passes", JUDGE, "sorted(judged) == sorted(every) and ", "",
     "test_gate_judge.Judgement.test_a_missing_pool_or_condition_fails_the_gate"),
    ("a loaded file missing in the list", DRIVER, '"counting/plain.py",\n', "\n", LOADED),
    ("a file that is not loaded in the list", DRIVER, '"claims/verdict.py",\n',
     '"claims/verdict.py", "claims/report.py",\n', LOADED),
    ("records of another code on disk merged", DRIVER, 'if first["code_sha256"] != code_hashes():', "if False:",
     "test_gate_driver.Merge.test_refusals"),
    ("a complete record computed again", DRIVER, "if kapi.is_done(path, expected, pool, number):", "if False:",
     "test_gate_driver.Part.test_an_interrupted_run_resumed_gives_the_same_records"),
    ("trial and real records mixed", DRIVER, 'if data.get("trial") is not trial:', "if False:",
     "test_gate_driver.Merge.test_real_records_are_of_1000_pairs"),
    ("a real run of another N", DRIVER, "n = trial_n if trial else worlds.N", "n = trial_n if trial else 100",
     "test_gate_driver.Header.test_a_real_part_takes_no_setting"),
    ("a difference of the two ways does not stop", DRIVER, 'if record["slow_way_agrees"] is False:', "if False:",
     "test_gate_driver.Part.test_two_ways_that_differ_stop_the_run_after_the_record"),
)


def copy_to(folder: Path) -> None:
    for name in ("paths.py", "run_gate.py", *FILES):
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(V08 / name, folder / name)
    for package in ("counting", "claims", "gatecheck"):
        shutil.copytree(V08 / package, folder / package, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))


def run(folder: Path, test: str) -> subprocess.CompletedProcess:
    environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run([sys.executable, "-B", "-m", "unittest", f"tests.{test}"], cwd=folder, capture_output=True,
                          text=True, env=environment, timeout=600)


def tried(change: tuple) -> tuple:
    """(line to print, whether the change was caught)."""
    what, name, old, new, test = change
    with tempfile.TemporaryDirectory(prefix="gate_mutation_") as temporary:
        folder = Path(temporary)
        copy_to(folder)
        unchanged = run(folder, test)
        if unchanged.returncode != 0:
            return f"{what} | {test} fails on the unchanged copy: {unchanged.stderr.strip()[-600:]}", False
        text = (folder / name).read_text(encoding="utf-8")
        if text.count(old) != 1:
            return f"{what} | '{old}' does not occur exactly once in {name}", False
        (folder / name).write_bytes(text.replace(old, new).encode("utf-8"))
        result = run(folder, test)
    summary = result.stderr.strip().splitlines()[-1]
    caught = result.returncode != 0 and "_FailedTest" not in result.stderr
    return f"{what} | {name} | {test} | {'caught' if caught else 'MISSED'} | {summary}", caught


def main() -> int:
    caught = 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for line, found in pool.map(tried, CHANGES):
            caught += found
            print(line, flush=True)
    print(f"{len(CHANGES)} changes, {caught} caught")
    return 0 if caught == len(CHANGES) else 1


if __name__ == "__main__":
    sys.exit(main())
