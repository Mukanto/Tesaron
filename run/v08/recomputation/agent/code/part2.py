"""Part 2: the four tests from all records (writes output/TESTS.json) and the comparison of part 1
with the records (prints; writes output/scratch/part2_report.json). PAIRS.json is only read."""
import hashlib
import json
from fractions import Fraction
from pathlib import Path

import recompute as R
import tstat as S

ROOT = Path(__file__).resolve().parents[2]
RECORDS = ROOT / "inputs" / "part2_records"
OUT = ROOT / "output"
ARMS = ("s13", "s14", "r")
HALF = Fraction(1, 2)


def fr(x):
    """fractions come as strings; floats are refused, they would not be exact"""
    if isinstance(x, bool) or isinstance(x, float):
        raise TypeError(x)
    return Fraction(x)


def by_source(v):
    if isinstance(v, dict):
        assert sorted(v) == [f"s{s}" for s in range(8)], v
        return [fr(v[f"s{s}"]) for s in range(8)]
    assert len(v) == 8
    return [fr(x) for x in v]


def low_order_variants(folder, degrees):
    """M in B for the three possible orders of the two far memberships (they are equal up to the last digit)"""
    B = R.load_world(folder / "B")
    mem = R.memberships(B)
    out = {}
    for name, low in (("equal", (0.0077, 0.0077)), ("c0<c1", (0.0076, 0.0077)), ("c0>c1", (0.0077, 0.0076))):
        m2 = {k: (low[int(k[0][1])] if u < 0.5 else 0.9995) for k, u in mem.items()}
        out[name] = R.m_own(R.closure(B, m2), degrees)
    return out


def main():
    files = sorted(RECORDS.iterdir())
    raw = [json.loads(f.read_bytes().decode("utf-8")) for f in files]
    problems = []
    idx = [r["index"] for r in raw]
    if sorted(idx) != list(range(1000)):
        problems.append("indices are not 0..999, each once")
    for f, r in zip(files, raw):
        if f.name != f"cift_{r['index']:04d}.json":
            problems.append(f"file name and index differ: {f.name}")
    recs = {r["index"]: r for r in raw}
    elig = [i for i in sorted(recs) if recs[i]["eligible"] is True]
    inel = [i for i in sorted(recs) if recs[i]["eligible"] is False]
    assert len(elig) + len(inel) == len(recs)

    cols = {k: [] for k in ("C2", "C4", "D2", "D4")}
    for i in elig:
        r = recs[i]
        d = {a: by_source(r["degrees"][a]) for a in ARMS}
        acc = by_source(r["accuracies"])
        g = {a: R.g_value(d[a], acc) for a in ARMS}
        dl = {a: fr(r["delta"][a]["Delta"]) for a in ARMS}
        own = {"C2": g["s13"] - HALF * g["r"], "D2": g["s14"] - g["s13"],
               "C4": dl["s13"] - HALF * dl["r"], "D4": dl["s14"] - dl["s13"]}
        for a in ARMS:
            if fr(r["G"][a]) != g[a]:
                problems.append(f"pair {i}: G {a} of the record differs from degrees and accuracies")
        for k, v in own.items():
            if fr(r[k]) != v:
                problems.append(f"pair {i}: {k} of the record differs from its parts")
            cols[k].append(fr(r[k]))
        for a in ARMS:                                       # the record in itself
            x = {k: fr(v) for k, v in r["delta"][a].items() if k != "method"}
            if not (x["M"] == fr(r["M"][a]) == (x["auc_or"] + x["auc_d"]) / 2
                    and x["mean_m"] == (x["mean_or"] + x["mean_d"]) / 2
                    and x["Delta"] == x["M"] - x["mean_m"] == (x["delta_or"] + x["delta_d"]) / 2):
                problems.append(f"pair {i}: delta {a} of the record is not consistent in itself")
        if not all(0 < v < 1 for a in ARMS for v in d[a]):
            problems.append(f"pair {i}: a degree outside (0,1)")
    for field in ("core_sha256", "code_sha256", "plan_sha256", "mod"):
        if len({r.get(field) for r in raw}) != 1:
            problems.append(f"{field} is not the same in all records")
    if len({r["seed"] for r in raw}) != len(raw):
        problems.append("a seed occurs twice")
    for f in sorted(R.TABLES.iterdir()):                     # the tables of part 1 are those of the records
        for w in "AB":
            for name, h in recs[int(f.name[5:])]["tables_sha256"][w].items():
                if hashlib.sha256((f / w / name).read_bytes()).hexdigest() != h:
                    problems.append(f"{f.name}/{w}/{name}: SHA-256 differs from the record")

    res = S.decide(cols, len(inel), S.critical_values())
    (OUT / "TESTS.json").write_bytes((json.dumps(res, indent=1) + "\n").encode("utf-8"))

    # part 1 against the records
    pairs = json.loads((OUT / "PAIRS.json").read_text(encoding="utf-8"))
    diffs, max_gap = [], Fraction(0)
    for key, mine in pairs.items():
        r = recs[int(key)]
        if mine["eligible"] != r["eligible"]:
            diffs.append((key, "eligible"))
            continue
        if not mine["eligible"]:
            continue
        for a in ("s13", "r"):
            rec = by_source(r["degrees"][a])
            own = by_source(mine["s13"]) if a == "s13" else \
                [R.load_world(R.TABLES / f"pair_{int(key):04d}" / "A")["rel"][s] for s in range(8)]
            if rec != own:
                diffs.append((key, f"degrees {a}"))
        gap = max(abs(x - y) for x, y in zip(by_source(mine["s14"]), by_source(r["degrees"]["s14"])))
        max_gap = max(max_gap, gap)
        if gap:
            diffs.append((key, "degrees s14", str(gap), "within 1e-8" if gap <= Fraction(1, 10 ** 8) else "BEYOND 1e-8"))
        if by_source(mine["accuracy"]) != by_source(r["accuracies"]):
            diffs.append((key, "accuracy"))
        for a in ARMS:
            if fr(mine["G"][a]) != fr(r["G"][a]):
                diffs.append((key, f"G {a}"))
            if fr(mine["Delta"][a]) != fr(r["delta"][a]["Delta"]):
                diffs.append((key, f"Delta {a}"))
            if fr(mine["M"][a]) != fr(r["M"][a]):
                deg = by_source(r["degrees"][a])
                var = low_order_variants(R.TABLES / f"pair_{int(key):04d}", deg)
                diffs.append((key, f"M {a}", "mine: " + ",".join(n for n, v in var.items() if v == fr(mine["M"][a])),
                              "record: " + ",".join(n for n, v in var.items() if v == fr(r["M"][a]))))
        for k in ("C2", "C4", "D2", "D4"):
            if fr(mine[k]) != fr(r[k]):
                diffs.append((key, k))
        for k in ("steps", "at_limit"):
            for name in (k, "s14_" + k):
                if name in r and r[name] != mine[k]:
                    diffs.append((key, k, r[name], mine[k]))
    rep = {"records": len(recs), "eligible": len(elig), "dropped": len(inel), "problems": problems,
           "differences_part1": diffs, "largest_gap_s14": str(max_gap),
           "sha256_PAIRS": hashlib.sha256((OUT / "PAIRS.json").read_bytes()).hexdigest()}
    (OUT / "scratch" / "part2_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1)[:6000])


if __name__ == "__main__":
    main()
