"""Own recount of the v0.9 gate from its raw records, written before the gate was run. Every decision again from n, sum and sum of squares with my own t distribution; no code of the project.
kapi_sayim_v09.py DIR            the whole gate (1,001 records), then the comparison with GATE.json if it is there
kapi_sayim_v09.py DIR partial    whatever records are there; only counts and the header, no value is printed"""
import sys, json, hashlib
from fractions import Fraction as F
from pathlib import Path
import sayim_v09 as Z
D = Path(sys.argv[1]); partial = len(sys.argv) > 2; V09 = Path("E:/Claude Projects/Tesaron_taslak/v09_kod/v09"); REPO = Path("E:/Claude Projects/Tesaron")
R = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(D.glob("*_deney_*.json"))]; bad = []; seen = {}
L = {k: Z.Line(" ".join(k)) for k in (("N1", "G"), ("N3", "G"), ("N7", "C2"), ("N7", "C4"))}; raw = {"N1": [0, F(0), F(0)], "N3": [0, F(0), F(0)]}; joint = 0; limits = [0, 0]
want = {"g": 2, "J": 40, "namespace": "gate", "root": ""}
for r in R:
    p, e = r["pool"], r["experiment"]; seen.setdefault(p, []).append(e)
    if r["seeds"] != [e*1000, e*1000+999] or r["eligible"]+r["dropped"] != 1000 or r["N"] != 1000 or r["trial"] or r["setting"] != want or r["code_sha256"] != R[0]["code_sha256"] or r["versions"] != R[0]["versions"]: bad.append((p, e, "header", r["setting"], r["N"]))
    if (r["slow_way_agrees"] is not True) if e == 0 else (r["slow_way_agrees"] is not None): bad.append((p, e, "two ways", r["slow_way_agrees"]))
    c = r["conditions"]
    def line(cond, name, count, least=2):
        x = c[cond]["columns"][name]; d = L[cond, name].add(x["n"], x["sum"], x["squares"], least)
        if x["n"] != count: bad.append((p, e, cond, name, "number of values", x["n"], count))
        if d != x["passes"]: bad.append((p, e, cond, name, "decision", d, x["passes"]))
        return d
    if p == "n1": line("N1", "G", 1000); limits[0] += c["N1"]["at_limit"]["s16f"]; limits[1] += c["N1"]["at_limit"]["s14rf"]
    if p == "normal":
        line("N3", "G", 1000); a, b = line("N7", "C2", r["eligible"], 990), line("N7", "C4", r["eligible"], 990); j = None if a is None or b is None else a and b; joint += bool(j)
        if j != c["N7"]["joint"]: bad.append((p, e, "joint", j, c["N7"]["joint"]))
    if p in ("n1", "normal"):
        q = "N1" if p == "n1" else "N3"; x = c[q]["columns"]["Delta"]; raw[q][0] += x["n"]; raw[q][1] += F(x["sum"]); raw[q][2] += F(x["squares"])
        if x["n"] != r["eligible"] or x["passes"] is not None: bad.append((p, e, "raw Delta", x["n"], x["passes"]))
for n, h in (R[0]["code_sha256"].items() if R else ()):
    f = V09/n[4:] if n.startswith("v09/") else REPO/n
    if hashlib.sha256(f.read_bytes()).hexdigest() != h: bad.append(("code", n))
print("records", {p: len(x) for p, x in seen.items()}, "| code files", len(R[0]["code_sha256"]) if R else 0, "| disagreements with the records:", len(bad), bad[:6])
if partial: sys.exit(bool(bad))
full = {p: sorted(x) for p, x in seen.items()} == {"n1": list(range(500)), "normal": list(range(500)), "one": [0]}; ok = full and not bad; print("complete:", full)
for x in L.values(): print("  "+x.show()); ok &= x.ok()
for q, (n, s, k) in raw.items():
    m = s/n; se = (float(Z.variance(n, s, k))/n)**.5; print(f"  {q} raw Delta (not binding): {float(m):+.6f} ± {se:.6f}, {n} pairs {'-> TO THE AUTHOR BEFORE THE FREEZE' if abs(m) > F(12, 10000) else ''}")
print(f"  N7 both together: {joint} of 500 (not binding) | N1 at the step limit: S-16F {limits[0]}, S-14RF {limits[1]}")
o = next(r for r in R if r["pool"] == "one"); c = o["conditions"]
def dec(cond, k): x = c[cond]["columns"][k]; d = Z.passes(x["n"], F(x["sum"]), F(x["squares"]))[0] if x["n"] >= 990 else None; (bad.append((cond, k)) if d != x["passes"] else None); return d
T = (dec("T", "C2"), dec("T", "C4")); N = (dec("N6", "C2"), dec("N6", "C4")); I = c["identities"]
one = {"T passes": T == (True, True), "N6 fails": N == (False, False), "T exact": (c["T"]["checked"], c["T"]["broken"]) == (o["eligible"], 0), "N6 exact": (c["N6"]["checked"], c["N6"]["broken"]) == (1000, 0),
       "identities": I["checked"] == dict.fromkeys(("equal", "copying", "s14rf", "weights_one"), 1000) and not any(I["broken"].values()), "examples": c["examples"]["holds"] == {"weights": True, "one_check": True}}
print("  one:", one, "| moved by other starts", c["start"]["moved"]); ok &= all(one.values()) and not bad
print("OWN VERDICT (without the large generator tests):", "met" if ok else "NOT met")
if (D/"GATE.json").exists():
    g = json.loads((D/"GATE.json").read_text(encoding="utf-8")); mine = {("false_passes",)+k: x.hits for k, x in L.items()}; theirs = {("false_passes", l["condition"], l["what"]): l["passes"] for l in g["lines"] if l["kind"] == "false_passes"}
    z = max(abs(l["z"]-L[l["condition"], l["what"]].z()) for l in g["lines"] if l["kind"] == "drift"); print("GATE.json: passed", g["passed"], "| lines", len(g["lines"]), "| same counts", mine == theirs, "| largest difference of z %.1e" % z, "| lines not met", [l for l in g["lines"] if not l["ok"]])
