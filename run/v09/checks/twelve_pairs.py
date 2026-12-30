"""Records of the finished v0.9 study run against my own program (my generator, checks, estimators; core's scoring). kosu_bagimsiz_v09.py i [i ...]; prints no value"""
import sys, os, json
from fractions import Fraction as F
sys.path.insert(0, "E:/Claude Projects/Tesaron_taslak/v09_kod/v09"); os.environ.setdefault("TESARON_FROZEN", r"E:\Claude Projects\Tesaron")
K = "E:/Claude Projects/Tesaron_arsiv/2026-12-30_v09_kosu/kosu1/"
import hashlib
seeds = [int(x) for x in json.load(open(K+"PLAN.json"))["seeds"]]; R = [(i, json.load(open(K+f"kayit/cift_{i:04d}.json")), None) for i in map(int, sys.argv[1:])]
import bagimsiz_secim as B
V, E, U, core = B.V, B.E, B.U, B.core; bad = []; n = 0
def same(what, x, y, lim=0):
    global n
    n += 1
    if (abs(x-y) > lim) if lim else x != y: bad.append((what, str(x)[:40], str(y)[:40]))
for i, r, s in R:
    o = U.tables(seeds[i], "study", ""); same((i, "sha reports"), hashlib.sha256(o["on"]["A"]["reports"]).hexdigest(), r["tables_sha256"]["on"]["A"]["reports"])
    for v in ("on", "off"):
        A, W = V.world(o[v]["A"]), V.world(o[v]["B"]); ft = core.fit_classes(A["features"]); u = core.memberships(A["features"], ft["centers"], ft["bw"]); C = B.with_entity(A["reports"], [x for x, w in u.items() if w >= core.ALPHA_A]); three = [c[:3] for c in C]
        rf = B.learnF([c for c in C if c[0] == "rule"]); w = {k: float(E.share_weight(m, h, E.agree(rf[0][k[0]], rf[0][k[1]]))) for k, (m, h) in E.pairs(three).items()}
        D = {"s14rf": rf[0], "s14f": B.learnF(C)[0], "s16f": B.learnF(C, w)[0], "s13": V.simple(three), "rho": o["reference_"+v], "own": o["reference_off"]}
        fb = core.fit_classes(W["features"]); sc = core.Scorer(W["reports"], core.memberships(W["features"], fb["centers"], fb["bw"]), W["truth"], core.GROUND); a = core.accuracy(W["reports"], W["truth"]); x = r[v]; same((i, v, "eligible"), bool(sc.eligible), r["eligible"]); val = {}
        for k in range(8): same((i, v, "accuracy", k), a[k], F(x["accuracies"][f"s{k}"]))
        for e, d in D.items():
            for k in range(8): same((i, v, e, k), F(d[k]), F(x["degrees"][e][f"s{k}"]) if "e" not in x["degrees"][e][f"s{k}"] else F(float(x["degrees"][e][f"s{k}"])), 0 if e in ("s13", "rho", "own") else F(1, 10**8))
            val[e] = (F(core.G(d, a)), F(core.M_and_delta(sc, d)[1])); same((i, v, e, "G"), val[e][0], F(x["G"][e])); same((i, v, e, "Delta"), val[e][1], F(x["delta"][e]["Delta"]))
        same((i, v, "C2"), val["s16f"][0]-val["rho"][0]/2, F(x["C2"])); same((i, v, "C4"), val["s16f"][1]-val["rho"][1]/2, F(x["C4"]))
print("pairs", len(R), "compared", n, "differences", len(bad), bad[:6])
