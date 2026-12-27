"""The constructions I and II of S2 8.4 on a hand-written system input with the complete normal schedule (g = 2, J = 40).

The schedule, the content bits and the report errors are written here; nothing is drawn. The class units come from the
frozen class fit on the hand-written features. Not built: the parts of C2 and C4 that need the true reliabilities (S2
gives the constructions none) and the statement that these patterns have positive probability under the generator.
"""

from __future__ import annotations

import itertools
import unittest
from fractions import Fraction as F
from functools import lru_cache

from worldgen import adapter  # noqa: F401  (sets up the path of the frozen package)
from worldgen.serialize import AtomId, FeatureRec, ReportRec, RELATION, NEG, POS, source_str
from worldgen.spec2 import RULES, SystemInput

from tesaron.enums import Channel

from evaluation import as_adapted, degrees, forms, ranking, scoring
from tests.helpers import FULL

G, J = 2, 40
S, A = 3, 5  # the distinguished source and the second one
PAIRS = [(x, y) for x in range(16) for y in range(16) if x != y]
C_SOURCES = list(itertools.permutations(range(8), 2))
R_SOURCES = [(k, i, j) for k in range(8) for i, j in itertools.combinations([s for s in range(8) if s != k], 2)]
EXTRA_COUNTS = tuple(range(0, 32, 4))  # Q / 8 + delta for Q = 112: a source has 91 + one of these reports


def class_of(x: int) -> int:
    return (x % 4) // 2


def atom_bit(p: int, x: int, y: int) -> int:
    base = ((x + y) % 2, None, int((x + 2 * y) % 3 == 0), y % 2)
    if p == 1:
        return base[0] ^ class_of(x)
    if p == 4:
        return base[2] ^ base[3]
    return base[p]


def schedule(extra: dict) -> list:
    """[(source, predicate, x, y, arrangement)] with `extra[s]` reports of s in arrangement E."""
    rows = []
    for group in range(G):
        topics = [(x, y) for x in range(4 * group, 4 * group + 4) for y in [y for y in range(16) if y != x][:14]]
        for (x, y), (i, j) in zip(topics, C_SOURCES, strict=True):
            rows += [(i, 0, x, y, ("C", group, i, j)), (j, 1, x, y, ("C", group, i, j))]
    for (x, y), (k, i, j) in zip(PAIRS[:168], R_SOURCES, strict=True):
        rows += [(i, 2, x, y, ("R",)), (j, 3, x, y, ("R",)), (k, 4, x, y, ("R",))]
    slots = [s for s in range(8) for _ in range(extra[s])]
    atoms = [(slots[m], slots[m + J]) for m in range(J)] + [(s,) for s in slots[2 * J:]]
    for (x, y), reporters in zip(PAIRS[168:], atoms, strict=True):
        rows += [(s, 2, x, y, ("E",)) for s in reporters]
    return rows


def hand_input(extra: dict, flipped=(), wrong=lambda source, p, tag: False):
    """(system input, {report id: the report is correct})."""
    features = []
    for x in range(16):
        center = -8 if class_of(x) ^ int(x // 4 in flipped) == 0 else 8
        features += [FeatureRec(f"F{8 * x + t:03d}", x, (center + offset,))
                     for t, offset in enumerate((0, 0, 0, 0, 0, 0, -2, 2))]
    reports, correct = [], {}
    for n, (source, p, x, y, tag) in enumerate(schedule(extra)):
        ok = not wrong(source, p, tag)
        value = atom_bit(p, x, y) if ok else 1 - atom_bit(p, x, y)
        reports.append(ReportRec(f"R{n:04d}", source, AtomId(RELATION, p, (x, y)), POS if value else NEG))
        correct[f"R{n:04d}"] = ok
    return SystemInput(tuple(features), ((-8,), (8,)), 1, tuple(reports), RULES), correct


def coverage(of_s: int, others) -> dict:
    rest = iter(others)
    return {s: of_s if s == S else next(rest) for s in range(8)}


def class_reports_of_s(source, p, tag) -> bool:
    return tag[0] == "C" and source == S


def b_errors(source, p, tag) -> bool:
    """In group 0: the head report of the (a, s) topic and the input report of the (s, a) topic, both by s."""
    return tag == ("C", 0, A, S) and p == 1 or tag == ("C", 0, S, A) and p == 0


@lru_cache(maxsize=None)
def world_b():
    extra = coverage(12, [28, 24, 20, 16, 8, 4, 0])  # an assignment other than A's
    system_input, correct = hand_input(extra, wrong=b_errors)
    return as_adapted(system_input), correct


@lru_cache(maxsize=None)
def world_a(construction: str):
    if construction == "I":  # s has the smallest count, every active class group is flipped
        system_input, _ = hand_input(coverage(0, EXTRA_COUNTS[1:]), flipped=(0, 1), wrong=class_reports_of_s)
    else:  # s has the largest count, the class observations are correct
        system_input, _ = hand_input(coverage(28, EXTRA_COUNTS[:-1]), wrong=class_reports_of_s)
    return as_adapted(system_input)


class S2_8_4_Constructions(unittest.TestCase):
    def labels_and_accuracies(self, statements):
        adapted, correct = world_b()
        channel = {Channel.POS: 1, Channel.NEG: 0}
        labels = {k: channel[k[1]] == atom_bit(int(k[2].pred[1]), *(int(e[1:]) for e in k[2].args)) for k in statements}
        total, right = {s: 0 for s in adapted.sources}, {s: 0 for s in adapted.sources}
        for r in adapted.reports:
            total[r.source] += 1
            right[r.source] += correct[r.row_id]
        return labels, {s: F(right[s], total[s]) for s in adapted.sources}, total

    def check(self, construction: str, implicated_s: int, implicated_other: int, sign: int):
        a = world_a(construction)
        n = {s: sum(r.source == s for r in a.reports) for s in a.sources}
        s, other = source_str(S), source_str(A)
        self.assertEqual(n[s], 91 if construction == "I" else 119)
        self.assertEqual(sorted(n.values()), [91 + e for e in EXTRA_COUNTS])
        expected = {t: 1 - F(1 + (implicated_s if t == s else implicated_other), n[t] + 2) for t in a.sources}
        methods = degrees.METHODS if FULL else ("local", "topicwise")  # the general way: about 14 s per construction
        for method in methods:
            self.assertEqual(degrees.exact_degrees(a, "rules", method), expected)
        self.assertEqual(degrees.exact_degrees(a, "no_rules", "general"), {t: F(n[t] + 1, n[t] + 2) for t in n})
        learned = degrees.degrees(a, "rules", "local")
        no_rules = degrees.degrees(a, "no_rules", "local")
        self.assertEqual((max if construction == "I" else min)(learned, key=learned.get), s)
        self.assertEqual((min if construction == "I" else max)(no_rules, key=no_rules.get), s)
        self.assertGreater(min(learned.values()), 0.01)

        b, _ = world_b()
        closed = forms.build(b)
        scores = forms.evaluate(closed, learned)
        self.assertEqual({k: v for k, v in scoring.general(b, learned).items() if k[0] != "OC"}, scores)
        labels, accuracies, total = self.labels_and_accuracies(scores)
        self.assertEqual(accuracies, {t: 1 - F(2, total[s]) if t == s else 1 for t in b.sources})
        self.assertEqual(total[s], 103)

        d = {k: v for k, v in scores.items() if k[0] == "D"}
        self.assertEqual(len(d), 56 * G)
        self.assertEqual([v for k, v in d.items() if labels[k]], [learned[other]])
        wrong = sorted(v for k, v in d.items() if not labels[k])
        self.assertEqual(wrong[-1], learned[s])
        self.assertEqual(len(wrong), 56 * G - 1)
        self.assertLess(wrong[-2], 0.01)  # the other 56 g - 2 are weak
        self.assertEqual([v for k, v in scores.items() if k[0] == "OR" and not labels[k]], [learned[s]] * 2)

        got = ranking.delta(closed, labels, learned)
        self.assertEqual(got["method"], "table")
        self.assertEqual(got["auc_d"], F(110, 111) if construction == "I" else 1)
        self.assertEqual(got["mean_d"], F(221, 222))
        self.assertEqual(got["delta_d"], F(sign, 222))
        self.assertGreater(sign * got["delta_or"], 0)
        self.assertGreater(sign * got["Delta"], 0)
        self.assertEqual(ranking.permutation_mean(closed, labels, learned, "direct"),
                         {**ranking.permutation_mean(closed, labels, learned, "table"), "method": "direct"})

        recognition = ranking.G(learned, accuracies)
        rule_free = ranking.G(no_rules, accuracies)
        self.assertEqual(recognition, F(sign, 2 * 103))
        self.assertEqual(rule_free, F(-sign, 2 * 103))
        self.assertEqual(recognition - rule_free, F(sign, 103))

    def test_construction_i(self):
        """c_s = 0, c_i = 12 g: every criterion fails although the AUC of D is high."""
        self.check("I", 0, 12 * G, -1)

    def test_construction_ii(self):
        """c_s = 14 g, c_i = 2 g: the directions of construction I are reversed."""
        self.check("II", 14 * G, 2 * G, 1)

    def test_the_orderings_hold_over_the_whole_grid(self):
        for g, j in itertools.product((2, 3, 4), (40, 56, 72)):
            mean = 14 * g + 63 + (72 + j) // 8
            smallest, largest = mean - 14, mean + 14
            self.assertGreater(F(12 * g + 1, largest + 2), F(1, smallest + 2), (g, j))
            self.assertGreater(F(14 * g + 1, largest + 2), F(2 * g + 1, smallest + 2), (g, j))


if __name__ == "__main__":
    unittest.main()
