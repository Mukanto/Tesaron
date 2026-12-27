"""The normative generator WORLD-SPEC-2 (S2 section 3).

Reliabilities are drawn outside the world, the report structure is complete before truth or content exist, and only the
reliability vector is shared between the two worlds of a pair. The structure builder reads nothing but its seven structure
streams and the design parameters (g, J).

`GenerateNormalPairV2` is the only public entry point here. Everything used for development goes through `generate_pair`
with an explicit namespace and prefix.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

from worldgen import serialize as ser
from worldgen.serialize import AtomId, FeatureRec, ReportRec
from worldgen.streams import LABEL_SPEC_2, Streams

__all__ = ["VERSION", "AuditData", "GenerateNormalPairV2", "LockedConfiguration", "Pair", "ScoringData", "StructureRow",
           "SystemInput", "World", "calibration_prefix", "generate_pair", "generate_world", "tables"]

VERSION = LABEL_SPEC_2
MODE_NORMAL = "NORMAL"
N_SOURCES = 8
N_ENTITIES = 16
N_GROUPS = 4
GROUP_SIZE = 4
N_CLASSES = 2
N_RELATIONS = 5
G_VALUES = (2, 3, 4)
J_VALUES = (40, 56, 72)
N_RELATION_TOPICS = 168
N_EXTRA_TOPICS = 72
C_SECONDS_PER_FIRST = 14
OFFSETS = (-14, -10, -6, -2, 2, 6, 10, 14)
PROTOTYPES_QUARTERS = ((-8,), (8,))
SIGMA_QUARTERS = 1
NOISE_QUARTERS = (0, 0, 0, 0, 0, 0, -2, 2)
ROWS_PER_ENTITY = 8
EXTRA = "EXTRA"  # row key of the arrangement E reports
STRUCTURE_STREAMS = ("class-topics", "class-assignments", "relation-topics", "relation-assignments", "orientations",
                     "extra-sources", "extra-topics", "row-order")

RULE_TEXT = (
    "POS r1(X,Y) <- POS c0(X), POS r0(X,Y)",
    "NEG r1(X,Y) <- POS c0(X), NEG r0(X,Y)",
    "NEG r1(X,Y) <- POS c1(X), POS r0(X,Y)",
    "POS r1(X,Y) <- POS c1(X), NEG r0(X,Y)",
    "NEG r4(X,Y) <- NEG r2(X,Y), NEG r3(X,Y)",
    "POS r4(X,Y) <- NEG r2(X,Y), POS r3(X,Y)",
    "POS r4(X,Y) <- POS r2(X,Y), NEG r3(X,Y)",
    "NEG r4(X,Y) <- POS r2(X,Y), POS r3(X,Y)",
)
RULES = tuple(ser.parse_rule(t) for t in RULE_TEXT)


# ------------------------------------------------------------------------------------------------ result types
class StructureRow(NamedTuple):
    id: str
    source: int
    atom: AtomId
    key: object  # ("C", b, i, j, 0|1), ("R", k, i, j, 0|1|2) or EXTRA; private


@dataclass(frozen=True)
class SystemInput:
    """What the system under study receives."""

    features: tuple  # FeatureRec
    prototypes_quarters: tuple
    sigma_quarters: int
    reports: tuple  # ReportRec
    rules: tuple  # RuleRec


@dataclass(frozen=True)
class ScoringData:
    true_atoms: tuple  # sorted AtomId
    reliabilities: tuple  # thousandths, indexed by source


@dataclass(frozen=True)
class AuditData:
    structure: tuple  # StructureRow
    blocks: tuple  # ("C", b, x, y, i, j), ("R", x, y, k, i, j, bit), ("E", x, y, a, b or None)
    flips: tuple
    generator_version: str
    configuration: tuple  # ((name, value), ...)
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


@dataclass(frozen=True)
class LockedConfiguration:
    version: str
    mode: str
    g: int
    J: int


def check_parameters(g: int, J: int) -> None:
    if g not in G_VALUES or J not in J_VALUES:
        raise ValueError(f"(g, J) = ({g}, {J}) is outside the grid")


def check_configuration(configuration: LockedConfiguration) -> None:
    if not isinstance(configuration, LockedConfiguration):
        raise TypeError("a LockedConfiguration is required")
    if configuration.version != VERSION or configuration.mode != MODE_NORMAL:
        raise ValueError("the locked configuration must be WORLD-SPEC-2 in mode NORMAL")
    check_parameters(configuration.g, configuration.J)


def canonical_entity_pairs() -> list:
    return [(x, y) for x in range(N_ENTITIES) for y in range(N_ENTITIES) if x != y]


def _relation(p: int, x: int, y: int) -> AtomId:
    return AtomId(ser.RELATION, p, (x, y))


# ------------------------------------------------------------------------------------------------ reliabilities
def draw_reliabilities(streams: Streams) -> tuple:
    """DrawReliabilities(seed): eight stratified thousandths, randomly assigned to the source names."""
    values = streams.stream("pair/reliability-values")
    assignment = streams.stream("pair/reliability-assignment")
    strata = [600 + 50 * h + values.uniform_below(41) - 20 for h in range(N_SOURCES)]
    names = assignment.shuffle(range(N_SOURCES))
    out = [0] * N_SOURCES
    for h in range(N_SOURCES):
        out[names[h]] = strata[h]
    return tuple(out)


# ------------------------------------------------------------------------------------------------ structure
def structure_stream_names(W: str) -> tuple:
    return tuple(f"{W}/structure/{name}" for name in STRUCTURE_STREAMS)


def build_c(streams: Streams, W: str, g: int) -> tuple:
    """(rows, blocks) of the class-dependent arrangements; a row is (source, atom, key)."""
    topic_rng = streams.stream(f"{W}/structure/class-topics")
    assignment_rng = streams.stream(f"{W}/structure/class-assignments")
    rows, blocks = [], []
    for b in range(g):
        topics = []
        for x in range(GROUP_SIZE * b, GROUP_SIZE * b + GROUP_SIZE):
            seconds = topic_rng.shuffle([y for y in range(N_ENTITIES) if y != x])
            topics.extend((x, seconds[t]) for t in range(C_SECONDS_PER_FIRST))
        assignments = assignment_rng.shuffle([(i, j) for i in range(N_SOURCES) for j in range(N_SOURCES) if i != j])
        for t in range(56):
            x, y = topics[t]
            i, j = assignments[t]
            rows.append((i, _relation(0, x, y), ("C", b, i, j, 0)))
            rows.append((j, _relation(1, x, y), ("C", b, i, j, 1)))
            blocks.append(("C", b, x, y, i, j))
    return rows, blocks


def relation_assignments() -> list:
    """Every head reporter with every unordered pair of other reporters, in canonical order: (k, i, j)."""
    return [(k, i, j) for k in range(N_SOURCES) for i in range(N_SOURCES) for j in range(i + 1, N_SOURCES)
            if i != k and j != k]


def build_r(streams: Streams, W: str) -> tuple:
    """(rows, blocks, extra_topics) of the report-dependent arrangements."""
    topic_rng = streams.stream(f"{W}/structure/relation-topics")
    assignment_rng = streams.stream(f"{W}/structure/relation-assignments")
    orientation_rng = streams.stream(f"{W}/structure/orientations")
    topics = topic_rng.shuffle(canonical_entity_pairs())
    relation_topics = topics[0:N_RELATION_TOPICS]
    extra_topics = topics[N_RELATION_TOPICS:N_RELATION_TOPICS + N_EXTRA_TOPICS]
    assignments = assignment_rng.shuffle(relation_assignments())
    rows, blocks = [], []
    for t in range(N_RELATION_TOPICS):
        x, y = relation_topics[t]
        k, i, j = assignments[t]
        bit = orientation_rng.bit()
        rows.append((i, _relation(2 + bit, x, y), ("R", k, i, j, 0)))
        rows.append((j, _relation(3 - bit, x, y), ("R", k, i, j, 1)))
        rows.append((k, _relation(4, x, y), ("R", k, i, j, 2)))
        blocks.append(("R", x, y, k, i, j, bit))
    return rows, blocks, extra_topics


def e_rows(names, topics, J: int) -> tuple:
    """(rows, blocks) of arrangement E for source names per coverage slot and already permuted topics."""
    Q = N_EXTRA_TOPICS + J
    L = Q // 2
    sequence = []
    for i in range(N_SOURCES):
        sequence.extend([names[i]] * (Q // 8 + OFFSETS[i]))
    rows, blocks = [], []
    next_topic = 0
    for t in range(L):
        a, b = sequence[t], sequence[t + L]
        if t < J:
            x, y = topics[next_topic]
            next_topic += 1
            rows.append((a, _relation(2, x, y), EXTRA))
            rows.append((b, _relation(2, x, y), EXTRA))
            blocks.append(("E", x, y, a, b))
        else:
            for source in (a, b):
                x, y = topics[next_topic]
                next_topic += 1
                rows.append((source, _relation(2, x, y), EXTRA))
                blocks.append(("E", x, y, source, None))
    if next_topic != N_EXTRA_TOPICS:
        raise AssertionError("arrangement E must use exactly 72 topics")
    return rows, blocks


def build_e(streams: Streams, W: str, J: int, extra_topics) -> tuple:
    source_rng = streams.stream(f"{W}/structure/extra-sources")
    topic_rng = streams.stream(f"{W}/structure/extra-topics")
    names = source_rng.shuffle(range(N_SOURCES))
    topics = topic_rng.shuffle(extra_topics)
    return e_rows(names, topics, J)


def finalize_structure(streams: Streams, W: str, rows, blocks) -> tuple:
    """Final row permutation and report identifiers."""
    ordered = streams.stream(f"{W}/structure/row-order").shuffle(rows)
    return (tuple(StructureRow(f"R{t:04d}", source, atom, key) for t, (source, atom, key) in enumerate(ordered)),
            tuple(blocks))


def build_structure(streams: Streams, W: str, g: int, J: int) -> tuple:
    """(structure rows, blocks). No truth, reliability, class, feature or content argument exists here."""
    c_rows, c_blocks = build_c(streams, W, g)
    r_rows, r_blocks, extra_topics = build_r(streams, W)
    extra_rows, extra_blocks = build_e(streams, W, J, extra_topics)
    return finalize_structure(streams, W, c_rows + r_rows + extra_rows, c_blocks + r_blocks + extra_blocks)


# ------------------------------------------------------------------------------------------------ truth and features
def build_truth(streams: Streams, W: str) -> tuple:
    """(truth {AtomId: 0|1}, class_of list)."""
    class_rng = streams.stream(f"{W}/truth/classes")
    relation_rng = streams.stream(f"{W}/truth/relations")
    class_of = [None] * N_ENTITIES
    for b in range(N_GROUPS):
        group = class_rng.shuffle(range(GROUP_SIZE * b, GROUP_SIZE * b + GROUP_SIZE))
        for t in range(GROUP_SIZE):
            class_of[group[t]] = 0 if t < 2 else 1
    truth = {}
    for x in range(N_ENTITIES):
        for c in range(N_CLASSES):
            truth[AtomId(ser.CLASS, c, (x,))] = int(class_of[x] == c)
    for x, y in canonical_entity_pairs():
        a = relation_rng.bit()
        b = relation_rng.bit()
        d = relation_rng.bit()
        truth[_relation(0, x, y)] = a
        truth[_relation(1, x, y)] = a ^ class_of[x]
        truth[_relation(2, x, y)] = b
        truth[_relation(3, x, y)] = d
        truth[_relation(4, x, y)] = b ^ d
    return truth, class_of


def build_features(streams: Streams, W: str, class_of) -> tuple:
    """(feature rows, flips): every group flips its observed class with probability 1/4."""
    flip_rng = streams.stream(f"{W}/features/flips")
    noise_rng = streams.stream(f"{W}/features/noise")
    flips = tuple(int(flip_rng.uniform_below(4) == 0) for _ in range(N_GROUPS))
    rows = []
    for x in range(N_ENTITIES):
        observed = class_of[x] ^ flips[x // GROUP_SIZE]
        center = PROTOTYPES_QUARTERS[observed][0]
        offsets = noise_rng.shuffle(NOISE_QUARTERS)
        for t in range(ROWS_PER_ENTITY):
            rows.append(FeatureRec(f"F{ROWS_PER_ENTITY * x + t:03d}", x, (center + offsets[t],)))
    return tuple(rows), flips


# ------------------------------------------------------------------------------------------------ report content
def core_trials(streams: Streams, W: str, rows) -> dict:
    """{key: trial in 0..999} of the C and R reports, drawn per source in sorted key order."""
    trials = {}
    for s in range(N_SOURCES):
        rng = streams.stream(f"{W}/errors/core/s{s}")
        for key in sorted(row.key for row in rows if row.source == s and row.key != EXTRA):
            trials[key] = rng.uniform_below(1000)
    return trials


def fill_reports(streams: Streams, W: str, rows, truth: dict, reliabilities) -> tuple:
    core = core_trials(streams, W, rows)
    extra = [streams.stream(f"{W}/errors/extra/s{s}") for s in range(N_SOURCES)]
    reports = []
    for row in rows:
        s = row.source
        v = extra[s].uniform_below(1000) if row.key == EXTRA else core[row.key]
        asserted = truth[row.atom]
        if not v < reliabilities[s]:
            asserted = 1 - asserted
        reports.append(ReportRec(row.id, s, row.atom, ser.POS if asserted == 1 else ser.NEG))
    return tuple(reports)


# ------------------------------------------------------------------------------------------------ assembly
def assemble_world(streams: Streams, W: str, structure, blocks, reliabilities, *, configuration: tuple, mode: str,
                   rules: tuple | None = None, extend_truth=None) -> World:
    """Truth, features and report content for a finished structure. `rules` and `extend_truth` differ from the defaults
    (the eight normal rules, no extension) only in the gate-only theory (gates.py)."""
    rules = RULES if rules is None else rules
    truth, class_of = build_truth(streams, W)
    if extend_truth is not None:
        truth = extend_truth(truth)
    features, flips = build_features(streams, W, class_of)
    reports = fill_reports(streams, W, structure, truth, reliabilities)
    true_atoms = tuple(sorted(a for a, v in truth.items() if v == 1))
    return World(
        SystemInput(features, PROTOTYPES_QUARTERS, SIGMA_QUARTERS, reports, rules),
        ScoringData(true_atoms, tuple(reliabilities)),
        AuditData(structure, blocks, flips, VERSION, configuration, mode),
    )


def generate_world(streams: Streams, W: str, g: int, J: int, reliabilities, *, mode: str = MODE_NORMAL) -> World:
    check_parameters(g, J)
    structure, blocks = build_structure(streams.restricted(structure_stream_names(W)), W, g, J)
    return assemble_world(streams, W, structure, blocks, reliabilities, configuration=(("g", g), ("J", J)), mode=mode)


def generate_pair(seed: int, g: int, J: int, *, namespace: str, prefix: str, overrides: dict | None = None,
                  log: list | None = None, mode: str = MODE_NORMAL) -> Pair:
    """Internal constructor: the normal pair in an explicit namespace and with an explicit stream prefix."""
    streams = Streams(VERSION, seed, namespace, prefix, overrides, log)
    reliabilities = draw_reliabilities(streams)
    A = generate_world(streams, "A", g, J, reliabilities, mode=mode)
    B = generate_world(streams, "B", g, J, reliabilities, mode=mode)
    return Pair(A, B, reliabilities)


def GenerateNormalPairV2(seed: int, locked_configuration: LockedConfiguration) -> Pair:
    """The study's constructor: a pair seed and the locked normal configuration, nothing else."""
    check_configuration(locked_configuration)
    return generate_pair(seed, locked_configuration.g, locked_configuration.J, namespace="study", prefix="")


def calibration_prefix(g: int, J: int) -> str:
    check_parameters(g, J)
    return f"G{g:02d}-J{J:02d}/"


def generate_calibration_world(seed: int, g: int, J: int) -> World:
    """The A world of one calibration seed (calibration uses no B world and no eligibility test)."""
    streams = Streams(VERSION, seed, "calibration", calibration_prefix(g, J))
    return generate_world(streams, "A", g, J, draw_reliabilities(streams))


def tables(world: World) -> dict:
    """{name: bytes} of the canonical tables of a world."""
    return ser.world_tables(world.system_input, world.scoring_data, world.audit_data)
