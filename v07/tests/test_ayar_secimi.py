"""araclar/ayar_secimi.py, the driver of the calibration run (S2 sections 5.3 to 5.5).

No world of the namespace `calibration` is generated: its constructor is replaced in every test.
"""

from __future__ import annotations

import contextlib
import io
import json
import math
import shutil
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

from araclar import ayar_secimi as driver
from worldgen import measures, spec2

INSIDE = {"M1": Fraction(53, 50), "M2": Fraction(23, 25), "M3": 20, "M4": 140, "M4a": 350, "M5": Fraction(1, 20),
          "M6": 10, "M6a": 5, "M7": 70, "M7a": 140, "M7b": 70}


class SealedWorld:
    """A world of which only the system input may be touched."""

    def __init__(self, system_input):
        self.system_input = system_input

    @property
    def scoring_data(self):
        raise AssertionError("the driver read the scoring data")

    @property
    def audit_data(self):
        raise AssertionError("the driver read the audit data")


def sealed_calibration(seed, g, J):
    return SealedWorld(("input", g, J, seed))


def fake_measures(**changes):
    """label_free_measures of the sealed worlds; changes = {name: value or function of (g, J, seed, method)}."""
    def fake(system_input, *, method):
        _, g, J, seed = system_input
        row = dict(INSIDE)
        for name, value in changes.items():
            row[name] = value(g, J, seed, method) if callable(value) else value
        return row

    return fake


def run(*argv) -> int:
    with contextlib.redirect_stderr(io.StringIO()):
        return driver.main([str(a) for a in argv])


@contextlib.contextmanager
def mocked(fake=None, calibration=sealed_calibration):
    with mock.patch.object(spec2, "generate_calibration_world", side_effect=calibration) as constructor, \
            mock.patch.object(measures, "label_free_measures", side_effect=fake or fake_measures()) as measure:
        yield constructor, measure


def produce(out: Path, fake=None, extra=()) -> None:
    """The twelve files of parca and denetim, from mocked worlds."""
    with mocked(fake):
        for g in (2, 3, 4):
            for command in ("parca", "denetim"):
                code = run(command, "--g", g, "--cikti", out, *extra)
                if code != 0:
                    raise AssertionError(f"{command} g={g} returned {code}")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def edit(path: Path, change) -> None:
    data = load(path)
    change(data)
    path.write_text(json.dumps(data), encoding="utf-8")


class Guarded(unittest.TestCase):
    def setUp(self):
        guard = mock.patch.object(spec2, "generate_calibration_world",
                                  side_effect=AssertionError("a calibration world was requested"))
        guard.start()
        self.addCleanup(guard.stop)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.out = Path(temporary.name)


class Numbers(Guarded):
    def test_exact_round_trip(self):
        for value in (0, 17, -3, 10**30, Fraction(1), Fraction(0), Fraction(121, 114), Fraction(-2, 7),
                      Fraction(10**30 + 1, 10**30)):
            back = driver.decode(json.loads(json.dumps(driver.encode(value))))
            self.assertEqual((back, type(back)), (value, type(value)))
        self.assertEqual((driver.encode(Fraction(1)), driver.encode(5)), ("1/1", 5))
        for bad in (1.5, True, "3", None):
            with self.assertRaises(TypeError):
                driver.encode(bad)
        for bad in (1.5, True, "3", "1/0", "a/b", None):
            with self.assertRaises(ValueError):
                driver.decode(bad)

    def test_summaries_by_hand(self):
        fractions = driver.summarize([Fraction(1, 3), Fraction(1, 2), Fraction(1, 6)])
        self.assertEqual((fractions["mean"], fractions["min"], fractions["max"]),
                         (Fraction(1, 3), Fraction(1, 6), Fraction(1, 2)))
        self.assertAlmostEqual(fractions["sd"], math.sqrt(1 / 54), places=15)
        integers = driver.summarize([10, 12, 17])
        self.assertEqual((integers["mean"], integers["min"], integers["max"]), (13, 10, 17))
        self.assertIs(type(integers["mean"]), Fraction)
        self.assertAlmostEqual(integers["sd"], math.sqrt(26 / 3), places=15)

    def test_means_of_the_outputs_by_hand(self):
        fake = fake_measures(M4=lambda g, J, seed, method: (140, 143)[seed],
                             M1=lambda g, J, seed, method: (Fraction(21, 20), Fraction(16, 15))[seed])
        with mocked(fake), mock.patch.object(spec2, "generate_world", side_effect=trial_world):
            for g in (2, 3, 4):
                self.assertEqual(run("parca", "--g", g, "--cikti", self.out, "--deneme", 2), 0)
                self.assertEqual(run("denetim", "--g", g, "--cikti", self.out, "--deneme", 2), 0)
            self.assertEqual(run("sec", "--cikti", self.out, "--deneme"), 0)
        rows = load(self.out / "SONUC.json")["adaylar"][0]["olculer"]
        self.assertEqual(rows["M4"]["ortalama"], {"tam": "283/2", "ondalik": 141.5})
        self.assertEqual((rows["M4"]["en_kucuk"]["tam"], rows["M4"]["en_buyuk"]["tam"], rows["M4"]["standart_sapma"]),
                         (140, 143, 1.5))
        self.assertEqual(rows["M1"]["ortalama"]["tam"], "127/120")  # (21/20 + 16/15) / 2
        self.assertEqual(rows["M3"]["ortalama"]["tam"], "20/1")
        self.assertIsNone(rows["M7a"]["aralik"])


def trial_world(streams, W, g, J, reliabilities):
    return SealedWorld(("input", g, J, streams.seed))


class Isolation(Guarded):
    def test_only_the_system_input_reaches_the_measures(self):
        worlds = []

        def constructor(seed, g, J):
            worlds.append(sealed_calibration(seed, g, J))
            return worlds[-1]

        with mocked(calibration=constructor) as (calibration, measure):
            self.assertEqual(run("parca", "--g", 3, "--cikti", self.out), 0)
            self.assertEqual([c.args for c in calibration.call_args_list],
                             [(seed, 3, J) for J in (40, 56, 72) for seed in range(256)])
            self.assertTrue(all(c.args[0] is w.system_input and c.kwargs == {"method": "oracle"}
                                for c, w in zip(measure.call_args_list, worlds, strict=True)))
            worlds.clear()
            measure.reset_mock()
            self.assertEqual(run("denetim", "--g", 3, "--cikti", self.out), 0)
            self.assertEqual([w.system_input[2:] for w in worlds], [(J, s) for J in (40, 56, 72) for s in (0, 1)])
            self.assertEqual([c.kwargs["method"] for c in measure.call_args_list], ["oracle", "general"] * 6)
            self.assertTrue(all(c.args[0] is worlds[i // 2].system_input for i, c in enumerate(measure.call_args_list)))

    def test_trial_worlds_are_diagnostic(self):
        with mocked() as (calibration, _), \
                mock.patch.object(spec2, "generate_world", side_effect=trial_world) as constructor:
            self.assertEqual(run("parca", "--g", 2, "--cikti", self.out, "--deneme", 3), 0)
            self.assertEqual(run("denetim", "--g", 2, "--cikti", self.out, "--deneme", 3), 0)
        calibration.assert_not_called()
        self.assertEqual(constructor.call_count, 9 + 6)
        for call in constructor.call_args_list:
            streams, W = call.args[:2]
            self.assertEqual((streams.namespace, streams.prefix, streams.label, W),
                             ("diagnostic", "ayar-deneme/", spec2.VERSION, "A"))


class Writing(Guarded):
    def test_overwriting_is_refused_before_any_work(self):
        for command, name in (("parca", "aday_g2_J72.json"), ("denetim", "denetim_g2.json")):
            (self.out / name).write_text("old", encoding="utf-8")
            with mocked() as (calibration, _):
                self.assertEqual(run(command, "--g", 2, "--cikti", self.out), 2)
            calibration.assert_not_called()
            self.assertEqual((self.out / name).read_text(encoding="utf-8"), "old")
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["aday_g2_J72.json", "denetim_g2.json"])

    def test_a_difference_stops_the_check(self):
        fake = fake_measures(M6=lambda g, J, seed, method: 11 if (J, seed, method) == (56, 0, "general") else 10)
        with mocked(fake) as (calibration, _):
            self.assertEqual(run("denetim", "--g", 4, "--cikti", self.out), 1)
        self.assertEqual(calibration.call_count, 3)  # (40, 0), (40, 1), (56, 0) and nothing after it
        data = load(self.out / "denetim_g4.json")
        self.assertEqual((data["temiz"], data["farklar"]),
                         (False, [{"J": 56, "tohum": 0, "olcu": "M6", "oracle": 10, "general": 11}]))


class Selecting(Guarded):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.good = Path(temporary.name)
        produce(cls.good)

    def copy(self, label: str) -> Path:
        out = self.out / label
        shutil.copytree(self.good, out)
        return out

    def test_real_run_from_mocked_worlds(self):
        out = self.copy("good")
        self.assertEqual(run("sec", "--cikti", out), 0)
        result = load(out / "SONUC.json")
        self.assertEqual((result["secilen"], result["karar_demeti"], result["deneme"]),
                         ({"g": 2, "J": 40}, [840, "0/1", "0/1", 2, 40], False))
        self.assertEqual([(c["g"], c["J"]) for c in result["adaylar"]], list(measures.GRID))
        self.assertEqual(result["kalibrasyon_akisi"]["tohumlar"], "0..255")
        self.assertEqual(result["worldgen_sha256"], driver.worldgen_hashes())
        self.assertIn("spec2.py", result["worldgen_sha256"])
        self.assertTrue(all(result[key] for key in ("python", "numpy", "zaman", "uretec_surumu", "parametre_tablosu")))
        text = (out / "SONUC.md").read_text(encoding="utf-8")
        self.assertIn("Seçilen ayar:** g = 2, J = 40", text)
        self.assertNotIn("DENEME", text + json.dumps(result))

    def test_refusals(self):
        def drop_seed(data):
            del data["tohumlar"][100]

        def double_seed(data):
            data["tohumlar"][100] = data["tohumlar"][99]

        def extra_seed(data):
            data["tohumlar"].append(data["tohumlar"][0])

        def other_hash(data):
            data["worldgen_sha256"]["spec2.py"] = "0" * 64

        def dirty(data):
            data["temiz"] = False
            data["farklar"] = [{"J": 40, "tohum": 0, "olcu": "M3", "oracle": 1, "general": 2}]

        def short_check(data):
            del data["denetlenen"][-1]

        def as_trial(data):
            data["deneme"] = True

        cases = {
            "missing seed": ("aday_g3_J56.json", drop_seed),
            "doubled seed": ("aday_g3_J56.json", double_seed),
            "one seed too many": ("aday_g3_J56.json", extra_seed),
            "changed hash in a candidate": ("aday_g4_J72.json", other_hash),
            "changed hash in a check": ("denetim_g2.json", other_hash),
            "dirty check": ("denetim_g3.json", dirty),
            "incomplete check": ("denetim_g3.json", short_check),
            "trial candidate among real ones": ("aday_g2_J56.json", as_trial),
            "trial check among real ones": ("denetim_g4.json", as_trial),
            "missing candidate": ("aday_g3_J40.json", None),
            "missing check": ("denetim_g4.json", None),
        }
        for label, (name, change) in cases.items():
            with self.subTest(label):
                out = self.copy(label)
                if change is None:
                    (out / name).unlink()
                else:
                    edit(out / name, change)
                self.assertEqual(run("sec", "--cikti", out), 2)
                self.assertFalse((out / "SONUC.json").exists() or (out / "SONUC.md").exists())

    def test_refuses_files_changed_on_disk_and_real_files_as_trial(self):
        out = self.copy("disk")
        changed = dict(driver.worldgen_hashes(), **{"measures.py": "0" * 64})
        with mock.patch.object(driver, "worldgen_hashes", return_value=changed):
            self.assertEqual(run("sec", "--cikti", out), 2)
        self.assertEqual(run("sec", "--cikti", out, "--deneme"), 2)
        self.assertFalse((out / "SONUC.json").exists())

    def test_no_candidate_qualifies(self):
        produce(self.out, fake_measures(M3=31))
        self.assertEqual(run("sec", "--cikti", self.out), 3)
        result = load(self.out / "SONUC.json")
        self.assertEqual((result["secilen"], result["karar_demeti"]), (None, None))
        self.assertEqual(list(result["karsilanmayanlar"].values()), [["M3"]] * 9)
        text = (self.out / "SONUC.md").read_text(encoding="utf-8")
        self.assertIn("Hiçbir ayar önerilmiyor", text)
        self.assertNotIn("Seçilen ayar", text)


class EndToEnd(Guarded):
    def test_small_trial(self):
        """Real diagnostic worlds and the real oracle; the general method (25 s per world) is answered by the oracle."""
        real = measures.label_free_measures

        def fast(system_input, *, method):
            return real(system_input, method="oracle")

        with mock.patch.object(measures, "label_free_measures", side_effect=fast):
            for g in (2, 3, 4):
                self.assertEqual(run("parca", "--g", g, "--cikti", self.out, "--deneme", 2), 0)
                self.assertEqual(run("denetim", "--g", g, "--cikti", self.out, "--deneme", 2), 0)
        self.assertEqual(run("sec", "--cikti", self.out), 2)  # trial files without --deneme
        self.assertIn(run("sec", "--cikti", self.out, "--deneme"), (0, 3))
        result = load(self.out / "SONUC.json")
        self.assertEqual(result["etiket"], "DENEME")
        self.assertEqual(result["kalibrasyon_akisi"]["ad_alani"], "diagnostic")
        self.assertIn("DENEME", (self.out / "SONUC.md").read_text(encoding="utf-8"))
        rows = load(self.out / "aday_g3_J56.json")["tohumlar"]
        direct = real(driver.system_input_of(3, 56, 1, True), method="oracle")
        self.assertEqual({m: driver.decode(v) for m, v in rows[1]["olculer"].items()}, direct)


if __name__ == "__main__":
    unittest.main()
