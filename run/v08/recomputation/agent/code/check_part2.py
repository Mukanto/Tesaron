"""Second route for TESTS.json, and a test that the comparisons of part2.py can find a difference.
Reads the records and TESTS.json; tampered copies go to output/scratch/tamper and are removed again."""
import contextlib
import io
import json
import math
import shutil
import statistics
from fractions import Fraction as F
from pathlib import Path

import part2 as P2
from test_tstat import by_integration

T = json.loads((P2.OUT / "TESTS.json").read_text(encoding="utf-8"))
recs = [json.loads(f.read_text(encoding="utf-8")) for f in P2.RECORDS.iterdir()]
recs = [r for r in recs if r["eligible"]]


def g(d, a):                                                     # G from the order of the sources by degree
    names = sorted(d, key=lambda s: F(d[s]))
    tot = F(0)
    for i, lo in enumerate(names):
        for hi in names[i + 1:]:
            if F(d[lo]) != F(d[hi]):
                tot += F(a[hi]) - F(a[lo])
    return tot / 28


vals = {"C2": [], "C4": [], "D2": [], "D4": []}
for r in recs:
    G = {k: g(r["degrees"][k], r["accuracies"]) for k in ("s13", "s14", "r")}
    D = {k: F(r["delta"][k]["Delta"]) for k in G}
    vals["C2"].append(G["s13"] - G["r"] / 2)
    vals["C4"].append(D["s13"] - D["r"] / 2)
    vals["D2"].append(G["s14"] - G["s13"])
    vals["D4"].append(D["s14"] - D["s13"])
passed = {}
for k, v in vals.items():
    t = T[k]
    assert t["alpha"] == (0.04 if k[0] == "C" else 0.05 if T["main_claim"] else 0.01)
    m, s2 = statistics.mean(v), statistics.variance(v)
    assert str(m) == t["mean"] and str(s2) == t["variance"]
    x = float(m) * math.sqrt(len(v)) / math.sqrt(float(s2))
    assert abs(x / t["t"] - 1) < 1e-12
    assert abs(by_integration(x, len(v) - 1) / t["p"] - 1) < 1e-10
    passed[k] = x >= t["critical"]
    assert passed[k] == t["passes"] == (t["p"] <= t["alpha"])
assert T["n"] == len(recs) and T["main_claim"] == (passed["C2"] and passed["C4"])
assert T["second_claim"] == (passed["D2"] and passed["D4"])
print("TESTS.json: second route agrees")

# tampering: each change must be found
keep = (P2.OUT / "TESTS.json").read_bytes()
report = (P2.OUT / "scratch" / "part2_report.json").read_bytes()
tmp = P2.OUT / "scratch" / "tamper"
real = P2.RECORDS


def run(change, index):
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir()
    for f in real.iterdir():
        (tmp / f.name).write_bytes(f.read_bytes())
    f = tmp / f"cift_{index:04d}.json"
    r = json.loads(f.read_text(encoding="utf-8"))
    change(r)
    f.write_text(json.dumps(r), encoding="utf-8")
    P2.RECORDS = tmp
    with contextlib.redirect_stdout(io.StringIO()):
        P2.main()
    return json.loads((P2.OUT / "scratch" / "part2_report.json").read_text(encoding="utf-8"))


def bump(*path, by=F(1, 10 ** 9)):
    def change(r):
        for p in path[:-1]:
            r = r[p]
        r[path[-1]] = str(F(r[path[-1]]) + by)
    return change


try:
    for path in (("C2",), ("C4",), ("D2",), ("D4",), ("G", "s13"), ("accuracies", "s3"), ("degrees", "s13", "s2"),
                 ("delta", "s14", "Delta"), ("M", "r")):
        by = F(1, 7) if path[0] == "degrees" else F(1, 10 ** 9)
        rep = run(bump(*path, by=by), 50)
        assert rep["problems"] or rep["differences_part1"], path
        assert rep["differences_part1"], path
    rep = run(bump("degrees", "s14", "s0"), 50)
    assert [d[1] for d in rep["differences_part1"]] == ["degrees s14"] and "within" in rep["differences_part1"][0][3]
    rep = run(lambda r: r.update(steps=r["steps"] + 1), 50)
    assert rep["differences_part1"]
    rep = run(bump("C2"), 51)                                    # a pair outside part 1
    assert rep["problems"] and not rep["differences_part1"]
    print("tampered records: every change was found")
finally:
    P2.RECORDS = real
    (P2.OUT / "TESTS.json").write_bytes(keep)
    (P2.OUT / "scratch" / "part2_report.json").write_bytes(report)
    shutil.rmtree(tmp, ignore_errors=True)
