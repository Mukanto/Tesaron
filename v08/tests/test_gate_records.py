"""The record of an experiment: every decision and sum from formulas of the test, the two ways, and that no value of a
learned degree or estimate of the pool "normal" can be read."""

from __future__ import annotations

import dataclasses
import json
import unittest
from fractions import Fraction
from types import SimpleNamespace
from unittest import mock

from tests import claims_stats as own
from tests.common import slow
from tests.gate_common import (F, N1_ZERO, N8_ZERO, PLACE, ROOT, computed, degrees_of, made, made_observations,
                               own_values, series, total_and_squares)

from gatecheck import experiments, worlds
from claims import values
from counting.learn import learn

from evaluation import arms, gate, truth
from evaluation import pair as pairs

N = 995  # eligible pairs of the made-up experiments, inside the pinned table


def columns(condition: str, levels: dict) -> dict:
    return {(condition, name): series(t, N) for name, t in levels.items()}


def record(pool: str, table: dict, *, dropped: int = 5, broken: str | None = None) -> dict:
    observations = made_observations(pool, table, N, dropped=dropped, broken=broken)
    return experiments.record_values(pool, 3, range(3000, 3000 + N + dropped), observations, None)


class Decisions(unittest.TestCase):
    """t = 1.70 passes at 0.05 and not at 0.04; t = 2.1 passes at 0.04 and not at 0.01."""

    def test_the_levels_lie_where_the_test_needs_them(self):
        for t, expected in ((1.7, (True, False, False)), (2.1, (True, True, False)), (5.0, (True, True, True))):
            self.assertEqual(tuple(own.passes(series(t, N), a) for a in (0.05, 0.04, 0.01)), expected, t)

    def n1(self, **levels) -> None:
        table = columns("N1", levels)
        got = record("n1", table)["conditions"]["N1"]
        column = {name: table["N1", name] for name in levels}
        expected = {name: own.passes(column[name], 0.04) for name in N1_ZERO[:4]}
        expected.update((name, own.passes(column[name], 0.05)) for name in ("D2", "D4"))
        main = own.passes(column["C2"], 0.04) and own.passes(column["C4"], 0.04)
        level = 0.05 if main else 0.01
        expected["second"] = own.passes(column["D2"], level) and own.passes(column["D4"], level)
        expected["main_or_second"] = main or expected["second"]
        self.assertEqual(got["passes"], expected)
        self.assertEqual(got["zero"], {name: total_and_squares(column[name]) for name in N1_ZERO})
        self.assertEqual(sorted(got), ["passes", "zero"])
        return expected

    def test_n1(self):
        raw = {"G_s13": 5.0, "Delta_s13": 1.7, "G_s14": 0.0, "Delta_s14": 2.1}
        found = self.n1(**raw, D2=1.7, D4=1.7, C2=5.0, C4=5.0)
        self.assertEqual([found[k] for k in N1_ZERO], [True, False, False, True, True, True])
        self.assertTrue(found["second"] and found["main_or_second"])
        found = self.n1(**raw, D2=2.1, D4=2.1, C2=5.0, C4=1.7)  # no main claim: the second one at 0.01
        self.assertFalse(found["second"] or found["main_or_second"])
        found = self.n1(**raw, D2=0.0, D4=0.0, C2=5.0, C4=5.0)
        self.assertTrue(found["main_or_second"] and not found["second"])
        found = self.n1(**raw, D2=5.0, D4=5.0, C2=0.0, C4=0.0)
        self.assertTrue(found["second"] and found["main_or_second"])
        found = self.n1(**raw, D2=5.0, D4=0.0, C2=0.0, C4=0.0)
        self.assertFalse(found["second"] or found["D4"])

    def test_n8(self):
        for levels in ({"G_s14": 1.7, "Delta_s14": 5.0, "G_s13": 5.0, "Delta_s13": 1.0},
                       {"G_s14": 0.0, "Delta_s14": 1.7, "G_s13": 2.1, "Delta_s13": -5.0}):
            table = columns("N8", levels)
            got = record("twin", table)["conditions"]["N8"]
            expected = {name: own.passes(table["N8", name], 0.05) for name in N8_ZERO}
            for of in ("s14", "s13"):
                expected[f"both_{of}"] = expected[f"G_{of}"] and expected[f"Delta_{of}"]
            self.assertEqual(got["passes"], expected)
            self.assertEqual(got["zero"], {name: total_and_squares(table["N8", name]) for name in N8_ZERO})

    def test_the_normal_pool(self):
        table = {**columns("T", {"C2": 5.0, "C4": 1.7, "G_r": 3.0, "Delta_r": 2.0}),
                 **columns("N6", {"C2": -5.0, "C4": -3.0}), **columns("P2", {"G": 1.7, "Delta": 5.0})}
        got = record("normal", table)
        self.assertEqual(got["conditions"], {
            "T": {"identity": True, "passes": {"C2": True, "C4": False},
                  "sums": {name: str(sum(table["T", name], F(0))) for name in ("G_r", "Delta_r")}},
            "N6": {"identity": True, "passes": {"C2": False, "C4": False, "C4_mean_negative": True}},
            "P2": {"passes": {"G": False, "Delta": True}}})
        table = {**table, **columns("N6", {"C2": 5.0, "C4": 3.0})}
        got = record("normal", table, broken="N6")["conditions"]
        self.assertEqual(got["N6"], {"identity": False,
                                     "passes": {"C2": True, "C4": True, "C4_mean_negative": False}})
        self.assertTrue(got["T"]["identity"])
        self.assertFalse(record("normal", table, broken="T")["conditions"]["T"]["identity"])

    def test_counts(self):
        table = columns("N1", dict.fromkeys((*N1_ZERO, "C2", "C4"), 0.0))
        observations = made_observations("n1", table, N, dropped=5)
        observations = [dataclasses.replace(o, steps=(i % 40 + 1,), at_limit=int(i % 300 == 0))
                        for i, o in enumerate(observations)]
        got = experiments.record_values("n1", 2, range(2000, 3000), observations, True)
        self.assertEqual({k: v for k, v in got.items() if k != "conditions"}, {
            "pool": "n1", "experiment": 2, "seeds": [2000, 2999], "eligible": N, "dropped": 5,
            "slow_way_agrees": True, "s14_estimates": 1000, "s14_at_limit": 4, "s14_max_steps": 40})
        with self.assertRaisesRegex(ValueError, "one observation"):
            experiments.record_values("n1", 2, range(3), observations, None)

    def test_no_verdict(self):
        table = columns("N1", dict.fromkeys((*N1_ZERO, "C2", "C4"), 5.0))
        few = made_observations("n1", {key: column[:20] for key, column in table.items()}, 20)
        got = experiments.record_values("n1", 0, range(20), few, None)["conditions"]["N1"]["passes"]
        self.assertEqual(set(got.values()), {None})


class SmallTrialExperiments(unittest.TestCase):
    """Two pairs of each pool; experiment 1, so that no slow way runs. Every value is made again by the test: the
    degrees by the other way, the accuracies from the reports, G by its sum and Delta with the enumerated mean."""

    N = 2

    def setUp(self):
        self.seeds = range(self.N, 2 * self.N)

    def run_pool(self, pool: str) -> dict:
        got = experiments.experiment(pool, 1, n=self.N, **PLACE)
        self.assertEqual((got["pool"], got["experiment"], got["seeds"], got["eligible"], got["dropped"],
                          got["slow_way_agrees"]), (pool, 1, [2, 3], 2, 0, None))
        return got

    def test_n1(self):
        got = self.run_pool("n1")
        rows, steps, limits = [], [], 0
        for seed in self.seeds:
            pair = made("n1", seed)
            plain, weighted = (own_values(pair.A, pair.B, degrees_of(pair.A, e)) for e in ("s13", "s14"))
            run = learn(pair.A.system_input, "s14", "first")
            steps.append(run.steps)
            limits += run.at_limit
            rows.append({"G_s13": plain[0], "Delta_s13": plain[1], "G_s14": weighted[0], "Delta_s14": weighted[1],
                         "D2": weighted[0] - plain[0], "D4": weighted[1] - plain[1]})
        self.assertTrue(got["conditions"]["N1"]["zero"]
                        == {name: total_and_squares(row[name] for row in rows) for name in N1_ZERO})
        self.assertEqual(set(got["conditions"]["N1"]["passes"].values()), {None})
        self.assertEqual((got["s14_estimates"], got["s14_at_limit"], got["s14_max_steps"]), (2, limits, max(steps)))

    def test_twin(self):
        got = self.run_pool("twin")
        rows, steps = [], []
        for seed in self.seeds:
            twin = made("twin", seed)
            row = {}
            for estimator in ("s14", "s13"):
                one, two = (own_values(world, twin.pair.B, degrees_of(world, estimator))
                            for world in (twin.pair.A, twin.second))
                row[f"G_{estimator}"], row[f"Delta_{estimator}"] = one[0] - two[0], one[1] - two[1]
            rows.append(row)
            steps += [learn(w.system_input, "s14", "first").steps for w in (twin.pair.A, twin.second)]
        self.assertTrue(got["conditions"]["N8"]["zero"]
                        == {name: total_and_squares(row[name] for row in rows) for name in N8_ZERO})
        self.assertTrue(any(row[name] for row in rows for name in N8_ZERO))
        self.assertEqual(set(got["conditions"]["N8"]["passes"].values()), {None})
        self.assertEqual((got["s14_estimates"], got["s14_max_steps"]), (4, max(steps)))

    def test_normal(self):
        got = self.run_pool("normal")
        references = []
        for seed in self.seeds:
            pair = made("normal", seed)
            references.append(own_values(pair.A, pair.B, truth.reliabilities(pair)))
        self.assertEqual(got["conditions"]["T"], {
            "identity": True, "passes": {"C2": None, "C4": None},
            "sums": {name: str(sum((r[k] for r in references), F(0))) for k, name in enumerate(("G_r", "Delta_r"))}})
        self.assertEqual(got["conditions"]["N6"]["identity"], True)
        self.assertEqual(got["conditions"]["P2"], {"passes": {"G": None, "Delta": None}})
        self.assertEqual((got["s14_estimates"], got["s14_at_limit"], got["s14_max_steps"]), (0, 0, None))

    def test_the_values_of_the_normal_pool_are_those_of_the_formulas(self):
        pair, (result, estimates) = made("normal", 3), computed("normal", 3)
        got = experiments.observe("normal", result, estimates).values
        r = truth.reliabilities(pair)
        reverse = gate.n6_vector(arms.of_reliability(r)).values
        of = {name: own_values(pair.A, pair.B, degrees) for name, degrees in
              (("r", r), ("n6", reverse), ("s13", degrees_of(pair.A, "s13")), ("s12", degrees_of(pair.A, "s12")))}
        expected = {("T", "C2"): of["r"][0] / 2, ("T", "C4"): of["r"][1] / 2, ("T", "G_r"): of["r"][0],
                    ("T", "Delta_r"): of["r"][1], ("N6", "C2"): of["n6"][0] - of["r"][0] / 2,
                    ("N6", "C4"): of["n6"][1] - of["r"][1] / 2, ("P2", "G"): of["s13"][0] - of["s12"][0],
                    ("P2", "Delta"): of["s13"][1] - of["s12"][1]}
        self.assertTrue(got == expected)

    def test_normal_identities(self):
        result, _ = computed("normal", 2)

        def identities(changed) -> dict:
            return experiments.observe("normal", changed, ()).identities

        self.assertEqual(identities(result), {"T": True, "N6": True})
        small = Fraction(1, 10 ** 9)
        for name in ("C2", "C4"):
            changed = dataclasses.replace(result, **{name: getattr(result, name) + small})
            self.assertEqual(identities(changed), {"T": False, "N6": True}, name)
        reverse = result.arms["reversed"]
        changed = dataclasses.replace(result, arms={**result.arms,
                                                    "reversed": dataclasses.replace(reverse, G=reverse.G + small)})
        self.assertEqual(identities(changed), {"T": True, "N6": False})

    def test_at_limit(self):
        result, _ = computed("normal", 2)
        estimates = (SimpleNamespace(steps=50_000, at_limit=True), SimpleNamespace(steps=3, at_limit=False))
        observed = experiments.observe("normal", result, estimates)
        self.assertEqual((observed.steps, observed.at_limit), ((50_000, 3), 1))

    def test_an_ineligible_pair_is_dropped(self):
        result = values.Result(False, {"OR": (0, 0)})
        estimate = learn(made("n1", 3).A.system_input, "s14", "fast")
        observed = experiments.observe("n1", result, (estimate,))
        self.assertEqual((observed.eligible, observed.values, observed.identities, observed.steps),
                         (False, {}, {}, (estimate.steps,)))


class TwoWays(unittest.TestCase):
    def agrees(self, pool: str, seed: int) -> None:
        pair, (result, _) = made(pool, seed), computed(pool, seed)
        self.assertTrue(experiments.slow_agrees(pool, pair, result), pool)

    def test_n1_and_a_result_that_differs(self):
        seen = []
        compute = experiments.compute

        def spy(pool, pair, ways, direct_mean):
            seen.append((pool, ways, direct_mean))
            return compute(pool, pair, ways, direct_mean)

        computed("n1", 0)  # by the fast ways, before the spy stands
        with mock.patch.object(experiments, "compute", spy):
            self.agrees("n1", 0)
        self.assertEqual(seen, [("n1", "both", True)])
        pair, (result, _) = made("n1", 0), computed("n1", 0)
        other = dict(result.arms)
        other["s14"] = dataclasses.replace(other["s14"], G=other["s14"].G + Fraction(1, 10 ** 9))
        both = computed("n1", 0)  # the slow way need not run again
        with mock.patch.object(experiments, "compute", return_value=both):
            self.assertFalse(experiments.slow_agrees("n1", pair, dataclasses.replace(result, arms=other)))
            self.assertTrue(experiments.slow_agrees("n1", pair, result))

    def test_the_slow_way_is_taken_for_the_first_pairs_alone(self):
        with mock.patch.object(experiments, "slow_agrees", return_value=True) as slow_way:
            got = experiments.experiment("n1", 0, n=3, **PLACE)
        self.assertEqual([call.args[1] == made("n1", seed) for seed, call in enumerate(slow_way.call_args_list)],
                         [True, True])
        self.assertIs(got["slow_way_agrees"], True)
        with mock.patch.object(experiments, "slow_agrees", side_effect=[False, True]):
            got = experiments.experiment("n1", 0, n=3, **PLACE)
        self.assertIs(got["slow_way_agrees"], False)


@slow
class TwoWaysOfEveryPool(unittest.TestCase):
    """The first two pairs of each pool; "normal" learns S-12 by its general definition (about 20 s a pair)."""

    def test_normal(self):
        for seed in (0, 1):
            self.assertTrue(experiments.slow_agrees("normal", made("normal", seed), computed("normal", seed)[0]))

    def test_twin(self):
        for seed in (0, 1):
            self.assertTrue(experiments.slow_agrees("twin", made("twin", seed), computed("twin", seed)[0]))


class NoValueOfTheNormalPool(unittest.TestCase):
    SECRET = "0.123456789"

    def failing(self, target, name: str, number: int = 2) -> Exception:
        with mock.patch.object(target, name, side_effect=ValueError(self.SECRET)):
            with self.assertRaises(values.EvaluationFailed) as caught:
                experiments.experiment("normal", number, n=1, **PLACE)
        error = caught.exception
        self.assertNotIn(self.SECRET, str(error) + repr(error))
        self.assertIsNone(error.__context__)
        self.assertIsNone(error.__cause__)
        return error

    def test_an_error_loses_its_message(self):
        self.failing(experiments, "learn")
        self.failing(pairs, "evaluate_given_many")
        self.failing(experiments, "observe")
        self.failing(gate, "_passed")  # while the record is formed
        self.failing(experiments, "slow_agrees", number=0)

    def test_the_stop_reasons_stay(self):
        with mock.patch.object(experiments, "learn", side_effect=values.WaysDiffer("the degrees of s13")):
            with self.assertRaisesRegex(values.WaysDiffer, "s13"):
                experiments.experiment("normal", 2, n=1, **PLACE)

    def test_the_record_holds_no_learned_value(self):
        learned, results = [], []
        real_learn, real_evaluate = experiments.learn, values.evaluate_vectors

        def keep_learn(*arguments):
            learned.append(real_learn(*arguments))
            return learned[-1]

        def keep_result(*arguments, **named):
            results.append(real_evaluate(*arguments, **named))
            return results[-1]

        with mock.patch.object(experiments, "learn", keep_learn), \
                mock.patch.object(values, "evaluate_vectors", keep_result):
            got = experiments.experiment("normal", 1, n=2, **PLACE)
        self.assertEqual([x.estimator for x in learned], ["s13", "s12"] * 2)  # S-14 is not learned
        self.assertEqual(sorted(got), ["conditions", "dropped", "eligible", "experiment", "pool", "s14_at_limit",
                                       "s14_estimates", "s14_max_steps", "seeds", "slow_way_agrees"])
        c = got["conditions"]
        self.assertEqual({name: sorted(c[name]) for name in c}, {
            "T": ["identity", "passes", "sums"], "N6": ["identity", "passes"], "P2": ["passes"]})
        self.assertTrue(all(v in (True, False, None) for name in c for v in c[name]["passes"].values()))
        # the only numbers that are not counts are the sums of the reference
        self.assertEqual(c["T"]["sums"], {
            "G_r": str(sum((r.arms["r"].G for r in results), F(0))),
            "Delta_r": str(sum((r.arms["r"].delta["Delta"] for r in results), F(0)))})
        text = json.dumps(got)
        self.assertNotIn("plain", text)
        for result in results:
            self.assertEqual(repr(result), "Result(eligible=True)")
            self.assertEqual(repr(experiments.observe("normal", result, ())), "Observation(eligible=True)")


if __name__ == "__main__":
    unittest.main()
