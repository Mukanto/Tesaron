"""Helpers of the tests of `facts`: hand-made worlds with class facts in several checks, hand-made checks and the plain
enumeration of all error patterns in exact fractions."""

from __future__ import annotations

import random
from fractions import Fraction
from itertools import product

from sharing_common import fixture

from counting import checks

SOURCES = tuple(f"s{i}" for i in range(8))


def spec_example(second_holds: bool):
    """SPEC_v0.9_S16F section 3: one class fact, c1(e0), in two checks, with s0 and s1 and with s0 and s2.
    Under c1, r1 = not r0; topics 0 and 1 are (e0,e1) and (e0,e2)."""
    rows = [("s0", "+0", 0), ("s1", "-1", 0), ("s0", "+0", 1), ("s2", "-1" if second_holds else "+1", 1)]
    return fixture(rows, [("c1", 0)])


def fact_world(seed: int, single: bool = False):
    """A world with a truth behind it, so that the degrees do not all end at 1/2: sources of different reliability, five
    class facts (some of them wrong), each in several checks or, with `single`, in exactly one, three-report checks and
    pairs of sources with common atoms, the first of which copies."""
    rng = random.Random(seed)
    reliability = dict(zip(SOURCES, rng.sample((0.97, 0.94, 0.9, 0.86, 0.8, 0.75, 0.68, 0.6), 8)))

    def says(source, value, pred, topic):
        value ^= rng.random() >= reliability[source]
        return source, f"{'+' if value else '-'}{pred}", topic

    rows, facts = [], []
    for k in range(5):
        kind = rng.randrange(2)
        facts.append((f"c{kind if rng.random() < 0.8 else 1 - kind}", 19 * k))  # about entity k
        for topic in rng.sample(range(19 * k, 19 * k + 19), 1 if single else rng.randint(3, 6)):
            r0 = rng.randrange(2)
            for pred, value in ((0, r0), (1, r0 ^ kind)):
                rows += [says(source, value, pred, topic)
                         for source in rng.sample(SOURCES, 1 if single else rng.randint(1, 2))]
    for topic in range(100, 130):  # rule checks: r2 r3 r4
        r2, r3 = rng.randrange(2), rng.randrange(2)
        for source, pred, value in zip(rng.sample(SOURCES, 3), (2, 3, 4), (r2, r3, r2 ^ r3)):
            rows.append(says(source, value, pred, topic))
    order = rng.sample(SOURCES, 8)
    topic = 200
    for n, (first, second) in enumerate(zip(order[::2], order[1::2])):
        for _ in range(rng.randint(8, 20)):
            value = rng.randrange(2)
            one = says(first, value, 2, topic)
            rows += [one, (second, one[1], topic) if n == 0 else says(second, value, 2, topic)]
            topic += 1
    rng.shuffle(rows)
    return fixture(rows, facts)


def heavy_fact(violated_every: int = 0, sources_agree: bool = True):
    """One class fact, c0(e0), in 60 checks: r0 and r1 on 15 atoms, two sources on each. With `violated_every` = n the
    r1 reports of every n-th atom are negated."""
    rows = []
    for topic in range(15):
        flip = violated_every and topic % violated_every == 0
        for first, pred in ((0, 0), (2, 1)):
            for i in (first, first + 1):
                sign = "-" if (flip and pred == 1) or (not sources_agree and i % 2) else "+"
                rows.append((f"s{i}", f"{sign}{pred}", topic))
    return fixture(rows, [("c0", 0)])


def class_check(one: str, two: str, holds: bool, number: int) -> checks.Check:
    """A hand-made class check with the reporters `one` and `two`."""
    members = (checks.Statement("", checks.CLASS_FACTS, 0), checks.Statement(f"R{2 * number:04d}", one, 0),
               checks.Statement(f"R{2 * number + 1:04d}", two, 0))
    return checks.Check(members, holds)


def enumerate_patterns(facts: list, q: dict, q_c: Fraction) -> tuple:
    """([pi of every fact], [[[right one, right two] of every check] of every fact]) by listing every combination of
    wrong facts and wrong reports, keeping those that give the observed outcome of every check. `facts` is a list of
    lists of (source, source, violated)."""
    checks_of = [(f, one, two, violated) for f, its in enumerate(facts) for one, two, violated in its]
    total = Fraction(0)
    wrong = [Fraction(0)] * len(facts)
    right = [[Fraction(0), Fraction(0)] for _ in checks_of]
    for states in product((0, 1), repeat=len(facts)):
        for errors in product((0, 1), repeat=2 * len(checks_of)):
            if any((states[f] + errors[2 * k] + errors[2 * k + 1]) % 2 != violated
                   for k, (f, _, _, violated) in enumerate(checks_of)):
                continue
            chance = Fraction(1)
            for state in states:
                chance *= 1 - q_c if state else q_c
            for k, (_, one, two, _) in enumerate(checks_of):
                chance *= (1 - q[one] if errors[2 * k] else q[one]) * (1 - q[two] if errors[2 * k + 1] else q[two])
            total += chance
            for f, state in enumerate(states):
                if state:
                    wrong[f] += chance
            for k in range(len(checks_of)):
                for side in (0, 1):
                    if not errors[2 * k + side]:
                        right[k][side] += chance
    listed, position = [], 0
    for its in facts:
        listed.append([[value / total for value in right[k]] for k in range(position, position + len(its))])
        position += len(its)
    return [value / total for value in wrong], listed
