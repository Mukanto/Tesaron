"""v0.5: the estimator of S-12 on hand-built evidence and on real development worlds (seeds 930000+, never 850000+)."""

import inspect
import unittest
from dataclasses import replace
from fractions import Fraction as F

from audit.v04.diagnosis import StudyCheckError
from audit.v05 import estimator as E
from audit.v05.worlds import build_v05, check_valid_v05
from tesaron.atoms import Atom
from tesaron.decoder.datalog import Literal, Rule
from tesaron.degrees import Membership
from tesaron.encoder import encode
from tesaron.enums import Channel, ComputationalStatus, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tesaron.worlds import ReportRow

POS, NEG = Channel.POS, Channel.NEG
R12, C1_2, C0_1 = Atom("r0", ("e1", "e2")), Atom("c1", ("e2",)), Atom("c0", ("e1",))
VOCAB = frozenset({R12, C1_2, C0_1, Atom("r0", ("e2", "e1"))})
# NEG c1(Y) <- POS r0(X, Y): a relation report that denies a class atom
RULES = (Rule("RX", Literal("c1", ("Y",), NEG), (Literal("r0", ("X", "Y")),)),)
SOURCES = ("s1", "s2", "s3")


def rep(i, source, atom, pol):
    return ReportRow(f"r{i:03d}", source, atom, pol)


def class_unit(atom, mu, status=EpistemicStatus.OBSERVED):
    return MeaningUnit(atom, Membership(mu), Membership(0.0), ("f",), status)


def estimate(reports, units=None, rules=(), vocab=VOCAB, method="cone"):
    return E.estimate_support(reports, units or {}, rules, vocab, SOURCES, method=method)


class HandBuiltTests(unittest.TestCase):
    def both(self, *args, **kw):
        a = estimate(*args, method="cone", **kw)
        b = estimate(*args, method="brute", **kw)
        self.assertEqual(a, b)
        return a

    def test_a_direct_conflict_blames_both_single_reports(self):
        support, rec = self.both([rep(1, "s1", R12, POS), rep(2, "s2", R12, NEG)])
        self.assertEqual(rec["implicated_row_ids"], ("r001", "r002"))
        self.assertEqual(rec["n_conflict_atoms"], 1)
        self.assertEqual(rec["sources"]["s1"]["c_s"], 1)
        self.assertEqual(rec["sources"]["s1"]["d_s"], F(1, 3))
        self.assertEqual(rec["sources"]["s2"]["d_s"], F(1, 3))
        self.assertEqual(rec["sources"]["s3"]["d_s"], F(1, 2))  # no report: 1/2
        self.assertEqual(support["s1"], Membership(1 / 3))
        self.assertEqual(support["s3"], Membership(0.5))

    def test_a_backed_report_is_not_blamed(self):
        reports = [rep(1, "s1", R12, POS), rep(2, "s3", R12, POS), rep(3, "s2", R12, NEG)]
        _, rec = self.both(reports)
        self.assertEqual(rec["implicated_row_ids"], ("r003",))
        self.assertEqual(rec["sources"]["s1"]["c_s"], 0)
        self.assertEqual(rec["sources"]["s3"]["c_s"], 0)
        self.assertEqual(rec["sources"]["s2"]["c_s"], 1)
        self.assertEqual(rec["sources"]["s1"]["d_s"], F(2, 3))  # (1 - 0 + 1) / (1 + 2)
        self.assertEqual(rec["n_singly_supplied"], 1)  # the NEG report only

    def test_a_class_fact_anchors_the_conflict_so_only_the_relation_report_is_blamed(self):
        units = {C1_2: class_unit(C1_2, 0.9)}
        support, rec = self.both([rep(1, "s1", R12, POS)], units, RULES)
        self.assertEqual(rec["implicated_row_ids"], ("r001",))
        self.assertEqual(rec["n_conflict_atoms"], 1)
        self.assertEqual(rec["sources"]["s1"]["d_s"], F(1, 3))
        self.assertEqual(rec["n_singly_supplied"], 2)  # the report and the class fact

    def test_a_class_fact_at_exactly_alpha_e_counts(self):
        units = {C1_2: class_unit(C1_2, 0.7)}
        _, rec = self.both([rep(1, "s1", R12, POS)], units, RULES)
        self.assertEqual(rec["implicated_row_ids"], ("r001",))

    def test_class_units_below_alpha_e_or_not_computed_give_no_facts(self):
        for unit in (class_unit(C1_2, 0.69), class_unit(C1_2, 0.99, ComputationalStatus.NOT_COMPUTED)):
            _, rec = self.both([rep(1, "s1", R12, POS)], {C1_2: unit}, RULES)
            self.assertEqual(rec["implicated_row_ids"], ())
            self.assertEqual(rec["n_conflict_atoms"], 0)
            self.assertEqual(rec["n_singly_supplied"], 1)
            self.assertEqual(rec["sources"]["s1"]["d_s"], F(2, 3))

    def test_no_conflict_no_blame(self):
        _, rec = self.both([rep(1, "s1", R12, POS), rep(2, "s2", Atom("r0", ("e2", "e1")), NEG)])
        self.assertEqual(rec["implicated_row_ids"], ())

    def test_laplace_values(self):
        # s1 gives 4 reports on distinct atoms, one of them in a conflict with s2 -> n = 4, c = 1: d = 4/6
        atoms = [Atom("r0", ("e1", f"x{i}")) for i in range(4)]
        reports = [rep(i, "s1", a, POS) for i, a in enumerate(atoms)] + [rep(9, "s2", atoms[0], NEG)]
        vocab = frozenset(atoms)
        support, rec = estimate(reports, vocab=vocab)
        self.assertEqual(rec["sources"]["s1"]["n_s"], 4)
        self.assertEqual(rec["sources"]["s1"]["c_s"], 1)
        self.assertEqual(rec["sources"]["s1"]["d_s"], F(2, 3))
        self.assertEqual(rec["sources"]["s2"]["d_s"], F(1, 3))
        self.assertEqual(rec["sources"]["s3"]["d_s"], F(1, 2))  # n = 0
        self.assertEqual(support["s1"].value, float(F(2, 3)))
        self.assertIsInstance(support["s1"], Membership)

    def test_exact_fractions_in_the_record(self):
        _, rec = estimate([rep(1, "s1", R12, POS)])
        self.assertIsInstance(rec["sources"]["s1"]["d_s"], F)

    def test_a_source_outside_sources_is_refused(self):
        with self.assertRaises(ValueError):
            estimate([rep(1, "zz", R12, POS)])

    def test_the_signature_has_no_world_or_truth_parameter(self):
        names = list(inspect.signature(E.estimate_support).parameters)
        self.assertEqual(names[:6], ["derive_reports", "units", "rules", "vocab", "sources", "alpha_e"])
        for name in names:
            for banned in ("world", "truth", "reliab", "support", "validate", "base"):
                self.assertNotIn(banned, name)
        self.assertEqual(inspect.signature(E.estimate_support).parameters["alpha_e"].default, 0.7)


def dev_world(seed, m):
    world, ctx, enc = build_v05(seed, seed + 10000, m)
    assert check_valid_v05(world, ctx, enc)[0]
    return world, ctx, enc


class RealWorldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = [dev_world(930000, 3), dev_world(930001, 3), dev_world(930002, 3), dev_world(930000, 5)]

    def estimate(self, world, ctx, enc, **kw):
        return E.estimate_support(E.derive_reports_of(world, enc), enc.units, ctx.rules, ctx.vocabulary,
                                  sorted(ctx.support), **kw)

    def test_cone_equals_brute_force_on_real_development_worlds(self):
        nonempty = 0
        for world, ctx, enc in self.cases:
            a = self.estimate(world, ctx, enc, method="cone")
            b = self.estimate(world, ctx, enc, method="brute")
            self.assertEqual(a, b)
            nonempty += bool(a[1]["implicated_row_ids"])
        self.assertGreaterEqual(nonempty, 3)  # the check is not vacuous

    def test_estimator_output_does_not_depend_on_the_given_support(self):
        world, ctx, enc = self.cases[0]
        other = {s: Membership(round(0.97 - 0.05 * i, 2)) for i, s in enumerate(sorted(ctx.support))}
        self.assertNotEqual(other, ctx.support)
        ctx2 = replace(ctx, support=other)
        enc2 = encode(world, ctx2)
        self.assertEqual(enc2.derive_ids, enc.derive_ids)
        self.assertNotEqual({a: (u.mu_pos, u.mu_neg) for a, u in enc2.units.items()},
                            {a: (u.mu_pos, u.mu_neg) for a, u in enc.units.items()})  # the relation degrees do differ
        self.assertEqual(self.estimate(world, ctx, enc), self.estimate(world, ctx2, enc2))

    def test_derive_reports_are_the_derive_rows(self):
        world, ctx, enc = self.cases[0]
        reports = E.derive_reports_of(world, enc)
        self.assertEqual([r.row_id for r in reports], sorted(r.row_id for r in reports))
        self.assertTrue(set(r.row_id for r in reports) <= set(enc.derive_ids))
        self.assertTrue(all(r.atom in ctx.vocabulary for r in reports))

    def test_reencoding_identities_hold_and_relation_degrees_follow_the_estimate(self):
        for world, ctx, enc in self.cases[:3]:
            support, rec = self.estimate(world, ctx, enc)
            learned = E.reencode(world, ctx, enc, support)
            self.assertEqual(learned.selected_ids, enc.selected_ids)
            self.assertEqual(learned.fit.centers, enc.fit.centers)
            rows = {r.row_id: r for r in world.report_rows}
            for atom, unit in learned.units.items():
                if atom.pred.startswith("c"):
                    self.assertEqual(unit, enc.units[atom])
                    continue
                for ch, mu in ((POS, unit.mu_pos), (NEG, unit.mu_neg)):
                    ds = [support[rows[rid].source].value for rid in unit.provenance if rows[rid].polarity is ch]
                    self.assertEqual(mu.value, max(ds, default=0.0))  # A-2: max over the reporting sources

    def test_a_changed_split_is_caught(self):
        world, ctx, enc = self.cases[0]
        support, _ = self.estimate(world, ctx, enc)
        E.reencode(world, ctx, enc, support)  # passes
        for bad in (replace(enc, derive_ids=tuple(reversed(enc.derive_ids))),
                    replace(enc, validate_ids=tuple(reversed(enc.validate_ids))),
                    replace(enc, selected_ids=enc.selected_ids[1:]),
                    replace(enc, fit=replace(enc.fit, n_iter=enc.fit.n_iter + 1)),
                    replace(enc, fit=replace(enc.fit, centers=tuple(reversed(enc.fit.centers))))):
            with self.assertRaises(StudyCheckError):
                E.reencode(world, ctx, bad, support)

    def test_a_changed_class_unit_is_caught(self):
        world, ctx, enc = self.cases[0]
        support, _ = self.estimate(world, ctx, enc)
        atom = next(a for a in enc.units if a.pred.startswith("c"))
        units = dict(enc.units)
        u = units[atom]
        units[atom] = replace(u, mu_pos=Membership(1.0 if u.mu_pos.value < 0.999 else 0.5))
        with self.assertRaises(StudyCheckError):
            E.reencode(world, ctx, replace(enc, units=units), support)

    def test_support_with_other_source_names_is_refused(self):
        world, ctx, enc = self.cases[0]
        with self.assertRaises(StudyCheckError):
            E.reencode(world, ctx, enc, {"zz": Membership(0.5)})


if __name__ == "__main__":
    unittest.main()
