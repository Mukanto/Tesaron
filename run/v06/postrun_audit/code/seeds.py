"""Own derivation of the 1,473 seeds from section 7; arrays with NumPy."""
import json, hashlib
import numpy as np
C = "E:/Independent/tasks/tesaron_v06_postrun/out/scratch/clone/"; R = C + "run/v06/run-5cfa967cd6d57d6c/"
core = json.load(open(C + "prereg/v06/FREEZE_v0.6.json"))["core_sha256"]; salt = json.load(open(C + "run/v06/SALT.json"))["salt"]
order = [(r, i) for r in ("world", "encoding", "split") for i in range(64)] + [("bootstrap", 0)] + [("perm", i) for i in range(1280)]
got = {}; used = set(); rows = []
for role, i in order:
    k = 0
    while True:
        t = f"{core}|{salt}|{role}|{i}" + ("" if k == 0 else f"|{k}")
        s = 2_000_000_000 + int(hashlib.sha256(t.encode()).hexdigest()[:16], 16) % 1_000_000_000
        if s not in used: break
        k += 1
    used.add(s); got[(role, i)] = s; rows.append((role, i, k, s))
tab = json.load(open(R + "RUN_MANIFEST.json"))["seed_table"]
theirs = [(r["role"], r["index"], r["k"], int(r["seed"])) if isinstance(r, dict) else tuple(r) for r in tab]
print("n", len(rows), "distinct", len(used), "equal in order", rows == theirs, "k>0:", sum(r[2] > 0 for r in rows)); print(tab[0])
json.dump({f"{r}|{i}": s for (r, i), s in got.items()}, open("E:/Independent/tasks/tesaron_v06_postrun/out/scratch/myseeds.json", "w"))
ok = True; bal = []
for a in range(30):
    d = json.load(open(R + f"F3_INPUTS/attempt_{a:02d}.json", encoding="utf-8")); n = sum(1 for x in d["vocabulary"] if not x.startswith("c"))
    p = np.random.Generator(np.random.PCG64(got[("split", a)])).permutation(n).tolist(); q = d["split_permutation"]
    ok &= p == q["values"] and q["provenance"] == {"role": "split", "attempt": a, "seed": str(got[("split", a)])}
b = json.load(open(R + "F3_INPUTS/BOOTSTRAP.json")); m = np.random.Generator(np.random.PCG64(got[("bootstrap", 0)])).integers(0, 30, size=(10000, 30)).tolist()
print("30 split permutations equal", ok, "| bootstrap equal", m == b["rows"], b["provenance"], "seed ok", b["provenance"]["seed"] == str(got[("bootstrap", 0)]))
