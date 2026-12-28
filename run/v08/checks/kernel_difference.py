"""kernel_difference.py OTHER RUN: compares records of the same pairs computed with two OpenBLAS kernels.

RUN is the published run (kernel SkylakeX, AVX-512). OTHER was made afterwards on the same machine with OPENBLAS_CORETYPE=Haswell
(AVX2), from the same plan, for the pairs 100-124, 300-324, 600-624 and 900-924. Prints which fields differ and whether M and its mean
over the assignments change by the same amount for all six sets of degrees. Diagnostic only; no number of the study comes from here."""
import collections, json, sys
from fractions import Fraction as F
from pathlib import Path

def diff(x, y, p=""):
    if isinstance(x, dict):
        assert set(x) == set(y)
        for k in x: yield from diff(x[k], y[k], p + "/" + k)
    elif x != y: yield p

other, run = map(Path, sys.argv[1:]); fields, changed, n = collections.Counter(), [], 0
for f in sorted(other.glob("cift_*.json")):
    a, b = json.loads(f.read_bytes()), json.loads((run / f.name).read_bytes()); n += 1
    d = list(diff(a, b)); fields.update(p.replace("/" + p.split("/")[2], "/*") if p.startswith("/delta") else p.rsplit("/", 1)[0] + "/*" for p in d)
    if d:
        s = {F(a["M"][k]) - F(b["M"][k]) for k in b["M"]} | {F(a["delta"][k]["mean_m"]) - F(b["delta"][k]["mean_m"]) for k in b["delta"]}
        changed.append((b["index"], len(s) == 1, round(float(max(s, key=abs)), 5)))
print("pairs", n, "| records equal byte for byte", sum((other / f.name).read_bytes() == (run / f.name).read_bytes() for f in other.glob("cift_*.json")))
print("fields that differ:", ", ".join(sorted(fields)))
for i, same, x in changed: print(f"pair {i}: M changes by {x}, the same for all six sets of degrees and for the means over the assignments: {same}")
