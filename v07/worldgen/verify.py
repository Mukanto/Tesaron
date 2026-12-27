"""Admission checks of a normal pair (S2 section 6.6).

This module does not call the builders of `spec2`: the structural replay is written a second time here, on the stream
primitives only, so that a change of `spec2` cannot hide in its own check. It shares the canonical row types and the
`LockedConfiguration` type.
"""

from __future__ import annotations

from collections import Counter

from worldgen import serialize as ser
from worldgen.spec2 import LockedConfiguration
from worldgen.streams import LABEL_SPEC_2, Streams

__all__ = ["AdmissionError", "check_pair", "verify_normal_pair"]

_VERSION = LABEL_SPEC_2
_OFFSETS = (-14, -10, -6, -2, 2, 6, 10, 14)
_RULES = tuple(ser.parse_rule(t) for t in (
    "POS r1(X,Y) <- POS c0(X), POS r0(X,Y)",
    "NEG r1(X,Y) <- POS c0(X), NEG r0(X,Y)",
    "NEG r1(X,Y) <- POS c1(X), POS r0(X,Y)",
    "POS r1(X,Y) <- POS c1(X), NEG r0(X,Y)",
    "NEG r4(X,Y) <- NEG r2(X,Y), NEG r3(X,Y)",
    "POS r4(X,Y) <- NEG r2(X,Y), POS r3(X,Y)",
    "POS r4(X,Y) <- POS r2(X,Y), NEG r3(X,Y)",
    "NEG r4(X,Y) <- POS r2(X,Y), POS r3(X,Y)",
))


class AdmissionError(RuntimeError):
    """The pair may not enter the study."""

    def __init__(self, failures):
        super().__init__("; ".join(failures))
        self.failures = tuple(failures)


# ------------------------------------------------------------------------------------------------ independent replay
def _replay_reliabilities(streams: Streams) -> tuple:
    jitter = streams.stream("pair/reliability-values")
    strata = [580 + 50 * h + jitter.uniform_below(41) for h in range(8)]
    names = streams.stream("pair/reliability-assignment").shuffle(range(8))
    by_name = dict(zip(names, strata))
    return tuple(by_name[s] for s in range(8))


def _replay_structure(streams: Streams, W: str, g: int, J: int) -> tuple:
    """(rows as (source, atom, key), blocks) in the order of the report table."""
    def draws(name):
        return streams.stream(f"{W}/structure/{name}")

    def atom(p, x, y):
        return ser.AtomId(ser.RELATION, p, (x, y))

    rows, blocks = [], []
    class_topics, class_assignments = draws("class-topics"), draws("class-assignments")
    for b in range(g):
        topics = [(x, y) for x in range(4 * b, 4 * b + 4)
                  for y in class_topics.shuffle([v for v in range(16) if v != x])[:14]]
        sources = class_assignments.shuffle([(i, j) for i in range(8) for j in range(8) if i != j])
        for (x, y), (i, j) in zip(topics, sources, strict=True):
            rows += [(i, atom(0, x, y), ("C", b, i, j, 0)), (j, atom(1, x, y), ("C", b, i, j, 1))]
            blocks.append(("C", b, x, y, i, j))
    pairs = draws("relation-topics").shuffle([(x, y) for x in range(16) for y in range(16) if x != y])
    roles = draws("relation-assignments").shuffle(
        [(k, i, j) for k in range(8) for i in range(8) for j in range(i + 1, 8) if k not in (i, j)])
    orientation = draws("orientations")
    for (x, y), (k, i, j) in zip(pairs[:168], roles, strict=True):
        bit = orientation.bit()
        rows += [(i, atom(2 + bit, x, y), ("R", k, i, j, 0)), (j, atom(3 - bit, x, y), ("R", k, i, j, 1)),
                 (k, atom(4, x, y), ("R", k, i, j, 2))]
        blocks.append(("R", x, y, k, i, j, bit))
    names = draws("extra-sources").shuffle(range(8))
    topics = iter(draws("extra-topics").shuffle(pairs[168:]))
    sequence = [name for name, offset in zip(names, _OFFSETS) for _ in range((72 + J) // 8 + offset)]
    half = len(sequence) // 2
    for t, (a, b) in enumerate(zip(sequence[:half], sequence[half:], strict=True)):
        if t < J:
            x, y = next(topics)
            rows += [(a, atom(2, x, y), "EXTRA"), (b, atom(2, x, y), "EXTRA")]
            blocks.append(("E", x, y, a, b))
        else:
            for source in (a, b):
                x, y = next(topics)
                rows.append((source, atom(2, x, y), "EXTRA"))
                blocks.append(("E", x, y, source, None))
    return draws("row-order").shuffle(rows), blocks


# ------------------------------------------------------------------------------------------------ checks
def _provenance_failures(world, configuration: LockedConfiguration) -> list:
    audit = world.audit_data
    out = []
    if audit.generator_version != _VERSION:
        out.append(f"generator version is {audit.generator_version!r}")
    if audit.mode != "NORMAL":
        out.append(f"mode is {audit.mode!r}, not NORMAL")
    if tuple(audit.configuration) != (("g", configuration.g), ("J", configuration.J)):
        out.append("configuration differs from the locked configuration")
    return out


def _theory_failures(world) -> list:
    out = []
    if tuple(world.system_input.rules) != _RULES:
        out.append("the rules are not the eight normal rules")
    atoms = [r.atom for r in world.system_input.reports]
    if any(a.family != ser.RELATION or not 0 <= a.index < 5 for a in atoms):
        out.append("a report uses a predicate outside r0..r4")
    for a in world.scoring_data.true_atoms:
        limit = 5 if a.family == ser.RELATION else 2
        if not 0 <= a.index < limit:
            out.append("the truth table holds a predicate outside the normal vocabulary")
            break
    return out


def _schedule_failures(world, g: int, J: int) -> list:
    out = []
    audit, reports = world.audit_data, world.system_input.reports
    if [(r.id, r.source, r.atom) for r in reports] != [(r.id, r.source, r.atom) for r in audit.structure]:
        out.append("the report table does not match the structure table")
    by_kind = {kind: [b for b in audit.blocks if b[0] == kind] for kind in "CRE"}
    ordered = sorted((i, j) for i in range(8) for j in range(8) if i != j)
    for b in range(4):
        group = [blk for blk in by_kind["C"] if blk[1] == b]
        if b >= g:
            if group:
                out.append(f"class group {b} is not active but has class arrangements")
            continue
        if sorted((blk[4], blk[5]) for blk in group) != ordered:
            out.append(f"class group {b} does not use every ordered source pair once")
        firsts = Counter(blk[2] for blk in group)
        if firsts != Counter({x: 14 for x in range(4 * b, 4 * b + 4)}):
            out.append(f"class group {b} does not use 14 second arguments per first argument")
        if len({(blk[2], blk[3]) for blk in group}) != len(group):
            out.append(f"class group {b} repeats a topic")
    roles = sorted((blk[3], blk[4], blk[5]) for blk in by_kind["R"])
    if roles != sorted((k, i, j) for k in range(8) for i in range(8) for j in range(i + 1, 8) if k not in (i, j)):
        out.append("the report-dependent role schedule is incomplete")
    topics = [(blk[1], blk[2]) for blk in by_kind["R"] + by_kind["E"]]
    if len(topics) != 240 or len(set(topics)) != 240:
        out.append("arrangements R and E do not partition the 240 ordered entity pairs")
    if len(by_kind["E"]) != 72 or sum(blk[4] is not None for blk in by_kind["E"]) != J:
        out.append("arrangement E does not have 72 topics with J double reports")
    counts = Counter(r.source for r in reports)
    expected = sorted(14 * g + 63 + (72 + J) // 8 + d for d in _OFFSETS)
    if sorted(counts[s] for s in range(8)) != expected:
        out.append("the per-source report counts are not the normal count multiset")
    if len({(r.source, r.atom) for r in reports}) != len(reports):
        out.append("a source reports one atom twice")
    return out


def _replay_failures(world, streams: Streams, W: str, g: int, J: int) -> list:
    rows, blocks = _replay_structure(streams, W, g, J)
    out = []
    structure = world.audit_data.structure
    if [(r.id, r.source, r.atom, r.key) for r in structure] != [(f"R{t:04d}", s, a, k) for t, (s, a, k) in enumerate(rows)]:
        out.append("the structure differs from the replay of the normal structure streams")
    if list(world.audit_data.blocks) != blocks:
        out.append("the blocks differ from the replay of the normal structure streams")
    return out


def check_pair(pair, seed: int, configuration: LockedConfiguration, *, namespace: str, prefix: str) -> None:
    """All admission checks against the streams of (namespace, prefix, seed); raises AdmissionError."""
    if configuration.version != _VERSION or configuration.mode != "NORMAL" \
            or configuration.g not in (2, 3, 4) or configuration.J not in (40, 56, 72):
        raise AdmissionError(["the locked configuration is not a normal WORLD-SPEC-2 configuration"])
    failures = []
    streams = Streams(_VERSION, seed, namespace, prefix)
    for W, world in (("A", pair.A), ("B", pair.B)):
        found = _provenance_failures(world, configuration)
        if not found:
            found = _theory_failures(world)
        if not found:
            found = _schedule_failures(world, configuration.g, configuration.J)
        if not found:
            found = _replay_failures(world, streams, W, configuration.g, configuration.J)
        if world.scoring_data.reliabilities != pair.reliabilities:
            found.append("the world does not carry the pair's reliability vector")
        failures += [f"{W}: {text}" for text in found]
    if pair.reliabilities != _replay_reliabilities(streams):
        failures.append("the reliability vector differs from the replay of the normal pair streams")
    if failures:
        raise AdmissionError(failures)


def verify_normal_pair(pair, seed: int, locked_configuration: LockedConfiguration) -> None:
    """The study driver's check: the pair of `GenerateNormalPairV2(seed, locked_configuration)`."""
    check_pair(pair, seed, locked_configuration, namespace="study", prefix="")
