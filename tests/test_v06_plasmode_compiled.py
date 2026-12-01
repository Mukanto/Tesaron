"""Compiled max-min evaluation (label-free): equal to the frozen fixpoint EXACTLY on toy structures and, with constant or random
supports, on development worlds; the claim set equals the one of `evaluate_pass`; universe invariance; c_s <= M_s on development
worlds (the blame opportunity pool, built from the reporting structure and the real S-12 only). No label is read and no AUC is
computed on a development world here."""

import unittest

import numpy as np

from audit.v05.estimator import ALPHA_E, _evidence
from audit.v06.estimate import learn_support
from audit.v06.folds import fold_reports_balanced, split_relation_atoms_balanced
from audit.v06.plasmode import compiled as CP
from audit.v06.plasmode.errors import PlasmodeError
from audit.v06.seeds import dev_seeds
from audit.v06.universe import evaluate_pass
from tesaron.decoder.datalog import Literal, Rule
from tesaron.enums import Channel
from tests.test_v06_common import dev_worlds
from tests.test_v06_plasmode_common import VOCAB, toy_world

POS = Channel.POS


def fold_split(inputs, split_seed, n_folds=4):
    assignment = split_relation_atoms_balanced(inputs.vocab, split_seed, n_folds)
    return assignment, fold_reports_balanced(inputs.reports, assignment, n_folds)


class ToyCompiledTests(unittest.TestCase):
    def test_equal_to_the_frozen_fixpoint_at_random_degrees(self):
        _, inputs = toy_world(0)
        _, folds = fold_split(inputs, 5)
        rng = np.random.default_rng(1)
        for f in range(4):
            c = CP.compile_fold(inputs.class_units, folds[f], inputs.rules, inputs.vocab, inputs.sources)
            class_deg = rng.uniform(0.01, 1.0, len(c.class_atoms))
            sd = rng.uniform(0.2, 1.0, (len(inputs.sources), 12))
            scores = CP.evaluate(c, class_deg, sd)
            cu = CP.reassigned_class_units(inputs.class_units, c.class_atoms, class_deg)
            for col in range(12):
                frozen = CP.frozen_scores(cu, folds[f], dict(zip(inputs.sources, sd[:, col].tolist())), inputs.rules,
                                          inputs.vocab)
                CP.assert_equal_frozen(c, scores[:, col], frozen)  # raises on a mismatch

    def test_a_per_column_class_matrix_equals_one_column_at_a_time(self):
        _, inputs = toy_world(1)
        _, folds = fold_split(inputs, 5)
        c = CP.compile_fold(inputs.class_units, folds[0], inputs.rules, inputs.vocab, inputs.sources)
        rng = np.random.default_rng(2)
        cd = rng.uniform(0.01, 1.0, (len(c.class_atoms), 5))
        sd = rng.uniform(0.2, 1.0, (len(inputs.sources), 5))
        both = CP.evaluate(c, cd, sd)
        for j in range(5):
            self.assertTrue(np.array_equal(both[:, j], CP.evaluate(c, cd[:, j], sd[:, j:j + 1])[:, 0]))

    def test_the_claim_set_is_the_frozen_universe_for_every_support(self):
        _, inputs = toy_world(2)
        _, folds = fold_split(inputs, 5)
        for f in range(4):
            c = CP.compile_fold(inputs.class_units, folds[f], inputs.rules, inputs.vocab, inputs.sources)
            for v in (0.05, 0.5, 1.0):
                sup = {s: v for s in inputs.sources}
                universe = set(evaluate_pass(inputs.class_units, folds[f], {"a": sup}, inputs.rules, inputs.vocab)["a"])
                self.assertEqual(universe, set(c.claims))

    def test_every_score_is_positive_and_claims_are_sorted(self):
        _, inputs = toy_world(3)
        _, folds = fold_split(inputs, 5)
        c = CP.compile_fold(inputs.class_units, folds[1], inputs.rules, inputs.vocab, inputs.sources)
        rng = np.random.default_rng(3)
        scores = CP.evaluate(c, rng.uniform(0.01, 1, len(c.class_atoms)), rng.uniform(0.1, 1, (4, 9)))
        self.assertTrue(np.all(scores > 0.0))
        self.assertEqual(list(c.claims), sorted(c.claims))

    def test_a_rule_with_an_empty_body_is_refused(self):
        _, inputs = toy_world(0)
        bad = inputs.rules + (Rule("R9", Literal("c0", ("e0",), POS), ()),)
        with self.assertRaises(PlasmodeError):
            CP.compile_fold(inputs.class_units, (), bad, VOCAB, inputs.sources)

    def test_the_guard_detects_a_difference(self):
        _, inputs = toy_world(0)
        _, folds = fold_split(inputs, 5)
        c = CP.compile_fold(inputs.class_units, folds[0], inputs.rules, inputs.vocab, inputs.sources)
        cd = np.full(len(c.class_atoms), 0.5)
        sd = np.full((4, 1), 0.7)
        scores = CP.evaluate(c, cd, sd)
        cu = CP.reassigned_class_units(inputs.class_units, c.class_atoms, cd)
        frozen = CP.frozen_scores(cu, folds[0], {s: 0.7 for s in inputs.sources}, inputs.rules, inputs.vocab)
        CP.assert_equal_frozen(c, scores[:, 0], frozen)
        tampered = scores[:, 0].copy()
        tampered[0] = np.nextafter(tampered[0], 2.0)
        with self.assertRaises(CP.CompiledMismatch):
            CP.assert_equal_frozen(c, tampered, frozen)


class DevelopmentWorldTests(unittest.TestCase):
    """Label-free properties on development worlds 0 and 1 (m = 4, omega = 1.00, F = 4)."""

    @classmethod
    def setUpClass(cls):
        cls.worlds = dev_worlds(2, 1.0)

    def test_compiled_equals_the_frozen_fixpoint_with_constant_and_random_supports(self):
        rng = np.random.default_rng(4)
        for i, _, _, _, inp in self.worlds:
            _, folds = fold_split(inp, dev_seeds(i)[2])
            for f in range(4):
                c = CP.compile_fold(inp.class_units, folds[f], inp.rules, inp.vocab, inp.sources)  # also asserts the universe
                class_deg = np.array([inp.class_units[a].mu_pos.value for a in c.class_atoms])
                sd = np.concatenate([np.full((8, 1), 1.0), np.full((8, 1), 0.3), rng.uniform(0.2, 1.0, (8, 3))], axis=1)
                class_rand = rng.uniform(0.01, 1.0, len(c.class_atoms))
                for cd in (class_deg, class_rand):
                    scores = CP.evaluate(c, cd, sd)
                    cu = CP.reassigned_class_units(inp.class_units, c.class_atoms, cd)
                    for col in range(sd.shape[1]):
                        sup = dict(zip(inp.sources, sd[:, col].tolist()))
                        CP.assert_equal_frozen(c, scores[:, col], CP.frozen_scores(cu, folds[f], sup, inp.rules, inp.vocab))

    def test_universe_invariance_the_claim_set_does_not_depend_on_the_support(self):
        for i, _, _, _, inp in self.worlds:
            _, folds = fold_split(inp, dev_seeds(i)[2])
            c = CP.compile_fold(inp.class_units, folds[0], inp.rules, inp.vocab, inp.sources)
            for lo in (0.01, 0.7):
                sup = {s: lo for s in inp.sources}
                self.assertEqual(set(evaluate_pass(inp.class_units, folds[0], {"a": sup}, inp.rules, inp.vocab)["a"]),
                                 set(c.claims))

    def test_blame_opportunities_contain_the_implicated_reports(self):
        for i, _, _, _, inp in self.worlds:
            assignment, _ = fold_split(inp, dev_seeds(i)[2])
            for f in range(4):
                training = tuple(r for r in inp.reports if assignment[r.atom] != f)
                _, rec = learn_support(training, inp.class_units, inp.rules, inp.vocab, inp.sources)
                supply, _ = _evidence(training, inp.class_units, ALPHA_E)
                opp = [r for r in training if supply[(r.polarity, r.atom)] == 1]
                M_s = {s: sum(1 for r in opp if r.source == s) for s in inp.sources}
                for s in inp.sources:
                    self.assertLessEqual(rec["sources"][s]["c_s"], M_s[s])
                    self.assertLessEqual(M_s[s], rec["sources"][s]["n_s"])
                self.assertTrue(set(rec["implicated_row_ids"]) <= {r.row_id for r in opp})
                self.assertLessEqual(sum(v["c_s"] for v in rec["sources"].values()), len(opp))


if __name__ == "__main__":
    unittest.main()
