"""Records of the study driver on rehearsal pairs against my own program (my generator, checks, estimators; core's scoring). surucu_bagimsiz.py a b"""
import sys, os, json
from fractions import Fraction as F
sys.path.insert(0, "E:/Claude Projects/Tesaron_taslak/v09_kod/v09"); os.environ.setdefault("TESARON_FROZEN", r"E:\Claude Projects\Tesaron")
from course import record, schedule
from evaluation import study
seeds = schedule.pair_seeds(schedule.REHEARSAL_CORE, schedule.REHEARSAL_SALT, 1000); R = []
import hashlib
own = [int.from_bytes(hashlib.sha256(f"TESARON-V09-STUDY|{schedule.REHEARSAL_CORE}|{schedule.REHEARSAL_SALT}|pair|{i}".encode()).digest()[:16], "big") for i in range(1000)]
assert list(seeds) == own and len(schedule.excluded_seeds()) == 2002
for v, tag in (("v07", "V07"), ("v08", "V08")):
    import glob
    p = json.load(open(glob.glob(f"E:/Claude Projects/Tesaron/run/{v}/run-*/PLAN.json")[0])); assert set(map(int, p["seeds"])) <= schedule.excluded_seeds() and len(p["seeds"]) == 1000
for i in range(int(sys.argv[1]), int(sys.argv[2])):
    c, s = record.compute_pair(i, seeds[i], rehearsal=True); R.append((i, json.loads(study.to_bytes(c)), s))
import bagimsiz_secim as B
V, E, U, core = B.V, B.E, B.U, B.core; bad = []; n = 0
def same(what, x, y, lim=0):
    global n
    n += 1
    if (abs(x-y) > lim) if lim else x != y: bad.append((what, str(x)[:40], str(y)[:40]))
for i, r, s in R:
    o = U.tables(seeds[i], "diagnostic", "v09-rehearsal/", [775]*8); same((i, "sha reports"), hashlib.sha256(o["on"]["A"]["reports"]).hexdigest(), r["tables_sha256"]["on"]["A"]["reports"])
    for v in ("on", "off"):
        A, W = V.world(o[v]["A"]), V.world(o[v]["B"]); ft = core.fit_classes(A["features"]); u = core.memberships(A["features"], ft["centers"], ft["bw"]); C = B.with_entity(A["reports"], [x for x, w in u.items() if w >= core.ALPHA_A]); three = [c[:3] for c in C]
        rf = B.learnF([c for c in C if c[0] == "rule"]); w = {k: float(E.share_weight(m, h, E.agree(rf[0][k[0]], rf[0][k[1]]))) for k, (m, h) in E.pairs(three).items()}
        D = {"s14rf": rf[0], "s14f": B.learnF(C)[0], "s16f": B.learnF(C, w)[0], "s13": V.simple(three), "rho": o["reference_"+v], "own": [F(775, 1000)]*8}
        fb = core.fit_classes(W["features"]); sc = core.Scorer(W["reports"], core.memberships(W["features"], fb["centers"], fb["bw"]), W["truth"], core.GROUND); a = core.accuracy(W["reports"], W["truth"]); x = r[v]; same((i, v, "eligible"), bool(sc.eligible), r["eligible"]); val = {}
        for k in range(8): same((i, v, "accuracy", k), a[k], F(x["accuracies"][f"s{k}"]))
        for e, d in D.items():
            for k in range(8): same((i, v, e, k), F(d[k]), F(x["degrees"][e][f"s{k}"]) if "e" not in x["degrees"][e][f"s{k}"] else F(float(x["degrees"][e][f"s{k}"])), 0 if e in ("s13", "rho", "own") else F(1, 10**8))
            val[e] = (F(core.G(d, a)), F(core.M_and_delta(sc, d)[1])); same((i, v, e, "G"), val[e][0], F(x["G"][e])); same((i, v, e, "Delta"), val[e][1], F(x["delta"][e]["Delta"]))
        same((i, v, "C2"), val["s16f"][0]-val["rho"][0]/2, F(x["C2"])); same((i, v, "C4"), val["s16f"][1]-val["rho"][1]/2, F(x["C4"]))
    print(i, "seconds by step", s)
print("pairs", len(R), "compared", n, "differences", len(bad), bad[:6])
