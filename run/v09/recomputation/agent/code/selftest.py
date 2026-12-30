"""Checks of core.py: the examples by hand of the texts, and the second way.

usage: selftest.py hand | pairs [full]
"""
import json
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as Fr
from itertools import permutations

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
import second

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TABLES = os.path.join(ROOT, "inputs", "part1_tables")


def near(x, y, tol=1e-14):
    return abs(x - float(y)) <= tol


def hand():
    F = ("", "", True, "e00")

    def st(rid, s):
        return (rid, "s%d" % s, True)

    # ESTIMATOR_S16F section 3
    for second_holds, want, wc in ((True, (Fr(19, 28), Fr(13, 21), Fr(13, 21)), Fr(53, 84)),
                                   (False, (Fr(3, 5), Fr(3, 5), Fr(8, 15)), Fr(7, 12))):
        ch = [((F, st("R0", 0), st("R1", 1)), True), ((F, st("R2", 0), st("R3", 2)), second_holds)]
        *_x, tr = core.estimate(ch, max_steps=1, detail=True)
        q, qc = tr[0]
        assert all(near(q[i], w) for i, w in enumerate(want)) and near(qc, wc), (q, qc)
        assert all(near(q[i], Fr(1, 2)) for i in range(3, 8))
    # PREREG section 6: six agreements and one disagreement added, anchors 3/4 and 1/2
    ch = [((F, st("R0", 0), st("R1", 1)), True), ((F, st("R2", 0), st("R3", 2)), True)]
    same = [((st("S%d" % n, 0), st("T%d" % n, 1)), n < 6) for n in range(7)]
    anchor = {s: Fr(3, 4) for s in core.SOURCES}
    anchor["s1"] = Fr(1, 2)
    v = core.agreement_weights(same, anchor)
    assert v == {frozenset(("s0", "s1")): Fr(1, 2)}, v
    *_x, tr = core.estimate(ch + same, {k: float(x) for k, x in v.items()}, max_steps=1, detail=True)
    q, qc = tr[0]
    for got, want in zip((q[0], q[1], q[2], qc), (Fr(207, 280), Fr(177, 245), Fr(13, 21), Fr(53, 84))):
        assert near(got, want), (got, want)
    # table of weights in ESTIMATORS_v0.9 section 4, m = 20
    for qq, h, want in ((Fr(3, 4), 13, 1), (Fr(3, 4), 16, Fr(5, 8)), (Fr(3, 4), 18, Fr(10, 27)),
                        (Fr(3, 4), 20, Fr(1, 6)), (Fr(9, 10), 18, 1), (Fr(9, 10), 20, Fr(41, 90))):
        sm = [((st("S%d" % n, 0), st("T%d" % n, 1)), n < h) for n in range(20)]
        assert list(core.agreement_weights(sm, {s: qq for s in core.SOURCES}).values()) == [want]
    # one step of ESTIMATORS_v0.9 section 4: six agreements and a three-report check
    tri = [((st("U0", 0), st("U1", 1), st("U2", 2)), True)]
    six = [((st("S%d" % n, 0), st("T%d" % n, 1)), True) for n in range(6)]
    *_x, tr = core.estimate(tri + six, None, max_steps=1, detail=True)
    assert near(tr[0][0][0], Fr(217, 270))
    vv = core.agreement_weights(six, {s: Fr(3, 4) for s in core.SOURCES})
    *_x, tr = core.estimate(tri + six, {k: float(x) for k, x in vv.items()}, max_steps=1, detail=True)
    assert near(tr[0][0][0], Fr(29, 38))
    # example of ESTIMATORS_v0.8 (one fact in one check: S-14F is S-14): first step and the end
    ex = [((st("A0", 0), st("A1", 1), st("A2", 2)), False), ((F, st("B0", 0), st("B1", 1)), True),
          ((st("C0", 0), st("C1", 2)), True)]
    *_x, tr = core.estimate(ex, max_steps=1, detail=True)
    q, qc = tr[0]
    for got, want in zip((q[0], q[1], q[2], qc), (Fr(709, 1050), Fr(13, 21), Fr(89, 140), Fr(11, 18))):
        assert near(got, want), (got, want)
    q, qc, steps, lim = core.estimate(ex)
    assert steps == 99 and not lim and set(core.rounded(q).values()) == {Fr(1, 2)}, (steps, q)
    # supplement section 11: rho of a copier
    wa = {"reports": [("x%d" % n, "s3", None, True) for n in range(136)], "rel": {"s0": Fr(9, 10), "s3": Fr(3, 5)}}
    for s in core.SOURCES:
        wa["rel"].setdefault(s, Fr(7, 10))
        if s != "s3":
            wa["reports"].append((s, s, None, True))
    L = 18446744073709551615 // 3
    rho = core.reference(wa, wa, [{"active": "1", "copier": "s3", "original": "s0",
                                   "c_num": str(L), "c_den": "18446744073709551615"}])
    assert rho["s3"] == Fr(107, 170) and rho["s0"] == Fr(9, 10)
    # equal degrees: G = Delta = 0; reversed order: G changes its sign
    print("examples by hand: all as in the texts")


def compare(args):
    index, full = args
    folder = os.path.join(TABLES, "pair_%04d" % index)
    A, B, links = core.read_pair(folder)
    out = {"index": index}
    # raw tables, read again by the second way
    ra = second.table(os.path.join(folder, "A", "reports"))
    rb = second.table(os.path.join(folder, "B", "reports"))
    ua = second.fit(second.table(os.path.join(folder, "A", "features")))
    ub = second.fit(second.table(os.path.join(folder, "B", "features")))
    tb = {r[0] for r in second.table(os.path.join(folder, "B", "true_atoms"))}
    # structure of the world as the texts describe it
    checks = core.build_checks(A)
    same, rules = core.split_checks(checks)
    n_all = {s: 0 for s in core.SOURCES}
    n_rule = dict(n_all)
    for c in checks:
        for x in c[0]:
            if x[0]:
                n_all[x[1]] += 1
                n_rule[x[1]] += len(c[0]) == 3
    assert set(n_all.values()) == {131} and set(n_rule.values()) == {91}
    m, _h = core.agreement_counts(same)
    assert sorted(m.values()) == [40] * 4
    assert {frozenset((l["low"], l["high"])) for l in links} == set(m)
    per_fact = {}
    for c in rules:
        if c[0][0][0] == "":
            per_fact[c[0][0][3]] = per_fact.get(c[0][0][3], 0) + 1
    assert set(per_fact.values()) == {14} and len(per_fact) == 8
    # truth obeys the rules
    for w in (A, B):
        for x in w["features"]:
            c1 = ("c1", (x,)) in w["true"]
            assert c1 != (("c0", (x,)) in w["true"])
            for y in w["features"]:
                if x != y:
                    r = [("r%d" % k, (x, y)) in w["true"] for k in range(5)]
                    assert r[1] == (r[0] != c1) and r[4] == (r[2] != r[3])
    # learning
    L = core.learn(A)
    pairs, facts, triples = second.find_checks(ra, ua)
    assert len(pairs) == len(same) and sum(map(len, facts.values())) + len(triples) == len(rules)
    q1, _c, st1 = second.learn2([], facts, triples)
    w2 = second.weights2(pairs, L["s14rf"])
    assert w2 == L["weights"]
    q2, _c, st2 = second.learn2(pairs, facts, triples, {k: float(v) for k, v in w2.items()})
    out["max_diff"] = {"s14rf": max(abs(q1[s] - float(L["s14rf"][s])) for s in q1),
                       "s16f": max(abs(q2[s] - float(L["s16f"][s])) for s in q2)}
    out["steps_core"], out["steps_second"] = L["steps"], [st1, st2]
    # accuracies
    acc = core.accuracies(B)
    for s in acc:
        mine = [(r[3] == "POS") == (r[2] in tb) for r in rb if r[1] == s]
        assert acc[s] == Fr(sum(mine), len(mine))
    # scoring
    sc = core.Scorer(B)
    um = {e: list(v) for e, v in sc.u.items()}
    out["membership_diff"] = max(abs(a - b) for e in ub for a, b in zip(ub[e], um[e]))
    base, der = second.chain(rb, um)              # with the memberships of core
    groups = second.split_or_d(base, der, tb)
    assert {g: (len(p), len(n)) for g, (p, n) in groups.items()} == \
           {g: (len(p), len(n)) for g, (p, n) in sc.groups.items()}
    rho = core.reference(A, B, links)
    deg = {"s14rf": L["s14rf"], "s16f": L["s16f"], "rho": rho}
    res = core.measures(sc, acc, deg)
    rng = random.Random(index)
    perms = list(permutations(range(8)))
    todo = perms if full else rng.sample(perms, 150)
    rows = core.np.array(todo)
    for arm in core.ARMS:
        f = core.as_floats(deg[arm])
        d = {s: f[i] for i, s in enumerate(core.SOURCES)}
        assert second.m_value(base, der, groups, d) == res["M"][arm]
        fast = sc.twice_wins(f, rows)
        size = {g: 2 * len(p) * len(n) for g, (p, n) in sc.groups.items()}
        total = Fr(0)
        for n, p in enumerate(todo):
            slow = second.m_value(base, der, groups, {s: f[p[i]] for i, s in enumerate(core.SOURCES)})
            assert slow == sum(Fr(int(fast[g][n]), size[g]) for g in size) / 2
            total += slow
        if full:
            assert res["M"][arm] - total / 40320 == res["Delta"][arm]
        g = sum((d[s] > d[t]) * (acc[s] - acc[t]) for s in d for t in d) / 28
        assert g == res["G"][arm]
        # controls: equal degrees, reversed order
        inv = [-x for x in f]
        assert core.g_measure(inv, acc) == -res["G"][arm]
    eq = core.Scorer.m_and_delta(sc, [0.75] * 8)
    assert eq[1] == 0
    out["ok"] = True
    return out


if __name__ == "__main__":
    if sys.argv[1] == "hand":
        hand()
    else:
        full = sys.argv[2:] == ["full"]
        idx = [0, 350, 700, 950] if full else list(range(0, 1000, 50))
        with ProcessPoolExecutor(4) as ex:
            res = list(ex.map(compare, [(i, full) for i in idx]))
        with open(os.path.join(ROOT, "output", "scratch", "selftest_%s.json" % ("full" if full else "sample")), "w") as fh:
            json.dump(res, fh, indent=1)
        print("pairs compared:", len(res), "all ok:", all(r["ok"] for r in res))
        print("largest difference of a degree:", max(max(r["max_diff"].values()) for r in res))
        print("largest difference of a membership:", max(r["membership_diff"] for r in res))
        print("steps equal in both ways:", sum(list(r["steps_core"].values()) == r["steps_second"] for r in res))
