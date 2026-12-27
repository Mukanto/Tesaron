"""The topicwise way (S-12 piece by piece) against the general and the local way, exact equality.

Learned degrees of generated worlds are only compared between two ways: they are not printed (every assertion on them
carries its own message only) and are never combined with labels.
"""

from __future__ import annotations

import random
import unittest
from dataclasses import replace
from fractions import Fraction

from worldgen import adapter, gates
from worldgen import serialize as ser

from tesaron.atoms import Atom
from tesaron.worlds.generator import ReportRow

from evaluation import as_adapted, degrees
from tests.helpers import FULL, diag_p1_pair, size
from tests.test_ev_common import (NEG, PREFIX, TOPIC, adapted_world, class_unit, fixture, general_degrees, worlds)

ARMS = degrees.LEARNED_ARMS
# the arm without class facts costs about 10 s more per large world with the general way: full suite only there
GATE_ARMS = ARMS if FULL else ("rules", "no_rules")


def rules(*texts) -> tuple:
    return adapter.rules_of(tuple(ser.parse_rule(t) for t in texts))


class Case(unittest.TestCase):
    def same(self, world, arms=ARMS, other="general", name=""):
        for arm in arms:
            expected = degrees.exact_degrees(world, arm, other)
            got = degrees.exact_degrees(world, arm, "topicwise")
            self.assertTrue(got == expected, f"world {name}, arm {arm}: topicwise differs from {other}")


class GeneratedWorlds(Case):
    def test_normal_worlds_against_the_general_way(self):
        done = 0
        for name, world in worlds(size(2, 6)):
            for arm in ARMS:
                got = degrees.exact_degrees(world, arm, "topicwise")
                self.assertTrue(got == general_degrees(name, arm), f"world {name}, arm {arm}: topicwise differs")
            done += 1
        self.assertEqual(done, size(2, 6))

    def test_thirty_normal_worlds_against_the_local_way(self):
        configurations = ((2, 40), (2, 56), (3, 56), (4, 72), (4, 40))
        names = [(*configurations[i % 5], seed, W) for i, seed in enumerate(range(1, 16)) for W in ("A", "B")]
        for name in names:
            self.same(adapted_world(*name), other="local", name=name)
        self.assertEqual(len(set(names)), 30)

    def test_n1_world(self):
        pair = gates.n1_pair(1, 2, 40, namespace="diagnostic", prefix=f"{PREFIX}/")
        self.same(as_adapted(pair.A.system_input), GATE_ARMS, name="N1")

    def test_both_branches_of_n5(self):
        for seed, n_rules in ((1, 2), (2, 8)):  # the mixture bit: the gate-only theory, then the normal one
            pair = gates.n5_pair(seed, 2, 40, namespace="diagnostic", prefix=f"{PREFIX}/")
            world = as_adapted(pair.A.system_input)
            self.assertEqual(len(world.rules), n_rules)
            self.same(world, GATE_ARMS, name=f"N5 seed {seed}")

    def test_p1_worlds(self):
        for seed in (1, 2):
            world = as_adapted(diag_p1_pair(PREFIX, seed).A.system_input)
            self.same(world, name=f"P1 seed {seed}")
            with self.assertRaises(ValueError):
                degrees.exact_degrees(world, "rules", "local")


class HandFixtures(Case):
    def test_a_worlds_of_section_8(self):
        for rows, facts in (
                ([("a", "+0", "t"), ("b", "+1", "t"), ("c", "+2", "u")], [("c1", "t")]),
                ([("a", "+0", "t"), ("b", "+1", "t"), ("c", "+2", "u"), ("d", "+2", "v")], [("c1", "t")]),
                ([("a", "+0", "t"), ("b", "+1", "t"), ("c", "+2", "u"), ("d", "-2", "u")], [("c1", "t")])):
            self.same(fixture(rows, facts))

    def test_two_stages_link_the_premise_with_the_far_conclusion(self):
        chain = rules("POS r1(X,Y) <- POS r0(X,Y)", "POS r2(X,Y) <- POS r1(X,Y)")
        world = fixture([("a", "+0", "t"), ("b", "-2", "t"), ("c", "+3", "u")], rules=chain)
        expected = {"a": Fraction(1, 3), "b": Fraction(1, 3), "c": Fraction(2, 3)}
        for method in ("general", "topicwise"):
            self.assertEqual(degrees.exact_degrees(world, "rules", method), expected)

    def test_an_atom_outside_the_vocabulary_counts_but_cannot_conflict(self):
        world = fixture([("a", "+0", "t"), ("b", "-0", "t")])
        outside = Atom("r0", (TOPIC["u"][0], TOPIC["u"][0]))
        world = replace(world, reports=(*world.reports, ReportRow("R0002", "a", outside, NEG)))
        self.same(world)
        self.assertEqual(degrees.exact_degrees(world, "rules", "topicwise"), {"a": Fraction(1, 2), "b": Fraction(1, 3)})

    def test_refusals(self):
        world = fixture([("a", "+0", "t")])
        class_report = replace(world, reports=(ReportRow("R0000", "a", Atom("c0", ("e00",)), NEG),))
        with self.assertRaises(ValueError):
            degrees.exact_degrees(class_report, "rules", "topicwise")
        class_head = replace(world, rules=rules("POS c0(X) <- POS r0(X,Y)"))
        with self.assertRaises(ValueError):
            degrees.exact_degrees(class_head, "rules", "topicwise")

    def test_random_small_theories(self):
        """Random rules (two premises, swapped arguments, negations, cycles, class premises) and repeated reports."""
        rng = random.Random(3)
        sign = ("POS", "NEG")

        def literal():
            return f"{rng.choice(sign)} r{rng.randrange(4)}({rng.choice(('X,Y', 'X,Y', 'Y,X'))})"

        changed = 0
        for number in range(200):
            texts = []
            for _ in range(rng.randrange(1, 6)):
                body = [literal()]
                if rng.random() < 0.5:
                    body.append(rng.choice((literal(), f"POS c{rng.randrange(2)}(X)")))
                texts.append(f"{rng.choice(sign)} r{rng.randrange(4)}(X,Y) <- {', '.join(body)}")
            rows = [(rng.choice("abcde"), rng.choice("+-") + str(rng.randrange(4)), rng.choice("tz"))
                    for _ in range(rng.randrange(2, 12))]
            world = fixture(rows, rules=rules(*texts), sources=tuple("abcde"))
            for topic in "tz":
                if rng.random() < 0.7:
                    unit = class_unit(f"c{rng.randrange(2)}", TOPIC[topic][0], rng.choice((1.0, 0.7, 0.69)))
                    world.class_units[unit.atom] = unit
            self.same(world, name=f"random {number}")
            changed += (degrees.exact_degrees(world, "rules", "topicwise")
                        != degrees.exact_degrees(world, "no_rules", "topicwise"))
        self.assertGreater(changed, 40)  # the rules matter in a good share of the fixtures


if __name__ == "__main__":
    unittest.main()
