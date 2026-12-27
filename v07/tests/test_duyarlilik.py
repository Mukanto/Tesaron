"""Tests of `araclar/duyarlilik.py`, the sensitivity table with artificial degrees.

No degree is learned anywhere: the pairs are evaluated with r and its reassignments only. Generated worlds lie in the
namespace `diagnostic` under the prefix `duyarlilik-test/`; no world of the run's prefix is built. The classes are
independent of each other and can be run one at a time; `ExpectedShare` takes most of the time and uses one child process.
"""

from __future__ import annotations

import contextlib
import hashlib
import inspect
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
from unittest import mock

from araclar import duyarlilik as d
from worldgen import spec1, spec2
from worldgen import streams as streams_module

from evaluation import arms, degrees as estimator, gate, learn_process, verdict
from evaluation import pair as P
from tests import test_ev2_common as example

ROOT = Path(__file__).resolve().parent.parent
TRIAL = d.TRIAL_ROOT
N = 3
SHARE_PAIRS = 3000
PROGRESS = re.compile(r"\d+: (\d+ eligible, \d+ dropped, [\d.]+ s|there already)")


def environment() -> dict:
    return {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}


def given(g: F, delta: F, g_r: F, delta_r: F) -> P.Given:
    """An invented pair: the values of the reassigned vector (g, delta) and of r (g_r, delta_r)."""
    return P.Given(True, {}, g, F(0), {"Delta": delta}, C2=g - g_r / 2, C4=delta - delta_r / 2)


@lru_cache(maxsize=None)
def invented() -> tuple:
    """1,000 (u, Given) and, beside them, the values they were made from: (u, g, delta, g_r, delta_r)."""
    rows = []
    for i in range(1000):
        rows.append(((i * 7919) % 10_000, F(i % 11 - 5, 10), F(i % 13 - 6, 20), F(1, 5) + F(i % 7, 100),
                     F(1, 10) + F(i % 5, 100)))
    return tuple((u, given(g, delta, g_r, delta_r)) for u, g, delta, g_r, delta_r in rows), tuple(rows)


ORDERS = (tuple(range(8)), tuple(range(7, -1, -1)), (1, 2, 3, 4, 5, 6, 7, 0), (3, 0, 7, 5, 1, 6, 2, 4))


@lru_cache(maxsize=None)
def direct_and_reassigned() -> tuple:
    """(Given of r, Given of r reassigned) on the hand-made pair and on a few generated ones."""
    made = [(example.example_pair(), order) for order in ORDERS]
    for seed in range(6):
        made.append((gate.make_pair("normal", seed, namespace=d.NAMESPACE, root=TRIAL), d.draw(seed, root=TRIAL)[1]))
    out = []
    for one, order in made:
        reference = d.reference_vector(one)
        values = P.evaluate_given_many(one, {"r": reference, "p": arms.reassigned(reference, order)})
        out.append((values["r"], values["p"]))
    return tuple(out)


# ------------------------------------------------------------------------------------------------ test 1: by hand
class Mixing(unittest.TestCase):
    def test_the_mixing_rule_by_hand(self):
        one = given(g=F(-1, 4), delta=F(1, 8), g_r=F(1, 2), delta_r=F(1, 5))
        as_r, as_reassigned = (F(1, 4), F(1, 10)), (F(-1, 2), F(1, 40))
        for u, share, expected in ((0, 4000, as_r), (3999, 4000, as_r), (4000, 4000, as_reassigned),
                                   (4999, 4000, as_reassigned), (4999, 5000, as_r), (7000, 7000, as_reassigned),
                                   (7000, 8000, as_r), (9999, 8000, as_reassigned), (9999, 10_000, as_r)):
            with self.subTest(u=u, share=share):
                self.assertEqual(d.mixed_values(u, share, one), expected)
        self.assertEqual(d.GRID, (4000, 5000, 5500, 6000, 6500, 7000, 8000, 10000))
        self.assertEqual((d.SCALE, d.N, d.EXPERIMENTS), (10_000, 1000, 500))

    def test_the_two_identities_against_a_direct_evaluation(self):
        for number, (of_r, of_p) in enumerate(direct_and_reassigned()):
            with self.subTest(pair=number):
                self.assertTrue(of_r.eligible and of_p.eligible)
                self.assertEqual(d.reference_of(of_p), (of_r.G, of_r.delta["Delta"]))
                self.assertEqual(d.mixed_values(0, 10_000, of_p), (of_r.C2, of_r.C4))
                self.assertEqual(d.mixed_values(0, 0, of_p), (of_p.C2, of_p.C4))
        self.assertTrue(any(of_p.G != of_r.G for of_r, of_p in direct_and_reassigned()))

    def test_the_decisions_against_the_test_of_the_chain(self):
        observations, rows = invented()
        record = d.record_values(0, range(1000), observations)
        self.assertEqual((record["eligible"], record["dropped"], record["seeds"]), (1000, 0, [0, 999]))
        seen = set()
        for share in d.GRID:
            c2 = [(g_r if u < share else g) - g_r / 2 for u, g, _, g_r, _ in rows]
            c4 = [(delta_r if u < share else delta) - delta_r / 2 for u, _, delta, _, delta_r in rows]
            two, four = (verdict.test(v, 0.04).passed for v in (c2, c4))
            found = record["shares"][str(share)]
            with self.subTest(share=share):
                self.assertEqual(found["passes"], {"C2": two, "C4": four, "main": two and four})
                self.assertEqual(found["C2"], [str(sum(c2)), str(sum(v * v for v in c2))])
                self.assertEqual(found["C4"], [str(sum(c4)), str(sum(v * v for v in c4))])
            seen |= {two, four}
        self.assertEqual(seen, {True, False})  # the set tells the two decisions apart
        for name, column in (("G_r", 3), ("Delta_r", 4)):
            values = [row[column] for row in rows]
            self.assertEqual(record["reference"][name], [str(sum(values)), str(sum(v * v for v in values))])

    def test_an_ineligible_pair_is_dropped(self):
        hand = example.ineligible_pair()
        reference = d.reference_vector(hand)
        out = P.evaluate_given_many(hand, {"p": arms.reassigned(reference, ORDERS[1])})["p"]
        self.assertFalse(out.eligible)
        observations = list(invented()[0])
        without = d.record_values(0, range(995), observations[:995])
        with_five = d.record_values(0, range(1000), observations[:995] + [(0, out)] * 5)
        self.assertEqual((with_five["eligible"], with_five["dropped"]), (995, 5))
        self.assertEqual((with_five["shares"], with_five["reference"]), (without["shares"], without["reference"]))

    def test_too_few_eligible_pairs_give_no_verdict(self):
        record = d.record_values(0, range(20), invented()[0][:20])
        for share in d.GRID:
            self.assertEqual(record["shares"][str(share)]["passes"], {"C2": None, "C4": None, "main": None})


# ------------------------------------------------------------------------------------------------ the two streams
def by_hashlib(seed: int, name: str):
    """A UniformBelow of its own over the SHAKE256 bytes of a stream."""
    data = b"\0".join((b"TESARON-V07-DUYARLILIK", seed.to_bytes(16, "big"), b"diagnostic", name.encode("ascii")))
    words = hashlib.shake_256(data).digest(8 * 64)
    position = 0

    def below(n: int) -> int:
        nonlocal position
        while True:
            word = int.from_bytes(words[position:position + 8], "big")
            position += 8
            if word < (2 ** 64 // n) * n:
                return word % n

    return below


class Draws(unittest.TestCase):
    def test_the_draw_is_the_one_of_the_two_streams(self):
        for seed in (0, 1, 2, 999, 1000, 499_999):
            order = list(range(8))
            below = by_hashlib(seed, "duyarlilik/mix/order")
            for i in range(7, 0, -1):
                j = below(i + 1)
                order[i], order[j] = order[j], order[i]
            expected = by_hashlib(seed, "duyarlilik/mix/u")(10_000), tuple(order)
            self.assertEqual(d.draw(seed, root="duyarlilik/"), expected)
        self.assertNotIn(d.LABEL, (gate.EVAL_LABEL, spec1.VERSION, spec2.VERSION))

    def test_every_pair_has_its_own_order_and_u(self):
        count = 4000
        made = [d.draw(seed, root=TRIAL) for seed in range(count)]
        self.assertGreater(len({order for _, order in made}), 3600)  # about 3,800 of 40,320 are expected
        for position in range(8):
            for source in range(8):
                found = sum(order[position] == source for _, order in made)
                self.assertLess(abs(found - count / 8), 5 * math.sqrt(count * 7 / 64), (position, source))
        for share in d.GRID[:-1]:
            p = share / d.SCALE
            found = sum(u < share for u, _ in made)
            self.assertLess(abs(found - count * p), 5 * math.sqrt(count * p * (1 - p)), share)
        self.assertTrue(all(0 <= u < d.SCALE for u, _ in made))


# ------------------------------------------------------------------------------------------------ test 2
def plain_observations(first: int, last: int) -> list:
    """[u, G, Delta, C2, C4] of the trial pairs first .. last - 1, as text."""
    out = []
    for seed in range(first, last):
        u, one = d.pair_observation(seed, root=TRIAL)
        assert one.eligible
        out.append([u, str(one.G), str(one.delta["Delta"]), str(one.C2), str(one.C4)])
    return out


class ExpectedShare(unittest.TestCase):
    def test_the_expected_share(self):
        half = SHARE_PAIRS // 2
        code = ("import json; from tests import test_duyarlilik as t; "
                f"print(json.dumps(t.plain_observations({half}, {SHARE_PAIRS})))")
        child = subprocess.Popen([sys.executable, "-B", "-c", code], cwd=ROOT, env=environment(),
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            rows = plain_observations(0, half)
            out, err = child.communicate(timeout=900)
        finally:
            if child.poll() is None:
                child.kill()
                child.communicate()
        self.assertEqual(child.returncode, 0, err)
        rows += json.loads(out)
        observations = [(u, P.Given(True, {}, F(g), F(0), {"Delta": F(delta)}, C2=F(c2), C4=F(c4)))
                        for u, g, delta, c2, c4 in rows]
        self.assertEqual(len(observations), SHARE_PAIRS)
        references = [d.reference_of(one) for _, one in observations]
        for share in d.GRID:
            x = F(share, d.SCALE)
            values = [d.mixed_values(u, share, one) for u, one in observations]
            for claim in (0, 1):
                # the pair's own reference value is taken off: the mean of what is left must be zero
                rest = [float(v[claim] - (x - F(1, 2)) * r[claim]) for v, r in zip(values, references)]
                mean = math.fsum(rest) / len(rest)
                error = math.sqrt(math.fsum((r - mean) ** 2 for r in rest) / (len(rest) - 1) / len(rest))
                with self.subTest(share=share, claim=("C2", "C4")[claim]):
                    self.assertLessEqual(abs(mean), 4 * error)


# ------------------------------------------------------------------------------------------------ the driver
def run(*argv) -> tuple:
    """(exit code, what was printed)."""
    out = io.StringIO()
    with contextlib.redirect_stderr(out), contextlib.redirect_stdout(out):
        code = d.main([str(a) for a in argv])
    return code, out.getvalue()


def part(out: Path, deney: str, n: int = N) -> tuple:
    return run("parca", "--deney", deney, "--cikti", out, "--deneme", n)


def records(folder: Path) -> dict:
    return {p.name: p.read_bytes() for p in sorted(folder.glob("deney_*.json"))}


def timeless(found: dict) -> dict:
    return {name: {k: v for k, v in json.loads(data).items() if k != "seconds"} for name, data in found.items()}


class Folder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Path(tempfile.mkdtemp(prefix="duyarlilik-"))
        cls.addClassCleanup(shutil.rmtree, cls.base, ignore_errors=True)

    def folder(self) -> Path:
        return Path(tempfile.mkdtemp(dir=self.base))


class Parts(Folder):
    """Trial runs of three experiments of three pairs."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.whole = cls.base / "whole"
        with mock.patch.object(d, "clock", lambda: 0.0):
            code, cls.printed = part(cls.whole, "0:3")
        assert code == 0, cls.printed
        cls.expected = records(cls.whole)

    def merge(self, out: Path, experiments: int = 3) -> tuple:
        with mock.patch.object(d, "EXPERIMENTS", experiments):
            return run("birlestir", "--cikti", out, "--deneme")

    def copy(self) -> Path:
        out = self.folder()
        for name, data in self.expected.items():
            (out / name).write_bytes(data)
        return out

    def test_the_records(self):
        self.assertEqual(list(self.expected), [f"deney_{e:04d}.json" for e in range(3)])
        made = [json.loads(data) for data in self.expected.values()]
        self.assertEqual([r["seeds"] for r in made], [[0, 2], [3, 5], [6, 8]])
        for r in made:
            self.assertEqual(set(r), {"tur", "deneme", "N", "setting", "versions", "code_sha256", "experiment",
                                      "seeds", "eligible", "dropped", "reference", "shares", "seconds"})
            self.assertEqual(r["eligible"] + r["dropped"], N)
            self.assertEqual(sorted(r["shares"], key=int), [str(x) for x in d.GRID])
        self.assertEqual(made[0]["setting"], {"g": 2, "J": 40, "namespace": "diagnostic", "root": "duyarlilik-test/",
                                              "grid": list(d.GRID), "scale": 10_000, "alpha": 0.04})
        self.assertEqual(d.setting(False)["root"], "duyarlilik/")
        hashes = made[0]["code_sha256"]
        self.assertEqual({"araclar/duyarlilik.py", "evaluation/pair.py", "worldgen/spec2.py"} - set(hashes), set())
        self.assertNotIn("araclar/kapi.py", hashes)
        self.assertEqual(hashes["araclar/duyarlilik.py"],
                         hashlib.sha256((ROOT / "araclar" / "duyarlilik.py").read_bytes()).hexdigest())

    def test_parca_prints_progress_only(self):
        lines = self.printed.splitlines()
        self.assertEqual(len(lines), 3)
        again = part(self.whole, "0:3")[1].splitlines()
        self.assertEqual(again, [f"{e}: there already" for e in range(3)])
        for line in lines + again:
            self.assertRegex(line, f"^(?:{PROGRESS.pattern})$")
        self.assertEqual(records(self.whole), self.expected)

    def test_the_same_bytes_twice(self):
        out = self.folder()
        with mock.patch.object(d, "clock", lambda: 0.0):
            self.assertEqual(part(out, "0:3")[0], 0)
        self.assertEqual(records(out), self.expected)

    def test_interrupted_and_resumed_gives_the_same_bytes(self):
        out = self.folder()
        original, calls = d.experiment, []

        def interrupted(number, **kwargs):
            if number == 1:
                raise KeyboardInterrupt
            return original(number, **kwargs)

        def counted(number, **kwargs):
            calls.append(number)
            return original(number, **kwargs)

        with mock.patch.object(d, "clock", lambda: 0.0):
            with mock.patch.object(d, "experiment", interrupted), self.assertRaises(KeyboardInterrupt):
                part(out, "0:3")
            self.assertEqual(list(records(out)), ["deney_0000.json"])
            (out / "deney_0001.json.999.yazim").write_bytes(b"{ half")  # left over by a killed write
            (out / "deney_0002.json").write_bytes(b'{"tur": "kayit", ')  # not a complete record
            with mock.patch.object(d, "experiment", counted):
                self.assertEqual(part(out, "0:3")[0], 0)
        self.assertEqual(calls, [1, 2])
        self.assertEqual(records(out), self.expected)

    def test_a_record_appears_complete_or_not_at_all(self):
        out = self.folder()
        with mock.patch.object(os, "replace", side_effect=OSError("disk")), self.assertRaises(OSError):
            part(out, "1:2")
        self.assertEqual(records(out), {})

    def test_two_workers_on_disjoint_ranges(self):
        out = self.folder()
        other = subprocess.Popen([sys.executable, "-B", str(ROOT / "araclar" / "duyarlilik.py"), "parca", "--deney",
                                  "0:2", "--cikti", str(out), "--deneme", str(N)], cwd=out, env=environment(),
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            self.assertEqual(part(out, "2:3")[0], 0)  # this process is the second worker
            printed, progress = other.communicate(timeout=600)
        finally:
            if other.poll() is None:
                other.kill()
                other.communicate()
        self.assertEqual(other.returncode, 0, progress)
        self.assertEqual(printed, b"")
        for line in progress.decode("utf-8").splitlines():
            self.assertRegex(line, f"^(?:{PROGRESS.pattern})$")
        self.assertEqual(timeless(records(out)), timeless(self.expected))
        for name in ("deney_0000.json", "deney_0001.json", "deney_0002.json"):
            self.assertEqual(re.sub(rb'"seconds": [\d.]+', b"", records(out)[name]),
                             re.sub(rb'"seconds": [\d.]+', b"", self.expected[name]))

    def test_the_trial_table(self):
        out = self.copy()
        code, printed = self.merge(out)
        self.assertEqual(code, 0, printed)
        first = (out / "DUYARLILIK.json").read_bytes(), (out / "DUYARLILIK.md").read_bytes()
        self.assertEqual(self.merge(out)[0], 0)
        self.assertEqual(((out / "DUYARLILIK.json").read_bytes(), (out / "DUYARLILIK.md").read_bytes()), first)
        text = first[1].decode("utf-8")
        self.assertIn("DENEME", text)
        self.assertIn("Hüküm verilemeyen deney (X başına en çok): 3", text)  # three pairs allow no verdict
        self.assertTrue(text.rstrip("\n").endswith(" ".join(d.SENTENCES)))

    def refused(self, outcome: tuple, word: str):
        self.assertEqual(outcome[0], 2, outcome[1])
        self.assertIn(word, outcome[1])

    def test_a_foreign_record_is_refused(self):
        out = self.copy()
        data = json.loads(self.expected["deney_0001.json"])
        data["versions"]["numpy"] = "0"
        (out / "deney_0001.json").write_bytes(d._bytes(data))
        self.refused(part(out, "1:2"), "versions")
        self.refused(self.merge(out), "versions")
        self.refused(part(self.copy(), "1:2", n=4), "N")
        out = self.copy()
        (out / "deney_0000 (1).json").write_bytes(self.expected["deney_0000.json"])
        self.refused(self.merge(out), "doubled or foreign")
        out = self.copy()
        (out / "notes.json").write_text("[1]", encoding="utf-8")
        self.refused(self.merge(out), "not a record")
        out = self.copy()
        (out / "deney_0002.json").write_bytes(b"{")
        self.refused(self.merge(out), "unreadable")
        self.refused(self.merge(self.copy(), experiments=2), "foreign experiment")
        self.refused(run("birlestir", "--cikti", self.copy()), "trial")
        self.assertFalse((out / "DUYARLILIK.json").exists() or (out / "DUYARLILIK.md").exists())

    def test_changed_code_is_refused(self):
        changed = {**d.code_hashes(), "evaluation/pair.py": "0" * 64}
        out = self.copy()
        with mock.patch.object(d, "code_hashes", lambda: changed):
            self.refused(part(out, "0:1"), "code_sha256")
            self.refused(self.merge(out), "code_sha256")
        self.assertEqual(records(out), self.expected)
        self.assertFalse((out / "DUYARLILIK.json").exists())

    def test_a_missing_experiment_is_refused(self):
        out = self.copy()
        self.refused(self.merge(out, experiments=4), "missing experiments: 1, the first is 3")
        (out / "deney_0001.json").unlink()
        self.refused(self.merge(out), "missing")
        self.refused(run("birlestir", "--cikti", out, "--deneme"), "missing experiments: 498")  # all 500 are needed
        self.refused(self.merge(self.folder()), "no record")

    def test_the_ranges(self):
        out = self.folder()
        for deney in ("0:501", "500:501", "5:5", "3:2"):
            with self.subTest(deney=deney):
                self.assertEqual(part(out, deney)[0], 2)
        for deney in ("3", "-1:2"):
            with self.subTest(deney=deney), self.assertRaises(SystemExit) as stop:
                part(out, deney)
            self.assertEqual(stop.exception.code, 2)
        self.assertEqual(records(out), {})

    def test_a_stop_gives_3_and_no_record(self):
        def differ(*_args, **_kwargs):
            raise P.WaysDiffer("the scores")

        out = self.folder()
        with mock.patch.object(d, "experiment", differ):
            code, printed = part(out, "0:1")
        self.assertEqual(code, 3)
        self.assertIn("the scores", printed)
        self.assertEqual(records(out), {})


class Table(Folder):
    """Records written by hand in the form of the real run; the number of experiments is patched to four."""

    def test_the_numbers_of_the_table(self):
        out = self.folder()
        head = d.header(False, 1000)
        for e in range(4):
            shares = {}
            for x in d.GRID:
                two, four = e < 3, e < 1
                shares[str(x)] = {"passes": {"C2": two, "C4": four, "main": two and four},
                                  # per experiment: 500 pairs at 0.3 and 500 at 0.1 (C2), all at -0.01 (C4)
                                  "C2": ["200", "50"], "C4": ["-10", "1/10"]}
            record = {**head, "experiment": e, "seeds": [1000 * e, 1000 * e + 999], "eligible": 1000, "dropped": 0,
                      "reference": {"G_r": ["500", "250"], "Delta_r": ["100", "10"]}, "shares": shares, "seconds": 1.0}
            (out / d.record_name(e)).write_bytes(d._bytes(record))
        with mock.patch.object(d, "EXPERIMENTS", 4):
            self.assertEqual(run("birlestir", "--cikti", out)[0], 0)
        result = json.loads((out / "DUYARLILIK.json").read_bytes())
        self.assertEqual((result["pairs"], result["dropped"], result["experiments"]), (4000, 0, 4))
        self.assertEqual((result["reference"]["G_r"]["mean"], result["reference"]["Delta_r"]["mean"]), (0.5, 0.1))
        row = result["shares"]["6000"]
        self.assertEqual([(row[c]["passes"], row[c]["percent"]) for c in ("C2", "C4", "main")],
                         [(3, 75.0), (1, 25.0), (1, 25.0)])
        low, high = row["C2"]["wilson95"]
        self.assertAlmostEqual(low, 0.30064, places=5)  # Wilson 95% of 3 in 4
        self.assertAlmostEqual(high, 0.95441, places=5)
        self.assertAlmostEqual(row["values"]["C2"]["mean_over_reference"], 0.4)  # 0.2 / 0.5
        self.assertAlmostEqual(row["values"]["C4"]["mean_over_reference"], -0.1)  # -0.01 / 0.1
        self.assertAlmostEqual(row["values"]["C2"]["sd_over_reference"], 0.1 * math.sqrt(4000 / 3999) / 0.5)
        self.assertEqual(row["values"]["C4"]["sd_over_reference"], 0.0)
        text = (out / "DUYARLILIK.md").read_text(encoding="utf-8")
        self.assertIn("# Duyarlılık tablosu (yapay dereceler)", text)
        self.assertIn("Çift sayısı: 4000; atılan çift: 0.", text)
        self.assertIn("G = 0,5000, Δ = 0,1000", text)
        self.assertIn("| 0,60 | 3 · %75,0 [30,1; 95,4] | 1 · %25,0 [4,6; 69,9] | 1 · %25,0 [4,6; 69,9] | 0,4000 "
                      "| -0,1000 | 0,2000 | 0,0000 |", text)
        self.assertEqual(sum(line.startswith(("| 0,", "| 1,00")) for line in text.splitlines()), len(d.GRID))
        self.assertNotIn("Hüküm", text)
        self.assertNotIn("DENEME", text)


# ------------------------------------------------------------------------------------------------ test 5: isolation
def not_called(*_args, **_kwargs):
    raise AssertionError("a learner was called")


def learner_patches() -> list:
    """Everything that learns or evaluates learned degrees. `system_number` only converts a given degree to binary64."""
    found = [(estimator, name) for name, value in vars(estimator).items()
             if inspect.isfunction(value) and name != "system_number"]
    found += [(learn_process, name) for name, value in vars(learn_process).items() if inspect.isfunction(value)]
    found += [(arms, name) for name in ("learn", "equal", "_fast_way", "_count")]
    found += [(P, name) for name in ("evaluate", "_values", "_only_k")]
    return [mock.patch.object(module, name, not_called) for module, name in found]


class Isolation(Folder):
    def test_no_learner_no_other_namespace(self):
        patches, asked = learner_patches(), []
        original = streams_module.stream_input

        def logged(label, seed, namespace, stream_name):
            asked.append((label, namespace, stream_name))
            return original(label, seed, namespace, stream_name)

        with contextlib.ExitStack() as stack:
            for patch in patches:
                stack.enter_context(patch)
            stack.enter_context(mock.patch.object(streams_module, "stream_input", logged))
            with self.assertRaises(AssertionError):
                arms.learn(None, "rules", "fast")  # the patches are in place
            code, printed = part(self.folder(), "0:2", 4)
        self.assertEqual(code, 0, printed)
        self.assertGreater(len(patches), 15)
        self.assertEqual({namespace for _, namespace, _ in asked}, {"diagnostic"})
        self.assertTrue(all(name == "" or name.startswith(TRIAL) for _, _, name in asked))
        self.assertEqual({name for label, _, name in asked if label == d.LABEL and name},
                         {TRIAL + "mix/u", TRIAL + "mix/order"})


# ------------------------------------------------------------------------------------------------ test 6: broken variants
def shares_exchanged(u, share):
    return u < d.SCALE - share


def one_order_for_all(original):
    def draw(seed, *, root):
        return original(seed, root=root)[0], original(0, root=root)[1]

    return draw


def reference_from_the_reassigned(one):
    return one.G, one.delta["Delta"]


def ineligible_as_zero(observations):
    zero = P.Given(True, {}, F(0), F(0), {"Delta": F(0)}, C2=F(0), C4=F(0))
    return [(u, one if one.eligible else zero) for u, one in observations]


class Broken(unittest.TestCase):
    """Each broken variant makes the named test fail (a failed assertion, not an error)."""

    def caught(self, attribute: str, broken, case: type, name: str):
        with mock.patch.object(d, attribute, broken):
            result = unittest.TestResult()
            case(name).run(result)
        self.assertEqual(result.errors, [])
        self.assertTrue(result.failures, name)

    def test_x_and_one_minus_x_exchanged(self):
        self.caught("counts_as_r", shares_exchanged, Mixing, "test_the_mixing_rule_by_hand")

    def test_the_same_order_for_all_pairs(self):
        self.caught("draw", one_order_for_all(d.draw), Draws, "test_every_pair_has_its_own_order_and_u")

    def test_the_reference_taken_from_the_reassigned_vector(self):
        self.caught("reference_of", reference_from_the_reassigned, Mixing,
                    "test_the_two_identities_against_a_direct_evaluation")

    def test_an_ineligible_pair_counted_as_zero(self):
        self.caught("eligible_observations", ineligible_as_zero, Mixing, "test_an_ineligible_pair_is_dropped")


if __name__ == "__main__":
    unittest.main()
