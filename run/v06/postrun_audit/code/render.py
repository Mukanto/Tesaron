"""Every numeric line of REPORT.txt rendered from RESULTS.json (blocks 1 to 7) or from the own recomputation (the rest), and compared as text."""
import json, math, sys, statistics as st
from fractions import Fraction as F
from collections import Counter
from decimal import Decimal, ROUND_HALF_EVEN, getcontext
S = "E:/Independent/tasks/tesaron_v06_postrun/out/scratch/"; sys.path.insert(0, S + "code"); import mycore as C
R = S + "clone/run/v06/run-5cfa967cd6d57d6c/"; r = json.load(open(R + "RESULTS.json", encoding="utf-8")); m = json.load(open(S + "mine.json")); x_ = json.load(open(S + "extras.json")); rep = open(R + "REPORT.txt", encoding="utf-8").read().split("\n")
getcontext().prec = 60; GR = C.GR; LV = (("macro", "world value (macro-AUC)"), ("OC", "OC"), ("OR", "OR"), ("D", "D"))
def f3(x):
    s = str((Decimal(x.numerator) / Decimal(x.denominator)).quantize(Decimal("0.001"), ROUND_HALF_EVEN)) if isinstance(x, F) else f"{x:.3f}"
    return "0.000" if s == "-0.000" else s
def summ(s):
    if s["n"] == 0: return "not computable (no value)"
    g = lambda v: v if isinstance(v, F) else F(v)
    sd = "SD undefined" if s["sd"] is None else "SD " + f3(float(s["sd"])); return f"mean {f3(g(s['mean']))}, {sd}, median {f3(g(s['median']))}, Q1 {f3(g(s['q1']))}, Q3 {f3(g(s['q3']))}"
E = []; h = r["h1"]
E.append(f"H1 is supported: the equal-weight macro-AUC of the learned system's final scores exceeds the chance reference 0.50 (mean {f3(F(h['mean']))} over {h['n']} eligible worlds; one-sided one-sample t-test, t({h['df']}) = {float(h['t']):.2f}, {'p < 0.0001' if float(h['p']) < 1e-4 else 'p = %.4f' % float(h['p'])}, α = 0.05; one-sided 95% bootstrap lower bound {f3(F(r['bootstrap']['lower_bound']))}). ")
for g in GR: E.append(f"{g}: {summ(r['components'][g])}")
for k, n in LV: E.append(f"{n}: {summ(r['h3']['summaries'][k])}")
for a in "ES":
    for k, n in LV: E.append(f"{a}, {n}: " + summ(C.u4([F(w["M_" + a]) if k == "macro" else F(w["components_" + a][k]) for w in r["worlds"]])))
for k, n in LV:
    s = r["h2"]["summaries"][k]; E.append(f"{n}: identity of the means holds exactly (ΔH2 {f3(F(s['H2']['mean']))} = ΔH3 {f3(F(s['H3']['mean']))} + ΔHeterogeneity {f3(F(s['Het']['mean']))})")
    for q, nm in (("H2", "ΔH2"), ("H3", "ΔH3"), ("Het", "ΔHeterogeneity")): E.append(f"  {nm}: {summ(s[q])}")
for q, nm in (("H2", "ΔH2"), ("Het", "ΔHeterogeneity")): E.append(f"{nm} [{f3(F(r['h2']['intervals'][q][0]))}, {f3(F(r['h2']['intervals'][q][1]))}]")
nblocks = len(E)
W = lambda a, k: [None if x["W"][a][k] is None else F(x["W"][a][k]) for x in m]; d = lambda a, b, k="macro": [p - q for p, q in zip(W(a, k), W(b, k))]
E += ["Number of eligible worlds: 30.", "Number of evaluable worlds: 30"]
for a, n in (("EMIN", "E_min"), ("EMAX", "E_max")): E += [f"{n}: world value M_w {summ(C.u4(W(a, 'macro')))}", f"{n}: ΔH2 = M_w(L) − M_w({n}) {summ(C.u4(d('L', a)))}", f"{n}: ΔHeterogeneity = M_w(S) − M_w({n}) {summ(C.u4(d('S', a)))}"]
for a, n in (("IN", "in-sample learned arm"), ("TRUE", "true-reliability reference arm")):
    E.append(f"{n}: 30 world(s)")
    for k, l in (("macro", "world value"),) + tuple((g, g) for g in GR): E.append(f"  {l}: {summ(C.u4(W(a, k)))}")
E.append("pooled AUC: " + summ(C.u4([F(x["pooled"]) for x in m])))
for mk in ("path", "assign", "wall"):
    kp = {g: sum(x["kept"][mk][g] for x in m) for g in GR}; rm = [x["removed"][mk] for x in m]
    E.append(f"Worlds: 30; kept claims by component OC {kp['OC']}, OR {kp['OR']}, D {kp['D']}; claims removed {sum(rm)} in {sum(v > 0 for v in rm)} world(s).")
    def cell(name, v): u = sum(z is None for z in v); E.append(f"{name}: {summ(C.u4([z for z in v if z is not None]))}" + (f"; undefined in {u} world(s)" if u else ""))
    V = lambda a, k: [None if x["SUB"][mk][a][k] is None else F(x["SUB"][mk][a][k]) for x in m]
    for a in ("L", "S", "E", "IN", "TRUE"):
        for k, l in (("macro", "world value"),) + tuple((g, g) for g in GR): cell(f"arm {a}, {l}", V(a, k))
    for k, l in (("macro", "world value"),) + tuple((g, g) for g in GR): cell(f"L − S, {l}", [None if p is None or q is None else p - q for p, q in zip(V("L", k), V("S", k))])
for t in ("D|OC", "D|OR"):
    v = [F(x["cont"][t][1]) for x in m if x["cont"][t][1] is not None]; E += [f"{t}: number of evaluable worlds {len(v)}; {summ(C.u4(v))}", f"{t}: eligible contested atom-passes per world (four folds pooled): " + ", ".join(str(x["cont"][t][0]) for x in m)]
keep = [x for x in m if all(min(c[g]) >= 5 for c in x["cells"] for g in GR)]; v = [F(x["W"]["L"]["macro"]) for x in keep]; u = C.u4(v); t = (float(u["mean"]) - .5) / (u["sd"] / math.sqrt(len(v)))
E += [f"Worlds remaining: {len(keep)} of 30; removed {30 - len(keep)}.", f"N = {len(keep)}: M = {f3(u['mean'])}, s_M = {u['sd']:.3f}, t = {t:.2f}"]
for g in GR: E.append(f"  component AUC {g}: " + summ(C.u4([F(x["W"]["L"][g]) for x in keep])))
E += [f"  Δ_H3,w on the subset: {summ(C.u4(d('L', 'S')))}", f"  ΔH2 on the subset: {summ(C.u4(d('L', 'E')))}", f"  ΔH3 on the subset: {summ(C.u4(d('L', 'S')))}", f"  ΔHeterogeneity on the subset: {summ(C.u4(d('S', 'E')))}"]
def wil(k, n): z = 1.6448536269514722; p = k / n; return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)
o = [x["t2"]["outcome"] for x in m]; D = [x["t2"] for x in m if x["t2"]["outcome"] != "UNDEFINED"]; nd = len(D); hd = o.count("HOLDS")
def pb(ps):
    z = [F(1)]
    for p in ps: z = [(z[i] * (1 - p) if i < len(z) else 0) + (z[i - 1] * p if i else 0) for i in range(len(z) + 1)]
    return z
fl = [F(x["flat"]) for x in D]; z = pb(fl); cum = 0; q95 = next(i for i in range(len(z)) if sum(z[:i + 1]) >= F(95, 100))
E += [f"Defined worlds: {nd}", f"Undefined worlds: {30 - nd}", f"HOLDS among defined worlds: {hd}", f"Wilson lower bound by v0.5's rule, L(H_d, N_d): {wil(hd, nd):.4f}", f"Conservative lower bound over all 30 worlds, L(H_d, N): {wil(hd, 30):.4f}", f"Main T-2 decision (v0.5's rule): {'HOLDS' if wil(hd, nd) >= .8 else 'not HOLDS'}",
      f"T-2-Flat (v0.5's flat-profile benchmark, no common degree): over {nd} defined worlds, sum of P_w {float(sum(fl)):.3f}, q_95 {q95}, probability of at least {hd} HOLDS {float(sum(z[hd:])):.4f}; statements {sum(sum(x['sizes']) for x in D)}, wrong {sum(sum(x['wrong']) for x in D)}"]
H = [x["s"].count("HOLDS") for x in D]; z = pb([F(a + 1, 21) for a in H])
E.append(f"T-2-S (the learned degrees shuffled among the sources, 20 permutations per world; the seeds of the perm role): over {nd} worlds with a defined T-2-L, HOLDS in {hd}; sum of h_w = H_w / 20 {sum(H) / 20:.2f}; undefined permutations {sum(x['s'].count('UNDEFINED') for x in D)}; one-sided Poisson-binomial probability of at least {hd} HOLDS (corrected probabilities (H_w + 1) / 21) {float(sum(z[hd:])):.4f}")
for f in range(4):
    c = Counter(x["t2"]["folds"][f] for x in m); a = c["HOLDS"] + c["FAILS"]; E.append(f"  fold {f}: HOLDS {c['HOLDS']}, FAILS {c['FAILS']}, undefined {c['UNDEFINED']}, evaluable {a}; Wilson lower bound of the HOLDS proportion over the defined results {wil(c['HOLDS'], a):.4f}; descriptive; not a T-2 decision; not compared with v0.5")
fs = [q for x in x_ for q in x["st"]]; five = lambda v: f"min {min(v)}, median {st.median(v)}, max {max(v)}"
E.append("Claims in the universe: " + five([q["U"] for q in fs]))
for g in GR: E += [f"{g}: claims {five([q['n'][g] for q in fs])}; source-independent claims {five([q['ind'][g] for q in fs])}; training-closure overlap {five([q['ov'][g] for q in fs])}", f"{g}: correct claims per world-fold {five([q['cor'][g] for q in fs])}; wrong claims {five([q['wr'][g] for q in fs])}"]
E.append("D by deriving rule (a claim derived by several rules counts under each): " + "; ".join(f"{k} {five([q['rule'][k] for q in fs])}" for k in ("R2", "R3", "R4", "R5", "R6")))
E.append("D by polarity: " + "; ".join(f"{k} {five([q['pol'][k] for q in fs])}" for k in ("NEG", "POS"))); E.append("Contested atoms: " + ", ".join(f"{k} {five([q['con'][k] for q in fs])}" for k in ("D|OC", "D|OR"))); E.append("R4 ground instances: " + five([q["r4"] for q in fs]))
pool = Counter(rep); miss = []
for i, e in enumerate(E):
    hit = next((l for l in pool if pool[l] > 0 and (l == e or (i == 0 and l.startswith(e)))), None)
    if hit is None: miss.append(e)
    else: pool[hit] -= 1
print("rendered", len(E), "(blocks 1 to 7:", nblocks, ") not found in REPORT.txt:", len(miss)); print("\n".join(miss[:12]))
import re
left = [l for l, c in pool.items() if c > 0 and re.search(r"\d", l)]; print("--- lines with digits not rendered:", len(left)); print("\n".join(l[:150] for l in left))
