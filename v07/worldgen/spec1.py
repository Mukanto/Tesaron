"""The unchanged first-draft generator WORLD-SPEC-1 (S1 sections 3 and 4), used for gate world P1 only.

It shares nothing with `spec2` except the stream primitives and the canonical representation. Its stream names and its
version label are the original ones.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

from worldgen import serialize as ser
from worldgen.serialize import AtomId, FeatureRec, ReportRec
from worldgen.streams import LABEL_SPEC_1, Streams

__all__ = ["DEFAULT_J", "DEFAULT_L", "VERSION", "AuditData", "Block", "Pair", "ScoringData", "StructureRow", "SystemInput",
           "World", "generate_pair", "generate_world", "tables"]

VERSION = LABEL_SPEC_1
N_SOURCES = 8
N_ENTITIES = 22
L_VALUES = (10, 12, 14)
J_VALUES = (2, 3, 4)
DEFAULT_L = 12
DEFAULT_J = 3
PROTOTYPES_QUARTERS = ((-8,), (8,))
SIGMA_QUARTERS = 1
DIRECT = "DIRECT"
INDIRECT = "INDIRECT"

RULE_TEXT = (
    "POS r2(X,Y) <- POS r0(X,Y)",
    "NEG r2(X,Y) <- NEG r0(X,Y)",
    "POS r2(X,Y) <- POS r1(X,Y)",
    "NEG r2(X,Y) <- NEG r1(X,Y)",
)
RULES = tuple(ser.parse_rule(t) for t in RULE_TEXT)


class StructureRow(NamedTuple):
    id: str
    source: int
    atom: AtomId


class Block(NamedTuple):
    slots: tuple
    topic: tuple
    kind: str
    rows: tuple  # the two row indices


@dataclass(frozen=True)
class SystemInput:
    features: tuple
    prototypes_quarters: tuple
    sigma_quarters: int
    reports: tuple
    rules: tuple


@dataclass(frozen=True)
class ScoringData:
    true_atoms: tuple
    reliabilities: tuple


@dataclass(frozen=True)
class AuditData:
    structure: tuple
    blocks: tuple
    generator_version: str
    configuration: tuple
    mode: str


@dataclass(frozen=True)
class World:
    system_input: SystemInput
    scoring_data: ScoringData
    audit_data: AuditData


@dataclass(frozen=True)
class Pair:
    A: World
    B: World
    reliabilities: tuple


def check_parameters(L: int, J: int) -> None:
    if L not in L_VALUES or J not in J_VALUES:
        raise ValueError(f"(L, J) = ({L}, {J}) is outside the grid")


def canonical_topics() -> list:
    return [(x, y) for x in range(N_ENTITIES) for y in range(N_ENTITIES) if x != y]


def canonical_slot_pairs() -> list:
    return [(i, j) for i in range(N_SOURCES) for j in range(i + 1, N_SOURCES)]


def draw_reliabilities(streams: Streams) -> tuple:
    values = streams.stream("pair/reliability-values")
    assignment = streams.stream("pair/reliability-assignment")
    strata = [600 + 50 * h + values.uniform_below(41) - 20 for h in range(N_SOURCES)]
    names = assignment.shuffle(range(N_SOURCES))
    out = [0] * N_SOURCES
    for h in range(N_SOURCES):
        out[names[h]] = strata[h]
    return tuple(out)


def structure_stream_names(W: str) -> tuple:
    return (f"{W}/structure/sources", f"{W}/structure/topics", f"{W}/structure/predicates")


def build_structure(streams: Streams, W: str, L: int, J: int) -> tuple:
    """(rows, blocks); no reliability, truth, feature or content argument. Rows keep their generation order."""
    source_rng = streams.stream(f"{W}/structure/sources")
    topic_rng = streams.stream(f"{W}/structure/topics")
    predicate_rng = streams.stream(f"{W}/structure/predicates")
    names = source_rng.shuffle(range(N_SOURCES))
    topics = topic_rng.shuffle(canonical_topics())
    rows, blocks = [], []
    next_topic = 0
    for i, j in canonical_slot_pairs():
        for t in range(L):
            x, y = topics[next_topic]
            next_topic += 1
            b = predicate_rng.bit()
            kind, first, second = (DIRECT, b, b) if t < J else (INDIRECT, b, 1 - b)
            for source, predicate in ((names[i], first), (names[j], second)):
                rows.append(StructureRow(f"R{len(rows):04d}", source, AtomId(ser.RELATION, predicate, (x, y))))
            blocks.append(Block((i, j), (x, y), kind, (len(rows) - 2, len(rows) - 1)))
    return tuple(rows), tuple(blocks)


def build_relation_truth(streams: Streams, W: str) -> dict:
    rng = streams.stream(f"{W}/truth/relations")
    truth = {}
    for x, y in canonical_topics():
        state = rng.bit()
        for p in range(3):
            truth[AtomId(ser.RELATION, p, (x, y))] = state
    return truth


def build_classes(streams: Streams, W: str) -> tuple:
    """(class truth, feature rows)."""
    class_rng = streams.stream(f"{W}/truth/classes")
    noise_rng = streams.stream(f"{W}/features/noise")
    entities = class_rng.shuffle(range(N_ENTITIES))
    class_of = [None] * N_ENTITIES
    for k in range(N_ENTITIES):
        class_of[entities[k]] = 0 if k < 11 else 1
    truth, rows = {}, []
    for x in range(N_ENTITIES):
        for c in range(2):
            truth[AtomId(ser.CLASS, c, (x,))] = int(class_of[x] == c)
        center = PROTOTYPES_QUARTERS[class_of[x]][0]
        for _ in range(4):
            noise = -1 if noise_rng.bit() == 0 else 1
            rows.append(FeatureRec(f"F{len(rows):03d}", x, (center + noise,)))
    return truth, tuple(rows)


def fill_reports(streams: Streams, W: str, rows, relation_truth: dict, reliabilities) -> tuple:
    """One correctness trial per report, per source in row order."""
    error_rng = [streams.stream(f"{W}/errors/s{s}") for s in range(N_SOURCES)]
    reports = []
    for row in rows:
        v = error_rng[row.source].uniform_below(1000)
        asserted = relation_truth[row.atom]
        if not v < reliabilities[row.source]:
            asserted = 1 - asserted
        reports.append(ReportRec(row.id, row.source, row.atom, ser.POS if asserted == 1 else ser.NEG))
    return tuple(reports)


def generate_world(streams: Streams, W: str, L: int, J: int, reliabilities, *, mode: str) -> World:
    check_parameters(L, J)
    structure, blocks = build_structure(streams.restricted(structure_stream_names(W)), W, L, J)
    relation_truth = build_relation_truth(streams, W)
    class_truth, features = build_classes(streams, W)
    reports = fill_reports(streams, W, structure, relation_truth, reliabilities)
    true_atoms = tuple(sorted(a for t in (relation_truth, class_truth) for a, v in t.items() if v == 1))
    return World(
        SystemInput(features, PROTOTYPES_QUARTERS, SIGMA_QUARTERS, reports, RULES),
        ScoringData(true_atoms, tuple(reliabilities)),
        AuditData(structure, blocks, VERSION, (("L", L), ("J", J)), mode),
    )


def disagreement_oracle(reports, blocks, *, rules: bool = True) -> tuple:
    """The disagreement-count reference of S1 section 4.3: implicated report ids (sorted), from observed signs only.

    With the rules every topic whose two reports disagree implicates both; without them only the direct topics do."""
    out = []
    for block in blocks:
        first, second = (reports[i] for i in block.rows)
        if (rules or block.kind == DIRECT) and first.polarity != second.polarity:
            out += [first.id, second.id]
    return tuple(sorted(out))


def generate_pair(seed: int, L: int = DEFAULT_L, J: int = DEFAULT_J, *, namespace: str, prefix: str = "",
                  overrides: dict | None = None, log: list | None = None, mode: str = "NORMAL") -> Pair:
    """Internal constructor (the public P1 entry point is `gates.GenerateGateP1PairV1`)."""
    streams = Streams(VERSION, seed, namespace, prefix, overrides, log)
    reliabilities = draw_reliabilities(streams)
    A = generate_world(streams, "A", L, J, reliabilities, mode=mode)
    B = generate_world(streams, "B", L, J, reliabilities, mode=mode)
    return Pair(A, B, reliabilities)


def tables(world: World) -> dict:
    return ser.world_tables(world.system_input, world.scoring_data, world.audit_data)
