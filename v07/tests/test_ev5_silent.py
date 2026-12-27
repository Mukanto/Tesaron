"""Task test 7: the console and the logs get progress counts, paths and hashes, and nothing else, also when an error is
raised inside a pair."""

from __future__ import annotations

import logging
import re
import unittest
import warnings
from unittest import mock

from araclar import kosu
from evaluation import pair as pairs, study
from tests import test_ev5_common as common
from tests import test_ev5_stops as stops

HASHED = re.compile(r"[^\n]*(PLAN|MANIFEST)\.json [0-9a-f]{64}")


class Silent(common.Guarded):
    def setUp(self):
        super().setUp()
        self.logged = []
        handler = logging.Handler()
        handler.emit = self.logged.append
        logging.getLogger().addHandler(handler)
        self.addCleanup(logging.getLogger().removeHandler, handler)

    def check(self, printed: str, *stopped):
        """Every line is a progress count, a path with a hash, or the path of the stop."""
        allowed = {f"stopped: {out / study.STOP}" for out in stopped}
        for line in printed.splitlines():
            self.assertTrue(common.PROGRESS.fullmatch(line) or HASHED.fullmatch(line) or line in allowed, repr(line))
        for secret in (*common.secrets(), stops.MARKER):
            self.assertNotIn(secret, printed)
        self.assertEqual(self.logged, [])

    def test_a_run(self):
        folder = self.folder()
        out = folder / "study"
        with warnings.catch_warnings(record=True) as warned:
            warnings.simplefilter("always")
            code, printed = common.run("hazirla", "--manifest", common.write_manifest(folder), "--salt",
                                       common.write_salt(folder), "--cikti", out)
            self.assertEqual(code, kosu.OK, printed)
            self.check(printed)
            with common.hand_made(out):
                code, printed = common.run("parca", "--cikti", out, "--cift", "0:3")
        self.assertEqual(code, kosu.OK, printed)
        self.check(printed)
        self.assertEqual(warned, [])

    def test_birlestir_prints_the_path_and_the_hash_alone(self):
        out = common.write_records(common.rehearsal_folder(self.folder()))
        code, printed = common.run("birlestir", "--cikti", out)
        self.assertEqual(code, kosu.OK, printed)
        self.assertEqual(printed, f"{(out / kosu.LISTING).resolve()} {kosu._sha256(out / kosu.LISTING)}\n")

    def test_an_error_inside_a_pair(self):
        for name, patch, *_ in stops.CASES:
            with self.subTest(case=name):
                out = common.prepared(self.folder())
                with common.hand_made(out, ineligible=()), patch():
                    code, printed = common.run("parca", "--cikti", out, "--cift", "0:2")
                self.assertEqual(code, kosu.STOPPED, printed)
                self.check(printed, out)
                self.assertNotIn(stops.MARKER, (out / study.STOP).read_text(encoding="utf-8"))

    def test_an_error_of_every_step(self):
        steps = (("generation", "_generate"), ("admission", "_admit"), ("tables", "_first_tables"),
                 ("learning", "_learn_in_main"), ("opening", "_content"))
        for step, function in steps:
            with self.subTest(step=step):
                out = common.prepared(self.folder())
                with common.hand_made(out, ineligible=()), \
                        mock.patch.object(study, function, stops.raising(ValueError(stops.MARKER))):
                    code, printed = common.run("parca", "--cikti", out, "--cift", "0:2")
                self.assertEqual(code, kosu.STOPPED, printed)
                self.check(printed, out)
                self.assertEqual((common.stop_of(out)["step"], common.stop_of(out)["detail"]), (step, None))

    def test_an_error_outside_a_pair_tells_its_type_alone(self):
        out = common.write_records(common.rehearsal_folder(self.folder()))
        with mock.patch.object(kosu, "outputs", stops.raising(ValueError(stops.MARKER))):
            code, printed = common.run("birlestir", "--cikti", out)
        self.assertEqual((code, printed), (kosu.ERROR, "error: ValueError\n"))
        self.assertFalse((out / study.STOP).exists())

    def test_the_evaluation_withholds_the_message(self):
        out = common.prepared(self.folder())
        with common.hand_made(out, ineligible=()), \
                mock.patch.object(pairs, "_values", stops.raising(KeyError(stops.MARKER))):
            code, printed = common.run("parca", "--cikti", out, "--cift", "0:1")
        self.assertEqual(code, kosu.STOPPED, printed)
        self.check(printed, out)
        self.assertEqual(common.stop_of(out)["detail"], None)


if __name__ == "__main__":
    unittest.main()
