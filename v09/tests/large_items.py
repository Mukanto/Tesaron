"""Items 1 to 4 of task 5 (structure, exchangeability, isolation, errors) as units that the unittest files run on small
sizes and `large_run.py` runs on the sizes of the texts. A unit writes into a `Tally`; nothing is judged here.

Items 6 to 10 are in `large_items_b.py`, the broken generators (item 11) in `large_broken.py`.
"""

from __future__ import annotations

import inspect
import itertools
from collections import Counter
from contextlib import contextmanager
from fractions import Fraction
from unittest import mock

import large_common as lc
from large_common import L, SOURCES, WORLDS, Tape, generate, spec3
from worlds_common import recorded_streams

from worldgen import serialize as ser
from worldgen import spec2
from worldgen.streams import ForbiddenStream

# Item 3 and item 4: the streams of one world, written out here; a test compares them with what the generator asks for
ERROR_NAMES = tuple(f"errors/{kind}/s{s}" for kind in ("core", "extra") for s in SOURCES)
WORLD_STREAMS = tuple(f"structure/{n}" for n in spec3.STRUCTURE_STREAMS) + (
    "truth/classes", "truth/relations", "features/flips", "features/noise") + ERROR_NAMES + ("copy/decisions",)
FIXED_R = (600, 650, 700, 750, 800, 850, 900, 950)  # the vector of the frozen diagnostic of section 7.5
SOURCE_PAIRS = tuple(itertools.combinations(SOURCES, 2))
PERMUTATIONS = 40320


# ================================================================================================ item 1: section 7.2
def complemented_bits(seed: int, stream_prefix: str, W: str) -> Tape:
    """Every base relation bit of one world, complemented: 3 x 380 draws."""
    stream = lc.diag_streams(seed, stream_prefix).stream(f"{W}/truth/relations")
    return Tape([1 - stream.bit() for _ in range(1140)])


@contextmanager
def truth_patch(change):
    """`change(W, truth, class_of)` replaces what `build_truth` returns."""
    original = spec3.build_truth

    def build_truth(streams, W):
        truth, class_of = original(streams, W)
        return change(W, truth, class_of)

    with mock.patch.object(spec3, "build_truth", build_truth):
        yield


def relations(value_of):
    """A truth change of the relation atoms only."""
    return lambda W, truth, class_of: (
        {a: (value_of(W, a, v) if a.family == ser.RELATION else v) for a, v in truth.items()}, class_of)


def constant(value: int, predicates):
    return relations(lambda W, a, v: value if a.index in predicates else v)


def interventions1(seed: int, stream_prefix: str, base):
    """(name, keyword arguments of the generator, truth change or None): the structure streams are always kept."""
    def override(names):
        return {"overrides": lc.replaced(seed, stream_prefix, names)}

    R = base.on.reliabilities
    yield "base bits complemented", {"overrides": {f"{W}/truth/relations": complemented_bits(seed, stream_prefix, W)
                                                   for W in WORLDS}}, None
    yield "all relation truths 0", {}, constant(0, range(5))
    yield "all relation truths 1", {}, constant(1, range(5))
    yield "computed relation truths 0", {}, constant(0, (1, 4))
    yield "computed relation truths 1", {}, constant(1, (1, 4))
    yield "class assignments", override([f"{W}/truth/classes" for W in WORLDS]), None
    yield "feature flips and residual order", override([f"{W}/features/{n}" for W in WORLDS
                                                        for n in ("flips", "noise")]), None
    yield "reliability vector reversed", {"reliabilities": tuple(reversed(R))}, None
    yield "reliability vector equal", {"reliabilities": (775,) * 8}, None
    yield "personal correctness tapes", override([f"{W}/{n}" for W in WORLDS for n in ERROR_NAMES]), None
    yield "copying selection", override(["pair/copy/selection"]), None
    yield "copying direction", override(["pair/copy/direction"]), None
    yield "copying share", override(["pair/copy/probability"]), None
    yield "copying trials", override([f"{W}/copy/decisions" for W in WORLDS]), None


INTERVENTIONS1 = 14


def run_structure(seed: int, config, tally) -> None:
    pre = lc.prefix(1, config)
    base = generate(seed, pre)
    expected, plain = lc.all_structure(base), lc.content(base)
    for name, arguments, change in interventions1(seed, pre, base):
        if change is None:
            other = generate(seed, pre, **arguments)
        else:
            with truth_patch(change):
                other = generate(seed, pre, **arguments)
        tally.check(lc.all_structure(other) == expected, f"seed {seed}: the structure changed under {name}")
        tally.counts[f"changed:{name}"] += lc.content(other) != plain
    tally.counts["seeds"] += 1


def forbidden_streams(seed: int, config, tally) -> None:
    """The structure constructor fails on any attempt to open another stream."""
    pre = lc.prefix(1, config)
    log: list = []
    generate(seed, pre, log=log)
    names = sorted({full[len(pre):] for full in log})
    for allowed in (spec3.SHARED_STREAMS, spec3.structure_stream_names("A"), spec3.structure_stream_names("B")):
        limited = lc.diag_streams(seed, pre).restricted(allowed)
        for name in names:
            try:
                limited.stream(name)
                refused = False
            except ForbiddenStream:
                refused = True
            tally.check(refused == (name not in allowed), f"seed {seed}: {name} against {allowed[0]}...")
    for W in WORLDS:
        asked: list = []
        shared = spec3.build_shared_structure(lc.diag_streams(seed, pre, log=asked).restricted(spec3.SHARED_STREAMS))
        tally.check(sorted(asked) == sorted(pre + n for n in spec3.SHARED_STREAMS), f"seed {seed}: shared streams")
        del asked[:]
        spec3.build_structure(lc.diag_streams(seed, pre, log=asked).restricted(spec3.structure_stream_names(W)), W,
                              shared)
        tally.check(sorted(asked) == sorted(pre + n for n in spec3.structure_stream_names(W)),
                    f"seed {seed}: structure streams of {W}")
    # the generator hands every builder restricted streams: a builder that reaches for anything else stops the run
    outside = ("pair/reliability-values", "pair/reliability-assignment", "pair/copy/selection",
               "pair/copy/probability", "A/truth/classes", "B/truth/relations", "A/features/noise",
               "B/errors/extra/s0", "A/copy/decisions")
    for builder in ("build_shared_structure", "build_c", "build_r", "build_e"):
        original = getattr(spec3, builder)
        for name in outside:
            def leaking(streams, *args, _original=original, _name=name):
                streams.stream(_name)
                return _original(streams, *args)

            with mock.patch.object(spec3, builder, leaking):
                try:
                    generate(seed, pre)
                    refused = False
                except ForbiddenStream:
                    refused = True
            tally.check(refused, f"seed {seed}: {builder} could open {name}")


def units1(config) -> list:
    return lc.chunks("structure", config.seeds1, config.chunk) + lc.singles("forbidden", min(4, config.seeds1))


def run1(unit, config, tally) -> None:
    if unit[0] == "structure":
        for seed in range(unit[1], unit[2]):
            run_structure(seed, config, tally)
    else:
        forbidden_streams(unit[1], config, tally)


# ================================================================================================ item 2: section 7.3
def permutation_positions(config) -> range:
    return range(0, PERMUTATIONS, config.perm_step)


def coverage_permutations(low: int, high: int, config, tally) -> None:
    """One schedule (pair seed 0): every word of the coverage shuffle; the counts of arrangement E by source."""
    pre = lc.prefix(2, config)
    base = spec3.build_shared_structure(lc.diag_streams(0, pre))
    _, _, available = spec3.build_r(lc.diag_streams(0, pre), "A")
    table = [[0] * 8 for _ in SOURCES]
    for position in permutation_positions(config)[low:high]:
        target = nth_permutation(position)
        streams = lc.diag_streams(0, pre, overrides={"pair/structure/extra-sources":
                                                     Tape(lc.shuffle_words(SOURCES, target))})
        shared = spec3.build_shared_structure(streams)
        rows, _, _ = spec3.build_e(streams, "A", available, shared)
        counts = Counter(source for source, _, _ in rows)
        tally.check(shared.pairs == base.pairs, f"coverage permutation {position}: the matching moved")
        tally.check(all(shared.extra[target[t]] == lc.SLOTS[t] for t in range(8)),
                    f"coverage permutation {position}: the slots do not follow the permutation")
        tally.check([counts[s] - 40 for s in SOURCES] == list(shared.extra),
                    f"coverage permutation {position}: the report counts do not follow the slots")
        for s in SOURCES:
            table[s][lc.SLOTS.index(counts[s] - 40)] += 1
    tally.table("coverage", table)


def matching_permutations(low: int, high: int, config, tally) -> None:
    pre = lc.prefix(2, config)
    base = spec3.build_shared_structure(lc.diag_streams(0, pre))
    for position in permutation_positions(config)[low:high]:
        streams = lc.diag_streams(0, pre, overrides={"pair/structure/matching":
                                                     Tape(lc.shuffle_words(SOURCES, nth_permutation(position)))})
        shared = spec3.build_shared_structure(streams)
        tally.check(shared.extra == base.extra, f"matching permutation {position}: the coverage moved")
        tally.counts["matching:" + " ".join(f"{i}{j}" for i, j in shared.pairs)] += 1
        tally.counts["matching permutations"] += 1


def nth_permutation(position: int) -> list:
    """The permutation of 0..7 at `position` in the order of itertools.permutations."""
    items, out, weight = list(range(8)), [], PERMUTATIONS
    for n in range(8, 0, -1):
        weight //= n
        index, position = divmod(position, weight)
        out.append(items.pop(index))
    return out


def relabellings(low: int, high: int, config, tally) -> None:
    class_set = set(itertools.permutations(SOURCES, 2))
    relation_set = {(k, frozenset((i, j))) for k, i, j in spec2.relation_assignments()}
    tally.check((len(class_set), len(relation_set)) == (56, 168), "the canonical assignment sets")
    for position in permutation_positions(config)[low:high]:
        p = nth_permutation(position)
        same = ({(p[i], p[j]) for i, j in class_set} == class_set
                and {(p[k], frozenset(p[s] for s in pair)) for k, pair in relation_set} == relation_set)
        tally.check(same, f"relabelling {position} changes an assignment set")


def role_frequencies(seed: int, config, tally) -> None:
    pair = generate(seed, lc.prefix(2, config, "roles/"))
    for W in WORLDS:
        blocks = getattr(pair.on, W).audit_data.blocks
        for b in range(2):
            group = [x for x in blocks if x[0] == "C" and x[1] == b]
            every = Counter({s: 7 for s in SOURCES})
            tally.check(Counter(x[4] for x in group) == every and Counter(x[5] for x in group) == every
                        and {(x[4], x[5]) for x in group} == set(itertools.permutations(SOURCES, 2)),
                        f"seed {seed} {W}: class roles of group {b}")
        report = [x for x in blocks if x[0] == "R"]
        tally.check(Counter(x[3] for x in report) == Counter({s: 21 for s in SOURCES}), f"seed {seed} {W}: heads")
        tally.check(Counter(x[4] for x in report) + Counter(x[5] for x in report) == Counter({s: 42 for s in SOURCES}),
                    f"seed {seed} {W}: inputs")
        tally.check(sorted((x[3], x[4], x[5]) for x in report) == sorted(spec2.relation_assignments()),
                    f"seed {seed} {W}: the report-dependent schedule")


def stream_overrides(seed: int, config, tally) -> None:
    """Every world-specific structure stream of one world leaves the other world's structure as it is."""
    pre = lc.prefix(2, config, "streams/")
    base = generate(seed, pre)
    for W, other_world in (("A", "B"), ("B", "A")):
        for name in spec3.STRUCTURE_STREAMS:
            other = generate(seed, pre, overrides=lc.replaced(seed, pre, [f"{W}/structure/{name}"]))
            tally.check(lc.structure_bytes(other, other_world) == lc.structure_bytes(base, other_world)
                        and other.shared == base.shared, f"seed {seed}: {W}/{name} reached {other_world}")
            tally.check(lc.structure_bytes(other, W) != lc.structure_bytes(base, W),
                        f"seed {seed}: replacing {W}/{name} did not change {W}")
            tally.counts["structure overrides"] += 1
    for name in spec3.SHARED_STREAMS:  # exempt: shared by design
        for tag in range(16):
            other = generate(seed, pre, overrides=lc.replaced(seed, pre, [name], f"shared-{tag}"))
            if other.shared != base.shared:
                break
        tally.check(other.shared != base.shared, f"seed {seed}: {name} never changed the shared structure")
        tally.counts["shared streams changing both worlds"] += all(
            lc.structure_bytes(other, W) != lc.structure_bytes(base, W) for W in WORLDS)


def stream_names(seed: int, config, tally) -> None:
    """A and B share no world-specific stream name."""
    pre = lc.prefix(2, config, "names/")
    pair = generate(seed, pre)
    log: list = []
    streams = lc.diag_streams(seed, pre, log=log)
    asked = {}
    for W in WORLDS:
        del log[:]
        structure, _, links = spec3.build_structure(streams.restricted(spec3.structure_stream_names(W)), W, pair.shared)
        truth, class_of = spec3.build_truth(streams, W)
        spec3.build_features(streams, W, class_of)
        own, _ = spec3.fill_personal_reports(streams, W, structure, truth, pair.on.reliabilities)
        spec3.apply_copying(streams, W, own, links, pair.habits, True)
        asked[W] = set(log)
        tally.check(asked[W] == {f"{pre}{W}/{name}" for name in WORLD_STREAMS},
                    f"seed {seed}: the streams of world {W} are not those of the list")
    tally.check(not asked["A"] & asked["B"], f"seed {seed}: A and B share a world-specific stream")
    del log[:]
    generate(seed, pre, log=log)
    own_names = {name for name in log if not name.startswith(pre + "pair/")}
    tally.check(own_names == asked["A"] | asked["B"], f"seed {seed}: the generator asks for other world streams")


def units2(config) -> list:
    positions = len(permutation_positions(config))
    size = max(1, (positions + 15) // 16)
    units = [u for kind in ("coverage", "matching", "relabel") for u in lc.chunks(kind, positions, size)]
    units += lc.singles("roles", config.roles2) + lc.singles("streams", config.streams2)
    return units + lc.singles("names", config.streams2)


def run2(unit, config, tally) -> None:
    kind = unit[0]
    if kind == "coverage":
        coverage_permutations(unit[1], unit[2], config, tally)
    elif kind == "matching":
        matching_permutations(unit[1], unit[2], config, tally)
    elif kind == "relabel":
        relabellings(unit[1], unit[2], config, tally)
    else:
        {"roles": role_frequencies, "streams": stream_overrides, "names": stream_names}[kind](unit[1], config, tally)


# ================================================================================================ item 3: section 7.4
def shared_part(pair) -> tuple:
    return (pair.shared, pair.habits, pair.on.reliabilities, pair.off.reliabilities, pair.reference_on,
            pair.reference_off)


def isolation(seed: int, config, tally) -> None:
    """Every world-specific stream of one world replaced: the other world is byte-identical."""
    pre = lc.prefix(3, config)
    base = generate(seed, pre)
    for W, other_world in (("A", "B"), ("B", "A")):
        mine, theirs = lc.world_bytes(base, W), lc.world_bytes(base, other_world)
        for name in WORLD_STREAMS:
            # a replacement may repeat the few draws that matter (five flips all 0, say), so further inputs are tried
            # until the stream's own world changes; the other world must stay unchanged in each
            for tag in range(16):
                overrides = lc.replaced(seed, pre, [f"{W}/{name}"], f"intervention-{tag}")
                other = generate(seed, pre, overrides=overrides)
                tally.check(lc.world_bytes(other, other_world) == theirs and shared_part(other) == shared_part(base),
                            f"seed {seed}: {W}/{name} reached world {other_world}")
                if lc.world_bytes(other, W) != mine:
                    break
            else:
                tally.check(False, f"seed {seed}: replacing {W}/{name} never changed world {W}")
            tally.counts["world streams replaced"] += 1


def constructor_signatures(config, tally) -> None:
    """No constructor of one world accepts data of the other."""
    wanted = {"build_truth": ("streams", "W"), "build_features": ("streams", "W", "class_of"),
              "fill_personal_reports": ("streams", "W", "structure", "truth", "reliabilities"),
              "apply_copying": ("streams", "W", "own", "links", "habits", "enabled"),
              "build_structure": ("streams", "W", "shared")}
    for name, parameters in wanted.items():
        tally.check(tuple(inspect.signature(getattr(spec3, name)).parameters) == parameters, f"signature of {name}")


def units3(config) -> list:
    return lc.singles("isolation", config.seeds3) + [("signatures", 0)]


def run3(unit, config, tally) -> None:
    if unit[0] == "isolation":
        isolation(unit[1], config, tally)
    else:
        constructor_signatures(config, tally)


# ================================================================================================ item 4: section 7.5
def by_id(reports) -> dict:
    return {r.id: r for r in reports}


def differing(a, b) -> set:
    """Identifiers of the reports that differ between two report tuples of one structure."""
    return {x.id for x, y in zip(a, b, strict=True) if x != y}


def copy_reports(pair, W: str, b: int) -> list:
    """(original report, copier report, row) of the forty common atoms of a copying pair."""
    low_is_original = pair.habits.original[b] == pair.shared.pairs[b][0]
    return [((c.low_report, c.high_report) if low_is_original else (c.high_report, c.low_report)) + (c,)
            for c in pair.records[W].common if c.pair == b]


def one_trial_per_report(seed: int, config, tally) -> None:
    pre = lc.prefix(4, config, "det/")
    with recorded_streams() as recorder:
        pair = generate(seed, pre)
    draws: Counter = Counter()
    for name, stream, _ in recorder.opened:
        if "/errors/" in name:
            draws[name] += stream.draws
    expected: Counter = Counter()
    for W in WORLDS:
        structure = getattr(pair.on, W).audit_data.structure
        keys = [row.key for row in structure if row.key != "EXTRA"]
        tally.check(len(keys) == len(set(keys)) == 728, f"seed {seed} {W}: the core keys are not unique")
        for row in structure:
            expected[f"{W}/errors/{'extra' if row.key == 'EXTRA' else 'core'}/s{row.source}"] += 1
    tally.check(draws == expected, f"seed {seed}: the error streams are not consumed once per report")


HALF = [L // 2, L // 2]


def forced(half: bool = True) -> dict:
    """The copying probability one half: both decisions occur among the forty common atoms."""
    return {"pair/copy/probability": Tape(HALF)} if half else {}


def flipped_trial(seed: int, stream_prefix: str, base, W: str, report: str):
    """The pair in which the personal trial of one report lies on the other side of its reliability threshold."""
    structure = getattr(base.on, W).audit_data.structure
    trials = base.records[W].trials
    row = structure[int(report[1:])]
    s = row.source
    new = 999 if trials[int(report[1:])] < base.on.reliabilities[s] else 0
    if row.key == "EXTRA":  # drawn in final row order
        mine = [n for n, r in enumerate(structure) if r.source == s and r.key == "EXTRA"]
        name = f"{W}/errors/extra/s{s}"
    else:  # drawn in the order of the canonical keys
        mine = [n for _, n in sorted((r.key, n) for n, r in enumerate(structure)
                                     if r.source == s and r.key != "EXTRA")]
        name = f"{W}/errors/core/s{s}"
    words = [new if structure[n].id == report else trials[n] for n in mine]
    return generate(seed, stream_prefix, overrides={**forced(), name: Tape(words)})


def check_flip(base, other, W: str, report: str, tally, text: str) -> None:
    """One trial across its threshold changes exactly its report, and the copy where that decision is used."""
    published = {report}
    for b in base.habits.active:
        for original, copier, row in copy_reports(base, W, b):
            if row.used_on and original == report:
                published.add(copier)
            if row.used_on and copier == report:
                published = set()  # an overridden copier trial changes no published sign
    record, changed = base.records[W], other.records[W]
    tally.check(differing(record.own, changed.own) == {report}, f"{text}: the personal reports")
    tally.check([n for n, (a, b) in enumerate(zip(record.trials, changed.trials)) if a != b] == [int(report[1:])],
                f"{text}: the trials")
    before, after = getattr(base.off, W).system_input.reports, getattr(other.off, W).system_input.reports
    tally.check(differing(before, after) == {report}, f"{text}: the signs without copying")
    before, after = getattr(base.on, W).system_input.reports, getattr(other.on, W).system_input.reports
    tally.check(differing(before, after) == published, f"{text}: the published signs with copying")
    other_world = "B" if W == "A" else "A"
    tally.check(lc.world_bytes(other, other_world) == lc.world_bytes(base, other_world)
                and record.common == changed.common and lc.structure_bytes(other, W) == lc.structure_bytes(base, W)
                and base.habits == other.habits and base.shared == other.shared, f"{text}: something else moved")


def categories(pair, W: str) -> dict:
    """One report of every kind of personal trial."""
    structure = getattr(pair.on, W).audit_data.structure
    common = {r for c in pair.records[W].common for r in (c.low_report, c.high_report)}
    out: dict = {}
    for row in structure:
        if row.key != "EXTRA":
            out.setdefault(f"core {row.key[0]}", row.id)
        elif row.id not in common:
            out.setdefault("single E", row.id)
    for c in pair.records[W].common:
        if c.pair not in pair.habits.active:
            out.setdefault("common of an inactive pair", c.low_report)
    for b in pair.habits.active:
        for original, copier, row in copy_reports(pair, W, b):
            out.setdefault("original, decision used" if row.used_on else "original, decision not used", original)
            out.setdefault("copier, overridden" if row.used_on else "copier, not copied", copier)
    return out


CATEGORIES = ("core C", "core R", "single E", "common of an inactive pair", "original, decision used",
              "original, decision not used", "copier, overridden", "copier, not copied")


def threshold(seed: int, config, tally) -> None:
    pre = lc.prefix(4, config, "det/")
    base = generate(seed, pre, overrides=forced())
    for W in WORLDS:
        chosen = categories(base, W)
        for category, report in chosen.items():
            other = flipped_trial(seed, pre, base, W, report)
            check_flip(base, other, W, report, tally, f"seed {seed} {W} {report} ({category})")
            tally.counts[f"exercised:{category}"] += 1


def all_common(seed: int, W: str, config, tally) -> None:
    pre = lc.prefix(4, config, "det/")
    base = generate(seed, pre, overrides=forced())
    for c in base.records[W].common:
        for report in (c.low_report, c.high_report):
            other = flipped_trial(seed, pre, base, W, report)
            check_flip(base, other, W, report, tally, f"seed {seed} {W} {report}")
            tally.counts["common reports flipped"] += 1


def share_change(seed: int, config, tally) -> None:
    """A change of one copying share changes that copier's decisions, its published signs and its reference only."""
    pre = lc.prefix(4, config, "det/")
    base = generate(seed, pre)
    for position, b in enumerate(base.habits.active):
        for new in (0, L, (base.habits.K[b] + L // 2) % (L + 1)):
            words = [base.habits.K[x] for x in base.habits.active]
            words[position] = new
            other = generate(seed, pre, overrides={"pair/copy/probability": Tape(words)})
            text = f"seed {seed} pair {b} K {new}"
            tally.check(other.habits.active == base.habits.active and other.habits.original == base.habits.original
                        and other.habits.copier == base.habits.copier
                        and other.habits.K == {**base.habits.K, b: new}
                        and other.shared == base.shared and other.on.reliabilities == base.on.reliabilities
                        and other.reference_off == base.reference_off, f"{text}: habits or shared quantities")
            check_share_worlds(base, other, b, new, tally, text)
            check_share_reference(base, other, b, new, tally, text)


def check_share_worlds(base, other, b: int, new: int, tally, text: str) -> None:
    for W in WORLDS:
        old, record = base.records[W], other.records[W]
        before, after = getattr(base.on, W), getattr(other.on, W)
        tally.check(old.own == record.own and old.trials == record.trials
                    and getattr(base.off, W) == getattr(other.off, W) and before.scoring_data == after.scoring_data
                    and before.audit_data == after.audit_data
                    and before.system_input.features == after.system_input.features, f"{text} {W}: below the copies")
        wanted_rows, wanted = [], set()
        own = by_id(old.own)
        copiers = {copier: original for original, copier, _ in copy_reports(base, W, b)}
        for row in old.common:
            if row.pair == b:
                decision = row.q < new
                copier, original = next((c, copiers[c]) for c in (row.low_report, row.high_report) if c in copiers)
                previous = own[original if row.used_on else copier].polarity
                if previous != own[original if decision else copier].polarity:
                    wanted.add(copier)
                row = row._replace(would_copy=decision, used_on=decision)
            wanted_rows.append(row)
        tally.check(tuple(wanted_rows) == record.common, f"{text} {W}: the decisions")
        tally.check(differing(before.system_input.reports, after.system_input.reports) == wanted,
                    f"{text} {W}: the published signs")
        tally.counts["published signs moved by a share"] += len(wanted)


def check_share_reference(base, other, b: int, new: int, tally, text: str) -> None:
    s, o = base.habits.copier[b], base.habits.original[b]
    n = 131 + base.shared.extra[s]
    r = [Fraction(v, 1000) for v in base.on.reliabilities]
    wanted = list(base.reference_on)
    wanted[s] = r[s] + Fraction(40 * new, n * L) * (r[o] - r[s])
    tally.check(list(other.reference_on) == wanted, f"{text}: the reference")
    tally.counts["references moved by a share"] += wanted[s] != base.reference_on[s]


def extra_stream(seed: int, config, tally) -> None:
    """One source's E stream changes only that source's E reports and their copies. A replaced stream may leave every
    report of a reliable source as it was (each trial on the same side of the threshold), so a single case need not
    change anything; `judge4` requires that the cases together did."""
    pre = lc.prefix(4, config, "det/")
    base = generate(seed, pre)
    for W, other_world in (("A", "B"), ("B", "A")):
        structure = getattr(base.on, W).audit_data.structure
        for s in SOURCES:
            other = generate(seed, pre, overrides=lc.replaced(seed, pre, [f"{W}/errors/extra/s{s}"]))
            mine = {r.id for r in structure if r.source == s and r.key == "EXTRA"}
            copies = {copier for b in base.habits.active if base.habits.original[b] == s
                      for _, copier, _ in copy_reports(base, W, b)}
            personal = differing(base.records[W].own, other.records[W].own)
            off = differing(getattr(base.off, W).system_input.reports, getattr(other.off, W).system_input.reports)
            on = differing(getattr(base.on, W).system_input.reports, getattr(other.on, W).system_input.reports)
            tally.check(personal <= mine and off == personal and on <= mine | copies,
                        f"seed {seed} {W}: the E stream of s{s}")
            tally.counts["E streams replaced"] += 1
            tally.counts["E streams replaced that changed a report"] += bool(personal)
            tally.check(lc.world_bytes(other, other_world) == lc.world_bytes(base, other_world),
                        f"seed {seed}: the E stream of {W} s{s} reached {other_world}")


def empty_pairs() -> list:
    return [[0, 0, 0, 0] for _ in SOURCE_PAIRS]


def error_statistics(low: int, high: int, config, tally) -> None:
    """The counts of the diagnostic of section 7.5 (world A of each seed, fixed reliabilities, personal correctness),
    the used copying decisions of the same worlds and the count invariants."""
    pre = lc.prefix(4, config, "stat/")
    within, between = [[0, 0, 0, 0] for _ in SOURCES], empty_pairs()
    for seed in range(low, high):
        pair = generate(seed, pre, reliabilities=FIXED_R)
        world = pair.on.A
        truth = set(world.scoring_data.true_atoms)
        by_source: list = [[] for _ in SOURCES]
        of = {}
        for r in pair.records["A"].own:  # personal reports, in final report order
            ok = (r.atom in truth) == (r.polarity == ser.POS)
            by_source[r.source].append(ok)
            of[r.source, r.atom] = ok
        for s in SOURCES:
            for a, b in zip(by_source[s][0::2], by_source[s][1::2]):
                within[s][2 * (not a) + (not b)] += 1
        for block in world.audit_data.blocks:
            if block[0] == "C":
                _, _, x, y, i, j = block
                members = [(i, 0), (j, 1)]
            elif block[0] == "R":
                _, x, y, k, i, j, bit = block
                members = [(i, 2 + bit), (j, 3 - bit), (k, 4)]
            else:
                _, x, y, a, b = block
                members = [(a, 2)] + ([(b, 2)] if b is not None else [])
            for (s, p), (t, q) in itertools.combinations(sorted(members), 2):
                first = of[s, ser.AtomId(ser.RELATION, p, (x, y))]
                second = of[t, ser.AtomId(ser.RELATION, q, (x, y))]
                between[SOURCE_PAIRS.index((s, t))][2 * (not first) + (not second)] += 1
        for b in pair.habits.active:
            rows = [c for c in pair.records["A"].common if c.pair == b]
            tally.check(len(rows) == 40, f"seed {seed}: pair {b} has not forty decisions")
            tally.row("copying", [seed, b, sum(c.used_on for c in rows), str(pair.habits.K[b])])
        record_counts(seed, pair, tally)
        tally.counts["worlds"] += 1
    tally.table("within", within)
    tally.table("between", between)


def record_counts(seed: int, pair, tally) -> None:
    """Item 5: the counts of every world of the statistical runs."""
    for text in lc.count_failures(pair):
        tally.row("count failures", [seed, text])
    tally.counts["pairs counted"] += 1


def copy_rules(seed: int, config, tally) -> None:
    """The published signs are the personal ones, except that a used decision publishes the original's personal sign;
    the decision is q < K. Written out from the meaning, for both worlds."""
    pair = generate(seed, lc.prefix(4, config, "det/"))
    habits = pair.habits
    for W in WORLDS:
        own = {r.id: r.polarity for r in pair.records[W].own}
        wanted = dict(own)
        for c in pair.records[W].common:
            if c.pair not in habits.active:
                tally.check(c.q is None and not (c.would_copy or c.used_on), f"seed {seed} {W}: an inactive pair")
        for b in habits.active:
            for original, copier, row in copy_reports(pair, W, b):
                decision = row.q < habits.K[b]
                tally.check(row.would_copy == decision and row.used_on == decision,
                            f"seed {seed} {W} pair {b}: the decision is not q < K")
                if decision:
                    wanted[copier] = own[original]
        published = {r.id: r.polarity for r in getattr(pair.on, W).system_input.reports}
        tally.check(published == wanted, f"seed {seed} {W}: the published signs with copying")
    tally.counts["pairs with copy rules checked"] += 1


def matched_version(seed: int, config, tally) -> None:
    """Without copying the published reports are the personal ones of the version with copying."""
    pair = generate(seed, lc.prefix(4, config, "det/"))
    for W in WORLDS:
        off = getattr(pair.off, W)
        tally.check(off.system_input.reports == pair.records[W].own, f"seed {seed} {W}: other personal reports")
        tally.check(not any(c.used_off for c in pair.records[W].common), f"seed {seed} {W}: a copy without copying")


def reference_formula(seed: int, config, tally) -> None:
    """rho_s = r_s + 40 c / n_s (r_o - r_s) for a copier, r_s for everybody else and without copying."""
    pair = generate(seed, lc.prefix(4, config, "det/"))
    habits = pair.habits
    r = [Fraction(v, 1000) for v in pair.on.reliabilities]
    wanted = list(r)
    for b in habits.active:
        s, o = habits.copier[b], habits.original[b]
        n = sum(x.source == s for x in pair.on.A.system_input.reports)
        wanted[s] = r[s] + Fraction(40, n) * Fraction(habits.K[b], L) * (r[o] - r[s])
    tally.check(list(pair.reference_on) == wanted, f"seed {seed}: the reference with copying")
    tally.check(list(pair.reference_off) == r, f"seed {seed}: the reference without copying")


def units4(config) -> list:
    units = lc.singles("trials", config.trials4) + lc.singles("threshold", config.threshold4)
    units += [u for kind in ("copies", "matched", "reference") for u in lc.singles(kind, config.trials4)]
    units += [("all common", seed, W) for seed in range(config.all_common4) for W in WORLDS]
    units += lc.singles("share", config.share4) + lc.singles("extra", config.extra4)
    return units + lc.chunks("statistics", config.worlds4, config.chunk)


def run4(unit, config, tally) -> None:
    kind = unit[0]
    if kind == "statistics":
        error_statistics(unit[1], unit[2], config, tally)
    elif kind == "all common":
        all_common(unit[1], unit[2], config, tally)
    else:
        {"trials": one_trial_per_report, "threshold": threshold, "share": share_change, "extra": extra_stream,
         "copies": copy_rules, "matched": matched_version, "reference": reference_formula}[kind](unit[1], config, tally)
