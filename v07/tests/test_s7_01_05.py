"""S2 7.1 to 7.5: external reliabilities, independence of the structure, exchangeability, isolation of A and B,
independent report errors."""

from __future__ import annotations

import inspect
import itertools
import unittest
from collections import Counter
from unittest import mock

from worldgen import serialize as ser
from worldgen import spec2
from worldgen.streams import ForbiddenStream, Tape

from tests import stats
from tests.helpers import (check_validity, core_keys, diag_pair, diag_streams, diag_world, error_overrides,
                           captured_streams, full_only, input_bytes, report_correct, size, structure_bytes,
                           tape_for_permutation)

FIXED_R = (600, 650, 700, 750, 800, 850, 900, 950)  # injected for the statistical diagnostic of 7.5
ERROR_STREAMS = tuple(f"{kind}/s{s}" for kind in ("errors/core", "errors/extra") for s in range(8))
WORLD_STREAMS = tuple(f"structure/{n}" for n in spec2.STRUCTURE_STREAMS) + (
    "truth/classes", "truth/relations", "features/flips", "features/noise") + ERROR_STREAMS


def stratum_of(value: int) -> int:
    return (value - 580) // 50


def report_signs(world) -> dict:
    return {r.id: r.polarity for r in world.system_input.reports}


def pair_worlds(test_id: str, seed: int, *, overrides=None, reliabilities=None, log=None, g: int = 3, J: int = 56):
    """(A, B) from the streams of one seed; not checked for validity (some interventions break the theory on purpose)."""
    streams = diag_streams(test_id, seed, overrides=overrides, log=log)
    R = spec2.draw_reliabilities(streams) if reliabilities is None else reliabilities
    return tuple(spec2.generate_world(streams, W, g, J, R) for W in ("A", "B"))


def replaced(test_id: str, seed: int, names, tag: str = "intervention") -> dict:
    """An independent input for each of the named streams."""
    streams = diag_streams(test_id, seed)
    return {name: streams.replacement(name, tag) for name in names}


class S7_01_ExternalReliabilities(unittest.TestCase):
    def test_each_stratum_exactly_once_and_same_vector_in_a_and_b(self):
        for seed in range(size(64, 1024)):
            R = spec2.draw_reliabilities(diag_streams("S7.1", seed))
            self.assertEqual(sorted(map(stratum_of, R)), list(range(8)))
            self.assertTrue(all(abs(v - (600 + 50 * stratum_of(v))) <= 20 for v in R))
        for seed in range(8):
            pair = diag_pair("S7.1", seed)
            self.assertEqual(pair.A.scoring_data.reliabilities, pair.reliabilities)
            self.assertEqual(pair.B.scoring_data.reliabilities, pair.reliabilities)
            self.assertEqual(pair.reliabilities, spec2.draw_reliabilities(diag_streams("S7.1", seed)))

    def test_boundary_draws_for_true_and_false_atoms(self):
        world = diag_world("S7.1b", 0)
        R = world.scoring_data.reliabilities
        truth = set(world.scoring_data.true_atoms)
        structure = world.audit_data.structure
        for extra in (False, True):
            for is_true in (True, False):
                row = next(r for r in structure if (r.key == spec2.EXTRA) is extra and (r.atom in truth) is is_true)
                s = row.source
                for draw, correct in ((R[s] - 1, True), (R[s], False)):
                    overrides = error_overrides(structure, "A")
                    if extra:
                        values = [draw if r.id == row.id else 0
                                  for r in structure if r.source == s and r.key == spec2.EXTRA]
                        overrides[f"A/errors/extra/s{s}"] = Tape(values)
                    else:
                        overrides[f"A/errors/core/s{s}"] = Tape(
                            [draw if k == row.key else 0 for k in core_keys(structure, s)])
                    changed = diag_world("S7.1b", 0, overrides=overrides)
                    sign = report_signs(changed)[row.id]
                    with self.subTest(extra=extra, truth=is_true, draw=draw):
                        self.assertEqual(sign, ser.POS if is_true is correct else ser.NEG)

    def test_exact_thousandth_serialization_and_restoration(self):
        for seed in range(8):
            world = diag_world("S7.1", seed)
            lines = spec2.tables(world)["reliabilities"].decode().splitlines()
            restored = tuple(ser.parse_thousandths(line.split("\t")[1]) for line in lines)
            self.assertEqual(restored, world.scoring_data.reliabilities)
            self.assertEqual([line.split("\t")[0] for line in lines], [f"s{s}" for s in range(8)])

    @full_only
    def test_source_stratum_assignment_is_uniform(self):
        assignments = []
        for seed in range(8192):
            R = spec2.draw_reliabilities(diag_streams("S7.1p", seed))
            assignments.append([stratum_of(v) for v in R])
        _, p = stats.assignment_test(assignments)
        self.assertGreater(p, 0.001)


class S7_02_StructureIndependence(unittest.TestCase):
    """The complete report structure is byte-identical under every intervention on truth, features, reliabilities and
    correctness tapes."""

    def interventions(self, seed: int):
        """(name, keyword arguments for pair_worlds, context manager or None)."""
        original = spec2.build_truth

        def patched(change):
            def build_truth(streams, W):
                truth, class_of = original(streams, W)
                return change(truth), class_of
            return mock.patch.object(spec2, "build_truth", build_truth)

        def computed(value):
            return lambda truth: {a: (value if a.family == ser.RELATION and a.index in (1, 4) else v)
                                  for a, v in truth.items()}

        def complemented_bits(W):
            stream = diag_streams("S7.2", seed).stream(f"{W}/truth/relations")
            return Tape([1 - stream.bit() for _ in range(720)])

        def overrides(names):
            return {"overrides": replaced("S7.2", seed, [f"{W}/{n}" for W in "AB" for n in names])}

        R = spec2.draw_reliabilities(diag_streams("S7.2", seed))
        yield "base bits", {"overrides": {f"{W}/truth/relations": complemented_bits(W) for W in "AB"}}, None
        yield "computed truths zero", {}, patched(computed(0))
        yield "computed truths one", {}, patched(computed(1))
        yield "class assignments", overrides(("truth/classes",)), None
        yield "flips and residual order", overrides(("features/flips", "features/noise")), None
        yield "reliabilities reversed", {"reliabilities": tuple(reversed(R))}, None
        yield "reliabilities equal", {"reliabilities": (775,) * 8}, None
        yield "correctness tapes", overrides(ERROR_STREAMS), None

    def test_structure_is_unchanged_by_every_intervention(self):
        changed_content = Counter()
        for seed in range(size(8, 1024)):
            base = pair_worlds("S7.2", seed)
            for world in base:
                check_validity(world)
            expected = [structure_bytes(w) for w in base]
            for name, arguments, patch in self.interventions(seed):
                if patch is None:
                    worlds = pair_worlds("S7.2", seed, **arguments)
                else:
                    with patch:
                        worlds = pair_worlds("S7.2", seed, **arguments)
                with self.subTest(seed=seed, intervention=name):
                    self.assertTrue([structure_bytes(w) for w in worlds] == expected, "the structure changed")
                changed_content[name] += sum(input_bytes(w) != input_bytes(b) for w, b in zip(worlds, base))
        for name, count in changed_content.items():
            self.assertGreater(count, 0, f"the intervention {name!r} never changed any content")
        self.assertEqual(len(changed_content), 8)

    def test_structure_builder_cannot_read_anything_else(self):
        self.assertEqual(list(inspect.signature(spec2.build_structure).parameters), ["streams", "W", "g", "J"])
        limited = diag_streams("S7.2g", 0).restricted(spec2.structure_stream_names("A"))
        for name in ("pair/reliability-values", "pair/reliability-assignment", "A/truth/classes", "A/truth/relations",
                     "A/features/flips", "A/features/noise", "A/errors/core/s0", "A/errors/extra/s0",
                     "B/structure/row-order"):
            with self.assertRaises(ForbiddenStream):
                limited.stream(name)
        log = []
        spec2.build_structure(diag_streams("S7.2g", 0, log=log).restricted(spec2.structure_stream_names("A")),
                              "A", 3, 56)
        self.assertEqual(sorted(log), sorted(f"S7.2g/A/structure/{n}" for n in spec2.STRUCTURE_STREAMS))


class S7_03_Exchangeability(unittest.TestCase):
    def test_every_source_takes_every_coverage_slot_equally_often(self):
        topics = spec2.canonical_entity_pairs()[:72]
        occupied = Counter()
        for names in itertools.permutations(range(8)):
            rows, _ = spec2.e_rows(names, topics, 56)
            counts = Counter(source for source, _, _ in rows)
            for source in range(8):
                occupied[source, spec2.OFFSETS.index(counts[source] - 16)] += 1
        self.assertEqual(occupied, Counter({(s, slot): 5040 for s in range(8) for slot in range(8)}))

    def test_slot_counts_follow_the_extra_source_permutation(self):
        extra_topics = spec2.canonical_entity_pairs()[:72]
        permutations = list(itertools.permutations(range(8)))
        for target in permutations[::size(499, 1)]:
            streams = diag_streams("S7.3t", 0, overrides={"A/structure/extra-sources": tape_for_permutation(target)})
            rows, _ = spec2.build_e(streams, "A", 56, extra_topics)
            counts = Counter(source for source, _, _ in rows)
            self.assertEqual([counts[target[i]] for i in range(8)], [16 + d for d in spec2.OFFSETS])

    def test_role_frequencies_and_relabelling(self):
        for seed in range(size(6, 64)):
            pair = diag_pair("S7.3", seed)
            for world in (pair.A, pair.B):
                blocks = world.audit_data.blocks
                for b in range(3):
                    group = [x for x in blocks if x[0] == "C" and x[1] == b]
                    self.assertEqual(Counter(x[4] for x in group), Counter({s: 7 for s in range(8)}))
                    self.assertEqual(Counter(x[5] for x in group), Counter({s: 7 for s in range(8)}))
                    self.assertEqual({(x[4], x[5]) for x in group}, set(itertools.permutations(range(8), 2)))
                report = [x for x in blocks if x[0] == "R"]
                self.assertEqual(Counter(x[3] for x in report), Counter({s: 21 for s in range(8)}))
                self.assertEqual(Counter(x[4] for x in report) + Counter(x[5] for x in report),
                                 Counter({s: 42 for s in range(8)}))
                self.assertEqual(sorted((x[3], x[4], x[5]) for x in report), sorted(spec2.relation_assignments()))

    def test_all_relabellings_of_the_canonical_assignment_sets(self):
        class_set = set(itertools.permutations(range(8), 2))
        relation_set = {(k, frozenset((i, j))) for k, i, j in spec2.relation_assignments()}
        self.assertEqual((len(class_set), len(relation_set)), (56, 168))
        for p in itertools.permutations(range(8)):
            self.assertEqual({(p[i], p[j]) for i, j in class_set}, class_set)
            self.assertEqual({(p[k], frozenset(p[s] for s in pair)) for k, pair in relation_set}, relation_set)

    def test_structure_streams_of_one_world_do_not_reach_the_other(self):
        for seed in range(size(2, 16)):
            base = pair_worlds("S7.3s", seed)
            for W, other in (("A", 1), ("B", 0)):
                for name in spec2.STRUCTURE_STREAMS:
                    worlds = pair_worlds("S7.3s", seed, overrides=replaced("S7.3s", seed, [f"{W}/structure/{name}"]))
                    with self.subTest(seed=seed, world=W, stream=name):
                        self.assertEqual(structure_bytes(worlds[other]), structure_bytes(base[other]))
                        self.assertNotEqual(structure_bytes(worlds[1 - other]), structure_bytes(base[1 - other]))

    def test_a_and_b_request_disjoint_world_streams(self):
        log = []
        streams = diag_streams("S7.3n", 0, log=log)
        R = spec2.draw_reliabilities(streams)
        del log[:]
        spec2.generate_world(streams, "A", 3, 56, R)
        a, = [set(log)]
        del log[:]
        spec2.generate_world(streams, "B", 3, 56, R)
        b = set(log)
        self.assertEqual(a, {f"S7.3n/A/{n}" for n in WORLD_STREAMS})
        self.assertEqual(b, {f"S7.3n/B/{n}" for n in WORLD_STREAMS})


class S7_04_OnlyReliabilitiesShared(unittest.TestCase):
    def test_every_world_stream_of_one_world_leaves_the_other_unchanged(self):
        for seed in range(size(1, 8)):
            base = pair_worlds("S7.4", seed)
            for W, mine, other in (("A", 0, 1), ("B", 1, 0)):
                for name in WORLD_STREAMS:
                    # a replacement may repeat the few draws that matter (four flips all 0, say), so further inputs
                    # are tried until the stream's own world changes; the other world must stay unchanged in each
                    for tag in range(16):
                        overrides = replaced("S7.4", seed, [f"{W}/{name}"], f"intervention-{tag}")
                        worlds = pair_worlds("S7.4", seed, overrides=overrides)
                        with self.subTest(seed=seed, world=W, stream=name, tag=tag):
                            self.assertTrue(spec2.tables(worlds[other]) == spec2.tables(base[other]),
                                            "the other world changed")
                        if spec2.tables(worlds[mine]) != spec2.tables(base[mine]):
                            break
                    else:
                        self.fail(f"replacing {W}/{name} never changed world {W}: the intervention is vacuous")

    def test_no_constructor_accepts_data_of_the_other_world(self):
        self.assertEqual(list(inspect.signature(spec2.generate_world).parameters),
                         ["streams", "W", "g", "J", "reliabilities", "mode"])
        self.assertEqual(list(inspect.signature(spec2.GenerateNormalPairV2).parameters),
                         ["seed", "locked_configuration"])


class S7_05_IndependentErrors(unittest.TestCase):
    def test_core_keys_are_unique_and_every_report_consumes_one_trial(self):
        for seed in range(size(4, 32)):
            streams = diag_streams("S7.5", seed)
            R = spec2.draw_reliabilities(streams)
            with captured_streams() as used:
                world = spec2.generate_world(streams, "A", 3, 56, R)
            check_validity(world)
            structure = world.audit_data.structure
            keys = [r.key for r in structure if r.key != spec2.EXTRA]
            self.assertEqual(len(keys), len(set(keys)))
            self.assertEqual(len(keys), 112 * 3 + 504)
            draws = Counter()
            for stream in used:
                if "/errors/" in stream.name:
                    draws[stream.name.split("/A/")[1]] += stream.draws
            expected = Counter()
            for row in structure:
                kind = "extra" if row.key == spec2.EXTRA else "core"
                expected[f"errors/{kind}/s{row.source}"] += 1
            self.assertEqual(draws, expected)

    def test_one_core_trial_across_its_threshold_changes_one_polarity(self):
        streams = diag_streams("S7.5c", 0)
        world = diag_world("S7.5c", 0)
        R = world.scoring_data.reliabilities
        structure = world.audit_data.structure
        trials = spec2.core_trials(streams, "A", structure)
        base = report_signs(world)
        for row in [r for r in structure if r.key != spec2.EXTRA][::size(97, 7)]:
            s = row.source
            values = [(999 if trials[k] < R[s] else 0) if k == row.key else trials[k] for k in core_keys(structure, s)]
            changed = diag_world("S7.5c", 0, overrides={f"A/errors/core/s{s}": Tape(values)})
            signs = report_signs(changed)
            self.assertEqual([i for i in base if base[i] != signs[i]], [row.id])

    def test_one_extra_error_stream_changes_only_that_sources_extra_reports(self):
        for seed in range(size(2, 16)):
            world = diag_world("S7.5e", seed)
            structure = world.audit_data.structure
            base = report_signs(world)
            for s in range(8):
                name = f"A/errors/extra/s{s}"
                changed = diag_world("S7.5e", seed, overrides=replaced("S7.5e", seed, [name]))
                signs = report_signs(changed)
                allowed = {r.id for r in structure if r.source == s and r.key == spec2.EXTRA}
                different = {i for i in base if base[i] != signs[i]}
                with self.subTest(seed=seed, source=s):
                    self.assertLessEqual(different, allowed)

    def test_row_permutation_does_not_move_core_trials(self):
        for seed in range(size(3, 32)):
            world = diag_world("S7.5r", seed)
            other = diag_world("S7.5r", seed, overrides=replaced("S7.5r", seed, ["A/structure/row-order"]))
            keys = {r.id: r.key for r in world.audit_data.structure}
            other_keys = {r.id: r.key for r in other.audit_data.structure}
            self.assertNotEqual(keys, other_keys)
            by_key = {keys[i]: ok for i, ok in report_correct(world).items() if keys[i] != spec2.EXTRA}
            other_by_key = {other_keys[i]: ok for i, ok in report_correct(other).items() if other_keys[i] != spec2.EXTRA}
            self.assertEqual(by_key, other_by_key)
            streams = diag_streams("S7.5r", seed)
            self.assertEqual(spec2.core_trials(streams, "A", world.audit_data.structure),
                             spec2.core_trials(streams, "A", other.audit_data.structure))

    @full_only
    def test_errors_are_independent_within_and_between_sources(self):
        within = [[0, 0, 0, 0] for _ in range(8)]
        between = {p: [0, 0, 0, 0] for p in itertools.combinations(range(8), 2)}

        def count(table, first, second):
            table[2 * (not first) + (not second)] += 1

        for seed in range(4096):
            world = diag_world("S7.5s", seed, reliabilities=FIXED_R)
            correct = report_correct(world)
            by_source = [[] for _ in range(8)]
            of = {}
            for r in world.system_input.reports:
                by_source[r.source].append(correct[r.id])
                of[r.source, r.atom] = correct[r.id]
            for s in range(8):
                for a, b in zip(by_source[s][0::2], by_source[s][1::2]):
                    count(within[s], a, b)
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
                    count(between[s, t], of[s, ser.AtomId(ser.RELATION, p, (x, y))],
                          of[t, ser.AtomId(ser.RELATION, q, (x, y))])
        tables = within + [between[p] for p in sorted(between)]
        self.assertEqual(len(tables), 36)
        self.assertTrue(all(sum(t) > 1000 for t in tables))
        p_values = [stats.fisher_two_sided(*t) for t in tables]
        self.assertEqual(stats.holm_rejections(p_values, 0.01), [], f"smallest p-values: {sorted(p_values)[:3]}")


if __name__ == "__main__":
    unittest.main()
