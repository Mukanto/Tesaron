"""S2 section 2: exact structural totals (2.2), expected counts (2.4, 2.5, 2.7) recomputed as fractions, and the class
fact counts (2.6). The printed values are in the specification; the fractions are derived here from the definitions."""

from __future__ import annotations

import itertools
import math
import unittest
from collections import Counter
from fractions import Fraction

from worldgen import serialize as ser
from worldgen import spec2

from tests.helpers import diag_pair

G, J = 3, 56


def reliability_moments() -> dict:
    """Exact expectations over distinct sources: strata assigned at random, jitter independent with mean zero."""
    centers = [Fraction(600 + 50 * h, 1000) for h in range(8)]

    def mean(values):
        values = list(values)
        return sum(values, Fraction(0)) / len(values)

    pairs = list(itertools.permutations(centers, 2))
    triples = list(itertools.permutations(centers, 3))
    return {
        "mu": mean(centers),
        "g": mean(a * b for a, b in pairs),
        "b": mean((1 - a) * (1 - b) for a, b in pairs),
        "q": mean(a * (1 - b) + (1 - a) * b for a, b in pairs),
        "b3": mean((1 - a) * (1 - b) * (1 - c) for a, b, c in triples),
        "b100": mean((1 - a) * b * c for a, b, c in triples),
    }


class S2_2_2_StructuralTotals(unittest.TestCase):
    def test_exact_totals_of_every_grid_point(self):
        for g in spec2.G_VALUES:
            for j in spec2.J_VALUES:
                world = diag_pair("S2.2", 100 * g + j, g, j).A
                reports, blocks = world.system_input.reports, world.audit_data.blocks
                rows_of = Counter()
                for row in world.audit_data.structure:
                    rows_of["E" if row.key == spec2.EXTRA else row.key[0]] += 1
                reporters = Counter(r.atom for r in reports)
                with self.subTest(g=g, J=j):
                    self.assertEqual((rows_of["C"], rows_of["R"], rows_of["E"]), (112 * g, 504, 72 + j))
                    self.assertEqual(len(reports), 112 * g + 576 + j)
                    self.assertEqual(len(reporters), 112 * g + 576)
                    self.assertEqual(Counter(reporters.values()), Counter({1: 112 * g + 576 - j, 2: j}))
                    self.assertEqual(len(world.system_input.features), 128)
                    self.assertEqual(sum(b[0] == "C" for b in blocks), 56 * g)
                    self.assertEqual(sum(b[0] == "R" for b in blocks), 168)
                    self.assertEqual(sum(b[0] == "E" for b in blocks), 72)
                    counts = sorted(Counter(r.source for r in reports).values())
                    self.assertEqual(counts, [14 * g + 63 + (72 + j) // 8 + d for d in spec2.OFFSETS])

    def test_printed_default_values(self):
        total, atoms = 112 * G + 576 + J, 112 * G + 576
        self.assertEqual((112 * G, 504, 72 + J, total, atoms, atoms - J), (336, 504, 128, 968, 912, 856))
        self.assertAlmostEqual(total / atoms, 1.061404, places=6)
        self.assertAlmostEqual(total / 1200, 0.806667, places=6)
        self.assertEqual(16 * 2 + 16 * 15 * 5, 1232)
        self.assertEqual([14 * G + 63 + (72 + J) // 8 + d for d in spec2.OFFSETS], list(range(107, 136, 4)))
        self.assertEqual(14 * G + 63 + Fraction(72 + J, 8), 121)
        self.assertEqual(Fraction(sum(d * d for d in spec2.OFFSETS), 8), 84)
        self.assertEqual(min(14 * g + 63 + (72 + j) // 8 - 14 for g in spec2.G_VALUES for j in spec2.J_VALUES), 91)
        self.assertEqual(8 * math.comb(7, 2), 168)

    def test_vocabulary_and_ground_instances(self):
        from worldgen import adapter
        world = diag_pair("S2.2", 1).A
        adapted = adapter.adapt(world.system_input)
        self.assertEqual(len(adapted.vocabulary), 1232)
        self.assertEqual(len(world.system_input.rules) * 240, 1920)


class S2_3_ReliabilityMoments(unittest.TestCase):
    def test_moments(self):
        m = reliability_moments()
        self.assertEqual(m["mu"], Fraction("0.775"))
        self.assertEqual(sum((Fraction(600 + 50 * h, 1000) - m["mu"]) ** 2 for h in range(8)) / 8, Fraction("0.013125"))
        self.assertEqual((m["g"], m["b"], m["q"]), (Fraction("0.59875"), Fraction("0.04875"), Fraction("0.3525")))
        self.assertEqual((m["b3"], m["b100"]), (Fraction("0.010125"), Fraction("0.137625")))


class S2_4_ExpectedOR(unittest.TestCase):
    def test_expected_or_statements(self):
        m = reliability_moments()
        U = 112 * G + 576 - J
        correct = U * m["mu"] + J * (1 - m["b"])
        wrong = U * (1 - m["mu"]) + J * (1 - m["g"])
        self.assertEqual((correct, wrong), (Fraction("716.670"), Fraction("215.070")))
        self.assertEqual((correct / 2, wrong / 2), (Fraction("358.335"), Fraction("107.535")))


class S2_5_ExpectedD(unittest.TestCase):
    def test_expected_d_statements(self):
        m = reliability_moments()
        pf = Fraction(1, 4)
        half_q = m["q"] / 2
        near_correct = (1 - pf) * half_q + pf * m["b"]
        near_wrong = (1 - pf) * half_q + pf * m["g"]
        weak_correct = (1 - pf) * m["b"] + pf * half_q
        weak_wrong = (1 - pf) * m["g"] + pf * half_q
        self.assertEqual((near_correct, near_wrong, weak_correct, weak_wrong),
                         (Fraction("0.144375"), Fraction("0.281875"), Fraction("0.080625"), Fraction("0.493125")))
        self.assertEqual((near_correct + weak_correct, near_wrong + weak_wrong), (1 - m["mu"], m["mu"]))
        self.assertEqual(weak_correct + weak_wrong, Fraction("0.57375"))
        n = 56 * G
        rows = {"near": (n * near_correct, n * near_wrong), "weak": (n * weak_correct, n * weak_wrong)}
        self.assertEqual(rows["near"], (Fraction("24.255"), Fraction("47.355")))
        self.assertEqual(rows["weak"], (Fraction("13.545"), Fraction("82.845")))
        self.assertEqual((n * (1 - m["mu"]), n * m["mu"]), (Fraction("37.800"), Fraction("130.200")))
        r_correct, r_wrong = 168 * (m["b100"] + m["b3"]), 168 * 2 * m["b100"]
        self.assertEqual((m["b100"] + m["b3"], 2 * m["b100"]), (Fraction("0.14775"), Fraction("0.27525")))
        self.assertEqual((r_correct, r_wrong), (Fraction("24.822"), Fraction("46.242")))
        total_correct, total_wrong = n * (1 - m["mu"]) + r_correct, n * m["mu"] + r_wrong
        self.assertEqual((total_correct, total_wrong, total_correct + total_wrong),
                         (Fraction("62.622"), Fraction("176.442"), Fraction("239.064")))
        self.assertEqual(n * (weak_correct + weak_wrong), Fraction("96.390"))

    def test_per_report_cases_by_enumeration(self):
        """The same eight C probabilities from the joint states of head error, input error and flip."""
        m = reliability_moments()
        p_states = {(0, 0): m["g"], (0, 1): m["q"] / 2, (1, 0): m["q"] / 2, (1, 1): m["b"]}
        tally = Counter()
        for (head_error, input_error), p in p_states.items():
            for flip, pf in ((0, Fraction(3, 4)), (1, Fraction(1, 4))):
                near_wrong = input_error ^ flip
                if near_wrong != head_error:  # the near derivation disagrees with the head report
                    tally["near", not near_wrong] += p * pf
                else:
                    tally["weak", bool(near_wrong)] += p * pf
        self.assertEqual(tally["near", True], Fraction("0.144375"))
        self.assertEqual(tally["near", False], Fraction("0.281875"))
        self.assertEqual(tally["weak", True], Fraction("0.080625"))
        self.assertEqual(tally["weak", False], Fraction("0.493125"))


class S2_7_ExpectedConflicts(unittest.TestCase):
    def test_expected_conflicts_and_singly_supplied_reports(self):
        m = reliability_moments()
        pf = Fraction(1, 4)
        q_c = (1 - pf) * m["q"] + pf * (1 - m["q"])
        q_r = 3 * m["b100"] + m["b3"]
        self.assertEqual((q_c, q_r), (Fraction("0.42625"), Fraction("0.423")))
        U, total = 112 * G + 576 - J, 112 * G + 576 + J
        direct = J * m["q"]
        class_rules, report_rules = 56 * G * q_c, 168 * q_r
        self.assertEqual(direct, Fraction("19.740"))
        self.assertEqual((class_rules, report_rules), (Fraction("71.610"), Fraction("71.064")))
        self.assertEqual(class_rules + report_rules, Fraction("142.674"))
        self.assertEqual(direct + class_rules + report_rules, Fraction("162.414"))
        singly = U + 2 * direct
        self.assertEqual(singly, Fraction("895.480"))
        self.assertAlmostEqual(float(singly / total), 0.925083, places=6)
        self.assertEqual(2 * direct, Fraction("39.480"))
        newly = 112 * G * q_c + 504 * q_r
        self.assertEqual(newly, Fraction("356.412"))
        self.assertEqual(newly + 2 * direct, Fraction("395.892"))


class S2_6_ClassFacts(unittest.TestCase):
    def test_classes_are_balanced_within_groups_and_flips_act_on_groups(self):
        for seed in range(12):
            pair = diag_pair("S2.6", seed)
            for world in (pair.A, pair.B):
                truth = set(world.scoring_data.true_atoms)
                class_of = [0 if ser.AtomId(ser.CLASS, 0, (x,)) in truth else 1 for x in range(16)]
                for x in range(16):
                    self.assertNotEqual(ser.AtomId(ser.CLASS, 0, (x,)) in truth, ser.AtomId(ser.CLASS, 1, (x,)) in truth)
                for b in range(4):
                    self.assertEqual(sorted(class_of[4 * b:4 * b + 4]), [0, 0, 1, 1])
                flips = world.audit_data.flips
                observed = []
                for x in range(16):
                    values = sorted(r.quarters[0] for r in world.system_input.features if r.entity == x)
                    center = sum(values) // 8
                    self.assertEqual(sum(values), 8 * center, "the within-entity mean must equal the prototype")
                    self.assertEqual([v - center for v in values], [-2, 0, 0, 0, 0, 0, 0, 2])
                    observed.append({-8: 0, 8: 1}[center])
                self.assertEqual(observed, [class_of[x] ^ flips[x // 4] for x in range(16)])
                self.assertEqual(sum(observed), 8)

    def test_flip_law(self):
        self.assertEqual(16 * Fraction(1, 4), 4)  # wrong admitted class facts in A: 4F, F ~ Binomial(4, 1/4)
        variance = 16 * 4 * Fraction(1, 4) * Fraction(3, 4)
        self.assertEqual(variance, 12)

    def test_fit_stability_and_class_fact_counts(self):
        from worldgen import adapter
        from audit.v06.estimate import s12_facts
        from audit.v06.scores import initial_facts
        for seed in range(4):
            pair = diag_pair("S2.6f", seed)
            for world in (pair.A, pair.B):
                adapted = adapter.adapt(world.system_input)
                fit = adapted.fit
                self.assertTrue(fit.converged)
                self.assertFalse(fit.degenerate)
                self.assertLessEqual(fit.n_iter, 5)
                self.assertLess(abs(fit.centers[0][0] + 2), 0.002)
                self.assertLess(abs(fit.centers[1][0] - 2), 0.002)
                degrees = sorted(u.mu_pos.value for u in adapted.class_units.values())
                self.assertEqual(len(degrees), 32)
                self.assertTrue(all(0 < d < 0.01 for d in degrees[:16]))
                self.assertTrue(all(d > 0.9992 for d in degrees[16:]))
                in_a = s12_facts((), adapted.class_units)
                in_b = initial_facts(adapted.class_units, adapted.vocabulary)
                self.assertEqual((len(in_a), len(in_b)), (16, 32))
                truth = {adapter.atom(a) for a in world.scoring_data.true_atoms}
                self.assertEqual(sum(a not in truth for _, a in in_b), 16)
                self.assertEqual(sum(a not in truth for _, a in in_a), 4 * sum(world.audit_data.flips))


if __name__ == "__main__":
    unittest.main()
