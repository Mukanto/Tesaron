"""v0.5 stage 2: the Layer-1 gate study for T-2: the collect/judge split, the plus, minus and control data, the driver. The data hold
statement degrees and SYNTHETIC correctness only; no real correctness is computed."""

import inspect
import json
import random
import shutil
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

import numpy as np

from audit.prefreeze_check import gate_file_hashes
from audit.v05 import t2
from audit.v05.gate import common as G
from audit.v05.runner import arms as A
from tesaron.worlds import WorldGenerationError

ROOT = Path(__file__).resolve().parent.parent


def degrees(n=150, ties=False):
    base = [0.5 + i / (4 * n) for i in range(n)]
    return [round(x, 2) for x in base] if ties else base


class JudgeTests(unittest.TestCase):
    def test_plus_holds_minus_fails_and_the_control_fails_on_synthetic_flags(self):
        d = degrees()
        flags = G.synthetic_flags(d)
        plus = G.collect_t2(d, flags)
        self.assertIs(G.judge_t2(plus), True)
        # errors only in band 0: wrong iff u < 0.15
        out = A.band_outcome(d, flags, 3, A.TOLERANCE)
        self.assertEqual((out["errors"][1], out["errors"][2]), (0, 0))
        self.assertGreater(out["errors"][0], 0)
        minus = {"degree": np.array([1.0 - x for x in d]), "correct": plus["correct"].copy()}
        self.assertIs(G.judge_t2(minus), False)
        worse = G.worsen_top_band(plus, np.random.default_rng(900201))
        self.assertIs(G.judge_t2(worse), False)
        self.assertEqual(int(plus["correct"].sum()), len(d) - int(sum(1 for f in flags if not f)))  # the input is not changed
        self.assertIs(G.judge_t2(plus), True)

    def test_the_low_rate_conflict_control_marks_the_last_five_percent_in_degree_order(self):
        for n in (100, 150, 201, 333):
            d = degrees(n)
            plus = G.collect_t2(d, G.synthetic_flags(d))
            out = G.low_rate_conflict(plus, np.random.default_rng(1))
            k = -(-n // 20)  # ceil(0.05 n)
            wrong = [i for i in range(n) if out["correct"][i] == 0]
            self.assertEqual(wrong, list(range(n - k, n)))  # distinct ascending degrees: the last k are the highest
            self.assertIs(G.judge_t2(out), False)  # 5% wrong, all in the top band: e_2 = 0.15 against e_1 = 0
            self.assertIs(G.judge_t2(plus), True)  # the input is not changed
            self.assertEqual(int(plus["correct"].sum()), n - int(sum(1 for f in G.synthetic_flags(d) if not f)))

    def test_the_low_rate_control_orders_by_degree_with_ties_in_array_order(self):
        # degrees in a shuffled order with ties: the wrong ones are the highest degrees, ties broken by array index (stable sort)
        d = [0.9, 0.5, 0.9, 0.7, 1.0, 0.9, 0.6, 0.9, 1.0, 0.8] * 4  # n = 40, ceil(0.05 n) = 2
        out = G.low_rate_conflict(G.collect_t2(d, [True] * 40), np.random.default_rng(1))
        order = sorted(range(40), key=lambda i: d[i])  # Python's stable sort: ties stay in array order
        wrong = [i for i in range(40) if out["correct"][i] == 0]
        self.assertEqual(wrong, sorted(order[-2:]))
        self.assertTrue(all(d[i] == 1.0 for i in wrong))
        top = [i for i in range(40) if d[i] == 1.0]
        self.assertEqual(wrong, top[-2:])  # the last two statements of degree 1.0 by array position
        self.assertEqual(G.LOW_RATE, Fraction(5, 100))

    def test_the_low_rate_control_ignores_the_rng_and_survives_a_heavy_top_tie_group(self):
        d = degrees(120)
        plus = G.collect_t2(d, G.synthetic_flags(d))
        a = G.low_rate_conflict(plus, np.random.default_rng(1))
        b = G.low_rate_conflict(plus, np.random.default_rng(2))
        self.assertTrue(np.array_equal(a["correct"], b["correct"]))
        self.assertEqual(int((a["correct"] == 0).sum()), 6)
        # a heavy top tie group does not remove the errors (the rule "wrong iff u >= 0.95" would): 30 of 120 tie at the top
        tied = [0.5 + i / 400 for i in range(90)] + [1.0] * 30
        out = G.low_rate_conflict(G.collect_t2(tied, [True] * 120), np.random.default_rng(1))
        self.assertEqual(int((out["correct"] == 0).sum()), 6)
        self.assertTrue(all(tied[i] == 1.0 for i in range(120) if out["correct"][i] == 0))

    def test_the_synthetic_flags_use_the_exact_threshold_u_below_0_15(self):
        d = degrees(100)  # distinct: u = (2 i + 1) / 200 < 0.15  <=>  i < 14.5
        flags = G.synthetic_flags(d)
        self.assertEqual([i for i, f in enumerate(flags) if not f], list(range(15)))
        self.assertEqual(G.WRONG_BELOW, Fraction(15, 100))
        self.assertEqual(G.midrank_u(d)[14], Fraction(29, 200))

    def test_the_judge_is_the_layer_two_function(self):
        rng = random.Random(900202)
        for _ in range(30):
            d = [rng.choice([0.5, 0.6, 0.7, 0.8, 0.9, 1.0]) for _ in range(rng.randint(40, 200))]
            flags = [rng.random() < 0.7 for _ in d]
            layer2 = A.system_outcomes(_statements(d), flags)["T2"]["outcome"]
            judged = G.judge_t2(G.collect_t2(d, flags))
            self.assertEqual(judged, None if layer2 == A.UNDEFINED else layer2 == A.HOLDS)
            world = t2.world_outcome(d, flags)["outcome"]
            self.assertEqual(layer2, world)

    def test_undefined_bands_abstain(self):
        d = degrees(50)
        self.assertIsNone(G.judge_t2(G.collect_t2(d, [True] * 50)))

    def test_malformed_data_are_not_judged_they_fail(self):
        d = degrees()
        good = G.collect_t2(d, G.synthetic_flags(d))
        self.assertTrue(G.well_formed(good))
        rng = np.random.default_rng(900203)
        cases = {
            "noise": {"degree": rng.standard_normal(150), "correct": rng.random(150) < 0.5},
            "zeros": {"degree": np.zeros(150), "correct": np.zeros(150)},
            "degree above 1": {**good, "degree": good["degree"] + 1.0},
            "degree 0": {**good, "degree": np.where(np.arange(150) == 3, 0.0, good["degree"])},
            "nan": {**good, "degree": np.where(np.arange(150) == 3, np.nan, good["degree"])},
            "flags not 0 or 1": {**good, "correct": good["correct"] * 2},
            "length differs": {**good, "correct": good["correct"][:-1]},
            "empty": {"degree": np.zeros(0), "correct": np.zeros(0)},
            "two-dimensional": {"degree": good["degree"].reshape(2, -1), "correct": good["correct"].reshape(2, -1)},
            "missing key": {"degree": good["degree"]},
        }
        for name, case in cases.items():
            self.assertFalse(G.well_formed(case), name)
            self.assertIs(G.judge_t2(case), False, name)

    def test_the_probes_of_the_gate_are_judged_false(self):
        try:
            from truth_gate import probes
        except ModuleNotFoundError:
            import sys

            sys.path.insert(0, r"E:\Claude Projects\kapi-oss")
            from truth_gate import probes
        d = degrees()
        data = G.collect_t2(d, G.synthetic_flags(d))
        rng = np.random.default_rng(900204)
        for _ in range(20):
            self.assertIs(G.judge_t2(probes.noise_probe(data, rng)), False)
        self.assertIs(G.judge_t2(probes.zeros_probe(data)), False)

    def test_the_twin_of_the_minus_world_equals_nt2_of_the_runner(self):
        from audit.v05.runner import twin as TW

        d = degrees()
        flags = G.synthetic_flags(d)
        self.assertEqual(TW.twin_outcome(d, flags)["outcome"], A.FAILS)
        self.assertEqual(TW.twin_degrees(d), [1.0 - x for x in d])


def _statements(degs):
    from audit.v05.statements import Statement
    from tesaron.atoms import Atom
    from tesaron.enums import Belnap

    return [Statement(Atom("r0", (f"e{i}",)), Belnap.T, x, False) for i, x in enumerate(degs)]


class CollectTests(unittest.TestCase):
    def test_dev_degrees_of_an_invalid_or_failing_world_is_none_and_memoised(self):
        G._DEGREES.pop(999001, None)
        with mock.patch.object(G, "build_v05", side_effect=WorldGenerationError("x")) as b:
            self.assertIsNone(G.dev_degrees(999001))
            self.assertIsNone(G.dev_degrees(999001))
            self.assertEqual(b.call_count, 1)
        G._DEGREES.pop(999001, None)

    def test_plus_and_minus_data_from_development_worlds_hold_and_fail(self):
        G.reset_counts()
        plus = G.plus_data(np.random.default_rng(900205))
        self.assertEqual(sorted(plus), ["correct", "degree"])
        self.assertEqual(plus["degree"].dtype, np.float64)
        self.assertTrue(np.all(plus["degree"] >= 0.5) and np.all(plus["degree"] <= 1.0))
        self.assertIs(G.judge_t2(plus), True)
        minus = G.minus_data(np.random.default_rng(900205))  # the same rng state: the same world
        self.assertTrue(np.array_equal(minus["correct"], plus["correct"]))
        self.assertTrue(np.array_equal(minus["degree"], 1.0 - plus["degree"]))
        self.assertIs(G.judge_t2(minus), False)
        self.assertEqual(G.COUNTS["accepted"], 2)
        self.assertIs(G.judge_t2(G.worsen_top_band(plus, np.random.default_rng(900206))), False)

    def test_the_world_seeds_are_development_seeds(self):
        self.assertEqual((G.DEV_LOW, G.DEV_HIGH, G.ENC_OFFSET, G.M), (930000, 930200, 10000, 4))

    def test_nothing_here_computes_real_correctness(self):
        src = inspect.getsource(G)
        for token in (".truth", "true_atoms", "source_reliabilities", "correctness_of", "world_result", "S.correct", "truth_fn"):
            self.assertNotIn(token, src)

    def test_the_plus_world_skips_undefined_worlds_and_counts_them(self):
        G.reset_counts()
        calls = iter([None, [0.5, 0.6, 0.7], degrees()])
        with mock.patch.object(G, "dev_degrees", lambda seed: next(calls)):
            data = G.plus_data(np.random.default_rng(1))
        self.assertEqual(len(data["degree"]), 150)
        self.assertEqual(G.COUNTS, {"accepted": 1, "skipped_undefined": 2})
        with mock.patch.object(G, "dev_degrees", lambda seed: None), mock.patch.object(G, "MAX_SKIPS", 3):
            with self.assertRaises(RuntimeError):
                G.plus_data(np.random.default_rng(1))


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from audit.v05.gate import certify, t2_study
        except Exception as exc:  # truth_gate not importable
            raise unittest.SkipTest(f"truth_gate is not importable: {exc}")
        cls.certify, cls.study = certify, t2_study.STUDY

    def test_the_study_declares_one_criterion_two_worlds_two_controls_and_100_samples(self):
        s = self.study
        self.assertEqual([c.id for c in s.criteria], ["T-2"])
        self.assertIs(s.criteria[0].fn, G.judge_t2)
        self.assertEqual(sorted(s.worlds), ["minus", "plus"])
        self.assertEqual(s.worlds["minus"].derived_from, "plus")
        self.assertIn("1 - x", s.worlds["minus"].change)
        self.assertEqual([c.id for c in s.controls], ["worsen_top_band", "low_rate_conflict"])
        self.assertIs(s.controls[0].transform, G.worsen_top_band)
        self.assertIs(s.controls[1].transform, G.low_rate_conflict)
        self.assertTrue(all(c.criteria == ["T-2"] for c in s.controls))
        self.assertEqual(s.budget.samples, 100)

    def test_the_driver_ids_paths_and_tag(self):
        c = self.certify
        self.assertEqual(c.IDS, ("t2",))
        self.assertTrue(c.study_path("t2").is_file())
        self.assertEqual(c.cert_path("t2").name, "t2.cert.json")
        self.assertEqual(c.TAG, "v0.5.1")
        self.assertEqual(c.TOOL_REL, "audit/v05/gate/GATE_TOOL.json")

    def test_the_driver_refuses_unknown_ids_and_bad_options_before_any_git_call(self):
        c = self.certify
        with mock.patch.object(c, "check_checkout", side_effect=AssertionError("git was started")):
            self.assertEqual(c.main(["g1"]), 4)
            self.assertEqual(c.main(["t2", "--cert-out"]), 4)
            self.assertEqual(c.main(["all", "t2"]), 4)
            self.assertEqual(c.main([]), 4)

    def test_the_driver_refuses_a_modified_checkout(self):
        c = self.certify
        with mock.patch.object(c, "check_checkout", side_effect=ValueError("differ from tag")):
            self.assertEqual(c.main(["t2", "--quick", "--cert-out", "x.json"]), 4)

    def test_the_tool_payload_and_writer(self):
        c = self.certify
        tmp = Path(tempfile.mkdtemp(prefix="v05s2_gate_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        body = {"verdict": "FALSIFIABLE", "components": [{"flags": []}]}
        (tmp / "t2.cert.json").write_text(json.dumps({"body": body, "body_sha256": "abc"}), encoding="utf-8")
        payload = c.tool_payload("deadbeef", {"t2": 0}, {"accepted": 3, "skipped_undefined": 0}, tmp)
        self.assertEqual(payload["certificates"], {"t2": {"verdict": "FALSIFIABLE", "body_sha256": "abc", "flags": [], "verify_exit": 0}})
        self.assertEqual(payload["tag"], "v0.5.1")
        self.assertEqual(payload["kapi_oss_commit"], "deadbeef")
        self.assertEqual(payload["files"], gate_file_hashes(ROOT))
        real = ROOT / "audit" / "v05" / "gate" / "GATE_TOOL.json"
        before = real.read_bytes() if real.exists() else None  # absent before section 8 step 6, written there
        out = c.write_gate_tool("deadbeef", {"t2": 0}, tmp / "tool.json", None, tmp)
        raw = out.read_bytes()
        self.assertNotIn(b"\r", raw)
        self.assertEqual(json.loads(raw)["certificates"]["t2"]["body_sha256"], "abc")
        self.assertEqual(real.read_bytes() if real.exists() else None, before)  # the writer touched only the given path

    def test_the_file_table_covers_the_new_packages_and_not_caches(self):
        files = self.certify.file_hashes()
        self.assertIn("audit/v05/gate/t2_study.py", files)
        self.assertIn("audit/v05/f3/INSTRUCTIONS_F3.md", files)
        self.assertFalse([k for k in files if "__pycache__" in k or k.endswith("GATE_TOOL.json")])


if __name__ == "__main__":
    unittest.main()
