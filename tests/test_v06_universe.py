"""v0.6 mandatory tests (PLAN D2.3, "Mandatory verification tests"): common-universe invariance and the group partition.
They run on two development worlds at m = 4, both cross-fitting passes. No label and no AUC is involved."""

import inspect
import unittest

from audit.v06.estimate import equal_c, learn_support, shuffled
from audit.v06.folds import fold_reports, split_relation_atoms
from audit.v06.groups import GROUPS, assign_groups
from audit.v06.seeds import dev_seeds, perm_seed
from audit.v06.universe import InvariantViolation, common_universe, evaluate_pass
from tests.test_v06_common import dev_worlds

PASSES = (("A", "B"), ("B", "A"))  # (training fold, evaluated fold)


def arms_of(inp, learned):
    return {
        "learned": learned,
        "shuffled": shuffled(learned, perm_seed(0)),
        "equal": {s: equal_c(learned) for s in inp.sources},
        "all030": {s: 0.30 for s in inp.sources},
        "all100": {s: 1.0 for s in inp.sources},
    }


def passes_of(i, inp):
    folds = fold_reports(inp.reports, split_relation_atoms(inp.vocab, dev_seeds(i)[2]))
    for train, ev in PASSES:
        learned, _ = learn_support(folds[train], inp.class_units, inp.rules, inp.vocab, inp.sources)
        yield train, ev, folds[ev], arms_of(inp, learned)


class UniverseInvarianceTests(unittest.TestCase):
    """Mandatory test 1: U_L = U_S = U_E = U_ref, every score > 0, only the degrees differ."""

    def test_every_arm_has_the_same_claims_and_positive_scores(self):
        for i, _, _, _, inp in dev_worlds(2):
            for train, ev, ev_reports, arms in passes_of(i, inp):
                scores = evaluate_pass(inp.class_units, ev_reports, arms, inp.rules, inp.vocab)
                self.assertEqual(set(scores), set(arms))
                universe = common_universe(scores)
                self.assertTrue(universe)
                for arm, sc in scores.items():
                    self.assertEqual(frozenset(sc), universe, f"world {i} pass {train}: arm {arm}")
                    self.assertTrue(all(v > 0.0 for v in sc.values()), f"world {i} pass {train}: arm {arm}")
                # only the degrees differ: two arms with different supports do not score identically everywhere
                self.assertNotEqual(scores["all030"], scores["all100"])

    def test_a_zero_or_invalid_support_raises_value_error(self):
        i, _, _, _, inp = dev_worlds(1)[0]
        train, ev, ev_reports, arms = next(passes_of(i, inp))
        for bad in (0.0, -0.1, 1.2, float("nan"), float("inf")):
            broken = dict(arms["learned"])
            broken[inp.sources[3]] = bad
            with self.assertRaises(ValueError, msg=str(bad)):
                evaluate_pass(inp.class_units, ev_reports, {"learned": arms["learned"], "bad": broken}, inp.rules,
                              inp.vocab)
        missing = {s: v for s, v in arms["learned"].items() if s != inp.sources[0]}
        with self.assertRaises(ValueError):
            evaluate_pass(inp.class_units, ev_reports, {"x": missing}, inp.rules, inp.vocab)

    def test_common_universe_rejects_differing_arms_and_zero_scores(self):
        a, b = ("POS", "x"), ("POS", "y")
        self.assertEqual(common_universe({"p": {a: 0.5}, "q": {a: 0.7}}), frozenset({a}))
        with self.assertRaises(InvariantViolation):
            common_universe({"p": {a: 0.5}, "q": {a: 0.7, b: 0.1}})
        with self.assertRaises(InvariantViolation):
            common_universe({"p": {a: 0.5}, "q": {a: 0.0}})
        with self.assertRaises(InvariantViolation):
            common_universe({})


class GroupPartitionTests(unittest.TestCase):
    """Mandatory test 2: OC, OR and D are pairwise disjoint, their union is U, and membership ignores the degrees."""

    def test_partition_is_complete_and_independent_of_the_support(self):
        for i, _, _, _, inp in dev_worlds(2):
            for train, ev, ev_reports, arms in passes_of(i, inp):
                scores = evaluate_pass(inp.class_units, ev_reports,
                                       {"learned": arms["learned"], "low": arms["all030"], "one": arms["all100"]},
                                       inp.rules, inp.vocab)
                u_learned, u_low = frozenset(scores["learned"]), frozenset(scores["low"])
                self.assertEqual(u_learned, u_low)
                g1 = assign_groups(u_learned, inp.class_units, ev_reports)
                g2 = assign_groups(u_low, inp.class_units, ev_reports)
                self.assertEqual(g1, g2)
                self.assertEqual(set(g1), set(u_learned))
                parts = {g: {c for c, v in g1.items() if v == g} for g in GROUPS}
                self.assertEqual(set(g1.values()) - set(GROUPS), set())
                for x in GROUPS:
                    for y in GROUPS:
                        if x < y:
                            self.assertFalse(parts[x] & parts[y], (x, y))
                self.assertEqual(parts["OC"] | parts["OR"] | parts["D"], set(u_learned))
                self.assertEqual(sum(len(p) for p in parts.values()), len(u_learned))
                self.assertTrue(all(len(p) > 0 for p in parts.values()), f"world {i} pass {train}")

    def test_group_definitions_on_a_development_world(self):
        from audit.v04.diagnosis import KIND_CLS, kind_of
        from tesaron.enums import Channel, EpistemicStatus

        i, _, _, _, inp = dev_worlds(1)[0]
        train, ev, ev_reports, arms = next(passes_of(i, inp))
        universe = common_universe(evaluate_pass(inp.class_units, ev_reports, {"x": arms["learned"]}, inp.rules,
                                                 inp.vocab))
        groups = assign_groups(universe, inp.class_units, ev_reports)
        reported = {(r.polarity, r.atom) for r in ev_reports}
        for (ch, atom), g in groups.items():
            if kind_of(atom) == KIND_CLS:
                unit = inp.class_units.get(atom)
                oc = (ch is Channel.POS and unit is not None and unit.status is EpistemicStatus.OBSERVED
                      and unit.mu_pos.value > 0)
                self.assertEqual(g, "OC" if oc else "D")
            else:
                self.assertEqual(g, "OR" if (ch, atom) in reported else "D")

    def test_assign_groups_takes_no_scores(self):
        self.assertEqual(list(inspect.signature(assign_groups).parameters), ["universe", "class_units", "eval_reports"])


if __name__ == "__main__":
    unittest.main()
