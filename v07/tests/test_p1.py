"""The tests of S1 section 7 for P1 (WORLD-SPEC-1), with the structural totals of S1 2.2 and the disagreement-count
oracle of S1 4.3."""

from __future__ import annotations

import concurrent.futures
import inspect
import itertools
import unittest
from collections import Counter
from unittest import mock

from worldgen import adapter, eligibility, spec1
from worldgen import serialize as ser
from worldgen.streams import DrawFailure, ForbiddenStream, Streams, Tape

from audit.v04.diagnosis import closure_of
from audit.v04.prestudy import conflict_atoms
from audit.v05.estimator import estimate_support
from tesaron.atoms import Atom
from tesaron.enums import Channel

from tests import stats
from tests.helpers import (ALL_CORRECT, ALL_WRONG, captured_streams, check_validity, diag_p1_pair, diag_streams,
                           full_only, report_correct, size, tape_for_permutation)

GRID = tuple((L, J) for L in spec1.L_VALUES for J in spec1.J_VALUES)
STRUCTURE = ("structure/sources", "structure/topics", "structure/predicates")
ERRORS = tuple(f"errors/s{s}" for s in range(8))
WORLD_STREAMS = STRUCTURE + ("truth/relations", "truth/classes", "features/noise") + ERRORS
FIXED_R = (600, 650, 700, 750, 800, 850, 900, 950)


def streams_of(test_id: str, seed: int, **kwargs) -> Streams:
    return diag_streams(test_id, seed, label=spec1.VERSION, **kwargs)


def world_of(test_id: str, seed: int, W: str = "A", L: int = 12, J: int = 3, *, reliabilities=None, overrides=None,
             log=None, valid: bool = True) -> spec1.World:
    streams = streams_of(test_id, seed, overrides=overrides, log=log)
    R = spec1.draw_reliabilities(streams) if reliabilities is None else reliabilities
    world = spec1.generate_world(streams, W, L, J, R, mode="NORMAL")
    if valid:
        check_validity(world)
    return world


def both(test_id: str, seed: int, **kwargs) -> tuple:
    return tuple(world_of(test_id, seed, W, **kwargs) for W in "AB")


def replaced(test_id: str, seed: int, names, tag: str = "intervention") -> dict:
    streams = streams_of(test_id, seed)
    return {name: streams.replacement(name, tag) for name in names}


def structure_bytes(world) -> tuple:
    tables = spec1.tables(world)
    return tables["structure"], tables["blocks"]


def signs(world) -> dict:
    return {r.id: r.polarity for r in world.system_input.reports}


def error_tapes(structure, W: str, wrong_ids) -> dict:
    wrong_ids = set(wrong_ids)
    return {f"{W}/errors/s{s}": Tape([ALL_WRONG if r.id in wrong_ids else ALL_CORRECT
                                      for r in structure if r.source == s]) for s in range(8)}


class P1_2_2_StructuralTotals(unittest.TestCase):
    def test_exact_totals(self):
        for L, J in GRID:
            world = diag_p1_pair("P1.2.2", 10 * L + J, L, J).A
            reporters = Counter(r.atom for r in world.system_input.reports)
            with self.subTest(L=L, J=J):
                self.assertEqual(len(world.system_input.reports), 2 * 28 * L)
                self.assertEqual(len(reporters), 28 * (2 * L - J))
                self.assertEqual(Counter(reporters.values()), Counter({1: 2 * 28 * (L - J), 2: 28 * J}))
                self.assertEqual(len(world.system_input.features), 88)
        adapted = adapter.adapt(world.system_input)
        self.assertEqual(len(adapted.vocabulary), 1430)


class P1_7_01_ExternalReliabilities(unittest.TestCase):
    def test_strata_same_vector_and_serialization(self):
        for seed in range(size(32, 1024)):
            R = spec1.draw_reliabilities(streams_of("P1.7.1", seed))
            self.assertEqual(sorted((v - 580) // 50 for v in R), list(range(8)))
        for seed in range(4):
            pair = diag_p1_pair("P1.7.1", seed)
            self.assertEqual(pair.A.scoring_data.reliabilities, pair.reliabilities)
            self.assertEqual(pair.B.scoring_data.reliabilities, pair.reliabilities)
            lines = spec1.tables(pair.A)["reliabilities"].decode().splitlines()
            self.assertEqual(tuple(ser.parse_thousandths(x.split("\t")[1]) for x in lines), pair.reliabilities)

    def test_boundary_draws_for_true_and_false_atoms(self):
        world = world_of("P1.7.1b", 0)
        R = world.scoring_data.reliabilities
        truth = set(world.scoring_data.true_atoms)
        structure = world.audit_data.structure
        for is_true in (True, False):
            row = next(r for r in structure if (r.atom in truth) is is_true)
            s = row.source
            for draw, correct in ((R[s] - 1, True), (R[s], False)):
                overrides = error_tapes(structure, "A", ())
                overrides[f"A/errors/s{s}"] = Tape([draw if r.id == row.id else 0 for r in structure if r.source == s])
                sign = signs(world_of("P1.7.1b", 0, overrides=overrides))[row.id]
                self.assertEqual(sign, ser.POS if is_true is correct else ser.NEG)

    @full_only
    def test_source_stratum_assignment_is_uniform(self):
        assignments = [[(v - 580) // 50 for v in spec1.draw_reliabilities(streams_of("P1.7.1p", seed))]
                       for seed in range(8192)]
        _, p = stats.assignment_test(assignments)
        self.assertGreater(p, 0.001)


class P1_7_02_StructureIndependence(unittest.TestCase):
    def test_structure_is_unchanged_by_every_intervention(self):
        original = spec1.build_relation_truth

        def truth(change):
            return mock.patch.object(spec1, "build_relation_truth",
                                     lambda streams, W: {a: change(v) for a, v in original(streams, W).items()})

        changed = Counter()
        for seed in range(size(8, 1024)):
            base = both("P1.7.2", seed)
            expected = [structure_bytes(w) for w in base]
            R = base[0].scoring_data.reliabilities
            cases = [("complement", truth(lambda v: 1 - v), {}), ("zeros", truth(lambda v: 0), {}),
                     ("ones", truth(lambda v: 1), {}),
                     ("reversed", None, {"reliabilities": tuple(reversed(R))}),
                     ("equal", None, {"reliabilities": (775,) * 8}),
                     ("error tapes", None, {"overrides": replaced("P1.7.2", seed, [f"{W}/{n}" for W in "AB"
                                                                                   for n in ERRORS])}),
                     ("classes and noise", None, {"overrides": replaced(
                         "P1.7.2", seed, [f"{W}/{n}" for W in "AB" for n in ("truth/classes", "features/noise")])})]
            for name, patch, arguments in cases:
                if patch is None:
                    worlds = both("P1.7.2", seed, valid=False, **arguments)
                else:
                    with patch:
                        worlds = both("P1.7.2", seed, valid=False, **arguments)
                with self.subTest(seed=seed, intervention=name):
                    self.assertEqual([structure_bytes(w) for w in worlds], expected)
                changed[name] += sum(w.system_input != b.system_input or w.scoring_data != b.scoring_data
                                     for w, b in zip(worlds, base))
        self.assertEqual(len(changed), 7)
        self.assertTrue(all(changed.values()), changed)

    def test_structure_builder_cannot_read_anything_else(self):
        self.assertEqual(list(inspect.signature(spec1.build_structure).parameters), ["streams", "W", "L", "J"])
        limited = streams_of("P1.7.2g", 0).restricted(spec1.structure_stream_names("A"))
        for name in ("pair/reliability-values", "A/truth/relations", "A/truth/classes", "A/features/noise",
                     "A/errors/s0", "B/structure/topics"):
            with self.assertRaises(ForbiddenStream):
                limited.stream(name)


class P1_7_03_Exchangeability(unittest.TestCase):
    def test_every_source_takes_every_slot_equally_often(self):
        occupied = Counter()
        permutations = list(itertools.permutations(range(8)))
        for target in permutations[::size(403, 1)]:
            streams = streams_of("P1.7.3", 0, overrides={"A/structure/sources": tape_for_permutation(target)})
            rows, blocks = spec1.build_structure(streams, "A", 10, 2)
            seen = {}
            for block in blocks:
                for slot, row in zip(block.slots, block.rows):
                    seen[slot] = rows[row].source
            self.assertEqual(tuple(seen[slot] for slot in range(8)), target)
            for slot in range(8):
                occupied[seen[slot], slot] += 1
        if size(0, 1):
            self.assertEqual(occupied, Counter({(s, slot): 5040 for s in range(8) for slot in range(8)}))

    def test_topic_counts_and_own_structure_streams(self):
        base = both("P1.7.3s", 0)
        for world in base:
            kinds = Counter((b.slots, b.kind) for b in world.audit_data.blocks)
            self.assertEqual(kinds, Counter({**{(p, "DIRECT"): 3 for p in spec1.canonical_slot_pairs()},
                                             **{(p, "INDIRECT"): 9 for p in spec1.canonical_slot_pairs()}}))
        for W, mine, other in (("A", 0, 1), ("B", 1, 0)):
            worlds = both("P1.7.3s", 0, overrides=replaced("P1.7.3s", 0, [f"{W}/{n}" for n in STRUCTURE]))
            self.assertEqual(structure_bytes(worlds[other]), structure_bytes(base[other]))
            self.assertNotEqual(structure_bytes(worlds[mine]), structure_bytes(base[mine]))
        for W in "AB":
            log = []
            world_of("P1.7.3s", 0, W, log=log, reliabilities=FIXED_R)
            self.assertEqual(sorted(log), sorted(f"P1.7.3s/{W}/{n}" for n in WORLD_STREAMS))


class P1_7_04_OnlyReliabilitiesShared(unittest.TestCase):
    def test_every_world_stream_of_one_world_leaves_the_other_unchanged(self):
        base = both("P1.7.4", 0)
        for W, mine, other in (("A", 0, 1), ("B", 1, 0)):
            for name in WORLD_STREAMS:
                for tag in range(16):
                    worlds = both("P1.7.4", 0, overrides=replaced("P1.7.4", 0, [f"{W}/{name}"], f"i{tag}"))
                    self.assertEqual(spec1.tables(worlds[other]), spec1.tables(base[other]))
                    if spec1.tables(worlds[mine]) != spec1.tables(base[mine]):
                        break
                else:
                    self.fail(f"replacing {W}/{name} never changed world {W}")
        self.assertEqual(list(inspect.signature(spec1.generate_world).parameters),
                         ["streams", "W", "L", "J", "reliabilities", "mode"])


class P1_7_05_IndependentErrors(unittest.TestCase):
    def test_one_draw_per_report(self):
        streams = streams_of("P1.7.5", 0)
        R = spec1.draw_reliabilities(streams)
        with captured_streams() as used:
            world = spec1.generate_world(streams, "A", 12, 3, R, mode="NORMAL")
        draws = Counter()
        for stream in used:
            if "/errors/" in stream.name:
                draws[int(stream.name.rsplit("/s", 1)[1])] += stream.draws
        self.assertEqual(draws, Counter(r.source for r in world.system_input.reports))

    def test_one_tape_one_source_and_one_draw_one_polarity(self):
        world = world_of("P1.7.5t", 0)
        structure = world.audit_data.structure
        base = signs(world)
        for s in range(8):
            signs_s = signs(world_of("P1.7.5t", 0, overrides=replaced("P1.7.5t", 0, [f"A/errors/s{s}"])))
            self.assertLessEqual({r.source for r in structure if base[r.id] != signs_s[r.id]}, {s})
        all_right = signs(world_of("P1.7.5t", 0, overrides=error_tapes(structure, "A", ())))
        for row in structure[::size(67, 5)]:
            one = signs(world_of("P1.7.5t", 0, overrides=error_tapes(structure, "A", [row.id])))
            self.assertEqual([i for i in one if one[i] != all_right[i]], [row.id])

    @full_only
    def test_errors_are_independent_within_and_between_sources(self):
        within = [[0, 0, 0, 0] for _ in range(8)]
        between = {p: [0, 0, 0, 0] for p in spec1.canonical_slot_pairs()}
        for seed in range(4096):
            world = world_of("P1.7.5s", seed, reliabilities=FIXED_R)
            correct = report_correct(world)
            by_source = [[] for _ in range(8)]
            for r in world.system_input.reports:
                by_source[r.source].append(correct[r.id])
            for s in range(8):
                for a, b in zip(by_source[s][0::2], by_source[s][1::2]):
                    within[s][2 * (not a) + (not b)] += 1
            reports = world.system_input.reports
            for block in world.audit_data.blocks:
                first, second = sorted((reports[i] for i in block.rows), key=lambda r: r.source)
                between[first.source, second.source][2 * (not correct[first.id]) + (not correct[second.id])] += 1
        tables = within + [between[p] for p in sorted(between)]
        p_values = [stats.fisher_two_sided(*t) for t in tables]
        self.assertEqual(len(p_values), 36)
        self.assertEqual(stats.holm_rejections(p_values, 0.01), [], f"smallest p-values: {sorted(p_values)[:3]}")


class P1_7_06_ReportCounts(unittest.TestCase):
    def test_every_source_has_7L_reports(self):
        for (L, J), seed in itertools.product(GRID, range(size(2, 32))):
            for world in (world_of("P1.7.6", seed, W, L, J) for W in "AB"):
                counts = Counter(r.source for r in world.system_input.reports)
                self.assertEqual(counts, Counter({s: 7 * L for s in range(8)}))


class P1_7_07_MultiplicityAndTruth(unittest.TestCase):
    def vector(self, world) -> tuple:
        counts = Counter(r.atom for r in world.system_input.reports)
        return tuple(counts[ser.AtomId(ser.RELATION, p, t)] for p in range(3) for t in spec1.canonical_topics())

    def test_structure_and_multiplicities_ignore_the_truth(self):
        original = spec1.build_relation_truth
        for (L, J), seed in itertools.product(GRID, range(size(2, 128))):
            base = world_of("P1.7.7", seed, "A", L, J)
            reported = {r.atom.args for r in base.system_input.reports}
            tables = {"flipped": lambda t, v: 1 - v, "true": lambda t, v: 1, "false": lambda t, v: 0,
                      "selected true": lambda t, v: int(t in reported),
                      "selected false": lambda t, v: int(t not in reported)}
            for name, change in tables.items():
                def build(streams, W, change=change):
                    return {a: change(a.args, v) for a, v in original(streams, W).items()}

                with mock.patch.object(spec1, "build_relation_truth", build):
                    world = world_of("P1.7.7", seed, "A", L, J, valid=False)
                with self.subTest(L=L, J=J, seed=seed, intervention=name):
                    self.assertEqual(structure_bytes(world), structure_bytes(base))
                    self.assertEqual(self.vector(world), self.vector(base))

    @full_only
    def test_truth_is_independent_of_the_reporter_count(self):
        tables = [[[0, 0], [0, 0], [0, 0]] for _ in range(2)]
        atoms = [[ser.AtomId(ser.RELATION, p, t) for t in spec1.canonical_topics()] for p in range(2)]
        for seed in range(4096):
            world = world_of("P1.7.7s", seed)
            truth = set(world.scoring_data.true_atoms)
            counts = Counter(r.atom for r in world.system_input.reports)
            for p in range(2):
                for atom in atoms[p]:
                    tables[p][counts[atom]][atom in truth] += 1
        for p, table in enumerate(tables):
            self.assertEqual(sum(map(sum, table)), 1892352)
            _, df, value = stats.pearson_independence(table)
            shares = {m: round(row[1] / sum(row), 5) for m, row in enumerate(table) if sum(row)}
            print(f"\n  P1.7.7 r{p}: rows {table}, true share by reporter count {shares}, df={df} p={value:.4f}")
            self.assertEqual(df, 2)
            self.assertGreater(value, 0.005)


class P1_7_08_RuleValidity(unittest.TestCase):
    def test_ground_instances_closure_and_implication_table(self):
        for seed in range(size(3, 9)):
            world = world_of("P1.7.8", seed)
            self.assertEqual(check_validity(world), 1848)
            adapted = adapter.adapt(world.system_input)
            truth = eligibility.true_atom_set(world.scoring_data)
            correct = frozenset((Channel.POS if a in truth else Channel.NEG, a) for a in adapted.vocabulary)
            self.assertEqual(closure_of(correct, adapted.rules, adapted.vocabulary), correct)
            self.assertEqual(conflict_atoms(correct), frozenset())
        args = ("e00", "e01")
        for body in ("r0", "r1"):
            for channel in (Channel.POS, Channel.NEG):
                facts = frozenset({(channel, Atom(body, args))})
                self.assertEqual(closure_of(facts, adapted.rules, adapted.vocabulary) - facts,
                                 {(channel, Atom("r2", args))})


class P1_4_3_DisagreementOracle(unittest.TestCase):
    def test_general_estimator_equals_the_disagreement_counts(self):
        for seed in range(size(1, 8)):
            world = world_of("P1.4.3", seed)
            adapted = adapter.adapt(world.system_input)
            for rules in (True, False):
                _, record = estimate_support(adapted.reports, adapted.class_units, adapted.rules if rules else (),
                                             adapted.vocabulary, adapted.sources)
                self.assertEqual(record["implicated_row_ids"],
                                 spec1.disagreement_oracle(world.system_input.reports, world.audit_data.blocks,
                                                           rules=rules))
                self.assertGreater(len(record["implicated_row_ids"]), 0)


class P1_7_09_EligibilityAndAttempts(unittest.TestCase):
    def test_forced_eligibility_cases_under_variations(self):
        for names in ((), ("structure/topics",), ("structure/predicates",), ("truth/relations",)):
            overrides = replaced("P1.7.9", 0, [f"B/{n}" for n in names])
            structure = world_of("P1.7.9", 0, "B", overrides=overrides).audit_data.structure
            ids = [r.id for r in structure]
            for wrong, eligible in (((), False), (ids, False), ([ids[17]], True), (ids[1:], True)):
                forced = {**overrides, **error_tapes(structure, "B", wrong)}
                world = world_of("P1.7.9", 0, "B", overrides=forced)
                with self.subTest(variation=names, wrong=len(wrong)):
                    self.assertEqual(eligibility.is_eligible(world), eligible)

    def test_ledger_and_fatal_rejection(self):
        entries = eligibility.ledger(range(4), lambda s: eligibility.is_eligible(diag_p1_pair("P1.7.9l", s).B))
        self.assertEqual([seed for seed, _ in entries], [0, 1, 2, 3])
        log = []
        with self.assertRaises(DrawFailure) as caught:
            spec1.generate_pair(5, namespace="diagnostic", prefix="P1.7.9f/",
                                overrides={"A/structure/topics": Tape([2**64 - 1] * 64)}, log=log)
        self.assertEqual((caught.exception.seed, caught.exception.stream_name), (5, "P1.7.9f/A/structure/topics"))
        self.assertEqual(log.count("P1.7.9f/A/structure/topics"), 1)


class P1_7_10_Reproducibility(unittest.TestCase):
    def tables(self, seed: int) -> tuple:
        pair = diag_p1_pair("P1.7.10", seed)
        return spec1.tables(pair.A), spec1.tables(pair.B)

    def test_same_bytes_in_any_order(self):
        seeds = range(size(4, 32))
        ascending = {s: self.tables(s) for s in seeds}
        self.assertEqual(ascending, {s: self.tables(s) for s in reversed(seeds)})
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(ascending, dict(zip(seeds, pool.map(self.tables, seeds))))
        for s in seeds:
            b = world_of("P1.7.10", s, "B")
            a = world_of("P1.7.10", s, "A")
            self.assertEqual((spec1.tables(a), spec1.tables(b)), ascending[s])

    def test_truth_reliability_and_one_error_stream(self):
        base = world_of("P1.7.10c", 0)
        other = world_of("P1.7.10c", 0, overrides=replaced("P1.7.10c", 0, ["A/truth/relations"]))
        self.assertEqual(structure_bytes(base), structure_bytes(other))
        reversed_r = world_of("P1.7.10c", 0, reliabilities=tuple(reversed(base.scoring_data.reliabilities)))
        self.assertEqual(structure_bytes(base), structure_bytes(reversed_r))
        changed = world_of("P1.7.10c", 0, overrides=replaced("P1.7.10c", 0, ["A/errors/s4"]))
        rows = {r.id: r for r in base.system_input.reports}
        self.assertEqual({r.source for r in changed.system_input.reports if r != rows[r.id]}, {4})


if __name__ == "__main__":
    unittest.main()
