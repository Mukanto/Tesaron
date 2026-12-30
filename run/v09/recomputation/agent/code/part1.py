"""Part 1: the twenty pairs from their tables -> output/PAIRS.json."""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TABLES = os.path.join(ROOT, "inputs", "part1_tables")
OUT = os.path.join(ROOT, "output")


def one(index):
    A, B, links = core.read_pair(os.path.join(TABLES, "pair_%04d" % index))
    scorer = core.Scorer(B)
    extra = {"index": index, "n_or": len(scorer.or_claims), "n_d": len(scorer.d_claims)}
    if not scorer.eligible:
        return index, {"eligible": False}, extra
    rho = core.reference(A, B, links)
    L = core.learn(A)
    acc = core.accuracies(B)
    deg = {"s14rf": L["s14rf"], "s16f": L["s16f"], "rho": rho}
    m = core.measures(scorer, acc, deg)
    rec = {"eligible": True, "rho": core.fd(rho), "s14rf": core.fd(L["s14rf"]),
           "s16f": core.fd(L["s16f"]), "steps": L["steps"], "at_limit": L["at_limit"],
           "accuracy": core.fd(acc), "G": core.fd(m["G"]), "M": core.fd(m["M"]),
           "Delta": core.fd(m["Delta"]), "C2": core.fs(m["C2"]), "C4": core.fs(m["C4"])}
    extra["weights"] = {"-".join(sorted(k)): core.fs(v) for k, v in L["weights"].items()}
    extra["qc"] = L["qc"]
    extra["auc"] = {a: core.fd(v) for a, v in m["auc"].items()}
    extra["members"] = [v.hex() for v in scorer.member_values]
    low = [v for v in scorer.member_values if v < 0.5]
    high = [v for v in scorer.member_values if v >= 0.5]
    fl = [f for a in core.ARMS for f in core.as_floats(deg[a])]
    extra["degree_among_low"] = sum(f <= max(low) for f in fl)
    extra["degree_among_high"] = sum(f >= min(high) for f in fl)
    return index, rec, extra


if __name__ == "__main__":
    target = sys.argv[1]                         # name of the output file, relative to output
    path = os.path.join(OUT, target)
    if os.path.exists(path):
        raise SystemExit("refusing to overwrite " + path)
    idx = list(range(0, 1000, 50))
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(one, idx))
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({str(i): r for i, r, _ in res}, fh, indent=1)
        fh.write("\n")
    with open(os.path.join(OUT, "scratch", "part1_extra_" + os.path.basename(target)), "w",
              encoding="utf-8", newline="\n") as fh:
        json.dump([e for _, _, e in res], fh, indent=1)
    print("written", path)
