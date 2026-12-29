"""Counts of section 7.1 and 2.2, the theory on 20 entities, the tables, the learner's input and the admission check."""

from __future__ import annotations

import inspect
import itertools
import re
import sys
import unittest
from collections import Counter
from dataclasses import fields, replace
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from worlds_common import NAMESPACE, PREFIX, Tape, pair, shuffle_words, spec3  # noqa: E402

from evaluation import forms  # noqa: E402
from worldgen import adapter  # noqa: E402
from worldgen import serialize as ser  # noqa: E402
from worldgen.spec2 import SystemInput  # noqa: E402
from worldgen.streams import Streams  # noqa: E402
from worlds.check import AdmissionError  # noqa: E402

SEEDS = range(6)


def relation(p, x, y):
    return ser.AtomId(ser.RELATION, p, (x, y))


def worlds_of(p):
    return ((version, W, getattr(version, W)) for version in (p.on, p.off) for W in "AB")


class Counts(unittest.TestCase):
    def test_structural_numbers(self):
        for seed in SEEDS:
            for _, W, world in worlds_of(pair(seed)):
                reports, blocks = world.system_input.reports, world.audit_data.blocks
                by_predicate = Counter(r.atom.index for r in reports)
                kinds = Counter(b[0] for b in blocks)
                self.assertEqual(kinds, {"C": 112, "R": 168, "E": 192})
                c_reports = by_predicate[0] + by_predicate[1]
                e_reports = sum(1 for row in world.audit_data.structure if row.key == "EXTRA")
                self.assertEqual((c_reports, len(reports) - c_reports - e_reports, e_reports, len(reports)),
                                 (224, 504, 352, 1080))
                reporters = Counter(r.atom for r in reports)
                multiplicity = Counter(reporters.values())
                self.assertEqual((len(reporters), multiplicity[1], multiplicity[2]), (920, 760, 160))
                self.assertEqual(20 * 19 * 5 - len(reporters), 980)
                self.assertEqual([r.id for r in reports], [f"R{t:04d}" for t in range(1080)])
                self.assertEqual(len({(b[1], b[2]) for b in blocks if b[0] == "R"}
                                     | {(b[1], b[2]) for b in blocks if b[0] == "E"}), 360)  # 20 pairs unused

    def test_vocabulary(self):
        world = pair(0).on.A
        self.assertEqual(len(world.system_input.features), 160)
        self.assertEqual(world.system_input.features[-1].id, "F159")
        self.assertEqual(len(world.audit_data.flips), 5)
        atoms = adapter.adapt(world.system_input).vocabulary
        self.assertEqual(len(atoms), 1940)

    def test_coverage_common_atoms_and_logical_status(self):
        for seed in SEEDS:
            p = pair(seed)
            self.assertEqual(sorted(p.shared.extra), [0, 1, 2, 3, 5, 6, 7, 8])
            self.assertEqual(sorted(s for q in p.shared.pairs for s in q), list(range(8)))
            self.assertEqual(list(p.shared.pairs), sorted(p.shared.pairs))
            for _, _, world in worlds_of(p):
                reports = world.system_input.reports
                counts = Counter(r.source for r in reports)
                self.assertEqual([counts[s] for s in range(8)], [131 + p.shared.extra[s] for s in range(8)])
                sources = {}
                for r in reports:
                    sources.setdefault(r.atom, set()).add(r.source)
                common = {a: tuple(sorted(s)) for a, s in sources.items() if len(s) == 2}
                self.assertEqual(Counter(common.values()), {q: 40 for q in p.shared.pairs})
                for atom in common:
                    self.assertEqual(atom.index, 2)
                    self.assertNotIn(relation(3, *atom.args), sources)
                    self.assertNotIn(relation(4, *atom.args), sources)

    def test_rules_are_valid_on_the_enlarged_vocabulary(self):
        for _, _, world in worlds_of(pair(1)):
            truth = set(world.scoring_data.true_atoms)
            instances = 0
            for rule in world.system_input.rules:
                for x in range(20):
                    for y in range(20):
                        if x == y:
                            continue
                        theta = {"X": x, "Y": y}

                        def holds(lit):
                            atom = ser.AtomId(lit.family, lit.index, tuple(theta[v] for v in lit.variables))
                            return (atom in truth) == (lit.polarity == ser.POS)

                        instances += 1
                        if all(holds(lit) for lit in rule.body):
                            self.assertTrue(holds(rule.head))
            self.assertEqual(instances, 3040)

    def test_class_fit_and_memberships(self):
        for seed in SEEDS:
            p = pair(seed)
            for W in "AB":
                world = getattr(p.on, W)
                adapted = adapter.adapt(world.system_input)
                self.assertTrue(adapted.fit.usable)
                members = forms.class_memberships(adapted)
                self.assertEqual(len(members), 40)
                near = {key for key, value in members.items() if value > 0.9992}
                self.assertEqual(len(near), 20)
                self.assertTrue(all(0 < value < 0.01 for key, value in members.items() if key not in near))
                truth = set(world.scoring_data.true_atoms)
                for x in range(20):
                    c = 0 if ser.AtomId(ser.CLASS, 0, (x,)) in truth else 1
                    observed = c ^ world.audit_data.flips[x // 4]
                    self.assertIn(adapter.atom(ser.AtomId(ser.CLASS, observed, (x,))), {atom for _, atom in near})
                for b in range(5):
                    self.assertEqual(sum(ser.AtomId(ser.CLASS, 0, (x,)) in truth for x in range(4 * b, 4 * b + 4)), 2)


class SharedPermutations(unittest.TestCase):
    """Section 10.3: all 40,320 words of either shared shuffle."""

    def test_every_matching_and_every_slot_equally_often(self):
        matchings, slots = Counter(), Counter()
        for target in itertools.permutations(range(8)):
            tape = Tape(shuffle_words(range(8), target))
            streams = Streams(spec3.VERSION, 0, NAMESPACE, PREFIX, overrides={
                "pair/structure/matching": tape, "pair/structure/extra-sources": tape})
            shared = spec3.build_shared_structure(streams)
            matchings[shared.pairs] += 1
            slots.update(enumerate(shared.extra))
        self.assertEqual((len(matchings), set(matchings.values())), (105, {384}))
        self.assertEqual((len(slots), set(slots.values())), (64, {5040}))


class Isolation(unittest.TestCase):
    def test_structure_builders_take_no_content(self):
        parameters = {f: tuple(inspect.signature(getattr(spec3, f)).parameters)
                      for f in ("build_shared_structure", "build_c", "build_r", "build_e", "build_structure")}
        self.assertEqual(parameters, {
            "build_shared_structure": ("streams",), "build_c": ("streams", "W"), "build_r": ("streams", "W"),
            "build_e": ("streams", "W", "available", "shared"), "build_structure": ("streams", "W", "shared")})
        self.assertEqual(tuple(f.name for f in fields(spec3.SharedStructure)), ("pairs", "extra"))

    def test_the_learner_input_holds_no_private_label(self):
        word = re.compile(r"F\d{3}|R\d{4}|POS|NEG|[XY]")
        allowed = {"SystemInput", "FeatureRec", "ReportRec", "AtomId", "RuleRec", "LiteralRec", "tuple", "int", "str"}
        seen = set()

        def walk(value):
            seen.add(type(value).__name__)
            if isinstance(value, str):
                self.assertIsNotNone(word.fullmatch(value), value)
            elif isinstance(value, SystemInput):
                for f in fields(value):
                    walk(getattr(value, f.name))
            elif isinstance(value, tuple):
                for item in value:
                    walk(item)

        for _, _, world in worlds_of(pair(2)):
            self.assertEqual(tuple(f.name for f in fields(world.system_input)),
                             ("features", "prototypes_quarters", "sigma_quarters", "reports", "rules"))
            self.assertEqual(world.system_input.reports[0]._fields, ("id", "source", "atom", "polarity"))
            walk(world.system_input)
        self.assertEqual(seen, allowed)


class Tables(unittest.TestCase):
    def test_public_tables_are_those_of_v07(self):
        p = pair(3)
        world = p.on.A
        tables = spec3.public_tables(world)
        self.assertEqual(tables, ser.world_tables(world.system_input, world.scoring_data, world.audit_data))
        self.assertEqual(sorted(tables), sorted(("features", "prototypes", "sigma", "reports", "rules", "structure",
                                                 "true_atoms", "reliabilities", "keys", "blocks", "flips", "provenance")))
        self.assertEqual(tables["provenance"], b"version\tWORLD-SPEC-3\nmode\tNORMAL\ng\t2\nJ\t40\n")
        self.assertEqual(tables["reports"].count(b"\n"), 1080)
        singles = [line for line in tables["blocks"].split(b"\n") if line.startswith(b"E\t") and line.endswith(b"\t-")]
        self.assertEqual(len(singles), 32)

    def test_private_tables(self):
        p = pair(3)
        private = spec3.private_tables(p)
        self.assertEqual(list(private), ["pairs.tsv", "sources.tsv", "A/own.tsv", "A/common.tsv", "B/own.tsv",
                                         "B/common.tsv"])
        for name, data in private.items():
            self.assertTrue(data.endswith(b"\n"))
            self.assertNotIn(b"\r", data)
            self.assertFalse(data.startswith(b"\xef\xbb\xbf"))
        rows = {name: [line.split("\t") for line in data.decode("utf-8").splitlines()] for name, data in private.items()}
        self.assertEqual([len(rows[n]) for n in private], [5, 9, 1081, 161, 1081, 161])
        for row in rows["pairs.tsv"][1:]:
            active = int(row[0]) in p.habits.active
            self.assertEqual(row[3], str(int(active)))
            if active:
                self.assertEqual(row[7], str(2**64 - 1))
            else:
                self.assertEqual(row[4:], ["-"] * 4)
        for row in rows["sources.tsv"][1:]:
            s = int(row[0][1:])
            self.assertEqual(Fraction(int(row[4]), int(row[5])), p.reference_on[s])
            self.assertEqual(Fraction(int(row[6]), int(row[7])), p.reference_off[s])
            self.assertEqual(Fraction(int(row[6]), int(row[7])), Fraction(int(row[1]), 1000))
        for row in rows["A/common.tsv"][1:]:
            if int(row[0]) not in p.habits.active:
                self.assertEqual(row[6:], ["-", "0", "0", "0"])
        self.assertEqual([(int(r[0]), int(r[1])) for r in rows["B/common.tsv"][1:]],
                         [(b, t) for b in range(4) for t in range(40)])


class Admission(unittest.TestCase):
    """`check_pair` accepts generated pairs and refuses one altered thing at a time."""

    def refused(self, altered, text):
        with self.assertRaisesRegex(AdmissionError, text):
            spec3.check_pair(altered)

    def test_generated_pairs_are_admissible(self):
        for seed in SEEDS:
            spec3.check_pair(pair(seed))

    def with_report(self, p, version, W, index, **change):
        chosen = getattr(p, version)
        world = getattr(chosen, W)
        reports = list(world.system_input.reports)
        reports[index] = reports[index]._replace(**change)
        world = replace(world, system_input=replace(world.system_input, reports=tuple(reports)))
        return replace(p, **{version: replace(chosen, **{W: world})})

    def test_altered_published_signs(self):
        p = pair(0)
        other = {ser.POS: ser.NEG, ser.NEG: ser.POS}
        first = p.on.A.system_input.reports[0]
        self.refused(self.with_report(p, "on", "A", 0, polarity=other[first.polarity]), "recorded copies")
        first = p.off.B.system_input.reports[0]
        self.refused(self.with_report(p, "off", "B", 0, polarity=other[first.polarity]), "not the personal ones")

    def test_altered_reference(self):
        p = pair(0)
        s = p.habits.copier[p.habits.active[0]]
        reference = list(p.reference_on)
        reference[s] = p.reference_off[s]
        self.assertNotEqual(reference[s], p.reference_on[s])
        self.refused(replace(p, reference_on=tuple(reference)), "reference with copying")
        reference = list(p.reference_off)
        reference[0] += Fraction(1, 10**30)
        self.refused(replace(p, reference_off=tuple(reference)), "reference without copying")

    def test_altered_copy_record(self):
        p = pair(0)
        b = p.habits.active[0]
        record = p.records["A"]
        common = list(record.common)
        common[40 * b] = common[40 * b]._replace(would_copy=not common[40 * b].would_copy)
        altered = replace(p, records={**p.records, "A": replace(record, common=tuple(common))})
        self.refused(altered, "q < K")

    def test_altered_shared_structure_and_habits(self):
        p = pair(0)
        extra = list(p.shared.extra)
        extra[0], extra[1] = extra[1], extra[0]
        self.refused(replace(p, shared=replace(p.shared, extra=tuple(extra))), "coverage")
        low_high = list(p.shared.pairs)
        (a, b), (c, d) = low_high[0], low_high[1]
        low_high[0], low_high[1] = tuple(sorted((a, c))), tuple(sorted((b, d)))
        self.refused(replace(p, shared=replace(p.shared, pairs=tuple(sorted(low_high))),
                             habits=replace(p.habits, active=(), original={}, copier={}, K={})), "two copying pairs")

    def test_altered_reliabilities(self):
        p = pair(0)
        world = p.off.B
        vector = (world.scoring_data.reliabilities[0] + 1, *world.scoring_data.reliabilities[1:])
        world = replace(world, scoring_data=replace(world.scoring_data, reliabilities=vector))
        self.refused(replace(p, off=replace(p.off, B=world)), "one reliability vector")


if __name__ == "__main__":
    unittest.main()
