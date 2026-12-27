"""S2 7.11 to 7.14: rules that combine evidence (forced group flips and the score table of 4.3), unequal counts, the hand
fixtures of section 8 with the full-schedule interventions of 8.4, and the eligibility regression.

Of the examples of section 8 only facts, closure, conflicts, implicated reports, degrees and the contents of D are tested.
"""

from __future__ import annotations

import itertools
import unittest
from collections import Counter
from fractions import Fraction

from worldgen import adapter, eligibility, measures
from worldgen import serialize as ser
from worldgen import spec2

from audit.v04.diagnosis import closure_of
from audit.v04.prestudy import conflict_atoms
from audit.v05.estimator import estimate_support
from audit.v06.estimate import s12_facts
from audit.v06.groups import assign_groups
from audit.v06.scores import claim_scores, initial_facts
from audit.v06.units import relation_units
from tesaron.atoms import Atom, build_vocabulary, entity_names
from tesaron.degrees import Membership
from tesaron.enums import Channel, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tesaron.worlds.generator import ReportRow

from tests import stats
from tests.helpers import (diag_streams, diag_world, error_overrides, flip_tape, full_only,
                           report_correct, size, structure_bytes, tape_for_permutation)

POS, NEG = Channel.POS, Channel.NEG
# arbitrary fixed source degrees for the score table of 4.3 (s3 and s4 tie); unrelated to any reliability
FIXED_DEGREES = {"s0": 0.55, "s1": 0.60, "s2": 0.65, "s3": 0.70, "s4": 0.70, "s5": 0.80, "s6": 0.85, "s7": 0.90}


def opposite(channel):
    return NEG if channel is POS else POS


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


class S7_11_RulesCombiningEvidence(unittest.TestCase):
    TEST = "S7.11"
    FLIPPED_ENTITIES = {"e00", "e01", "e02", "e03"}

    def worlds(self, seed: int):
        """The same world without any flip and with group 0 flipped."""
        out = []
        for flipped in ((), (0,)):
            world = diag_world(self.TEST, seed, overrides={"A/features/flips": flip_tape(flipped)})
            self.assertEqual(world.audit_data.flips, tuple(int(b in flipped) for b in range(4)))
            out.append((world, adapter.adapt(world.system_input)))
        return out

    def group_topics(self, world) -> list:
        return [(f"e{x:02d}", f"e{y:02d}", i, j) for kind, b, x, y, i, j in
                (blk for blk in world.audit_data.blocks if blk[0] == "C") if b == 0]

    def test_a_admits_the_other_class_and_reverses_56_inferences(self):
        (plain, a_plain), (flipped, a_flipped) = self.worlds(0)
        self.assertEqual(plain.system_input.reports, flipped.system_input.reports)
        self.assertEqual(plain.scoring_data, flipped.scoring_data)
        self.assertEqual(structure_bytes(plain), structure_bytes(flipped))
        before = measures.observed_classes(a_plain.class_units)
        after = measures.observed_classes(a_flipped.class_units)
        self.assertEqual({e for e in before if before[e] != after[e]}, self.FLIPPED_ENTITIES)
        self.assertEqual([len(before), len(after)], [16, 16])

        def inferred(adapted):
            premises = tuple(r for r in adapted.reports if r.atom.pred == "r0")
            closure = closure_of(s12_facts(premises, adapted.class_units), adapted.rules, adapted.vocabulary)
            return {a.args: ch for ch, a in closure if a.pred == "r1"}

        first, second = inferred(a_plain), inferred(a_flipped)
        topics = self.group_topics(plain)
        self.assertEqual(len(topics), 56)
        reversed_topics = {args for args in first if first[args] is not second[args]}
        self.assertEqual(reversed_topics, {(x, y) for x, y, _, _ in topics})
        for world, adapted in ((plain, a_plain), (flipped, a_flipped)):
            closure = closure_of(s12_facts(adapted.reports, adapted.class_units), adapted.rules, adapted.vocabulary)
            oracle_rows, oracle_atoms = measures.local_oracle(adapted.reports,
                                                              measures.observed_classes(adapted.class_units))
            self.assertEqual(conflict_atoms(closure), oracle_atoms)
            self.assertEqual(parity_conflicts(world), (oracle_atoms, oracle_rows))

    @full_only
    def test_general_estimator_on_the_forced_flip(self):
        for world, adapted in self.worlds(0):
            _, record = estimate_support(adapted.reports, adapted.class_units, adapted.rules, adapted.vocabulary,
                                         adapted.sources)
            self.assertEqual(record["implicated_row_ids"], parity_conflicts(world)[1])

    def test_b_keeps_both_facts_and_exchanges_near_and_weak(self):
        (plain, a_plain), (flipped, a_flipped) = self.worlds(0)
        facts = [initial_facts(a.class_units, a.vocabulary) for a in (a_plain, a_flipped)]
        self.assertEqual(set(facts[0]), set(facts[1]))
        self.assertEqual(len(facts[0]), 32)
        exchanged = {a.args[0] for ch, a in facts[0] if (facts[0][ch, a] > 0.5) != (facts[1][ch, a] > 0.5)}
        self.assertEqual(exchanged, self.FLIPPED_ENTITIES)
        d_plain = eligibility.d_claims(plain, a_plain)
        d_flipped = eligibility.d_claims(flipped, a_flipped)
        self.assertEqual(set(d_plain), set(d_flipped))
        self.assertEqual(eligibility.closure_counts(plain, a_plain), eligibility.closure_counts(flipped, a_flipped))
        targets = {(x, y) for x, y, _, _ in self.group_topics(plain)}
        for adapted in (a_plain, a_flipped):
            premises = tuple(r for r in adapted.reports if r.atom.pred == "r0")
            closure = closure_of(initial_facts({**adapted.class_units, **relation_units(
                premises, {s: 1.0 for s in adapted.sources}, adapted.vocabulary)}, adapted.vocabulary),
                adapted.rules, adapted.vocabulary)
            signs = Counter(a.args for _, a in closure if a.pred == "r1")
            self.assertTrue(all(signs[t] == 2 for t in targets))
        moved = {claim for claim in d_plain if (d_plain[claim] > 0.5) != (d_flipped[claim] > 0.5)}
        self.assertEqual({a.args for _, a in moved}, targets)
        self.assertEqual(len(moved), 56)

    def check_scores(self, world, adapted):
        units = {**adapted.class_units, **relation_units(adapted.reports, FIXED_DEGREES, adapted.vocabulary)}
        scores = claim_scores(initial_facts(units, adapted.vocabulary), adapted.rules, adapted.vocabulary)
        groups = assign_groups(frozenset(scores), adapted.class_units, adapted.reports)
        sign = {r.atom: r.polarity for r in adapted.reports}
        ties = 0
        for block in world.audit_data.blocks:
            if block[0] == "C":
                _, _, x, y, i, j = block
                entity, pair = f"e{x:02d}", (f"e{x:02d}", f"e{y:02d}")
                r0, r1 = Atom("r0", pair), Atom("r1", pair)
                u = [adapted.class_units[Atom(f"c{c}", (entity,))].mu_pos.value for c in (0, 1)]
                near = 0 if u[0] > u[1] else 1
                d_i, d_h = FIXED_DEGREES[f"s{i}"], FIXED_DEGREES[f"s{j}"]
                w = min(u[1 - near], d_i)
                near_sign = sign[r0] if near == 0 else opposite(sign[r0])
                agrees = near_sign is sign[r1]
                expected_or = max(d_h, d_i) if agrees else max(d_h, w)
                expected_d = w if agrees else d_i
                self.assertEqual(scores[sign[r1], r1], expected_or)
                self.assertEqual(scores[opposite(sign[r1]), r1], expected_d)
                self.assertEqual((groups[sign[r1], r1], groups[opposite(sign[r1]), r1]), ("OR", "D"))
                ties += d_h == d_i
            elif block[0] == "R":
                _, x, y, k, i, j, bit = block
                pair = (f"e{x:02d}", f"e{y:02d}")
                first, second, head = (Atom(f"r{p}", pair) for p in (2, 3, 4))
                inferred = POS if sign[first] is not sign[second] else NEG
                reporter = {bit: i, 1 - bit: j}
                d1, d2, d_h = FIXED_DEGREES[f"s{reporter[0]}"], FIXED_DEGREES[f"s{reporter[1]}"], FIXED_DEGREES[f"s{k}"]
                if inferred is sign[head]:
                    self.assertEqual(scores[sign[head], head], max(d_h, min(d1, d2)))
                    self.assertNotIn((opposite(sign[head]), head), scores)
                else:
                    self.assertEqual(scores[sign[head], head], d_h)
                    self.assertEqual(scores[inferred, head], min(d1, d2))
                    self.assertEqual(groups[inferred, head], "D")
        return ties

    def test_scores_of_section_4_3_including_ties(self):
        ties = sum(self.check_scores(world, adapted) for world, adapted in self.worlds(0))
        self.assertGreater(ties, 0, "no head and input source with equal degrees occurred")

    def test_fit_is_usable_and_admission_conventions_hold_with_flips(self):
        for world, adapted in self.worlds(0):
            self.assertTrue(adapted.fit.converged and not adapted.fit.degenerate)
            self.assertLessEqual(adapted.fit.n_iter, 5)
            self.assertEqual(len(s12_facts((), adapted.class_units)), 16)
            self.assertEqual(len(initial_facts(adapted.class_units, adapted.vocabulary)), 32)


class S7_12_UnequalCounts(unittest.TestCase):
    def extra_counts(self, streams, J: int = 56) -> list:
        structure, _ = spec2.build_structure(streams.restricted(spec2.structure_stream_names("A")), "A", 3, J)
        counts = Counter(r.source for r in structure if r.key == spec2.EXTRA)
        return [counts[s] for s in range(8)]

    def test_counts_change_only_with_the_coverage_permutation(self):
        base = self.extra_counts(diag_streams("S7.12", 0))
        for name in spec2.STRUCTURE_STREAMS:
            streams = diag_streams("S7.12", 0)
            other = self.extra_counts(diag_streams(
                "S7.12", 0, overrides={f"A/structure/{name}": streams.replacement(f"A/structure/{name}", "r")}))
            if name == "extra-sources":
                self.assertNotEqual(other, base)
            else:
                self.assertEqual(other, base, name)

    def test_the_permutation_decides_which_source_has_which_count(self):
        for target in ((0, 1, 2, 3, 4, 5, 6, 7), (7, 6, 5, 4, 3, 2, 1, 0), (3, 0, 7, 5, 1, 6, 2, 4)):
            for J in spec2.J_VALUES:
                counts = self.extra_counts(diag_streams(
                    "S7.12", 0, overrides={"A/structure/extra-sources": tape_for_permutation(target)}), J)
                self.assertEqual([counts[target[i]] for i in range(8)], [(72 + J) // 8 + d for d in spec2.OFFSETS])

    @full_only
    def test_coverage_slots_are_uniform_over_sources_and_independent_of_the_stratum(self):
        by_source, by_stratum = [], []
        for seed in range(8192):
            streams = diag_streams("S7.12p", seed)
            R = spec2.draw_reliabilities(streams)
            slots = [spec2.OFFSETS.index(n - 16) for n in self.extra_counts(streams)]
            by_source.append(slots)
            row = [None] * 8
            for s in range(8):
                row[(R[s] - 580) // 50] = slots[s]
            by_stratum.append(row)
        _, p_source = stats.assignment_test(by_source)
        _, p_stratum = stats.assignment_test(by_stratum)
        self.assertGreater(p_source, 0.001)
        self.assertGreater(p_stratum, 0.001)


# ------------------------------------------------------------------------------------------------ section 8 fixtures
ENTITIES = entity_names(16)
VOCABULARY = build_vocabulary(ENTITIES, 2, 5)
RULES = adapter.rules_of(spec2.RULES)
TOPIC = {"t": ("e00", "e01"), "u": ("e02", "e03"), "v": ("e04", "e05"), "w": ("e06", "e07"),
         "p": ("e08", "e09"), "q": ("e10", "e11")}


def atom_of(predicate: int, topic: str) -> Atom:
    return Atom(f"r{predicate}", TOPIC[topic])


def fixture(rows, class_facts=()):
    """(reports, class units) from rows like ("a", "+0", "t") and class facts like ("c1", "t")."""
    reports = tuple(ReportRow(f"R{n:04d}", source, atom_of(int(code[1]), topic), POS if code[0] == "+" else NEG)
                    for n, (source, code, topic) in enumerate(rows))
    units = {}
    for pred, topic in class_facts:
        atom = Atom(pred, (TOPIC[topic][0],))
        units[atom] = MeaningUnit(atom, Membership(1.0), Membership(0.0), (), EpistemicStatus.OBSERVED)
    return reports, units


class S7_13_Fixtures(unittest.TestCase):
    def run_fixture(self, rows, class_facts, sources, rules=RULES):
        """(derived facts, conflicted atoms, implicated source-topic-codes, degrees, D claims)."""
        reports, units = fixture(rows, class_facts)
        facts = s12_facts(reports, units)
        closure = closure_of(facts, rules, VOCABULARY)
        records = [estimate_support(reports, units, rules, VOCABULARY, sources, method=m)[1] for m in ("cone", "brute")]
        self.assertEqual(records[0], records[1])
        implicated = {rows[int(i[1:])] for i in records[0]["implicated_row_ids"]}
        degrees = tuple(records[0]["sources"][s]["d_s"] for s in sources)
        groups = assign_groups(closure, units, reports)
        d = {claim for claim, group in groups.items() if group == "D"}
        return closure - facts, conflict_atoms(closure), implicated, degrees, d

    def test_8_1_recognition_fixture(self):
        rows = [("a", "+0", "t"), ("b", "+1", "t"), ("c", "+2", "u")]
        derived, conflicts, implicated, degrees, d = self.run_fixture(rows, [("c1", "t")], ("a", "b", "c"))
        self.assertEqual(derived, {(NEG, atom_of(1, "t"))})
        self.assertEqual(conflicts, {atom_of(1, "t")})
        self.assertEqual(implicated, set(rows[:2]))
        self.assertEqual(degrees, (Fraction(1, 3), Fraction(1, 3), Fraction(2, 3)))
        self.assertEqual(d, {(NEG, atom_of(1, "t"))})
        rows = [("a", "+0", "v"), ("b", "-1", "v"), ("c", "-0", "w"), ("a", "+1", "w")]
        derived, conflicts, implicated, _, d = self.run_fixture(rows, [("c0", "v"), ("c0", "w")], ("a", "b", "c"))
        self.assertEqual(derived, {(POS, atom_of(1, "v")), (NEG, atom_of(1, "w"))})
        self.assertEqual(conflicts, {atom_of(1, "v"), atom_of(1, "w")})
        self.assertEqual(implicated, set(rows))
        true = {atom_of(p, t) for p in (0, 1) for t in "vw"}
        self.assertEqual(d, derived)
        self.assertEqual(sorted((a in true) is (ch is POS) for ch, a in d), [False, True])

    def test_8_2_contribution_fixture(self):
        rows = [("a", "+0", "t"), ("b", "+1", "t"), ("c", "+2", "u"), ("d", "+2", "v")]
        derived, conflicts, implicated, degrees, _ = self.run_fixture(rows, [("c1", "t")], "abcd")
        self.assertEqual((derived, conflicts), ({(NEG, atom_of(1, "t"))}, {atom_of(1, "t")}))
        self.assertEqual(implicated, set(rows[:2]))
        self.assertEqual(degrees, (Fraction(1, 3), Fraction(1, 3), Fraction(2, 3), Fraction(2, 3)))
        rows = [("a", "+2", "p"), ("b", "-3", "p"), ("c", "-4", "p"), ("c", "+2", "q"), ("d", "-3", "q"),
                ("a", "-4", "q")]
        derived, conflicts, implicated, _, d = self.run_fixture(rows, [], "abcd")
        self.assertEqual(derived, {(POS, atom_of(4, "p")), (POS, atom_of(4, "q"))})
        self.assertEqual(conflicts, {atom_of(4, "p"), atom_of(4, "q")})
        self.assertEqual(implicated, set(rows))
        self.assertEqual(d, derived)
        true = {atom_of(2, "p"), atom_of(4, "p")}
        self.assertEqual(sorted((a in true) is (ch is POS) for ch, a in d), [False, True])

    def test_8_3_rule_contribution_fixture(self):
        rows = [("a", "+0", "t"), ("b", "+1", "t"), ("c", "+2", "u"), ("d", "-2", "u")]
        derived, conflicts, implicated, degrees, d = self.run_fixture(rows, [("c1", "t")], "abcd", rules=())
        self.assertEqual((derived, conflicts, d), (set(), {atom_of(2, "u")}, set()))
        self.assertEqual(implicated, set(rows[2:]))
        self.assertEqual(degrees, (Fraction(2, 3), Fraction(2, 3), Fraction(1, 3), Fraction(1, 3)))
        derived, conflicts, implicated, degrees, d = self.run_fixture(rows, [("c1", "t")], "abcd")
        self.assertEqual(derived, {(NEG, atom_of(1, "t"))})
        self.assertEqual(conflicts, {atom_of(1, "t"), atom_of(2, "u")})
        self.assertEqual(implicated, set(rows))
        self.assertEqual(degrees, (Fraction(1, 3),) * 4)
        self.assertEqual(d, derived)
        rows = [("a", "+0", "v"), ("c", "-1", "v"), ("d", "-0", "w"), ("b", "+1", "w")]
        derived, conflicts, implicated, _, d = self.run_fixture(rows, [("c0", "v"), ("c0", "w")], "abcd")
        self.assertEqual(derived, {(POS, atom_of(1, "v")), (NEG, atom_of(1, "w"))})
        self.assertEqual(conflicts, {atom_of(1, "v"), atom_of(1, "w")})
        self.assertEqual(implicated, set(rows))
        true = {atom_of(p, t) for p in (0, 1) for t in "vw"}
        self.assertEqual(sorted((a in true) is (ch is POS) for ch, a in d), [False, True])

    # -------------------------------------------------------------------------------- section 8.4
    S, A_SOURCE, TEST = 3, 5, "S7.13"

    def coverage_override(self, W: str, slot: int) -> dict:
        others = [s for s in range(8) if s != self.S]
        others.insert(slot, self.S)
        return {f"{W}/structure/extra-sources": tape_for_permutation(others)}

    def forced(self, W: str, structure_overrides: dict, flipped, wrong_of):
        """(structure world, world with the specified flips and report errors)."""
        overrides = dict(structure_overrides)
        natural = diag_world(self.TEST, 0, W, overrides=overrides)
        wrong_ids = wrong_of(natural.audit_data.structure)
        overrides.update(error_overrides(natural.audit_data.structure, W, wrong_ids=wrong_ids))
        overrides[f"{W}/features/flips"] = flip_tape(flipped)
        world = diag_world(self.TEST, 0, W, overrides=overrides)
        self.assertEqual(structure_bytes(world), structure_bytes(natural))
        self.assertEqual(world.audit_data.flips, tuple(int(b in flipped) for b in range(4)))
        self.assertEqual({i for i, ok in report_correct(world).items() if not ok}, set(wrong_ids))
        return world

    def class_reports_of_s(self, structure):
        return [r.id for r in structure if r.source == self.S and r.key != spec2.EXTRA and r.key[0] == "C"]

    def test_8_4_interventions_of_both_constructions_are_accepted(self):
        for slot, flipped in ((0, (0, 1, 2)), (7, ())):
            world = self.forced("A", self.coverage_override("A", slot), flipped, self.class_reports_of_s)
            counts = Counter(r.source for r in world.system_input.reports)
            self.assertEqual(counts[self.S], (min if slot == 0 else max)(counts.values()))
            self.assertEqual(len(self.class_reports_of_s(world.audit_data.structure)), 14 * 3)

        def b_pattern(structure):
            head = next(r.id for r in structure if r.key == ("C", 0, self.A_SOURCE, self.S, 1))
            premise = next(r.id for r in structure if r.key == ("C", 0, self.S, self.A_SOURCE, 0))
            return [head, premise]

        for b in range(3):
            keys = {r.key for r in diag_world(self.TEST, 0, "B").audit_data.structure}
            self.assertIn(("C", b, self.A_SOURCE, self.S, 1), keys)
            self.assertIn(("C", b, self.S, self.A_SOURCE, 0), keys)
        world = self.forced("B", {}, (), b_pattern)
        wrong = [r for r in world.system_input.reports if not report_correct(world)[r.id]]
        self.assertEqual({r.source for r in wrong}, {self.S})
        counts = eligibility.closure_counts(world)
        self.assertEqual((counts.d_correct, counts.d_wrong, counts.or_wrong), (1, 56 * 3 - 1, 2))
        self.assertTrue(counts.eligible)


class S7_14_EligibilityRegression(unittest.TestCase):
    """Arbitrary structural interventions with fixed canonical core errors and flips leave D and eligibility alone."""

    def test_structure_interventions_keep_d_counts_and_eligibility(self):
        streams_names = spec2.STRUCTURE_STREAMS
        for seed in range(size(2, 16)):
            base = diag_world("S7.14", seed, "B")
            expected = eligibility.closure_counts(base)
            self.assertEqual(eligibility.formula_counts(base), (expected.d_correct, expected.d_wrong))
            subsets = [(n,) for n in streams_names] + [streams_names]
            if size(0, 1):
                subsets += list(itertools.combinations(streams_names, 2))
            variants = []
            for names in subsets:
                streams = diag_streams("S7.14", seed)
                overrides = {f"B/structure/{n}": streams.replacement(f"B/structure/{n}", "r") for n in names}
                variants.append((names, diag_world("S7.14", seed, "B", overrides=overrides)))
            variants += [(f"J={J}", diag_world("S7.14", seed, "B", 3, J)) for J in (40, 72)]
            for name, world in variants:
                counts = eligibility.closure_counts(world)
                with self.subTest(seed=seed, variant=name):
                    self.assertNotEqual(structure_bytes(world), structure_bytes(base))
                    self.assertEqual((counts.d_correct, counts.d_wrong, counts.eligible),
                                     (expected.d_correct, expected.d_wrong, expected.eligible))
                    self.assertEqual(eligibility.formula_counts(world), (expected.d_correct, expected.d_wrong))


if __name__ == "__main__":
    unittest.main()
