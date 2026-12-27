"""Second way for part 1. Standard library only, nothing imported from core.py.

Learning by the local tests of WORLD_SPEC 9.2 (parity of each arrangement), statements of B from the arrangements
(WORLD_SPEC 4.3, 7.9), scores as ranks of exact fractions, and the mean over all assignments statement by statement:
the mean credit of a (correct, wrong) pair depends only on which sources stand in the two scores.
Compares with scratch/part1_candidate.json (or PAIRS.json).
"""
import json
import os
import sys
import time
from collections import Counter
from fractions import Fraction as F
from itertools import permutations

HERE = os.path.dirname(os.path.abspath(__file__))
TAB = os.path.join(HERE, "..", "..", "inputs", "part1_tables")
PAIRS = [(i, j) for i in range(8) for j in range(i + 1, 8)]


def rows(*p):
    with open(os.path.join(TAB, *p), encoding="utf-8") as f:
        return [l.rstrip("\n").split("\t") for l in f]


def observed(folder):
    """0 or 1 for every entity: the prototype nearer to the mean of its rows."""
    acc = {}
    for _, e, x in rows(folder, "features"):
        acc.setdefault(e, []).append(F(x))
    return {e: int(sum(v) > 0) for e, v in acc.items()}


def world(folder):
    by = {}
    count = Counter()
    for _, s, atom, pol in rows(folder, "reports"):
        s = int(s[1])
        count[s] += 1
        by.setdefault(atom[2:], {}).setdefault(atom[:2], []).append((s, pol == "POS"))
    return by, count, {r[0] for r in rows(folder, "true_atoms")}


def degrees(folder, with_rules):
    by, n, _ = world(folder)
    obs = observed(folder)
    c = Counter()
    for args, t in by.items():
        for reps in t.values():
            assert len(reps) <= 2
            if len(reps) == 2 and reps[0][1] != reps[1][1]:
                c[reps[0][0]] += 1
                c[reps[1][0]] += 1
        if not with_rules:
            continue
        if "r0" in t or "r1" in t:
            (i, v0), (h, v1) = t["r0"][0], t["r1"][0]
            if v1 != (v0 != bool(obs[args[1:4]])):
                c[i] += 1
                c[h] += 1
        if "r3" in t or "r4" in t:
            (i, v2), (j, v3), (h, v4) = t["r2"][0], t["r3"][0], t["r4"][0]
            assert len(t["r2"]) == 1
            if v4 != (v2 != v3):
                for s in (i, j, h):
                    c[s] += 1
    return [F(n[s] - c[s] + 1, n[s] + 2) for s in range(8)]


def statements(folder):
    """Counters of forms; a form is a sorted tuple of source tuples (max of mins), or 'far0'/'far1'."""
    by, n, true = world(folder)
    obs = observed(folder)
    good = Counter()
    out = {("OR", True): Counter(), ("OR", False): Counter(), ("D", True): Counter(), ("D", False): Counter()}
    for args, t in by.items():
        derived = {}
        if "r0" in t:
            (i, v0), = t["r0"]
            near = v0 != bool(obs[args[1:4]])
            derived[("r1", near)] = (i,)
            derived[("r1", not near)] = "far%d" % obs[args[1:4]]
        if "r2" in t and "r3" in t:
            (i, v2), = t["r2"]
            (j, v3), = t["r3"]
            derived[("r4", v2 != v3)] = tuple(sorted((i, j)))
        said = {}
        for p, reps in t.items():
            for s, v in reps:
                good[s] += v == ((p + args) in true)
                said.setdefault((p, v), set()).add((s,))
        for key, ways in said.items():
            d = derived.pop(key, None)
            if d is not None and not isinstance(d, str):  # a far score never exceeds a report degree (asserted below)
                ways = ways | {d}
            out["OR", key[1] == ((key[0] + args) in true)][tuple(sorted(ways))] += 1
        for key, d in derived.items():
            out["D", key[1] == ((key[0] + args) in true)][d if isinstance(d, str) else (d,)] += 1
    return out, [F(good[s], n[s]) for s in range(8)]


def fit_far(folder):
    xs = [float(r[2]) for r in rows(folder, "features")]
    c = [-2.0, 2.0]
    while True:
        new = []
        for v in c:
            num = den = 0.0
            for x in xs:
                u = 1 / (1 + (x - v) ** 2 / 0.125)
                num += u * u * x
                den += u * u
            new.append(num / den)
        gap = max(abs(new[0] - c[0]), abs(new[1] - c[1]))
        c = new
        if gap < 1e-6:
            break
    return 1 / (1 + (-2.0 - c[1]) ** 2 / 0.125), 1 / (1 + (2.0 - c[0]) ** 2 / 0.125)


def m_values(out, degs, far, all_perms):
    """Exact M for the identity (first) and the mean over all assignments, by ranks."""
    order = sorted(set(degs))
    assert all(max(far) < float(d) < 0.999 for d in degs)
    rank = [order.index(d) + 1 for d in degs]
    f = {"far0": -1 if far[0] < far[1] else 0, "far1": -1 if far[1] < far[0] else 0}
    parts = []
    for comp in ("OR", "D"):
        forms = {}
        for lab in (True, False):
            for form, k in out[comp, lab].items():
                forms.setdefault(form, [0, 0])[0 if lab else 1] += k
        const = [(f[x], v) for x, v in forms.items() if isinstance(x, str)]
        single = [(x[0][0], v) for x, v in forms.items() if not isinstance(x, str) and len(x) == 1 and len(x[0]) == 1]
        rest = [(x, v) for x, v in forms.items() if not isinstance(x, str) and not (len(x) == 1 and len(x[0]) == 1)]
        P = sum(v[0] for v in forms.values())
        N = sum(v[1] for v in forms.values())
        total = own = 0
        first = True
        for p in (permutations(rank) if all_perms else [tuple(rank)]):
            pos = [0] * 10
            neg = [0] * 10
            for r, v in const:
                pos[r + 1] += v[0]
                neg[r + 1] += v[1]
            for s, v in single:
                pos[p[s] + 1] += v[0]
                neg[p[s] + 1] += v[1]
            for x, v in rest:
                r = 0
                for way in x:
                    m = p[way[0]] if len(way) == 1 else (p[way[0]] if p[way[0]] < p[way[1]] else p[way[1]])
                    if m > r:
                        r = m
                pos[r + 1] += v[0]
                neg[r + 1] += v[1]
            below = credit = 0
            for a, b in zip(pos, neg):
                credit += a * (2 * below + b)
                below += b
            assert below == N
            total += credit
            if first:
                own, first = credit, False
        parts.append((F(own, 2 * P * N), F(total, 2 * P * N * (40320 if all_perms else 1))))
    return (parts[0][0] + parts[1][0]) / 2, (parts[0][1] + parts[1][1]) / 2


def g(d, a):
    s = F(0)
    for i, j in PAIRS:
        if d[i] > d[j]:
            s += a[i] - a[j]
        elif d[i] < d[j]:
            s += a[j] - a[i]
    return s / 28


if __name__ == "__main__":
    name = sys.argv[1]
    with open(os.path.join(HERE, "..", name), encoding="utf-8") as fh:
        given = json.load(fh)
    assert list(given) == [str(i) for i in range(0, 1000, 50)]
    bad = 0
    for i in range(0, 1000, 50):
        t0 = time.time()
        fo = "pair_%04d" % i
        A, B = os.path.join(fo, "A"), os.path.join(fo, "B")
        out, acc = statements(B)
        elig = all(sum(c.values()) > 0 for c in out.values())
        mine = {"eligible": elig}
        if elig:
            r = [F(x[1]) for x in sorted(rows(B, "reliabilities"))]
            L, Z = degrees(A, True), degrees(A, False)
            far = fit_far(B)
            ml, al = m_values(out, L, far, True)
            mr, ar = m_values(out, r, far, True)
            nm = lambda v: {"s%d" % k: str(x) for k, x in enumerate(v)}
            gl, g0, gr = g(L, acc), g(Z, acc), g(r, acc)
            mine.update({"L": nm(L), "no_rules": nm(Z), "accuracy": nm(acc), "G_L": str(gl), "G_0": str(g0),
                         "G_r": str(gr), "M_L": str(ml), "M_r": str(mr), "Delta_L": str(ml - al),
                         "Delta_r": str(mr - ar), "C2": str(gl - gr / 2), "C4": str(ml - al - (mr - ar) / 2),
                         "K": str(gl - g0)})
            # exact arithmetic ties the two far memberships: Delta must not move, M may
            m2l, a2l = m_values(out, L, (far[0], far[0]), True)
            tie = "same" if m2l == ml else "M moves"
            assert m2l - a2l == ml - al
        diff = [k for k in set(mine) | set(given[str(i)]) if mine.get(k) != given[str(i)].get(k)]
        bad += bool(diff)
        print("pair", i, "differences:", diff or "none", "| exact far tie:", tie if elig else "-",
              "| %.0f s" % (time.time() - t0), flush=True)
    print("pairs with a difference:", bad)
