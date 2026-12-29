"""The examples made by hand (prereg section 6). They depend on no seed; the process of `one` computes them once.

`weights`: one class fact, c1(e0), in two holding checks, with s0 and s1 and with s0 and s2 (the hand example of the
S-16F specification, section 3), and seven more common atoms of s0 and s1, six agreeing and one not. The anchors 3/4 of
s0 and 1/2 of s1 are handed in and every parameter starts at 3/4: the weight of an agreement is 1/2 and the first new
values are those of `WANTED`. Each way of `facts` runs as it is, for one step.

`one_check`: inputs in which every class fact stands in one check only; there S-14F is the frozen S-14 before rounding.

A row is (source, sign and relation predicate, number of the entity pair); a class fact (class, number of an entity
pair) is about the first entity of that pair. Under c1, r1 = not r0; under c0, r1 = r0; r4 = r2 xor r3.
"""

from __future__ import annotations

from fractions import Fraction
from types import SimpleNamespace

import locate  # noqa: F401

from worldgen import adapter, spec2  # noqa: E402

from counting import checks, weighted  # noqa: E402
from tesaron.atoms import Atom, build_vocabulary, entity_names  # noqa: E402
from tesaron.degrees import Membership  # noqa: E402
from tesaron.enums import Channel, EpistemicStatus  # noqa: E402
from tesaron.meaning import MeaningUnit  # noqa: E402
from tesaron.worlds.generator import ReportRow  # noqa: E402

from facts import first, second
from gatetest.learning import replaced
from sharing import common as iteration
from sharing import first as sharing_first
from sharing import second as sharing_second

__all__ = ["CLOSE_ONE_CHECK", "CLOSE_WEIGHTS", "ONE_CHECK", "WANTED", "WEIGHTS_ROWS", "one_check", "weights", "world"]

ENTITIES = entity_names(20)
TOPICS = tuple((x, y) for x in ENTITIES for y in ENTITIES if x != y)
VOCABULARY = build_vocabulary(ENTITIES, 2, 5)

CLOSE_WEIGHTS = Fraction(1, 10 ** 14)
CLOSE_ONE_CHECK = 1e-12
ANCHORS = {"s0": Fraction(3, 4), "s1": Fraction(1, 2), "s2": Fraction(3, 4)}
WANTED = {"s0": Fraction(207, 280), "s1": Fraction(177, 245), "s2": Fraction(13, 21),
          checks.CLASS_FACTS: Fraction(53, 84)}
WEIGHTS_FACTS = (("c1", 0),)
WEIGHTS_ROWS = (("s0", "+0", 0), ("s1", "-1", 0), ("s0", "+0", 1), ("s2", "-1", 1),
                *((source, "+2" if source == "s0" or i < 6 else "-2", 20 + i)
                  for i in range(7) for source in ("s0", "s1")))

def _rule_checks(first: int, checks_of: str) -> tuple:
    """One rule check per word, on the entity pairs from `first`: "012" says that s0 reports r2 = 1, s1 r3 = 1 and s2
    r4 = 0, which holds; with "!" the third says r4 = 1, which violates it."""
    rows = []
    for n, word in enumerate(checks_of.split()):
        signs = ("+", "+", "+" if word.endswith("!") else "-")
        rows += [(f"s{source}", f"{sign}{pred}", first + n) for source, sign, pred in zip(word[:3], signs, (2, 3, 4))]
    return tuple(rows)


def _common(first: int, atoms: str) -> tuple:
    """One common r2 atom per word, on the entity pairs from `first`: "01" says that s0 and s1 agree, "60!" that s6
    and s0 do not."""
    rows = []
    for n, word in enumerate(atoms.split()):
        rows += [(f"s{word[0]}", "+2", first + n), (f"s{word[1]}", "-2" if word.endswith("!") else "+2", first + n)]
    return tuple(rows)


# (rows, class facts): every entity with a fact has one r0 and one r1 report on one entity pair, so each fact stands in
# one check; the rule checks and common atoms make the degrees differ
ONE_CHECK = (
    ((
        ("s0", "+0", 0), ("s1", "-1", 0), ("s2", "+0", 19), ("s3", "+1", 19), ("s4", "+0", 38), ("s5", "-1", 38),
        ("s6", "+0", 57), ("s7", "-1", 57),
        *_rule_checks(80, "012 123 234 345 450 501 024 135 140 253 016! 237! 647! 756!"),
        *_common(120, "01 01 23 23 45 45 02 13 24 35 60! 72! 74!")),
     (("c1", 0), ("c0", 19), ("c1", 38), ("c0", 57))),
    ((
        ("s7", "+0", 0), ("s2", "+1", 0), ("s5", "-0", 19), ("s1", "+1", 19), ("s0", "+0", 38), ("s6", "+1", 38),
        *_rule_checks(90, "765 654 543 432 327 276 753 642 635 524 761! 540! 130! 021!"),
        *_common(140, "76 76 54 54 32 32 75 64 27 16! 05! 03!")),
     (("c0", 0), ("c1", 19), ("c1", 38))),
)


def world(rows, class_facts) -> adapter.Adapted:
    """The adapted input of a hand-made world; its class facts are admitted and its class fit counts as usable."""
    reports = tuple(ReportRow(f"R{n:04d}", source, Atom(f"r{code[1]}", TOPICS[topic]),
                              Channel.POS if code[0] == "+" else Channel.NEG)
                    for n, (source, code, topic) in enumerate(rows))
    units = {}
    for name, topic in class_facts:
        unit = MeaningUnit(Atom(name, (TOPICS[topic][0],)), Membership(1.0), Membership(0.0), (),
                           EpistemicStatus.OBSERVED)
        units[unit.atom] = unit
    sources = tuple(sorted({row.source for row in reports}))
    return adapter.Adapted(ENTITIES, sources, VOCABULARY, adapter.rules_of(spec2.RULES), reports, units,
                           SimpleNamespace(usable=True))


def weights() -> dict:
    """{"holds", "v": the weight of each way, "first" and "second": {parameter: value after one step}}."""
    made = world(WEIGHTS_ROWS, WEIGHTS_FACTS)
    handed = first.expected_agreement(ANCHORS["s0"], ANCHORS["s1"])
    # the first way takes no anchor: the one call that reads its anchor gets the handed one
    with replaced(iteration, "MAX_STEPS", 1):
        with replaced(first, "expected_agreement", lambda q_s, q_t: handed):
            one = first.run(made, "s16f")
        two = second.run(made, "s16f", anchor=dict(ANCHORS))
    holds, v, found = True, [], {}
    for name, outcome in (("first", one), ("second", two)):
        weight = [pair.weight for pair in outcome.pairs if pair.sources == ("s0", "s1")]
        v.append(str(weight[0]))
        found[name] = {parameter: float(outcome.q[parameter]) for parameter in WANTED}
        holds = holds and weight == [Fraction(1, 2)] and all(
            abs(Fraction(found[name][parameter]) - value) <= CLOSE_WEIGHTS for parameter, value in WANTED.items())
    return {"holds": holds, "v": v, **found}


def _s14(made) -> dict:
    """The unrounded q of the frozen S-14, by each way of the frozen `counting.weighted`."""
    names = (*made.sources, checks.CLASS_FACTS)
    found = checks.by_truth_table(made)
    one = sharing_first.iterate(names, lambda q: weighted.formula_step(found, q))[0]
    arrays = weighted.arrays(checks.by_scan(made), names)
    two = sharing_second._iterate(len(names), lambda q: weighted.pattern_step(arrays, q))[0]
    return {"first": one, "second": dict(zip(names, map(float, two), strict=True))}


def one_check() -> list:
    """For every input of `ONE_CHECK`: {"holds", "facts", "checks_per_fact", "largest difference" of each way}."""
    out = []
    for rows, class_facts in ONE_CHECK:
        made = world(rows, class_facts)
        old = _s14(made)
        entry = {"holds": True}
        for name, way in (("first", first), ("second", second)):
            outcome = way.run(made, "s14f")
            largest = max(abs(outcome.q[parameter] - value) for parameter, value in old[name].items())
            entry["facts"] = len(outcome.facts)
            entry["checks_per_fact"] = max(fact.checks for fact in outcome.facts)
            entry[name] = float(largest)
            entry["holds"] = bool(entry["holds"] and largest <= CLOSE_ONE_CHECK and entry["checks_per_fact"] == 1
                                  and entry["facts"] == len(class_facts))
        out.append(entry)
    return out
