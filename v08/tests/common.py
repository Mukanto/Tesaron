"""Hand-made and generated worlds for the tests."""

from __future__ import annotations

import os
import random
import unittest
from dataclasses import replace
from types import SimpleNamespace

import counting  # noqa: F401  (the path to the frozen repository)

from worldgen import adapter, spec2

from tesaron.atoms import Atom, build_vocabulary, class_pred, entity_names
from tesaron.degrees import Membership
from tesaron.enums import Channel, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tesaron.worlds.generator import ReportRow

PREFIX = "v08-code1/"
SLOW = os.environ.get("V08_SLOW") == "1"
slow = unittest.skipUnless(SLOW, "slow: set V08_SLOW=1")

ENTITIES = entity_names(16)
VOCABULARY = build_vocabulary(ENTITIES, 2, 5)
NORMAL = adapter.rules_of(spec2.RULES)
E0, E1, E2 = ENTITIES[:3]


def world(rows=(), facts=(), rules=NORMAL, sources=adapter.SOURCES) -> adapter.Adapted:
    """Rows like (source position, "+r2", x, y); class facts like ("c1", x) or ("c1", x, membership)."""
    reports = tuple(ReportRow(f"R{n:04d}", sources[source], Atom(code[1:], (x, y)),
                              Channel.POS if code[0] == "+" else Channel.NEG)
                    for n, (source, code, x, y) in enumerate(rows))
    units = {}
    for name, entity, *value in facts:
        unit = MeaningUnit(Atom(name, (entity,)), Membership(value[0] if value else 1.0), Membership(0.0), (),
                           EpistemicStatus.OBSERVED)
        units[unit.atom] = unit
    fit = SimpleNamespace(usable=True)  # no class fit was made: the class facts are given
    return adapter.Adapted(ENTITIES, tuple(sources), VOCABULARY, tuple(rules), reports, units, fit)


def class_report(made: adapter.Adapted) -> adapter.Adapted:
    """The world with one more report, on a class atom."""
    row = ReportRow("R9999", made.sources[0], Atom(class_pred(0), (E0,)), Channel.POS)
    return replace(made, reports=(*made.reports, row))


def system_input(index: int, prefix: str = PREFIX):
    """The system input of A of a generated pair; nothing else of the pair leaves this function."""
    return spec2.generate_pair(index, 2, 40, namespace="diagnostic", prefix=prefix).A.system_input


def adapted(index: int, prefix: str = PREFIX) -> adapter.Adapted:
    return adapter.adapt(system_input(index, prefix))


def shuffled(made: adapter.Adapted, seed: int) -> tuple:
    """(the world with its reports in another order and its sources renamed, {old name: new name})."""
    rng = random.Random(seed)
    names = dict(zip(made.sources, rng.sample(made.sources, len(made.sources))))
    reports = [replace(r, source=names[r.source]) for r in made.reports]
    rng.shuffle(reports)
    return replace(made, reports=tuple(reports)), names
