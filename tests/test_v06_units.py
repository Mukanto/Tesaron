"""v0.6 units: the relation units reproduce the encoder's relation block exactly; the class units are the shared ones."""

import unittest
from dataclasses import replace

from audit.v04.diagnosis import KIND_CLS, KIND_REL, kind_of
from audit.v06.units import class_units, relation_units
from tesaron.atoms import Atom
from tesaron.degrees import Membership
from tesaron.encoder import encode
from tesaron.enums import Channel, EpistemicStatus
from tesaron.worlds import ReportRow
from tests.test_v06_common import dev_worlds


class UnitFidelityTests(unittest.TestCase):
    def test_relation_units_equal_the_encoders_for_a_given_support(self):
        for i, world, ctx, enc, inp in dev_worlds(2):
            for variant in range(2):
                values = {s: round(0.55 + 0.04 * ((k * 3 + variant * 5) % 11), 4) for k, s in enumerate(inp.sources)}
                for as_membership in (False, True):
                    support = {s: (Membership(v) if as_membership else v) for s, v in values.items()}
                    ours = relation_units(inp.reports, support, inp.vocab)
                    theirs = encode(world, replace(ctx, support={s: Membership(v) for s, v in values.items()})).units
                    rel_theirs = {a: u for a, u in theirs.items() if kind_of(a) == KIND_REL}
                    self.assertEqual(list(ours), list(rel_theirs), f"world {i}: the atoms differ")
                    for atom in ours:
                        a, b = ours[atom], rel_theirs[atom]
                        self.assertEqual(a.mu_pos, b.mu_pos)
                        self.assertEqual(a.mu_neg, b.mu_neg)
                        self.assertEqual(a.provenance, b.provenance)
                        self.assertEqual(a.status, b.status)
                        self.assertEqual(a, b)

    def test_class_units_are_the_class_units_of_the_shared_encoding(self):
        for _, _, _, enc, inp in dev_worlds(2):
            self.assertTrue(inp.class_units)
            self.assertTrue(all(kind_of(a) == KIND_CLS for a in inp.class_units))
            self.assertEqual(inp.class_units, class_units(enc))
            self.assertEqual(set(inp.class_units), {a for a in enc.units if kind_of(a) == KIND_CLS})

    def test_toy_max_over_reporters_and_missing_channel(self):
        a, b = Atom("r0", ("e0", "e1")), Atom("r0", ("e1", "e0"))
        rows = [ReportRow("r0001", "s0", a, Channel.POS), ReportRow("r0002", "s1", a, Channel.POS),
                ReportRow("r0000", "s2", a, Channel.NEG), ReportRow("r0003", "s0", b, Channel.NEG)]
        vocab = frozenset({a, b})
        units = relation_units(rows, {"s0": 0.6, "s1": 0.9, "s2": 0.7}, vocab)
        self.assertEqual(list(units), [a, b])
        self.assertEqual((units[a].mu_pos.value, units[a].mu_neg.value), (0.9, 0.7))
        self.assertEqual((units[b].mu_pos.value, units[b].mu_neg.value), (0.0, 0.6))  # no report: the identity 0
        self.assertEqual(units[a].provenance, ("r0000", "r0001", "r0002"))
        self.assertTrue(all(u.status is EpistemicStatus.OBSERVED for u in units.values()))
        self.assertEqual(relation_units(rows, {"s0": 0.6, "s1": 0.9, "s2": 0.7}, frozenset({b})).keys(), {b})


if __name__ == "__main__":
    unittest.main()
