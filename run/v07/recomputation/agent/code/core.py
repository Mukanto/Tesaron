"""Own implementation of the quantities of PREREG v0.7 section 4, written from the texts only.

Signed facts are tuples (sign, pred, args) with sign +1 (POS) or -1 (NEG), args a tuple of entity indices.
"""
import os
import re
from fractions import Fraction
from itertools import permutations
from math import factorial

import numpy as np

SOURCES = ["s%d" % i for i in range(8)]
N_ENT = 16
PROTOTYPES = (-2.0, 2.0)
SIGMA = 0.25
ALPHA_A = 0.7

# (head sign, head pred, [(sign, pred, uses), ...]); uses "X" or "XY"   -- WORLD_SPEC 4.1
RULES = [
    (+1, "r1", [(+1, "c0", "X"), (+1, "r0", "XY")]),
    (-1, "r1", [(+1, "c0", "X"), (-1, "r0", "XY")]),
    (-1, "r1", [(+1, "c1", "X"), (+1, "r0", "XY")]),
    (+1, "r1", [(+1, "c1", "X"), (-1, "r0", "XY")]),
    (-1, "r4", [(-1, "r2", "XY"), (-1, "r3", "XY")]),
    (+1, "r4", [(-1, "r2", "XY"), (+1, "r3", "XY")]),
    (+1, "r4", [(+1, "r2", "XY"), (-1, "r3", "XY")]),
    (-1, "r4", [(+1, "r2", "XY"), (+1, "r3", "XY")]),
]


def ground(rules):
    """All legal ground instances as (head fact, tuple of premise facts)."""
    out = []
    for hs, hp, body in rules:
        for x in range(N_ENT):
            for y in range(N_ENT):
                if x == y:
                    continue
                prem = tuple((s, p, (x,) if v == "X" else (x, y)) for s, p, v in body)
                out.append(((hs, hp, (x, y)), prem))
    return out


GROUND = ground(RULES)
assert len(GROUND) == 1920

ATOM_RE = re.compile(r"^([cr])(\d)\((e\d\d)(?:,(e\d\d))?\)$")


def parse_atom(text):
    m = ATOM_RE.match(text)
    if not m:
        raise ValueError("bad atom " + text)
    kind, k, a, b = m.groups()
    args = (int(a[1:]),) if b is None else (int(a[1:]), int(b[1:]))
    if (kind == "c") != (len(args) == 1):
        raise ValueError("bad arity " + text)
    if any(e >= N_ENT for e in args) or (len(args) == 2 and args[0] == args[1]):
        raise ValueError("bad arguments " + text)
    return (kind + k, args)


def read_rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    if not text.endswith("\n") or "\r" in text:
        raise ValueError("unexpected line ends in " + path)
    return [line.split("\t") for line in text[:-1].split("\n")]


def load_world(folder):
    reports = []
    for rid, src, atom, pol in read_rows(os.path.join(folder, "reports")):
        assert pol in ("POS", "NEG") and src in SOURCES
        pred, args = parse_atom(atom)
        reports.append((SOURCES.index(src), (+1 if pol == "POS" else -1, pred, args)))
        assert rid == "R%04d" % (len(reports) - 1)
    assert len({(s, f[1], f[2]) for s, f in reports}) == len(reports)  # an atom once per source
    features = []
    for fid, ent, coord in read_rows(os.path.join(folder, "features")):
        assert fid == "F%03d" % len(features)
        features.append((int(ent[1:]), float(coord)))
    truth = {parse_atom(r[0]) for r in read_rows(os.path.join(folder, "true_atoms"))}
    rel = {}
    for src, v in read_rows(os.path.join(folder, "reliabilities")):
        assert src not in rel
        rel[src] = Fraction(v)
    assert sorted(rel) == SOURCES
    return {"reports": reports, "features": features, "truth": truth,
            "reliabilities": [rel[s] for s in SOURCES]}


# ---------------------------------------------------------------- class fit (WORLD_SPEC 2.6, 3.9)

def fit_classes(features, summation="sequential"):
    """Centers after the squared-membership update; binary64, sums in the order of the table."""
    def add(values):
        if summation == "sequential":
            t = 0.0
            for v in values:
                t += v
            return t
        if summation == "numpy":
            return float(np.sum(np.array(values)))
        if summation == "fsum":
            from math import fsum
            return fsum(values)
        raise ValueError(summation)

    xs = [x for _, x in features]
    bw = 2.0 * SIGMA * SIGMA
    v = list(PROTOTYPES)
    history = [tuple(v)]
    usable = False
    for it in range(1, 1001):
        new = []
        for c in v:
            w = []
            for x in xs:
                u = 1.0 / (1.0 + (x - c) * (x - c) / bw)
                w.append(u * u)
            new.append(add([wi * xi for wi, xi in zip(w, xs)]) / add(w))
        step = max(abs(a - b) for a, b in zip(new, v))
        v = new
        history.append(tuple(v))
        if step < 1e-6:
            usable = True
            break
    if abs(v[1] - v[0]) < 2.0:  # the collapse threshold named in 2.6
        usable = False
    return {"centers": v, "usable": usable, "iterations": it, "history": history, "bw": bw}


def memberships(features, centers, bw):
    """{(class pred, (entity,)): u at the entity mean}."""
    rows = {}
    for e, x in features:
        rows.setdefault(e, []).append(x)
    assert sorted(rows) == list(range(N_ENT))
    out = {}
    for e in range(N_ENT):
        mean = sum(rows[e]) / len(rows[e])
        for k in (0, 1):
            out[("c%d" % k, (e,))] = 1.0 / (1.0 + (mean - centers[k]) * (mean - centers[k]) / bw)
    return out


# ---------------------------------------------------------------- closure and learning (S-12)

def closure(facts, grounding):
    s = set(facts)
    while True:
        new = [h for h, prem in grounding if h not in s and all(p in s for p in prem)]
        if not new:
            return s
        s.update(new)


def conflicts(closed):
    return frozenset((p, a) for sg, p, a in closed if sg == 1 and (-1, p, a) in closed)


def learn(reports, class_atoms, grounding, n_sources=8):
    """S-12 by its definition: remove, close again, compare the sets of conflicts."""
    class_facts = {(+1, p, a) for p, a in class_atoms}
    supply = {}
    for _, f in reports:
        supply[f] = supply.get(f, 0) + 1
    for f in class_facts:
        supply[f] = supply.get(f, 0) + 1
    all_facts = set(supply)
    base = conflicts(closure(all_facts, grounding))
    n = [0] * n_sources
    c = [0] * n_sources
    implicated = []
    for s, f in reports:
        n[s] += 1
        hit = supply[f] == 1 and conflicts(closure(all_facts - {f}, grounding)) != base
        implicated.append(hit)
        c[s] += hit
    return {"n": n, "c": c, "conflicts": base, "implicated": implicated,
            "degrees": [Fraction(n[i] - c[i] + 1, n[i] + 2) for i in range(n_sources)]}


# ---------------------------------------------------------------- B: accuracy, components, scores

def is_correct(fact, truth):
    sg, p, a = fact
    return ((p, a) in truth) == (sg == 1)


def accuracy(reports, truth, n_sources=8):
    n = [0] * n_sources
    k = [0] * n_sources
    for s, f in reports:
        n[s] += 1
        k[s] += is_correct(f, truth)
    return [Fraction(k[i], n[i]) for i in range(n_sources)]


class Scorer:
    """Components of B's closure and the general max-min scores for many degree vectors at once."""

    def __init__(self, reports, class_membership, truth, grounding):
        given = {}
        for s, f in reports:
            given.setdefault(f, []).append(s)
        self.given = given
        self.classfacts = {(+1, p, a): u for (p, a), u in class_membership.items() if u > 0}
        assert not set(self.classfacts) & set(given)
        start = set(given) | set(self.classfacts)
        closed = closure(start, grounding)
        self.facts = sorted(closed, key=lambda f: (f[1], f[2], f[0]))
        self.index = {f: i for i, f in enumerate(self.facts)}
        self.instances = [(self.index[h], [self.index[p] for p in prem]) for h, prem in grounding
                          if all(p in closed for p in prem)]
        rel = [f for f in self.facts if f[1][0] == "r"]
        self.OR = [f for f in rel if f in given]
        self.D = [f for f in rel if f not in given]
        self.lab = {f: is_correct(f, truth) for f in rel}
        self.groups = {}
        for name, comp in (("OR", self.OR), ("D", self.D)):
            self.groups[name] = ([self.index[f] for f in comp if self.lab[f]],
                                 [self.index[f] for f in comp if not self.lab[f]])
        self.eligible = all(len(g[0]) > 0 and len(g[1]) > 0 for g in self.groups.values())

    def scores(self, d):
        """d: array (m, sources) of binary64 degrees; returns (facts, m)."""
        m = d.shape[0]
        init = np.zeros((len(self.facts), m))
        for f, ss in self.given.items():
            init[self.index[f]] = d[:, ss].max(axis=1)
        for f, u in self.classfacts.items():
            init[self.index[f]] = u
        s = init.copy()
        while True:
            t = init.copy()
            for h, prem in self.instances:
                np.maximum(t[h], s[prem].min(axis=0), out=t[h])
            if np.array_equal(t, s):
                return s
            s = t

    def credit(self, d):
        """For each degree vector 2*(wins)+(ties) for OR and D, exact integers."""
        s = self.scores(d)
        values = np.unique(s)
        code = np.searchsorted(values, s)
        assert np.array_equal(values[code], s)
        nv, m = len(values), d.shape[0]
        col = np.arange(m)
        out = {}
        for name, (pos, neg) in self.groups.items():
            hist = []
            for rows in (pos, neg):
                key = (code[rows] + nv * col[None, :]).ravel()
                hist.append(np.bincount(key, minlength=nv * m).reshape(m, nv))
            hp, hn = hist
            below = np.cumsum(hn, axis=1) - hn
            out[name] = (hp * (2 * below + hn)).sum(axis=1)
        return out

    def M_values(self, credit, k):
        """M as an exact fraction for a total credit over k degree vectors (their mean)."""
        total = Fraction(0)
        for name, (pos, neg) in self.groups.items():
            total += Fraction(int(credit[name]), 2 * len(pos) * len(neg) * k)
        return total / 2


def auc_parts(scorer, degrees):
    d = np.array([[float(x) for x in degrees]])
    c = scorer.credit(d)
    return {k: Fraction(int(c[k][0]), 2 * len(g[0]) * len(g[1])) for k, g in scorer.groups.items()}


def M_and_delta(scorer, degrees, chunk=2016):
    n = len(degrees)
    vec = np.array([float(x) for x in degrees])
    perms = np.array(list(permutations(range(n))), dtype=np.int64)
    assert len(perms) == factorial(n)
    total = {"OR": 0, "D": 0}
    for a in range(0, len(perms), chunk):
        c = scorer.credit(vec[perms[a:a + chunk]])
        for k in total:
            total[k] += int(c[k].sum())
    own = scorer.credit(vec[None, :])
    M = scorer.M_values({k: own[k][0] for k in own}, 1)
    mean = scorer.M_values(total, len(perms))
    return M, M - mean


def G(d, a):
    n = len(d)
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    t = Fraction(0)
    for i, j in pairs:
        sg = (d[i] > d[j]) - (d[i] < d[j])
        t += sg * (a[i] - a[j])
    return t / len(pairs)
