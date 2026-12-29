"""Helpers of the tests of `sharing` and `explore`: the path, hand-made worlds, generated worlds of the test prefix.

Test worlds lie under the stream prefix "v09-test/". No G, Delta or comparison of a learned degree with truth of a
generated pair is printed or looked at.
"""

from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import locate  # noqa: E402,F401

from worldgen import adapter, spec2  # noqa: E402

from tesaron.atoms import Atom, build_vocabulary, entity_names  # noqa: E402
from tesaron.degrees import Membership  # noqa: E402
from tesaron.enums import Channel, EpistemicStatus  # noqa: E402
from tesaron.meaning import MeaningUnit  # noqa: E402
from tesaron.worlds.generator import ReportRow  # noqa: E402

PREFIX = "v09-test/"
F = Fraction
ENTITIES = entity_names(20)
VOCABULARY = build_vocabulary(ENTITIES, 2, 5)
RULES = adapter.rules_of(spec2.RULES)
TOPICS = tuple((x, y) for x in ENTITIES for y in ENTITIES if x != y)


def fixture(rows, class_facts=()) -> adapter.Adapted:
    """Rows like ("s0", "+2", 7): source, sign and relation predicate, number of the entity pair. Class facts like
    ("c1", 7): about the first entity of entity pair 7."""
    reports = tuple(ReportRow(f"R{n:04d}", source, Atom(f"r{code[1]}", TOPICS[topic]),
                              Channel.POS if code[0] == "+" else Channel.NEG)
                    for n, (source, code, topic) in enumerate(rows))
    units = {}
    for name, topic in class_facts:
        unit = MeaningUnit(Atom(name, (TOPICS[topic][0],)), Membership(1.0), Membership(0.0), (),
                           EpistemicStatus.OBSERVED)
        units[unit.atom] = unit
    sources = tuple(sorted({r.source for r in reports}))
    return adapter.Adapted(ENTITIES, sources, VOCABULARY, RULES, reports, units, SimpleNamespace(usable=True))


def common_atoms(first: str, second: str, m: int, h: int, start: int = 0, pred: int = 0) -> list:
    """Rows of m common atoms of two sources, the first h agreeing, on the entity pairs from `start`."""
    rows = []
    for i in range(m):
        rows += [(first, f"+{pred}", start + i), (second, f"{'+' if i < h else '-'}{pred}", start + i)]
    return rows


def frozen_example() -> adapter.Adapted:
    """The example of prereg/v08/ESTIMATORS.md (its sources are s0, s1, s2; e0, e1, e2 are the first entities) and six
    more common atoms of s0 and s2, on which both agree; none of them completes a rule."""
    def number(x, y):
        return TOPICS.index((ENTITIES[x], ENTITIES[y]))

    rows = [("s0", "+2", number(0, 1)), ("s1", "+3", number(0, 1)), ("s2", "+4", number(0, 1)),
            ("s0", "+0", number(0, 1)), ("s1", "-1", number(0, 1)),
            ("s0", "+2", number(1, 0)), ("s2", "+2", number(1, 0)),
            ("s1", "+3", number(1, 2))]
    for pred, x, y in ((2, 2, 0), (2, 2, 1), (2, 0, 2), (0, 2, 0), (0, 2, 1), (0, 1, 2)):
        rows += [("s0", f"+{pred}", number(x, y)), ("s2", f"+{pred}", number(x, y))]
    return fixture(rows, [("c1", number(0, 1))])


def random_world(seed: int) -> adapter.Adapted:
    """A small hand-made world with rule checks of every kind and pairs of every strength of agreement."""
    import random

    rng = random.Random(seed)
    sources = [f"s{i}" for i in range(8)]
    rows = []
    facts = []
    for topic in range(12):  # rule checks: r2 r3 r4
        for source, pred in zip(rng.sample(sources, 3), (2, 3, 4)):
            rows.append((source, f"{rng.choice('++-')}{pred}", topic))
    for topic in range(19, 19 * 7, 19):  # one class fact per entity: r0 r1
        facts.append((rng.choice(("c0", "c1")), topic))
        for source, pred in zip(rng.sample(sources, 2), (0, 1)):
            rows.append((source, f"{rng.choice('++-')}{pred}", topic))
    order = rng.sample(sources, 8)
    topic = 200
    for n, (first, second) in enumerate(zip(order[::2], order[1::2])):
        m = rng.randint(12, 30)
        rows += common_atoms(first, second, m, m if n == 0 else rng.randint(0, m), start=topic)
        topic += m
    rng.shuffle(rows)
    return fixture(rows, facts)


def generated(seed: int):
    """A pair of the v0.9 generator under the test prefix."""
    from worlds import spec3

    return spec3.generate_pair(seed, prefix=PREFIX)
