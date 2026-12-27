"""karsilastir.py RUN TASK: compares the agent's PAIRS.json and TESTS.json with the records and SONUC.json. Exact where the study is exact."""
import json, math, sys
from fractions import Fraction as F
from pathlib import Path
RUN, TASK = Path(sys.argv[1]), Path(sys.argv[2]); sys.set_int_max_str_digits(0)
P = json.loads((TASK / "output/PAIRS.json").read_text(encoding="utf-8")); T = json.loads((TASK / "output/TESTS.json").read_text(encoding="utf-8"))
S = json.loads((RUN / "SONUC.json").read_text(encoding="utf-8"))["verdict"]; bad = []; done = 0
def eq(what, mine, theirs):
    global done; done += 1
    if F(mine) != F(theirs): bad.append(what)
if set(P) != {str(i) for i in range(0, 1000, 50)}: bad.append("the set of pairs")
for i, p in P.items():
    r = json.loads((RUN / f"kayit/cift_{int(i):04d}.json").read_text(encoding="utf-8"))
    if p["eligible"] != r["eligible"]: bad.append(f"{i} eligible"); continue
    if not r["eligible"]: continue
    for s in r["accuracies"]:
        eq(f"{i} L {s}", p["L"][s], r["degrees"]["rules"][s]); eq(f"{i} 0 {s}", p["no_rules"][s], r["degrees"]["no_rules"][s]); eq(f"{i} a {s}", p["accuracy"][s], r["accuracies"][s])
    for k, v in (("G_L", r["G"]["rules"]), ("G_0", r["G"]["no_rules"]), ("G_r", r["G"]["r"]), ("M_L", r["M"]["rules"]), ("M_r", r["M"]["r"]),
                 ("Delta_L", r["delta"]["rules"]["Delta"]), ("Delta_r", r["delta"]["r"]["Delta"]), ("C2", r["C2"]), ("C4", r["C4"]), ("K", r["K"])): eq(f"{i} {k}", p[k], v)
for k in ("C2", "C4", "K"):
    eq(k + " mean", T[k]["mean"], S[k]["mean"]); eq(k + " variance", T[k]["variance"], S[k]["variance"])
    for f in ("t", "p"):
        done += 1
        if not math.isclose(T[k][f], S[k][f], rel_tol=1e-8, abs_tol=1e-300): bad.append(f"{k} {f}")
    done += 3
    if T[k]["passes"] != S[k]["passed"]: bad.append(k + " decision")
    if float(T[k]["alpha"]) != S[k]["alpha"]: bad.append(k + " level")
    if T["n"] != S[k]["n"]: bad.append(k + " n")
done += 1
if T["main_claim"] != S["main"]: bad.append("main claim")
print("compared", done, "| differences", len(bad), bad[:20]); sys.exit(1 if bad else 0)
