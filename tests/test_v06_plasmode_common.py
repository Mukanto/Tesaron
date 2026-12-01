"""Shared toy worlds of the v0.6 plasmode tests. Hand-built structures with their OWN truth: no development world (seeds 700000+)
is scored anywhere in the plasmode tests, no label of one is read, and nothing here writes a file."""

from __future__ import annotations

import random

import numpy as np

from audit.v06.outer import WorldInputs
from audit.v06.plasmode.structure import build_world_struct
from tesaron.atoms import build_vocabulary
from tesaron.decoder.datalog import Literal, Rule
from tesaron.degrees import Membership
from tesaron.enums import Channel, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tesaron.worlds import ReportRow

POS, NEG = Channel.POS, Channel.NEG
ENT = tuple(f"e{k}" for k in range(6))
VOCAB = build_vocabulary(ENT, 2, 2)
SOURCES = tuple(f"s{k}" for k in range(4))
RULES = (  # the shapes of the generator's R1 (class head), R3, R4 and R6
    Rule("R1", Literal("c1", ("Y",), POS), (Literal("r0", ("X", "Y"), POS), Literal("c0", ("X",), POS))),
    Rule("R4", Literal("r1", ("X", "Z"), POS), (Literal("r0", ("X", "Y"), POS), Literal("r0", ("Y", "Z"), POS))),
    Rule("R3", Literal("r1", ("Y", "X"), POS), (Literal("r0", ("X", "Y"), POS),)),
    Rule("R6", Literal("c1", ("X",), NEG), (Literal("c0", ("X",), POS),)),
)


class ToyWorld:
    """A stand-in with its own truth: only `truth(atom)` is read (by the label interface)."""

    def __init__(self, true_atoms):
        self.true_atoms = frozenset(true_atoms)

    def truth(self, atom):
        return atom in self.true_atoms


def toy_world(seed: int, n_reports: int = 120) -> tuple:
    """(ToyWorld, WorldInputs) from a seed: random truth, class units, reports of 4 sources of different reliability."""
    rnd = random.Random(seed)
    atoms = sorted(VOCAB)
    truth = ToyWorld(a for a in atoms if rnd.random() < 0.5)
    class_atoms = [a for a in atoms if a.pred.startswith("c")]
    mu = rnd.sample([k / 100 for k in range(5, 100)], len(class_atoms))
    units = {a: MeaningUnit(a, Membership(m), Membership(0.0), ("f",), EpistemicStatus.OBSERVED)
             for a, m in zip(class_atoms, mu)}
    relation = [a for a in atoms if not a.pred.startswith("c")]
    reliab = (0.9, 0.75, 0.6, 0.5)
    reports = []
    for n in range(n_reports):
        a = rnd.choice(relation)
        k = rnd.randrange(len(SOURCES))
        says_true = truth.truth(a) if rnd.random() < reliab[k] else not truth.truth(a)
        reports.append(ReportRow(f"r{n:04d}", SOURCES[k], a, POS if says_true else NEG))
    inputs = WorldInputs(reports=tuple(reports), class_units=units, rules=RULES, vocab=VOCAB, sources=SOURCES)
    return truth, inputs


class LabelsOf:
    """A label object for the toy (the production class is `audit.v06.sealed_labels.SealedLabels`; this one is only used to
    build structs without importing it into test helper code that checks import graphs)."""

    def __init__(self, world):
        self.world = world

    def claim_correct_array(self, claims):
        return np.array([self.world.truth(c[1]) if c[0] is POS else not self.world.truth(c[1]) for c in claims], dtype=bool)

    def class_truth(self, atoms):
        return np.array([self.world.truth(a) for a in atoms], dtype=bool)

    def report_wrong(self, reports):
        return ~self.claim_correct_array([(r.polarity, r.atom) for r in reports])


def toy_struct(seed: int, index: int = 0, split_seed: int = 5):
    truth, inputs = toy_world(seed)
    return build_world_struct(index, inputs, LabelsOf(truth), split_seed), truth, inputs


def eligible_seed(start: int = 0) -> int:
    """The first seed >= start whose toy world is eligible in all four folds with C > 0 and 0 < W < M in every fold."""
    from audit.v06.plasmode.errors import WorldIneligible

    for seed in range(start, start + 400):
        try:
            struct, _, _ = toy_struct(seed)
        except WorldIneligible:
            continue
        if all(f.C > 0 and 0 < f.W < f.M for f in struct.folds):
            return seed
    raise AssertionError("no eligible toy seed")


TOY_SEEDS = (0, 1, 2, 3)  # eligible toy worlds (checked by the tests)


def toy_builder(i: int):
    """A module-level world builder for the worker pool: the toy struct of world index i (picklable by reference)."""
    return toy_struct(TOY_SEEDS[i % len(TOY_SEEDS)], index=i)[0]


class TestHelperModule:  # keeps unittest discovery from treating the helpers as an empty test module
    pass
