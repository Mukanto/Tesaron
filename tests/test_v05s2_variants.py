"""v0.5 stage 2 (draft 3): the systems of arms S and O (audit.v05.runner.variants), the estimator's class-unit-only input (R1-18),
the counts of contested statements and ties, and the F5 levels (R1-8). Development worlds only (930000+, m = 4, a synthetic given
support); no correctness is computed."""

import math
import unittest
from fractions import Fraction as F
from unittest import mock

import numpy as np

import test_v05s2_common as common
from audit.v03.seeds import dev_seed, seed, seeder
from audit.v04.diagnosis import KIND_CLS, kind_of
from audit.v05 import statements as S
from audit.v05.runner import controls as C
from audit.v05.runner import pipeline
from audit.v05.runner import variants as V
from audit.v05.runner.pipeline import SystemData
from tesaron.atoms import Atom
from tesaron.enums import Belnap, Channel, EpistemicStatus


class Rep:
    """A hand-built D_derive report row."""

    def __init__(self, row_id, source, atom, polarity):
        self.row_id, self.source, self.atom, self.polarity = row_id, source, atom, polarity


R0, R1, R2 = Atom("r0", ("e00", "e01")), Atom("r0", ("e01", "e02")), Atom("r1", ("e00", "e02"))
VOCAB = frozenset({R0, R1, R2})


class UnitBuilderOnRealWorlds(unittest.TestCase):
    """`relation_units` equals the encoder's relation units for a per-source support, and leaves class units, PCM fit and row ids as
    they are (PREREG 3.4: the arms S and O build the units from the D_derive rows instead of re-encoding)."""

    def test_the_builder_reproduces_the_encoders_units_for_the_learned_and_the_given_support(self):
        for i in range(3):
            w = common.work(i)
            ctx = w.context
            for name, support in (("learned", w.support), ("given", ctx.support)):
                sd = w.systems[name]
                built = V.system_units(w.systems["given"].encoding.units, w.reports, lambda r, s=support: s[r.source].value,
                                       ctx.vocabulary)
                expected = sd.encoding.units
                self.assertEqual(list(built), list(expected), (i, name))  # the same atoms in the same (sorted) order
                self.assertTrue(any(kind_of(a) != KIND_CLS for a in built))
                for atom in built:
                    a, b = built[atom], expected[atom]
                    self.assertEqual((a.mu_pos.value, a.mu_neg.value, a.provenance, a.status),
                                     (b.mu_pos.value, b.mu_neg.value, b.provenance, b.status), (i, name, atom))
                    if kind_of(atom) == KIND_CLS:
                        self.assertEqual(a, b)
                # and the statements computed from them are the system's own
                again = SystemData.from_units(built, ctx)
                self.assertEqual(again.survival, sd.survival)
                self.assertEqual([(s.atom, s.value, s.degree, s.derived) for s in again.statements],
                                 [(s.atom, s.value, s.degree, s.derived) for s in sd.statements])

    def test_class_units_the_pcm_fit_and_the_row_ids_are_those_of_the_given_encoding(self):
        w = common.work(0)
        given = w.systems["given"].encoding
        learned = w.systems["learned"].encoding
        self.assertEqual((learned.selected_ids, learned.derive_ids, learned.validate_ids),
                         (given.selected_ids, given.derive_ids, given.validate_ids))
        self.assertEqual(learned.fit.centers, given.fit.centers)
        ids = {r.row_id for r in w.reports}
        self.assertEqual(ids, set(given.derive_ids) & {r.row_id for r in w.world.report_rows})
        for name in ("o",):
            sd = w.systems[name]
            self.assertIsNone(sd.encoding)
            self.assertEqual(V.class_units_of(sd.units), V.class_units_of(given.units), name)
            self.assertEqual(sorted(a for a in sd.units if kind_of(a) != KIND_CLS), sorted(a for a in given.units if kind_of(a) != KIND_CLS))
        for sd in w.s_systems:
            self.assertEqual(V.class_units_of(sd.units), V.class_units_of(given.units))

    def test_the_identity_permutation_gives_the_learned_system(self):
        w = common.work(1)
        sources = sorted(w.context.support)
        d_s = {s: w.record["sources"][s]["d_s"] for s in sources}
        sup = V.permuted_support(sources, d_s, tuple(range(8)))
        sd = SystemData.from_units(V.system_units(w.systems["given"].encoding.units, w.reports, lambda r: sup[r.source],
                                                  w.context.vocabulary), w.context)
        self.assertEqual(sd.survival, w.systems["learned"].survival)

    def test_the_twenty_systems_of_arm_s_use_the_permutations_of_the_work(self):
        w = common.work(0)
        sources = sorted(w.context.support)
        d_s = {s: w.record["sources"][s]["d_s"] for s in sources}
        self.assertEqual(len(w.permutations), 20)
        self.assertEqual(len(w.s_systems), 20)
        self.assertEqual(w.permutations, V.permutations_of(dev_seed, 0))
        k = 7
        sup = V.permuted_support(sources, d_s, w.permutations[k])
        expected = SystemData.from_units(V.system_units(w.systems["given"].encoding.units, w.reports, lambda r: sup[r.source],
                                                        w.context.vocabulary), w.context)
        self.assertEqual(w.s_systems[k].survival, expected.survival)

    def test_arm_o_degrees_are_the_blame_left_out_degrees(self):
        w = common.work(0)
        deg = V.own_blame_degrees(w.reports, w.record)
        implicated = set(w.record["implicated_row_ids"])
        self.assertEqual(len(deg), len(w.reports))
        for r in w.reports:
            src = w.record["sources"][r.source]
            expect = F(src["n_s"] - src["c_s"] + (1 if r.row_id in implicated else 0), src["n_s"] + 1)
            self.assertEqual(deg[r.row_id], float(expect))
        # an implicated report gets a higher degree than the learned d_s of its source, a non-implicated one a lower degree
        self.assertTrue(implicated)
        for r in w.reports:
            d = float(w.record["sources"][r.source]["d_s"])
            self.assertTrue(deg[r.row_id] > d if r.row_id in implicated else deg[r.row_id] < d, r.row_id)


class Arms(unittest.TestCase):
    def test_relation_units_take_the_largest_degree_per_polarity_and_the_provenance_in_order(self):
        reports = [Rep("b2", "sb", R0, Channel.POS), Rep("a1", "sa", R0, Channel.POS), Rep("c3", "sc", R0, Channel.NEG),
                   Rep("d4", "sa", R1, Channel.NEG), Rep("e5", "sa", Atom("r9", ("x", "y")), Channel.POS)]
        deg = {"a1": 0.6, "b2": 0.9, "c3": 0.7, "d4": 0.55, "e5": 0.99}
        units = V.relation_units(reports, lambda r: deg[r.row_id], VOCAB)
        self.assertEqual(list(units), [R0, R1])  # the atom outside the vocabulary gets no unit
        self.assertEqual((units[R0].mu_pos.value, units[R0].mu_neg.value, units[R0].provenance), (0.9, 0.7, ("a1", "b2", "c3")))
        self.assertEqual((units[R1].mu_pos.value, units[R1].mu_neg.value), (0.0, 0.55))
        self.assertTrue(all(u.status is EpistemicStatus.OBSERVED for u in units.values()))

    def test_permuted_support_gives_source_i_the_degree_of_source_perm_i(self):
        sources = ["s0", "s1", "s2", "s3"]
        d_s = {"s0": F(1, 2), "s1": F(2, 3), "s2": F(3, 4), "s3": F(4, 5)}
        self.assertEqual(V.permuted_support(sources, d_s, (2, 0, 3, 1)), {"s0": 0.75, "s1": 0.5, "s2": 0.8, "s3": 2 / 3})
        with self.assertRaises(ValueError):
            V.permuted_support(sources, d_s, (0, 0, 1, 2))

    def test_own_blame_degrees_by_the_formula(self):
        record = {"sources": {"sa": {"n_s": 4, "c_s": 1, "d_s": F(4, 6)}, "sb": {"n_s": 0 + 2, "c_s": 0, "d_s": F(3, 4)}},
                  "implicated_row_ids": ("r1",)}
        reports = [Rep("r1", "sa", R0, Channel.POS), Rep("r2", "sa", R1, Channel.POS), Rep("r3", "sb", R0, Channel.NEG)]
        deg = V.own_blame_degrees(reports, record)
        self.assertEqual(deg, {"r1": float(F(4, 5)), "r2": float(F(3, 5)), "r3": float(F(2, 3))})

    def test_permutations_come_from_the_perm_role_of_the_runs_seeder(self):
        for d, k in ((0, 0), (0, 19), (3, 5), (49, 7)):
            expected = tuple(int(x) for x in np.random.Generator(np.random.PCG64(960000 + 20 * d + k)).permutation(8))
            self.assertEqual(V.permutation_of(dev_seed, d, k), expected)
        sd = seeder("c" * 64, "s" * 64)
        self.assertEqual(sd("perm", 20 * 3 + 5), seed("c" * 64, "s" * 64, "perm", 65))
        self.assertEqual(V.permutation_of(sd, 3, 5),
                         tuple(int(x) for x in np.random.Generator(np.random.PCG64(seed("c" * 64, "s" * 64, "perm", 65))).permutation(8)))
        perms = V.permutations_of(dev_seed, 2)
        self.assertEqual(len(perms), 20)
        self.assertTrue(all(sorted(p) == list(range(8)) for p in perms))
        self.assertEqual(len(set(perms)), 20)
        self.assertNotEqual(V.permutations_of(dev_seed, 3), perms)

    def test_the_counts_of_contested_statements_and_ties(self):
        surv = {(Channel.POS, R0): 0.9, (Channel.NEG, R0): 0.6,  # contested (T at 0.9)
                (Channel.POS, R1): 0.7, (Channel.NEG, R1): 0.7,  # a tie: no statement
                (Channel.POS, R2): 0.8,  # one channel: neither
                (Channel.NEG, Atom("c0", ("e00",))): 0.5, (Channel.POS, Atom("c0", ("e00",))): 0.5}  # a tie
        self.assertEqual(V.statement_counts(surv), {"n_contested": 1, "n_lost_to_ties": 2})
        self.assertEqual(V.statement_counts({}), {"n_contested": 0, "n_lost_to_ties": 0})


class CountsOnRealWorlds(unittest.TestCase):
    def test_the_counts_agree_with_the_statements_and_the_survival_map(self):
        w = common.work(0)
        for name in ("learned", "given", "o"):
            sd = w.systems[name]
            c = sd.counts
            atoms = {a for _, a in sd.survival}
            self.assertEqual(len(sd.statements) + c["n_lost_to_ties"], len(atoms), name)
            both = sum(1 for a in atoms if (Channel.POS, a) in sd.survival and (Channel.NEG, a) in sd.survival)
            self.assertEqual(c["n_contested"] + c["n_lost_to_ties"], both, name)
            self.assertGreater(c["n_contested"], 0, name)  # worlds at m = 4 have contested statements

    def test_the_size_document_carries_the_counts_without_truth(self):
        w = common.work(0)
        doc = pipeline.size_document(w)
        self.assertEqual(doc["contested"]["learned"], w.systems["learned"].counts)
        self.assertEqual(doc["contested"]["given"], w.systems["given"].counts)
        self.assertEqual(doc["arm_s"], {"n_permutations": 20, "n_defined": doc["arm_s"]["n_defined"]})
        self.assertTrue(0 <= doc["arm_s"]["n_defined"] <= 20)
        self.assertEqual(doc["m1"]["valid"], w.m1.valid)


class EstimatorInput(unittest.TestCase):
    """R1-18: the estimator receives only the class units of the encoding (and none for arm C)."""

    def test_the_estimator_is_called_with_class_units_only(self):
        world, ctx, enc = common.built(0)
        calls = []
        real = pipeline.estimate_support

        def spy(reports, units, rules, vocab, sources, *a, **k):
            calls.append(dict(units))
            return real(reports, units, rules, vocab, sources, *a, **k)

        with mock.patch.object(pipeline, "estimate_support", spy):
            pipeline.build_work(world, ctx, enc, draw=0, sd=dev_seed, m1=common.work(0).m1)
            m1 = pipeline.build_m1(930000, 940000, common.synthetic_build, lambda *a: (True, "", 10))
        self.assertTrue(m1.valid)
        self.assertEqual(len(calls), 3)  # the learned system, arm C, arm M1's learned system
        learned, arm_c, m1_units = calls
        self.assertTrue(learned and all(kind_of(a) == KIND_CLS for a in learned))
        self.assertTrue(any(kind_of(a) != KIND_CLS for a in enc.units))  # the encoding has relation units: they were not passed
        self.assertEqual(arm_c, {})
        self.assertTrue(m1_units and all(kind_of(a) == KIND_CLS for a in m1_units))

    def test_the_result_does_not_depend_on_the_relation_units_passed(self):
        w = common.work(0)
        from audit.v05.estimator import estimate_support

        ctx = w.context
        all_units = w.systems["given"].encoding.units
        _, rec_all = estimate_support(w.reports, all_units, ctx.rules, ctx.vocabulary, sorted(ctx.support))
        self.assertEqual(rec_all["sources"], w.record["sources"])
        self.assertEqual(rec_all["implicated_row_ids"], w.record["implicated_row_ids"])


class F5Levels(unittest.TestCase):
    def test_the_levels_are_the_grid_the_initial_degrees_and_the_next_double_above_each(self):
        initial = {("f1",): 0.5, ("f2",): 0.7, ("f3",): 0.8461538461538461, ("f4",): 1.0, ("f5",): 0.7}
        levels = C.f5_levels(initial)
        for alpha in C.ALPHAS:
            self.assertIn(alpha, levels)
        for t in (0.5, 0.7, 0.8461538461538461, 1.0):
            self.assertIn(t, levels)
            self.assertIn(math.nextafter(t, 2.0), levels)
        self.assertGreater(math.nextafter(1.0, 2.0), 1.0)
        self.assertEqual(len(levels), len(set(levels)))
        self.assertEqual(len(levels), len(set(C.ALPHAS) | {0.5, 0.7, 0.8461538461538461, 1.0} |
                                          {math.nextafter(t, 2.0) for t in (0.5, 0.7, 0.8461538461538461, 1.0)}))

    def test_f5_decodes_at_every_such_level_for_both_systems(self):
        w = common.work(0)
        seen = {"learned": set(), "given": set()}
        real = C.decode_encoding

        def spy(context, encoding):
            for name in seen:
                if encoding is w.systems[name].encoding:
                    seen[name].add(context.alpha)
            return real(context, encoding)

        with mock.patch.object(C, "decode_encoding", spy):
            ok, detail = C.f5_check(w)
        self.assertTrue(ok, detail)
        for name in ("learned", "given"):
            expected = set(C.f5_levels(w.systems[name].initial))
            self.assertEqual(seen[name], expected)
            ts = set(w.systems[name].initial.values())
            self.assertTrue(ts and all(t >= 0.5 for t in ts))
            self.assertTrue({math.nextafter(t, 2.0) for t in ts} <= seen[name])
            self.assertGreater(len(seen[name]), len(C.ALPHAS))

    def test_f5_sees_a_decoder_that_disagrees_only_at_the_next_double_above_an_initial_degree(self):
        w = common.work(0)
        ts = sorted(set(w.systems["learned"].initial.values()))
        reached = set(w.systems["learned"].survival.values())
        t = next(t for t in ts if t in reached)  # some fact survives at exactly t, so the strict cut above t differs from the cut at t
        above = math.nextafter(t, 2.0)
        real = C.decode_encoding

        def broken(context, encoding):
            if context.alpha == above and encoding is w.systems["learned"].encoding:
                # a decoder that treats the strict cut as a non-strict one: the facts of degree exactly t survive
                from dataclasses import replace

                return real(replace(context, alpha=t), encoding)
            return real(context, encoding)

        with mock.patch.object(C, "decode_encoding", broken):
            ok, detail = C.f5_check(w)
        self.assertFalse(ok)
        self.assertIn(f"alpha={above}", detail)


if __name__ == "__main__":
    unittest.main()
