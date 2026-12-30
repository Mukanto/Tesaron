"""Extra: do the tables of part 1 have the hashes that the records name?"""
import hashlib
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
same, other, unnamed = 0, [], set()
for i in range(0, 1000, 50):
    folder = os.path.join(ROOT, "inputs", "part1_tables", "pair_%04d" % i)
    with open(os.path.join(ROOT, "inputs", "part2_records", "cift_%04d.json" % i), encoding="utf-8") as fh:
        named = json.load(fh)["tables_sha256"]["on"]
    for w in ("A", "B"):
        for name in ("reports", "features", "true_atoms", "reliabilities"):
            with open(os.path.join(folder, w, name), "rb") as fh:
                h = hashlib.sha256(fh.read()).hexdigest()
            if name not in named.get(w, {}):
                unnamed.add(name)
            elif named[w][name] == h:
                same += 1
            else:
                other.append([i, w, name])
print("same:", same, "different:", other, "not named in the record:", sorted(unnamed))
