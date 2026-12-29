"""`finding.values`: the references and arms of each version, C2, C4 and Delta_P against plain computations on pairs of
v09-code4/, what `Result.on` describes, the two ways, the refusals and that no value leaves by `repr` or an exception.

No assertion message gives a value of a learned degree of a generated pair."""

from __future__ import annotations

import ast
import itertools
import statistics
import unittest
from bisect import bisect_left, bisect_right
from collections import Counter
from fractions import Fraction
from unittest import mock

from finding_common import (NAMES, ROOT, SOURCE_PAIRS, F, as_spec3_pair, example_pair, generated, ineligible_pair,
                            result, slow)

from worldgen import adapter
from worldgen import serialize as ser

from evaluation import arms, forms, truth
from evaluation import pair as pairs

from facts import learn as facts_learn
from sharing import learn as sharing_learn

from finding import values

SEEDS = (0, 1, 2)


def mapping(vector) -> dict:
    return dict(zip(adapter.SOURCES, vector, strict=True))


def accuracies(world) -> dict:
    """Correct reports / all reports of B, counted here."""
    true = set(world.scoring_data.true_atoms)
    total, correct = Counter(), Counter()
    for r in world.system_input.reports:
        name = ser.source_str(r.source)
        total[name] += 1
        correct[name] += (r.atom in true) == (r.polarity == ser.POS)
    return {s: Fraction(correct[s], total[s]) for s in total}


def plain_g(degrees: dict, a: dict) -> Fraction:
    numbers = {s: float(d) for s, d in degrees.items()}
    found = [(a[s] - a[t]) * ((numbers[s] > numbers[t]) - (numbers[s] < numbers[t]))
             for s, t in itertools.combinations(sorted(numbers), 2)]
    return sum(found, Fraction(0)) / 28


def block_assignments(source_pairs):
    """{source: the source whose value it gets}: blocks permuted, members exchanged."""
    for order in itertools.permutations(range(4)):
        for bits in itertools.product((0, 1), repeat=4):
            yield {source_pairs[b][m]: source_pairs[order[b]][m ^ bits[b]] for b in range(4) for m in (0, 1)}


def plain_means(world, degrees: dict, source_pairs) -> dict:
    """{"OR", "D": mean AUC over the 384 assignments}: own scores (max over proofs of min) and own count of the AUC."""
    adapted = adapter.adapt(world.B.system_input)
    closed = forms.build(adapted)
    labels = truth.labels(world.B, adapted=adapted, closed=closed)
    numbers = {s: float(d) for s, d in degrees.items()}
    statements = [(key, proofs) for key, proofs in closed.statements.items() if key[0] in ("OR", "D")]
    totals, count = {"OR": Fraction(0), "D": Fraction(0)}, 0
    for gets in block_assignments(source_pairs):
        moved = {s: numbers[gets[s]] for s in numbers}
        sides = {(part, label): [] for part in totals for label in (True, False)}
        for key, proofs in statements:
            score = max(min([moved[s] for s in sources] + list(memberships)) for sources, memberships in proofs)
            sides[key[0], labels[key]].append(score)
        for part in totals:
            wrong = sorted(sides[part, False])
            wins = sum(bisect_left(wrong, x) + bisect_right(wrong, x) for x in sides[part, True])
            totals[part] += Fraction(wins, 2 * len(wrong) * len(sides[part, True]))
        count += 1
    assert count == 384
    return {part: total / 384 for part, total in totals.items()}


def names_of(pair) -> tuple:
    return tuple(tuple(adapter.SOURCES[k] for k in members) for members in pair.shared.pairs)


class ArmsOfAPair(unittest.TestCase):
    def test_references_of_each_version(self):
        for seed in SEEDS:
            pair, got = generated(seed), result(seed)
            self.assertEqual(dict(got.on.arms["rho"].degrees), mapping(pair.reference_on))
            self.assertEqual(dict(got.off.arms["rho"].degrees), mapping(pair.reference_off))
            personal = mapping(F(r, 1000) for r in pair.on.reliabilities)
            for version in (got.on, got.off):
                self.assertEqual(dict(version.arms["own"].degrees), personal)
            self.assertNotEqual(dict(got.on.arms["rho"].degrees), personal)

    def test_all_fourteen_arms_in_their_order(self):
        got = result(SEEDS[0])
        for version in (got.on, got.off):
            self.assertEqual(tuple(version.arms), values.ARMS)
        self.assertEqual(values.ARMS, ("s16f", "rho", "s14rf", "s14f", "s13", "s14", "s14r", "s15c", "s15", "s16",
                                       "s17", "own", "count", "equal"))

    def test_every_arm_has_the_degrees_of_its_estimator(self):
        pair, got = generated(SEEDS[0]), result(SEEDS[0])
        for version, world in ((got.on, pair.on), (got.off, pair.off)):
            for name, learned in (("s16f", facts_learn), ("s14f", facts_learn), ("s14rf", facts_learn),
                                  ("s15", sharing_learn), ("s16", sharing_learn)):
                expected = learned.learn(world.A.system_input, name, "fast").degrees
                self.assertTrue(dict(version.arms[name].degrees) == dict(expected), name)
            n = Counter(ser.source_str(r.source) for r in world.A.system_input.reports)
            self.assertEqual(dict(version.arms["count"].degrees), {s: F(n[s], n[s] + 1) for s in NAMES})
            common = statistics.median(float(d) for d in version.arms["s16f"].degrees.values())
            self.assertTrue(all(d == common for d in version.arms["equal"].degrees.values()), "equal")

    def test_equal_is_the_median_of_s16f(self):
        got = values.evaluate(as_spec3_pair(example_pair()), ways="fast", direct_mean=False).on
        numbers = sorted(float(d) for d in got.arms["s16f"].degrees.values())
        self.assertEqual(set(got.arms["equal"].degrees.values()), {(numbers[3] + numbers[4]) / 2})
        self.assertEqual((got.arms["equal"].G, got.arms["equal"].delta["Delta"]), (0, 0))

    def test_c2_and_c4_use_rho_and_one_half(self):
        for seed in SEEDS:
            pair, got = generated(seed), result(seed)
            for version, world in ((got.on, pair.on), (got.off, pair.off)):
                system, reference = version.arms["s16f"], version.arms["rho"]
                self.assertTrue(version.C2 == system.G - reference.G / 2, "C2")
                self.assertTrue(version.C4 == system.delta["Delta"] - reference.delta["Delta"] / 2, "C4")
                self.assertTrue(version.C4_P == version.delta_p["s16f"]["Delta"] - version.delta_p["rho"]["Delta"] / 2,
                                "C4_P")
                a = accuracies(world.B)
                self.assertEqual(dict(version.accuracies), a)
                for name, arm in version.arms.items():
                    self.assertTrue(arm.G == plain_g(arm.degrees, a), name)

    def test_raw_g(self):
        pair, got = generated(SEEDS[1]), result(SEEDS[1])
        for name in ("s16f", "rho"):
            self.assertTrue(values.raw_g(pair.on, got.on.arms[name].degrees) == got.on.arms[name].G, name)
        world = ineligible_pair()
        degrees = {s: F(k + 1, 10) for k, s in enumerate(NAMES)}
        self.assertEqual(values.raw_g(world, degrees), plain_g(degrees, accuracies(world.B)))
        self.assertEqual(values.raw_g(world, arms.synthetic(degrees)), values.raw_g(world, degrees))


class DeltaOverThePairs(unittest.TestCase):
    def test_against_a_plain_computation(self):
        for seed in SEEDS:
            pair, got = generated(seed), result(seed)
            for name in ("s16f", "rho"):
                means = plain_means(pair.on, got.on.arms[name].degrees, names_of(pair))
                of, arm = got.on.delta_p[name], got.on.arms[name]
                self.assertTrue((of["mean_or"], of["mean_d"]) == (means["OR"], means["D"]), f"means, {name}")
                self.assertTrue(of["mean_m"] == (means["OR"] + means["D"]) / 2, name)
                self.assertTrue(of["Delta"] == arm.M - (means["OR"] + means["D"]) / 2, f"Delta_P, {name}")
                self.assertTrue((of["delta_or"], of["delta_d"]) == (arm.delta["auc_or"] - means["OR"],
                                                                   arm.delta["auc_d"] - means["D"]), name)

    def version(self, degrees: dict, ways: str = "both", world=None, source_pairs=SOURCE_PAIRS):
        return values.evaluate_version(world or example_pair(), {"s16f": degrees, "rho": degrees}, ways=ways,
                                       direct_mean=ways == "both", source_pairs=source_pairs)

    def test_equal_degrees_give_zero(self):
        for common in (F(1, 3), 0.9):
            got = self.version({s: common for s in NAMES})
            arm, of = got.arms["s16f"], got.delta_p["s16f"]
            self.assertEqual((arm.G, arm.delta["Delta"], of["Delta"], of["delta_or"], of["delta_d"], got.C4_P),
                             (0, 0, 0, 0, 0, 0))

    def test_exchanging_members_or_blocks_leaves_the_mean(self):
        pair = generated(SEEDS[0])
        degrees = {s: F(k + 30, 40) - F(k * k, 1000) for k, s in enumerate(NAMES)}
        four = names_of(pair)

        def means(vector):
            of = self.version(vector, "fast", pair.on, four).delta_p["s16f"]
            return of["mean_or"], of["mean_d"]

        (a, b), (c, d) = four[0], four[1]
        base = means(degrees)
        ordered = sorted(NAMES, key=degrees.get)
        low, high = ordered[0], next(x for x in reversed(ordered) if not any({ordered[0], x} == set(m) for m in four))
        self.assertEqual(means({**degrees, a: degrees[b], b: degrees[a]}), base)
        self.assertEqual(means({**degrees, a: degrees[c], b: degrees[d], c: degrees[a], d: degrees[b]}), base)
        self.assertNotEqual(means({**degrees, low: degrees[high], high: degrees[low]}), base, "across two pairs")

    def test_the_two_ways_are_compared(self):
        degrees = {s: F(k + 1, 10) for k, s in enumerate(NAMES)}
        other = {"OR": F(1, 2), "D": F(1, 2)}
        with mock.patch.object(values, "_means_one_by_one", return_value=other) as second_way:
            with self.assertRaisesRegex(values.WaysDiffer, "^the permutation mean over the pairs$"):
                self.version(degrees, "both")
            self.version(degrees, "fast")
        self.assertEqual(second_way.call_count, 1)

    def test_the_two_ways_take_the_same_384(self):
        names = tuple(sorted(NAMES))
        at_once = {tuple(int(k) for k in row) for row in values._block_assignments(names, SOURCE_PAIRS)}
        by_property = set(values._keeping_assignments(names, SOURCE_PAIRS))
        plain = {tuple(names.index(gets[s]) for s in names) for gets in block_assignments(SOURCE_PAIRS)}
        self.assertEqual((len(at_once), at_once == plain, by_property == plain), (384, True, True))

    def test_without_source_pairs_there_is_no_delta_p(self):
        got = values.evaluate_version(example_pair(), {"s16f": {s: F(1, 2) for s in NAMES},
                                                       "rho": {s: F(1, 3) for s in NAMES}},
                                      ways="fast", direct_mean=False)
        self.assertEqual((got.delta_p, got.C4_P), (None, None))

    def test_further_arms_and_any_names(self):
        degrees = {s: F(k + 1, 10) for k, s in enumerate(NAMES)}
        got = values.evaluate_version(example_pair(), {"anything": degrees, "rho": degrees, "s16f": degrees},
                                      ways="fast", direct_mean=False)
        self.assertEqual(tuple(got.arms), ("s16f", "rho", "anything"))


class Description(unittest.TestCase):
    """What `Result.on` carries in addition."""

    def test_source_pairs_counts_copier_and_share(self):
        for seed in SEEDS:
            pair, got = generated(seed), result(seed)
            signs = {}
            for r in pair.on.A.system_input.reports:
                signs.setdefault(r.atom, {})[ser.source_str(r.source)] = r.polarity
            counted = {}
            for of in signs.values():
                for s, t in itertools.combinations(sorted(of), 2):
                    if len(of) == 2:
                        m, h = counted.get((s, t), (0, 0))
                        counted[s, t] = (m + 1, h + (of[s] == of[t]))
            found = {p.sources: p for p in got.on.source_pairs}
            number = {tuple(sorted(members)): b for b, members in enumerate(names_of(pair))}
            self.assertEqual(set(found), set(number))
            for sources, p in found.items():
                b = number[sources]
                share = Fraction(pair.habits.K[b], pair.habits.L) if b in pair.habits.active else None
                self.assertEqual((p.copier, p.c), (b in pair.habits.active, share))
                self.assertEqual((p.m, p.h), counted[sources])
                self.assertEqual(p.m, 40)
            self.assertEqual(got.on.copy_sum, sum(Fraction(pair.habits.K[b], pair.habits.L)
                                                  for b in pair.habits.active))
            self.assertEqual(sum(p.copier for p in got.on.source_pairs), 2)

    def test_copy_sum_and_share_of_a_hand_made_pair(self):
        pair = as_spec3_pair(example_pair(), active=(0, 2), shares=(1 << 62, 1 << 61))
        got = values.evaluate(pair, ways="fast", direct_mean=False).on
        self.assertEqual(got.copy_sum, F((1 << 62) + (1 << 61), (1 << 64) - 1))
        self.assertEqual([(p.copier, p.c) for p in got.source_pairs],
                         [(True, F(1 << 62, (1 << 64) - 1)), (False, None)])

    def test_below_low_counts_the_degrees_of_s16f(self):
        pair = example_pair()
        weak = [v for v in forms.class_memberships(adapter.adapt(pair.B.system_input)).values() if forms.is_weak(v)]
        self.assertTrue(weak, "the hand-made B has a low class membership")
        low = min(weak) / 2
        degrees = {s: (low if k < 3 else 0.9) for k, s in enumerate(NAMES)}
        self.assertEqual(values._below_low(pair.B, degrees), 3)
        self.assertGreater(len(set(weak)), 1)
        self.assertEqual(values._below_low(pair.B, {s: min(weak) for s in NAMES}), 8, "below at least one, not all")
        self.assertEqual(values._below_low(pair.B, {s: max(weak) for s in NAMES}), 0)
        for seed in SEEDS:
            world, got = generated(seed).on, result(seed)
            low_of = [v for v in forms.class_memberships(adapter.adapt(world.B.system_input)).values()
                      if forms.is_weak(v)]
            self.assertEqual(got.on.below_low, sum(any(float(d) < v for v in low_of)
                                                   for d in got.on.arms["s16f"].degrees.values()))

    def test_steps_and_limits_of_the_learners(self):
        pair, got = generated(SEEDS[0]), result(SEEDS[0])
        for name in ("s16f", "s14rf"):
            learned = facts_learn.learn(pair.on.A.system_input, name, "fast")
            self.assertEqual((got.on.steps[name], got.on.at_limit[name]), (learned.steps, learned.at_limit))
        self.assertEqual(set(got.on.steps), set(values.LEARNED))

    def test_order_and_ties_of_the_second_way(self):
        recorded = {s: F(k + 1, 10) for k, s in enumerate(NAMES)}
        for changed, differs in (({}, False), ({"s0": F(1, 100)}, False), ({"s0": F(1, 5)}, True),
                                 ({"s0": F(3, 10), "s2": F(1, 10)}, True), ({"s7": F(7, 10)}, True)):
            second = mock.Mock(degrees={**recorded, **changed})
            with mock.patch.object(values.facts_learn, "learn", return_value=second) as learn:
                self.assertIs(values._second_differs(None, recorded), differs, changed)
            self.assertEqual(learn.call_args.args[1:], ("s16f", "fast"))

    def test_the_flag_stands_in_the_result_with_both_ways_only(self):
        with mock.patch.object(values, "_second_differs", return_value=True) as flag:
            both = values.evaluate(as_spec3_pair(example_pair()), ways="both", direct_mean=False)
            fast = values.evaluate(as_spec3_pair(example_pair()), ways="fast", direct_mean=False)
        self.assertEqual((both.on.second_differs, fast.on.second_differs, flag.call_count), (True, None, 2))


class Ways(unittest.TestCase):
    def test_both_reaches_every_part(self):
        for ways, direct in (("both", True), ("fast", False)):
            with mock.patch.object(values.facts_learn, "learn", wraps=facts_learn.learn) as of_facts, \
                    mock.patch.object(values.sharing_learn, "learn", wraps=sharing_learn.learn) as of_sharing, \
                    mock.patch.object(values, "counting_learn", wraps=values.counting_learn) as of_counting, \
                    mock.patch.object(pairs, "evaluate_given_many", wraps=pairs.evaluate_given_many) as frozen:
                values.evaluate(as_spec3_pair(example_pair()), ways=ways, direct_mean=direct)
            for found, count in ((of_facts, 3), (of_sharing, 5), (of_counting, 2)):
                asked = [c.args[2] for c in found.call_args_list if not (found is of_facts and ways == "both"
                                                                         and c.args[2] == "fast")]
                self.assertEqual(asked, [ways] * (2 * count))
            self.assertEqual([(c.kwargs["ways"], c.kwargs["direct_mean"]) for c in frozen.call_args_list],
                             [(ways, direct)] * 2)

    def test_degrees_are_learned_before_scoring_data_is_read(self):
        order = []

        def noted(name, function):
            def call(*args, **kwargs):
                order.append(name)
                return function(*args, **kwargs)
            return call

        with mock.patch.object(values, "_learn", noted("learn", values._learn)), \
                mock.patch.object(pairs, "evaluate_given_many", noted("evaluate", pairs.evaluate_given_many)), \
                mock.patch.object(truth, "accuracies", noted("accuracies", truth.accuracies)):
            values.evaluate(as_spec3_pair(example_pair()), ways="fast", direct_mean=False)
        self.assertEqual(order[:2], ["learn", "learn"])
        self.assertNotIn("learn", order[2:])

    @slow
    def test_both_ways_agree_on_generated_pairs(self):
        for seed in SEEDS:
            both, fast = result(seed, "both", True), result(seed)
            for name in ("on", "off"):
                one, other = getattr(both, name), getattr(fast, name)
                self.assertTrue((one.C2, one.C4, one.C4_P) == (other.C2, other.C4, other.C4_P), name)
                self.assertIs(one.second_differs, False)


class Refused(unittest.TestCase):
    DEGREES = {s: F(k + 1, 10) for k, s in enumerate(NAMES)}

    def test_arguments(self):
        world, vectors = example_pair(), {"s16f": self.DEGREES, "rho": self.DEGREES}
        for bad in ({"s16f": self.DEGREES}, {"rho": self.DEGREES}, {**vectors, "": self.DEGREES}):
            with self.assertRaises(ValueError):
                values.evaluate_version(world, bad, ways="fast", direct_mean=False)
        with self.assertRaises(ValueError):
            values.evaluate_version(world, vectors, ways="first", direct_mean=False)
        with self.assertRaises(ValueError):
            values.evaluate(as_spec3_pair(world), ways="first", direct_mean=False)
        for bad in (SOURCE_PAIRS[:3], SOURCE_PAIRS[:3] + (("s0", "s1"),), (("s0", "s1", "s2"),) + SOURCE_PAIRS[1:]):
            with self.assertRaisesRegex(ValueError, "four pairs"):
                values.evaluate_version(world, vectors, ways="fast", direct_mean=False, source_pairs=bad)

    def test_ineligible(self):
        got = values.evaluate(as_spec3_pair(ineligible_pair()), ways="fast", direct_mean=False)
        self.assertFalse(got.eligible)
        for version in (got.on, got.off):
            self.assertEqual((version.eligible, version.arms, version.accuracies, version.C2, version.C4,
                              version.C4_P, version.delta_p, version.steps, version.source_pairs, version.below_low),
                             (False,) + (None,) * 9)
            self.assertEqual(sum(version.counts["D"]), 0)

    def test_versions_that_differ_in_eligibility(self):
        pair = as_spec3_pair(example_pair(), ineligible_pair())
        with self.assertRaisesRegex(values.EvaluationFailed, "^the two versions of the pair differ in eligibility$"):
            values.evaluate(pair, ways="fast", direct_mean=False)

    def test_versions_that_differ_in_the_sources_of_their_accuracies(self):
        found = iter(({s: F(1, 2) for s in NAMES}, {s: F(1, 2) for s in NAMES[:7]}))
        real = values.evaluate_version

        def version(*args, **kwargs):
            out = real(*args, **kwargs)
            object.__setattr__(out, "accuracies", next(found))
            return out

        with mock.patch.object(values, "evaluate_version", version):
            with self.assertRaisesRegex(values.EvaluationFailed, "sources of their accuracies"):
                values.evaluate(as_spec3_pair(example_pair()), ways="fast", direct_mean=False)

    def test_no_repr_shows_a_value(self):
        got = values.evaluate(as_spec3_pair(example_pair()), ways="fast", direct_mean=False)
        version = got.on
        self.assertEqual((repr(got), repr(version), repr(version.arms["s16f"]), repr(version.source_pairs[0])),
                         ("Result(eligible=True)", "Version(eligible=True)", "Arm()", "SourcePair()"))
        self.assertNotRegex(repr(version.arms) + str(got), r"Fraction|\d\.\d")

    def test_no_exception_shows_a_value(self):
        secret = "0.918273645"
        for target, name in ((values.facts_learn, "learn"), (pairs, "evaluate_given_many"), (values, "_delta_p"),
                             (values, "_below_low")):
            with mock.patch.object(target, name, side_effect=ValueError(secret)):
                with self.assertRaises(values.EvaluationFailed) as caught:
                    values.evaluate(as_spec3_pair(example_pair()), ways="fast", direct_mean=False)
            error = caught.exception
            self.assertNotIn(secret, str(error) + repr(error))
            self.assertIn("ValueError", str(error))
            self.assertIsNone(error.__context__)
            self.assertIsNone(error.__cause__)
        with mock.patch.object(values, "truth") as broken:
            broken.accuracies.side_effect = ZeroDivisionError(secret)
            with self.assertRaises(values.EvaluationFailed) as caught:
                values.raw_g(example_pair(), self.DEGREES)
        self.assertNotIn(secret, str(caught.exception))
        with self.assertRaises(values.EvaluationFailed) as caught:
            values.evaluate_version(example_pair(), {"s16f": {s: F(7, 3) for s in NAMES}, "rho": self.DEGREES},
                                    ways="fast", direct_mean=False)
        self.assertNotIn("7", str(caught.exception))

    def test_stop_reasons_pass(self):
        for kind in (values.WaysDiffer, values.UnusableFit):
            with mock.patch.object(values.facts_learn, "learn", side_effect=kind("the name of a quantity")):
                with self.assertRaisesRegex(kind, "^the name of a quantity$"):
                    values.evaluate(as_spec3_pair(example_pair()), ways="fast", direct_mean=False)


class Imports(unittest.TestCase):
    def test_nothing_of_the_development_runs(self):
        for path in sorted((ROOT / "finding").glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    names = [a.name for a in node.names] + [getattr(node, "module", None) or ""]
                    for name in names:
                        self.assertNotIn(name.split(".")[0], ("explore", "choice"), path.name)


if __name__ == "__main__":
    unittest.main()
