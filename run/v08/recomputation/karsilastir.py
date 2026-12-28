"""karsilastir.py RUN TASK: compares the agent's PAIRS.json and TESTS.json with the records and RESULT.json, after OLCUT.md. Prints no value."""
import json, math, sys
from fractions import Fraction as F
from pathlib import Path
RUN, TASK = Path(sys.argv[1]), Path(sys.argv[2]); sys.set_int_max_str_digits(0)
P = json.loads((TASK / "output/PAIRS.json").read_text(encoding="utf-8")); T = json.loads((TASK / "output/TESTS.json").read_text(encoding="utf-8"))
S = json.loads((RUN / "RESULT.json").read_text(encoding="utf-8"))["verdict"]; bad, only_m, steps = [], [], []; done = 0
def eq(what, mine, theirs, where=bad, tol=F(0)):
    global done; done += 1
    if abs(F(mine) - F(theirs)) > tol: where.append(what)
if set(P) != {str(i) for i in range(0, 1000, 50)}: bad.append("the set of pairs")
for i, p in P.items():
    r = json.loads((RUN / f"kayit/cift_{int(i):04d}.json").read_text(encoding="utf-8"))
    if p["eligible"] != r["eligible"]: bad.append(f"{i} eligible"); continue
    if not r["eligible"]: continue
    for s in r["accuracies"]:
        eq(f"{i} s13 {s}", p["s13"][s], r["degrees"]["s13"][s]); eq(f"{i} s14 {s}", p["s14"][s], r["degrees"]["s14"][s], tol=F(1, 10**8)); eq(f"{i} a {s}", p["accuracy"][s], r["accuracies"][s])
    for a in ("s13", "s14", "r"):
        eq(f"{i} G {a}", p["G"][a], r["G"][a]); eq(f"{i} Delta {a}", p["Delta"][a], r["delta"][a]["Delta"]); eq(f"{i} M {a}", p["M"][a], r["M"][a], only_m)
    for k in ("C2", "C4", "D2", "D4"): eq(f"{i} {k}", p[k], r[k])
    if p["at_limit"] != r["at_limit"]: bad.append(f"{i} at the limit")
    if p["steps"] != r["steps"]: steps.append((i, p["steps"] - r["steps"]))
for k in ("C2", "C4", "D2", "D4"):
    eq(k + " mean", T[k]["mean"], S[k]["mean"]); eq(k + " variance", T[k]["variance"], S[k]["variance"])
    for f in ("t", "p"):
        done += 1
        if not math.isclose(T[k][f], S[k][f], rel_tol=1e-8, abs_tol=1e-300): bad.append(f"{k} {f}")
    done += 3
    if T[k]["passes"] != S[k]["passed"]: bad.append(k + " decision")
    if float(T[k]["alpha"]) != S[k]["alpha"]: bad.append(k + " level")
    if T["n"] != S[k]["n"]: bad.append(k + " n")
done += 2
if T["main_claim"] != S["main"]: bad.append("main claim")
if T["second_claim"] != S["second"]: bad.append("second claim")
print("compared", done, "| differences", len(bad), bad[:20], "| M alone", len(only_m), only_m[:20], "| steps", steps); sys.exit(1 if bad else 0)
