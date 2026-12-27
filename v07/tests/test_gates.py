"""S2 section 6: the gate settings N1, N3, N5, B1, P1 (6.1 to 6.5) and the admission checks (6.6)."""

from __future__ import annotations

import dataclasses
import inspect
import unittest
from collections import Counter

from worldgen import adapter, eligibility, gates, verify
from worldgen import serialize as ser
from worldgen import spec1, spec2
from worldgen.streams import Streams

from audit.v05.estimator import estimate_support

from tests.helpers import check_validity, diag_pair, size, structure_bytes

CONFIGURATION = spec2.LockedConfiguration(spec2.VERSION, "NORMAL", 3, 56)
SEED = 990000001  # the only seed used with public entry points here (DEV_SEEDS.md)


def requested_streams(build):
    """(result, [(namespace, full stream name)]) of every stream requested while `build` runs."""
    seen = []
    original = Streams.stream

    def stream(self, name):
        out = original(self, name)
        seen.append((self.namespace, out.name))
        return out

    Streams.stream = stream
    try:
        return build(), seen
    finally:
        Streams.stream = original


def diag(builder, seed: int, prefix: str, g: int = 3, J: int = 56) -> spec2.Pair:
    pair = builder(seed, g, J, namespace="diagnostic", prefix=prefix)
    check_validity(pair.A)
    check_validity(pair.B)
    return pair


def mixture_seed(bit: int, prefix: str) -> int:
    return next(s for s in range(64)
                if Streams(spec2.VERSION, s, "diagnostic", prefix).stream("pair/mixture").bit() == bit)


class S6_1_N1(unittest.TestCase):
    def test_equal_reliabilities_without_a_draw_and_normal_structure(self):
        pair, seen = requested_streams(lambda: diag(gates.n1_pair, 0, "S6.1/"))
        self.assertEqual(pair.reliabilities, (775,) * 8)
        self.assertEqual(pair.A.scoring_data.reliabilities, (775,) * 8)
        self.assertFalse([n for _, n in seen if "pair/reliability" in n])
        normal = diag_pair("S6.1", 0)
        for gate, plain in ((pair.A, normal.A), (pair.B, normal.B)):
            self.assertEqual(structure_bytes(gate), structure_bytes(plain))
            self.assertEqual(gate.system_input.features, plain.system_input.features)
            self.assertEqual(gate.audit_data.mode, "N1")

    def test_entry_point_uses_the_gate_namespace_and_prefix(self):
        _, seen = requested_streams(lambda: gates.GenerateGateN1PairV2(SEED, CONFIGURATION))
        self.assertEqual({ns for ns, _ in seen}, {"gate"})
        self.assertTrue(all(name.startswith("N1/") for _, name in seen))


class S6_2_N3(unittest.TestCase):
    def test_ordinary_generator_and_structure_only_degrees(self):
        pair, seen = requested_streams(lambda: gates.GenerateGateN3PairV2(SEED, CONFIGURATION))
        self.assertEqual({ns for ns, _ in seen}, {"gate"})
        self.assertTrue(all(name.startswith("N3/") for _, name in seen))
        plain = spec2.generate_pair(SEED, 3, 56, namespace="gate", prefix="N3/")
        for gate, normal in ((pair.A, plain.A), (pair.B, plain.B)):
            self.assertEqual(gate.system_input, normal.system_input)
            self.assertEqual(gate.scoring_data, normal.scoring_data)
            self.assertEqual(gate.audit_data.mode, "N3")
            degrees = gates.n3_structure_only_degrees(spec2.tables(gate)["structure"])
            self.assertEqual(len(set(degrees.values())), 8)
            counts = Counter(f"s{r.source}" for r in gate.system_input.reports)
            self.assertEqual({s: d * (counts[s] + 1) for s, d in degrees.items()}, dict(counts))
        self.assertEqual(list(inspect.signature(gates.n3_structure_only_degrees).parameters), ["structure_table"])


class S6_3_N5(unittest.TestCase):
    def test_the_bit_is_drawn_first_under_the_n5_prefix(self):
        _, seen = requested_streams(lambda: gates.GenerateGateN5PairV2(SEED, CONFIGURATION))
        self.assertEqual(seen[0], ("gate", "N5/pair/mixture"))
        self.assertEqual({ns for ns, _ in seen}, {"gate"})
        self.assertTrue(all(name.startswith("N5/") for _, name in seen))

    def test_branch_zero_is_an_equal_reliability_pair(self):
        seed = mixture_seed(0, "S6.3/")
        pair = diag(gates.n5_pair, seed, "S6.3/")
        self.assertEqual(pair.reliabilities, (775,) * 8)
        self.assertEqual(pair.A.system_input.rules, spec2.RULES)
        self.assertEqual(pair.A.audit_data.configuration, (("g", 3), ("J", 56), ("mixture", 0)))
        normal = spec2.generate_world(Streams(spec2.VERSION, seed, "diagnostic", "S6.3/"), "A", 3, 56,
                                      pair.reliabilities)
        self.assertEqual(pair.A.system_input, normal.system_input)

    def test_branch_one_theory_truth_and_eligibility(self):
        seed = mixture_seed(1, "S6.3/")
        pair = diag(gates.n5_pair, seed, "S6.3/")
        streams = Streams(spec2.VERSION, seed, "diagnostic", "S6.3/")
        self.assertEqual(pair.reliabilities, spec2.draw_reliabilities(streams))
        for W, world in (("A", pair.A), ("B", pair.B)):
            self.assertEqual(world.system_input.rules, gates.N5_RULES)
            self.assertEqual(world.audit_data.configuration, (("g", 3), ("J", 56), ("mixture", 1)))
            normal = spec2.generate_world(streams, W, 3, 56, pair.reliabilities)
            self.assertEqual(structure_bytes(world), structure_bytes(normal))
            self.assertEqual(world.system_input.features, normal.system_input.features)
            self.assertEqual(world.system_input.reports, normal.system_input.reports)
            truth = set(world.scoring_data.true_atoms)
            for x, y in spec2.canonical_entity_pairs():
                self.assertEqual(ser.AtomId(1, 5, (x, y)) in truth, ser.AtomId(1, 4, (x, y)) in truth)
            self.assertTrue(all(r.atom.index != 5 for r in world.system_input.reports))
            heads = [r for r in world.system_input.reports if r.atom.index == 4]
            self.assertEqual(len({r.atom for r in heads}), 168)
            self.assertEqual(len(heads), 168)
            self.assertEqual(Counter(r.source for r in heads), Counter({s: 21 for s in range(8)}))
            adapted = adapter.adapt(world.system_input)
            self.assertEqual(len(adapted.vocabulary), 1472)
            right = sum((r.atom in truth) == (r.polarity == ser.POS) for r in heads)
            counts = eligibility.closure_counts(world, adapted)
            self.assertEqual((counts.d_correct, counts.d_wrong), (right, 168 - right))
            self.assertEqual(counts.eligible, 0 < right < 168)

    def test_branch_one_rules_change_no_implication_and_no_degree(self):
        pair = diag(gates.n5_pair, mixture_seed(1, "S6.3/"), "S6.3/")
        for world in (pair.A, pair.B)[:size(1, 2)]:
            adapted = adapter.adapt(world.system_input)
            arguments = (adapted.vocabulary, adapted.sources)
            with_rules = estimate_support(adapted.reports, adapted.class_units, adapted.rules, *arguments)[1]
            without = estimate_support(adapted.reports, adapted.class_units, (), *arguments)[1]
            self.assertEqual(with_rules["implicated_row_ids"], without["implicated_row_ids"])
            self.assertEqual(with_rules["sources"], without["sources"])
            self.assertEqual(with_rules["n_conflict_atoms"], without["n_conflict_atoms"])


class S6_4_B1(unittest.TestCase):
    def test_counts_follow_the_reliability_rank_and_nothing_else_differs(self):
        for seed in range(size(4, 32)):
            broken = diag(gates.b1_pair, seed, "S6.4/")
            normal = diag_pair("S6.4", seed)
            self.assertEqual(broken.reliabilities, normal.reliabilities)
            ascending = sorted(range(8), key=lambda s: broken.reliabilities[s])
            for world, plain in ((broken.A, normal.A), (broken.B, normal.B)):
                counts = Counter(r.source for r in world.system_input.reports)
                self.assertEqual([counts[s] for s in ascending], list(range(107, 136, 4)))
                self.assertEqual(world.audit_data.mode, gates.BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS)

                def rest(w):
                    rows = sorted((r.key, r.source, r.atom) for r in w.audit_data.structure if r.key != spec2.EXTRA)
                    topics = Counter(r.atom for r in w.audit_data.structure if r.key == spec2.EXTRA)
                    return rows, topics, [b for b in w.audit_data.blocks if b[0] != "E"]

                self.assertEqual(rest(world), rest(plain))
                self.assertEqual(world.system_input.features, plain.system_input.features)
                self.assertEqual(world.scoring_data, plain.scoring_data)

    def test_the_switch_has_to_be_named(self):
        self.assertEqual(gates.BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS, "BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS")
        with self.assertRaises(TypeError):
            gates.GenerateBrokenB1PairV2(SEED, CONFIGURATION)
        with self.assertRaises(ValueError):
            gates.GenerateBrokenB1PairV2(SEED, CONFIGURATION, switch="B1")
        pair, seen = requested_streams(lambda: gates.GenerateBrokenB1PairV2(
            SEED, CONFIGURATION, switch="BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS"))
        self.assertTrue(all(ns == "gate" and name.startswith("B1/") for ns, name in seen))
        self.assertFalse([n for _, n in seen if "extra-sources" in n])
        self.assertIn(b"BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS", spec2.tables(pair.A)["provenance"])


class S6_5_P1(unittest.TestCase):
    def test_the_first_draft_generator_through_its_own_entry_point(self):
        pair, seen = requested_streams(lambda: gates.GenerateGateP1PairV1(SEED))
        self.assertEqual({ns for ns, _ in seen}, {"gate"})
        self.assertTrue(all(name.startswith(("pair/", "A/", "B/")) for _, name in seen))
        same = spec1.generate_pair(SEED, 12, 3, namespace="gate", mode="P1")
        self.assertEqual(pair, same)
        for world in (pair.A, pair.B):
            check_validity(world)
            self.assertEqual((world.audit_data.generator_version, world.audit_data.mode), ("WORLD-SPEC-1", "P1"))
            self.assertEqual(world.audit_data.configuration, (("L", 12), ("J", 3)))

    def test_spec1_shares_only_streams_and_serialization(self):
        source = inspect.getsource(spec1)
        imports = [line for line in source.splitlines() if line.startswith(("from worldgen", "import worldgen"))]
        self.assertEqual(imports, ["from worldgen import serialize as ser",
                                   "from worldgen.serialize import AtomId, FeatureRec, ReportRec",
                                   "from worldgen.streams import LABEL_SPEC_1, Streams"])


class S6_6_Admission(unittest.TestCase):
    PREFIX = "S6.6/"

    def check(self, pair, seed=0, configuration=CONFIGURATION):
        verify.check_pair(pair, seed, configuration, namespace="diagnostic", prefix=self.PREFIX)

    def rejected(self, pair, seed=0, configuration=CONFIGURATION) -> str:
        with self.assertRaises(verify.AdmissionError) as caught:
            self.check(pair, seed, configuration)
        return str(caught.exception)

    def admitted(self, pair, seed, configuration=CONFIGURATION):
        try:
            self.check(pair, seed, configuration)
        except verify.AdmissionError as error:
            self.fail(f"a normal pair was rejected: {error}")

    def test_normal_pairs_are_admitted(self):
        for g in spec2.G_VALUES:
            for J in spec2.J_VALUES:
                configuration = spec2.LockedConfiguration(spec2.VERSION, "NORMAL", g, J)
                self.admitted(diag_pair("S6.6", 0, g, J), 0, configuration)
        for seed in range(size(4, 64)):
            self.admitted(diag_pair("S6.6", seed), seed)

    def gate_pairs(self):
        yield "N1", diag(gates.n1_pair, 0, self.PREFIX)
        yield "N3", spec2.generate_pair(0, 3, 56, namespace="diagnostic", prefix=self.PREFIX, mode="N3")
        for bit in (0, 1):
            yield f"N5 bit {bit}", diag(gates.n5_pair, mixture_seed(bit, self.PREFIX), self.PREFIX)
        yield "B1", diag(gates.b1_pair, 0, self.PREFIX)
        yield "P1", spec1.generate_pair(0, namespace="diagnostic", prefix=self.PREFIX, mode="P1")

    def test_every_gate_provenance_is_rejected(self):
        for name, pair in self.gate_pairs():
            seed = mixture_seed(int(name[-1]), self.PREFIX) if name.startswith("N5") else 0
            with self.subTest(gate=name):
                self.assertRegex(self.rejected(pair, seed), "mode|generator version")

    def relabelled(self, pair) -> spec2.Pair:
        def world(w):
            audit = dataclasses.replace(w.audit_data, mode="NORMAL", configuration=(("g", 3), ("J", 56)))
            return spec2.World(w.system_input, w.scoring_data, audit)

        return spec2.Pair(world(pair.A), world(pair.B), pair.reliabilities)

    def test_gate_content_is_rejected_even_when_relabelled_normal(self):
        for name, pair in self.gate_pairs():
            if name in ("P1", "N3"):
                continue
            seed = mixture_seed(int(name[-1]), self.PREFIX) if name.startswith("N5") else 0
            with self.subTest(gate=name):
                self.rejected(self.relabelled(pair), seed)
        foreign = spec2.generate_pair(0, 3, 56, namespace="gate", prefix="N3/", mode="N3")
        self.assertIn("replay", self.rejected(self.relabelled(foreign)))

    def test_b1_passes_the_shape_checks_and_fails_the_replay(self):
        message = self.rejected(self.relabelled(diag(gates.b1_pair, 0, self.PREFIX)))
        self.assertIn("replay", message)
        self.assertNotIn("count multiset", message)

    def test_tampered_pairs_are_rejected(self):
        pair = diag_pair("S6.6", 0)
        A = pair.A

        def with_A(system_input=A.system_input, scoring_data=A.scoring_data, audit_data=A.audit_data):
            return spec2.Pair(spec2.World(system_input, scoring_data, audit_data), pair.B, pair.reliabilities)

        replace = dataclasses.replace
        reports = list(A.system_input.reports)
        reports[0] = reports[0]._replace(source=(reports[0].source + 1) % 8)
        structure = list(A.audit_data.structure)
        structure[0], structure[1] = (structure[1]._replace(id=structure[0].id),
                                      structure[0]._replace(id=structure[1].id))
        cases = {
            "report source": with_A(system_input=replace(A.system_input, reports=tuple(reports))),
            "rules": with_A(system_input=replace(A.system_input, rules=A.system_input.rules[:7])),
            "version": with_A(audit_data=replace(A.audit_data, generator_version="WORLD-SPEC-1")),
            "mode": with_A(audit_data=replace(A.audit_data, mode="N1")),
            "configuration": with_A(audit_data=replace(A.audit_data, configuration=(("g", 2), ("J", 56)))),
            "row order": with_A(audit_data=replace(A.audit_data, structure=tuple(structure))),
            "blocks": with_A(audit_data=replace(A.audit_data, blocks=A.audit_data.blocks[::-1])),
            "vector": spec2.Pair(A, pair.B, (775,) * 8),
            "swapped worlds": spec2.Pair(pair.B, pair.A, pair.reliabilities),
        }
        for name, broken in cases.items():
            with self.subTest(case=name):
                self.rejected(broken)
        self.rejected(pair, 1)
        self.rejected(pair, 0, spec2.LockedConfiguration(spec2.VERSION, "NORMAL", 2, 56))

    def test_the_replay_is_written_separately(self):
        source = inspect.getsource(verify)
        self.assertIn("from worldgen.spec2 import LockedConfiguration", source)
        self.assertNotIn("spec2.", source)


if __name__ == "__main__":
    unittest.main()
