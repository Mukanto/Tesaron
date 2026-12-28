"""Own recount of the v0.8 gate from its raw records: every decision again from n, sum and sum of squares with an own t
distribution, then the table. Uses no code of v07 or v08.  kapi_sayim.py DIR [partial]"""
import sys, json, math
from fractions import Fraction as F
from pathlib import Path
D = Path(sys.argv[1]); partial = len(sys.argv) > 2
def upper(t, df):  # P(T >= t), Simpson
    c = math.exp(math.lgamma((df+1)/2)-math.lgamma(df/2))/math.sqrt(df*math.pi); f = lambda x: c*(1+x*x/df)**(-(df+1)/2)
    n = 400; h = abs(t)/n; s = f(0)+f(abs(t))+sum((4 if k % 2 else 2)*f(k*h) for k in range(1, n)); a = .5-s*h/3
    return a if t >= 0 else 1-a
def crit(alpha, df, memo={}):
    if (alpha, df) not in memo:
        lo, hi = 0., 6.
        while hi-lo > 1e-12:
            m = (lo+hi)/2; lo, hi = (m, hi) if upper(m, df) > alpha else (lo, m)
        memo[alpha, df] = hi
    return memo[alpha, df]
def tval(z, n):
    s, q = F(z[0]), F(z[1]); var = (q-s*s/n)/(n-1)
    return float(s/n)/math.sqrt(float(var)/n)
R = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(D.glob("*_deney_*.json"))]
bad = []; close = []; count = {}; tot = {}; seen = {}
def decide(what, t, alpha, n):
    c = crit(alpha, n-1); close.append((abs(t-c), what)); return t >= c
for r in R:
    pool, e, n = r["pool"], r["experiment"], r["eligible"]; seen.setdefault(pool, set()).add(e)
    if r["seeds"] != [e*1000, e*1000+999] or n+r["dropped"] != 1000 or r["N"] != 1000 or r["trial"] or r["setting"] != {"g": 2, "J": 40, "namespace": "gate", "root": ""} or r["code_sha256"] != R[0]["code_sha256"]: bad.append((pool, e, "header"))
    if pool == "normal": continue
    c = r["conditions"]["N1" if pool == "n1" else "N8"]; T = {k: tval(z, n) for k, z in c["zero"].items()}; mine = {}
    for k, t in T.items():
        mine[k] = decide((pool, e, k), t, .05 if pool == "twin" or k in ("D2", "D4") else .04, n)
        a = tot.setdefault((pool, k), [F(0), F(0), 0]); a[0] += F(c["zero"][k][0]); a[1] += F(c["zero"][k][1]); a[2] += n
    if pool == "n1":
        main = mine["G_s13"] and mine["Delta_s13"]; lv = .05 if main else .01
        mine["second"] = decide((pool, e, "2nd D2"), T["D2"], lv, n) and decide((pool, e, "2nd D4"), T["D4"], lv, n); mine["main_or_second"] = main or mine["second"]
    else:
        for q in ("s14", "s13"): mine["both_"+q] = mine["G_"+q] and mine["Delta_"+q]
    if mine != c["passes"]: bad.append((pool, e, "decisions", {k: (mine[k], c["passes"].get(k)) for k in mine if mine[k] != c["passes"].get(k)}))
    for k, v in mine.items(): count.setdefault((pool, k), [0, 0]); count[pool, k][0] += v; count[pool, k][1] += 1
print("records", {p: len(s) for p, s in seen.items()}, "| complete:", {p: len(s) for p, s in seen.items()} == {"normal": 1, "n1": 500, "twin": 500}, "| disagreements with the records:", len(bad), bad[:5], "| closest t to a critical value: %.1e" % min(close)[0])
ok = True
for (p, k), (x, m) in count.items():
    z = ""
    if (p, k) in tot: s, q, n = tot[p, k]; zz = float(s/n)/math.sqrt(float((q-s*s/n)/(n-1))/n); z = f"z = {zz:+.2f} over {n} pairs"; ok &= abs(zz) <= 4
    ok &= x <= 38; print(f"  {p:5s} {k:15s} false passes {x:3d} of {m}  {z}" if not partial else f"  {p:5s} {k:15s} counted {m}")
if not partial:
    r = next(x for x in R if x["pool"] == "normal")["conditions"]; need = {"T": {"C2": True, "C4": True}, "N6": {"C2": False, "C4": False, "C4_mean_negative": True}, "P2": {"G": True, "Delta": True}}
    for c, w in need.items(): good = r[c]["passes"] == w and r[c].get("identity", True); ok &= good; print("  normal", c, "as required" if good else "NOT as required")
    slow = [x["slow_way_agrees"] for x in R if x["experiment"] == 0]; ok &= slow == [True]*3; print("  two ways:", slow, "| S-14 at the limit:", sum(x["s14_at_limit"] for x in R), "of", sum(x["s14_estimates"] for x in R), "| most steps", max(x["s14_max_steps"] or 0 for x in R)); print("OWN VERDICT:", "gate passed" if ok and not bad else "gate NOT passed")
