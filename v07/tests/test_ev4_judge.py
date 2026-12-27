"""Task test 1: the completeness check and the judgement, on records written by hand. No world is generated."""

from __future__ import annotations

import copy
import unittest
from fractions import Fraction as F

from evaluation import gate
from tests import test_ev4_common as common

from audit.v06.ttest import wilson_ucb  # noqa: E402  (path set up by the adapter)

# written out here, not read from the module: (pool, condition, decision) of every line that counts false passes
COUNTED = (("n1", "N1", "C2"), ("n1", "N1", "C4"), ("n1", "N1", "K"), ("n1", "N1", "main_or_K"),
           ("normal", "N2", "G"), ("normal", "N2", "Delta"), ("normal", "N3", "G"), ("normal", "N3", "Delta"),
           ("n5", "N5", "K"), ("normal", "N7", "C2"), ("normal", "N7", "C4"), ("normal", "N7", "main"))
ZERO = tuple((pool, c, what) for pool, c in (("n1", "N1"), ("normal", "N2"), ("normal", "N3"), ("n5", "N5"),
                                               ("normal", "N7")) for what in common.ZERO_MEAN[c])
IDENTITIES = (("n5", "N5"), ("normal", "T"), ("normal", "N6"), ("b1", "B1"))
REQUIRED = (("normal", "T", "C2", True), ("normal", "T", "C4", True), ("normal", "N6", "C2", False),
            ("normal", "N6", "C4", False), ("normal", "N6", "C4_mean_negative", True), ("b1", "B1", "C2", True),
            ("b1", "B1", "C4", True), ("p1", "P1", "G", True), ("p1", "P1", "K", True))
LINES = len(COUNTED) + len(ZERO) + len(IDENTITIES) + len(REQUIRED) + 5  # one slow-way line per pool


def failing(judged: dict) -> list:
    return [(line["condition"], line["kind"], line["what"]) for line in judged["lines"] if not line["ok"]]


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = common.passing_set()

    def changed(self, pool: str, numbers, edit) -> list:
        """The passing set with `edit` applied to copies of the records of these experiments."""
        numbers = set(numbers)
        out = []
        for r in self.records:
            if r["pool"] == pool and r["experiment"] in numbers:
                r = copy.deepcopy(r)
                edit(r)
            out.append(r)
        return out


class CompleteSet(Base):
    def test_the_passing_set_passes_with_every_line(self):
        gate.check_set(self.records)
        judged = gate.judge(self.records)
        self.assertEqual((failing(judged), judged["passed"], len(judged["lines"])), ([], True, LINES))

    def test_a_pool_left_out_does_not_pass(self):
        for pool in common.ALL_POOLS:
            with self.subTest(pool=pool):
                rest = [r for r in self.records if r["pool"] != pool]
                self.assertFalse(gate.judge(rest)["passed"])

    def refused(self, records, word):
        with self.assertRaisesRegex(gate.IncompleteSet, word):
            gate.check_set(records)

    def test_a_missing_experiment(self):
        for pool, number in (("normal", 137), ("n1", 0), ("p1", 0)):
            with self.subTest(pool=pool):
                self.refused([r for r in self.records if (r["pool"], r["experiment"]) != (pool, number)], "missing")

    def test_a_doubled_experiment(self):
        self.refused(self.records + [common.record("n5", 3)], "doubled experiment: n5 3")

    def test_a_foreign_experiment(self):
        self.refused(self.records + [common.record("n1", 500)], "foreign experiment: n1 500")
        self.refused(self.records + [common.record("b1", 1)], "foreign experiment: b1 1")
        self.refused(self.records + [{**common.record("p1", 0), "pool": "p2"}], "foreign experiment: p2 0")
        other = self.changed("n1", [4], lambda r: r.update(seeds=[5000, 5999]))
        self.refused(other, "does not hold the pairs of its number")
        other = self.changed("n5", [4], lambda r: r.update(eligible=999))
        self.refused(other, "does not hold the pairs of its number")
        other = self.changed("normal", [4], lambda r: r["conditions"].pop("N3"))
        self.refused(other, "does not hold the conditions of its pool")

    def test_mixed_runs(self):
        edits = {"code_sha256": lambda r: r["code_sha256"].update({"evaluation/gate.py": "0" * 64}),
                 "setting": lambda r: r["setting"].update(J=56),
                 "versions": lambda r: r["versions"].update(numpy="0"),
                 "N": lambda r: r.update(N=999, seeds=[7 * 999, 7 * 999 + 998], eligible=999)}
        for key, edit in edits.items():
            with self.subTest(key=key):
                self.refused(self.changed("n1", [7], edit), f"another {key} than the first record")

    def test_no_record_and_a_malformed_record(self):
        self.refused([], "no record")
        self.refused(self.changed("n1", [7], lambda r: r.pop("seeds")), "malformed")


class FalsePasses(Base):
    def with_passes(self, pool, condition, what, count):
        def edit(r):
            r["conditions"][condition]["passes"][what] = True

        return gate.judge(self.changed(pool, range(500 - count, 500), edit))

    def test_38_pass_and_39_fail_on_every_line(self):
        for pool, condition, what in COUNTED:
            with self.subTest(condition=condition, what=what):
                judged = self.with_passes(pool, condition, what, 38)
                line, = [l for l in judged["lines"] if (l["condition"], l["kind"], l["what"])
                         == (condition, "false_passes", what)]
                self.assertEqual((judged["passed"], line["passes"], line["experiments"], line["ok"]),
                                 (True, 38, 500, True))
                judged = self.with_passes(pool, condition, what, 39)
                self.assertEqual((judged["passed"], failing(judged)), (False, [(condition, "false_passes", what)]))

    def test_the_limit_is_the_wilson_bound_of_one_tenth(self):
        self.assertLessEqual(wilson_ucb(38, 500), 0.10)
        self.assertGreater(wilson_ucb(39, 500), 0.10)

    def test_a_decision_without_a_verdict_fails_the_line(self):
        def edit(r):
            r["conditions"]["N1"]["passes"]["K"] = None

        judged = gate.judge(self.changed("n1", [9], edit))
        self.assertEqual(failing(judged), [("N1", "false_passes", "K")])


class Identities(Base):
    def test_one_broken_record_fails_its_line_only(self):
        for pool, condition in IDENTITIES:
            with self.subTest(condition=condition):
                number = 0 if pool == "b1" else 321

                def edit(r):
                    r["conditions"][condition]["identity"] = False

                judged = gate.judge(self.changed(pool, [number], edit))
                self.assertEqual((judged["passed"], failing(judged)), (False, [(condition, "identity", "identity")]))

    def test_one_broken_pair_among_500000_reaches_the_judgement(self):
        def observations(broken: int):
            for k in range(1000):
                values = {(c, name): F(0) for c in ("N2", "N3") for name in ("G", "Delta")}
                values |= {("N7", "C2"): F(0), ("N7", "C4"): F(0)}
                values |= {("T", "C2"): F(1 + k % 3, 100), ("T", "C4"): F(1 + k % 3, 100), ("T", "G_r"): F(1, 4),
                           ("T", "Delta_r"): F(1, 10), ("N6", "C2"): F(-1 - k % 3, 100),
                           ("N6", "C4"): F(-1 - k % 3, 100)}
                yield gate.Observation(True, values, {"T": True, "N6": k != broken})

        number = 250
        seeds = range(number * 1000, (number + 1) * 1000)
        for broken, expected in ((-1, []), (777, [("N6", "identity", "identity")])):
            with self.subTest(broken=broken):
                made = gate.record_values("normal", number, seeds, observations(broken), None)
                self.assertEqual(made["conditions"]["N6"]["identity"], broken < 0)
                self.assertTrue(made["conditions"]["T"]["identity"])

                def edit(r):
                    r["conditions"] = made["conditions"]

                self.assertEqual(failing(gate.judge(self.changed("normal", [number], edit))), expected)

    def test_the_first_experiment_must_decide_as_required(self):
        for pool, condition, what, wanted in REQUIRED:
            with self.subTest(condition=condition, what=what):
                for found in (not wanted, None):
                    def edit(r):
                        r["conditions"][condition]["passes"][what] = found

                    judged = gate.judge(self.changed(pool, [0], edit))
                    self.assertEqual(failing(judged), [(condition, "required", what)])

    def test_later_experiments_of_t_and_n6_are_not_required(self):
        def edit(r):
            r["conditions"]["T"]["passes"]["C2"] = False
            r["conditions"]["N6"]["passes"]["C2"] = True

        self.assertTrue(gate.judge(self.changed("normal", [1, 499], edit))["passed"])

    def test_the_slow_way_of_every_pool(self):
        for pool in common.ALL_POOLS:
            for value in (False, None):
                with self.subTest(pool=pool, value=value):
                    judged = gate.judge(self.changed(pool, [0], lambda r: r.update(slow_way_agrees=value)))
                    self.assertEqual(failing(judged), [(pool, "slow_way", "slow_way")])


class Drift(Base):
    N = 500_000  # pairs of a null pool

    def squares(self, total: F, variance: F) -> F:
        return (self.N - 1) * variance + total * total / self.N

    def judged(self, pool, condition, what, total: F, squares: F) -> list:
        """The sum in one record, the sum of squares too; every other record holds zeros."""
        def edit(r):
            first = r["experiment"] == 17
            r["conditions"][condition]["zero"][what] = [str(total), str(squares)] if first else ["0", "0"]

        return failing(gate.judge(self.changed(pool, range(500), edit)))

    def test_just_inside_and_just_outside_on_every_line(self):
        # variance 2 and mean 1/125: n mean^2 = 32 = 16 variance, exactly four standard errors
        boundary, variance, small = F(4000), F(2), F(1, 10 ** 30)
        for pool, condition, what in ZERO:
            for sign in (1, -1):
                for step, ok in ((-small, True), (0, True), (small, False)):
                    total = sign * (boundary + step)
                    with self.subTest(condition=condition, what=what, sign=sign, step=step):
                        expected = [] if ok else [(condition, "drift", what)]
                        self.assertEqual(self.judged(pool, condition, what, total, self.squares(total, variance)),
                                         expected)

    def test_zero_standard_error(self):
        for value, ok in ((F(0), True), (F(1, 10 ** 9), False), (F(-1, 10 ** 9), False)):
            with self.subTest(value=value):
                total = value * self.N
                found = self.judged("n5", "N5", "K", total, value * total)
                self.assertEqual(found, [] if ok else [("N5", "drift", "K")])
                self.assertEqual(gate.drift(total, value * total, self.N), (ok, None))

    def test_the_drift_function(self):
        ok, z = gate.drift(F(8), F(19), 4)  # mean 2, variance 1: exactly four standard errors
        self.assertEqual((ok, z), (True, 4.0))
        self.assertFalse(gate.drift(F(0), F(0), 1)[0])  # one pair has no standard error

    def test_dropped_pairs_do_not_count(self):
        # with 500,000 pairs the sum is at the boundary; on fewer pairs the same sum is beyond it
        def edit(r):
            r["eligible"], r["dropped"] = 999, 1

        total = F(4000)
        squares = self.squares(total, F(2))

        def both(r):
            first = r["experiment"] == 17
            r["conditions"]["N1"]["zero"]["C2"] = [str(total), str(squares)] if first else ["0", "0"]
            edit(r)

        judged = gate.judge(self.changed("n1", range(500), both))
        line, = [l for l in judged["lines"] if (l["condition"], l["kind"], l["what"]) == ("N1", "drift", "C2")]
        self.assertEqual((line["pairs"], line["ok"]), (499_500, False))


if __name__ == "__main__":
    unittest.main()
