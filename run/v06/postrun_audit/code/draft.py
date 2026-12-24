import re, json
from collections import Counter
B = "E:/Independent/tasks/tesaron_v06_postrun/"; S = B + "out/scratch/"; R = S + "clone/run/v06/run-5cfa967cd6d57d6c/"
rep = open(R + "REPORT.txt", encoding="utf-8").read().split("\n"); dr = open(B + "part2/REPORT_v0.6_DRAFT.md", encoding="utf-8").read().split("\n"); pre = open(S + "clone/prereg/PREREG_v0.6.md", encoding="utf-8").read()
norm = lambda s: re.sub(r"\s+", " ", s).strip(); PT = norm(re.sub(r"(?m)^\s*> ?", " ", pre))
print("== fixed text lines of REPORT.txt not found word by word in the PREREG:")
for l in rep:
    if len(l) > 45 and not re.search(r"mean -?\d|: min \d", l) and norm(l.replace("=> ", "")) not in PT: print("  ", l[:170])
Rl = Counter(l.rstrip() for l in rep if l.strip()); code = False; q = []
for l in dr:
    if l.startswith("```"): code = not code; continue
    if code or l.startswith(">"): q.append(l if code else l[1:].strip())
print("== quoted lines of the draft not in REPORT.txt:")
used = Counter()
for l in q:
    if l.strip():
        used[l.rstrip()] += 1
        if used[l.rstrip()] > Rl[l.rstrip()]: print("  ", l[:200])
print("== lines of REPORT.txt not quoted in the draft:")
D = Counter(x.strip(" >").rstrip() for x in dr)
for l, c in Rl.items():
    if D[l.strip()] < c: print("  ", c, D[l.strip()], l[:160])
for s in ("The 5% level of the H1 test is nominal. It assumes that the t distribution describes the standardized mean of 30 world values when their expectation is 0.50; this has not been established for the system's own scores.", "The identity was checked on the unrounded values; the rounded numbers need not add up."):
    print("replacement in PREREG", s in PT, "in draft", s in norm("\n".join(dr)))
man = json.load(open(R + "RUN_MANIFEST.json")); print(json.dumps(man["checks"])[:900]); print(man["configuration"])
