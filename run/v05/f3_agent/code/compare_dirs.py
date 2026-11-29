"""Check that two output folders hold identical JSON files (determinism check), and list the Spearman values."""
import glob, json, os, sys

a, b = sys.argv[1], sys.argv[2]
fa = sorted(os.path.basename(f) for f in glob.glob(os.path.join(a, "*.json")))
fb = sorted(os.path.basename(f) for f in glob.glob(os.path.join(b, "*.json")))
assert fa == fb, (len(fa), len(fb))
diff = [f for f in fa if open(os.path.join(a, f), "rb").read() != open(os.path.join(b, f), "rb").read()]
print("files", len(fa), "differing", diff)
sp = []
for f in fa:
    if f == "verdict_table.json":
        continue
    o = json.load(open(os.path.join(a, f), encoding="utf-8"))
    sp.append(o["spearman"])
print("spearman exact zeros:", sum(1 for v in sp if v == 0), "nulls:", sum(1 for v in sp if v is None),
      "min abs:", min(abs(v) for v in sp if v is not None))
