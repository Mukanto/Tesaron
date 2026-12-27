"""S2 7.6 to 7.10: report counts, multiplicity and truth, rule validity, eligibility and bounded attempts,
reproducibility."""

from __future__ import annotations

import concurrent.futures
import itertools
import sys
import unittest
from collections import Counter
from unittest import mock

from worldgen import adapter, eligibility, gates
from worldgen import serialize as ser
from worldgen import spec2
from worldgen.streams import DrawFailure, Streams, Tape

from audit.v04.diagnosis import closure_of
from audit.v04.prestudy import conflict_atoms
from tesaron.atoms import Atom
from tesaron.enums import Channel

from tests import stats
from tests.helpers import (check_validity, diag_pair, diag_streams, diag_world, error_overrides,
                           full_only, size, structure_bytes)

GRID = tuple((g, J) for g in spec2.G_VALUES for J in spec2.J_VALUES)
REJECTED = 2**64 - 1


def relation_atoms() -> list:
    return [ser.AtomId(ser.RELATION, p, pair) for p in range(5) for pair in spec2.canonical_entity_pairs()]


def multiplicities(world) -> tuple:
    counts = Counter(r.atom for r in world.system_input.reports)
    return tuple(counts[a] for a in relation_atoms())


def replaced(test_id: str, seed: int, names) -> dict:
    streams = diag_streams(test_id, seed)
    return {name: streams.replacement(name, "intervention") for name in names}


def signs(world) -> dict:
    return {r.id: r.polarity for r in world.system_input.reports}


class S7_06_ReportCounts(unittest.TestCase):
    def test_counts_recomputed_from_the_serialized_reports(self):
        for g, J in GRID:
            for seed in range(size(3, 32)):
                pair = diag_pair("S7.6", seed, g, J)
                for world in (pair.A, pair.B):
                    tables = spec2.tables(world)
                    rows = [line.split("\t") for line in tables["reports"].decode().splitlines()]
                    keys = dict((line.split("\t")[0], line.split("\t")[1]) for line in tables["keys"].decode().splitlines())
                    counts = Counter(source for _, source, _, _ in rows)
                    arrangements = Counter("E" if keys[i] == "-" else keys[i] for i, _, _, _ in rows)
                    with self.subTest(g=g, J=J, seed=seed):
                        self.assertEqual(sorted(counts[f"s{s}"] for s in range(8)),
                                         [14 * g + 63 + (72 + J) // 8 + d for d in spec2.OFFSETS])
                        self.assertEqual((arrangements["C"], arrangements["R"], arrangements["E"]),
                                         (112 * g, 504, 72 + J))
                        self.assertEqual(len({(source, atom) for _, source, atom, _ in rows}), len(rows))

    def test_core_coverage_is_positive_by_construction(self):
        for g in spec2.G_VALUES:
            world = diag_world("S7.6c", g, "A", g, 40)
            core = Counter(r.source for r in world.audit_data.structure if r.key != spec2.EXTRA)
            self.assertEqual(core, Counter({s: 14 * g + 63 for s in range(8)}))
        self.assertEqual((40 + 72) // 8 + min(spec2.OFFSETS), 0)


class S7_07_MultiplicityAndTruth(unittest.TestCase):
    def interventions(self, seed: int, base):
        """(name, context manager, stream overrides)."""
        original = spec2.build_truth

        def truth_patch(change):
            def build_truth(streams, W):
                truth, class_of = original(streams, W)
                return change(W, truth, class_of)
            return mock.patch.object(spec2, "build_truth", build_truth)

        def relations(value_of):
            return lambda W, truth, class_of: (
                {a: (value_of(W, a, v) if a.family == ser.RELATION else v) for a, v in truth.items()}, class_of)

        reported = {W: {r.atom for r in world.system_input.reports} for W, world in zip("AB", base)}

        def exchanged(W, truth, class_of):
            return ({a: (1 - v if a.family == ser.CLASS else v) for a, v in truth.items()}, [1 - c for c in class_of])

        yield "base bits flipped", truth_patch(relations(lambda W, a, v: 1 - v)), {}
        yield "all true", truth_patch(relations(lambda W, a, v: 1)), {}
        yield "all false", truth_patch(relations(lambda W, a, v: 0)), {}
        yield "reported true", truth_patch(relations(lambda W, a, v: int(a in reported[W]))), {}
        yield "reported false", truth_patch(relations(lambda W, a, v: int(a not in reported[W]))), {}
        flips = {f"{W}/features/flips": Tape([1 if f else 0 for f in world.audit_data.flips])
                 for W, world in zip("AB", base)}
        yield "classes exchanged, flips reversed", truth_patch(exchanged), flips

    def test_structure_and_multiplicities_ignore_the_truth(self):
        for (g, J), seed in itertools.product(GRID, range(size(3, 128))):
            pair = diag_pair("S7.7", seed, g, J)
            base = (pair.A, pair.B)
            expected = [(structure_bytes(w), multiplicities(w)) for w in base]
            changed = Counter()
            for name, patch, overrides in self.interventions(seed, base):
                with patch:
                    streams = diag_streams("S7.7", seed, overrides=overrides)
                    worlds = [spec2.generate_world(streams, W, g, J, pair.reliabilities) for W in "AB"]
                with self.subTest(g=g, J=J, seed=seed, intervention=name):
                    self.assertTrue([(structure_bytes(w), multiplicities(w)) for w in worlds] == expected,
                                    "the structure or a multiplicity changed")
                changed[name] = sum(w.system_input != b.system_input or w.scoring_data != b.scoring_data
                                    for w, b in zip(worlds, base))
            self.assertEqual(set(changed.values()), {2}, f"an intervention changed nothing: {changed}")

    def test_every_multiplicity_vector_covers_all_1200_atoms(self):
        world = diag_world("S7.7v", 0)
        vector = multiplicities(world)
        self.assertEqual((len(vector), sum(vector)), (1200, 968))
        self.assertEqual(Counter(vector), Counter({0: 1200 - 912, 1: 856, 2: 56}))

    @full_only
    def test_truth_is_independent_of_the_reporter_count(self):
        tables = [[[0, 0], [0, 0], [0, 0]] for _ in range(5)]
        atoms = relation_atoms()
        for seed in range(4096):
            world = diag_world("S7.7s", seed)
            truth = set(world.scoring_data.true_atoms)
            for atom, m in zip(atoms, multiplicities(world)):
                tables[atom.index][m][atom in truth] += 1
        flagged = []
        for p, table in enumerate(tables):
            self.assertEqual(sum(map(sum, table)), 983040)
            statistic, df, value = stats.pearson_independence(table)
            shares = {m: round(row[1] / sum(row), 5) for m, row in enumerate(table) if sum(row)}
            print(f"\n  S7.7 r{p}: rows {table}, true share by reporter count {shares}, "
                  f"chi2={statistic:.3f} df={df} p={value:.4f}", file=sys.stderr)
            if value <= 0.002:
                flagged.append((p, value))
        self.assertEqual(flagged, [])


class S7_08_RuleValidity(unittest.TestCase):
    def test_every_ground_instance_and_the_closure_of_the_correct_facts(self):
        for g, J in GRID:
            pair = diag_pair("S7.8", 10 * g + J, g, J)
            for world in (pair.A, pair.B):
                self.assertEqual(check_validity(world), 1920)
                adapted = adapter.adapt(world.system_input)
                truth = eligibility.true_atom_set(world.scoring_data)
                correct = frozenset((Channel.POS if a in truth else Channel.NEG, a) for a in adapted.vocabulary)
                closure = closure_of(correct, adapted.rules, adapted.vocabulary)
                self.assertEqual(closure, correct)
                self.assertEqual(conflict_atoms(closure), frozenset())

    def test_each_row_of_both_truth_tables(self):
        world = diag_world("S7.8t", 0)
        adapted = adapter.adapt(world.system_input)
        args = ("e00", "e01")
        channel = {0: Channel.NEG, 1: Channel.POS}

        def closed(facts):
            return closure_of(frozenset(facts), adapted.rules, adapted.vocabulary) - frozenset(facts)

        for c, r0, r1 in ((0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 0)):
            facts = [(Channel.POS, Atom(f"c{c}", (args[0],))), (channel[r0], Atom("r0", args))]
            self.assertEqual(closed(facts), {(channel[r1], Atom("r1", args))})
        for r2, r3, r4 in ((0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 0)):
            facts = [(channel[r2], Atom("r2", args)), (channel[r3], Atom("r3", args))]
            self.assertEqual(closed(facts), {(channel[r4], Atom("r4", args))})

    def test_validity_check_sees_a_wrong_truth_value(self):
        world = diag_world("S7.8w", 0)
        atom = next(a for a in world.scoring_data.true_atoms if a.family == ser.RELATION and a.index == 4)
        data = spec2.ScoringData(tuple(a for a in world.scoring_data.true_atoms if a != atom),
                                 world.scoring_data.reliabilities)
        with self.assertRaises(AssertionError):
            check_validity(spec2.World(world.system_input, data, world.audit_data))


class S7_09_EligibilityAndAttempts(unittest.TestCase):
    g = 3
    TEST = "S7.9"

    def targets(self) -> dict:
        """Canonical keys, the same in every structure of fixed g."""
        (k1, i1, j1), (k2, i2, j2) = spec2.relation_assignments()[0], spec2.relation_assignments()[100]
        return {"R head": ("R", k1, i1, j1, 2), "R input": ("R", k2, i2, j2, 0),
                "C head": ("C", 0, 1, 2, 1), "C input": ("C", 1, 3, 4, 0)}

    def patterns(self):
        """(name, wrong keys or None for all wrong, correct D, wrong D, eligible)."""
        n, t = 56 * self.g, self.targets()
        yield "all correct", (), 0, n, False
        yield "all wrong", None, n + 168, 0, False
        yield "one R head wrong", (t["R head"],), 1, n, True
        yield "one R input wrong", (t["R input"],), 0, n + 1, False
        yield "both R perturbations", (t["R head"], t["R input"]), 1, n + 1, True
        yield "one C head wrong", (t["C head"],), 1, n - 1, True
        yield "one C input wrong", (t["C input"],), 0, n, False

    def variants(self):
        """(name, replaced streams, flipped groups or None, C inputs toggled)."""
        yield "base", (), None, False
        yield "topic placements", ("structure/class-topics", "structure/relation-topics",
                                   "structure/class-assignments", "structure/relation-assignments"), None, False
        yield "orientations", ("structure/orientations",), None, False
        yield "extra allocations", ("structure/extra-sources", "structure/extra-topics"), None, False
        yield "row order", ("structure/row-order",), None, False
        yield "true classes", ("truth/classes",), None, False
        yield "relation truth bits", ("truth/relations",), None, False
        yield "C input errors", (), None, True
        yield "feature flips", (), (0, 2), False

    def world(self, names, flipped, toggle_inputs, wrong_keys):
        overrides = replaced(self.TEST, 0, [f"B/{n}" for n in names])
        if flipped is not None:
            overrides["B/features/flips"] = Tape([0 if b in flipped else 1 for b in range(4)])
        structure = diag_world(self.TEST, 0, "B", self.g, overrides=overrides).audit_data.structure
        wrong = {r.key if r.key != spec2.EXTRA else r.id for r in structure} if wrong_keys is None else set(wrong_keys)
        if toggle_inputs:
            inputs = {r.key for r in structure if r.key != spec2.EXTRA and r.key[0] == "C" and r.key[4] == 0}
            wrong ^= set(sorted(inputs)[::3])
        wrong_ids = [r.id for r in structure if (r.key if r.key != spec2.EXTRA else r.id) in wrong]
        overrides.update(error_overrides(structure, "B", wrong_ids=wrong_ids))
        return diag_world(self.TEST, 0, "B", self.g, overrides=overrides), structure

    def test_perturbation_table_under_every_variation(self):
        base_structure = diag_world(self.TEST, 0, "B", self.g).audit_data.structure
        for variant, names, flipped, toggle in self.variants():
            for pattern, wrong_keys, correct, wrong, eligible in self.patterns():
                world, structure = self.world(names, flipped, toggle, wrong_keys)
                counts = eligibility.closure_counts(world)
                with self.subTest(variant=variant, pattern=pattern):
                    self.assertEqual((counts.d_correct, counts.d_wrong), (correct, wrong))
                    self.assertEqual(eligibility.formula_counts(world), (correct, wrong))
                    self.assertEqual(counts.eligible, eligible)
                    self.assertEqual(eligibility.formula_eligible(world), eligible)
                if names and names[0].startswith("structure/"):
                    self.assertNotEqual(structure, base_structure, f"variation {variant!r} did not change the structure")

    def test_exactly_64_rejected_words_are_fatal_without_seed_substitution(self):
        for name in ("pair/reliability-values", "A/structure/class-topics", "B/errors/extra/s3"):
            log = []
            with self.subTest(stream=name), self.assertRaises(DrawFailure) as caught:
                spec2.generate_pair(12, 3, 56, namespace="diagnostic", prefix="S7.9f/",
                                    overrides={name: Tape([REJECTED] * 64)}, log=log)
            self.assertEqual((caught.exception.seed, caught.exception.stream_name, caught.exception.draw_index),
                             (12, f"S7.9f/{name}", 0))
            self.assertEqual(log.count(f"S7.9f/{name}"), 1)
        streams = diag_streams("S7.9f", 12, overrides={"x": Tape([REJECTED] * 63 + [7])})
        self.assertEqual(streams.stream("x").uniform_below(1000), 7)

    def test_every_proposed_seed_has_one_ledger_entry(self):
        def judge(seed):
            if seed == 2:  # an ineligible pair: every B report correct
                structure = diag_world("S7.9l", seed, "B").audit_data.structure
                world = diag_world("S7.9l", seed, "B", overrides=error_overrides(structure, "B"))
            else:
                world = diag_pair("S7.9l", seed).B
            return eligibility.is_eligible(world)

        entries = eligibility.ledger(range(5), judge)
        self.assertEqual([seed for seed, _ in entries], [0, 1, 2, 3, 4])
        self.assertEqual([ok for _, ok in entries], [True, True, False, True, True])
        with self.assertRaises(ValueError):
            eligibility.ledger([1, 2, 1], judge)


class S7_10_Reproducibility(unittest.TestCase):
    def tables(self, pair) -> tuple:
        return spec2.tables(pair.A), spec2.tables(pair.B)

    def test_same_pair_twice_and_in_any_order(self):
        seeds = list(range(size(4, 32)))
        ascending = {s: self.tables(diag_pair("S7.10", s)) for s in seeds}
        descending = {s: self.tables(diag_pair("S7.10", s)) for s in reversed(seeds)}
        self.assertEqual(ascending, descending)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            parallel = dict(zip(seeds, pool.map(lambda s: self.tables(diag_pair("S7.10", s)), seeds)))
        self.assertEqual(ascending, parallel)
        for s in seeds:
            streams = diag_streams("S7.10", s)
            R = spec2.draw_reliabilities(streams)
            b = spec2.generate_world(streams, "B", 3, 56, R)
            a = spec2.generate_world(streams, "A", 3, 56, R)
            self.assertEqual((spec2.tables(a), spec2.tables(b)), ascending[s])

    def test_truth_or_reliability_changes_leave_the_structure(self):
        base = diag_world("S7.10t", 0)
        other = diag_world("S7.10t", 0, overrides=replaced("S7.10t", 0, ["A/truth/relations"]))
        self.assertNotEqual(base.scoring_data.true_atoms, other.scoring_data.true_atoms)
        self.assertEqual(structure_bytes(base), structure_bytes(other))
        reversed_r = diag_world("S7.10t", 0, reliabilities=tuple(reversed(base.scoring_data.reliabilities)))
        self.assertNotEqual(signs(base), signs(reversed_r))
        self.assertEqual(structure_bytes(base), structure_bytes(reversed_r))
        self.assertEqual(base.system_input.features, reversed_r.system_input.features)

    def test_one_error_stream_touches_one_source(self):
        world = diag_world("S7.10e", 0)
        base = {r.id: r for r in world.system_input.reports}
        for s in range(8):
            for kind in ("core", "extra"):
                other = diag_world("S7.10e", 0, overrides=replaced("S7.10e", 0, [f"A/errors/{kind}/s{s}"]))
                changed = {r.source for r in other.system_input.reports if r != base[r.id]}
                self.assertLessEqual(changed, {s})

    def test_core_trial_mapping_survives_structural_interventions(self):
        streams = diag_streams("S7.10c", 0)
        base = spec2.core_trials(streams, "A", diag_world("S7.10c", 0).audit_data.structure)
        for name in spec2.STRUCTURE_STREAMS:
            world = diag_world("S7.10c", 0, overrides=replaced("S7.10c", 0, [f"A/structure/{name}"]))
            self.assertEqual(spec2.core_trials(streams, "A", world.audit_data.structure), base, name)
        for J in spec2.J_VALUES:
            world = diag_world("S7.10c", 0, "A", 3, J)
            self.assertEqual(spec2.core_trials(streams, "A", world.audit_data.structure), base, J)

    def test_extra_and_core_error_cursors_are_independent(self):
        world = diag_world("S7.10x", 0)
        structure = world.audit_data.structure
        extra_ids = {r.id for r in structure if r.key == spec2.EXTRA}
        base = signs(world)
        for kind, untouched in (("core", extra_ids), ("extra", set(base) - extra_ids)):
            names = [f"A/errors/{kind}/s{s}" for s in range(8)]
            other = signs(diag_world("S7.10x", 0, overrides=replaced("S7.10x", 0, names)))
            self.assertEqual({i: base[i] for i in untouched}, {i: other[i] for i in untouched}, kind)
            self.assertNotEqual(base, other, kind)

    def test_grid_prefixes_are_separate_and_leave_each_other_alone(self):
        prefixes = [spec2.calibration_prefix(g, J) for g, J in GRID]
        self.assertEqual(prefixes[4], "G03-J56/")
        self.assertEqual(len(set(prefixes)), 9)
        seed = 990000001
        first = spec2.tables(spec2.generate_calibration_world(seed, 3, 56))
        for g, J in ((2, 40), (4, 72)):
            spec2.generate_calibration_world(seed, g, J)
        self.assertEqual(spec2.tables(spec2.generate_calibration_world(seed, 3, 56)), first)
        requested = []
        original = Streams.stream

        def stream(streams, name):
            requested.append((streams.namespace, streams.prefix))
            return original(streams, name)

        with mock.patch.object(Streams, "stream", stream):
            world = spec2.generate_calibration_world(seed, 3, 56)
        self.assertEqual(set(requested), {("calibration", "G03-J56/")})
        self.assertEqual(spec2.tables(world), first)
        check_validity(world)

    def test_gate_generation_does_not_alter_normal_output(self):
        before = self.tables(diag_pair("S7.10g", 0))
        configuration = spec2.LockedConfiguration(spec2.VERSION, "NORMAL", 3, 56)
        seed = 990000001
        gates.GenerateGateN1PairV2(seed, configuration)
        gates.GenerateGateN3PairV2(seed, configuration)
        gates.GenerateGateN5PairV2(seed, configuration)
        gates.GenerateBrokenB1PairV2(seed, configuration, switch=gates.BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS)
        gates.GenerateGateP1PairV1(seed)
        self.assertEqual(self.tables(diag_pair("S7.10g", 0)), before)


if __name__ == "__main__":
    unittest.main()
