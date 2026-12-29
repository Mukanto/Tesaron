"""First pairs of gate experiments against kapi_bagimsiz_v09 (no shared code). kapi_ilk_ciftler.py POOL e1 e2 ..."""
import json, sys
from fractions import Fraction as F
import kapi_bagimsiz_v09 as K
D = "E:/Claude Projects/Tesaron_taslak/v09_kod/kapi_kosusu/kayit/"; pool = sys.argv[1]; bad = []; n = 0
for e in map(int, sys.argv[2:]):
    r = json.load(open(f"{D}{pool}_deney_{e:04d}.json", encoding="utf-8")); p = r["first_pair"]; v = K.values(pool, p["seed"], "gate"); f = {k: F(x) for k, x in p["values"].items()}
    if pool == "n1": c = [(v["G"], f["N1.G"]), (v["Delta"], f["N1.Delta"])]
    elif pool == "normal": c = [(v["N3_G"], f["N3.G"]), (v["N3_Delta"], f["N3.Delta"]), (v["C2"], f["N7.C2"]), (v["C4"], f["N7.C4"]), ((v["coin"], v["order"]), (p["draws"]["coin"], p["draws"]["order"]))]
    else: c = [(v["rho_G"], f["T.G_rho"]), (v["rho_Delta"], f["T.Delta_rho"]), (v["rev_G"], f["N6.G"])]+[(v[f"{q}: {d}"], f[f"differences.{d}:{q}"]) for d in ("s16f-s14rf", "s16f-s14f", "s14f_off-s14f") for q in ("G", "Delta")]
    for i, (x, y) in enumerate(c):
        n += 1
        if x != y: bad.append((pool, e, i))
print(pool, "pairs", len(sys.argv)-2, "values", n, "differences", len(bad), bad)
