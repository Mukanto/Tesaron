"""Helpers of the tests of the gate: a lock on the namespaces of the real runs, small trial records, formulas of the
test's own and made-up records (no test of its own).

Every pair made here lies in the namespace "diagnostic" under the prefix "v09-code6/"; `generate_pair` refuses the
namespaces `gate` and `study` for as long as a test process lives. No value of a generated pair is printed or put into a
message.
"""

from __future__ import annotations

import copy
import itertools
import json
import os
import sys
import unittest
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
for _path in (ROOT, TESTS):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import locate  # noqa: E402,F401
import run_gate  # noqa: E402

import numpy as np  # noqa: E402

from worldgen import adapter  # noqa: E402
from worldgen import serialize as ser  # noqa: E402

from evaluation import as_adapted, forms, ranking, truth  # noqa: E402
from worlds import spec3  # noqa: E402

from counting import checks  # noqa: E402
from facts import second  # noqa: E402
from sharing import second as sharing_second  # noqa: E402

from gatetest import experiments, judge, pools  # noqa: E402

_generate_pair = spec3.generate_pair


def _locked(seed, namespace="diagnostic", *args, **keywords):
    if namespace in ("gate", "study"):
        raise AssertionError("a test asked for a pair of a real run")
    return _generate_pair(seed, namespace, *args, **keywords)


spec3.generate_pair = _locked

F = Fraction
PLACE = pools.place(True)
SLOW = os.environ.get("TESARON_SLOW") == "1"
LARGE_FILE = TESTS / "data" / "BUYUK_SINAMALAR.json"
SOURCES = adapter.SOURCES


def slow(test):
    return unittest.skipUnless(SLOW, "slow: set TESARON_SLOW=1")(test)


@lru_cache(maxsize=None)
def pair_of(pool: str, seed: int):
    return pools.make_pair(pool, seed, **PLACE)


@lru_cache(maxsize=None)
def trial_record(pool: str, n: int) -> dict:
    """Experiment 0 of a pool with n pairs, fast way only; do not change it."""
    record, _ = experiments.experiment(pool, 0, n=n, slow=False, **PLACE)
    return record


# ------------------------------------------------------------------------------------------------ formulas of the test
def accuracies(world) -> dict:
    """{source: correct reports / all reports} of one B world, counted here."""
    true = set(world.scoring_data.true_atoms)
    total, correct = Counter(), Counter()
    for report in world.system_input.reports:
        source = ser.source_str(report.source)
        total[source] += 1
        correct[source] += (report.atom in true) == (report.polarity == ser.POS)
    return {source: F(correct[source], total[source]) for source in total}


def g_of(degrees, accurate) -> Fraction:
    names = sorted(accurate)
    total = F(0)
    for s, t in itertools.combinations(names, 2):
        total += ((degrees[s] > degrees[t]) - (degrees[s] < degrees[t])) * (accurate[s] - accurate[t])
    return total / 28


def delta_of(world, degrees):
    """Delta of one B world by the frozen direct method (not the table of the evaluation); None if ineligible."""
    adapted = as_adapted(world.system_input)
    closed = forms.build(adapted)
    labels = truth.labels(world, adapted=adapted, closed=closed)
    if not truth.eligible(labels):
        return None
    numbers = {source: float(value) for source, value in degrees.items()}
    return ranking.delta(closed, labels, numbers, "direct")["Delta"]


def rho_by_formula(pair) -> dict:
    """The supplement's expected accuracy of all reports of a source, copies included."""
    personal = pair.on.reliabilities
    counts = Counter(ser.source_str(report.source) for report in pair.on.A.system_input.reports)
    out = {name: F(personal[i], 1000) for i, name in enumerate(SOURCES)}
    for b in pair.habits.active:
        s, o = pair.habits.copier[b], pair.habits.original[b]
        share = F(pair.habits.K[b], pair.habits.L)
        out[SOURCES[s]] += 40 * share / counts[SOURCES[s]] * F(personal[o] - personal[s], 1000)
    return out


def by_hand_from_start(adapted, start) -> tuple:
    """(degrees of S-16F, anchor at the limit, last at the limit) from a start, the two iterations written out here on
    `System.step`."""
    found = checks.by_scan(adapted)
    facts = second.facts_of(found, adapted)
    names = (*adapted.sources, checks.CLASS_FACTS)

    def iterate(system, v):
        q = np.array(start, dtype=float)
        for _ in range(50_000):
            new, _pi = system.step(q, v)
            change = np.abs(new - q).max()
            q = new
            if change < 1e-12:
                return q, False
        return q, True

    def degrees(q):
        return {source: F(round(float(q[i]) * 10 ** 9), 10 ** 9) for i, source in enumerate(adapted.sources)}

    rules = [c for c in found if len(c.members) == 3 and all(member.report for member in c.members)]
    q, anchor_limit = iterate(second.System(rules, facts, names), np.ones(len(rules)))
    anchor = degrees(q)
    weight = {}
    for (s, t), (m, h) in sharing_second.agreements(adapted).items():
        if h:
            a = anchor[s] * anchor[t] + (1 - anchor[s]) * (1 - anchor[t])
            k = F(h, m + 2)
            weight[s, t] = float(min(F(1), (a / (1 - a)) / (k / (1 - k))))
    others = [c for c in found if len(c.members) == 2 or all(member.report for member in c.members)]
    v = np.array([weight[tuple(sorted(member.owner for member in c.members))]
                  if len(c.members) == 2 and c.holds else 1.0 for c in others])
    q, last_limit = iterate(second.System(others, facts, names), v)
    return degrees(q), anchor_limit, last_limit


# ------------------------------------------------------------------------------------------------ made-up records
def large_file() -> dict:
    return json.loads(LARGE_FILE.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _worlds_of_large() -> tuple:
    return tuple((f"v09/{name}", digest) for name, digest in large_file()["files"].items()
                 if name.startswith("worlds/"))


def made_code() -> dict:
    """The hashes of the files of worlds as the large tests name them, under the names of the records."""
    return dict(_worlds_of_large())


def made_column(n: int, passes=None, total: str = "0", squares: str | None = None) -> dict:
    return {"n": n, "sum": total, "squares": str(n) if squares is None else squares, "passes": passes}


def made_record(pool: str, number: int, n: int = 1000) -> dict:
    """A record of the form of a real one in which every line is met."""
    columns = experiments.COLUMNS
    if pool == "n1":
        conditions = {"N1": {"columns": {"G": made_column(n, False), "Delta": made_column(n)},
                             "at_limit": {"s16f": 0, "s14rf": 0}}}
    elif pool == "normal":
        conditions = {"N3": {"columns": {"G": made_column(n, False), "Delta": made_column(n)}},
                      "N7": {"columns": {"C2": made_column(n, False), "C4": made_column(n, False)}, "joint": False}}
    else:
        conditions = {
            "T": {"columns": {c: made_column(n, True) for c in columns["T"]}, "checked": n, "broken": 0},
            "N6": {"columns": {c: made_column(n, False) for c in columns["N6"]}, "checked": n, "broken": 0},
            "identities": {"checked": {name: n for name in experiments.IDENTITIES},
                           "broken": {name: 0 for name in experiments.IDENTITIES}},
            "examples": {"holds": {"weights": True, "one_check": True}, "found": {}},
            "differences": {"columns": {c: made_column(n) for c in columns["differences"]}},
            "start": {"columns": {c: made_column(n) for c in columns["start"]},
                      "moved": {name: 0 for name in pools.STARTS},
                      "at_limit": {name: {"anchor": 0, "last": 0} for name in pools.STARTS}},
            "limits": {"s16f": 0, "s14rf": 0}}
    return {"kind": "record", "trial": False, "pool": pool, "experiment": number, "N": n,
            "seeds": [number * n, (number + 1) * n - 1], "eligible": n, "dropped": 0,
            "slow_way_agrees": True if number == 0 else None, "setting": {"g": 2}, "versions": {"record": 1},
            "code_sha256": made_code(), "conditions": conditions, "seconds": 1.0, "seconds_by_step": {}}


@lru_cache(maxsize=1)
def _made_set() -> tuple:
    return tuple(made_record(pool, number) for pool in pools.POOLS for number in range(pools.EXPERIMENTS[pool]))


def made_set() -> list:
    """A complete set of made-up records; every record a copy that may be changed."""
    return [copy.deepcopy(record) for record in _made_set()]


def of_pool(records: list, pool: str) -> list:
    return [record for record in records if record["pool"] == pool]


def column(record: dict, condition: str, name: str) -> dict:
    return record["conditions"][condition]["columns"][name]


def judged(records: list, large: dict | None = None) -> dict:
    return judge.judge(records, large_file() if large is None else large, judge.large_sizes())


def failing(result: dict) -> list:
    return [(line["condition"], line["kind"], line["what"]) for line in result["lines"] if not line["ok"]]
