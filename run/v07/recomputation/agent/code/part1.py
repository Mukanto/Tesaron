"""Part 1: the pairs 0, 50, ..., 950 from their tables alone. Writes PAIRS.json (once) and a scratch file."""
import json
import os
import sys
import time
from fractions import Fraction

import core
from core import GROUND, SOURCES, Scorer, G, M_and_delta, accuracy, auc_parts, learn

HERE = os.path.dirname(os.path.abspath(__file__))
TABLES = os.path.join(HERE, "..", "..", "inputs", "part1_tables")
OUT = os.path.join(HERE, "..", "PAIRS.json")
SCRATCH = os.path.join(HERE, "..", "scratch", "part1_details.json")
HALF = Fraction(1, 2)


def named(values):
    return {s: str(v) for s, v in zip(SOURCES, values)}


def check_world(w):
    """The tables against what the specification says about every normal world."""
    n = [0] * 8
    for s, _ in w["reports"]:
        n[s] += 1
    assert len(w["reports"]) == 840 and sorted(n) == [91, 95, 99, 103, 107, 111, 115, 119]
    t = w["truth"]
    assert all(p in ("c0", "c1", "r0", "r1", "r2", "r3", "r4") for p, _ in t)
    for x in range(16):
        c = ("c1", (x,)) in t
        assert c != (("c0", (x,)) in t)
        for y in range(16):
            if x != y:
                b = [("r%d" % k, (x, y)) in t for k in range(5)]
                assert b[1] == (b[0] != c) and b[4] == (b[2] != b[3])


def pair(i):
    A, B = (core.load_world(os.path.join(TABLES, "pair_%04d" % i, w)) for w in "AB")
    check_world(A)
    check_world(B)
    assert A["reliabilities"] == B["reliabilities"]
    fa, fb = core.fit_classes(A["features"]), core.fit_classes(B["features"])
    if not (fa["usable"] and fb["usable"]):
        raise SystemExit("unusable class fit in pair %d: the study stops here (PREREG 4, 9)" % i)
    ub = core.memberships(B["features"], fb["centers"], fb["bw"])
    scorer = Scorer(B["reports"], ub, B["truth"], GROUND)
    if not scorer.eligible:
        return {"eligible": False}, {}
    ua = core.memberships(A["features"], fa["centers"], fa["bw"])
    admitted = [k for k, u in ua.items() if u >= core.ALPHA_A]
    L = learn(A["reports"], admitted, GROUND)
    Z = learn(A["reports"], admitted, [])
    a = accuracy(B["reports"], B["truth"])
    r = A["reliabilities"]
    dl, dz = L["degrees"], Z["degrees"]
    gl, g0, gr = G(dl, a), G(dz, a), G(r, a)
    ml, del_l = M_and_delta(scorer, dl)
    mr, del_r = M_and_delta(scorer, r)
    res = {"eligible": True, "L": named(dl), "no_rules": named(dz), "accuracy": named(a),
           "G_L": gl, "G_0": g0, "G_r": gr, "M_L": ml, "M_r": mr, "Delta_L": del_l, "Delta_r": del_r,
           "C2": gl - HALF * gr, "C4": del_l - HALF * del_r, "K": gl - g0}
    res = {k: (str(v) if isinstance(v, Fraction) else v) for k, v in res.items()}
    pl, pr = auc_parts(scorer, dl), auc_parts(scorer, r)
    det = {"n": L["n"], "c_L": L["c"], "c_0": Z["c"], "conflicts_L": len(L["conflicts"]),
           "conflicts_0": len(Z["conflicts"]), "admitted": len(admitted),
           "sizes": {k: [len(g[0]), len(g[1])] for k, g in scorer.groups.items()},
           "auc_L": {k: str(v) for k, v in pl.items()}, "auc_r": {k: str(v) for k, v in pr.items()}}
    # other binary64 details of the same class fit: they may move ties among the weak statements
    var = {}
    for mode in ("sequential", "numpy", "fsum"):
        f = core.fit_classes(B["features"], mode)
        for tag, cen in (("last", f["centers"]), ("before_last", f["history"][-2])):
            u = core.memberships(B["features"], cen, f["bw"])
            s2 = Scorer(B["reports"], u, B["truth"], GROUND)
            var[mode + "/" + tag] = {"M_L": str(sum(auc_parts(s2, dl).values()) / 2),
                                     "M_r": str(sum(auc_parts(s2, r).values()) / 2)}
    det["variants"] = var
    return res, det


if __name__ == "__main__":
    if os.path.exists(OUT):
        sys.exit("PAIRS.json exists; it is not written again")
    pairs, details = {}, {}
    for i in range(0, 1000, 50):
        t = time.time()
        pairs[str(i)], details[str(i)] = pair(i)
        print("pair", i, "done in %.0f s" % (time.time() - t), flush=True)
    with open(SCRATCH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(details, f, indent=1)
    with open(SCRATCH.replace("details", "candidate"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(pairs, f, indent=1)
