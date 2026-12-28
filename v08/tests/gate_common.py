"""Helpers of the tests of `gatecheck` and `run_gate` (no test of its own).

Generated pairs lie in the namespace "diagnostic" under the prefix "v08-code3/". No assertion message of a generated
pair gives a degree or an estimate. The formulas here are written apart from the code under test.
"""

from __future__ import annotations

import math
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import combinations

from gatecheck import experiments, worlds  # sets up the path, so it comes before the imports below
from counting.learn import learn

from worldgen import serialize as ser

from evaluation import arms, as_adapted, forms, ranking, scoring, truth

F = Fraction
ROOT = "v08-code3/"
PLACE = {"namespace": "diagnostic", "root": ROOT}


@lru_cache(maxsize=None)
def made(pool: str, seed: int):
    return worlds.make_pair(pool, seed, **PLACE)


@lru_cache(maxsize=None)
def computed(pool: str, seed: int) -> tuple:
    """(result, S-14 estimates) by the fast ways."""
    return experiments.compute(pool, made(pool, seed), "fast", False)


# ------------------------------------------------------------------------------------------------ G and Delta, own way
def accuracies(world) -> dict:
    true = set(world.scoring_data.true_atoms)
    total, right = Counter(), Counter()
    for report in world.system_input.reports:
        name = ser.source_str(report.source)
        total[name] += 1
        right[name] += (report.atom in true) is (report.polarity == ser.POS)
    return {name: F(right[name], total[name]) for name in total}


def own_g(degrees, accuracy: dict) -> Fraction:
    number = {name: float(value) for name, value in degrees.items()}
    total = F(0)
    for one, other in combinations(sorted(accuracy), 2):
        sign = (number[one] > number[other]) - (number[one] < number[other])
        total += sign * (accuracy[one] - accuracy[other])
    return total / (len(accuracy) * (len(accuracy) - 1) // 2)


def _own_auc(scores: dict, labels: dict, component: str) -> Fraction:
    sides = [[v for k, v in scores.items() if k[0] == component and labels[k] is side] for side in (True, False)]
    wins = sum((right > wrong) * 2 + (right == wrong) for right in sides[0] for wrong in sides[1])
    return F(wins, 2 * len(sides[0]) * len(sides[1]))


@lru_cache(maxsize=None)
def _ground(world_B) -> tuple:
    adapted = as_adapted(world_B.system_input)
    return adapted, forms.build(adapted), truth.labels(world_B, adapted=adapted)


def own_delta(world_B, degrees) -> Fraction:
    """M of the frozen full scorer minus the mean of M over all enumerated assignments."""
    adapted, closed, labels = _ground(world_B)
    number = arms.synthetic(dict(degrees)).numbers()
    scores = scoring.general(adapted, number)
    mean = ranking.permutation_mean_direct(closed, labels, number)["M"]
    return (_own_auc(scores, labels, "OR") + _own_auc(scores, labels, "D")) / 2 - mean


def degrees_of(world_A, estimator: str, ways: str = "first") -> dict:
    """The degrees by the way that the gate does not take ("fast" for s12, where the first one takes 20 s)."""
    return dict(learn(world_A.system_input, estimator, "fast" if estimator == "s12" else ways).values)


def own_values(world_A, world_B, degrees) -> tuple:
    return own_g(degrees, accuracies(world_B)), own_delta(world_B, degrees)


def total_and_squares(values) -> list:
    values = list(values)
    return [str(sum(values, F(0))), str(sum((v * v for v in values), F(0)))]


# ------------------------------------------------------------------------------------------------ made-up pair values
def series(t: float, n: int) -> list:
    """n values whose t statistic is t (to six decimals of the mean): a common shift and alternating -1, 1."""
    shift = F(round(t / math.sqrt(n - 1) * 10 ** 6), 10 ** 6)
    return [shift + (1 if i % 2 else -1) for i in range(n)]


def made_observations(pool: str, columns: dict, n: int, *, dropped: int = 0, broken: str | None = None) -> list:
    """Observations with the values {(condition, name): list of n}; `broken` = a condition whose identity fails once."""
    conditions = experiments.CONDITIONS[pool]
    out = [experiments.Observation(True, {key: column[i] for key, column in columns.items()},
                                   {c: not (c == broken and i == 7) for c in conditions}) for i in range(n)]
    return out + [experiments.Observation(False, {}, {}) for _ in range(dropped)]


# ------------------------------------------------------------------------------------------------ made-up records
N1_WHAT = ("G_s13", "Delta_s13", "G_s14", "Delta_s14", "D2", "D4", "second", "main_or_second")
N1_ZERO = N1_WHAT[:6]
N8_WHAT = ("G_s14", "Delta_s14", "both_s14", "G_s13", "Delta_s13", "both_s13")
N8_ZERO = ("G_s14", "Delta_s14", "G_s13", "Delta_s13")
# every line of the gate's table, written out
LINES = (
    [("T", "identity", "identity"), ("T", "required", "C2"), ("T", "required", "C4"),
     ("N6", "identity", "identity"), ("N6", "required", "C2"), ("N6", "required", "C4"),
     ("N6", "required", "C4_mean_negative"), ("P2", "required", "G"), ("P2", "required", "Delta"),
     ("normal", "slow_way", "slow_way")]
    + [("N1", "false_passes", w) for w in N1_WHAT] + [("N1", "drift", w) for w in N1_ZERO]
    + [("n1", "slow_way", "slow_way")]
    + [("N8", "false_passes", w) for w in N8_WHAT] + [("N8", "drift", w) for w in N8_ZERO]
    + [("twin", "slow_way", "slow_way")])


def made_record(pool: str, number: int, n: int = 1000, **common) -> dict:
    """A record that meets every line."""
    if pool == "n1":
        conditions = {"N1": {"passes": dict.fromkeys(N1_WHAT, False), "zero": {w: ["0", str(n)] for w in N1_ZERO}}}
    elif pool == "twin":
        conditions = {"N8": {"passes": dict.fromkeys(N8_WHAT, False), "zero": {w: ["0", str(n)] for w in N8_ZERO}}}
    else:
        conditions = {"T": {"identity": True, "passes": {"C2": True, "C4": True},
                            "sums": {"G_r": "150", "Delta_r": "100"}},
                      "N6": {"identity": True, "passes": {"C2": False, "C4": False, "C4_mean_negative": True}},
                      "P2": {"passes": {"G": True, "Delta": True}}}
    estimates = {"n1": n, "twin": 2 * n, "normal": 0}[pool]
    return {"kind": "record", "pool": pool, "experiment": number, "seeds": [number * n, (number + 1) * n - 1],
            "eligible": n, "dropped": 0, "slow_way_agrees": True if number == 0 else None, "conditions": conditions,
            "s14_estimates": estimates, "s14_at_limit": 0, "s14_max_steps": 100 if estimates else None, "N": n,
            "seconds": 1.5, "trial": False, "setting": {"g": 2}, "versions": {"record": 1}, "code_sha256": {"a": "b"},
            **common}


def made_set(n: int = 1000, **common) -> list:
    return [made_record(pool, e, n, **common) for pool in worlds.POOLS for e in range(worlds.EXPERIMENTS[pool])]
