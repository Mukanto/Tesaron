"""Writes PAIRS.json once, from the checked result of part1.py, and prints its SHA-256 and the time."""
import datetime
import hashlib
import json
import os
import re
from fractions import Fraction

O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
with open(os.path.join(O, "scratch", "part1_candidate.json"), "rb") as f:
    raw = f.read()
d = json.loads(raw)
keys = ["eligible", "L", "no_rules", "accuracy", "G_L", "G_0", "G_r", "M_L", "M_r", "Delta_L", "Delta_r", "C2", "C4", "K"]
assert list(d) == [str(i) for i in range(0, 1000, 50)]


def ok(s):
    return bool(re.fullmatch(r"-?\d+(/[1-9]\d*)?", s)) and str(Fraction(s)) == s


for v in d.values():
    if v["eligible"]:
        assert list(v) == keys
        assert all(ok(v[k]) for k in keys[4:]) and all(len(v[k]) == 8 and all(map(ok, v[k].values())) for k in keys[1:4])
    else:
        assert list(v) == ["eligible"]
with open(os.path.join(O, "PAIRS.json"), "xb") as f:
    f.write(raw)
with open(os.path.join(O, "PAIRS.json"), "rb") as f:
    print("SHA-256", hashlib.sha256(f.read()).hexdigest())
print("time", datetime.datetime.now().astimezone().isoformat(timespec="seconds"))
with open(os.path.join(O, "scratch", "part1_details.json"), encoding="utf-8") as f:
    det = json.load(f)
for name in next(iter(det.values()))["variants"]:
    print(name, "pairs in which M_L or M_r differs from PAIRS.json:",
          sum(x["variants"][name] != {k: d[i][k] for k in ("M_L", "M_r")} for i, x in det.items() if x))
