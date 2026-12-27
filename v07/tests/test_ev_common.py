"""Shared helpers of the evaluation tests (no test of its own).

Generated worlds lie in the namespace `diagnostic` under the prefix `evaluation-part1/`. On them labels come from a
seeded coin and degrees are invented: no statistic here reads the world's content labels or anything drawn for them.
"""

from __future__ import annotations

import random
from functools import lru_cache

from worldgen import adapter

from tesaron.atoms import Atom, build_vocabulary, entity_names
from tesaron.degrees import Membership
from tesaron.enums import Channel, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tesaron.worlds.generator import ReportRow

from evaluation import as_adapted
from evaluation.degrees import NORMAL_RULES, exact_degrees
from tests.helpers import diag_pair

POS, NEG = Channel.POS, Channel.NEG
PREFIX = "evaluation-part1"
PAIRS = ((2, 40, 1), (2, 40, 2), (2, 40, 3), (2, 40, 4), (2, 40, 5), (3, 56, 6), (4, 72, 7), (2, 72, 8), (4, 40, 9))

ENTITIES = entity_names(16)
VOCABULARY = build_vocabulary(ENTITIES, 2, 5)
TOPIC = {"t": ("e00", "e01"), "u": ("e02", "e03"), "v": ("e04", "e05"), "w": ("e06", "e07"),
         "p": ("e08", "e09"), "q": ("e10", "e11"), "x": ("e12", "e13"), "y": ("e14", "e15"),
         "z": ("e01", "e02"), "m": ("e03", "e04")}


# ------------------------------------------------------------------------------------------------ generated worlds
@lru_cache(maxsize=None)
def pair(g: int, J: int, seed: int):
    return diag_pair(PREFIX, seed, g, J)


@lru_cache(maxsize=None)
def adapted_world(g: int, J: int, seed: int, W: str):
    return as_adapted(getattr(pair(g, J, seed), W).system_input)


def worlds(count: int):
    """(name, adapted world) of the first `count` diagnostic worlds: A and B of the pairs in order."""
    names = [(g, J, seed, W) for g, J, seed in PAIRS for W in ("A", "B")]
    return [((g, J, seed, W), adapted_world(g, J, seed, W)) for g, J, seed, W in names[:count]]


@lru_cache(maxsize=None)
def general_degrees(name: tuple, arm: str) -> dict:
    """The general way on the diagnostic normal world (g, J, seed, W), once per run (about 10 s with rules)."""
    return exact_degrees(adapted_world(*name), arm, "general")


def invented_degrees(seed: int, sources, *, ties: bool = False) -> dict:
    rng = random.Random(seed)
    values = [rng.uniform(0.3, 0.95) for _ in sources]
    if ties:
        values[1], values[2], values[5] = values[0], values[0], values[4]
    return dict(zip(sources, values))


def coin_labels(keys, seed: int) -> dict:
    rng = random.Random(seed)
    return {key: rng.random() < 0.5 for key in sorted(keys)}


# ------------------------------------------------------------------------------------------------ hand fixtures
def atom_of(predicate: int, topic: str) -> Atom:
    return Atom(f"r{predicate}", TOPIC[topic])


def class_unit(name: str, entity: str, value: float) -> MeaningUnit:
    return MeaningUnit(Atom(name, (entity,)), Membership(value), Membership(0.0), (), EpistemicStatus.OBSERVED)


def fixture(rows, class_facts=(), rules=NORMAL_RULES, sources=None) -> adapter.Adapted:
    """An adapted system input from rows like ("a", "+0", "t") and class facts like ("c1", "t") or ("c1", "t", u).

    A class fact is about the first entity of its topic; its membership is 1.0 unless given."""
    reports = tuple(ReportRow(f"R{n:04d}", source, atom_of(int(code[1]), topic), POS if code[0] == "+" else NEG)
                    for n, (source, code, topic) in enumerate(rows))
    units = {}
    for name, topic, *value in class_facts:
        unit = class_unit(name, TOPIC[topic][0], value[0] if value else 1.0)
        units[unit.atom] = unit
    if sources is None:
        sources = tuple(sorted({r.source for r in reports}))
    return adapter.Adapted(ENTITIES, tuple(sources), VOCABULARY, tuple(rules), reports, units, None)


def key(component: str, code: str, topic: str) -> tuple:
    """("OR", "+0", "t") as the key of the statement."""
    return component, POS if code[0] == "+" else NEG, atom_of(int(code[1]), topic)


def statements(table: dict) -> dict:
    """{key: value} from {("OR", "+0", "t"): value}."""
    return {key(*k): v for k, v in table.items()}
