"""Deliberate changes of the driver, the second generator, the freeze tool and the copy finder, one at a time, each of
which a named test must catch (from `v09\\`: python -B tests/mutations_study.py [PART PARTS]; several parts may run side
by side).

The code and the tests are copied into a temporary folder and the copy is changed; the files themselves are not touched.
For every change the named test must pass on the unchanged copy and fail on the changed one, and not because the changed
copy cannot be imported. No change touches the way a pair of the study is generated, and no test makes one.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

V09 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V09))

import locate  # noqa: E402  (names the repository for the copies, which do not stand in it)

SCHEDULE, DRIVER, RECORD = (f"course/{name}.py" for name in ("schedule", "driver", "record"))
MANIFEST, GATEFILE, LEARN, TEXT = (f"course/{name}.py" for name in ("manifest", "gatefile", "learn_process", "text"))
RUN, APART, PLAN = "test_study_run", "test_study_apart", "test_study_plan"
FREEZE, FIND, FIXED = "test_freeze_manifest", "test_find_copies", "test_study_schedule"

CHANGES = (  # (what, file, old, new, test)
    ("the schedule line of v0.8", SCHEDULE, 'SCHEDULE_TEXT = "TESARON-V09-STUDY|',
     'SCHEDULE_TEXT = "TESARON-V08-STUDY|', f"{FIXED}.Schedule.test_the_formula"),
    ("the v0.8 seeds not excluded", SCHEDULE,
     "frozenset((*earlier.excluded_seeds(), *earlier.pair_seeds(V08_CORE, V08_SALT, V08_N)))",
     "frozenset(earlier.excluded_seeds())",
     f"{FIXED}.Schedule.test_the_excluded_seeds_are_those_of_both_published_runs"),
    ("excluded seeds accepted", SCHEDULE, "if set(seeds) & excluded_seeds():", "if False:",
     f"{FIXED}.Schedule.test_every_excluded_seed_refuses_the_schedule"),
    ("a local path in the plan", DRIVER, '"gate": manifest.GATE,', '"gate": str(manifest.REPOSITORY / manifest.GATE),',
     f"{PLAN}.Plan.test_what_the_plan_holds"),
    ("the salt in RESULT.json", DRIVER, 'if key not in ("salt", "seeds")}', 'if key not in ("seeds",)}',
     f"{RUN}.Files.test_the_salt_is_in_the_plan_alone"),
    ("the plan not compared whole", DRIVER, "if data != study.to_bytes(expected):", "if False:",
     f"{RUN}.Refusals.test_a_changed_plan"),
    ("the manifest not compared with the disk", DRIVER, "found = manifest.differences(data)", "found = []",
     f"{PLAN}.Refusals.test_a_changed_manifest_document_or_gate"),
    ("byte code accepted by a run", DRIVER, "    if caches:\n", "    if False:\n",
     f"{PLAN}.Refusals.test_byte_code_in_the_code_folders"),
    ("made-up values of N1 in the study", DRIVER, "if run.rehearsal:\n        return REHEARSAL_N1_DELTA",
     "if True:\n        return REHEARSAL_N1_DELTA",
     f"{PLAN}.N1.test_the_values_come_from_the_result_of_the_gate"),
    ("another result of the gate accepted", DRIVER, 'if manifest.sha256(data) != run.plan["gate_sha256"]:',
     "if False:", f"{PLAN}.N1.test_the_values_come_from_the_result_of_the_gate"),
    ("a record not checked at the merge", DRIVER, "record.check_record(found[i], i)", "pass",
     f"{RUN}.Refusals.test_a_changed_byte_in_a_record_stops"),
    ("the repetition compares nothing", DRIVER, "if differing:", "if False:",
     f"{RUN}.Repetition.test_a_difference_is_seen_and_stops_the_repetition"),
    ("a difference of the repetition does not stop", DRIVER,
     'run.stop(study.StudyStop("the repetition differs from the first computation", step="repetition"))', "pass",
     f"{RUN}.Repetition.test_a_difference_is_seen_and_stops_the_repetition"),
    ("no printed text of a stop", DRIVER, 'study.write_new(out / STOP_TEXT, (text + "\\n").encode("utf-8"))', "pass",
     f"{RUN}.Refusals.test_a_changed_byte_in_a_record_stops"),
    ("merge accepts a repetition", DRIVER, "if (out / MARKER).is_file():", "if False:",
     f"{RUN}.Repetition.test_merge_refuses_a_repetition"),
    ("the worker shows its message", DRIVER,
     'except MemoryError:\n            return _interrupted("out of memory", index)',
     'except MemoryError as error:\n            return _interrupted(f"out of memory ({error})", index)',
     f"{APART}.Shortage.test_in_generation"),
    ("the command line repeated", "run_study.py",
     'print("refused: the command line is not understood (see --help)", file=sys.stderr)',
     'print(f"refused: the command line is not understood: {message}", file=sys.stderr)',
     f"{RUN}.Refusals.test_the_command_line_and_an_unexpected_error_show_nothing"),
    ("an error with its message", "run_study.py", 'print(f"error: {type(error).__name__}", file=sys.stderr)',
     'print(f"error: {type(error).__name__}: {error}", file=sys.stderr)',
     f"{RUN}.Refusals.test_the_command_line_and_an_unexpected_error_show_nothing"),
    ("the learning apart not compared", RECORD, "if _as_written(apart) != _as_written(here):", "if False:",
     f"{APART}.Apart.test_a_different_answer_stops"),
    ("a float taken for a fraction", RECORD, "return {version: {name: ({s: encode(v) for s, v in degrees.items()},",
     "return {version: {name: ({s: v for s, v in degrees.items()},",
     f"{APART}.Apart.test_a_different_answer_stops"),
    ("the version without copying not sent", RECORD, "return made.on.A.system_input, made.off.A.system_input",
     "return made.on.A.system_input, made.on.A.system_input",
     f"{APART}.Apart.test_the_process_receives_the_two_system_inputs_of_A_alone"),
    ("B's system input to the separate process", RECORD,
     "return made.on.A.system_input, made.off.A.system_input",
     "return made.on.B.system_input, made.off.B.system_input",
     f"{APART}.Apart.test_the_process_receives_the_two_system_inputs_of_A_alone"),
    ("the process learns by the second way", LEARN, 'WAY = "first"', 'WAY = "fast"',
     f"{APART}.Apart.test_the_process_learns_by_the_recorded_way"),
    ("the exit code of the child ignored", LEARN, "if done.returncode == NO_MEMORY:", "if False:",
     f"{APART}.Shortage.test_in_the_separate_process"),
    ("an unusable class fit not named", LEARN, "if done.returncode == NO_FIT:", "if False:",
     f"{APART}.Apart.test_an_unusable_class_fit_is_named"),
    ("the child does not tell an unusable fit", LEARN, "sys.exit(NO_FIT)", "raise",
     f"{APART}.Apart.test_the_child_tells_an_unusable_class_fit"),
    ("a process that cannot be started stops", LEARN, "raise NotStarted() from None", "raise",
     f"{APART}.Shortage.test_a_process_that_cannot_be_started"),
    ("the tables of the generators not compared", RECORD,
     "if any(tables[name] != second[version][W][name] for name in SECOND_TABLES):", "if False:",
     f"{APART}.Apart.test_tables_of_the_second_generator_that_differ_stop"),
    ("the private tables not compared", RECORD, 'if private != second["private"]:', "if False:",
     f"{APART}.Apart.test_tables_of_the_second_generator_that_differ_stop"),
    ("the reference vectors not compared", RECORD,
     "if [str(v) for v in first] != [str(v) for v in other] or list(first) != list(other):", "if False:",
     f"{APART}.Apart.test_tables_of_the_second_generator_that_differ_stop"),
    ("a pair not admitted by its check", RECORD, "        check.check_pair(made)\n", "        pass\n",
     f"{APART}.Apart.test_a_refused_pair_stops"),
    ("a lack of memory stops the run", RECORD, "except (MemoryError, learn_process.NotStarted) as error:",
     "except learn_process.NotStarted as error:", f"{APART}.Shortage.test_in_generation"),
    ("the fast way", RECORD, 'ways="both"', 'ways="fast"', f"{RUN}.Ways.test_both_ways_and_the_first_fifty"),
    ("the permutation mean enumerated for every pair", RECORD, "direct_mean=index < DIRECT_MEAN_PAIRS",
     "direct_mean=True", f"{RUN}.Ways.test_both_ways_and_the_first_fifty"),
    ("an ineligible pair judged in one version alone", RECORD,
     "            for version in VERSIONS:\n                study._check_ineligible",
     "            for version in VERSIONS[:1]:\n                study._check_ineligible",
     f"{RUN}.Ways.test_an_ineligible_pair"),
    ("G not recomputed", RECORD, "_exact(G[arm]) != total / len(source_pairs) or ", "",
     f"{RUN}.Checks.test_each_identity"),
    ("Delta_P not recomputed", RECORD,
     "if not all(_delta_p_agrees(delta_p[arm], delta[arm], _exact(version[\"M\"][arm])) for arm in DELTA_P_ARMS):",
     "if False:", f"{RUN}.Checks.test_each_identity"),
    ("C4_P not recomputed", RECORD,
     'and _exact(version["C4_P"])\n            == _exact(delta_p[system]["Delta"]) - _exact(delta_p[reference]'
     '["Delta"]) / 2)', "and True)", f"{RUN}.Checks.test_each_identity"),
    ("rho of the copiers taken as it stands", RECORD, "    if copying:\n        for e in",
     '    expected = {s: _exact(v) for s, v in degrees["rho"].items()}\n    if False:\n        for e in',
     f"{RUN}.Checks.test_each_identity"),
    ("rho of a copier with the wrong sign", RECORD, "expected[s] = own[s] + spec3.J", "expected[s] = own[s] - spec3.J",
     f"{RUN}.Checks.test_the_records_of_the_run_are_sound"),
    ("the three copiers accepted", RECORD, "return copying == spec3.N_ACTIVE and", "return",
     f"{RUN}.Checks.test_each_identity"),
    ("the copiers of the two versions not compared", RECORD, "return (of(on) == of(off) and", "return (True and",
     f"{RUN}.Checks.test_each_identity"),
    ("the sum of the shares not recomputed", RECORD, 'and _exact(version["copy_sum"]) == total', "",
     f"{RUN}.Checks.test_each_identity"),
    ("a float written with nine digits", TEXT, 'format(value, ".16e")', 'format(value, ".8e")',
     f"{RUN}.Values.test_a_value_is_read_back_as_it_was"),
    ("temporary folders listed", MANIFEST, 'part == "__pycache__" or part.startswith(TEMPORARY_PREFIX)',
     'part == "__pycache__"', f"{FREEZE}.Write.test_what_the_manifest_holds"),
    ("the earlier manifests not compared", "freeze.py",
     "for differing in (manifest.earlier_differences(), manifest.gate_differences()):",
     "for differing in (manifest.gate_differences(),):",
     f"{FREEZE}.Write.test_write_refuses_byte_code_documents_and_earlier_code"),
    ("a gate that did not pass", GATEFILE, 'if found.get("passed") is not True:', "if False:",
     f"{FREEZE}.Write.test_write_refuses_a_gate_that_does_not_count"),
    ("a trial of the gate", GATEFILE, 'found.get("trial") is not False or ', "",
     f"{FREEZE}.Write.test_write_refuses_a_gate_that_does_not_count"),
    ("a file changed since the gate", GATEFILE, "elif hashes[name] != named[name]:", "elif False:",
     f"{FREEZE}.Write.test_write_refuses_a_file_changed_since_the_gate"),
    ("byte code accepted by the freeze", "freeze.py", "    if caches:\n", "    if False:\n",
     f"{FREEZE}.Write.test_write_refuses_byte_code_documents_and_earlier_code"),
    ("a place to be filled accepted", "freeze.py",
     "if any(mark.encode(\"utf-8\") in text for mark in manifest.UNFILLED):", "if False:",
     f"{FREEZE}.Write.test_write_refuses_byte_code_documents_and_earlier_code"),
    ("another generator of the second kind", "second/generator.py", "a.u(41)-20", "a.u(40)-20",
     f"{FIXED}.Second.test_the_tables_are_those_of_the_generator"),
    ("the copy finder does nothing", "find_copies.py", "main = tool.main", "def main(argv=None):\n    return 0",
     f"{FIND}.Find.test_every_form"),
)


def copy_to(folder: Path) -> None:
    shutil.copytree(V09, folder, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "_tmp_*"))


def run(folder: Path, tests: list) -> subprocess.CompletedProcess:
    environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "TESARON_FROZEN": str(locate.REPOSITORY)}
    environment.pop("TESARON_SLOW", None)
    return subprocess.run([sys.executable, "-B", "-m", "unittest", *tests], cwd=folder / "tests", capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env=environment, timeout=900)


def main(argv) -> int:
    part, of = (int(n) for n in argv) if argv else (0, 1)
    changes, missed = CHANGES[part::of], 0
    with tempfile.TemporaryDirectory(prefix="_tmp_mutations-") as temporary:
        folder = Path(temporary) / "v09"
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
