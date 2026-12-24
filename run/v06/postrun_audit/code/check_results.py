"""Own recomputation (mine.json) against RESULTS.json, every field."""
import json, math, sys
from fractions import Fraction as F
S = "E:/Independent/tasks/tesaron_v06_postrun/out/scratch/"; sys.path.insert(0, S + "code"); import mycore as C
R = S + "clone/run/v06/run-5cfa967cd6d57d6c/"; r = json.load(open(R + "RESULTS.json", encoding="utf-8")); m = json.load(open(S + "mine.json")); B = json.load(open(R + "F3_INPUTS/BOOTSTRAP.json"))["rows"]
bad = []; n = 0
def eq(name, a, b):
    global n; n += 1
    if a != b: bad.append((name, str(a)[:80], str(b)[:80]))
GR = C.GR; q = lambda x: None if x is None else f"{x.numerator}/{x.denominator}"
def S4(s): return {"n": s["n"], "mean": q(s["mean"]), "variance": q(s["variance"]), "sd": None if s["sd"] is None else ("0.0" if s["sd"] == 0 else repr(s["sd"])), "median": q(s["median"]), "q1": q(s["q1"]), "q3": q(s["q3"])}
for a, x in zip(r["attempts"], m):
    eq("status", a["status"], x["status"]); eq("assign", a["assignment"], x["assignment"]); eq("failures", a["failures"], x["failures"])
    for f, c in zip(a["folds"], x["claims"]): eq("claims", {k: [v["group"], v["correct"]] for k, v in f["claims"].items()}, c)
sel = [x["attempt"] for x in m if x["status"] == "eligible"][:30]; eq("selected", r["selection"]["selected"], sel); eq("n_att", r["selection"]["n_attempts"], len(m)); eq("counts", r["selection"]["counts"], {"eligible": 30, "generation_failed": 0, "ineligible": 0, "invalid": 0})
fq = lambda d: {k: F(v) for k, v in d.items()}; L = []; dl = []
for w, x in zip(r["worlds"], [y for y in m if y["attempt"] in sel]):
    for f, y in zip(w["folds"], x["folds"]):
        eq("s12", {s: [v["n_s"], v["c_s"], v["d_s"], v["degree"]] for s, v in f["s12"]["sources"].items()}, y["s12"]); eq("implicated", f["s12"]["implicated"], y["implicated"]); eq("scores", f["scores_L"], y["scores"])
        eq("auc counts", {g: [f["auc_L"][g][k] for k in ("n_correct", "n_wrong", "wins", "ties")] for g in GR}, y["counts"])
        au = {g: F(2 * y["counts"][g][2] + y["counts"][g][3], 2 * y["counts"][g][0] * y["counts"][g][1]) for g in GR}; eq("auc", {g: f["auc_L"][g]["auc"] for g in GR}, {g: q(au[g]) for g in GR}); eq("macro", f["macro_L"], q(sum(au.values()) / 3))
        eq("mirror", f["mirror"], {**{g: q(1 - au[g]) for g in GR}, "macro": q(1 - sum(au.values()) / 3)}); eq("mirror ok", True, y["mirror_ok"])
        eq("c", f["E"]["c"], y["c"]); eq("E auc", {g: f["E"]["auc"][g]["auc"] for g in GR}, y["aucE"]); eq("feat", f["S"]["features"], y["feats"]); eq("matching", f["S"]["matching"], y["matching"]); eq("pd", f["S"]["pair_distances"], y["pd"]); eq("td", f["S"]["total_distance"], y["td"]); eq("perms", f["S"]["permutations"], y["perms"])
    W = {a: fq(v) for a, v in x["W"].items()}; L.append(W)
    eq("M_L", w["M_L"], q(W["L"]["macro"])); eq("M_E", w["M_E"], q(W["E"]["macro"])); eq("M_S", w["M_S"], q(W["S"]["macro"]))
    for a in "LES": eq("comp " + a, w["components_" + a], {g: q(W[a][g]) for g in GR})
    eq("dh3", w["delta_h3"], {k: q(W["L"][k] - W["S"][k]) for k in ("macro",) + GR}); eq("h2", w["h2"], {k: {"H2": q(W["L"][k] - W["E"][k]), "H3": q(W["L"][k] - W["S"][k]), "Het": q(W["S"][k] - W["E"][k])} for k in ("macro",) + GR})
v = [x["L"]["macro"] for x in L]; N = 30; mean = sum(v) / N; var = sum((a - mean) ** 2 for a in v) / 29; t2 = N * (mean - F(1, 2)) ** 2 / var; t = math.sqrt(float(t2)); C2 = F(float.fromhex("0x1.b2f9fd22b609ap+0")) ** 2
h = r["h1"]; eq("mean", h["mean"], q(mean)); eq("var", h["variance"], q(var)); eq("t2", h["t_squared"], q(t2)); eq("t", h["t"], repr(t)); eq("reject", h["reject"], mean > F(1, 2) and t2 >= C2); print("p run", h["p"], "mine", C.t_upper(t, 29), "t", t, "mean", float(mean))
rep = lambda vals: sorted(sum((vals[j] for j in row), F(0)) / N for row in B)
b = rep(v); eq("lower", r["bootstrap"]["lower_bound"], q(b[499])); eq("disc", r["bootstrap"]["discordant"], (b[499] > F(1, 2)) != h["reject"]); print("lower", float(b[499]))
for k, name in (("H2", lambda x: x["L"]["macro"] - x["E"]["macro"]), ("Het", lambda x: x["S"]["macro"] - x["E"]["macro"])): z = rep([name(x) for x in L]); eq("int " + k, r["h2"]["intervals"][k], [q(z[249]), q(z[9749])])
for g in GR: eq("components", r["components"][g], S4(C.u4([x["L"][g] for x in L])))
for k in ("macro",) + GR:
    eq("h3", r["h3"]["summaries"][k], S4(C.u4([x["L"][k] - x["S"][k] for x in L])))
    for nm, (a, c) in dict(H2=("L", "E"), H3=("L", "S"), Het=("S", "E")).items(): eq("h2s", r["h2"]["summaries"][k][nm], S4(C.u4([x[a][k] - x[c][k] for x in L])))
eq("identity", r["h2"]["mean_identity"], {k: True for k in ("macro",) + GR}); eq("outcome", r["outcome"], "supported"); eq("t_rev", r["mirror"], {"status": "PASS", "t_rev": repr(-t)})
print("compared", n, "objects; different:", bad[:10]); print("top keys", sorted(r))
