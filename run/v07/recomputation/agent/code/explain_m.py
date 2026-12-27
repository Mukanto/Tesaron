"""After part 2: are the differences in M exactly the ties among the weak statements (NOTES A.3)?

For each of the twenty pairs M is computed with the three possible orders of the two far memberships of B
(far of entities observed as c0 below, equal to, above the other); the record must give one of them, the same for
M_L and M_r. Then some more ways of summing in the class fit are tried. Nothing is written into PAIRS.json."""
import json
import os
from fractions import Fraction as F

import numpy as np

import check1 as c1
import core

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "..", "..", "inputs")
P = json.load(open(os.path.join(HERE, "..", "PAIRS.json"), encoding="utf-8"))


def fit_np(features, how):
    x = np.array([[v] for _, v in features])
    c = np.array([[-2.0], [2.0]])
    while True:
        u = 1.0 / (1.0 + ((x[:, None, :] - c[None, :, :]) ** 2).sum(axis=2) / 0.125)
        w = u ** 2
        if how == "matmul/axis":
            new = (w.T @ x) / w.sum(axis=0)[:, None]
        elif how == "axis/axis":
            new = (w[:, :, None] * x[:, None, :]).sum(axis=0) / w.sum(axis=0)[:, None]
        elif how == "loop dot/sum":
            new = np.array([[np.dot(w[:, k], x[:, 0]) / w[:, k].sum()] for k in (0, 1)])
        elif how == "matmul/T axis":
            new = (w.T @ x) / w.T.sum(axis=1)[:, None]
        gap = np.abs(new - c).max()
        c = new
        if gap < 1e-6:
            return c[:, 0]


HOW = ["matmul/axis", "axis/axis", "loop dot/sum", "matmul/T axis"]
hits = {h: 0 for h in HOW}
explained = differs = 0
for i in range(0, 1000, 50):
    fo = "pair_%04d" % i
    A, B = os.path.join(fo, "A"), os.path.join(fo, "B")
    rec = json.load(open(os.path.join(IN, "part2_records", "cift_%04d.json" % i), encoding="utf-8"))
    out, _ = c1.statements(B)
    L = c1.degrees(A, True)
    r = [F(x[1]) for x in sorted(c1.rows(B, "reliabilities"))]
    table = {}
    for name, far in (("below", (0.001, 0.002)), ("equal", (0.001, 0.001)), ("above", (0.002, 0.001))):
        table[name] = tuple(str(c1.m_values(out, d, far, False)[0]) for d in (L, r))
    theirs = (rec["M"]["rules"], rec["M"]["r"])
    mine = (P[str(i)]["M_L"], P[str(i)]["M_r"])
    ot = [k for k, v in table.items() if v == theirs]
    om = [k for k, v in table.items() if v == mine]
    assert om
    explained += bool(ot)
    differs += mine != theirs
    ft = core.load_world(os.path.join(IN, "part1_tables", fo, "B"))["features"]
    for h in HOW:
        c = fit_np(ft, h)
        f0, f1 = 1 / (1 + (-2.0 - c[1]) ** 2 / 0.125), 1 / (1 + (2.0 - c[0]) ** 2 / 0.125)
        hits[h] += ("below" if f0 < f1 else "above" if f0 > f1 else "equal") in ot
    print("pair", i, "| order in PAIRS.json:", "/".join(om), "| order in the record:", "/".join(ot) or "NONE",
          "" if mine == theirs else "| M differs")
print("pairs with a difference in M:", differs, "| pairs whose record is one of the three orders:", explained, "of 20")
print("pairs in which another way of summing gives the order of the record:", hits)
