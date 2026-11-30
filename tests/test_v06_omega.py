"""v0.6 observation share omega: nested D_derive, omega = 1.0, omega-independent folds, common worlds across omega."""

import unittest

from audit.v05.worlds import build_v05, check_valid_v05
from audit.v06.drawing import G_OMEGA, WORLD_M, WorldSetError, draw_valid_omega, encode_at, omega_key
from audit.v06.folds import fold_reports, split_relation_atoms
from audit.v06.outer import inputs_of
from audit.v06.seeds import dev_seeds
from tesaron.worlds import WorldGenerationError


def quiet(msg):
    pass


def two_worlds():
    """Two development worlds that the study itself accepts (valid at every omega of the grid)."""
    sel = draw_valid_omega(G_OMEGA, 2, quiet)
    return [i for i, _ in sel["worlds"]], sel


class NestingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.indices, cls.sel = two_worlds()

    def test_d_derive_is_nested_across_the_grid_for_rows_of_both_kinds(self):
        for i in self.indices:
            ws, es, _ = dev_seeds(i)
            world, ctx, _ = build_v05(ws, es, WORLD_M)
            feature_ids = {r.row_id for r in world.feature_rows}
            report_ids = {r.row_id for r in world.report_rows}
            previous = None
            for omega in G_OMEGA:
                _, enc = encode_at(world, ctx, omega)
                derive = set(enc.derive_ids)
                self.assertTrue(derive & feature_ids and derive & report_ids)
                self.assertEqual(set(enc.selected_ids), feature_ids | report_ids)  # every row is selected
                self.assertEqual(derive | set(enc.validate_ids), set(enc.selected_ids))
                self.assertFalse(derive & set(enc.validate_ids))
                if previous is not None:
                    self.assertLessEqual(previous & feature_ids, derive & feature_ids, f"world {i} omega {omega}")
                    self.assertLessEqual(previous & report_ids, derive & report_ids, f"world {i} omega {omega}")
                    self.assertLess(len(previous), len(derive))
                previous = derive

    def test_the_share_is_omega_of_all_rows(self):
        ws, es, _ = dev_seeds(self.indices[0])
        world, ctx, _ = build_v05(ws, es, WORLD_M)
        n = len(world.feature_rows) + len(world.report_rows)
        for omega in (0.56, 0.80):
            _, enc = encode_at(world, ctx, omega)
            self.assertEqual(len(enc.derive_ids), round(omega * n))

    def test_omega_one_works_with_an_empty_validation_part(self):
        for i in self.indices:
            ws, es, _ = dev_seeds(i)
            world, ctx, _ = build_v05(ws, es, WORLD_M)
            ctx_w, enc = encode_at(world, ctx, 1.0)
            self.assertEqual(enc.validate_ids, ())
            self.assertEqual(len(enc.derive_ids), len(world.feature_rows) + len(world.report_rows))
            self.assertEqual(enc.validation_units, {})
            ok, reason, _ = check_valid_v05(world, ctx_w, enc)
            self.assertTrue(ok, reason)
            inp = inputs_of(world, ctx_w, enc)
            self.assertEqual(len(inp.reports), len(world.report_rows))
            self.assertTrue(inp.class_units)

    def test_the_encoding_is_the_frozen_encoder_with_replaced_context(self):
        from dataclasses import replace

        from tesaron.encoder import encode

        ws, es, _ = dev_seeds(self.indices[0])
        world, ctx, _ = build_v05(ws, es, WORLD_M)
        ctx_w, enc = encode_at(world, ctx, 0.64)
        self.assertEqual((ctx_w.sampling_ratio, ctx_w.derive_fraction), (1.0, 0.64))
        self.assertEqual(enc.derive_ids, encode(world, replace(ctx, sampling_ratio=1.0, derive_fraction=0.64)).derive_ids)


class FoldIndependenceTests(unittest.TestCase):
    def test_an_atoms_fold_is_the_same_at_every_omega(self):
        i = 0
        ws, es, ss = dev_seeds(i)
        world, ctx, _ = build_v05(ws, es, WORLD_M)
        seen = {}
        base = None
        for omega in G_OMEGA:
            ctx_w, enc = encode_at(world, ctx, omega)
            inp = inputs_of(world, ctx_w, enc)
            asg = split_relation_atoms(inp.vocab, ss)
            base = base or asg
            self.assertEqual(asg, base)  # the assignment itself does not depend on omega
            for fold, reports in fold_reports(inp.reports, asg).items():
                for r in reports:
                    self.assertEqual(seen.setdefault(r.atom, fold), fold, f"omega {omega}")
        self.assertTrue(seen)

    def test_assignment_covers_exactly_the_relation_atoms_with_one_draw_each(self):
        import numpy as np

        ws, es, ss = dev_seeds(0)
        world, ctx, _ = build_v05(ws, es, WORLD_M)
        asg = split_relation_atoms(ctx.vocabulary, ss)
        rel = sorted(a for a in ctx.vocabulary if not a.pred.startswith("c"))
        self.assertEqual(sorted(asg), rel)
        rng = np.random.Generator(np.random.PCG64(ss))
        self.assertEqual(asg, {a: "A" if rng.random() < 0.5 else "B" for a in rel})
        self.assertGreater(len(rel), 1000)
        self.assertEqual(set(asg.values()), {"A", "B"})


class CommonWorldsTests(unittest.TestCase):
    def test_a_draw_must_be_valid_at_every_omega_and_rejections_are_counted_per_omega(self):
        calls = []

        def fake_check(world, ctx, enc):
            calls.append((world, ctx.derive_fraction))
            # the first draw fails the rule only at omega = 0.60 (a reason string the frozen rule returns)
            if world.seed == 700000 and ctx.derive_fraction == 0.60:
                return False, "h_too_small", 3
            return True, "", 20

        from unittest import mock

        import audit.v06.drawing as DR

        with mock.patch.object(DR, "check_valid_v05", fake_check):
            sel = draw_valid_omega((0.56, 0.60, 1.00), 2, quiet)
        self.assertEqual([i for i, _ in sel["worlds"]], [1, 2])
        self.assertEqual((sel["draws"], sel["n_rejected_draws"], sel["generator_failed"]), (3, 1, 0))
        self.assertEqual(sel["by_omega"], {"0.56": {}, "0.60": {"h_too_small": 1}, "1.00": {}})
        self.assertEqual(len(calls), 9)  # every omega was checked for every draw, also after a failure
        for _, by_omega in sel["worlds"]:
            self.assertEqual(sorted(by_omega), [0.56, 0.60, 1.00])

    def test_generator_failures_and_the_draw_cap(self):
        from unittest import mock

        def build(ws, es, m):
            raise WorldGenerationError("no")

        with self.assertRaises(WorldSetError):
            draw_valid_omega((0.56,), 1, quiet, max_draws=3, build=build)
        with mock.patch("audit.v06.drawing.check_valid_v05", return_value=(True, "", 20)):
            sel = draw_valid_omega((0.56,), 1, quiet, keep=())
        self.assertEqual(sel["worlds"][0][1], {})  # nothing kept

    def test_the_study_worlds_are_the_same_worlds_at_every_omega(self):
        indices, sel = two_worlds()
        for _, by_omega in sel["worlds"]:
            self.assertEqual(sorted(by_omega), list(G_OMEGA))
            self.assertEqual(len({len(inp.vocab) for inp in by_omega.values()}), 1)
            n_reports = [len(by_omega[w].reports) for w in G_OMEGA]
            self.assertEqual(n_reports, sorted(n_reports))  # more observed rows as omega grows (nested)
        self.assertEqual(indices, sorted(indices))

    def test_keys_are_exact_decimals(self):
        self.assertEqual([omega_key(w) for w in G_OMEGA],
                         ["0.56", "0.60", "0.64", "0.68", "0.72", "0.76", "0.80", "0.84", "0.88", "0.92", "0.96", "1.00"])
        self.assertEqual(omega_key(0.1 + 0.2 + 0.26), "0.56")


if __name__ == "__main__":
    unittest.main()
