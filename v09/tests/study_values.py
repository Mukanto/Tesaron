"""Every value of a record computed again for the tests of the driver (no test of its own).

The degrees come from the second ways of the estimators, the references from the second generator, the AUCs from a loop
of this file, Delta from the frozen enumeration of all 8! assignments and Delta_P from an enumeration of this file over
the 384 assignments that keep the source pairs together.
"""

from __future__ import annotations

import bisect
import itertools
from fractions import Fraction

from study_common import NAMESPACE, PREFIX, learned

import locate  # noqa: F401

from counting.learn import learn as counting_learn
from course import record, schedule
from course.text import decode
from facts import learn as facts_learn
from finding import values
from second import generator
from sharing import learn as sharing_learn

from evaluation import as_adapted, forms, ranking, scoring
from tesaron.enums import Channel
from worldgen import adapter

__all__ = ["check_values", "second_of"]

F = Fraction
CLOSE = 1e-8


def second_of(one: dict) -> dict:
    """What the second generator gives of the pair of a record: a rehearsal pair or a pair of "v09-code7/"."""
    seed = int(one["seed"])
    if one["mod"] == schedule.REHEARSAL_MODE:
        return generator.tables(seed, "diagnostic", "v09-rehearsal/", (775,) * 8)
    return generator.tables(seed, NAMESPACE, PREFIX)


def _auc(yes: list, no: list) -> Fraction:
    no = sorted(no)
    return F(sum(bisect.bisect_left(no, v) + bisect.bisect_right(no, v) for v in yes), 2 * len(yes) * len(no))


def _references(second: dict, version: str) -> dict:
    rows = [line.split("\t") for line in second["private"]["sources.tsv"].decode().splitlines()]
    column = rows[0].index(f"{version}_num")
    return {row[0]: F(int(row[column]), int(row[column + 1])) for row in rows[1:]}


def _delta_p(closed, labels: dict, numbers: dict, blocks: list) -> dict:
    names = sorted(numbers)
    totals, count = {"OR": F(0), "D": F(0)}, 0
    keys = {part: ([k for k in closed.statements if k[0] == part and labels[k]],
                   [k for k in closed.statements if k[0] == part and not labels[k]]) for part in totals}
    for order in itertools.permutations(range(4)):
        for swaps in itertools.product((0, 1), repeat=4):
            moved = {}
            for block, (other, swap) in enumerate(zip(order, swaps)):
                for member in (0, 1):
                    moved[names[blocks[block][member]]] = numbers[names[blocks[other][member ^ swap]]]
            scores = forms.evaluate(closed, moved)
            count += 1
            for part, (yes, no) in keys.items():
                totals[part] += _auc([scores[k] for k in yes], [scores[k] for k in no])
    return {part: total / count for part, total in totals.items()}


def check_values(case, one: dict, made) -> None:
    second = second_of(one)
    for version in ("on", "off"):
        with case.subTest(version=version):
            _check_version(case, one, one[version], getattr(made, version), second, version)


def _check_version(case, one: dict, found: dict, pair, second: dict, version: str) -> None:
    A, B = as_adapted(pair.A.system_input), as_adapted(pair.B.system_input)
    sources = sorted(A.sources)
    degrees = {arm: {s: decode(v) for s, v in of.items()} for arm, of in found["degrees"].items()}

    # the degrees
    learners = ((values.FACT_ESTIMATORS, facts_learn.learn), (values.COUNTING_ESTIMATORS, counting_learn),
                (values.SHARING_ESTIMATORS, sharing_learn.learn))
    for names, learn in learners:
        for name in names:
            other = learn(A, name, "fast")
            theirs = other.degrees if hasattr(other, "degrees") else other.values
            case.assertTrue(all(abs(degrees[name][s] - theirs[s]) <= CLOSE for s in sources), name)
    reports = {s: sum(r.source == s for r in A.reports) for s in sources}
    own = {s: F(pair.reliabilities[i], 1000) for i, s in enumerate(adapter.SOURCES)}
    case.assertEqual(degrees["own"], own)
    case.assertEqual(degrees["rho"], _references(second, version))
    case.assertEqual(degrees["count"], {s: F(n, n + 1) for s, n in reports.items()})
    middle = sorted(float(v) for v in degrees["s16f"].values())[3:5]
    case.assertEqual(degrees["equal"], {s: sum(middle) / 2 for s in sources})
    case.assertEqual(one["reports"], reports)

    # the accuracies of B
    true = {adapter.atom(a) for a in pair.B.scoring_data.true_atoms}
    right = {s: [(r.polarity is Channel.POS) == (r.atom in true) for r in B.reports if r.source == s] for s in sources}
    accuracy = {s: F(sum(v), len(v)) for s, v in right.items()}
    case.assertEqual({s: F(v) for s, v in found["accuracies"].items()}, accuracy)

    # G, M, Delta and Delta_P
    closed = forms.build(B)
    blocks = second["pairs"]
    G, delta, delta_p = {}, {}, {}
    labels = None
    for arm, of in degrees.items():
        numbers = {s: float(v) for s, v in of.items()}
        total = sum(((numbers[i] > numbers[j]) - (numbers[i] < numbers[j])) * (accuracy[i] - accuracy[j])
                    for i, j in itertools.combinations(sources, 2))
        G[arm] = total / 28
        statements = (scoring.general(B, numbers) if arm in record.DELTA_P_ARMS  # the other scorer, where it matters
                      else forms.evaluate(closed, numbers))
        labels = {key: (key[1] is Channel.POS) == (key[2] in true) for key in statements}
        labels.update({("OC", *claim): (claim[0] is Channel.POS) == (claim[1] in true)
                       for claim in forms.class_memberships(B)})
        auc = {}
        for part in ("OR", "D"):
            yes = [v for k, v in statements.items() if k[0] == part and labels[k]]
            no = [v for k, v in statements.items() if k[0] == part and not labels[k]]
            auc[part] = _auc(yes, no)
            case.assertEqual(found["counts"][part], [len(yes), len(no)])
        m = (auc["OR"] + auc["D"]) / 2
        direct = ranking.delta(closed, labels, numbers, "direct")
        delta[arm] = direct["Delta"]
        case.assertEqual((F(found["G"][arm]), F(found["M"][arm])), (G[arm], m), arm)
        mine = {k: F(v) for k, v in found["delta"][arm].items() if k != "method"}
        case.assertEqual((mine["auc_or"], mine["auc_d"], mine["M"]), (auc["OR"], auc["D"], m), arm)
        case.assertEqual(mine, {k: v for k, v in direct.items() if k != "method"}, arm)
        if arm in record.DELTA_P_ARMS:
            means = _delta_p(closed, labels, numbers, blocks)
            mean_m = (means["OR"] + means["D"]) / 2
            delta_p[arm] = m - mean_m
            case.assertEqual({k: F(v) for k, v in found["delta_p"][arm].items()},
                             {"mean_or": means["OR"], "mean_d": means["D"], "mean_m": mean_m,
                              "delta_or": auc["OR"] - means["OR"], "delta_d": auc["D"] - means["D"],
                              "Delta": delta_p[arm]}, arm)
    case.assertEqual(F(found["C2"]), G["s16f"] - G["rho"] / 2)
    case.assertEqual(F(found["C4"]), delta["s16f"] - delta["rho"] / 2)
    case.assertEqual(F(found["C4_P"]), delta_p["s16f"] - delta_p["rho"] / 2)

    _check_pairs(case, found, pair.A.system_input, A, degrees["s14rf"], second)
    memberships = [v for v in forms.class_memberships(B).values() if forms.is_weak(v)]
    case.assertEqual(found["below_low"], sum(any(float(d) < v for v in memberships) for d in degrees["s16f"].values()))
    _, results = learned(pair.A.system_input)
    case.assertEqual(found["steps"], {name: getattr(results[name], "steps", None) for name in values.LEARNED})
    case.assertEqual(found["at_limit"], {name: getattr(results[name], "at_limit", None) for name in values.LEARNED})


def _check_pairs(case, found: dict, system_input, A, anchor: dict, second: dict) -> None:
    """m, h and the weights of every source pair from the reports, the copiers and shares from the second generator."""
    by_atom: dict = {}
    for r in A.reports:
        by_atom.setdefault(r.atom, []).append((r.source, r.polarity))
    tally: dict = {}
    for reports in by_atom.values():
        if len(reports) == 2:
            (s, one), (t, other) = sorted(reports, key=lambda x: x[0])
            m, h = tally.get((s, t), (0, 0))
            tally[s, t] = (m + 1, h + (one is other))
    habits = {tuple(sorted((f"s{i}", f"s{j}"))): b for b, (i, j) in enumerate(second["pairs"])}
    _, results = learned(system_input)
    others = {name: {p.sources: p.weight for p in results[name].pairs} for name in ("s16", "s17")}
    case.assertEqual([tuple(e["sources"]) for e in found["source_pairs"]], sorted(tally))
    total = F(0)
    for e in found["source_pairs"]:
        s, t = sources = tuple(e["sources"])
        m, h = tally[sources]
        case.assertEqual((e["m"], e["h"]), (m, h))
        a = anchor[s] * anchor[t] + (1 - anchor[s]) * (1 - anchor[t])
        k = F(h, m + 2)
        case.assertEqual(decode(e["weight"]), min(F(1), (a / (1 - a)) / (k / (1 - k))) if h else None)
        case.assertEqual(decode(e["others"]["s16"]), others["s16"][sources])
        case.assertAlmostEqual(decode(e["others"]["s17"]), others["s17"][sources], delta=CLOSE)
        b = habits[sources]
        if b in second["habits"]:
            _, copier, K = second["habits"][b]
            share = F(K, 2**64 - 1)
            total += share
            case.assertEqual((e["copier"], F(e["c"])), (f"s{copier}", share))
        else:
            case.assertEqual((e["copier"], e["c"]), (None, None))
    case.assertEqual(F(found["copy_sum"]), total)
