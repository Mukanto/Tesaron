"""The hand-made pair against the values of `ORNEK_AB_v09.json`, which were computed without this code, the weights
fixture of PREREG_v0.9 section 6 and the identity "S-14F is S-14 where every class fact stands in one check"."""

from __future__ import annotations

import unittest
from fractions import Fraction
from functools import lru_cache

import numpy as np

from finding_common import NAMES, SOURCE_PAIRS, WANTED, F, as_spec3_pair, example_pair

from facts_common import fact_world
from sharing_common import common_atoms, fixture

from counting import checks, weighted

from facts import first, second
from sharing import first as sharing_first
from sharing import second as sharing_second

from finding import values

from evaluation import as_adapted, forms

WAYS = ("both", "fast")
KINDS = {"same": "pair", "class": "with_class_fact", "three": "three_reports"}
VECTORS = ("s16f", "s14rf", "s14f", "rho")


@lru_cache(maxsize=None)
def result(ways: str):
    return values.evaluate(as_spec3_pair(example_pair()), ways=ways, direct_mean=ways == "both")


def wanted(name: str) -> dict:
    return {key: F(value) for key, value in WANTED[name].items() if key != "degrees"}


def found(arm, delta_p) -> dict:
    d = arm.delta
    return {"G": arm.G, "AUC_OR": d["auc_or"], "AUC_D": d["auc_d"], "mean_AUC_OR": d["mean_or"],
            "mean_AUC_D": d["mean_d"], "Delta": d["Delta"], "Delta_P": delta_p["Delta"]}


class HandMade(unittest.TestCase):
    def test_no_value_hangs_on_the_last_digit_of_the_class_fit(self):
        """The AUCs and their means of the file are compared exactly on every processor: the class memberships of the
        pair are far from each other and from every degree of the file, so their last digits decide no comparison."""
        degrees = [float(F(d)) for name in VECTORS for d in WANTED[name]["degrees"]]
        for world in (example_pair().A, example_pair().B):
            memberships = sorted(forms.class_memberships(as_adapted(world.system_input)).values())
            self.assertGreaterEqual(len(memberships), 2)
            self.assertGreater(min(b - a for a, b in zip(memberships, memberships[1:])), 1e-6)
            self.assertGreater(min(abs(m - d) for m in memberships for d in degrees), 1e-6)

    def test_the_checks(self):
        world = as_adapted(example_pair().A.system_input)
        for listed in (checks.by_truth_table(world), checks.by_scan(world)):
            for name, kind in KINDS.items():
                of = [c for c in listed if c.kind == kind]
                self.assertEqual([len(of), sum(c.holds for c in of)], WANTED["checks"][name], name)

    def test_weights_and_counts_of_the_source_pairs(self):
        for ways in WAYS:
            pairs = result(ways).on.source_pairs
            self.assertEqual({",".join(p.sources): p.weight for p in pairs},
                             {key: F(value) for key, value in WANTED["weights"].items()}, ways)
            self.assertEqual({p.sources: (p.m, p.h) for p in pairs}, {("s0", "s1"): (9, 8), ("s2", "s3"): (3, 2)})

    def test_steps_and_degrees(self):
        for ways in WAYS:
            version = result(ways).on
            for name, steps in WANTED["steps"].items():
                self.assertEqual((version.steps[name], version.at_limit[name]), (steps, False), (ways, name))
            for name in VECTORS:
                degrees = [version.arms[name].degrees[s] for s in NAMES]
                for got, expected in zip(degrees, WANTED[name]["degrees"], strict=True):
                    self.assertLessEqual(abs(Fraction(got) - F(expected)), F(1, 10 ** 8), (ways, name))
                self.assertEqual(degrees, [F(d) for d in WANTED[name]["degrees"]], (ways, name))

    def check_versions(self, ways: str, version, names) -> None:
        for name, arm in names.items():
            expected = wanted(name)
            self.assertEqual(found(version.arms[arm], version.delta_p[arm]), expected, (ways, name))
            of = version.delta_p[arm]
            self.assertEqual((of["delta_or"], of["delta_d"], of["mean_m"], of["Delta"]),
                             (version.arms[arm].delta["auc_or"] - of["mean_or"],
                              version.arms[arm].delta["auc_d"] - of["mean_d"], (of["mean_or"] + of["mean_d"]) / 2,
                              (of["delta_or"] + of["delta_d"]) / 2))

    def test_g_aucs_means_delta_and_delta_p(self):
        for ways in WAYS:
            for version in (result(ways).on, result(ways).off):
                self.assertTrue(version.eligible)
                self.check_versions(ways, version, {"s16f": "s16f", "rho": "rho"})

    def test_the_two_parts_of_s16f_in_its_place(self):
        for ways in WAYS:
            arms = result(ways).on.arms
            for name in ("s14rf", "s14f"):
                version = values.evaluate_version(
                    example_pair(), {"s16f": arms[name].degrees, "rho": arms["rho"].degrees}, ways=ways,
                    direct_mean=False, source_pairs=SOURCE_PAIRS)
                self.check_versions(ways, version, {name: "s16f"})

    def test_c2_c4_and_c4_p(self):
        for ways in WAYS:
            version = result(ways).on
            for name, got in (("C2", version.C2), ("C4", version.C4), ("C4_P", version.C4_P)):
                self.assertEqual(got, F(WANTED[name]), (ways, name))
                self.assertIsInstance(got, Fraction)

    def test_evaluate_version_of_the_hand_made_world(self):
        """The same without `evaluate`: the degrees of the file handed in."""
        vectors = {name: {s: F(d) for s, d in zip(NAMES, WANTED[name]["degrees"], strict=True)} for name in VECTORS}
        for ways in WAYS:
            version = values.evaluate_version(example_pair(), vectors, ways=ways, direct_mean=ways == "both",
                                              source_pairs=SOURCE_PAIRS)
            self.assertEqual(list(version.arms)[:2], ["s16f", "rho"])
            self.assertEqual((version.C2, version.C4, version.C4_P), tuple(F(WANTED[k]) for k in ("C2", "C4", "C4_P")))
            self.check_versions(ways, version, {name: name for name in ("s16f", "rho")})
            self.assertIsNone(version.steps)


class WeightsFixture(unittest.TestCase):
    """PREREG section 6: the two holding checks of ESTIMATOR_S16F section 3, six agreements and one disagreement of s0
    and s1 on seven other atoms, the anchors 3/4 and 1/2 handed in, all parameters started at 3/4."""

    EXPECTED = (("s0", F(207, 280)), ("s1", F(177, 245)), ("s2", F(13, 21)), (checks.CLASS_FACTS, F(53, 84)))
    ANCHOR = {"s0": F(3, 4), "s1": F(1, 2)}

    def world(self):
        rows = [("s0", "+0", 0), ("s1", "-1", 0), ("s0", "+0", 1), ("s2", "-1", 1)]  # `spec_example(True)`
        return fixture(rows + common_atoms("s0", "s1", 7, 6, start=50, pred=2), [("c1", 0)])

    def near(self, got, expected, what):
        self.assertLess(abs(Fraction(got) - expected), F(1, 10 ** 14), what)

    def test_the_world(self):
        found_ = checks.by_truth_table(self.world())
        self.assertEqual(sorted((c.kind, c.holds) for c in found_),
                         sorted([("with_class_fact", True)] * 2 + [("pair", True)] * 6 + [("pair", False)]))

    def test_first_way(self):
        world = self.world()
        found_ = checks.by_truth_table(world)
        of_pairs = sharing_first.agreements(found_)
        self.assertEqual(of_pairs[("s0", "s1")], (7, 6))
        v = sharing_first.weight_s16(sharing_first.expected_agreement(self.ANCHOR["s0"], self.ANCHOR["s1"]), 7, 6)
        self.assertEqual(v, F(1, 2))
        others = [c for c in found_ if c.kind == "pair"]
        weights = [float(v) if c.holds else 1.0 for c in others]
        start = {name: 0.75 for name, _ in self.EXPECTED}
        new, _ = first.fact_step(others, weights, first.facts_of(found_, world), start)
        for name, expected in self.EXPECTED:
            self.near(new[name], expected, name)

    def test_second_way(self):
        world = self.world()
        found_ = checks.by_scan(world)
        a = self.ANCHOR["s0"] * self.ANCHOR["s1"] + (1 - self.ANCHOR["s0"]) * (1 - self.ANCHOR["s1"])
        self.assertEqual(sharing_second.agreements(world)[("s0", "s1")], (7, 6))
        v = sharing_second.weight_s16(a, 7, 6)
        self.assertEqual(v, F(1, 2))
        others = [c for c in found_ if len(c.members) == 2]
        weights = np.array([float(v) if c.holds else 1.0 for c in others])
        names = tuple(name for name, _ in self.EXPECTED)
        new, _ = second.System(others, second.facts_of(found_, world), names).step(np.full(len(names), 0.75), weights)
        for i, (name, expected) in enumerate(self.EXPECTED):
            self.near(float(new[i]), expected, name)


class OneCheckPerFact(unittest.TestCase):
    """S-14F is S-14 (unrounded, 1e-12) on hand-made inputs in which every class fact stands in one check."""

    @staticmethod
    def s14_q(world, way) -> dict:
        names = (*world.sources, checks.CLASS_FACTS)
        if way is first:
            found_ = checks.by_truth_table(world)
            return sharing_first.iterate(names, lambda q: weighted.formula_step(found_, q))[0]
        arrays = weighted.arrays(checks.by_scan(world), names)
        q = sharing_second._iterate(len(names), lambda of: weighted.pattern_step(arrays, of))[0]
        return dict(zip(names, map(float, q)))

    def test_both_ways(self):
        for seed in (11, 12):
            world = fact_world(seed, single=True)
            for way in (first, second):
                got = way.run(world, "s14f")
                self.assertEqual({f.checks for f in got.facts}, {1})
                for name, value in self.s14_q(world, way).items():
                    self.assertAlmostEqual(got.q[name], value, delta=1e-12, msg=f"world {seed} {name}")


if __name__ == "__main__":
    unittest.main()
