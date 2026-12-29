"""The generator WORLD-SPEC-3 (world supplement v0.9 over S2 = WORLD_SPEC of v0.7).

Twenty entities, eight sources in four randomly matched pairs with forty common atoms per pair, and two pairs in which one
source copies the other. Every proposed seed gives a pair with copying and its matched version without: the same
structure, truth, features, personal reports and copy trials.

The structure of both worlds is complete before a reliability, habit, truth, feature or error is drawn. The structure
builders read nothing but their structure streams and the locked design constants.

`GenerateNormalPairV3` and `GenerateGateN1PairV3` are the entry points of the study and of the gate. Everything used for
development goes through `generate_pair` with an explicit namespace and prefix.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from typing import NamedTuple

import locate  # noqa: F401

from worldgen import serialize as ser
from worldgen.serialize import AtomId, FeatureRec, ReportRec
from worldgen.spec2 import (EXTRA, NOISE_QUARTERS, PROTOTYPES_QUARTERS, ROWS_PER_ENTITY, RULES, SIGMA_QUARTERS, AuditData,
                            LockedConfiguration, ScoringData, SystemInput, World, core_trials, draw_reliabilities,
                            finalize_structure, relation_assignments)
from worldgen.spec2 import Pair as WorldPair
from worldgen.streams import Streams

from worlds.check import check_pair
from worlds.private import private_tables

__all__ = ["L", "VERSION", "CommonRow", "GenerateGateN1PairV3", "GenerateNormalPairV3", "Habits", "LockedConfiguration",
           "Pair", "SharedStructure", "WorldRecord", "check_pair", "generate_pair", "private_tables", "public_tables"]

VERSION = "WORLD-SPEC-3"
MODE_NORMAL, MODE_N1 = "NORMAL", "N1"
N_SOURCES = 8
N_ENTITIES = 20
N_GROUPS = 5
GROUP_SIZE = 4
N_CLASSES = 2
G = 2  # active groups
J = 40  # common atoms per matched pair
N_PAIRS = 4
N_ACTIVE = 2
C_SECONDS_PER_FIRST = 14
C_TOPICS_PER_GROUP = 56
N_RELATION_TOPICS = 168
N_AVAILABLE_TOPICS = 212  # ordered entity pairs outside R
EXTRA_SLOTS = (0, 1, 2, 3, 5, 6, 7, 8)  # single reports of one source in E
L = (1 << 64) - 1  # the denominator of the copying probability
EQUAL_RELIABILITY = (775,) * N_SOURCES
SHARED_STREAMS = ("pair/structure/matching", "pair/structure/extra-sources")
STRUCTURE_STREAMS = ("class-topics", "class-assignments", "relation-topics", "relation-assignments", "orientations",
                     "extra-topics", "row-order")


# ------------------------------------------------------------------------------------------------ result types
@dataclass(frozen=True)
class SharedStructure:
    """What A and B share of the structure."""

    pairs: tuple  # four (low, high), sorted; the index is the pair number
    extra: tuple  # number of single E reports, by source index


@dataclass(frozen=True)
class Habits:
    active: tuple  # two pair numbers, increasing
    original: dict  # {pair number: source}
    copier: dict  # {pair number: source}
    K: dict  # {pair number: numerator of the copying probability K / L}
    L: int = L


class CommonRow(NamedTuple):
    """One common atom of one world. q is None for an inactive pair."""

    pair: int
    topic: int
    x: int
    y: int
    low_report: str
    high_report: str
    q: int | None
    would_copy: bool
    used_on: bool
    used_off: bool


@dataclass(frozen=True)
class WorldRecord:
    """The private data of one world, shared by its two matched versions."""

    trials: tuple  # personal correctness trial 0..999 per report, in final report order
    own: tuple  # ReportRec: the personal reports, before any copying
    common: tuple  # CommonRow, by (pair, topic)


@dataclass(frozen=True)
class Pair:
    on: WorldPair  # copying on: .A, .B, .reliabilities
    off: WorldPair  # the matched version without copying
    reference_on: tuple  # eight Fraction by source index (supplement, section 6)
    reference_off: tuple
    shared: SharedStructure
    habits: Habits
    records: dict  # {"A": WorldRecord, "B": WorldRecord}


def check_configuration(configuration: LockedConfiguration) -> None:
    if not isinstance(configuration, LockedConfiguration):
        raise TypeError("a LockedConfiguration is required")
    if configuration.version != VERSION or configuration.mode != MODE_NORMAL:
        raise ValueError("the locked configuration must be WORLD-SPEC-3 in mode NORMAL")
    if (configuration.g, configuration.J) != (G, J):
        raise ValueError(f"the locked configuration must have (g, J) = ({G}, {J})")


def canonical_entity_pairs() -> list:
    return [(x, y) for x in range(N_ENTITIES) for y in range(N_ENTITIES) if x != y]


def _relation(p: int, x: int, y: int) -> AtomId:
    return AtomId(ser.RELATION, p, (x, y))


# ------------------------------------------------------------------------------------------------ shared structure
def build_shared_structure(streams: Streams) -> SharedStructure:
    """The matching of the sources and the coverage slot of each source."""
    names = streams.stream("pair/structure/matching").shuffle(range(N_SOURCES))
    pairs = tuple(sorted(tuple(sorted(names[2 * b:2 * b + 2])) for b in range(N_PAIRS)))
    names = streams.stream("pair/structure/extra-sources").shuffle(range(N_SOURCES))
    extra = [None] * N_SOURCES
    for t in range(N_SOURCES):
        extra[names[t]] = EXTRA_SLOTS[t]
    return SharedStructure(pairs, tuple(extra))


# ------------------------------------------------------------------------------------------------ world structure
def structure_stream_names(W: str) -> tuple:
    return tuple(f"{W}/structure/{name}" for name in STRUCTURE_STREAMS)


def build_c(streams: Streams, W: str) -> tuple:
    """(rows, blocks) of the class-dependent arrangements; a row is (source, atom, key)."""
    topic_rng = streams.stream(f"{W}/structure/class-topics")
    assignment_rng = streams.stream(f"{W}/structure/class-assignments")
    rows, blocks = [], []
    for b in range(G):
        topics = []
        for x in range(GROUP_SIZE * b, GROUP_SIZE * b + GROUP_SIZE):
            seconds = topic_rng.shuffle([y for y in range(N_ENTITIES) if y != x])
            topics.extend((x, seconds[t]) for t in range(C_SECONDS_PER_FIRST))
        assignments = assignment_rng.shuffle([(i, j) for i in range(N_SOURCES) for j in range(N_SOURCES) if i != j])
        for t in range(C_TOPICS_PER_GROUP):
            x, y = topics[t]
            i, j = assignments[t]
            rows.append((i, _relation(0, x, y), ("C", b, i, j, 0)))
            rows.append((j, _relation(1, x, y), ("C", b, i, j, 1)))
            blocks.append(("C", b, x, y, i, j))
    return rows, blocks


def build_r(streams: Streams, W: str) -> tuple:
    """(rows, blocks, available topics) of the report-dependent arrangements."""
    topic_rng = streams.stream(f"{W}/structure/relation-topics")
    assignment_rng = streams.stream(f"{W}/structure/relation-assignments")
    orientation_rng = streams.stream(f"{W}/structure/orientations")
    topics = topic_rng.shuffle(canonical_entity_pairs())
    relation_topics = topics[0:N_RELATION_TOPICS]
    available = topics[N_RELATION_TOPICS:N_RELATION_TOPICS + N_AVAILABLE_TOPICS]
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
    return rows, blocks, available


def build_e(streams: Streams, W: str, available, shared: SharedStructure) -> tuple:
    """(rows, blocks, links) of arrangement E; a link is (pair, topic, x, y, low source, high source)."""
    topics = streams.stream(f"{W}/structure/extra-topics").shuffle(available)
    rows, blocks, links = [], [], []
    for b in range(N_PAIRS):
        i, j = shared.pairs[b]
        for t in range(J):
            x, y = topics[J * b + t]
            rows.append((i, _relation(2, x, y), EXTRA))
            rows.append((j, _relation(2, x, y), EXTRA))
            blocks.append(("E", x, y, i, j))
            links.append((b, t, x, y, i, j))
    u = N_PAIRS * J
    for s in range(N_SOURCES):
        for _ in range(shared.extra[s]):
            x, y = topics[u]
            u += 1
            rows.append((s, _relation(2, x, y), EXTRA))
            blocks.append(("E", x, y, s, None))
    if u != N_PAIRS * J + sum(EXTRA_SLOTS):
        raise AssertionError("arrangement E must use exactly 192 topics")
    return rows, blocks, links


def build_structure(streams: Streams, W: str, shared: SharedStructure) -> tuple:
    """(structure rows, blocks, links with report identifiers). No truth, reliability, habit, class, feature or content
    argument exists here."""
    c_rows, c_blocks = build_c(streams, W)
    r_rows, r_blocks, available = build_r(streams, W)
    e_rows, e_blocks, links = build_e(streams, W, available, shared)
    structure, blocks = finalize_structure(streams, W, c_rows + r_rows + e_rows, c_blocks + r_blocks + e_blocks)
    ids = {(row.source, row.atom): row.id for row in structure}  # one source reports one atom once
    resolved = tuple((b, t, x, y, ids[i, _relation(2, x, y)], ids[j, _relation(2, x, y)]) for b, t, x, y, i, j in links)
    return structure, blocks, resolved


# ------------------------------------------------------------------------------------------------ habits
def draw_habits(streams: Streams, pairs) -> Habits:
    """Two copying pairs, the direction and the copying probability of each; inactive pairs draw nothing."""
    order = streams.stream("pair/copy/selection").shuffle(range(N_PAIRS))
    active = tuple(sorted(order[0:N_ACTIVE]))
    direction_rng = streams.stream("pair/copy/direction")
    probability_rng = streams.stream("pair/copy/probability")
    original, copier, K = {}, {}, {}
    for b in active:
        i, j = pairs[b]
        if direction_rng.bit() == 0:
            original[b], copier[b] = i, j
        else:
            original[b], copier[b] = j, i
        K[b] = probability_rng.uniform_below(1 << 64)  # Word64: every word is accepted as it is
    return Habits(active, original, copier, K)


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
def fill_personal_reports(streams: Streams, W: str, structure, truth: dict, reliabilities) -> tuple:
    """(personal reports, trials), both in final report order. The procedure of S2 section 3.7 with its trials kept."""
    core = core_trials(streams, W, structure)
    extra = [streams.stream(f"{W}/errors/extra/s{s}") for s in range(N_SOURCES)]
    reports, trials = [], []
    for row in structure:
        s = row.source
        v = extra[s].uniform_below(1000) if row.key == EXTRA else core[row.key]
        asserted = truth[row.atom]
        if not v < reliabilities[s]:
            asserted = 1 - asserted
        reports.append(ReportRec(row.id, s, row.atom, ser.POS if asserted == 1 else ser.NEG))
        trials.append(v)
    return tuple(reports), tuple(trials)


def apply_copying(streams: Streams, W: str, own, links, habits: Habits, enabled: bool) -> tuple:
    """(published reports, {(pair, topic): (q, would_copy, used)}). The 80 trials are drawn whether or not copying is
    enabled, and the copying input is always the original's personal report."""
    q_rng = streams.stream(f"{W}/copy/decisions")
    final = list(own)
    position = {r.id: n for n, r in enumerate(own)}
    row_id = {(b, t): {"low": low, "high": high} for b, t, _, _, low, high in links}
    trials = {}
    for b in habits.active:
        for t in range(J):
            q = q_rng.uniform_below(L)  # CopyTrial: at most 64 words, a word equal to L is refused
            would_copy = q < habits.K[b]
            used = enabled and would_copy
            sides = ("low", "high") if habits.original[b] < habits.copier[b] else ("high", "low")
            o, s = (position[row_id[b, t][side]] for side in sides)
            if used:
                final[s] = final[s]._replace(polarity=own[o].polarity)
            trials[b, t] = (q, would_copy, used)
    return tuple(final), trials


# ------------------------------------------------------------------------------------------------ reference
def reference_degrees(reliabilities, counts, habits: Habits | None) -> tuple:
    """The expected accuracy of every source's published reports (supplement, section 6); habits None: no copying."""
    out = [Fraction(R, 1000) for R in reliabilities]
    if habits is not None:
        for b in habits.active:
            s, o = habits.copier[b], habits.original[b]
            n = counts[s]
            out[s] = Fraction(n * habits.L * reliabilities[s] + J * habits.K[b] * (reliabilities[o] - reliabilities[s]),
                              1000 * n * habits.L)
    return tuple(out)


# ------------------------------------------------------------------------------------------------ assembly
def _common_rows(links, on: dict, off: dict) -> tuple:
    rows = []
    for b, t, x, y, low, high in links:
        q, would_copy, used_on = on.get((b, t), (None, False, False))
        used_off = off.get((b, t), (None, False, False))[2]
        rows.append(CommonRow(b, t, x, y, low, high, q, would_copy, used_on, used_off))
    return tuple(rows)


def _generate(seed: int, namespace: str, prefix: str, reliabilities, mode: str, overrides: dict | None,
              log: list | None) -> Pair:
    streams = Streams(VERSION, seed, namespace, prefix, overrides, log)
    shared = build_shared_structure(streams.restricted(SHARED_STREAMS))
    structures = {W: build_structure(streams.restricted(structure_stream_names(W)), W, shared) for W in ("A", "B")}
    R = draw_reliabilities(streams) if reliabilities is None else reliabilities
    habits = draw_habits(streams, shared.pairs)
    configuration = (("g", G), ("J", J))
    on, off, records = {}, {}, {}
    for W in ("A", "B"):
        structure, blocks, links = structures[W]
        truth, class_of = build_truth(streams, W)
        features, flips = build_features(streams, W, class_of)
        own, trials = fill_personal_reports(streams, W, structure, truth, R)
        published_on, copies_on = apply_copying(streams, W, own, links, habits, True)
        published_off, copies_off = apply_copying(streams, W, own, links, habits, False)
        true_atoms = tuple(sorted(a for a, v in truth.items() if v == 1))
        for version, reports in ((on, published_on), (off, published_off)):
            version[W] = World(
                SystemInput(features, PROTOTYPES_QUARTERS, SIGMA_QUARTERS, reports, RULES),
                ScoringData(true_atoms, R),
                AuditData(structure, blocks, flips, VERSION, configuration, mode),
            )
        records[W] = WorldRecord(trials, own, _common_rows(links, copies_on, copies_off))
    counts = Counter(row.source for row in structures["A"][0])  # the same in B: 91 + J + extra[s]
    return Pair(WorldPair(on["A"], on["B"], R), WorldPair(off["A"], off["B"], R),
                reference_degrees(R, counts, habits), reference_degrees(R, counts, None), shared, habits, records)


def _vector(reliabilities) -> tuple:
    out = tuple(reliabilities)
    if len(out) != N_SOURCES or any(type(v) is not int or not 0 <= v <= 1000 for v in out):
        raise ValueError("a reliability vector holds eight integer thousandths in [0, 1000]")
    return out


def generate_pair(seed: int, namespace: str = "diagnostic", prefix: str = "v09-test/", reliabilities=None, *,
                  overrides: dict | None = None, log: list | None = None) -> Pair:
    """Internal constructor: the normal pair in an explicit namespace and with an explicit stream prefix.
    `reliabilities` replaces the drawn vector; `overrides` and `log` are the test facilities of `Streams`."""
    R = None if reliabilities is None else _vector(reliabilities)
    return _generate(seed, namespace, prefix, R, MODE_NORMAL, overrides, log)


def GenerateNormalPairV3(seed: int, locked_configuration: LockedConfiguration) -> Pair:
    """The study's constructor: a pair seed and the locked normal configuration, nothing else."""
    check_configuration(locked_configuration)
    return _generate(seed, "study", "", None, MODE_NORMAL, None, None)


def GenerateGateN1PairV3(seed: int, locked_configuration: LockedConfiguration) -> Pair:
    """Equal personal reliabilities with copying: no reliability draw at all."""
    check_configuration(locked_configuration)
    return _generate(seed, "gate", f"{MODE_N1}/", EQUAL_RELIABILITY, MODE_N1, None, None)


def public_tables(world: World) -> dict:
    """{name: bytes} of the canonical tables of one world, as `spec2.tables`."""
    return ser.world_tables(world.system_input, world.scoring_data, world.audit_data)
