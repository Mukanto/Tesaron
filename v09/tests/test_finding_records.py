"""`finding` against the records of the selection run (those of `tests\\data\\kayit`): the pairs are generated
again under v09-select/ and compared (`reproduce_selection`). Everything has to be exact but M, which depends on the
last digit of the class fit and so on the processor. The usual suite takes ten records with the fast ways; with
TESARON_SLOW=1 twelve records are taken with both ways."""

from __future__ import annotations

import contextlib
import copy
import io
import json
import tempfile
import unittest
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from finding_common import slow

import reproduce_selection as reproduce

from finding import values

USUAL = tuple(range(0, 1000, 100))  # ten records
SLOW_RECORDS = tuple(range(7, 1000, 85))  # twelve records


@lru_cache(maxsize=None)
def result(index: int, ways: str):
    return values.evaluate(reproduce.regenerate(index), ways=ways, direct_mean=False)


def agreeing(record: dict, got) -> dict:
    """The record with the M computed here, so that it agrees on every processor."""
    out = copy.deepcopy(record)
    for name in ("on", "off"):
        for arm, wanted in out[name]["values"].items():
            wanted["M"] = str(getattr(got, name).arms[arm].M)
    return out


def moved(value: str) -> str:
    return str(Fraction(value) + Fraction(1, 10 ** 9))


class Records(unittest.TestCase):
    def check(self, indices, ways: str) -> None:
        for index in indices:
            compared, differences, _ = reproduce.compare(reproduce.read(index), result(index, ways), ways)
            self.assertEqual(differences, 0, f"pair {index}, {ways}")
            # 2 versions: eligibility, 8 accuracies, 12 x 8 degrees, 12 x 5 values, 4 pairs, below_low; with both ways
            # also the steps and step limits of 10 estimators
            each = 1 + 8 + 96 + 60 + 1 + 4 * 7 + 1 + (20 if ways == "both" else 0)
            self.assertEqual(compared, 2 * each, f"pair {index}")

    def test_records_fast(self):
        self.check(USUAL, "fast")

    @slow
    def test_twelve_records_with_both_ways(self):
        self.assertGreaterEqual(len(SLOW_RECORDS), 10)
        self.check(SLOW_RECORDS, "both")

    def test_a_changed_record_is_counted(self):
        record = reproduce.read(USUAL[0])
        got = result(USUAL[0], "fast")
        changed = copy.deepcopy(record)
        degree = changed["on"]["degrees"]["s16f"]["s3"]
        changed["on"]["degrees"]["s16f"]["s3"] = str(Fraction(degree) + Fraction(1, 10 ** 9))
        changed["off"]["accuracies"]["s0"] = "1/7"
        changed["on"]["pairs"][0]["h"] += 1
        changed["off"]["pairs"][0]["weight"]["s17"] += 1e-7
        self.assertEqual(reproduce.compare(changed, got, "fast")[1], 4)

    def test_only_m_may_differ(self):
        got = result(USUAL[0], "fast")
        record = agreeing(reproduce.read(USUAL[0]), got)
        compared, differences, of_m = reproduce.compare(record, got, "fast")
        self.assertEqual((differences, of_m), (0, 0))
        changed = copy.deepcopy(record)
        changed["on"]["values"]["s16f"]["M"] = moved(changed["on"]["values"]["s16f"]["M"])
        self.assertEqual(reproduce.compare(changed, got, "fast"), (compared, 0, 1))
        for what, place, key in (("G", lambda r: r["on"]["values"]["s16f"], "G"),
                                 ("Delta", lambda r: r["off"]["values"]["rho"], "Delta"),
                                 ("a degree", lambda r: r["on"]["degrees"]["s16f"], "s3"),
                                 ("a weight", lambda r: r["on"]["pairs"][0]["weight"], "s16f")):
            changed = copy.deepcopy(record)
            of = place(changed)
            self.assertIsNotNone(of[key], what)
            of[key] = moved(of[key])
            self.assertEqual(reproduce.compare(changed, got, "fast"), (compared, 1, 0), what)

    def test_the_steps_count_with_both_ways_only(self):
        record = reproduce.read(USUAL[0])
        got = result(USUAL[0], "fast")
        changed = copy.deepcopy(record)
        changed["off"]["steps"]["s15"] += 1
        self.assertEqual(reproduce.compare(changed, got, "fast")[1], 0)
        self.assertEqual(reproduce.compare(changed, got, "both")[1], reproduce.compare(record, got, "both")[1] + 1)

    def test_the_script_prints_the_counts_and_returns_the_code(self):
        record = agreeing(reproduce.read(USUAL[0]), result(USUAL[0], "fast"))
        other_m = copy.deepcopy(record)
        other_m["on"]["values"]["s16f"]["M"] = moved(other_m["on"]["values"]["s16f"]["M"])
        other_below = copy.deepcopy(record)
        other_below["on"]["below_low"]["s16f"] += 1
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            for made, options, code, differences, of_m in ((record, [], 0, 0, 0), (record, ["--strict"], 0, 0, 0),
                                                           (other_m, [], 0, 0, 1), (other_m, ["--strict"], 1, 1, 1),
                                                           (other_below, [], 1, 1, 0)):
                (directory / "pair_0000.json").write_text(json.dumps(made), encoding="utf-8")
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    got = reproduce.main(["0", "1", "--records", str(directory), *options])
                self.assertEqual(got, code)
                self.assertRegex(out.getvalue(),
                                 rf"^compared \d+ values, {differences} differences, M differs {of_m} times\n$")

    def test_a_record_that_is_not_there_is_refused(self):
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors), self.assertRaises(SystemExit) as stopped:
            reproduce.main(["0", "2"])  # the data of the tests holds record 0, not record 1
        self.assertEqual(stopped.exception.code, 2)
        self.assertIn("pair_0001.json", errors.getvalue())
        self.assertIn("--records", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
