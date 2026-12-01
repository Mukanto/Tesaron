"""Sealed eligibility (milestone 1d, part 2): labelling and eligibility logic on toy worlds with their own truth, and the output
allowlist. No generator world is run here and no eligibility number is read anywhere in the v0.6 tests."""

import unittest
from unittest import mock

from audit.v06 import sealed_eligibility as S
from audit.v06.allowlist import OutputRefused
from audit.v06.outer import WorldInputs
from audit.v06.sealed_labels import SealedLabels
from tesaron.atoms import Atom, build_vocabulary
from tesaron.decoder.datalog import Literal, Rule
from tesaron.degrees import Membership
from tesaron.enums import Channel, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tesaron.worlds import ReportRow

POS, NEG = Channel.POS, Channel.NEG
ENT = tuple(f"e{k}" for k in range(4))
VOCAB = build_vocabulary(ENT, 2, 3)


def a(pred, *args):
    return Atom(pred, tuple(args))


R3 = Rule("R3", Literal("r1", ("Y", "X"), POS), (Literal("r0", ("X", "Y"), POS),))
R6 = Rule("R6", Literal("c1", ("X",), NEG), (Literal("c0", ("X",), POS),))


class ToyWorld:
    """A stand-in with its own truth: only `truth(atom)` is read."""

    def __init__(self, true_atoms):
        self.true_atoms = set(true_atoms)

    def truth(self, atom):
        return atom in self.true_atoms


def unit(atom):
    return MeaningUnit(atom, Membership(0.9), Membership(0.0), ("f",), EpistemicStatus.OBSERVED)


def toy_inputs(reports):
    cu = {x: unit(x) for x in (a("c0", "e0"), a("c0", "e1"))}
    return WorldInputs(reports=tuple(reports), class_units=cu, rules=(R3, R6), vocab=VOCAB, sources=("s0", "s1"))


def rep(n, source, atom, pol=POS):
    return ReportRow(f"r{n:04d}", source, atom, pol)


class LabelTests(unittest.TestCase):
    def test_positive_claims_are_correct_iff_true_and_negative_iff_false(self):
        world = ToyWorld({a("r0", "e0", "e1"), a("c0", "e0")})
        claims = [(POS, a("r0", "e0", "e1")), (NEG, a("r0", "e0", "e1")), (POS, a("r0", "e1", "e0")),
                  (NEG, a("r0", "e1", "e0")), (POS, a("c0", "e0")), (NEG, a("c0", "e1"))]
        self.assertEqual(SealedLabels(world).claim_labels(claims), dict(zip(claims, [True, False, False, True, True, True])))

    def test_labels_do_not_depend_on_anything_but_the_truth(self):
        world = ToyWorld(set())
        self.assertEqual(SealedLabels(world).claim_labels([(POS, a("c0", "e0"))]), {(POS, a("c0", "e0")): False})

    def test_the_vectorized_reads_agree_with_the_dictionary_read(self):
        world = ToyWorld({a("r0", "e0", "e1"), a("c0", "e0")})
        labels = SealedLabels(world)
        claims = [(POS, a("r0", "e0", "e1")), (NEG, a("r0", "e0", "e1")), (POS, a("r0", "e1", "e0")), (NEG, a("r0", "e1", "e0")),
                  (POS, a("c0", "e0")), (NEG, a("c0", "e1"))]
        self.assertEqual(labels.claim_correct_array(claims).tolist(), [labels.claim_labels(claims)[c] for c in claims])
        self.assertEqual(labels.class_truth([a("c0", "e0"), a("c0", "e1")]).tolist(), [True, False])
        reports = [rep(1, "s0", a("r0", "e0", "e1")), rep(2, "s0", a("r0", "e0", "e1"), NEG), rep(3, "s1", a("r0", "e1", "e0"), NEG)]
        self.assertEqual(labels.report_wrong(reports).tolist(), [False, True, False])  # a wrong report is an incorrect claim
        self.assertEqual(labels.report_wrong([]).tolist(), [])

    def test_the_interface_never_shows_or_serializes_its_world(self):
        import pickle

        labels = SealedLabels(ToyWorld({a("c0", "e0")}))
        self.assertEqual(repr(labels), "SealedLabels()")
        with self.assertRaises(TypeError):
            pickle.dumps(labels)


class FoldFailureTests(unittest.TestCase):
    def test_each_component_needs_a_correct_and_a_wrong_claim(self):
        groups = {"x1": "OC", "x2": "OC", "x3": "OR", "x4": "OR", "x5": "D", "x6": "D"}
        ok = {"x1": True, "x2": False, "x3": True, "x4": False, "x5": False, "x6": True}
        self.assertEqual(S.fold_failures(groups, ok), set())
        self.assertEqual(S.fold_failures(groups, {**ok, "x2": True}), {"OC"})  # no wrong claim in OC
        self.assertEqual(S.fold_failures(groups, {**ok, "x3": False}), {"OR"})  # no correct claim in OR
        self.assertEqual(S.fold_failures(groups, {**ok, "x5": True}), {"D"})
        self.assertEqual(S.fold_failures(groups, {k: True for k in ok}), {"OC", "OR", "D"})

    def test_an_empty_component_fails(self):
        groups = {"x1": "OC", "x2": "OC", "x3": "D", "x4": "D"}
        labels = {"x1": True, "x2": False, "x3": True, "x4": False}
        self.assertEqual(S.fold_failures(groups, labels), {"OR"})


class WorldEligibilityTests(unittest.TestCase):
    """Two folds by a hand-made assignment; the toy truth makes OC and D hold both kinds of claim in every fold."""

    TRUE = {a("c0", "e0"), a("r0", "e0", "e1"), a("r0", "e1", "e2"), a("c1", "e1")}  # c0(e1) false, c1(e0) false, c1(e1) true
    ASG = {a("r0", "e0", "e1"): 0, a("r0", "e2", "e3"): 0, a("r0", "e1", "e2"): 1, a("r0", "e3", "e0"): 1}

    def run_toy(self, reports, truth=None):
        world = ToyWorld(self.TRUE if truth is None else truth)
        with mock.patch.object(S, "split_relation_atoms_balanced", lambda vocab, seed, n: self.ASG):
            return S.world_eligibility(world, toy_inputs(reports), 2, 0)

    def test_a_fold_without_a_wrong_observed_relation_claim_fails_or_in_that_world(self):
        reports = [rep(1, "s0", a("r0", "e0", "e1")), rep(2, "s1", a("r0", "e2", "e3")),  # fold 0: one true, one false
                   rep(3, "s0", a("r0", "e1", "e2"))]  # fold 1: only a true one
        self.assertEqual(self.run_toy(reports), {"OR"})

    def test_a_world_is_eligible_when_every_fold_is_eligible(self):
        reports = [rep(1, "s0", a("r0", "e0", "e1")), rep(2, "s1", a("r0", "e2", "e3")),
                   rep(3, "s0", a("r0", "e1", "e2")), rep(4, "s1", a("r0", "e3", "e0"))]  # fold 1: true and false
        self.assertEqual(self.run_toy(reports), set())

    def test_a_component_failing_in_one_fold_only_still_fails_the_world(self):
        reports = [rep(1, "s0", a("r0", "e0", "e1")), rep(2, "s1", a("r0", "e2", "e3")),
                   rep(3, "s0", a("r0", "e1", "e2")), rep(4, "s1", a("r0", "e3", "e0"))]
        # a truth where the fold-1 reports are both true: OR fails in fold 1 only
        truth = self.TRUE | {a("r0", "e3", "e0")}
        self.assertEqual(self.run_toy(reports, truth), {"OR"})

    def test_oc_fails_when_every_observed_class_claim_has_the_same_label(self):
        reports = [rep(1, "s0", a("r0", "e0", "e1")), rep(2, "s1", a("r0", "e2", "e3")),
                   rep(3, "s0", a("r0", "e1", "e2")), rep(4, "s1", a("r0", "e3", "e0"))]
        self.assertIn("OC", self.run_toy(reports, self.TRUE | {a("c0", "e1")}))  # both class claims true: no wrong claim

    def test_the_claim_set_is_the_fold_universe_not_the_whole_world(self):
        # fold 1 has no report on e2->e3 or e0->e1: its OR claims are only its own reports' claims
        seen = []
        real = S.assign_groups

        def spy(universe, class_units, eval_reports):
            seen.append({r.atom for r in eval_reports})
            return real(universe, class_units, eval_reports)

        reports = [rep(1, "s0", a("r0", "e0", "e1")), rep(3, "s0", a("r0", "e1", "e2"))]
        with mock.patch.object(S, "assign_groups", spy):
            self.run_toy(reports)
        self.assertEqual(seen, [{a("r0", "e0", "e1")}, {a("r0", "e1", "e2")}])


class OutputLayerTests(unittest.TestCase):
    GOOD = {"study": "sealed_eligibility", "grid_F": [2, 3], "n_valid": 2,
            "per_F": {"2": {"n_worlds": 2, "n_eligible_worlds": 1, "eligibility_rate": 0.5,
                            "failed_worlds_by_component": {"OC": 0, "OR": 1, "D": 0}}}}

    def test_the_allowed_shape_passes(self):
        S.validate_output(self.GOOD)

    def test_counts_of_labels_and_identities_are_refused(self):
        for key in ("n_correct", "n_wrong", "correct", "per_fold", "labels", "claims", "atoms", "n_correct_by_component"):
            bad = {"per_F": {"2": {"n_worlds": 2, key: 5}}}
            with self.assertRaises(OutputRefused, msg=key):
                S.validate_output(bad)
        with self.assertRaises(OutputRefused):
            S.validate_output({"per_F": {"2": {"failed_worlds_by_component": {"OC": [[1, "c0(e00)"]]}}}})
        with self.assertRaises(OutputRefused):
            S.validate_output({"per_F": {"2": {"failed_worlds_by_component": {"OC": ["r0001"]}}}})

    def test_the_allowlist_has_no_label_count_key(self):
        for key in S.ALLOWED_KEYS:
            self.assertFalse(any(w in key for w in ("correct", "wrong", "label", "claim", "atom", "auc")), key)

    def test_quick_output_is_refused_under_prereg_and_run_before_anything_runs(self):
        import contextlib
        import io

        for folder in ("prereg", "run"):
            out = S.ROOT / folder / "v06_sealed_quick_refused_test.json"
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(S.main(["--quick", "--out", str(out)]), 2)
            self.assertFalse(out.exists())
            self.assertIn("prereg/ or run/", err.getvalue())


if __name__ == "__main__":
    unittest.main()
