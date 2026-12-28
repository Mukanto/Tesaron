"""Deliberate changes of `claims`, one at a time, each of which a named test must catch
(from `v08\\`: python -B tests/mutations_claims.py).

`paths.py`, `counting`, `claims` and `tests` are copied into a temporary folder in `v08\\` and the copy is changed; the
files themselves are not touched. For every change the named test must pass on the unchanged copy and fail on the
changed one, and not because the changed copy cannot be imported.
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

VALUES, VERDICT, REPORT, TABLES = (f"claims/{name}.py" for name in ("values", "verdict", "report", "tables"))
HAND = "test_claims_hand.Hand.test_as_given"

CHANGES = (  # (what, file, old, new, test)
    ("C2 without the half", VALUES, "C2=pairs._c_value(s13.G, r.G)", "C2=s13.G - r.G", HAND),
    ("C4 from M instead of Delta", VALUES, 'C4=pairs._c_value(s13.delta["Delta"], r.delta["Delta"])',
     "C4=pairs._c_value(s13.M, r.M)", HAND),
    ("D2 the other way round", VALUES, "D2=s14.G - s13.G", "D2=s13.G - s14.G", HAND),
    ("D4 from G", VALUES, 'D4=s14.delta["Delta"] - s13.delta["Delta"]', "D4=s14.G - s13.G", HAND),
    ("S-13 and S-14 exchanged", VALUES, '{"s13": s13.values, "s14": s14.values,',
     '{"s13": s14.values, "s14": s13.values,', HAND),
    ("accuracies of A", VALUES, "truth.accuracies(pairs._accuracy_world(pair))", "truth.accuracies(pair.A)",
     "test_claims_values.Values.test_against_the_frozen_evaluation"),
    ("second way of S-14: nothing compared", VALUES, "if one != other:", "if False:",
     "test_claims_values.Stops.test_each_quantity_of_the_second_way_is_compared"),
    ("second way of S-14: the first degrees taken", VALUES,
     'second = learn(first, "s14", "fast").values if ways == "both" else None',
     'second = s14.values if ways == "both" else None',
     "test_claims_values.Stops.test_the_second_way_of_s14_must_give_the_same_G"),
    ("general_s12 ignored", VALUES, '"both" if general_s12 else "fast"', '"fast"',
     "test_claims_values.Values.test_which_way_learns_what"),
    ('s12 always general under "both"', VALUES, '"both" if general_s12 else "fast"', "ways",
     "test_claims_values.Values.test_which_way_learns_what"),
    ("an error keeps its message", VALUES,
     'EvaluationFailed(f"the evaluation failed ({type(error).__name__}); its message is withheld")',
     'EvaluationFailed(f"{type(error).__name__}: {error}")',
     "test_claims_values.Stops.test_an_unexpected_error_loses_its_message"),
    ("a repr shows values", VALUES, 'return "Arm()"', 'return f"Arm({self.G})"',
     "test_claims_values.Shown.test_no_value_in_a_repr"),
    ("an extra arm overwrites a required one", VALUES, "opened = {name: _opened(vectors[name]) for name in names}",
     'opened = {name if name in REQUIRED else "s13": _opened(vectors[name]) for name in names}',
     "test_claims_values.Names.test_further_arms"),
    ("the required arms not looked for", VALUES, "if not set(REQUIRED) <= set(vectors):", "if False:",
     "test_claims_values.Names.test_a_required_arm_is_missing"),
    ("any object taken as a name", VALUES, "if not all(isinstance(name, str) and name for name in vectors):",
     "if False:", "test_claims_values.Names.test_a_name_that_is_not_a_non_empty_string"),
    ("the further arms dropped", VALUES, "*(name for name in vectors if name not in REQUIRED))", "*())",
     "test_claims_values.Names.test_further_arms"),
    ("main claim at 0.05", VERDICT, "MAIN_ALPHA = 0.04", "MAIN_ALPHA = 0.05",
     "test_claims_verdict.Levels.test_the_main_claim_is_tested_at_004"),
    ("main claim: C2 or C4", VERDICT, "main = two.passed and four.passed", "main = two.passed or four.passed",
     "test_claims_verdict.Combinations.test_all_sixteen"),
    ("the two second levels exchanged", VERDICT,
     "level = SECOND_ALPHA_IF_MAIN if main else SECOND_ALPHA_ALONE",
     "level = SECOND_ALPHA_ALONE if main else SECOND_ALPHA_IF_MAIN",
     "test_claims_verdict.Levels.test_second_at_005_after_the_main_claim"),
    ("second claim: D2 or D4", VERDICT, "g.passed and delta.passed)", "g.passed or delta.passed)",
     "test_claims_verdict.Combinations.test_all_sixteen"),
    ("the second claim changes the main claim", VERDICT, "return Decision(two, four, g, delta, main,",
     "return Decision(two, four, g, delta, main and g.passed,",
     "test_claims_verdict.Combinations.test_the_second_claim_never_changes_the_main_claim"),
    ("report: failed second tests not named", REPORT,
     'lines += _failed(texts, "failed_second", (("D2", found.d2), ("D4", found.d4)))', "pass",
     "test_claims_report.Report.test_each_failing_test_is_named"),
    ("report: the second sentence follows the main claim", REPORT,
     '"second_supported" if found.second else', '"second_supported" if found.main else',
     "test_claims_report.Report.test_the_four_verdicts"),
    ("report: D4 contributions not halved", REPORT,
     '(mean[f"delta_{part}_s14"] - mean[f"delta_{part}_s13"]) / 2',
     '(mean[f"delta_{part}_s14"] - mean[f"delta_{part}_s13"])',
     "test_claims_report.Report.test_the_contributions_add_up"),
    ("report: C4 contributions without the half of r", REPORT, '- half * mean[f"delta_{part}_r"]) / 2)',
     '- mean[f"delta_{part}_r"]) / 2)', "test_claims_report.Report.test_the_contributions_add_up"),
    ("report: ratio bounds of S-14", REPORT, '(("bound_g", "g_s13", "g_r"), ',
     '(("bound_g", "g_s14", "g_r"), ', "test_claims_report.Report.test_the_four_verdicts"),
    ("report: the lists D2 not checked", REPORT,
     'frozen._same("D2", v["d2"], [a - b for a, b in zip(v["g_s14"], v["g_s13"])])', "pass",
     "test_claims_report.Report.test_the_lists_are_checked_against_each_other"),
    ("tables: a half counted as below a half", TABLES, "d < Fraction(1, 2)", "d <= Fraction(1, 2)",
     "test_claims_tables.Tables.test_steps_and_degrees_below_a_half"),
    ("tables: the upper middle value as median", TABLES,
     "ordered[(len(ordered) - 1) // 2] + ordered[len(ordered) // 2]",
     "ordered[len(ordered) // 2] + ordered[len(ordered) // 2]",
     "test_claims_tables.Tables.test_the_median_of_the_steps"),
    ("tables: ratios to S-13", TABLES, 'column(arm, name), column("r", name))',
     'column(arm, name), column("s13", name))',
     "test_claims_tables.Tables.test_differences_and_ratios"),
    ("tables: S-12 - S-13", TABLES, 'frozen._difference(column("s13", name), column("s12", name))',
     'frozen._difference(column("s12", name), column("s13", name))',
     "test_claims_tables.Tables.test_differences_and_ratios"),
)


def copy_to(folder: Path) -> None:
    shutil.copyfile(V08 / "paths.py", folder / "paths.py")
    for package in ("counting", "claims", "tests"):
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
