"""karsilastir.py RUN TASK: compares the agent's three files with the records and RESULT.json, after OLCUT.md. Prints no value."""
import json, math, sys
from fractions import Fraction as F
from pathlib import Path
RUN, TASK = Path(sys.argv[1]), Path(sys.argv[2]); sys.set_int_max_str_digits(0)
load = lambda p: json.loads(p.read_text(encoding="utf-8"))
P, Q, T = (load(TASK / "output" / n) for n in ("PAIRS.json", "PAIRS_PUBLISHED.json", "TESTS.json"))
S = load(RUN / "RESULT.json")["verdict"]; bad, only_m, own, steps, largest = [], [], [], [], F(0); done = 0
ARMS, DEG = ("s14rf", "s16f", "rho"), ("s14rf", "s16f")
def eq(what, mine, theirs, where=None, tol=F(0)):
    global done; done += 1
    if abs(F(mine) - F(theirs)) > tol: (bad if where is None else where).append(what)
order = lambda d: [(F(d[a]) > F(d[b])) - (F(d[a]) < F(d[b])) for a in sorted(d) for b in sorted(d) if a < b]
want = {str(i) for i in range(0, 1000, 50)}
if set(P) != want or set(Q) != want: bad.append("the set of pairs")
for i in sorted(want & set(P) & set(Q), key=int):
    p, q, rec = P[i], Q[i], load(RUN / f"kayit/cift_{int(i):04d}.json"); done += 2
    if p["eligible"] is not rec["eligible"] or q["eligible"] is not rec["eligible"]: bad.append(f"{i} eligible"); continue
    if not rec["eligible"]: continue
    r = rec["on"]
    for s in r["accuracies"]:
        eq(f"{i} rho {s}", p["rho"][s], r["degrees"]["rho"][s]); eq(f"{i} a {s}", p["accuracy"][s], r["accuracies"][s])
        for e in DEG: eq(f"{i} {e} {s}", p[e][s], r["degrees"][e][s], tol=F(1, 10**8)); largest = max(largest, abs(F(p[e][s]) - F(r["degrees"][e][s])))
    for e in DEG:
        done += 2
        if order(p[e]) != order(r["degrees"][e]): own.append(f"{i} order of {e}")
        if p["at_limit"][e] is not r["at_limit"][e]: bad.append(f"{i} {e} at the limit")
        if p["steps"][e] != r["steps"][e]: steps.append((i, e, p["steps"][e] - r["steps"][e]))
    for a in ARMS:
        for x, w in ((q, None), (p, own)):
            eq(f"{i} G {a}", x["G"][a], r["G"][a], w); eq(f"{i} Delta {a}", x["Delta"][a], r["delta"][a]["Delta"], w); eq(f"{i} M {a}", x["M"][a], r["M"][a], only_m)
    for k in ("C2", "C4"): eq(f"{i} {k}", q[k], r[k]); eq(f"{i} {k}", p[k], r[k], own)
total = [load(f)["eligible"] for f in sorted((RUN / "kayit").glob("cift_*.json"))]; done += 2
if T["n"] != sum(total): bad.append("n")
if T["dropped"] != len(total) - sum(total): bad.append("dropped")
for k in ("C2", "C4"):
    eq(k + " mean", T[k]["mean"], S[k]["mean"]); eq(k + " variance", T[k]["variance"], S[k]["variance"])
    for f in ("t", "p"):
        done += 1
        if not math.isclose(float(T[k][f]), float(S[k][f]), rel_tol=1e-8, abs_tol=1e-300): bad.append(f"{k} {f}")
    done += 3
    if T[k]["passes"] is not S[k]["passed"]: bad.append(k + " decision")
    if float(T[k]["alpha"]) != float(S[k]["alpha"]): bad.append(k + " level")
    if T["n"] != S[k]["n"]: bad.append(k + " n")
done += 1
if T["claim"] is not S["holds"]: bad.append("claim")
if any(abs(d) > 1 for *_, d in steps): bad.append("steps")
print("compared", done, "| differences", len(bad), bad[:20], "| M alone", len(only_m), only_m[:20], "| with the agent's own degrees", len(own), own[:20], "| steps", steps, "| largest difference of a degree %.1e" % float(largest)); sys.exit(1 if bad else 0)
