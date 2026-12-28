"""Independent recomputation of Tesaron v0.8, part 1 (own program, written from the texts only).

Reads only inputs/part1_tables. Usage:
  python -B recompute.py            -> writes output/PAIRS.json (refuses to overwrite)
  python -B recompute.py --dry      -> writes output/scratch/pairs_dry.json
"""
import itertools
import json
import math
import re
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "inputs" / "part1_tables"
OUT = ROOT / "output"

SOURCES = tuple(range(8))
PROTOTYPES = (-2.0, 2.0)
SIGMA = 0.25
ADMIT = 0.7
ATOM = re.compile(r"^(r[0-4])\((e\d\d),(e\d\d)\)$|^(c[01])\((e\d\d)\)$")

# WORLD_SPEC 4.1: (head sign, head predicate, class premise or None, [(sign, relation), ...])
RULES = [
    (1, "r1", "c0", [(1, "r0")]),
    (0, "r1", "c0", [(0, "r0")]),
    (0, "r1", "c1", [(1, "r0")]),
    (1, "r1", "c1", [(0, "r0")]),
    (0, "r4", None, [(0, "r2"), (0, "r3")]),
    (1, "r4", None, [(0, "r2"), (1, "r3")]),
    (1, "r4", None, [(1, "r2"), (0, "r3")]),
    (0, "r4", None, [(1, "r2"), (1, "r3")]),
]


# ---------------------------------------------------------------- tables
def rows(path):
    text = path.read_bytes().decode("utf-8")
    assert text.endswith("\n") and "\r" not in text, path
    return [line.split("\t") for line in text[:-1].split("\n")]


def parse_atom(s):
    m = ATOM.match(s)
    assert m, s
    if m.group(1):
        assert m.group(2) != m.group(3), s
        return (m.group(1), m.group(2), m.group(3))
    return (m.group(4), m.group(5))


def load_world(folder):
    reports = []
    for rid, src, atom, pol in rows(folder / "reports"):
        assert pol in ("POS", "NEG") and re.match(r"^s[0-7]$", src)
        a = parse_atom(atom)
        assert len(a) == 3, "class atom reported"
        reports.append((rid, int(src[1]), a, 1 if pol == "POS" else 0))
    assert len({r[0] for r in reports}) == len(reports)
    features = [(fid, ent, float(x)) for fid, ent, x in rows(folder / "features")]
    true_atoms = [parse_atom(r[0]) for r in rows(folder / "true_atoms")]
    assert len(set(true_atoms)) == len(true_atoms)
    rel = {}
    for s, v in rows(folder / "reliabilities"):
        assert re.match(r"^0\.\d{3}$", v)
        rel[int(s[1])] = Fraction(int(v[2:]), 1000)
    assert sorted(rel) == list(SOURCES)
    return {"reports": reports, "features": features, "true": set(true_atoms), "rel": rel}


# ---------------------------------------------------------------- class fit
def fit_centers(x):
    """x: (n,1) array. Squared-membership weighted means, all centers at once, from the prototypes."""
    v = np.array([[PROTOTYPES[0]], [PROTOTYPES[1]]])
    for step in range(1, 1001):
        d2 = (x - v.T) ** 2                      # (n,2); one coordinate
        w = (1.0 / (1.0 + d2 / (2.0 * SIGMA ** 2))) ** 2
        new = (w.T @ x) / w.sum(axis=0)[:, None]
        shift = float(np.max(np.abs(new - v)))
        v = new
        if shift < 1e-6:
            assert abs(float(v[1, 0] - v[0, 0])) >= 2.0, "collapsed fit"
            return v, step
    raise RuntimeError("class fit did not converge: unusable, the study stops")


def memberships(world, centers=None):
    """{(class, entity): membership of the entity mean}"""
    x = np.array([[f[2]] for f in world["features"]])
    if centers is None:
        centers, _ = fit_centers(x)
    by_entity = {}
    for _, ent, c in world["features"]:
        by_entity.setdefault(ent, []).append(c)
    assert len(by_entity) == 16
    out = {}
    for ent, cs in by_entity.items():
        mean = sum(cs) / len(cs)                 # exact: multiples of 1/4 (sum) and 8 rows
        for k in (0, 1):
            d2 = (mean - float(centers[k][0])) ** 2
            out[(f"c{k}", ent)] = 1.0 / (1.0 + d2 / (2.0 * SIGMA ** 2))
    return out


# ---------------------------------------------------------------- checks in A
def build_checks(reports, admitted):
    """reports: (id, source, atom, sign); admitted: list of (class, entity).
    Returns [(members, holds)]; a member is a source index or 'class'."""
    by_atom = {}
    for r in reports:
        by_atom.setdefault(r[2], []).append(r)
    facts = {}
    for cls, ent in admitted:
        facts.setdefault(ent, []).append(cls)
    checks = []
    for rs in by_atom.values():
        for a, b in itertools.combinations(rs, 2):
            checks.append(((a[1], b[1]), a[3] == b[3]))
    for (pred, *args), heads in by_atom.items():
        if pred == "r1":
            for h in heads:
                for p in by_atom.get(("r0", *args), []):
                    for cls in facts.get(args[0], []):
                        c1 = 1 if cls == "c1" else 0
                        checks.append(((h[1], p[1], "class"), h[3] == (p[3] ^ c1)))
        elif pred == "r4":
            for h in heads:
                for p in by_atom.get(("r2", *args), []):
                    for q in by_atom.get(("r3", *args), []):
                        checks.append(((h[1], p[1], q[1]), h[3] == (p[3] ^ q[3])))
    return checks


def s13(checks):
    held, total = [0] * 8, [0] * 8
    for members, holds in checks:
        for s in {m for m in members if m != "class"}:
            total[s] += 1
            held[s] += bool(holds)
    return [Fraction(held[s] + 1, total[s] + 2) for s in SOURCES]


def s14_step(q, checks):
    """q: list of 9 floats, index 8 = class facts."""
    terms = [[] for _ in range(9)]
    for members, holds in checks:
        t = [2.0 * q[m] - 1.0 for m in members]
        for i, m in enumerate(members):
            if len(members) == 2:
                p = t[1 - i]
            else:
                j, k = [x for x in (0, 1, 2) if x != i]
                p = t[j] * t[k]
            if holds:
                w = (1.0 - q[m]) * (1.0 - p) / (1.0 + t[i] * p)
            else:
                w = (1.0 - q[m]) * (1.0 + p) / (1.0 - t[i] * p)
            terms[m].append(1.0 - w)
    return [(math.fsum(ts) + 1.0) / (len(ts) + 2) for ts in terms]


def s14(checks, limit=50000):
    idx = [(tuple(8 if m == "class" else m for m in ms), h) for ms, h in checks]
    q = [0.75] * 9
    for step in range(1, limit + 1):
        new = s14_step(q, idx)
        change = max(abs(a - b) for a, b in zip(new, q))
        q = new
        if change < 1e-12:
            return [Fraction(round(v * 1e9), 10 ** 9) for v in q[:8]], step, False, q
    return [Fraction(round(v * 1e9), 10 ** 9) for v in q[:8]], limit, True, q


# ---------------------------------------------------------------- claims and scores in B
def closure(world, mem):
    """Relation claims of B: {'OR': [(sources-support list, correct)], 'D': ...}.
    A support is a tuple of premises; a premise is ('s', sources) or ('m', membership)."""
    direct = {}
    for _, s, atom, sign in world["reports"]:
        direct.setdefault((atom, sign), set()).add(s)
    entities = sorted({e for _, e in mem})
    derived = {}
    for hs, hp, cls, body in RULES:
        for x in entities:
            for y in entities:
                if x == y:
                    continue
                prem = []
                if cls is not None:
                    u = mem[(cls, x)]
                    if not u > 0:
                        continue
                    prem.append(("m", u))
                for sign, pred in body:
                    srcs = direct.get(((pred, x, y), sign))
                    if srcs is None:
                        break
                    prem.append(("s", tuple(sorted(srcs))))
                else:
                    derived.setdefault(((hp, x, y), hs), []).append(tuple(prem))
    comp = {"OR": [], "D": []}
    for key in sorted(set(direct) | set(derived)):
        atom, sign = key
        correct = (atom in world["true"]) == (sign == 1)
        supports = list(derived.get(key, []))
        if key in direct:
            supports.append((("s", tuple(sorted(direct[key]))),))
            comp["OR"].append((supports, correct, key))
        else:
            comp["D"].append((supports, correct, key))
    return comp


def eligible(comp):
    return all({c for _, c, _ in comp[k]} == {True, False} for k in ("OR", "D"))


def score(supports, d):
    return max(min(max(d[s] for s in v) if kind == "s" else v for kind, v in sup) for sup in supports)


def auc_exact(pos, neg):
    twice = 0
    for p in pos:
        for n in neg:
            twice += 2 if p > n else (1 if p == n else 0)
    return Fraction(twice, 2 * len(pos) * len(neg))


def m_own(comp, degrees):
    d = [float(v) for v in degrees]              # int/int true division: correctly rounded
    a = []
    for k in ("OR", "D"):
        sc = [(score(sup, d), c) for sup, c, _ in comp[k]]
        a.append(auc_exact([s for s, c in sc if c], [s for s, c in sc if not c]))
    return (a[0] + a[1]) / 2


PERMS = np.array(list(itertools.permutations(range(8))), dtype=np.int64)


def m_all(comp, degrees):
    """M under every assignment, exact: returns (mean, M of the identity)."""
    d = [float(v) for v in degrees]
    mems = {v for k in comp for sup, _, _ in comp[k] for s in sup for kind, v in s if kind == "m"}
    values = sorted(set(d) | mems)
    rank = {v: i for i, v in enumerate(values)}
    rk = np.array([rank[v] for v in d], dtype=np.int64)[PERMS]      # (40320, 8): rank given to source s
    n_perm, k_val = len(PERMS), len(values)
    rowsel = np.arange(n_perm)
    mean, first = Fraction(0), Fraction(0)
    for k in ("OR", "D"):
        hist = {True: np.zeros((n_perm, k_val), dtype=np.int64), False: np.zeros((n_perm, k_val), dtype=np.int64)}
        count = {True: 0, False: 0}
        cache = {}
        for sup, c, _ in comp[k]:
            key = tuple(sorted(sup))
            sc = cache.get(key)
            if sc is None:
                sc = np.full(n_perm, -1, dtype=np.int64)
                for s in sup:
                    low = np.full(n_perm, k_val, dtype=np.int64)
                    for kind, v in s:
                        low = np.minimum(low, rk[:, list(v)].max(axis=1) if kind == "s" else rank[v])
                    sc = np.maximum(sc, low)
                cache[key] = sc
            hist[c][rowsel, sc] += 1
            count[c] += 1
        below = np.cumsum(hist[False], axis=1) - hist[False]
        twice = (hist[True] * (2 * below + hist[False])).sum(axis=1)
        den = 2 * count[True] * count[False]
        mean += Fraction(int(twice.sum()), den * n_perm) / 2
        first += Fraction(int(twice[0]), den) / 2
    return mean, first


# ---------------------------------------------------------------- measures
def accuracy(world):
    right, total = [0] * 8, [0] * 8
    for _, s, atom, sign in world["reports"]:
        total[s] += 1
        right[s] += (atom in world["true"]) == (sign == 1)
    return [Fraction(right[s], total[s]) for s in SOURCES]


def g_value(d, a):
    tot = Fraction(0)
    for i, j in itertools.combinations(SOURCES, 2):
        tot += ((d[i] > d[j]) - (d[i] < d[j])) * (a[i] - a[j])
    return tot / 28


def compute_pair(folder):
    A, B = load_world(folder / "A"), load_world(folder / "B")
    assert A["rel"] == B["rel"]
    memA, memB = memberships(A), memberships(B)
    comp = closure(B, memB)
    if not eligible(comp):
        return {"eligible": False}
    admitted = sorted(k for k, u in memA.items() if u >= ADMIT)
    checks = build_checks(A["reports"], admitted)
    d13 = s13(checks)
    d14, steps, at_limit, _ = s14(checks)
    arms = {"s13": d13, "s14": d14, "r": [A["rel"][s] for s in SOURCES]}
    acc = accuracy(B)
    G, M, D = {}, {}, {}
    for arm, d in arms.items():
        G[arm] = g_value(d, acc)
        M[arm] = m_own(comp, d)
        mean, first = m_all(comp, d)
        assert first == M[arm]
        D[arm] = M[arm] - mean
    half = Fraction(1, 2)
    name = lambda v: {f"s{s}": str(v[s]) for s in SOURCES}
    st = lambda v: {k: str(x) for k, x in v.items()}
    return {
        "eligible": True, "s13": name(d13), "s14": name(d14), "steps": steps, "at_limit": at_limit,
        "accuracy": name(acc), "G": st(G), "M": st(M), "Delta": st(D),
        "C2": str(G["s13"] - half * G["r"]), "C4": str(D["s13"] - half * D["r"]),
        "D2": str(G["s14"] - G["s13"]), "D4": str(D["s14"] - D["s13"]),
    }


def main():
    dry = "--dry" in sys.argv
    target = OUT / "scratch" / "pairs_dry.json" if dry else OUT / "PAIRS.json"
    assert dry or not target.exists(), "PAIRS.json is not overwritten"
    folders = sorted(TABLES.iterdir())
    assert [f.name for f in folders] == [f"pair_{i:04d}" for i in range(0, 1000, 50)]
    res = {}
    for f in folders:
        res[str(int(f.name[5:]))] = compute_pair(f)
        print(f.name, "done", flush=True)
    target.write_bytes((json.dumps(res, indent=1) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
