"""Sanity breakdown of the run1 per-world files (scratch only): wrong share by kind (class/relation) x derived."""
import glob, json, os, sys
from collections import Counter

d = sys.argv[1]
inp = sys.argv[2]
tot = {"learned": Counter(), "given": Counter()}
obs_rel_given = Counter()
for f in sorted(glob.glob(os.path.join(d, "*.json"))):
    if f.endswith("verdict_table.json"):
        continue
    o = json.load(open(f, encoding="utf-8"))
    w = json.load(open(os.path.join(inp, os.path.basename(f)), encoding="utf-8"))
    for sysname in ("learned", "given"):
        for a, s in o[sysname]["statements"].items():
            kind = "class" if a.startswith("c") else "rel"
            key = (kind, "der" if s["derived"] else "obs", s["value"])
            tot[sysname][key + ("n",)] += 1
            if not s["correct"]:
                tot[sysname][key + ("wrong",)] += 1
    # observed relation statements in given system: wrong share vs reporting source reliability
for sysname in tot:
    print(sysname)
    keys = sorted({k[:3] for k in tot[sysname]})
    for k in keys:
        n = tot[sysname][k + ("n",)]
        wr = tot[sysname][k + ("wrong",)]
        print("  ", k, "n", n, "wrong", wr, "share", round(wr / n, 3) if n else None)
