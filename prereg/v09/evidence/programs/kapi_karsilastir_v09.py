"""Compares trial records of the v0.9 gate with kapi_bagimsiz_v09 (no shared code): every sum, sum of squares, number, decision, identity and the first pair.
kapi_karsilastir_v09.py RECORD.json [namespace root]     default: diagnostic v09-code6/"""
import json, sys, multiprocessing
from fractions import Fraction as F
import kapi_bagimsiz_v09 as K, sayim_v09 as Z


def job(a): return K.values(*a)


if __name__ == "__main__":
    r = json.load(open(sys.argv[1], encoding="utf-8")); ns, root = (sys.argv[2], sys.argv[3]) if len(sys.argv) > 3 else ("diagnostic", "v09-code6/")
    pool, (a, b) = r["pool"], r["seeds"]; bad = []; n = 0
    def same(what, x, y):
        global n
        n += 1
        if x != y: bad.append((what, str(x)[:50], str(y)[:50]))
    with multiprocessing.Pool(3, maxtasksperchild=2) as p: V = p.map(job, [(pool, s, ns, root) for s in range(a, b+1)], chunksize=1)
    col = lambda k: [v[k] for v in V if v[k] is not None]
    def column(what, c, mine, tested):
        same((what, "n"), len(mine), c["n"]); same((what, "sum"), sum(mine), F(c["sum"])); same((what, "squares"), sum(x*x for x in mine), F(c["squares"]))
        same((what, "decision"), Z.passes(len(mine), sum(mine), sum(x*x for x in mine))[0] if tested else None, c["passes"])
    c = r["conditions"]; f = {k: F(x) for k, x in r["first_pair"]["values"].items()}; v = V[0]
    same("eligible", sum(x["eligible"] for x in V), r["eligible"]); same("both ways", r["slow_way_agrees"], True if a == 0 else None)
    if pool == "n1":
        for k in ("G", "Delta"): column(k, c["N1"]["columns"][k], col(k), k == "G"); same(("first", k), v[k], f.get("N1."+k))
    elif pool == "normal":
        for k in ("G", "Delta"): column("N3 "+k, c["N3"]["columns"][k], col("N3_"+k), k == "G"); same(("first", k), v["N3_"+k], f.get("N3."+k))
        for k in ("C2", "C4"): column("N7 "+k, c["N7"]["columns"][k], col(k), r["N"] == 1000); same(("first", k), v[k], f.get("N7."+k))
        same("draw", (v["coin"], v["order"]), (r["first_pair"]["draws"]["coin"], r["first_pair"]["draws"]["order"]))
    else:
        for k, q in (("C2", "G"), ("C4", "Delta")):
            column("T "+k, c["T"]["columns"][k], [x/2 for x in col("rho_"+q)], r["N"] == 1000); column("N6 "+k, c["N6"]["columns"][k], [x-y/2 for x, y in zip(col("rev_"+q), col("rho_"+q))], r["N"] == 1000)
            for d in ("s16f-s14rf", "s16f-s14f", "s14f_off-s14f"): column((d, q), c["differences"]["columns"][f"{d}:{q}"], col(f"{q}: {d}"), False)
        same("N6 exact", all(x["N6_exact"] for x in V), c["N6"]["broken"] == 0); same("halves", all(x["half"][0] == 0 and x["half"][1] in (0, None) for x in V), c["identities"]["broken"]["equal"] == 0)
        same("broken", {k: 0 for k in c["identities"]["broken"]}, c["identities"]["broken"]); same("examples", c["examples"]["holds"], {"weights": True, "one_check": True})
        same(("first", "G rho"), v["rho_G"], f["T.G_rho"]); same(("first", "Delta rho"), v["rho_Delta"], f["T.Delta_rho"])
    print(pool, "pairs", len(V), "compared", n, "differences", len(bad), bad[:8])
