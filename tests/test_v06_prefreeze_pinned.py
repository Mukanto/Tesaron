"""PREREG_v0.6 section 9, check 4, "The classification" (four lists) and "The pinned file" (author, 2026-12-21, approach B), and section 10, "The coding round of B": the
pinned DENSITY reference `DENSITY_STUDY_omega.json` is kept with its bytes, only hashed, never reproduced, never overwritten; its successor `DENSITY_STUDY_omega_r2.json` is a
reproduced file. The binding conditions of the author, each covered here:

  1. the SHA-256 of the old file stays `0639676e...7551`;  2. the pinned file is never reproduced, under any condition;  3. the new file never overwrites the old one;
  4. every JSON is in exactly one class;  5. `DEV_COUNTS_F4.json` is in the reproduced class;  6. `half_base` stays compared;  7. no new exception of the comparison
  besides `runtime_seconds`.

Everything runs on fixture repositories with stand-in starters: no real reproduction is made, nothing is written into the real repository, and no test depends on the real
`prereg/v06/` holding `DENSITY_STUDY_omega_r2.json` (it does not, until its transfer).
"""

from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path
from unittest import mock

from audit import freeze as base
from audit.v06 import prefreeze_check as PF
from tests.test_v06_prefreeze_checks import stub_starter
from tests.test_v06_prefreeze_fixture import (PINNED_NAME, PINNED_ROW, PINNED_SHA, PINNED_TEXT, REPRODUCED, ROOT, SEALED, VOID_NAME, VOID_SHA, FixtureCase, put, real_state,
                                              tree_state)

STUDY = "prereg/v06"
OLD = "DENSITY_STUDY_omega.json"
NEW = "DENSITY_STUDY_omega_r2.json"
PINNED_SHA_IN_FULL = "0639676eba68d1d733256041878486156007a2aa15b5edf6989ca9d5bbf37551"
REAL_NAMES = ("DENSITY_STUDY_omega_r2.json", "DIAGNOSIS_blame.json", "FOLD_STUDY_train.json", "PAIRS_SUPPORT_AUDIT.json", "DEV_COUNTS_F4.json")


# ------------------------------------------------------------------------------------------------ the real constants
class ConstantsTests(unittest.TestCase):
    def test_the_pinned_class_is_the_old_file_with_its_sha256_and_its_successor(self):  # condition 1
        self.assertEqual(PF.PINNED, ((OLD, PINNED_SHA_IN_FULL, NEW),))
        self.assertEqual(len(PF.PINNED[0][1]), 64)

    def test_the_real_old_file_has_the_pinned_hash_and_the_text_says_so(self):
        self.assertEqual(base.sha256_file(str(ROOT / STUDY / OLD)), PF.PINNED[0][1])
        text = (ROOT / "prereg" / "PREREG_v0.6.md").read_bytes().decode("utf-8")
        self.assertIn(PF.PINNED[0][1], text)
        self.assertIn(f"`prereg/v06/{OLD}`", text)
        self.assertIn(f"`{NEW}`", text)

    def test_the_reproduced_names_in_order_and_the_density_row(self):
        self.assertEqual(tuple(r[0] for r in PF.REPRODUCED), REAL_NAMES)
        self.assertEqual(PF.REPRODUCED[0], (NEW, "audit.v06.dev_runner", ("density", "--n", "100"), PF.IGNORED_RUNTIME))
        self.assertEqual(PF.REPRODUCED[1][1:3], ("audit.v06.dev_runner", ("diagnose", "--n", "100")))
        self.assertEqual(PF.REPRODUCED[2][1:3], ("audit.v06.dev_runner", ("folds", "--n", "100")))
        self.assertEqual(PF.REPRODUCED[3][1:3], ("audit.v06.dev_runner", ("pairs", "--n", "100")))
        self.assertEqual(PF.REPRODUCED[4][1:3], ("audit.v06.devcounts", ("--n", "100")))

    def test_the_old_name_is_not_a_reproduced_file_and_the_successor_is(self):  # condition 2
        self.assertNotIn(OLD, [r[0] for r in PF.REPRODUCED])
        self.assertIn(PF.PINNED[0][2], [r[0] for r in PF.REPRODUCED])
        self.assertEqual(PF.PINNED[0][2], PF.REPRODUCED[0][0])

    def test_no_name_is_in_two_of_the_four_lists(self):  # condition 4, on the real constants
        lists = {"reproduced": [r[0] for r in PF.REPRODUCED], "sealed": list(PF.SEALED), "void": [v[0] for v in PF.VOID], "pinned": [p[0] for p in PF.PINNED]}
        names = [n for lst in lists.values() for n in lst]
        self.assertEqual(len(names), len(set(names)))
        for a in lists:
            for b in lists:
                if a < b:
                    self.assertEqual(set(lists[a]) & set(lists[b]), set(), (a, b))
        self.assertEqual(len(lists["reproduced"]), 5)
        self.assertEqual(len(lists["sealed"]), 4)
        self.assertEqual((len(lists["void"]), len(lists["pinned"])), (1, 1))

    def test_dev_counts_is_exactly_once_in_reproduced_and_in_no_other_list(self):  # condition 5
        rows = [r for r in PF.REPRODUCED if r[0] == "DEV_COUNTS_F4.json"]
        self.assertEqual(rows, [("DEV_COUNTS_F4.json", "audit.v06.devcounts", ("--n", "100"), PF.IGNORED_RUNTIME)])
        self.assertEqual(rows[0][3], PF.IGNORED_RUNTIME)
        self.assertEqual([n for n in PF.SEALED if n == "DEV_COUNTS_F4.json"], [])
        self.assertEqual([v for v in PF.VOID if v[0] == "DEV_COUNTS_F4.json"], [])
        self.assertEqual([p for p in PF.PINNED if "DEV_COUNTS_F4.json" in (p[0], p[2])], [])

    def test_the_real_classification_has_no_problem_and_covers_the_real_files(self):  # condition 4, on the real folder (the class lists only, not the presence of the successor)
        before = real_state()
        self.assertEqual(PF.classification_problems(ROOT), [])
        self.assertEqual(real_state(), before)

    def test_no_new_exception_of_the_comparison(self):  # condition 7
        self.assertEqual(PF.IGNORED_RUNTIME, (("runtime_seconds",),))
        for name, _module, _args, ignored in PF.REPRODUCED:
            self.assertEqual(ignored, (("runtime_seconds",),), name)
            self.assertIs(ignored, PF.IGNORED_RUNTIME, name)


class HalfBaseTests(unittest.TestCase):
    """Condition 6: `seeds.half_base` (the key that tells the 03a deviation of S6 from the old file) is compared."""

    @staticmethod
    def doc(half_base=..., runtime=1.0):
        seeds = {"world": 700000, "encoder": 710000, "split": 720000}
        if half_base is not ...:
            seeds["half_base"] = half_base
        return {"n": 100, "seeds": seeds, "runtime_seconds": runtime, "rows": [1, 2.5]}

    def test_a_difference_only_in_half_base_is_found_at_its_path(self):
        found = PF.compare_documents(self.doc(half_base=1), self.doc(half_base=2), PF.IGNORED_RUNTIME)
        self.assertIsNotNone(found)
        self.assertTrue(found.endswith("half_base"), found)

    def test_half_base_present_in_one_and_absent_in_the_other_is_a_difference(self):
        self.assertIsNotNone(PF.compare_documents(self.doc(half_base=1), self.doc(), PF.IGNORED_RUNTIME))
        self.assertIsNotNone(PF.compare_documents(self.doc(), self.doc(half_base=1), PF.IGNORED_RUNTIME))

    def test_a_difference_only_in_the_runtime_is_none(self):
        self.assertIsNone(PF.compare_documents(self.doc(half_base=1, runtime=1.0), self.doc(half_base=1, runtime=987.5), PF.IGNORED_RUNTIME))
        self.assertIsNone(PF.compare_documents(self.doc(runtime=1.0), self.doc(runtime=2.0), PF.IGNORED_RUNTIME))

    def test_half_base_is_not_in_the_ignored_paths_of_any_reproduced_file(self):
        for _name, _module, _args, ignored in PF.REPRODUCED:
            self.assertNotIn(("seeds", "half_base"), ignored)
            self.assertEqual([p for p in ignored if "half_base" in p], [])


# ------------------------------------------------------------------------------------------------ fixtures
class PinnedCase(FixtureCase):
    def setUp(self):
        super().setUp()
        for target, value in (("VOID", ((VOID_NAME, VOID_SHA),)), ("PINNED", PINNED_ROW)):  # the fixture's void and pinned files have their own bytes
            patch = mock.patch.object(PF, target, value)
            patch.start()
            self.addCleanup(patch.stop)

    def check(self, repo, only=None, calls=None, **kw):
        return PF.check_reproduce(repo, only, self.tmp, stub_starter(calls=calls), **kw)

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        calls = []

        def starter(*a, **k):
            calls.append(a)
            raise AssertionError("a starter must never be called here")

        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), mock.patch.object(PF.run_checks, "__defaults__", (None, None, starter, print, None)):
            code = PF.main(list(argv))
        return code, out.getvalue(), err.getvalue(), calls


class FixtureClassificationTests(PinnedCase):
    def test_positive_every_file_is_in_one_list_and_the_whole_check_passes(self):  # condition 4
        repo = self.repo()
        names = sorted(p.name for p in (repo / STUDY).glob("*.json"))
        self.assertEqual(sorted(names), sorted([*REPRODUCED, *SEALED, VOID_NAME, PINNED_NAME]))
        self.assertEqual(PF.classification_problems(repo), [])
        self.assertEqual(self.check(repo), [])

    def test_a_json_in_no_list_is_a_problem(self):
        repo = self.repo()
        put(repo, f"{STUDY}/NEW_STUDY.json", "{}\n")
        self.assertEqual(PF.classification_problems(repo), [f"{STUDY}/NEW_STUDY.json is in none of the lists of the reproduction check"])
        self.assertEqual(self.check(repo), [f"{STUDY}/NEW_STUDY.json is in none of the lists of the reproduction check"])

    def test_the_pinned_name_also_in_reproduced_is_in_more_than_one_list(self):
        repo = self.repo()
        row = (OLD, "audit.v06.dev_runner", ("density", "--n", "100"), PF.IGNORED_RUNTIME)
        with mock.patch.object(PF, "REPRODUCED", PF.REPRODUCED + (row,)):
            self.assertEqual(PF.classification_problems(repo), [f"{OLD} is in more than one list"])

    def test_the_pinned_name_also_in_sealed_is_in_more_than_one_list(self):
        repo = self.repo()
        with mock.patch.object(PF, "SEALED", PF.SEALED + (OLD,)):
            self.assertEqual(PF.classification_problems(repo), [f"{OLD} is in more than one list"])
            self.assertEqual(self.check(repo), [f"{OLD} is in more than one list"])

    def test_the_pinned_name_also_in_void_is_in_more_than_one_list(self):
        repo = self.repo()
        with mock.patch.object(PF, "VOID", PF.VOID + ((OLD, PINNED_SHA),)):
            self.assertEqual(PF.classification_problems(repo), [f"{OLD} is in more than one list"])

    def test_the_successor_in_the_pinned_class_too_is_in_more_than_one_list(self):
        repo = self.repo()
        with mock.patch.object(PF, "PINNED", PINNED_ROW + ((NEW, PINNED_SHA, NEW),)):
            self.assertIn(f"{NEW} is in more than one list", PF.classification_problems(repo))


class PinnedFileTests(PinnedCase):
    def test_the_pinned_file_missing_is_a_problem(self):
        repo = self.repo()
        (repo / STUDY / OLD).unlink()
        self.assertEqual(self.check(repo), [f"the pinned file is missing: {STUDY}/{OLD}"])

    def test_a_pinned_file_with_one_byte_changed_is_a_problem(self):
        repo = self.repo()
        path = repo / STUDY / OLD
        raw = bytearray(path.read_bytes())
        raw[2] ^= 0x01
        path.write_bytes(bytes(raw))
        self.assertEqual(self.check(repo), [f"the pinned file's SHA-256 is not the pinned one: {STUDY}/{OLD}"])

    def test_the_successor_missing_from_the_folder_is_a_problem(self):
        repo = self.repo()
        (repo / STUDY / NEW).unlink()
        self.assertEqual(self.check(repo, only=["FOLD_STUDY_train.json"]), [f"the successor of the pinned file {OLD} is missing: {STUDY}/{NEW}"])
        # with every reproduced file selected, the missing reproduced file itself is reported as well (after the pinned-file problems)
        self.assertEqual(self.check(repo), [f"the successor of the pinned file {OLD} is missing: {STUDY}/{NEW}", f"the selected file is missing: {STUDY}/{NEW}"])

    def test_the_successor_that_is_not_a_reproduced_name_is_a_problem(self):
        repo = self.repo()
        with mock.patch.object(PF, "PINNED", ((OLD, PINNED_SHA, "NOT_LISTED.json"),)):
            self.assertEqual(self.check(repo, only=["FOLD_STUDY_train.json"]), [f"the successor of the pinned file {OLD} is not a reproduced file: NOT_LISTED.json",
                                                                              f"the successor of the pinned file {OLD} is missing: {STUDY}/NOT_LISTED.json"])
            put(repo, f"{STUDY}/NOT_LISTED.json", "{}\n")  # present, but in no list: the classification says so too, first
            self.assertEqual(self.check(repo, only=["FOLD_STUDY_train.json"]), [f"{STUDY}/NOT_LISTED.json is in none of the lists of the reproduction check",
                                                                              f"the successor of the pinned file {OLD} is not a reproduced file: NOT_LISTED.json"])

    def test_the_problems_come_in_the_order_of_the_text(self):
        repo = self.repo()
        (repo / STUDY / OLD).unlink()
        (repo / STUDY / NEW).unlink()
        self.assertEqual(self.check(repo, only=["FOLD_STUDY_train.json"]), [f"the pinned file is missing: {STUDY}/{OLD}", f"the successor of the pinned file {OLD} is missing: {STUDY}/{NEW}"])

    def test_the_pinned_file_is_only_hashed_never_parsed(self):
        repo = self.repo()
        junk = b"\xff\xfe not json at all \x00"
        put(repo, f"{STUDY}/{OLD}", "x")
        (repo / STUDY / OLD).write_bytes(junk)
        import hashlib
        row = ((OLD, hashlib.sha256(junk).hexdigest(), NEW),)
        calls = []
        with mock.patch.object(PF, "PINNED", row):
            self.assertEqual(self.check(repo, calls=calls), [])
        self.assertNotIn(OLD, [c[0] for c in calls])


class NeverReproducedTests(PinnedCase):
    def test_a_recording_starter_is_never_called_for_the_old_file_and_is_for_the_new_one(self):  # condition 2
        repo = self.repo()
        calls = []
        self.assertEqual(self.check(repo, only=None, calls=calls), [])
        names = [c[0] for c in calls]
        self.assertNotIn(OLD, names)
        self.assertIn(NEW, names)
        self.assertEqual(names, list(REPRODUCED))
        self.assertEqual(len(calls), 5)

    def test_only_with_the_old_name_is_refused_and_nothing_runs(self):
        repo = self.repo()
        calls = []
        with self.assertRaises(ValueError) as caught:
            self.check(repo, only=[OLD], calls=calls)
        self.assertIn("not a reproduced file", str(caught.exception))
        self.assertIn(OLD, str(caught.exception))
        with self.assertRaises(ValueError):
            self.check(repo, only=[NEW, OLD], calls=calls)
        self.assertEqual(calls, [])

    def test_the_old_name_with_keep_dir_is_refused_before_anything(self):
        repo = self.repo()
        keep = self.tmp / "keep"
        keep.mkdir()
        calls = []
        with self.assertRaises(ValueError):
            self.check(repo, only=[OLD], calls=calls, keep_dir=keep)
        self.assertEqual((calls, list(keep.iterdir())), ([], []))

    def test_main_refuses_the_old_name_with_keep_dir_exit_2_and_makes_no_folder(self):
        repo = self.repo()
        keep = self.tmp / "keep_outside"
        keep.mkdir()
        before = tree_state(repo)
        code, out, err, calls = self.run_main("--reproduce", "--only", OLD, "--keep-dir", str(keep), "--repo", str(repo))
        self.assertEqual(code, 2)
        self.assertIn(f"--keep-dir: not a reproduced file: {OLD}", err)
        self.assertEqual((calls, list(keep.iterdir())), ([], []))
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir() if p.is_dir() and p.name.startswith("prefreeze_repro_")), [])
        self.assertEqual(tree_state(repo), before)

    def test_main_with_the_old_name_and_no_keep_dir_takes_the_existing_value_error_path(self):
        repo = self.repo()
        code, out, err, calls = self.run_main("--reproduce", "--only", OLD, "--repo", str(repo))
        self.assertEqual(code, 2)
        self.assertEqual(calls, [])
        self.assertIn(f"cannot check: ValueError: not a reproduced file: {OLD}", err)
        self.assertNotIn("PRE-FREEZE CHECK", out)

    def test_main_accepts_the_new_name_with_keep_dir(self):
        repo = self.repo()
        keep = self.tmp / "keep_new"
        keep.mkdir()
        calls = []

        def starter(repo_, module, args, out, cwd, stdout_path=None, stderr_path=None):
            calls.append(module)
            out.write_text('{"a": 1, "runtime_seconds": 5.5}', encoding="utf-8")
            Path(stdout_path).write_bytes(b"")
            Path(stderr_path).write_bytes(b"")
            return 0, ""

        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), mock.patch.object(PF.run_checks, "__defaults__", (None, None, starter, print, None)):
            code = PF.main(["--reproduce", "--only", NEW, "--keep-dir", str(keep), "--repo", str(repo)])
        self.assertEqual((code, calls), (0, ["audit.v06.dev_runner"]), out.getvalue() + err.getvalue())
        self.assertEqual([p.name for p in keep.iterdir()], [NEW])


class NoOverwriteTests(PinnedCase):
    def listing(self, repo):
        folder = repo / STUDY
        return {p.name: __import__("hashlib").sha256(p.read_bytes()).hexdigest() for p in sorted(folder.iterdir())}

    def test_a_full_check_with_a_fake_starter_leaves_every_file_of_the_study_folder_as_it_was(self):  # condition 3
        repo = self.repo()
        before = self.listing(repo)
        self.assertEqual(self.check(repo), [])
        self.assertEqual(self.listing(repo), before)
        self.assertEqual((repo / STUDY / OLD).read_bytes(), PINNED_TEXT.encode("utf-8"))
        self.assertEqual(base.sha256_file(str(repo / STUDY / OLD)), PINNED_SHA)
        self.assertIn(NEW, before)

    def test_a_kept_reproduction_of_the_new_file_leaves_the_old_file_as_it_was(self):
        repo = self.repo()
        before = self.listing(repo)
        keep = self.tmp / "keep_one"
        keep.mkdir()

        def starter(repo_, module, args, out, cwd, stdout_path=None, stderr_path=None):
            out.write_text('{"a": 1, "runtime_seconds": 9.0}', encoding="utf-8")
            Path(stdout_path).write_bytes(b"")
            Path(stderr_path).write_bytes(b"")
            return 0, ""

        self.assertEqual(PF.check_reproduce(repo, [NEW], self.tmp, starter, keep_dir=keep), [])
        self.assertEqual(self.listing(repo), before)
        self.assertEqual([p.name for p in keep.iterdir()], [NEW])
        self.assertEqual((repo / STUDY / OLD).read_bytes(), PINNED_TEXT.encode("utf-8"))

    def test_the_real_repository_is_only_read(self):
        before = real_state()
        PF.classification_problems(ROOT)
        self.assertEqual(real_state(), before)


if __name__ == "__main__":
    unittest.main()
