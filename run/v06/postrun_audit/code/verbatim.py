import sys, re
ROOT = sys.argv[1]; sys.path.insert(0, ROOT)
from audit.v06.confirm import report as R, t2 as T2
txt = open(ROOT + "/prereg/PREREG_v0.6.md", encoding="utf-8").read()
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"(?m)^\s*> ?", " ", s)).strip()
T = norm(txt)
items = {}
for n in dir(R):
    v = getattr(R, n)
    if n.isupper() and isinstance(v, (str, tuple)):
        for i, s in enumerate((v,) if isinstance(v, str) else v):
            if isinstance(s, str) and len(s) > 25: items[f"R.{n}[{i}]"] = s
for n in ("READING_FIXED_SENTENCE", "NO_ROW_PREFIX", "UNCOVERED_SENTENCE"): items["T2." + n] = getattr(T2, n)
for i, r in enumerate(T2.READING_ROWS): items[f"T2.ROW{i}"] = "| " + " | ".join(r) + " |"
for k, s in items.items():
    print("OK " if norm(s) in T else "NOT VERBATIM", k, "" if norm(s) in T else s[:160])
