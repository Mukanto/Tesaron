"""Part 2: the records, the three tests of PREREG 4, and the comparison of the twenty pairs."""
import hashlib
import json
import os
import re
from collections import Counter
from fractions import Fraction as F

import ttest

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "..", "..", "inputs")
OUT = os.path.join(HERE, "..")
SRC = ["s%d" % i for i in range(8)]


def frac(s):
    assert isinstance(s, str) and re.fullmatch(r"-?\d+(/[1-9]\d*)?", s), s
    q = F(s)
    assert str(q) == s, "not in lowest terms: " + s
    return q


def g(d, a):
    t = F(0)
    for i in range(8):
        for j in range(i + 1, 8):
            t += ((d[i] > d[j]) - (d[i] < d[j])) * (a[i] - a[j])
    return t / 28


log = []
say = lambda *x: log.append(" ".join(str(y) for y in x))

# ---- 1. the records
names = sorted(os.listdir(os.path.join(IN, "part2_records")))
recs = {}
for name in names:
    with open(os.path.join(IN, "part2_records", name), encoding="utf-8") as f:
        r = json.load(f)
    assert name == "cift_%04d.json" % r["index"], name
    assert r["index"] not in recs
    recs[r["index"]] = r
assert sorted(recs) == list(range(1000)) and len(names) == 1000
assert all(type(r["eligible"]) is bool for r in recs.values())
el = [i for i in range(1000) if recs[i]["eligible"]]
say("records:", len(names), "indices 0..999 each once: yes")
say("eligible:", len(el), "dropped:", 1000 - len(el), [i for i in range(1000) if i not in set(el)])
for k in ("kosu", "code_sha256", "mod", "tur"):
    say("distinct values of", k + ":", len({str(r.get(k)) for r in recs.values()}))
say("distinct seeds:", len({r["seed"] for r in recs.values()}))

# ---- 2. every eligible record against itself
bad = Counter()
C2, C4, K = [], [], []
for i in el:
    r = recs[i]
    a = [frac(r["accuracies"][s]) for s in SRC]
    d = {k: [frac(r["degrees"][k][s]) for s in SRC] for k in ("rules", "no_rules", "r")}
    G = {k: g(v, a) for k, v in d.items()}
    dl = {k: frac(r["delta"][k]["Delta"]) for k in ("rules", "r")}
    c2, c4, k_ = G["rules"] - G["r"] / 2, dl["rules"] - dl["r"] / 2, G["rules"] - G["no_rules"]
    for key, mine in (("C2", c2), ("C4", c4), ("K", k_)):
        if frac(r[key]) != mine:
            bad[key] += 1
            say("pair", i, key, "record", r[key], "recomputed", mine)
    for k in G:
        if frac(r["G"][k]) != G[k]:
            bad["G " + k] += 1
            say("pair", i, "G", k, "record", r["G"][k], "recomputed", G[k])
    for k in dl:
        x = {n: frac(v) for n, v in r["delta"][k].items() if n != "method"}
        if not (x["M"] == (x["auc_or"] + x["auc_d"]) / 2 == frac(r["M"][k])
                and x["mean_m"] == (x["mean_or"] + x["mean_d"]) / 2 and x["Delta"] == x["M"] - x["mean_m"]
                and x["delta_or"] == x["auc_or"] - x["mean_or"] and x["delta_d"] == x["auc_d"] - x["mean_d"]):
            bad["delta parts " + k] += 1
            say("pair", i, "delta", k, "is inconsistent in itself")
    if not all(x.denominator and (x * 1000).denominator == 1 for x in d["r"]):
        bad["r"] += 1
    C2.append(c2)
    C4.append(c4)
    K.append(k_)
say("eligible records in which a recomputed value differs:", dict(bad) or "none")

# ---- 3. the tests
n = len(el)
crit = ttest.load_critical(os.path.join(IN, "critical_values.json"))
res = {"n": n, "dropped": 1000 - n}
assert 1000 - n <= 10
res["C2"] = ttest.test(C2, 0.04, crit[(0.04, n - 1)])
res["C4"] = ttest.test(C4, 0.04, crit[(0.04, n - 1)])
main = res["C2"]["passes"] and res["C4"]["passes"]
ka = 0.05 if main else 0.01
res["K"] = ttest.test(K, ka, crit[(ka, n - 1)])
res["main_claim"] = main
text = ttest.dump(res)
back = json.loads(text)
assert list(back) == ["n", "dropped", "C2", "C4", "K", "main_claim"]
with open(os.path.join(OUT, "TESTS.json"), "w", encoding="utf-8", newline="\n") as f:
    f.write(text)

# ---- 3b. the same tests once more in another form (power sums, integers over a common denominator)
from math import lcm
for name, v in (("C2", C2), ("C4", C4), ("K", K)):
    q = lcm(*(x.denominator for x in v))
    z = [x.numerator * (q // x.denominator) for x in v]
    s1, s2 = sum(z), sum(x * x for x in z)
    vn = n * s2 - s1 * s1                          # s^2 = vn / (n (n-1) q^2), m = s1 / (n q)
    assert F(res[name]["mean"]) == F(s1, n * q) and F(res[name]["variance"]) == F(vn, n * (n - 1) * q * q)
    c = F(crit[(res[name]["alpha"], n - 1)])
    again = vn > 0 and s1 > 0 and s1 * s1 * (n - 1) * c.denominator ** 2 >= c.numerator ** 2 * vn
    assert again == res[name]["passes"]
    if vn > 0 and s1 != 0:
        t2 = F(s1 * s1 * (n - 1), vn)
        p = ttest.upper_tail(t2, 1 if s1 > 0 else -1, n - 1)
        p2 = ttest.upper_tail_series(t2, n - 1)
        p2 = p2 if s1 > 0 else 1 - p2
        assert abs(p / p2 - 1) < ttest.Decimal(10) ** -40
        assert (p <= ttest.Decimal(repr(res[name]["alpha"]))) == res[name]["passes"]
say("tests recomputed from power sums, p by a second series: same")

# ---- 4. the twenty pairs
with open(os.path.join(OUT, "PAIRS.json"), "rb") as f:
    raw = f.read()
say("SHA-256 of PAIRS.json now:", hashlib.sha256(raw).hexdigest())
P = json.loads(raw)
with open(os.path.join(OUT, "scratch", "part1_details.json"), encoding="utf-8") as f:
    det = json.load(f)
same = Counter()
expl = Counter()
for i in range(0, 1000, 50):
    p, r = P[str(i)], recs[i]
    for w in "AB":
        for t, h in r["tables_sha256"][w].items():
            with open(os.path.join(IN, "part1_tables", "pair_%04d" % i, w, t), "rb") as f:
                same["table hash " + str(hashlib.sha256(f.read()).hexdigest() == h)] += 1
    theirs = {"eligible": r["eligible"]}
    if r["eligible"]:
        theirs.update({"L": r["degrees"]["rules"], "no_rules": r["degrees"]["no_rules"], "accuracy": r["accuracies"],
                       "G_L": r["G"]["rules"], "G_0": r["G"]["no_rules"], "G_r": r["G"]["r"], "M_L": r["M"]["rules"],
                       "M_r": r["M"]["r"], "Delta_L": r["delta"]["rules"]["Delta"], "Delta_r": r["delta"]["r"]["Delta"],
                       "C2": r["C2"], "C4": r["C4"], "K": r["K"]})
    for k in sorted(set(theirs) | set(p)):
        if theirs.get(k) == p.get(k):
            same[k] += 1
        else:
            say("DIFFERENCE pair", i, k, "PAIRS.json", p.get(k), "record", theirs.get(k))
    if r["eligible"]:
        s = det[str(i)]["sizes"]
        same["counts OR, D " + str([s["OR"], s["D"]] == [r["counts"]["OR"], r["counts"]["D"]])] += 1
        m = {"M_L": theirs["M_L"], "M_r": theirs["M_r"]}
        for v, x in det[str(i)]["variants"].items():
            expl[v] += x == m
say("fields equal in how many of the twenty pairs:", dict(same))
say("pairs whose M_L and M_r in the record equal those of a way of summing:", dict(expl))
with open(os.path.join(OUT, "scratch", "part2_log.txt"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(log) + "\n")
