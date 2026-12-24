import json, statistics as st, math, re
from fractions import Fraction as F
S = "E:/Independent/tasks/tesaron_v06_postrun/out/scratch/"; x = json.load(open(S + "extras.json")); m = json.load(open(S + "mine.json"))
def line(n, v): s = st.stdev(v); print(f"{n:26s} mean {st.mean(v):.4f} sd {s:.4f} min {min(v):.3f} max {max(v):.3f} t(.5) {(st.mean(v)-.5)/(max(s,1e-12)/math.sqrt(len(v))):.1f}  n<=.5: {sum(a<=.5 for a in v)}")
fl = lambda q: float(F(q)); W = {a: {k: [fl(w["W"][a][k]) for w in m] for k in ("macro", "OC", "OR", "D")} for a in ("L", "E", "S", "TRUE", "IN")}
for a in ("ANTI_L", "ANTI_TRUE", "FULL", "L"): W[a] = {k: [fl(w["W"][a][k]) for w in x] for k in ("macro", "OC", "OR", "D")}
for a in ("L", "E", "S", "FULL", "ANTI_L", "ANTI_TRUE"):
    for k in ("macro", "OC", "OR", "D"): line(a + " " + k, W[a][k])
line("OR+D only L", [(a + b) / 2 for a, b in zip(W["L"]["OR"], W["L"]["D"])]); line("OR+D only E", [(a + b) / 2 for a, b in zip(W["E"]["OR"], W["E"]["D"])])
for p, q in (("L", "S"), ("S", "FULL"), ("FULL", "E"), ("S", "E"), ("L", "FULL")): print(p, "-", q, {k: round(st.mean([a - b for a, b in zip(W[p][k], W[q][k])]), 4) for k in ("macro", "OR", "D")}, "worlds >0:", sum(a > b for a, b in zip(W[p]["macro"], W[q]["macro"])))
print("E macro min", min(W["E"]["macro"]), "excess share E/L", (st.mean(W["E"]["macro"]) - .5) / (st.mean(W["L"]["macro"]) - .5), "OC part", (st.mean(W["L"]["OC"]) - .5) / 3 / (st.mean(W["L"]["macro"]) - .5))
for k in ("L|POS", "L|NEG", "TRUE|POS", "TRUE|NEG", "RAND|POS", "RAND|NEG"): v = [st.mean([p[k] for p in w["pol"] if p[k] is not None]) for w in x if any(p[k] is not None for p in w["pol"])]; line("OR " + k, v)
print("OR claims POS/NEG", sum(p["n|POS"] for w in x for p in w["pol"]), sum(p["n|NEG"] for w in x for p in w["pol"]))
hs = json.load(open("E:/Independent/tasks/tesaron_v06_postrun/part2/HIGHEST_SCORED.json", encoding="utf-8"))
for i, w in enumerate(x):
    for f in range(4):
        for g in ("OC", "OR", "D"): a, b = hs["worlds"][i]["folds"][f][g], w["hs"][f][g]; assert [fl(a["error_rate_set"]), fl(a["error_rate_component"]), fl(a["share"]), a["n_set"], a["n_claims"]] == [fl(b[0]), fl(b[1]), fl(b[2]), b[3], b[6]]
for g in ("OC", "OR", "D"):
    A = [[fl(z["hs"][f][g][j]) for f in range(4)] for z in x for j in range(3)]; e = [st.mean(A[3 * i]) for i in range(30)]; c = [st.mean(A[3 * i + 1]) for i in range(30)]; s = [st.mean(A[3 * i + 2]) for i in range(30)]
    print(g, f"set {st.mean(e):.3f} comp {st.mean(c):.3f} diff {st.mean(e) - st.mean(c):.3f} share {st.mean(s):.3f} | worlds where the set is not better {sum(a >= b for a, b in zip(e, c))}", {k: hs["summaries"][g][k]["mean"] and round(fl(hs["summaries"][g][k]["mean"]), 3) for k in hs["summaries"][g]})
q = [w["hs"][f]["OR"] for w in x for f in range(4)]; print("OR: claims with score = a source degree", sum(a[5] for a in q), "of", sum(a[6] for a in q), "| in the sets, score = the highest degree", sum(a[4] for a in q), "of", sum(a[3] for a in q)); print(hs["results_sha256"], hs["n_component_fold_aucs_reproduced"])
print("T2 bands per world, fails:", [(w["attempt"], w["t2"]["sizes"], w["t2"]["wrong"]) for w in m if w["t2"]["outcome"] == "FAILS"])
