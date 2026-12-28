"""Deliberate changes of the driver, the freeze tool and the copy finder, one at a time, each of which a named test must
catch (from `v08\\`: python -B tests/study_mutations.py [PART PARTS]; several parts may run side by side).

The code and the tests are copied into a temporary folder in `v08\\` and the copy is changed; the files themselves are
not touched. For every change the named test must pass on the unchanged copy and fail on the changed one, and not
because the changed copy cannot be imported. No change touches the way a pair of the study is generated, and no test
makes one.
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

SCHEDULE, DRIVER, RECORD, MANIFEST = (f"studyrun/{name}.py" for name in ("schedule", "driver", "record", "manifest"))
LEARN, VALUES = "studyrun/learn_process.py", "claims/values.py"
FLOW, PLAN, FREEZE, FIND = ("test_study_run", "test_study_plan", "test_freeze_manifest", "test_find_copies")

CHANGES = (  # (what, file, old, new, test)
    ("the schedule line of v0.7", SCHEDULE, 'SCHEDULE_TEXT = "TESARON-V08-STUDY|',
     'SCHEDULE_TEXT = "TESARON-V07-STUDY|', "test_study_schedule.Schedule.test_the_formula"),
    ("the v0.7 seeds not excluded", SCHEDULE, "(*study.DEV_SEEDS, *study.pair_seeds(V07_CORE, V07_SALT, V07_N))",
     "study.DEV_SEEDS", "test_study_schedule.Schedule.test_the_excluded_seeds_are_those_of_the_published_run"),
    ("excluded seeds accepted", SCHEDULE, "if set(seeds) & excluded_seeds():", "if False:",
     "test_study_schedule.Schedule.test_every_excluded_seed_refuses_the_schedule"),
    ("a local path in the plan", DRIVER, '{"manifest": manifest.NAME,', '{"manifest": str(manifest.path()),',
     f"{PLAN}.Plan.test_what_the_plan_holds"),
    ("the salt in RESULT.json", DRIVER, 'if key not in ("salt", "seeds")}', 'if key not in ("seeds",)}',
     f"{FLOW}.Files.test_the_salt_is_in_the_plan_alone"),
    ("the plan not compared whole", DRIVER, "if data != study.to_bytes(expected):", "if False:",
     f"{FLOW}.Refusals.test_a_changed_plan"),
    ("the manifest not compared with the disk", DRIVER, "found = manifest.differences(data)", "found = []",
     f"{PLAN}.Refusals.test_a_changed_manifest_or_document"),
    ("the salt file path printed", DRIVER, 'raise Refused("there is no salt file at the path given")',
     'raise Refused(f"there is no salt file at the path given: {salt_file}")',
     f"{PLAN}.Refusals.test_wrong_salt_files"),
    ("a record not checked at the merge", DRIVER, "record.check_record(found[i], i)", "pass",
     f"{FLOW}.Refusals.test_a_changed_byte_in_a_record_stops"),
    ("the repetition compares nothing", DRIVER, "if differing:", "if False:",
     f"{FLOW}.Repetition.test_a_difference_is_seen"),
    ("the learning apart not compared", RECORD, "if apart != here:", "if False:",
     f"{FLOW}.Apart.test_a_different_answer_stops"),
    ("the degrees of the evaluation not compared", RECORD,
     "if result.eligible and not _same_as_learned(result, here):", "if False:",
     f"{FLOW}.Apart.test_the_evaluation_must_use_the_degrees_learned_apart"),
    ("the fast way", RECORD, 'ways="both"', 'ways="fast"', f"{FLOW}.Ways.test_both_ways_and_the_first_fifty"),
    ("S-12 by its general definition for every pair", RECORD, "general_s12=index < GENERAL_S12_PAIRS",
     "general_s12=True", f"{FLOW}.Ways.test_both_ways_and_the_first_fifty"),
    ("B's system input to the separate process", RECORD, "learn_separately(study._child_input(made))",
     "learn_separately(made.B.system_input)", f"{FLOW}.Apart.test_the_process_receives_the_system_input_of_A_alone"),
    ("the tables of the generators not compared", RECORD, "if first != second:", "if False:",
     f"{FLOW}.Apart.test_tables_that_differ_stop"),
    ("an ineligible pair not judged by the general way", RECORD,
     "study._check_ineligible(admitted, result.counts, index)", "pass", f"{FLOW}.Ways.test_an_ineligible_pair"),
    ("G not recomputed", RECORD, "study._exact(G[arm]) != total / len(source_pairs) or ", "",
     f"{FLOW}.Checks.test_each_identity"),
    ("C4 not recomputed", RECORD, 'study._exact(record["C4"]) == of["s13"]["Delta"] - of["r"]["Delta"] / 2',
     "True", f"{FLOW}.Checks.test_each_identity"),
    ("the command line repeated", "run_study.py",
     'print("refused: the command line is not understood (see --help)", file=sys.stderr)',
     'print(f"refused: the command line is not understood: {message}", file=sys.stderr)',
     f"{FLOW}.Refusals.test_the_command_line_and_an_unexpected_error_show_nothing"),
    ("an error with its message", "run_study.py", 'print(f"error: {type(error).__name__}", file=sys.stderr)',
     'print(f"error: {type(error).__name__}: {error}", file=sys.stderr)',
     f"{FLOW}.Refusals.test_the_command_line_and_an_unexpected_error_show_nothing"),
    ("a lack of memory stops the run", RECORD, "except (MemoryError, learn_process.NotStarted) as error:",
     "except learn_process.NotStarted as error:", f"{FLOW}.Shortage.test_in_generation"),
    ("the evaluation makes a failure of it", VALUES, "except MemoryError:  # a lack of memory is no finding",
     "except ImportError:  # a lack of memory is no finding", f"{FLOW}.Shortage.test_in_the_evaluation"),
    ("the evaluation keeps its message", VALUES,
     "except MemoryError:  # a lack of memory is no finding\n        failure = MemoryError()\n",
     "except MemoryError as error:\n        failure = MemoryError(str(error))\n",
     f"{FLOW}.Shortage.test_the_evaluation_passes_it_on_bare"),
    ("a nested call loses the first type", VALUES,
     "    except EvaluationFailed as error:  # of an inner call\n        failure = EvaluationFailed(str(error))\n", "",
     f"{FLOW}.Nested.test_the_first_type_is_named_and_its_text_is_not"),
    ("the worker shows its message", DRIVER,
     'except MemoryError:\n            return _interrupted("out of memory", index)',
     'except MemoryError as error:\n            return _interrupted(f"out of memory ({error})", index)',
     f"{FLOW}.Shortage.test_outside_the_steps"),
    ("a lack of memory in a record check stops", RECORD, "    except MemoryError:\n        raise\n", "",
     f"{FLOW}.Shortage.test_in_the_check_of_a_record"),
    ("the exit code of the child ignored", LEARN, "if done.returncode == NO_MEMORY:", "if False:",
     f"{FLOW}.Shortage.test_in_the_separate_process"),
    ("the child does not tell", LEARN, "sys.exit(NO_MEMORY)", "raise",
     f"{FLOW}.Shortage.test_in_the_separate_process"),
    ("a process that cannot be started stops", LEARN, "raise NotStarted() from None", "raise",
     f"{FLOW}.Shortage.test_a_process_that_cannot_be_started"),
    ("merge accepts a repetition", DRIVER, "if (out / MARKER).is_file():", "if False:",
     f"{FLOW}.Repetition.test_merge_refuses_a_repetition"),
    ("temporary folders listed", MANIFEST, 'part == "__pycache__" or part.startswith(TEMPORARY_PREFIX)',
     'part == "__pycache__"', f"{FREEZE}.Write.test_what_the_manifest_holds"),
    ("v07 not compared with its manifest", MANIFEST, "    found += v07_differences()\n", "",
     f"{FREEZE}.Verify.test_every_difference_of_v07_from_its_manifest"),
    ("byte code accepted", "freeze.py", "    if caches:\n", "    if False:\n", f"{FREEZE}.Write.test_write_refuses"),
    ("a place to be filled accepted", "freeze.py",
     "if any(mark.encode(\"utf-8\") in text for mark in manifest.UNFILLED):", "if False:",
     f"{FREEZE}.Write.test_write_refuses"),
    ("big-endian UTF-16 not looked for", "find_copies.py",
     'lower.encode("utf-16-le"), lower.encode("utf-16-be")', 'lower.encode("utf-16-le")',
     f"{FIND}.Find.test_every_form"),
    ("nothing kept between two chunks", "find_copies.py", "tail = data[-keep:]", 'tail = b""',
     f"{FIND}.Find.test_across_two_chunks"),
    ("a name that holds the secret shown", "find_copies.py", "return HIDDEN", "return name",
     f"{FIND}.Find.test_a_name_that_holds_the_secret_is_not_shown"),
)


def copy_to(folder: Path) -> None:
    for name in ("paths.py", "run_study.py", "freeze.py", "find_copies.py"):
        shutil.copyfile(V08 / name, folder / name)
    for package in ("counting", "claims", "studyrun", "tests"):
        shutil.copytree(V08 / package, folder / package, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", "_tmp_*"))


def run(folder: Path, tests: list) -> subprocess.CompletedProcess:
    environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    environment.pop("V08_SLOW", None)
    return subprocess.run([sys.executable, "-B", "-m", "unittest", *(f"tests.{t}" for t in tests)], cwd=folder,
                          capture_output=True, text=True, env=environment, timeout=600)


def main(argv) -> int:
    part, of = (int(n) for n in argv) if argv else (0, 1)
    changes, missed = CHANGES[part::of], 0
    with tempfile.TemporaryDirectory(prefix="_tmp_", dir=V08) as temporary:
        folder = Path(temporary)
        copy_to(folder)
        unchanged = run(folder, sorted({change[4] for change in changes}))  # all named tests in one process
        if unchanged.returncode != 0:
            raise RuntimeError(f"a named test fails on the unchanged copy:\n{unchanged.stderr[-3000:]}")
        for what, name, old, new, test in changes:
            copy_to(folder)
            text = (folder / name).read_text(encoding="utf-8")
            if text.count(old) != 1:
                raise RuntimeError(f"'{old}' does not occur exactly once in {name}")
            (folder / name).write_bytes(text.replace(old, new).encode("utf-8"))
            result = run(folder, [test])
            summary = result.stderr.strip().splitlines()[-1]
            caught = (result.returncode != 0 and "_FailedTest" not in result.stderr
                      and "SyntaxError" not in result.stderr)
            missed += not caught
            print(f"{what} | {name} | {test} | {'caught' if caught else 'MISSED'} | {summary}", flush=True)
    print(f"{len(changes)} changes, {len(changes) - missed} caught")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
