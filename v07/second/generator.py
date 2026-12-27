"""Second implementation of the normal mode of WORLD-SPEC-2: the four canonical tables of A and of B.

Taken from `v07_plan/denetim_betikleri/bagimsiz_uretec.py`, which the main session wrote from the specification: its
stream class, reliabilities and `world2`, the logic unchanged. It imports the standard library and nothing of `worldgen`
or `evaluation`, so that an error there cannot hide in its own check.
"""

from __future__ import annotations

import hashlib

__all__ = ["TABLES", "n1_tables", "tables"]

TABLES = ("reports", "features", "true_atoms", "reliabilities")


class S:
    def __init__(s, label, seed, ns, name):
        s.b = hashlib.shake_256(label.encode()+b"\0"+seed.to_bytes(16,"big")+b"\0"+ns.encode()+b"\0"+name.encode()).digest(65536); s.p = 0
    def u(s, n):
        lim = 2**64//n*n
        for _ in range(64):
            w = int.from_bytes(s.b[s.p:s.p+8], "big"); s.p += 8; assert s.p <= 65536
            if w < lim: return w % n
        raise RuntimeError
    def sh(s, a):
        a = list(a)
        for i in range(len(a)-1, 0, -1):
            j = s.u(i+1); a[i], a[j] = a[j], a[i]
        return a
ent = lambda x: "e%02d" % x
rel = lambda p, x, y: f"r{p}({ent(x)},{ent(y)})"
num = lambda q: ("-" if q < 0 else "") + "%d.%02d" % (abs(q)//4, 25*(abs(q)%4))
T = lambda rows: "".join("\t".join(r)+"\n" for r in rows).encode()

def reliab(st):
    a, b = st("pair/reliability-values"), st("pair/reliability-assignment")
    v = [600+50*h+a.u(41)-20 for h in range(8)]; n = b.sh(range(8)); return {n[h]: v[h] for h in range(8)}

def world2(st, W, g, J, R, broken=False, extra_pred=False):
    f = lambda n: st(f"{W}/{n}")
    rows = []; ct, ca = f("structure/class-topics"), f("structure/class-assignments")
    for b in range(g):
        top = []
        for x in range(4*b, 4*b+4): top += [(x, y) for y in ct.sh([y for y in range(16) if y != x])[:14]]
        for (x, y), (i, j) in zip(top, ca.sh([(i, j) for i in range(8) for j in range(8) if i != j])):
            rows += [(i, 0, x, y, (0, b, i, j, 0)), (j, 1, x, y, (0, b, i, j, 1))]
    P = f("structure/relation-topics").sh([(x, y) for x in range(16) for y in range(16) if x != y])
    A = f("structure/relation-assignments").sh([(k, i, j) for k in range(8) for i in range(8) for j in range(i+1, 8) if i != k and j != k])
    o = f("structure/orientations")
    for (x, y), (k, i, j) in zip(P[:168], A):
        b = o.u(2); rows += [(i, 2+b, x, y, (1, k, i, j, 0)), (j, 3-b, x, y, (1, k, i, j, 1)), (k, 4, x, y, (1, k, i, j, 2))]
    names = sorted(range(8), key=lambda s: R[s]) if broken else f("structure/extra-sources").sh(range(8))
    X = f("structure/extra-topics").sh(P[168:240]); Q = 72+J; seq = []
    for i, d in enumerate([-14, -10, -6, -2, 2, 6, 10, 14]): seq += [names[i]]*(Q//8+d)
    n = 0
    for t in range(Q//2):
        for m, s in enumerate((seq[t], seq[t+Q//2])):
            rows.append((s, 2, *X[n], None)); n += t >= J or m == 1
    assert n == 72
    rows = f("structure/row-order").sh(rows)
    cl = [0]*16; c = f("truth/classes")
    for b in range(4):
        for t, x in enumerate(c.sh(range(4*b, 4*b+4))): cl[x] = int(t >= 2)
    r = f("truth/relations"); tr = {}
    for x in range(16):
        for y in range(16):
            if x != y: a, b, d = r.u(2), r.u(2), r.u(2); tr[x, y] = [a, a ^ cl[x], b, d, b ^ d] + ([b ^ d] if extra_pred else [])
    fl, no = f("features/flips"), f("features/noise"); flip = [fl.u(4) == 0 for _ in range(4)]; feat = []
    for x in range(16):
        c0 = 8 if cl[x] ^ flip[x//4] else -8
        for t, q in enumerate(no.sh([0, 0, 0, 0, 0, 0, -2, 2])): feat.append(("F%03d" % (8*x+t), ent(x), num(c0+q)))
    trial = {}
    for s in range(8):
        e = f(f"errors/core/s{s}")
        for k in sorted(q[4] for q in rows if q[0] == s and q[4]): trial[k] = e.u(1000)
    ex = [f(f"errors/extra/s{s}") for s in range(8)]; rep = []
    for t, (s, p, x, y, k) in enumerate(rows):
        v = trial[k] if k else ex[s].u(1000)
        rep.append(("R%04d" % t, f"s{s}", rel(p, x, y), "POS" if tr[x, y][p] ^ (v >= R[s]) else "NEG"))
    ta = [(f"c{c}({ent(x)})",) for c in (0, 1) for x in range(16) if cl[x] == c]
    ta += [(rel(p, x, y),) for p in range(6 if extra_pred else 5) for (x, y) in sorted(tr) if tr[x, y][p]]
    return {"reports": T(rep), "features": T(feat), "true_atoms": T(ta), "reliabilities": T((f"s{s}", "0.%03d" % R[s]) for s in range(8))}


# ------------------------------------------------------------------------------------------------ the calls
def _streams(seed: int, namespace: str, prefix: str):
    return lambda name: S("WORLD-SPEC-2", seed, namespace, prefix + name)


def tables(seed: int, namespace: str, prefix: str, g: int, J: int) -> dict:
    """{"A" and "B": {name of TABLES: bytes}} of the normal pair."""
    st = _streams(seed, namespace, prefix)
    R = reliab(st)
    return {W: world2(st, W, g, J, R) for W in "AB"}


def n1_tables(seed: int, namespace: str, prefix: str, g: int, J: int) -> dict:
    """The same for the gate pair N1 (every source 775 thousandths), which only the rehearsal of the driver uses."""
    st = _streams(seed, namespace, prefix)
    return {W: world2(st, W, g, J, {s: 775 for s in range(8)}) for W in "AB"}
