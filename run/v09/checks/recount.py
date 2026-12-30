"""recount.py RECORDS: C2 and C4 of the v0.9 run again, from the raw records alone; standard library, no code of the study."""
import json, math, sys
from fractions import Fraction as F
from pathlib import Path
sys.set_int_max_str_digits(0)
R = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(sys.argv[1]).glob("cift_*.json"))]
print("records", len(R), "| indices 0..999 once each", sorted(r["index"] for r in R) == list(range(1000)), "| eligible", sum(r["eligible"] for r in R))
on = [r["on"] for r in R if r["eligible"]]; n = len(on)
g = {e: [F(r["G"][e]) for r in on] for e in ("s16f", "s14rf", "s14f", "rho")}; d = {e: [F(r["delta"][e]["Delta"]) for r in on] for e in g}
for name, v, pub in (("C2", g, "C2"), ("C4", d, "C4")):
    x = [a - b / 2 for a, b in zip(v["s16f"], v["rho"])]
    m = sum(x) / n; s2 = sum((y - m) ** 2 for y in x) / (n - 1)
    print(name, "as recorded", x == [F(r[pub]) for r in on], "| mean %.6f | variance %.9f | t(%d) = %.3f" % (m, s2, n - 1, float(m) / math.sqrt(float(s2) / n)))
    print("   ratios of the means to rho:", {e: round(float(sum(v[e]) / sum(v["rho"])), 4) for e in ("s16f", "s14rf", "s14f")})
