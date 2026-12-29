"""The invariants of a generated pair (supplement, sections 2, 7.1, 8.2 and 6).

This module does not import the generator: the numbers of the specification are written here a second time, and the
references are recomputed from the private data by their meaning (the share of own and of copied reports), so that a
change of `spec3` cannot hide in its own check. It does not replay the streams.
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction

import locate  # noqa: F401

from worldgen import serialize as ser
from worldgen.verify import AdmissionError

__all__ = ["AdmissionError", "check_pair"]

_VERSION = "WORLD-SPEC-3"
_MODES = ("NORMAL", "N1")
_CONFIGURATION = (("g", 2), ("J", 40))
_L = 2**64 - 1
_SLOTS = [0, 1, 2, 3, 5, 6, 7, 8]
_WORLDS = ("A", "B")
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


def _relation(p: int, x: int, y: int) -> ser.AtomId:
    return ser.AtomId(ser.RELATION, p, (x, y))


# ------------------------------------------------------------------------------------------------ shared parts
def _shared_failures(pair) -> list:
    out = []
    pairs, extra, habits = pair.shared.pairs, pair.shared.extra, pair.habits
    if len(pairs) != 4 or any(not low < high for low, high in pairs) or list(pairs) != sorted(pairs) \
            or sorted(s for p in pairs for s in p) != list(range(8)):
        out.append("the matching is not four disjoint pairs of the eight sources in canonical order")
    if sorted(extra) != _SLOTS:
        out.append("the coverage slots are not the specified permutation")
    if len(habits.active) != 2 or list(habits.active) != sorted(set(habits.active)) \
            or not set(habits.active) <= {0, 1, 2, 3}:
        out.append("there are not two copying pairs")
    elif not set(habits.original) == set(habits.copier) == set(habits.K) == set(habits.active):
        out.append("the habits do not belong to the copying pairs")
    else:
        for b in habits.active:
            if sorted((habits.original[b], habits.copier[b])) != list(pairs[b]):
                out.append(f"pair {b}: original and copier are not the members of the pair")
            if not 0 <= habits.K[b] <= _L:
                out.append(f"pair {b}: the copying probability is outside [0, 1]")
    if habits.L != _L:
        out.append("the denominator of the copying probability is wrong")
    return out


# ------------------------------------------------------------------------------------------------ one world
def _theory_failures(world) -> list:
    out = []
    audit, system = world.audit_data, world.system_input
    if audit.generator_version != _VERSION:
        out.append(f"generator version is {audit.generator_version!r}")
    if audit.mode not in _MODES:
        out.append(f"mode is {audit.mode!r}")
    if tuple(audit.configuration) != _CONFIGURATION:
        out.append("the configuration is not (g, J) = (2, 40)")
    if tuple(system.rules) != _RULES:
        out.append("the rules are not the eight normal rules")
    if [r.id for r in system.features] != [f"F{t:03d}" for t in range(160)] \
            or [r.entity for r in system.features] != [t // 8 for t in range(160)]:
        out.append("the feature table does not hold eight rows for each of 20 entities")
    if len(audit.flips) != 5:
        out.append("there are not five group flips")
    return out


def _schedule_failures(world, shared) -> list:
    """The structural counts of sections 7.1 and 2.2 and the placement of the common atoms."""
    out = []
    audit, reports = world.audit_data, world.system_input.reports
    if [(r.id, r.source, r.atom) for r in reports] != [(r.id, r.source, r.atom) for r in audit.structure]:
        out.append("the report table does not match the structure table")
    if [r.id for r in reports] != [f"R{t:04d}" for t in range(1080)]:
        out.append("there are not 1,080 reports with the identifiers R0000 to R1079")
    reporters: dict = {}
    for r in reports:
        a = r.atom
        if a.family != ser.RELATION or not 0 <= a.index < 5 or a.args[0] == a.args[1] \
                or not all(0 <= x < 20 for x in a.args):
            out.append("a report names an atom outside the relation vocabulary")
            return out
        reporters.setdefault(a, []).append(r.source)
    if any(len(set(s)) != len(s) for s in reporters.values()):
        out.append("a source reports one atom twice")

    by_kind = {kind: [b for b in audit.blocks if b[0] == kind] for kind in "CRE"}
    described = Counter()
    ordered = sorted((i, j) for i in range(8) for j in range(8) if i != j)
    for b in range(5):
        group = [blk for blk in by_kind["C"] if blk[1] == b]
        if b >= 2:
            if group:
                out.append(f"class group {b} is not active but has class arrangements")
            continue
        if sorted((blk[4], blk[5]) for blk in group) != ordered:
            out.append(f"class group {b} does not use every ordered source pair once")
        if Counter(blk[2] for blk in group) != Counter({x: 14 for x in range(4 * b, 4 * b + 4)}):
            out.append(f"class group {b} does not use 14 second arguments per first argument")
        if len({(blk[2], blk[3]) for blk in group}) != len(group):
            out.append(f"class group {b} repeats a topic")
    for _, _, x, y, i, j in by_kind["C"]:
        described.update([(i, _relation(0, x, y)), (j, _relation(1, x, y))])
    roles = sorted((blk[3], blk[4], blk[5]) for blk in by_kind["R"])
    if roles != sorted((k, i, j) for k in range(8) for i in range(8) for j in range(i + 1, 8) if k not in (i, j)):
        out.append("the report-dependent role schedule is incomplete")
    for _, x, y, k, i, j, bit in by_kind["R"]:
        described.update([(i, _relation(2 + bit, x, y)), (j, _relation(3 - bit, x, y)), (k, _relation(4, x, y))])
    for _, x, y, a, b in by_kind["E"]:
        described.update((s, _relation(2, x, y)) for s in (a, b) if s is not None)
    if described != Counter((r.source, r.atom) for r in reports):
        out.append("the blocks do not describe the reports")

    topics = [(blk[1], blk[2]) for blk in by_kind["R"] + by_kind["E"]]
    if len(by_kind["C"]) != 112 or len(by_kind["R"]) != 168 or len(by_kind["E"]) != 192 \
            or len(set(topics)) != 360:
        out.append("the numbers of topics of C, R and E are wrong")
    if sum(blk[4] is not None for blk in by_kind["E"]) != 160:
        out.append("arrangement E does not have 160 double reports and 32 single ones")
    singles = Counter(blk[3] for blk in by_kind["E"] if blk[4] is None)
    if [singles[s] for s in range(8)] != list(shared.extra):
        out.append("the single reports of arrangement E do not follow the coverage slots")

    multiplicity = Counter(len(s) for s in reporters.values())
    if len(reporters) != 920 or multiplicity != Counter({1: 760, 2: 160}):
        out.append("the reported atoms are not 760 single and 160 double ones")
    common = Counter(tuple(sorted(s)) for s in reporters.values() if len(s) == 2)
    if common != Counter({tuple(p): 40 for p in shared.pairs}):
        out.append("the common atoms are not forty per matched pair and none between other sources")
    for atom, sources in reporters.items():
        if len(sources) == 2 and (atom.index != 2 or any(_relation(p, *atom.args) in reporters for p in (3, 4))):
            out.append("a common atom takes part in a complete rule check")
            break

    counts = Counter(r.source for r in reports)
    core = Counter(row.source for row in audit.structure if row.key != "EXTRA")
    if any(core[s] != 91 for s in range(8)):
        out.append("a source does not have 91 core reports")
    if any(counts[s] != 131 + shared.extra[s] for s in range(8)):
        out.append("the report counts are not 131 plus the coverage slot")
    return out


def _record_failures(pair, W: str) -> list:
    """The private data against the two published versions of one world."""
    out = []
    habits, pairs = pair.habits, pair.shared.pairs
    record = pair.records[W]
    on, off = getattr(pair.on, W).system_input.reports, getattr(pair.off, W).system_input.reports
    reliabilities = pair.on.reliabilities
    truth = frozenset(getattr(pair.on, W).scoring_data.true_atoms)

    if [(r.id, r.source, r.atom) for r in record.own] != [(r.id, r.source, r.atom) for r in on] \
            or len(record.trials) != len(on):
        out.append("the personal reports do not match the report table")
        return out
    for r, v in zip(record.own, record.trials):
        if not 0 <= v < 1000 or (((r.polarity == ser.POS) == (r.atom in truth)) != (v < reliabilities[r.source])):
            out.append(f"the personal report {r.id} does not follow its trial")
            break
    if list(off) != list(record.own):
        out.append("without copying the published reports are not the personal ones")

    if [(row.pair, row.topic) for row in record.common] != [(b, t) for b in range(4) for t in range(40)]:
        out.append("the common atoms are not listed by pair and topic")
        return out
    by_id = {r.id: r for r in record.own}
    expected = {r.id: r.polarity for r in record.own}
    for row in record.common:
        low, high = by_id[row.low_report], by_id[row.high_report]
        atom = _relation(2, row.x, row.y)
        if (low.source, high.source) != tuple(pairs[row.pair]) or low.atom != atom or high.atom != atom:
            out.append(f"common atom {row.pair},{row.topic} does not name the reports of its pair")
            continue
        if row.pair not in habits.active:
            if row.q is not None or row.would_copy or row.used_on or row.used_off:
                out.append(f"common atom {row.pair},{row.topic} of an inactive pair has a copy trial")
            continue
        if row.q is None or not 0 <= row.q < _L or row.would_copy != (row.q < habits.K[row.pair]):
            out.append(f"common atom {row.pair},{row.topic}: the decision does not follow q < K")
        if row.used_on != row.would_copy or row.used_off:
            out.append(f"common atom {row.pair},{row.topic}: a decision is not applied as specified")
        if row.used_on:
            copy, source = (low, high) if habits.copier[row.pair] == low.source else (high, low)
            expected[copy.id] = source.polarity
    if [(r.id, r.source, r.atom, r.polarity) for r in on] != [(r.id, r.source, r.atom, expected[r.id]) for r in record.own]:
        out.append("the published signs with copying are not the recorded copies")
    return out


def _matched_failures(pair, W: str) -> list:
    """Section 8.2: with and without copying only the copied signs may differ."""
    out = []
    on, off = getattr(pair.on, W), getattr(pair.off, W)
    if on.audit_data != off.audit_data:
        out.append("the structure or its audit data differ between the matched versions")
    if on.scoring_data != off.scoring_data:
        out.append("truth or personal reliabilities differ between the matched versions")
    for name in ("features", "prototypes_quarters", "sigma_quarters", "rules"):
        if getattr(on.system_input, name) != getattr(off.system_input, name):
            out.append(f"{name} differ between the matched versions")
    copiers = {(row.low_report if pair.habits.copier[row.pair] == pair.shared.pairs[row.pair][0] else row.high_report)
               for row in pair.records[W].common if row.used_on}
    a, b = on.system_input.reports, off.system_input.reports
    if len(a) != len(b) or any((x.id, x.source, x.atom) != (y.id, y.source, y.atom)
                               or (x.polarity != y.polarity and x.id not in copiers) for x, y in zip(a, b)):
        out.append("a report that was not copied differs between the matched versions")
    return out


# ------------------------------------------------------------------------------------------------ references
def _reference_failures(pair) -> list:
    """Each source's expected accuracy over its schedule: its own share at its own reliability, its copied share at a
    mixture that takes the original's reliability with the copying probability."""
    out = []
    habits = pair.habits
    r = [Fraction(v, 1000) for v in pair.on.reliabilities]
    for W in _WORLDS:
        reports = getattr(pair.on, W).system_input.reports
        source_of = {x.id: x.source for x in reports}
        total = Counter(x.source for x in reports)
        copying = Counter()  # common reports of a copier, per (copier, pair)
        for row in pair.records[W].common:
            if row.pair in habits.active:
                for report in (row.low_report, row.high_report):
                    if source_of[report] == habits.copier[row.pair]:
                        copying[source_of[report], row.pair] += 1
        expected = [r[s] * total[s] for s in range(8)]  # expected number of correct reports
        for (s, b), n in copying.items():
            c = Fraction(habits.K[b], habits.L)
            expected[s] += n * ((1 - c) * r[s] + c * r[habits.original[b]]) - n * r[s]
        if list(pair.reference_on) != [expected[s] / total[s] for s in range(8)]:
            out.append(f"{W}: the reference with copying differs from the meaning of the private data")
    if list(pair.reference_off) != r:
        out.append("the reference without copying is not the personal reliability")
    return out


def check_pair(pair) -> None:
    """All invariants of one generated pair; raises AdmissionError."""
    failures = _shared_failures(pair)
    if failures:
        raise AdmissionError(failures)
    if any(getattr(v, W).scoring_data.reliabilities != pair.on.reliabilities
           for v in (pair.on, pair.off) for W in _WORLDS) or pair.off.reliabilities != pair.on.reliabilities:
        failures.append("the worlds do not carry one reliability vector")
    modes = {getattr(v, W).audit_data.mode for v in (pair.on, pair.off) for W in _WORLDS}
    if len(modes) != 1:
        failures.append("the worlds do not have one mode")
    elif modes == {"N1"} and tuple(pair.on.reliabilities) != (775,) * 8:
        failures.append("an N1 pair does not have the equal personal reliabilities")
    for W in _WORLDS:
        found = []
        for world in (getattr(pair.on, W), getattr(pair.off, W)):
            found += _theory_failures(world) or _schedule_failures(world, pair.shared)
        found = found or _record_failures(pair, W)
        if not found:
            found = _matched_failures(pair, W)
        failures += [f"{W}: {text}" for text in found]
    if not failures:
        failures = _reference_failures(pair)
    if failures:
        raise AdmissionError(failures)
