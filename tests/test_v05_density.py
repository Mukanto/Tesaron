"""v0.5: the density study S5. The per-world path runs on development worlds (seeds 930000+, encoder +10000), never on the
study's own 850000..869999 seeds; the truth-free test blocks every truth-bearing attribute of the World."""

import contextlib
import hashlib
import inspect
import io
import unittest
from fractions import Fraction as F
from pathlib import Path
from unittest import mock

from audit.v04.diagnosis import StudyCheckError, to_jsonable
from audit.v05 import density as D
from audit.v05.worlds import build_v05, check_valid_v05
from audit.worldset import WorldSetError
from tesaron.worlds import World, WorldGenerationError

ROOT = Path(__file__).resolve().parent.parent
BLOCKED = ("truth", "true_atoms", "source_reliabilities", "base_facts", "base_classes")


@contextlib.contextmanager
def truth_blocked():
    orig = World.__getattribute__

    def guarded(self, name):
        if name in BLOCKED:
            raise AssertionError(f"truth-bearing attribute {name!r} of the World was read")
        return orig(self, name)

    with mock.patch.object(World, "__getattribute__", guarded):
        yield


class TruthFreeTests(unittest.TestCase):
    def test_the_guard_works(self):
        world, _, _ = build_v05(930000, 940000, 1)
        with truth_blocked():
            for name in BLOCKED:
                with self.assertRaises(AssertionError):
                    getattr(world, name)
            self.assertTrue(world.report_rows)  # feature and report rows stay readable
        self.assertTrue(world.true_atoms)

    def test_the_per_world_path_reads_no_truth_after_validity(self):
        for seed in (930000, 930001):
            world, ctx, enc = build_v05(seed, seed + 10000, 3)
            ok, reason, _ = check_valid_v05(world, ctx, enc)
            self.assertTrue(ok, reason)
            with truth_blocked():
                rec = D.process_valid_world(world, ctx, enc, 3, 0, seed, seed + 10000, 0.0)
            self.assertEqual(set(rec["arms"]), {"learned", "given"})
            self.assertEqual(len(rec["per_source"]), 8)
            self.assertEqual(sum(rec["arms"]["learned"]["band_sizes"]), rec["arms"]["learned"]["n_statements"])
            self.assertEqual(D.forbidden_keys(to_jsonable(rec)), [])

    def test_the_per_world_functions_take_no_world(self):
        for fn in (D.truth_free_estimate, D.truth_free_arms, D.arm_record, D.estimator_record, D.summarize_m):
            names = list(inspect.signature(fn).parameters)
            self.assertFalse([n for n in names if "world" in n and n != "worlds"], fn.__name__)
        self.assertEqual(list(inspect.signature(D.truth_free_estimate).parameters),
                         ["reports", "enc_given", "rules", "vocab", "sources"])

    def test_the_estimator_record_keeps_exact_fractions(self):
        world, ctx, enc = build_v05(930000, 940000, 3)
        with truth_blocked():
            rec = D.process_valid_world(world, ctx, enc, 3, 0, 930000, 940000, 0.0)
        for v in rec["per_source"].values():
            self.assertIsInstance(v["d_s"], F)
            self.assertEqual(v["d_s"], F(v["n_s"] - v["c_s"] + 1, v["n_s"] + 2))
        self.assertIsInstance(rec["median_c_s"], F)


class ForbiddenKeyTests(unittest.TestCase):
    def test_catches_every_forbidden_part_at_any_depth(self):
        for part in D.FORBIDDEN_KEY_PARTS:
            doc = {"a": [{"b": {f"x_{part.upper()}_y": 1}}]}
            self.assertEqual(len(D.forbidden_keys(doc)), 1, part)
        self.assertEqual(D.FORBIDDEN_KEY_PARTS,
                         ("truth", "correct", "wrong", "false_", "reliab", "new_true", "new_false", "error"))

    def test_values_are_not_keys(self):
        self.assertEqual(D.forbidden_keys({"reason": "truth correct wrong error"}), [])

    def test_passes_on_the_real_output_and_fails_on_a_planted_key(self):
        doc = D.run_study(True, lambda m: None, grid=(1,), n_valid=2, world_base=930000, enc_base=940000)
        self.assertEqual(D.forbidden_keys(to_jsonable(doc)), [])
        self.assertEqual(doc["forbidden_key_scan"]["found"], [])
        planted = D.summarize_m

        def bad(m, worlds, rejected):
            out = planted(m, worlds, rejected)
            out["new_false_count"] = 0
            return out

        with mock.patch.object(D, "summarize_m", bad):
            with self.assertRaises(StudyCheckError):
                D.run_study(True, lambda m: None, grid=(1,), n_valid=1, world_base=930000, enc_base=940000)

    def test_the_output_has_the_required_content(self):
        doc = D.run_study(True, lambda m: None, grid=(1,), n_valid=2, world_base=930000, enc_base=940000)
        self.assertEqual(doc["plan"]["commit"], "f6fb78a")
        self.assertEqual(sorted(doc["code_sha256"]), [f"audit/v05/{n}.py" for n in
                                                      ("__init__", "density", "estimator", "statements", "t2", "worlds")])
        for rel, digest in doc["code_sha256"].items():
            self.assertEqual(digest, hashlib.sha256((ROOT / rel).read_bytes()).hexdigest())
        self.assertEqual(doc["implementer_interpretations"], D.IMPLEMENTER_INTERPRETATIONS)
        self.assertTrue(len(D.IMPLEMENTER_INTERPRETATIONS) >= 5)
        w = doc["per_m"]["1"]["worlds"][0]
        for key in ("m", "draw", "world_seed", "enc_seed", "valid", "per_source", "n_conflict_atoms", "n_singly_supplied",
                    "median_c_s", "distinct_d_s", "arms", "seconds"):
            self.assertIn(key, w)
        for arm in w["arms"].values():
            self.assertEqual(sorted(arm), ["band_sizes", "defined", "n_statements"])
        for key in ("n_valid", "rejections_by_reason", "median_of_world_median_c_s", "criterion_met", "median_n_s",
                    "median_n_conflict_atoms", "median_distinct_d_s", "share_all_d_s_distinct",
                    "definedness_share_learned", "definedness_share_given", "median_seconds_per_world"):
            self.assertIn(key, doc["per_m"]["1"]["summary"])
        self.assertIn("chosen_m", doc)
        self.assertIn("stop", doc)


class LogicTests(unittest.TestCase):
    def test_median_fraction(self):
        self.assertEqual(D.median_fraction([3]), F(3))
        self.assertEqual(D.median_fraction([1, 2, 3, 10]), F(5, 2))
        self.assertEqual(D.median_fraction([F(1, 2), F(1, 3), 5]), F(1, 2))

    def test_choose_m_takes_the_smallest_and_has_no_fallback(self):
        s = lambda m, ok: {"m": m, "criterion_met": ok}
        self.assertEqual(D.choose_m([s(1, False), s(2, True), s(3, True)]), (2, False))
        self.assertEqual(D.choose_m([s(1, False), s(2, False)]), (None, True))

    def test_summary_criterion_is_at_least_five(self):
        def world(med):
            per = {f"s{i}": {"n_s": 5, "c_s": 1, "d_s": F(1, 2) + F(i, 100)} for i in range(8)}
            arms = {"learned": {"defined": True}, "given": {"defined": False}}
            return {"median_c_s": F(med), "per_source": per, "n_conflict_atoms": 3, "distinct_d_s": 8, "arms": arms,
                    "seconds": 1.0}
        self.assertTrue(D.summarize_m(1, [world(5), world(5)], [])["criterion_met"])
        self.assertTrue(D.summarize_m(1, [world(4), world(6)], [])["criterion_met"])  # the median of 4 and 6 is 5
        self.assertFalse(D.summarize_m(1, [world(F(9, 2)), world(F(9, 2))], [])["criterion_met"])
        s = D.summarize_m(1, [world(5)], [{"reason": "pcm_unusable"}, {"reason": "pcm_unusable"}, {"reason": "h_too_small"}])
        self.assertEqual(s["rejections_by_reason"], {"h_too_small": 1, "pcm_unusable": 2})
        self.assertEqual(s["share_all_d_s_distinct"]["exact"], F(1))
        self.assertEqual(s["definedness_share_learned"]["exact"], F(1))
        self.assertEqual(s["definedness_share_given"]["exact"], F(0))

    def test_a_generator_failure_is_a_rejected_draw_and_the_cap_fails_loudly(self):
        def failing(ws, es, m):
            raise WorldGenerationError("x")

        with self.assertRaises(WorldSetError):
            D.run_m(1, 3, lambda m: None, max_draws=4, build=failing, world_base=930000, enc_base=940000)

        calls = []

        def build(ws, es, m):
            calls.append(ws)
            if len(calls) <= 2:
                raise WorldGenerationError("x")
            return build_v05(ws, es, m)

        res = D.run_m(1, 2, lambda m: None, max_draws=50, build=build, world_base=930000, enc_base=940000)
        self.assertEqual([r["reason"] for r in res["rejected"][:2]], ["generator_failed", "generator_failed"])
        self.assertEqual([r["draw"] for r in res["rejected"][:2]], [0, 1])
        self.assertEqual(len(res["worlds"]), 2)

    def test_the_same_seed_sequence_for_every_m(self):
        seeds = {}
        for m in (1, 3):
            res = D.run_m(m, 2, lambda msg: None, world_base=930000, enc_base=940000)
            seeds[m] = [(w["world_seed"], w["enc_seed"]) for w in res["worlds"]]
        self.assertEqual(seeds[1], seeds[3])
        self.assertEqual(D.WORLD_SEED_BASE, 850000)
        self.assertEqual(D.ENC_SEED_BASE, 860000)
        self.assertEqual(D.GRID, (1, 1.5, 2, 3, 4, 5))
        self.assertEqual(D.N_VALID, 100)
        self.assertEqual(D.PLAN_COMMIT, "f6fb78a")

    def test_cli_refuses_quick_without_out_or_inside_prereg_and_run(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(D.main(["--quick"]), 2)
            self.assertEqual(D.main(["--quick", "--out", str(ROOT / "prereg" / "v05" / "x.json")]), 2)
            self.assertEqual(D.main(["--quick", "--out", str(ROOT / "run")]), 2)

    def test_out_resolution(self):
        self.assertEqual(D.resolve_out(None, False), ROOT / "prereg" / "v05" / "DENSITY_STUDY.json")
        self.assertEqual(D.resolve_out(Path("x") / "d", True), Path("x") / "d" / "DENSITY_QUICK.json")
        self.assertEqual(D.resolve_out(Path("x") / "d", False), Path("x") / "d" / "DENSITY_STUDY.json")
        self.assertEqual(D.resolve_out(Path("x") / "f.json", True), Path("x") / "f.json")


if __name__ == "__main__":
    unittest.main()
