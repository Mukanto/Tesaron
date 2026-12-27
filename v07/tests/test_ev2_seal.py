"""Task test 4: the seal. Every way out that was thought of fails to give a value; `open_sealed` needs a permit from a
manifest that matches the code, and a pair of the study namespace.

The opening is tested on the hand-made pair only, made to look like a generated pair by the helper
`like_a_generated_pair`. Manifests are written into temporary folders over a copy of the code.
"""

from __future__ import annotations

import contextlib
import copy
import dataclasses
import gc
import hashlib
import json
import logging
import operator
import pickle
import shutil
import subprocess
import sys
import tempfile
import traceback
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

from evaluation import arms, ranking, scoring, seal
from evaluation import pair as P
from tests import test_ev2_common as common

CODE = Path(seal.__file__).resolve().parent.parent
MARKER = "0.918273645"  # a number put into an error message that must not come out


def secrets() -> list:
    """Written forms of values of the hand-made pair."""
    expected = common.EXPECTED
    out = [expected["C2"], expected["C4"], expected["learned"]["Delta"], expected["learned"]["G"],
           expected["learned"]["M"], "Fraction(", "0.857142", "0.571428", MARKER]
    return out


def sealed_example(namespace: str = "study") -> seal.Sealed:
    return common.fast(common.like_a_generated_pair(common.example_pair(), namespace))


class NothingComesOut(unittest.TestCase):
    def setUp(self):
        self.sealed = sealed_example()

    def check_text(self, text: str):
        for secret in secrets():
            self.assertNotIn(secret, text)

    def refused(self, action, kinds=(TypeError, AttributeError)):
        with self.assertRaises(kinds) as caught:
            action()
        self.check_text(str(caught.exception))
        self.check_text(repr(caught.exception))

    def test_texts(self):
        s = self.sealed
        for text in (repr(s), str(s), format(s), f"{s}", f"{s!r}", f"{s!s}", "%s" % (s,), "%r" % (s,), "{}".format(s),
                     repr([s]), str({s: s})):
            self.assertIn("Sealed(eligible=True)", text)
            self.check_text(text)
        self.refused(lambda: format(s, ">80"))
        self.refused(lambda: bytes(s))
        self.refused(lambda: int(s))
        self.refused(lambda: float(s))
        self.refused(lambda: json.dumps(s))

    def test_pickle_and_copy(self):
        s = self.sealed
        for protocol in range(pickle.HIGHEST_PROTOCOL + 1):
            with self.subTest(protocol=protocol):
                self.refused(lambda: pickle.dumps(s, protocol), (TypeError, pickle.PicklingError))
                self.refused(lambda: object.__reduce_ex__(s, protocol), (TypeError, pickle.PicklingError))
        self.refused(lambda: copy.copy(s))
        self.refused(lambda: copy.deepcopy(s))
        self.refused(lambda: copy.deepcopy([s]))
        # what the object itself holds, asked past the class: the eligibility and nothing else
        self.assertEqual(object.__getstate__(s), (None, {"_eligible": True}))

    def test_attributes(self):
        s = self.sealed
        self.refused(lambda: vars(s))
        self.assertFalse(hasattr(s, "__dict__"))
        forbidden = (P.Result, P.Given, arms.Degrees, Fraction, dict, list, float)
        for name in dir(s):
            with self.subTest(name=name):
                self.assertNotIsInstance(getattr(s, name), forbidden)
        self.assertEqual(sorted(n for n in dir(s) if not n.startswith("__")), ["_eligible", "eligible"])
        for name in ("C2", "C4", "K", "G", "M", "delta", "degrees", "scores", "auc", "accuracies", "counts", "result",
                     "_result", "_values", "__wrapped__"):
            with self.subTest(name=name):
                self.refused(lambda: getattr(s, name), AttributeError)
        self.refused(lambda: setattr(s, "eligible", False))
        self.refused(lambda: setattr(s, "_eligible", False))
        self.refused(lambda: delattr(s, "_eligible"))
        self.assertTrue(s.eligible)

    def test_iteration_and_comparison(self):
        s = self.sealed
        for action in (lambda: iter(s), lambda: len(s), lambda: s[0], lambda: "C2" in s, lambda: s < s,
                       lambda: s >= sealed_example(), lambda: s + 1, lambda: s - s, lambda: tuple(s), lambda: dict(s),
                       lambda: sorted([s, sealed_example()])):
            self.refused(action)
        other = sealed_example()
        self.assertNotEqual(s, other)  # the same contents
        self.assertNotEqual(s, common.fast(common.example_pair()))  # a right guess of the contents
        self.assertNotEqual(s, Fraction(common.EXPECTED["C2"]))
        self.assertEqual(s, s)
        self.assertEqual(hash(s), object.__hash__(s))

    def test_dataclass_helpers(self):
        s = self.sealed
        self.assertFalse(dataclasses.is_dataclass(s))
        for action in (lambda: dataclasses.asdict(s), lambda: dataclasses.astuple(s), lambda: dataclasses.fields(s),
                       lambda: dataclasses.replace(s)):
            self.refused(action)

    def test_no_new_object_of_the_class(self):
        self.refused(seal.Sealed)
        self.refused(seal.Permit)

        class Other(seal.Sealed):
            pass

        self.refused(Other)
        forged = object.__new__(seal.Permit)
        with self.assertRaises(seal.SealError) as caught:
            seal.open_sealed(self.sealed, forged)
        self.check_text(str(caught.exception))

    def test_logging_and_subprocess(self):
        s = self.sealed
        with self.assertLogs("evaluation-part2", level=logging.INFO) as logs:
            logging.getLogger("evaluation-part2").info("%s %r", s, s)
        self.assertEqual(logs.records[0].getMessage(), "Sealed(eligible=True) Sealed(eligible=True)")
        self.check_text("".join(logs.output))
        self.refused(lambda: subprocess.run([sys.executable, "-c", "pass", s]))
        self.refused(lambda: subprocess.run([sys.executable, "-B", "-c", "pass"], input=s))
        self.assertEqual(gc.get_referents(s).count(True), 1)
        self.assertFalse([x for x in gc.get_referents(s) if isinstance(x, (P.Result, dict, Fraction))])


class FailuresOfASealedEvaluation(unittest.TestCase):
    """Errors on a sealed pair carry no message of the inner error, no context and no frames with values."""

    def failed(self, patch, expected):
        pair = common.like_a_generated_pair(common.example_pair(), "study")
        error = None
        with patch:
            try:  # not assertRaises: it takes the traceback away
                P.evaluate(pair, ways="both", direct_mean=True)
            except Exception as raised:
                error = raised
        self.assertIs(type(error), expected)
        self.assertIsNotNone(error.__traceback__.tb_next)
        self.assertIsNone(error.__context__)
        self.assertIsNone(error.__cause__)
        text = "".join(traceback.format_exception(error))
        frame = error.__traceback__.tb_next  # the frames below the test's own
        while frame is not None:
            text += repr(frame.tb_frame.f_locals)
            frame = frame.tb_next
        for secret in secrets():
            self.assertNotIn(secret, str(error))
            self.assertNotIn(secret, text)
        return error

    def test_an_error_with_a_value_in_its_message(self):
        def raising(*_args, **_kwargs):
            raise ValueError(f"Delta is {MARKER}")

        error = self.failed(mock.patch.object(ranking, "delta", raising), seal.SealedFailure)
        self.assertIn("ValueError", str(error))

    def test_the_two_ways_differ(self):
        original = scoring.general

        def shifted(world, degrees):
            return {k: v / 2 for k, v in original(world, degrees).items()}

        error = self.failed(mock.patch.object(scoring, "general", shifted), P.WaysDiffer)
        self.assertEqual(str(error), "the scores")


class Opening(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(dir=self.folder.name))
        for package in seal.PACKAGES:
            shutil.copytree(CODE / package, self.root / package, ignore=shutil.ignore_patterns("__pycache__"))
        (self.root / "frozen.txt").write_text("a listed file outside the packages\n", encoding="utf-8")
        self.files = {p.relative_to(self.root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in sorted(self.root.rglob("*")) if p.is_file()}
        patch = mock.patch.object(seal, "CODE_ROOT", self.root)
        patch.start()
        self.addCleanup(patch.stop)

    def manifest(self, **changes) -> Path:
        content = {"purpose": "TESARON-V07-STUDY", "namespace": "study", "files": self.files, **changes}
        path = self.root / "manifest.json"
        path.write_text(json.dumps(content), encoding="utf-8")
        return path

    def assert_refused(self, **changes):
        with self.assertRaises(seal.SealError):
            seal.verify_permit(self.manifest(**changes))

    def test_a_matching_manifest_opens_a_study_pair(self):
        opened = seal.open_sealed(sealed_example(), seal.verify_permit(self.manifest()))
        expected = common.EXPECTED
        self.assertEqual((opened.C2, opened.C4, opened.K), tuple(Fraction(expected[k]) for k in ("C2", "C4", "K")))

    def test_an_ineligible_study_pair_is_sealed_too(self):
        sealed = common.fast(common.like_a_generated_pair(common.ineligible_pair(), "study"))
        self.assertIs(type(sealed), seal.Sealed)
        self.assertEqual(repr(sealed), "Sealed(eligible=False)")
        opened = seal.open_sealed(sealed, seal.verify_permit(self.manifest()))
        self.assertEqual((opened.eligible, opened.counts["D"], opened.C2), (False, (0, 0), None))

    def test_wrong_purpose(self):
        self.assert_refused(purpose="TESARON-V07-GATE")

    def test_wrong_namespace_of_the_manifest(self):
        self.assert_refused(namespace="diagnostic")

    def test_no_files(self):
        self.assert_refused(files={})

    def test_a_missing_file(self):
        (self.root / "frozen.txt").unlink()
        self.assert_refused()

    def test_a_changed_file(self):
        with open(self.root / "evaluation" / "pair.py", "a", encoding="utf-8") as handle:
            handle.write("\n")
        self.assert_refused()

    def test_an_unlisted_module(self):
        for package in seal.PACKAGES:
            with self.subTest(package=package):
                extra = self.root / package / "extra.py"
                extra.write_text("", encoding="utf-8")
                self.assert_refused()
                extra.unlink()
        files = {name: digest for name, digest in self.files.items() if name != "worldgen/spec2.py"}
        self.assert_refused(files=files)

    def test_a_path_outside_the_code_folder(self):
        outside = Path(self.folder.name) / "outside.txt"
        outside.write_text("x", encoding="utf-8")
        digest = hashlib.sha256(b"x").hexdigest()
        for name in ("../outside.txt", str(outside)):
            with self.subTest(name=name):
                self.assert_refused(files={**self.files, name: digest})

    def test_another_namespace_of_the_pair(self):
        permit = seal.verify_permit(self.manifest())
        unsourced = common.fast(common.like_a_generated_pair(common.example_pair(), None))
        for name, sealed in (("diagnostic", sealed_example("diagnostic")), ("gate", sealed_example("gate")),
                             ("none", unsourced), ("generated diagnostic", common.fast(common.normal_pair(1)))):
            with self.subTest(pair=name):
                with self.assertRaises(seal.SealError):
                    seal.open_sealed(sealed, permit)

    def test_only_a_permit_and_only_a_sealed_result(self):
        permit = seal.verify_permit(self.manifest())
        for wrong in (None, True, "permit", self.manifest()):
            with self.subTest(permit=type(wrong).__name__):
                with self.assertRaises(seal.SealError):
                    seal.open_sealed(sealed_example(), wrong)
        with self.assertRaises(TypeError):
            seal.open_sealed(common.example_pair(), permit)


if __name__ == "__main__":
    unittest.main()
