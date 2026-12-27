"""Task test 5: an interrupted run goes on, and the records are the same bytes however they were made.

The workers in processes of their own work on rehearsal folders (N1 pairs, the fast ways beyond pair 1); the study path
is interrupted in process. At most this process and one worker run at a time."""

from __future__ import annotations

import time
import unittest
from unittest import mock

from araclar import kosu
from evaluation import study
from tests import test_ev5_common as common

RANGE = "2:7"
NAMES = [study.record_name(i) for i in range(2, 7)]


def part(out, deney: str) -> tuple:
    return common.run("parca", "--cikti", out, "--cift", deney)


class Resume(common.Guarded):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.whole = common.rehearsal_folder(cls.base, "whole")
        code, printed = part(cls.whole, RANGE)
        assert code == kosu.OK, printed
        cls.expected = common.records(cls.whole)

    def test_the_reference(self):
        self.assertEqual(sorted(self.expected), NAMES)

    def test_a_killed_worker(self):
        out = common.rehearsal_folder(self.folder())
        worker = common.child("parca", "--cikti", out, "--cift", RANGE)
        self.addCleanup(worker.communicate)
        deadline = time.monotonic() + 120
        while not (out / study.RECORDS / NAMES[0]).exists() and time.monotonic() < deadline:
            self.assertIsNone(worker.poll(), "the worker ended")
            time.sleep(0.01)
        worker.kill()
        worker.communicate()
        left = common.records(out)
        self.assertTrue(left and len(left) < len(NAMES), len(left))
        code, printed = part(out, RANGE)
        self.assertEqual(code, kosu.OK, printed)
        self.assertEqual(common.records(out), self.expected)
        self.assertFalse((out / study.STOP).exists())

    def test_a_half_written_file(self):
        out = common.rehearsal_folder(self.folder())
        whole = self.expected[NAMES[1]]
        (out / study.RECORDS / NAMES[1]).write_bytes(whole[:len(whole) // 2])
        (out / study.RECORDS / f"{NAMES[2]}.4242{study.TEMPORARY_SUFFIX}").write_bytes(whole[:100])
        code, printed = part(out, RANGE)
        self.assertEqual(code, kosu.OK, printed)
        self.assertEqual(common.records(out), self.expected)

    def test_a_record_that_is_there_is_not_computed_again(self):
        out = common.rehearsal_folder(self.folder())
        for name in NAMES:
            (out / study.RECORDS / name).write_bytes(self.expected[name])
        with mock.patch.object(study, "compute_pair", common.never):
            code, printed = part(out, RANGE)
        self.assertEqual(code, kosu.OK, printed)

    def two_workers(self, first: str, second: str):
        out = common.rehearsal_folder(self.folder())
        worker = common.child("parca", "--cikti", out, "--cift", first)
        code, printed = part(out, second)
        _, errors = worker.communicate(timeout=300)
        self.assertEqual((code, worker.returncode), (kosu.OK, kosu.OK), printed + errors)
        self.assertEqual(common.records(out), self.expected)
        self.assertFalse((out / study.STOP).exists())
        self.assertEqual([p.name for p in (out / study.RECORDS).glob(f"*{study.TEMPORARY_SUFFIX}")], [])

    def test_two_workers_on_disjoint_ranges(self):
        self.two_workers("2:4", "4:7")

    def test_two_workers_on_overlapping_ranges(self):
        self.two_workers(RANGE, RANGE)

    def test_an_early_merge_in_each_command(self):
        """`birlestir`, `prova` and `yinele` with a record missing: refused, nothing written; completed, the same bytes
        as without the interruption. A schedule of three pairs, the clock held still."""
        results = (kosu.RESULT_JSON, kosu.REPORT, kosu.LISTING, study.STOP)
        original = kosu.parca

        def one_short(out, first, last):
            return original(out, first, last - 1)

        def check_refused(out, *command):
            code, printed = common.run(*command)
            self.assertEqual(code, kosu.REFUSED, printed)
            self.assertIn("refused: 1 pair records are missing, the first is 2\n", printed)
            self.assertEqual([name for name in results if (out / name).exists()], [])

        def files(out):
            return {p.relative_to(out).as_posix(): p.read_bytes() for p in common.all_files(out)}

        with mock.patch.object(study, "N", 3), mock.patch.object(study, "REHEARSAL_BOTH_PAIRS", 0), \
                mock.patch.object(study, "clock", lambda: 0.0):
            folder = self.folder()
            whole = folder / "whole"
            code, printed = common.run("prova", "--cikti", whole)
            self.assertEqual(code, kosu.OK, printed)

            out = common.rehearsal_folder(folder, "by-parts")
            code, printed = part(out, "0:2")
            self.assertEqual(code, kosu.OK, printed)
            check_refused(out, "birlestir", "--cikti", out)
            code, printed = part(out, "0:3")
            self.assertEqual(code, kosu.OK, printed)
            code, printed = common.run("birlestir", "--cikti", out)
            self.assertEqual(code, kosu.OK, printed)
            self.assertEqual(files(out), files(whole))

            out = folder / "short-prova"
            with mock.patch.object(kosu, "parca", one_short):
                check_refused(out, "prova", "--cikti", out)
            code, printed = part(out, "0:3")
            self.assertEqual(code, kosu.OK, printed)
            code, printed = common.run("birlestir", "--cikti", out)
            self.assertEqual(code, kosu.OK, printed)
            self.assertEqual(files(out), files(whole))

            new = folder / "again"
            with mock.patch.object(kosu, "parca", one_short):
                check_refused(new, "yinele", "--cikti", whole, "--yeni", new)
            code, printed = common.run("yinele", "--cikti", whole, "--yeni", new)
            self.assertEqual(code, kosu.OK, printed)
            self.assertEqual(files(new), files(whole))

    def test_an_interrupted_study_path(self):
        whole = common.prepared(self.folder())
        with common.hand_made(whole):
            code, printed = common.run("parca", "--cikti", whole, "--cift", "0:3")
        self.assertEqual(code, kosu.OK, printed)
        out = common.prepared(self.folder())
        original = study.compute_pair

        def interrupted(index, seed, **kwargs):
            if index == 1:
                raise KeyboardInterrupt
            return original(index, seed, **kwargs)

        with common.hand_made(out), mock.patch.object(study, "compute_pair", interrupted):
            code, printed = part(out, "0:3")
        self.assertEqual((code, printed), (kosu.ERROR, "1/3\ninterrupted\n"))
        self.assertEqual(list(common.records(out)), [study.record_name(0)])
        self.assertFalse((out / study.STOP).exists())
        with common.hand_made(out) as used:
            code, printed = part(out, "0:3")
        self.assertEqual(code, kosu.OK, printed)
        self.assertEqual(len(used.generated), 2)
        # the two folders were prepared from manifests of different paths: the run identifiers differ, nothing else
        def without_run(found):
            return {name: data.replace(kosu.Run(folder).header["kosu"].encode(), b"RUN")
                    for folder, records in found for name, data in records.items()}

        self.assertEqual(without_run([(out, common.records(out))]), without_run([(whole, common.records(whole))]))


if __name__ == "__main__":
    unittest.main()
