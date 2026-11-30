"""v0.6 scores (PLAN D2.3 A and B): initial facts, the cut sweep and the max-min fixpoint on a toy and on a development
world. The toy is hand-made."""

import unittest
from unittest import mock

from audit.v04.diagnosis import StudyCheckError
from audit.v05.statements import survival_cut_sweep, survival_fixpoint
from audit.v06.scores import claim_scores, initial_facts
from tesaron.atoms import Atom
from tesaron.decoder.datalog import Literal, Rule
from tesaron.degrees import Membership
from tesaron.enums import Channel, ComputationalStatus, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tests.test_v06_common import dev_worlds

POS, NEG = Channel.POS, Channel.NEG
C0, C1 = Atom("c0", ("e0",)), Atom("c1", ("e0",))
R0, R0B, R1 = Atom("r0", ("e0", "e1")), Atom("r0", ("e1", "e0")), Atom("r1", ("e0", "e1"))
VOCAB = frozenset({C0, C1, R0, R0B, R1})
RULES = (Rule("R2", Literal("r1", ("X", "Y")), (Literal("c0", ("X",)), Literal("r0", ("X", "Y")))),)


def unit(atom, pos, neg, status=EpistemicStatus.OBSERVED):
    return MeaningUnit(atom, Membership(pos), Membership(neg), ("x",), status)


UNITS = {
    C0: unit(C0, 0.6, 0.0),
    C1: unit(C1, 0.8, 0.0, ComputationalStatus.NOT_COMPUTED),  # NOT_COMPUTED: no initial fact
    R0: unit(R0, 0.9, 0.0),
    R0B: unit(R0B, 0.0, 0.0),  # mu = 0 on both channels: no initial fact
}


class InitialFactsTests(unittest.TestCase):
    def test_zero_channels_and_not_computed_units_give_no_fact(self):
        self.assertEqual(initial_facts(UNITS, VOCAB), {(POS, C0): 0.6, (POS, R0): 0.9})

    def test_the_two_channels_are_independent(self):
        units = {R0: unit(R0, 0.0, 0.3)}
        self.assertEqual(initial_facts(units, VOCAB), {(NEG, R0): 0.3})
        units = {R0: unit(R0, 0.4, 0.3)}
        self.assertEqual(initial_facts(units, VOCAB), {(POS, R0): 0.4, (NEG, R0): 0.3})

    def test_atoms_outside_the_vocabulary_give_no_fact(self):
        self.assertEqual(initial_facts(UNITS, frozenset({C0})), {(POS, C0): 0.6})

    def test_the_belnap_threshold_interface_is_never_called(self):
        def boom(*a, **k):
            raise AssertionError("the Belnap interface or fact_degrees was called")

        import audit.v04.prestudy as P
        import tesaron.belnap as B
        import tesaron.belnap.interface as BI

        patches = [mock.patch.object(P, "fact_degrees", boom), mock.patch.object(P, "interface_facts", boom),
                   mock.patch.object(B, "interface_facts", boom), mock.patch.object(BI, "interface_facts", boom)]
        for p in patches:
            p.start()
        try:
            facts = initial_facts(UNITS, VOCAB)
            scores = claim_scores(facts, RULES, VOCAB)
        finally:
            for p in patches:
                p.stop()
        self.assertEqual(set(scores), {(POS, C0), (POS, R0), (POS, R1)})


class ClaimScoresTests(unittest.TestCase):
    def test_toy_scores_are_the_max_min_survival(self):
        scores = claim_scores(initial_facts(UNITS, VOCAB), RULES, VOCAB)
        self.assertEqual(scores, {(POS, C0): 0.6, (POS, R0): 0.9, (POS, R1): 0.6})  # the head is the min of its premises

    def test_a_derived_claim_keeps_its_best_way(self):
        units = {**UNITS, R1: unit(R1, 0.7, 0.0)}  # a direct report of 0.7 beats the derivation's 0.6
        self.assertEqual(claim_scores(initial_facts(units, VOCAB), RULES, VOCAB)[(POS, R1)], 0.7)

    def test_the_scores_are_unthresholded(self):
        units = {C0: unit(C0, 0.02, 0.0), R0: unit(R0, 0.9, 0.0)}
        scores = claim_scores(initial_facts(units, VOCAB), RULES, VOCAB)
        self.assertEqual(scores[(POS, R1)], 0.02)  # far below the 0.50 emission floor, still a claim

    def test_empty_evidence_has_no_claim(self):
        self.assertEqual(claim_scores({}, RULES, VOCAB), {})

    def test_a_disagreement_between_the_two_methods_stops(self):
        with mock.patch("audit.v06.scores.survival_fixpoint", return_value={(POS, C0): 0.5}):
            with self.assertRaises(StudyCheckError):
                claim_scores(initial_facts(UNITS, VOCAB), RULES, VOCAB)

    def test_sweep_equals_fixpoint_on_a_development_world(self):
        _, _, _, _, inp = dev_worlds(1)[0]
        from audit.v06.units import relation_units

        support = {s: 0.5 + 0.05 * k for k, s in enumerate(inp.sources)}
        units = {**inp.class_units, **relation_units(inp.reports, support, inp.vocab)}
        facts = initial_facts(units, inp.vocab)
        by_sweep = survival_cut_sweep(facts, inp.rules, inp.vocab)
        by_fix = survival_fixpoint(facts, inp.rules, inp.vocab)
        self.assertEqual(by_sweep, by_fix)
        self.assertEqual(claim_scores(facts, inp.rules, inp.vocab), by_sweep)
        self.assertTrue(by_sweep and all(v > 0 for v in by_sweep.values()))


if __name__ == "__main__":
    unittest.main()
