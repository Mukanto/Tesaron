"""Items 6 to 10 of task 5: multiplicity and truth, rule validity, eligibility, reproducibility and coverage, the
independence of the habits. A unit writes into a `Tally`; nothing is judged here (see `large_judge.py`)."""

from __future__ import annotations

import concurrent.futures
import contextlib
import hashlib
import itertools
from collections import Counter
from unittest import mock

import large_common as lc
from large_common import L, SOURCES, WORLDS, Tape, generate, spec3
from large_items import differing, record_counts, truth_patch, relations

from worldgen import adapter, eligibility, measures
from worldgen import serialize as ser
from worldgen import spec2
from worldgen.streams import DrawFailure, Streams

from audit.v04.diagnosis import closure_of
from audit.v04.prestudy import conflict_atoms
from audit.v06.estimate import s12_facts
from tesaron.atoms import Atom
from tesaron.enums import Channel

EXTRA = "EXTRA"


# ================================================================================================ item 6: section 7.7
def multiplicities(world) -> tuple:
    counts = Counter(r.atom for r in world.system_input.reports)
    return tuple(counts[a] for a in lc.relation_atoms())


def structure_and_multiplicities(pair) -> list:
    out = []
    for W in WORLDS:
        world = getattr(pair.on, W)
        tables = spec3.public_tables(world)
        out.append((tables["structure"], tables["keys"], tables["blocks"], multiplicities(world)))
    return out


def interventions6(base):
    """(name, truth change, overrides): the dependency tests of section 7.7; they may break the theory."""
    reported = {W: {r.atom for r in getattr(base.on, W).system_input.reports} for W in WORLDS}

    def exchanged(W, truth, class_of):
        return ({a: (1 - v if a.family == ser.CLASS else v) for a, v in truth.items()}, [1 - c for c in class_of])

    flips = {f"{W}/features/flips": Tape([1 if f else 0 for f in getattr(base.on, W).audit_data.flips])
             for W in WORLDS}
    yield "base bits flipped", relations(lambda W, a, v: 1 - v), {}
    yield "all true", relations(lambda W, a, v: 1), {}
    yield "all false", relations(lambda W, a, v: 0), {}
    yield "reported true", relations(lambda W, a, v: int(a in reported[W])), {}
    yield "reported false", relations(lambda W, a, v: int(a not in reported[W])), {}
    yield "classes exchanged, flips reversed", exchanged, flips


def truth_interventions(seed: int, config, tally) -> None:
    pre = lc.prefix(6, config, "det/")
    base = generate(seed, pre)
    expected = structure_and_multiplicities(base)
    tally.check(all(len(v[3]) == 1900 and sum(v[3]) == 1080 for v in expected), f"seed {seed}: 1,900 multiplicities")
    for name, change, overrides in interventions6(base):
        with truth_patch(change):
            other = generate(seed, pre, overrides=overrides)
        tally.check(structure_and_multiplicities(other) == expected, f"seed {seed}: {name} moved the structure")
        for W in WORLDS:
            a, b = getattr(other.on, W), getattr(base.on, W)
            tally.check(a.system_input != b.system_input or a.scoring_data != b.scoring_data,
                        f"seed {seed} {W}: the intervention {name} changed nothing")
    tally.counts["seeds"] += 1


def truth_statistics(low: int, high: int, config, tally) -> None:
    """Multiplicity and truth of the 380 atoms of each predicate, world A of each seed."""
    pre = lc.prefix(6, config, "stat/")
    atoms = lc.relation_atoms()
    table = [[[0, 0], [0, 0], [0, 0]] for _ in range(5)]
    for seed in range(low, high):
        pair = generate(seed, pre)
        truth = set(pair.on.A.scoring_data.true_atoms)
        for atom, m in zip(atoms, multiplicities(pair.on.A)):
            table[atom.index][m][atom in truth] += 1
        record_counts(seed, pair, tally)
        tally.counts["worlds"] += 1
    tally.table("multiplicity and truth", table)


def units6(config) -> list:
    return lc.singles("interventions", config.det6) + lc.chunks("statistics", config.worlds6, config.chunk)


def run6(unit, config, tally) -> None:
    if unit[0] == "interventions":
        truth_interventions(unit[1], config, tally)
    else:
        truth_statistics(unit[1], unit[2], config, tally)


# ================================================================================================ item 7: section 7.8
def parity_conflicts(world) -> tuple:
    """(conflicted atoms, implicated report ids) by the parities of section 4.4 on the realised errors."""
    errors = eligibility.report_errors(world)
    rows = {(r.source, r.atom): r.id for r in world.system_input.reports}
    conflicts, implicated = set(), []
    for block in world.audit_data.blocks:
        if block[0] == "C":
            _, _, x, y, i, j = block
            keys = [(i, ser.AtomId(ser.RELATION, 0, (x, y))), (j, ser.AtomId(ser.RELATION, 1, (x, y)))]
            z = world.audit_data.flips[x // 4] ^ errors[keys[0]] ^ errors[keys[1]]
        elif block[0] == "R":
            _, x, y, k, i, j, bit = block
            keys = [(i, ser.AtomId(ser.RELATION, 2 + bit, (x, y))), (j, ser.AtomId(ser.RELATION, 3 - bit, (x, y))),
                    (k, ser.AtomId(ser.RELATION, 4, (x, y)))]
            z = errors[keys[0]] ^ errors[keys[1]] ^ errors[keys[2]]
        else:
            _, x, y, a, b = block
            if b is None:
                continue
            keys = [(s, ser.AtomId(ser.RELATION, 2, (x, y))) for s in (a, b)]
            z = errors[keys[0]] ^ errors[keys[1]]
        if z:
            conflicts.add(adapter.atom(keys[-1][1]))
            implicated += [rows[k] for k in keys]
    return frozenset(conflicts), tuple(sorted(implicated))


def rule_validity(seed: int, config, tally) -> None:
    """Both worlds, both versions: every ground instance, the closure of the correct facts, and on the A worlds the
    general closure against the parity calculation."""
    pair = generate(seed, lc.prefix(7, config))
    for version, chosen in (("on", pair.on), ("off", pair.off)):
        for W in WORLDS:
            world, text = getattr(chosen, W), f"seed {seed} {version}.{W}"
            try:
                instances = lc.helpers.check_validity(world)
            except AssertionError as error:
                tally.check(False, f"{text}: {error}")
                continue
            tally.check(instances == 3040, f"{text}: {instances} ground instances")
            tally.counts["ground instances"] += instances
            adapted = adapter.adapt(world.system_input)
            truth = eligibility.true_atom_set(world.scoring_data)
            correct = frozenset((Channel.POS if a in truth else Channel.NEG, a) for a in adapted.vocabulary)
            closure = closure_of(correct, adapted.rules, adapted.vocabulary)
            tally.check(closure == correct and conflict_atoms(closure) == frozenset(), f"{text}: the closure")
            if W == "A":
                closure = closure_of(s12_facts(adapted.reports, adapted.class_units), adapted.rules,
                                     adapted.vocabulary)
                rows, atoms = measures.local_oracle(adapted.reports, measures.observed_classes(adapted.class_units))
                tally.check(conflict_atoms(closure) == atoms and parity_conflicts(world) == (atoms, rows),
                            f"{text}: the closure and the parity calculation")
                tally.counts["implicated rows"] += len(rows)
            tally.counts["worlds"] += 1
    tally.counts["pairs"] += 1


def truth_tables(config, tally) -> None:
    """Every row of both truth tables closes locally, and the validity check sees one wrong truth value."""
    pair = generate(0, lc.prefix(7, config))
    world = pair.on.A
    adapted = adapter.adapt(world.system_input)
    args = ("e00", "e01")
    channel = {0: Channel.NEG, 1: Channel.POS}

    def closed(facts):
        return closure_of(frozenset(facts), adapted.rules, adapted.vocabulary) - frozenset(facts)

    for c, r0, r1 in ((0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 0)):
        facts = [(Channel.POS, Atom(f"c{c}", (args[0],))), (channel[r0], Atom("r0", args))]
        tally.check(closed(facts) == {(channel[r1], Atom("r1", args))}, f"truth table of r1, row {c} {r0}")
    for r2, r3, r4 in ((0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 0)):
        facts = [(channel[r2], Atom("r2", args)), (channel[r3], Atom("r3", args))]
        tally.check(closed(facts) == {(channel[r4], Atom("r4", args))}, f"truth table of r4, row {r2} {r3}")
    atom = next(a for a in world.scoring_data.true_atoms if a.family == ser.RELATION and a.index == 4)
    wrong = spec2.ScoringData(tuple(a for a in world.scoring_data.true_atoms if a != atom),
                              world.scoring_data.reliabilities)
    try:
        lc.helpers.check_validity(spec2.World(world.system_input, wrong, world.audit_data))
        seen = False
    except AssertionError:
        seen = True
    tally.check(seen, "the validity check does not see a wrong truth value")


def units7(config) -> list:
    return lc.singles("rules", config.pairs7) + [("truth tables", 0)]


def run7(unit, config, tally) -> None:
    if unit[0] == "rules":
        rule_validity(unit[1], config, tally)
    else:
        truth_tables(config, tally)


# ================================================================================================ item 8: section 7.9
def _structural(names, flipped=None, toggle=False) -> dict:
    return {"names": names, "flipped": flipped, "toggle": toggle, "words": {}, "copy": False, "common_wrong": False,
            "copy_names": ()}


def _copying(words, names=(), common_wrong=False) -> dict:
    return {"names": (), "flipped": None, "toggle": False, "words": words, "copy": True, "common_wrong": common_wrong,
            "copy_names": names}


def variants8() -> dict:
    out = {
        "base": _structural(()),
        "topic placements": _structural(("B/structure/class-topics", "B/structure/relation-topics",
                                         "B/structure/class-assignments", "B/structure/relation-assignments")),
        "orientations": _structural(("B/structure/orientations",)),
        "extra allocations": _structural(("pair/structure/matching", "pair/structure/extra-sources",
                                          "B/structure/extra-topics")),
        "row order": _structural(("B/structure/row-order",)),
        "true classes": _structural(("B/truth/classes",)),
        "relation truth bits": _structural(("B/truth/relations",)),
        "C input errors": _structural((), toggle=True),
        "feature flips": _structural((), flipped=(0, 2)),
    }
    copying = {"copy never": ({"pair/copy/probability": [0, 0]}, ()),
               "copy always": ({"pair/copy/probability": [L, L]}, ())}
    for chosen in itertools.combinations(range(4), 2):
        order = list(chosen) + [b for b in range(4) if b not in chosen]
        copying[f"copy selection {chosen[0]}{chosen[1]}"] = ({"pair/copy/selection": lc.shuffle_words(range(4), order)},
                                                             ())
    for first, second in itertools.product((0, 1), repeat=2):
        copying[f"copy direction {first}{second}"] = ({"pair/copy/direction": [first, second]}, ())
    half = [L // 2, L // 2]
    copying["copy share replaced"] = ({}, ("pair/copy/probability",))
    copying["copy trials all copy"] = ({"pair/copy/probability": half, "B/copy/decisions": [0] * 80}, ())
    copying["copy trials none"] = ({"pair/copy/probability": half, "B/copy/decisions": [L - 1] * 80}, ())
    copying["copy trials replaced"] = ({}, ("B/copy/decisions",))
    for name, (words, names) in copying.items():
        out[name] = _copying(words, names)
        out[f"{name}, originals' common reports wrong"] = _copying(words, names, True)
    return out


def patterns8() -> list:
    """(name, wrong keys or None for every report, correct D, wrong D, eligible) at g = 2."""
    (k1, i1, j1), (k2, i2, j2) = spec2.relation_assignments()[0], spec2.relation_assignments()[100]
    r_head, r_input = ("R", k1, i1, j1, 2), ("R", k2, i2, j2, 0)
    c_head, c_input = ("C", 0, 1, 2, 1), ("C", 1, 3, 4, 0)
    n = 56 * 2
    return [("all correct", (), 0, n, False), ("all wrong", None, n + 168, 0, False),
            ("one R head wrong", (r_head,), 1, n, True), ("one R input wrong", (r_input,), 0, n + 1, False),
            ("both R perturbations", (r_head, r_input), 1, n + 1, True),
            ("one C head wrong", (c_head,), 1, n - 1, True), ("one C input wrong", (c_input,), 0, n, False)]


def variant_overrides(seed: int, stream_prefix: str, variant: dict) -> dict:
    out = lc.replaced(seed, stream_prefix, variant["names"] + variant["copy_names"])
    out.update({name: Tape(words) for name, words in variant["words"].items()})
    if variant["flipped"] is not None:
        out["B/features/flips"] = Tape([0 if b in variant["flipped"] else 1 for b in range(5)])
    return out


def wrong_reports(probe, variant: dict, keys) -> set:
    """The B reports whose personal trial is to be wrong."""
    structure = probe.on.B.audit_data.structure
    if keys is None:
        wrong = {r.id for r in structure}
    else:
        wrong = {r.id for r in structure if r.key != EXTRA and r.key in keys}
    if variant["toggle"]:
        inputs = set(sorted(r.key for r in structure if r.key != EXTRA and r.key[0] == "C" and r.key[4] == 0)[::3])
        wrong ^= {r.id for r in structure if r.key in inputs}
    if variant["common_wrong"]:
        for c in probe.records["B"].common:
            if c.pair in probe.habits.active:
                low = probe.habits.original[c.pair] == probe.shared.pairs[c.pair][0]
                wrong.add(c.low_report if low else c.high_report)
    return wrong


def perturbations(seed: int, name: str, config, tally) -> None:
    """The perturbation table with actual closures under one variant, with and without copying."""
    pre = lc.prefix(8, config)
    variant = variants8()[name]
    overrides = variant_overrides(seed, pre, variant)
    probe = generate(seed, pre, overrides=overrides)
    plain = generate(seed, pre)
    if variant["names"] and name != "base":
        changed = (lc.world_bytes(probe, "B") != lc.world_bytes(plain, "B"))
        tally.check(changed, f"seed {seed}: the variant {name} changed nothing")
    if variant["flipped"] is not None:
        tally.check(probe.on.B.audit_data.flips == (1, 0, 1, 0, 0), f"seed {seed}: the flips of {name}")
    for pattern, keys, correct, wrong, eligible in patterns8():
        chosen = wrong_reports(probe, variant, keys)
        errors = lc.helpers.error_overrides(probe.on.B.audit_data.structure, "B", wrong_ids=chosen)
        pair = generate(seed, pre, overrides={**overrides, **errors})
        moved = len(differing(pair.on.B.system_input.reports, pair.off.B.system_input.reports))
        tally.counts["signs moved by copying"] += moved
        for version, world in (("on", pair.on.B), ("off", pair.off.B)):
            counts = eligibility.closure_counts(world)
            tally.check((counts.d_correct, counts.d_wrong) == (correct, wrong) and counts.eligible == eligible
                        and eligibility.formula_counts(world) == (correct, wrong)
                        and eligibility.formula_eligible(world) == eligible,
                        f"seed {seed} {name} / {pattern} / {version}: {(counts.d_correct, counts.d_wrong)}")
            tally.counts["closures"] += 1
    tally.counts["variants"] += 1


REJECTED = 2**64 - 1


def rejected_words(config, tally) -> None:
    """Exactly 64 rejected words in a row are fatal, without a substituted seed."""
    pre, seed = lc.prefix(8, config, "rejected/"), 12
    cases = [("pair/reliability-values", [REJECTED] * 64, 0), ("A/structure/class-topics", [REJECTED] * 64, 0),
             ("B/errors/extra/s3", [REJECTED] * 64, 0), ("B/copy/decisions", [L] * 64, 0),
             ("pair/structure/matching", [0] + [REJECTED] * 64, 1)]  # the first draw is below 8 and rejects nothing
    for name, words, index in cases:
        log: list = []
        try:
            generate(seed, pre, overrides={name: Tape(words)}, log=log)
            found = None
        except DrawFailure as error:
            found = (error.seed, error.stream_name, error.draw_index)
        tally.check(found == (seed, pre + name, index), f"64 rejected words in {name}: {found}")
        tally.check(log.count(pre + name) == 1, f"{name} was opened again after the failure")
    streams = lc.diag_streams(seed, pre, overrides={"x": Tape([REJECTED] * 63 + [7])})
    tally.check(streams.stream("x").uniform_below(1000) == 7, "63 rejected words are accepted")


def study_ledger(config, tally) -> None:
    """Every proposed seed appears once; an ineligible pair is not replaced."""
    pre = lc.prefix(8, config, "ledger/")

    def judge(seed):
        pair = generate(seed, pre)
        if seed == 2:  # an ineligible pair: every B report personally correct
            errors = lc.helpers.error_overrides(pair.on.B.audit_data.structure, "B")
            pair = generate(seed, pre, overrides=errors)
        return eligibility.is_eligible(pair.on.B)

    entries = eligibility.ledger(range(5), judge)
    tally.check([s for s, _ in entries] == [0, 1, 2, 3, 4]
                and [ok for _, ok in entries] == [True, True, False, True, True], f"the ledger: {entries}")
    try:
        eligibility.ledger([1, 2, 1], judge)
        refused = False
    except ValueError:
        refused = True
    tally.check(refused, "a seed proposed twice is accepted by the ledger")


def units8(config) -> list:
    names = config.variants8 or tuple(variants8())
    units = [("perturbations", seed, name) for seed in range(config.seeds8) for name in names]
    return units + [("rejected words", 0), ("ledger", 0)]


def run8(unit, config, tally) -> None:
    if unit[0] == "perturbations":
        perturbations(unit[1], unit[2], config, tally)
    elif unit[0] == "rejected words":
        rejected_words(config, tally)
    else:
        study_ledger(config, tally)


# ============================================================================================== item 9: 7.10, 7.12, 7.1
def digest(pair) -> str:
    """SHA-256 of everything a pair consists of."""
    private = spec3.private_tables(pair)
    data = [lc.world_bytes(pair, W) for W in WORLDS] + [private["pairs.tsv"], private["sources.tsv"]]
    data.append(repr((pair.shared, pair.habits, pair.reference_on, pair.reference_off)).encode())
    return hashlib.sha256(b"\0".join(data)).hexdigest()


def digests(config, seeds=range(4)) -> list:
    return [digest(generate(seed, lc.prefix(9, config, "repro/"))) for seed in seeds]


def reproducibility(seed: int, config, tally) -> None:
    pre = lc.prefix(9, config, "repro/")
    pair = generate(seed, pre)
    tally.check(digest(pair) == digest(generate(seed, pre)), f"seed {seed}: not the same twice")
    world_b_first(seed, pre, pair, tally)
    one_stream_one_source(seed, pre, pair, tally)
    structural_interventions(seed, pre, pair, tally)
    tally.counts["seeds"] += 1


def world_b_first(seed: int, stream_prefix: str, pair, tally) -> None:
    """The worlds built by hand in the other order."""
    streams = lc.diag_streams(seed, stream_prefix)
    shared = spec3.build_shared_structure(streams)
    structures = {W: spec3.build_structure(streams, W, shared) for W in ("B", "A")}
    habits = spec3.draw_habits(streams, shared.pairs)
    R = spec2.draw_reliabilities(streams)
    tally.check((shared, habits, R) == (pair.shared, pair.habits, pair.on.reliabilities),
                f"seed {seed}: the shared part depends on the order")
    for W in ("B", "A"):
        structure, blocks, links = structures[W]
        truth, class_of = spec3.build_truth(streams, W)
        features, flips = spec3.build_features(streams, W, class_of)
        own, trials = spec3.fill_personal_reports(streams, W, structure, truth, R)
        on, _ = spec3.apply_copying(streams, W, own, links, habits, True)
        world = getattr(pair.on, W)
        tally.check(on == world.system_input.reports and own == getattr(pair.off, W).system_input.reports
                    and features == world.system_input.features and structure == world.audit_data.structure
                    and blocks == world.audit_data.blocks and trials == pair.records[W].trials
                    and tuple(sorted(a for a, v in truth.items() if v)) == world.scoring_data.true_atoms,
                    f"seed {seed}: world {W} depends on the order of construction")


def one_stream_one_source(seed: int, stream_prefix: str, pair, tally) -> None:
    """One error stream touches the personal reports of one source (of none, if every trial of a reliable source stays
    on its side of the threshold; the cases that do change are counted and `judge9` requires some)."""
    for W in WORLDS:
        for s in SOURCES:
            for kind in ("core", "extra"):
                other = generate(seed, stream_prefix,
                                 overrides=lc.replaced(seed, stream_prefix, [f"{W}/errors/{kind}/s{s}"]))
                base = getattr(pair.off, W).system_input.reports
                changed = {r.source for r, q in zip(base, other.records[W].own) if r != q}
                published = {r.source for r, q in zip(getattr(pair.on, W).system_input.reports,
                                                      getattr(other.on, W).system_input.reports) if r != q}
                copiers = {pair.habits.copier[b] for b in pair.habits.active if pair.habits.original[b] == s}
                tally.check(changed <= {s} and published <= {s} | (copiers if kind == "extra" else set()),
                            f"seed {seed} {W} {kind}/s{s}: sources {changed}, published {published}")
                tally.counts["error streams replaced that changed a report"] += bool(changed)


def structural_interventions(seed: int, stream_prefix: str, pair, tally) -> None:
    """The trial of a canonical key survives every structural intervention; E and core cursors are independent."""
    streams = lc.diag_streams(seed, stream_prefix)
    for W in WORLDS:
        structure = getattr(pair.on, W).audit_data.structure
        base = spec2.core_trials(streams, W, structure)
        for name in spec3.STRUCTURE_STREAMS:
            other = generate(seed, stream_prefix,
                             overrides=lc.replaced(seed, stream_prefix, [f"{W}/structure/{name}"]))
            realised = {row.key: v for row, v in zip(getattr(other.on, W).audit_data.structure, other.records[W].trials)
                        if row.key != EXTRA}
            tally.check(realised == base, f"seed {seed} {W}/{name}: the core trials moved")
        for kind, untouched in (("core", True), ("extra", False)):
            names = [f"{W}/errors/{kind}/s{s}" for s in SOURCES]
            other = generate(seed, stream_prefix, overrides=lc.replaced(seed, stream_prefix, names))
            trials = list(zip(structure, pair.records[W].trials, other.records[W].trials))
            kept = all(a == b for row, a, b in trials if (row.key == EXTRA) is untouched)
            moved = any(a != b for row, a, b in trials if (row.key == EXTRA) is not untouched)
            tally.check(kept and moved, f"seed {seed} {W}: the {kind} streams")


def in_any_order(config, tally) -> None:
    pre = lc.prefix(9, config, "repro/")
    seeds = list(range(config.repro9))
    ascending = {s: digest(generate(s, pre)) for s in seeds}
    descending = {s: digest(generate(s, pre)) for s in reversed(seeds)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        parallel = dict(zip(seeds, pool.map(lambda s: digest(generate(s, pre)), seeds)))
    tally.check(ascending == descending == parallel, "the pairs depend on the order or on threads")


@contextlib.contextmanager
def redirected_entry_points(stream_prefix: str, asked: list):
    """The entry points of the study and of the gate with their streams redirected to the diagnostic namespace: no
    study or gate stream is ever read."""

    class Redirect(Streams):
        def __init__(self, label, seed, namespace, prefix="", overrides=None, log=None, allowed=None):
            asked.append((namespace, prefix))
            super().__init__(label, seed, lc.NAMESPACE, f"{stream_prefix}{namespace}/{prefix}", overrides, log, allowed)

    with mock.patch.object(spec3, "Streams", Redirect):
        yield


def entry_points(config, tally) -> None:
    """Generating a gate pair or a study pair alters no other output (the single locked configuration of v0.9 replaces
    the candidate grid of section 7.10)."""
    pre = lc.prefix(9, config, "repro/")
    before = digest(generate(0, pre))
    locked = spec3.LockedConfiguration(spec3.VERSION, "NORMAL", 2, 40)
    asked: list = []
    with redirected_entry_points(lc.prefix(9, config, "entry/"), asked):
        first = digest(spec3.GenerateNormalPairV3(0, locked))
        spec3.GenerateGateN1PairV3(0, locked)
        again = digest(spec3.GenerateNormalPairV3(0, locked))
    tally.check(asked == [("study", ""), ("gate", "N1/"), ("study", "")], f"the entry points asked for {asked}")
    tally.check(first == again and digest(generate(0, pre)) == before, "a gate pair altered another output")


def coverage_worlds(low: int, high: int, config, tally) -> None:
    """World A of each seed: the coverage slot from the serialized reports against source and stratum."""
    pre = lc.prefix(9, config, "coverage/")
    for seed in range(low, high):
        pair = generate(seed, pre)
        rows = spec3.public_tables(pair.on.A)["reports"].decode().splitlines()
        counts = Counter(int(row.split("\t")[1][1:]) for row in rows)
        R = pair.on.A.scoring_data.reliabilities
        slots = [lc.SLOTS.index(counts[s] - 131) if counts[s] - 131 in lc.SLOTS else -1 for s in SOURCES]
        by_stratum = [None] * 8
        for s in SOURCES:
            by_stratum[(R[s] - 580) // 50] = slots[s]
        if tally.check(sorted(slots) == list(range(8)) and None not in by_stratum, f"seed {seed}: the slots"):
            tally.row("by source", slots)
            tally.row("by stratum", by_stratum)
        record_counts(seed, pair, tally)


def stratum_draws(low: int, high: int, config, tally) -> None:
    """Section 7.1: the reliabilities alone."""
    pre = lc.prefix(9, config, "stratum/")
    for seed in range(low, high):
        R = spec2.draw_reliabilities(lc.diag_streams(seed, pre))
        strata = [(v - 580) // 50 for v in R]
        tally.check(sorted(strata) == list(range(8)) and all(abs(v - (600 + 50 * h)) <= 20 for v, h in zip(R, strata)),
                    f"seed {seed}: the strata of {R}")
        tally.row("source by stratum", strata)


def units9(config) -> list:
    units = lc.singles("repro", config.repro9) + [("any order", 0), ("entry points", 0)]
    units += lc.chunks("coverage", config.coverage9, config.chunk)
    return units + lc.chunks("stratum", config.stratum9, 16 * config.chunk)


def run9(unit, config, tally) -> None:
    kind = unit[0]
    if kind == "repro":
        reproducibility(unit[1], config, tally)
    elif kind == "any order":
        in_any_order(config, tally)
    elif kind == "entry points":
        entry_points(config, tally)
    elif kind == "coverage":
        coverage_worlds(unit[1], unit[2], config, tally)
    else:
        stratum_draws(unit[1], unit[2], config, tally)


# ================================================================================================ item 10: the habits
SELECTIONS = tuple(itertools.combinations(range(4), 2))


def habit_statistics(low: int, high: int, config, tally) -> None:
    """Which pairs copy, whether the copier has the lower personal reliability, and the copying probability."""
    pre = lc.prefix(10, config)
    selection = [0] * len(SELECTIONS)
    for seed in range(low, high):
        pair = generate(seed, pre)
        habits, R = pair.habits, pair.on.reliabilities
        selection[SELECTIONS.index(habits.active)] += 1
        for b in habits.active:
            s, o = habits.copier[b], habits.original[b]
            tally.check(R[s] != R[o], f"seed {seed}: two equal personal reliabilities")
            tally.row("copiers", [seed, b, int(R[s] < R[o]), str(habits.K[b])])
        record_counts(seed, pair, tally)
    tally.table("selection", selection)


def habits_and_reliabilities(seed: int, config, tally) -> None:
    """The habits do not move with the reliabilities or the coverage; the matching only renames the members."""
    pre = lc.prefix(10, config, "det/")
    base = generate(seed, pre)
    R = base.on.reliabilities
    for name, vector in (("reversed", tuple(reversed(R))), ("equal", (775,) * 8), ("rotated", R[1:] + R[:1])):
        other = generate(seed, pre, reliabilities=vector)
        tally.check(other.habits == base.habits and other.shared == base.shared,
                    f"seed {seed}: habits or matching move with the reliability vector ({name})")
    other = generate(seed, pre, overrides=lc.replaced(seed, pre, ["pair/structure/extra-sources"]))
    tally.check(other.habits == base.habits, f"seed {seed}: the habits move with the coverage")
    other = generate(seed, pre, overrides=lc.replaced(seed, pre, ["pair/structure/matching"]))
    tally.check((other.habits.active, other.habits.K) == (base.habits.active, base.habits.K),
                f"seed {seed}: selection or probability move with the matching")
    limited = lc.diag_streams(seed, pre).restricted(("pair/copy/selection", "pair/copy/direction",
                                                     "pair/copy/probability"))
    tally.check(spec3.draw_habits(limited, base.shared.pairs) == base.habits,
                f"seed {seed}: the habits read more than their three streams")


def units10(config) -> list:
    return lc.chunks("statistics", config.habits10, config.chunk) + lc.singles("independence", config.det10)


def run10(unit, config, tally) -> None:
    if unit[0] == "statistics":
        habit_statistics(unit[1], unit[2], config, tally)
    else:
        habits_and_reliabilities(unit[1], config, tally)
