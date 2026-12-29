"""The values of the pools against formulas of the test's own, the reversal of rho, N7 and the starts of S-16F."""

from __future__ import annotations

import itertools
import unittest
from fractions import Fraction
from unittest import mock

import numpy as np

import gate_common as gc
from gate_common import F, PLACE, SOURCES

from evaluation import arms, as_adapted, gate, ranking, truth  # noqa: E402

from facts import learn as facts_learn  # noqa: E402
from facts import second  # noqa: E402
from finding import values, verdict  # noqa: E402
from sharing import common as iteration  # noqa: E402

from gatetest import experiments, learning, pools  # noqa: E402

PAIRS = 3


def sums(found) -> tuple:
    found = list(found)
    return len(found), str(sum(found, F(0))), str(sum((v * v for v in found), F(0)))


def of_column(record, condition, name) -> tuple:
    column = record["conditions"][condition]["columns"][name]
    return column["n"], column["sum"], column["squares"]


def degrees_of(world_a, estimator) -> dict:
    return dict(facts_learn.learn(as_adapted(world_a.system_input), estimator, "fast").degrees)


class Records(unittest.TestCase):
    """Every column of a small trial record of each pool, from formulas written here."""

    def test_n1(self):
        record = gc.trial_record("n1", PAIRS)
        g, delta = [], []
        for seed in range(PAIRS):
            pair = gc.pair_of("n1", seed)
            self.assertEqual(set(pair.on.reliabilities), {775})
            degrees = degrees_of(pair.on.A, "s16f")
            g.append(gc.g_of(degrees, gc.accuracies(pair.on.B)))
            found = gc.delta_of(pair.on.B, degrees)
            if found is not None:
                delta.append(found)
        self.assertEqual(of_column(record, "N1", "G"), sums(g))
        self.assertEqual(of_column(record, "N1", "Delta"), sums(delta))
        self.assertEqual(record["eligible"], len(delta))
        self.assertEqual([c["passes"] for c in record["conditions"]["N1"]["columns"].values()], [None, None])
        self.assertEqual(record["conditions"]["N1"]["at_limit"], {"s16f": 0, "s14rf": 0})
        self.assertEqual(record["first_pair"]["values"]["N1.G"], str(g[0]))

    def test_normal(self):
        record = gc.trial_record("normal", PAIRS)
        columns: dict = {name: [] for name in ("N3 G", "N3 Delta", "N7 C2", "N7 C4")}
        for seed in range(PAIRS):
            pair = gc.pair_of("normal", seed)
            rho, accurate = gc.rho_by_formula(pair), gc.accuracies(pair.on.B)
            count = {}
            for name in SOURCES:
                n = sum(report.source == SOURCES.index(name) for report in pair.on.A.system_input.reports)
                count[name] = F(n, n + 1)
            coin, order = gate.draw_n7(seed, namespace=PLACE["namespace"], root=PLACE["root"] + "v09-")
            names = sorted(rho)
            n7 = {name: rho[names[k]] for name, k in zip(names, order)} if coin else rho
            columns["N3 G"].append(gc.g_of(count, accurate))
            columns["N7 C2"].append(gc.g_of(n7, accurate) - gc.g_of(rho, accurate) / 2)
            columns["N3 Delta"].append(gc.delta_of(pair.on.B, count))
            columns["N7 C4"].append(gc.delta_of(pair.on.B, n7) - gc.delta_of(pair.on.B, rho) / 2)
        for key, found in columns.items():
            self.assertEqual(of_column(record, *key.split()), sums(found), key)
        self.assertIsNone(record["conditions"]["N7"]["joint"])

    def test_one(self):
        record = gc.trial_record("one", 2)
        columns: dict = {}
        moved = {name: 0 for name in pools.STARTS}

        def add(key, value):
            columns.setdefault(key, []).append(value)

        for seed in range(2):
            pair = gc.pair_of("one", seed)
            rho = gc.rho_by_formula(pair)
            on, off = gc.accuracies(pair.on.B), gc.accuracies(pair.off.B)
            values_of = sorted(set(rho.values()))
            reverse = {name: values_of[-1 - values_of.index(value)] for name, value in rho.items()}
            s16f, s14rf = degrees_of(pair.on.A, "s16f"), degrees_of(pair.on.A, "s14rf")
            s14f, s14f_off = degrees_of(pair.on.A, "s14f"), degrees_of(pair.off.A, "s14f")
            vectors = {"s16f": (pair.on.B, s16f, on), "s14rf": (pair.on.B, s14rf, on), "s14f": (pair.on.B, s14f, on),
                       "s14f_off": (pair.off.B, s14f_off, off)}
            of_g = {name: gc.g_of(degrees, accurate) for name, (_, degrees, accurate) in vectors.items()}
            of_delta = {name: gc.delta_of(world, degrees) for name, (world, degrees, _) in vectors.items()}
            for name, (a, b) in {"s16f-s14rf": ("s16f", "s14rf"), "s16f-s14f": ("s16f", "s14f"),
                                 "s14f_off-s14f": ("s14f_off", "s14f")}.items():
                add(("differences", f"{name}:G"), of_g[a] - of_g[b])
                add(("differences", f"{name}:Delta"), of_delta[a] - of_delta[b])
            rho_delta = gc.delta_of(pair.on.B, rho)
            add(("T", "C2"), gc.g_of(rho, on) / 2)
            add(("T", "C4"), rho_delta / 2)
            add(("N6", "C2"), gc.g_of(reverse, on) - gc.g_of(rho, on) / 2)
            add(("N6", "C4"), gc.delta_of(pair.on.B, reverse) - rho_delta / 2)
            adapted = as_adapted(pair.on.A.system_input)
            for name, start in pools.draw_starts(seed, **PLACE).items():
                degrees, _, _ = gc.by_hand_from_start(adapted, start)
                moved[name] += any(abs(degrees[s] - s16f[s]) > F(1, 10 ** 6) for s in SOURCES)
                add(("start", f"{name}:G"), gc.g_of(degrees, on) - of_g["s16f"])
                add(("start", f"{name}:Delta"), gc.delta_of(pair.on.B, degrees) - of_delta["s16f"])
        self.assertEqual(len(columns), 18)
        for (condition, name), found in columns.items():
            self.assertEqual(of_column(record, condition, name), sums(found), (condition, name))
        self.assertEqual(record["conditions"]["start"]["moved"], moved)
        for condition in ("T", "N6"):
            of = record["conditions"][condition]
            self.assertEqual((of["checked"], of["broken"]), (2, 0))
            self.assertEqual([c["passes"] for c in of["columns"].values()], [None, None])
        self.assertEqual(record["conditions"]["limits"], {"s16f": 0, "s14rf": 0})

    def test_record_holds_the_hand_made_numbers(self):
        found = gc.trial_record("one", 2)["conditions"]["examples"]["found"]
        self.assertEqual(found["weights"]["v"], ["1/2", "1/2"])
        wanted = {"s0": 207 / 280, "s1": 177 / 245, "s2": 13 / 21, "class_facts": 53 / 84}
        for way in ("first", "second"):
            for name, value in wanted.items():
                self.assertAlmostEqual(found["weights"][way][name], value, delta=1e-14)
        self.assertGreaterEqual(len(found["one_check"]), 2)

    def test_decisions_of_a_thousand_values(self):
        """The decisions of the tested columns from n, sum and sum of squares, with the frozen critical value."""
        critical = verdict.frozen.critical_value(0.04, 999)
        for shift, expected in ((F(1, 4), False), (F(2, 1), True)):
            observed = []
            for i in range(1000):
                value = F(i % 101 - 50, 7) + shift
                values_of = {("N3", "G"): value, ("N3", "Delta"): value, ("N7", "C2"): value, ("N7", "C4"): -value}
                observed.append(experiments.Observation(True, values_of, {}, {}, {}, {}, {}))
            record = experiments.record_values("normal", 0, range(1000), observed, True)
            for condition, name, sign in (("N3", "G", 1), ("N7", "C2", 1), ("N7", "C4", -1)):
                column = record["conditions"][condition]["columns"][name]
                n, total, squares = column["n"], F(column["sum"]), F(column["squares"])
                mean = total / n
                variance = (squares - total * total / n) / (n - 1)
                passes = mean > 0 and variance > 0 and n * mean * mean >= critical * critical * variance
                self.assertEqual(column["passes"], passes)
                self.assertEqual(passes, expected and sign == 1)
            self.assertIsNone(record["conditions"]["N3"]["columns"]["Delta"]["passes"])
            self.assertIs(record["conditions"]["N7"]["joint"], False)

    def test_an_ineligible_pair_keeps_its_raw_g(self):
        """N1 and N3 take every proposed pair, Delta and C only the eligible ones; N6's identity takes every pair."""
        eligible = iter((False, True, True))
        with mock.patch.object(truth, "eligible", lambda labels: next(eligible)):
            record, _ = experiments.experiment("n1", 0, n=PAIRS, slow=False, **PLACE)
        self.assertEqual((record["eligible"], record["dropped"]), (2, 1))
        self.assertEqual(of_column(record, "N1", "G"), of_column(gc.trial_record("n1", PAIRS), "N1", "G"))
        self.assertEqual(of_column(record, "N1", "Delta")[0], 2)
        eligible = iter((False, True, True))
        with mock.patch.object(truth, "eligible", lambda labels: next(eligible)):
            record, _ = experiments.experiment("normal", 0, n=PAIRS, slow=False, **PLACE)
        self.assertEqual(of_column(record, "N3", "G"), of_column(gc.trial_record("normal", PAIRS), "N3", "G"))
        self.assertEqual([of_column(record, c, n)[0] for c, n in (("N3", "Delta"), ("N7", "C2"), ("N7", "C4"))],
                         [2, 2, 2])

    def test_the_identity_of_n6_holds_for_every_proposed_pair(self):
        with mock.patch.object(truth, "eligible", lambda labels: False):
            record, _ = experiments.experiment("one", 0, n=1, slow=False, **PLACE)
        conditions = record["conditions"]
        self.assertEqual((conditions["N6"]["checked"], conditions["N6"]["broken"]), (1, 0))
        self.assertEqual((conditions["T"]["checked"], conditions["T"]["columns"]["C2"]["n"]), (0, 0))
        self.assertEqual(conditions["identities"]["checked"], dict.fromkeys(experiments.IDENTITIES, 1))
        self.assertEqual(of_column(record, "differences", "s16f-s14f:G")[0], 1)
        self.assertEqual(of_column(record, "differences", "s16f-s14f:Delta")[0], 0)


class Rho(unittest.TestCase):
    def test_rho_of_against_formula(self):
        differs = False
        for seed in range(5):
            pair = gc.pair_of("normal", seed)
            rho = pools.rho_of(pair)
            self.assertEqual(rho, gc.rho_by_formula(pair), seed)
            differs = differs or rho != dict(zip(SOURCES, map(lambda r: F(r, 1000), pair.on.reliabilities)))
        self.assertTrue(differs, "some pair has a copier with another accuracy than its own")


class Reversal(unittest.TestCase):
    ACCURATE = {name: F(k * k, 100) for k, name in enumerate(SOURCES, 1)}

    def check(self, vector):
        found = pools.n6_vector(vector)
        self.assertEqual(gc.g_of(found, self.ACCURATE), -gc.g_of(vector, self.ACCURATE))
        self.assertEqual(ranking.G(found, self.ACCURATE), -ranking.G(vector, self.ACCURATE))
        for s, t in itertools.combinations(SOURCES, 2):
            self.assertEqual(found[s] == found[t], vector[s] == vector[t])
        self.assertEqual(sorted(set(found.values())), sorted(set(vector.values())))
        return found

    def test_two_equal_values(self):
        vector = dict(zip(SOURCES, (F(1, 2), F(9, 10), F(1, 2), F(3, 5), F(4, 5), F(7, 10), F(9, 20), F(13, 20))))
        found = self.check(vector)
        self.assertEqual((found["s1"], found["s6"], found["s0"]), (F(9, 20), F(9, 10), F(4, 5)))

    def test_three_equal_values(self):
        vector = dict(zip(SOURCES, (F(1, 2), F(1, 2), F(1, 2), F(3, 5), F(4, 5), F(7, 10), F(9, 20), F(13, 20))))
        self.check(vector)


class N7(unittest.TestCase):
    def test_both_coins_and_coin_zero(self):
        found = {0: 0, 1: 0}
        for seed in range(200):
            coin, order = pools.draw_n7(seed, **PLACE)
            self.assertEqual((coin, order), gate.draw_n7(seed, namespace=PLACE["namespace"],
                                                         root=PLACE["root"] + "v09-"))
            found[coin] += 1
            if coin:
                continue
            pair = gc.pair_of("normal", seed)
            rho = pools.rho_of(pair)
            kept = gate.n7_vector(arms.of_reliability(rho), coin, order)
            self.assertEqual(values.raw_g(pair.on, kept) - values.raw_g(pair.on, rho) / 2,
                             values.raw_g(pair.on, rho) / 2, seed)
        self.assertTrue(min(found.values()) > 50, found)

    def test_coin_zero_through_the_record(self):
        seeds = [s for s in range(40) if pools.draw_n7(s, **PLACE)[0] == 0][:2]
        for seed in seeds:
            pair = gc.pair_of("normal", seed)
            found = experiments.observe("normal", pair, seed, ways="fast", direct_mean=False, place=PLACE)
            self.assertEqual(found.values["N7", "C2"], values.raw_g(pair.on, pools.rho_of(pair)) / 2)

    def test_the_mean_over_all_permutations_is_zero(self):
        pair = gc.pair_of("normal", 0)
        rho = pools.rho_of(pair)
        accurate = gc.accuracies(pair.on.B)
        names = sorted(rho)
        numbers = [rho[name] for name in names]
        total = sum((ranking.G(dict(zip(names, order)), accurate) for order in itertools.permutations(numbers)), F(0))
        self.assertEqual(total, 0)


class Starts(unittest.TestCase):
    def test_the_drawn_starts(self):
        starts = pools.draw_starts(3, **PLACE)
        self.assertEqual(tuple(starts), pools.STARTS)
        self.assertEqual((set(starts["0.55"]), set(starts["0.95"])), ({0.55}, {0.95}))
        for name in ("draw1", "draw2"):
            self.assertEqual(len(starts[name]), 9)
            self.assertTrue(all(0.55 <= value <= 0.95 for value in starts[name]))
            self.assertEqual(len(set(starts[name])), 9)
        self.assertNotEqual(starts["draw1"], starts["draw2"])
        self.assertNotEqual(starts["draw1"], pools.draw_starts(4, **PLACE)["draw1"])
        self.assertEqual(starts, pools.draw_starts(3, **PLACE))

    def test_start_three_quarters_gives_the_recorded_degrees(self):
        for seed in range(3):
            adapted = as_adapted(gc.pair_of("one", seed).on.A.system_input)
            degrees, anchor_limit, last_limit = learning.from_start(adapted, (0.75,) * 9)
            for way in ("first", "fast"):
                self.assertEqual(dict(degrees), dict(facts_learn.learn(adapted, "s16f", way).degrees), (seed, way))
            self.assertEqual((anchor_limit, last_limit), (False, False))
        self.assertEqual(iteration.START, 0.75)

    def test_anchor_and_last_iteration_begin_at_the_start(self):
        adapted = as_adapted(gc.pair_of("one", 0).on.A.system_input)
        start = pools.draw_starts(0, **PLACE)["draw1"]
        begun: dict = {}
        real = second.System.step

        def watched(system, q, v):
            begun.setdefault(id(system), (system, q.copy()))
            return real(system, q, v)

        with mock.patch.object(second.System, "step", watched):
            found, _, _ = learning.from_start(adapted, start)
        self.assertEqual(len(begun), 2)
        for _, first_q in begun.values():
            self.assertTrue(np.array_equal(first_q, np.array(start)))
        self.assertEqual(found, gc.by_hand_from_start(adapted, start)[0])

    def test_the_limits_of_both_iterations(self):
        adapted = as_adapted(gc.pair_of("one", 0).on.A.system_input)
        with mock.patch.object(iteration, "MAX_STEPS", 3):
            _, anchor_limit, last_limit = learning.from_start(adapted, (0.55,) * 9)
            self.assertEqual((anchor_limit, last_limit), (True, True))
            with learning.anchor_limits() as seen:
                facts_learn.learn(adapted, "s16f", "fast")
            self.assertEqual(seen, [facts_learn.learn(adapted, "s14rf", "fast").at_limit])
        with learning.anchor_limits() as seen:
            facts_learn.learn(adapted, "s16f", "fast")
        self.assertEqual(seen, [False])


if __name__ == "__main__":
    unittest.main()
