"""Deliberate changes of `finding`, one at a time, each on a copy of the code in a temporary folder; the named test
has to catch every one. The code of the project is only read.

    python -B tests\\mutations_finding.py [--work DIR] [--jobs N]

First every named test has to pass on an unchanged copy. Then each change is made and its test run again; "caught" means
that the test fails. The exit code is 1 if a change is not caught, a text to change is not there exactly once or a test
does not pass on the unchanged copy.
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

PACKAGES = ("facts", "sharing", "worlds", "finding")
HELPERS = ("finding_common.py", "facts_common.py", "sharing_common.py", "reproduce_selection.py",
           "ORNEK_AB_v09.json")

V, R, D, T = "finding/values.py", "finding/report.py", "finding/verdict.py", "finding/tables.py"
ARMS_ = "test_finding_values.ArmsOfAPair"
PAIRS_ = "test_finding_values.DeltaOverThePairs"
DESC = "test_finding_values.Description"
REF = "test_finding_values.Refused"
REPORT = "test_finding_verdict_report.Report"
VERDICT = "test_finding_verdict_report.Verdict"
MADE = "test_finding_tables.Made"
EDGES = "test_finding_tables.Edges"
EVERY_ENTRY = f"{MADE}.test_every_entry_and_every_ratio"
C_TEST = f"{ARMS_}.test_c2_and_c4_use_rho_and_one_half"
PLAIN = f"{PAIRS_}.test_against_a_plain_computation"

# (what, file, old, new, the test that has to fail)
CHANGES = (
    ("C2 with own instead of rho", V, "C2=system.G - HALF * reference.G",
     'C2=system.G - HALF * of.get("own", reference).G', C_TEST),
    ("C4 with own instead of rho", V, 'C4=system.delta["Delta"] - HALF * reference.delta["Delta"]',
     'C4=system.delta["Delta"] - HALF * of.get("own", reference).delta["Delta"]', C_TEST),
    ("one half missing in C2", V, "C2=system.G - HALF * reference.G", "C2=system.G - reference.G",
     "test_finding_example.HandMade.test_c2_c4_and_c4_p"),
    ("one half missing in C4_P", V, 'C4_P=delta_p[REQUIRED[0]]["Delta"] - HALF * delta_p[REQUIRED[1]]["Delta"]',
     'C4_P=delta_p[REQUIRED[0]]["Delta"] - delta_p[REQUIRED[1]]["Delta"]',
     "test_finding_example.HandMade.test_c2_c4_and_c4_p"),
    ("s14f in the place of s16f", V, '    out["rho"] = _structure(reference)\n',
     '    out["rho"] = _structure(reference)\n    out["s16f"] = out["s14f"]\n',
     "test_finding_records.Records.test_records_fast"),
    ("the reference of the other version", V, 'references = {"on": pair.reference_on, "off": pair.reference_off}',
     'references = {"on": pair.reference_off, "off": pair.reference_on}', f"{ARMS_}.test_references_of_each_version"),
    ("own is the rho of the version", V, 'out["own"] = _structure(pair.reference_off)',
     'out["own"] = _structure(reference)', f"{ARMS_}.test_references_of_each_version"),
    ("equal from s14f", V, 'arms.equal(arms.synthetic(out["s16f"]))', 'arms.equal(arms.synthetic(out["s14f"]))',
     f"{ARMS_}.test_equal_is_the_median_of_s16f"),
    ("Delta_P over all 8! assignments", V, "at_once = _block_assignments(names, source_pairs)",
     "at_once = np.array(list(itertools.permutations(range(len(names)))), dtype=np.intp)", PLAIN),
    ("block permutations without exchange", V, "for swaps in itertools.product((0, 1), repeat=_SOURCE_PAIRS):",
     "for swaps in [(0,) * _SOURCE_PAIRS]:", PLAIN),
    ("the second way of Delta_P is not compared", V, "if one_by_one is not None and _means_one_by_one",
     "if one_by_one is None and _means_one_by_one", f"{PAIRS_}.test_the_two_ways_are_compared"),
    ("both ways learn the fast way only", V, "adapted = as_adapted(system_input_A)\n",
     'adapted = as_adapted(system_input_A)\n    ways = "fast"\n',
     "test_finding_values.Ways.test_both_reaches_every_part"),
    ("a tie of the second way is overlooked", V,
     "return tuple((degrees[s] > degrees[t]) - (degrees[s] < degrees[t])", "return tuple((degrees[s] > degrees[t])",
     f"{DESC}.test_order_and_ties_of_the_second_way"),
    ("below low counts all memberships", V, ".values() if forms.is_weak(v)]", ".values()]",
     f"{DESC}.test_below_low_counts_the_degrees_of_s16f"),
    ("below low means below all of them", V, "return sum(any(degree < v for v in weak)",
     "return sum(all(degree < v for v in weak)", f"{DESC}.test_below_low_counts_the_degrees_of_s16f"),
    ("the copier flag turned round", V, "copier = b is not None and b in pair.habits.active",
     "copier = b is not None and b not in pair.habits.active", f"{DESC}.test_source_pairs_counts_copier_and_share"),
    ("the eligibility of the versions is not compared", V, "if on.eligible != off.eligible:", "if False:",
     f"{REF}.test_versions_that_differ_in_eligibility"),
    ("an error passes with its message", V, "return _withholding(lambda: _evaluate(pair, ways, direct_mean))",
     "return _evaluate(pair, ways, direct_mean)", f"{REF}.test_no_exception_shows_a_value"),
    ("raw G with the accuracies of A", V, "truth.accuracies(pairs._accuracy_world(world))))",
     "truth.accuracies(world.A)))", f"{ARMS_}.test_raw_g"),
    ("level 0.05", D, "ALPHA = 0.04", "ALPHA = 0.05", f"{VERDICT}.test_the_level_is_004"),
    ("one passed test is enough", D, "two.passed and four.passed", "two.passed or four.passed",
     f"{VERDICT}.test_every_combination"),
    ("the two verdict sentences swapped", R, 'texts["supported" if found.holds else "not_supported"]',
     'texts["not_supported" if found.holds else "supported"]',
     f"{REPORT}.test_every_line_and_number_of_a_supported_claim"),
    ("one letter of an approved sentence", "finding/texts.json", "Doğrulayıcı hüküm verilmedi",
     "Doğrulayıcı hüküm verilmedı",
     "test_finding_verdict_report.Texts.test_the_approved_sentences_are_those_of_the_file"),
    ("p values of C2 and C4 swapped", R, "c2=frozen._p_text(found.c2, texts), c4=frozen._p_text(found.c4, texts)",
     "c2=frozen._p_text(found.c4, texts), c4=frozen._p_text(found.c2, texts)",
     f"{REPORT}.test_each_way_of_not_passing"),
    ("the two parts of S-16F swapped", R, 'PARTS_OF_CLAIM = ("s14rf", "s14f")', 'PARTS_OF_CLAIM = ("s14f", "s14rf")',
     f"{REPORT}.test_every_line_and_number_of_a_supported_claim"),
    ("shares of C4 not halved", R, "(of[0] - HALF * of[1]) / 2)", "(of[0] - HALF * of[1]))",
     f"{REPORT}.test_the_shares_add_up_to_c4"),
    ("C2 is not checked against G", R, '[a - HALF * b for a, b in zip(v["g_s16f"], v["g_rho"])])', 'v["c2"])',
     f"{REPORT}.test_every_list_is_checked_against_the_others"),
    ("a range with < for <=", T, 'return "middle" if copy_sum <= UPPER else "above"',
     'return "middle" if copy_sum < UPPER else "above"', f"{MADE}.test_the_borders_of_the_ranges"),
    ("the lower range with <= for <", T, "if copy_sum < LOWER:", "if copy_sum <= LOWER:",
     f"{MADE}.test_the_borders_of_the_ranges"),
    ("weights of copying and independent pairs exchanged", T,
     '(("copier", True, "kopyalayanı olan kaynak çiftleri"),\n           ("other", False,',
     '(("copier", False, "kopyalayanı olan kaynak çiftleri"),\n           ("other", True,',
     EVERY_ENTRY),
    ("share of weights with <= 1", T, "sum(w < 1 for w in weights)", "sum(w <= 1 for w in weights)", EVERY_ENTRY),
    ("a ratio with a negative reference", T, 'if not sum(denominator, Fraction(0)) > 0:', "if False:",
     f"{EDGES}.test_a_ratio_without_a_positive_reference_is_undefined"),
    ("ratios to the personal reliabilities", T, 'REFERENCE = "rho"', 'REFERENCE = "own"', EVERY_ENTRY),
    ("copying minus not copying turned round", T,
     'frozen._difference(_column(on, "s16f", name), _column(off, "s16f", name))',
     'frozen._difference(_column(off, "s16f", name), _column(on, "s16f", name))', EVERY_ENTRY),
)


def build_base(target: Path) -> None:
    """A copy of what the named tests need."""
    code = target / "v09"
    shutil.copytree(ROOT / "finding", code / "finding", ignore=shutil.ignore_patterns("__pycache__"))
    for name in PACKAGES[:-1]:
        shutil.copytree(ROOT / name, code / name, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(ROOT / "locate.py", code / "locate.py")
    (code / "tests").mkdir()
    for path in [ROOT / "tests" / name for name in HELPERS] + sorted((ROOT / "tests").glob("test_finding_*.py")):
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
    parser = argparse.ArgumentParser(description="deliberate changes of finding")
    parser.add_argument("--work", type=Path, help="an empty or missing folder for the copies")
    parser.add_argument("--jobs", type=int, default=3)
    arguments = parser.parse_args(argv)
    if not 1 <= arguments.jobs <= 3:
        parser.error("1 to 3 jobs: with this process at most four")
    work = arguments.work or Path(tempfile.mkdtemp(prefix="mutations_finding_"))
    work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()):
        parser.error("the work folder is not empty")
    build_base(work / "base")
    named = sorted({change[4] for change in CHANGES})
    if run_tests(work / "base", named):
        print("a named test does not pass on the unchanged copy")
        return 1
    print(f"unchanged copy: {len(named)} named tests pass")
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
