"""Own program for the recomputation of Tesaron v0.9, first way.

Everything here is written from the texts in the task folder only.
Standard library and NumPy.
"""
import math
import os
from fractions import Fraction
from itertools import permutations, product

import numpy as np

SOURCES = ["s%d" % i for i in range(8)]
SIDX = {s: i for i, s in enumerate(SOURCES)}
PROTOTYPES = (-2.0, 2.0)
SIGMA = 0.25
BANDWIDTH = 2.0 * SIGMA * SIGMA          # 0.125
MAX_STEPS = 50000
STOP = 1e-12


# ---------------------------------------------------------------- reading
def read_rows(path):
    with open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    return [line.split("\t") for line in text.split("\n") if line != ""]


def parse_atom(name):
    pred, rest = name.split("(")
    args = tuple(rest.rstrip(")").split(","))
    return pred, args


def read_world(folder):
    reports = []
    for rid, src, atom, pol in read_rows(os.path.join(folder, "reports")):
        if pol not in ("POS", "NEG") or src not in SIDX:
            raise ValueError("bad report row")
        reports.append((rid, src, parse_atom(atom), pol == "POS"))
    if len({r[0] for r in reports}) != len(reports):
        raise ValueError("report id twice")
    features = {}
    for _fid, ent, coord in read_rows(os.path.join(folder, "features")):
        features.setdefault(ent, []).append(float(coord))
    true_atoms = {parse_atom(r[0]) for r in read_rows(os.path.join(folder, "true_atoms"))}
    rel = {s: Fraction(v) for s, v in read_rows(os.path.join(folder, "reliabilities"))}
    return {"reports": reports, "features": features, "true": true_atoms, "rel": rel}


def read_pair(folder):
    head, *rows = read_rows(os.path.join(folder, "pairs.tsv"))
    if head != "pair low high active original copier c_num c_den".split():
        raise ValueError("pairs.tsv header")
    links = [dict(zip(head, r)) for r in rows]
    return (read_world(os.path.join(folder, "A")),
            read_world(os.path.join(folder, "B")), links)


# -------------------------------------------------------------- class fit
def class_fit(features):
    """PCM fit over all feature rows, memberships at the entity means.

    Returns {entity: (u for c0, u for c1)}; raises if the fit is unusable.
    """
    entities = sorted(features)
    x = np.array([[v] for e in entities for v in features[e]], dtype=np.float64)
    v = np.array([[PROTOTYPES[0]], [PROTOTYPES[1]]], dtype=np.float64)
    usable = False
    for _ in range(1000):
        d2 = (x - v.T) ** 2
        u = 1.0 / (1.0 + d2 / BANDWIDTH)
        w = u ** 2
        new = (w.T @ x) / w.sum(axis=0)[:, None]
        shift = float(np.max(np.abs(new - v)))
        v = new
        if shift < 1e-6:
            usable = True
            break
    if not usable or abs(v[1, 0] - v[0, 0]) < 2.0:
        raise RuntimeError("unusable class fit")
    out = {}
    for e in entities:
        mean = sum(features[e]) / len(features[e])
        out[e] = tuple(float(1.0 / (1.0 + (mean - v[k, 0]) ** 2 / BANDWIDTH)) for k in (0, 1))
    return out


# ----------------------------------------------------------------- checks
def build_checks(world):
    """List of checks. A check is (statements, holds); a statement is
    (row id, source, value) for a report and ("", "", value, entity) for a
    class fact (value: c1 true / false)."""
    facts = {}
    for e, us in class_fit(world["features"]).items():
        admitted = [k for k in (0, 1) if us[k] >= 0.7]
        if len(admitted) > 1:
            raise RuntimeError("entity with two admitted class facts")
        if admitted:
            facts[e] = ("", "", admitted[0] == 1, e)
    by_atom = {}
    for rid, src, atom, val in world["reports"]:
        by_atom.setdefault(atom, []).append((rid, src, val))
    checks = []
    for atom, sts in by_atom.items():                       # same-atom checks
        for i in range(len(sts)):
            for j in range(i + 1, len(sts)):
                if sts[i][1] == sts[j][1]:
                    raise RuntimeError("same-atom check inside one source")
                checks.append((tuple(sorted((sts[i], sts[j]))), sts[i][2] == sts[j][2]))
    entities = sorted(world["features"])
    for x in entities:
        for y in entities:
            if x == y:
                continue
            args = (x, y)
            if x in facts:                                  # r1 = r0 xor c1
                for h, p in product(by_atom.get(("r1", args), ()), by_atom.get(("r0", args), ())):
                    f = facts[x]
                    checks.append((tuple(sorted((h, p, f))), h[2] == (p[2] != f[2])))
            for h, p, q in product(by_atom.get(("r4", args), ()),   # r4 = r2 xor r3
                                   by_atom.get(("r2", args), ()),
                                   by_atom.get(("r3", args), ())):
                checks.append((tuple(sorted((h, p, q))), h[2] == (p[2] != q[2])))
    checks.sort(key=lambda c: c[0])
    return checks


def split_checks(checks):
    same, rules = [], []
    for c in checks:
        (same if len(c[0]) == 2 else rules).append(c)
    return same, rules


# -------------------------------------------------------------- estimator
def estimate(checks, weights=None, start=0.75, max_steps=MAX_STEPS, detail=False):
    """S-14F with optional weights {frozenset(two sources): float} on agreements.

    Returns (unrounded q of the eight sources and the facts, steps, at_limit).
    at_limit: the 50,000th step was done and still changed a value by >= 1e-12.
    """
    pairs = []       # (i, j, z, weight)
    triples = []     # (i, j, k, z)
    facts = {}       # entity -> [(i, j, z)] in the order of the checks
    for sts, holds in checks:
        z = 1.0 if holds else -1.0
        if len(sts) == 2:
            i, j = SIDX[sts[0][1]], SIDX[sts[1][1]]
            v = 1.0
            if holds and weights is not None:
                v = weights[frozenset((sts[0][1], sts[1][1]))]
            pairs.append((i, j, z, v))
        elif sts[0][0] == "":
            facts.setdefault(sts[0][3], []).append((SIDX[sts[1][1]], SIDX[sts[2][1]], z))
        else:
            triples.append(tuple(SIDX[s[1]] for s in sts) + (z,))

    nf = len(facts)
    flat = [(f, i, j, z) for f, key in enumerate(facts) for (i, j, z) in facts[key]]
    longest = max((len(v) for v in facts.values()), default=0)
    pos = np.full((longest, nf), len(flat), dtype=np.int64)     # index of the neutral 1.0
    counter = [0] * nf
    for n, (f, _i, _j, _z) in enumerate(flat):
        pos[counter[f], f] = n
        counter[f] += 1

    def col(rows, c, typ):
        return np.array([r[c] for r in rows], dtype=typ)

    Pi, Pj = col(pairs, 0, np.int64), col(pairs, 1, np.int64)
    Pz, Pv = col(pairs, 2, np.float64), col(pairs, 3, np.float64)
    T = [col(triples, c, np.int64) for c in range(3)]
    Tz = col(triples, 3, np.float64)
    Ff, Fi, Fj = col(flat, 0, np.int64), col(flat, 1, np.int64), col(flat, 2, np.int64)
    Fz = col(flat, 3, np.float64)

    owner = np.concatenate([Pi, Pj, T[0], T[1], T[2], Fi, Fj])
    ones3 = np.ones(3 * len(triples) + 2 * len(flat))
    vv = np.concatenate([Pv, Pv, ones3])
    members = [np.nonzero(owner == s)[0] for s in range(8)]
    below = [math.fsum(vv[m].tolist()) + 2.0 for m in members]

    q = np.full(8, float(start))
    qc = float(start)
    steps = 0
    trace = []
    while True:
        t = 2.0 * q - 1.0
        parts = []

        def w_single(me, P, z):
            # z=+1: (1-q)(1-P)/(1+tP); z=-1: (1-q)(1+P)/(1-tP)
            return (1.0 - q[me]) * (1.0 - z * P) / (1.0 + z * (t[me] * P))

        parts.append(w_single(Pi, t[Pj], Pz))
        parts.append(w_single(Pj, t[Pi], Pz))
        for a, b, c in ((0, 1, 2), (1, 0, 2), (2, 0, 1)):
            parts.append(w_single(T[a], t[T[b]] * t[T[c]], Tz))
        if nf:
            p = Fz * (t[Fi] * t[Fj])
            up = np.append(1.0 + p, 1.0)
            dn = np.append(1.0 - p, 1.0)
            R = np.ones(nf)
            W = np.ones(nf)
            for row in pos:
                R = R * up[row]
                W = W * dn[row]
            pi = (1.0 - qc) * W / ((1.0 - qc) * W + qc * R)
            pk = pi[Ff]
            for me, other in ((Fi, Fj), (Fj, Fi)):
                parts.append((1.0 - pk) * (1.0 - q[me]) * (1.0 - Fz * t[other]) / (1.0 + p)
                             + pk * (1.0 - q[me]) * (1.0 + Fz * t[other]) / (1.0 - p))
            new_qc = (math.fsum((1.0 - pi).tolist()) + 1.0) / (nf + 2)
        else:
            new_qc = 0.5
        good = vv * (1.0 - np.concatenate(parts))
        new = np.array([(math.fsum(good[m].tolist()) + 1.0) / below[s]
                        for s, m in enumerate(members)])
        steps += 1
        change = max(float(np.max(np.abs(new - q))), abs(new_qc - qc))
        q, qc = new, new_qc
        if detail:
            trace.append((q.copy(), qc))
        if change < STOP:
            limit = False
            break
        if steps >= max_steps:
            limit = True
            break
    if detail:
        return q, qc, steps, limit, trace
    return q, qc, steps, limit


def rounded(q):
    """Nearest integer to the binary64 product q * 1e9 (ties to even), over 1e9."""
    return {s: Fraction(round(float(q[i]) * 1e9), 10 ** 9) for i, s in enumerate(SOURCES)}


def agreement_counts(same):
    m, h = {}, {}
    for sts, holds in same:
        key = frozenset((sts[0][1], sts[1][1]))
        m[key] = m.get(key, 0) + 1
        h[key] = h.get(key, 0) + (1 if holds else 0)
    return m, h


def agreement_weights(same, anchor):
    m, h = agreement_counts(same)
    out = {}
    for key in m:
        if h[key] == 0:
            continue
        s, t = sorted(key)
        a = anchor[s] * anchor[t] + (1 - anchor[s]) * (1 - anchor[t])
        k = Fraction(h[key], m[key] + 2)
        out[key] = min(Fraction(1), (a / (1 - a)) / (k / (1 - k)))
    return out


def learn(world_a):
    checks = build_checks(world_a)
    same, rules = split_checks(checks)
    q, qc, steps_rf, lim_rf = estimate(rules)
    anchor = rounded(q)
    weights = agreement_weights(same, anchor)
    q2, qc2, steps_f, lim_f = estimate(checks, {k: float(v) for k, v in weights.items()})
    return {"s14rf": anchor, "s16f": rounded(q2),
            "steps": {"s14rf": steps_rf, "s16f": steps_f},
            "at_limit": {"s14rf": lim_rf, "s16f": lim_f},
            "weights": weights, "qc": (qc, qc2)}


# ------------------------------------------------- reference and accuracy
def reference(world_a, world_b, links):
    counts = []
    for w in (world_a, world_b):
        c = {s: 0 for s in SOURCES}
        for r in w["reports"]:
            c[r[1]] += 1
        counts.append(c)
    if counts[0] != counts[1] or world_a["rel"] != world_b["rel"]:
        raise RuntimeError("counts or reliabilities differ between A and B")
    r = world_a["rel"]
    rho = dict(r)
    for ln in links:
        if ln["active"] == "1":
            s, o = ln["copier"], ln["original"]
            c = Fraction(int(ln["c_num"]), int(ln["c_den"]))
            rho[s] = r[s] + Fraction(40) * c / counts[0][s] * (r[o] - r[s])
    return rho


def accuracies(world_b):
    n = {s: 0 for s in SOURCES}
    ok = {s: 0 for s in SOURCES}
    for _rid, src, atom, val in world_b["reports"]:
        n[src] += 1
        ok[src] += val == (atom in world_b["true"])
    return {s: Fraction(ok[s], n[s]) for s in SOURCES}


# ------------------------------------------------------- closure and scores
RULES = [  # head predicate, head value, class index or None, [(premise predicate, value)]
    ("r1", True, 0, (("r0", True),)),
    ("r1", False, 0, (("r0", False),)),
    ("r1", False, 1, (("r0", True),)),
    ("r1", True, 1, (("r0", False),)),
    ("r4", False, None, (("r2", False), ("r3", False))),
    ("r4", True, None, (("r2", False), ("r3", True))),
    ("r4", True, None, (("r2", True), ("r3", False))),
    ("r4", False, None, (("r2", True), ("r3", True))),
]


def closure(world_b):
    """Signed relation claims of B with their supports.

    direct[(atom, value)] = set of sources; derived[(atom, value)] = list of
    (membership or None, [premise claims])."""
    u = class_fit(world_b["features"])
    direct = {}
    for _rid, src, atom, val in world_b["reports"]:
        direct.setdefault((atom, val), set()).add(SIDX[src])
    derived = {}
    ents = sorted(world_b["features"])
    for x in ents:
        for y in ents:
            if x == y:
                continue
            for hp, hv, cls, prem in RULES:
                claims = [((p, (x, y)), v) for p, v in prem]
                if all(c in direct for c in claims):
                    member = None
                    if cls is not None:
                        member = u[x][cls]
                        if not member > 0:
                            continue
                    derived.setdefault(((hp, (x, y)), hv), []).append((member, claims))
    return direct, derived, u


class Scorer:
    """Exact AUCs of OR and D in B for vectors of degrees."""

    def __init__(self, world_b):
        self.direct, self.derived, self.u = closure(world_b)
        true = world_b["true"]
        self.or_claims = sorted(self.direct)
        self.d_claims = sorted(c for c in self.derived if c not in self.direct)
        self.claims = self.or_claims + self.d_claims
        lab = np.array([c[1] == (c[0] in true) for c in self.claims], dtype=bool)
        n = len(self.or_claims)
        idx = np.arange(len(self.claims))
        self.groups = {
            "OR": (idx[lab & (idx < n)], idx[~lab & (idx < n)]),
            "D": (idx[lab & (idx >= n)], idx[~lab & (idx >= n)]),
        }
        self.eligible = all(len(p) > 0 and len(m) > 0 for p, m in self.groups.values())
        self.member_values = sorted({v for us in self.u.values() for v in us})

    def twice_wins(self, degrees, perms):
        """degrees: list of eight floats. perms: (n, 8) ints; source s gets
        degrees[perms[row, s]]. Returns {group: integer array of 2*wins+ties}."""
        values = sorted(set(degrees) | set(self.member_values))
        level = {v: k for k, v in enumerate(values)}
        dl = np.array([level[d] for d in degrees], dtype=np.uint8)
        L = dl[perms]                                   # (n, 8) level of every source
        n = len(perms)
        direct_score = {}
        for c, srcs in self.direct.items():
            srcs = sorted(srcs)
            col = L[:, srcs[0]]
            for s in srcs[1:]:
                col = np.maximum(col, L[:, s])
            direct_score[c] = col
        S = np.empty((len(self.claims), n), dtype=np.uint8)
        for row, c in enumerate(self.claims):
            best = direct_score.get(c)
            for member, prem in self.derived.get(c, ()):
                val = direct_score[prem[0]]
                for p in prem[1:]:
                    val = np.minimum(val, direct_score[p])
                if member is not None:
                    val = np.minimum(val, np.uint8(level[member]))
                best = val if best is None else np.maximum(best, val)
            S[row] = best
        out = {}
        for g, (pos, neg) in self.groups.items():
            sp, sn = S[pos], S[neg]
            total = np.zeros(n, dtype=np.int64)
            lower = np.zeros(n, dtype=np.int64)          # negatives below the level
            for k in range(len(values)):
                cp = np.count_nonzero(sp == k, axis=0)
                cn = np.count_nonzero(sn == k, axis=0)
                total += cp * (2 * lower + cn)
                lower += cn
            out[g] = total
        return out

    def auc(self, degrees):
        w = self.twice_wins(degrees, np.arange(8)[None, :])
        return {g: Fraction(int(w[g][0]), 2 * len(p) * len(m)) for g, (p, m) in self.groups.items()}

    def m_and_delta(self, degrees):
        own = self.auc(degrees)
        M = (own["OR"] + own["D"]) / 2
        sums = {g: 0 for g in self.groups}
        for start in range(0, len(ALL_PERMS), 5040):
            w = self.twice_wins(degrees, ALL_PERMS[start:start + 5040])
            for g in sums:
                sums[g] += int(w[g].sum())
        mean = sum(Fraction(sums[g], 2 * len(p) * len(m) * len(ALL_PERMS))
                   for g, (p, m) in self.groups.items()) / 2
        return M, M - mean, own


ALL_PERMS = np.array(list(permutations(range(8))), dtype=np.int64)
assert len(ALL_PERMS) == 40320


def as_floats(deg):
    """Nearest binary64 of every degree, in the order of the sources."""
    return [float(Fraction(deg[s])) for s in SOURCES]


def g_measure(floats, acc):
    total = Fraction(0)
    for i in range(8):
        for j in range(i + 1, 8):
            sg = (floats[i] > floats[j]) - (floats[i] < floats[j])
            total += sg * (acc[SOURCES[i]] - acc[SOURCES[j]])
    return total / 28


def fs(x):
    x = Fraction(x)
    return str(x.numerator) if x.denominator == 1 else "%d/%d" % (x.numerator, x.denominator)


def fd(d):
    return {k: fs(v) for k, v in d.items()}


ARMS = ("s14rf", "s16f", "rho")


def measures(scorer, acc, deg):
    """G, M, Delta of the arms, C2 and C4 from degrees {arm: {source: Fraction}}."""
    G, M, D, parts = {}, {}, {}, {}
    for arm in ARMS:
        f = as_floats(deg[arm])
        G[arm] = g_measure(f, acc)
        M[arm], D[arm], parts[arm] = scorer.m_and_delta(f)
    return {"G": G, "M": M, "Delta": D, "auc": parts,
            "C2": G["s16f"] - G["rho"] / 2, "C4": D["s16f"] - D["rho"] / 2}
