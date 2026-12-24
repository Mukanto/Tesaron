import json, statistics as st, math
from collections import Counter
S = "E:/Independent/tasks/tesaron_v06_postrun/out/scratch/"; m = json.load(open(S + "mine.json")); c = Counter(); nrep = Counter(); tot = 0
cs = Counter()
for w in m:
    d = json.load(open(S + f"clone/run/v06/run-5cfa967cd6d57d6c/F3_INPUTS/attempt_{w['attempt']:02d}.json"))
    for f, cl in enumerate(w["claims"]):
        for t, (g, ok) in cl.items():
            a = t.split(" ")[1]; k = "class atom" if a.startswith("c") else ("held-out atom" if w["assignment"][a] == f else "atom of another fold"); c[(g, k)] += 1; tot += 1
    T = d["truth"]
    for r in d["reports"]: nrep[(r["polarity"], T[r["atom"]] is (r["polarity"] == "POS"))] += 1
print(tot, dict(c)); o = Counter()
for (g, k), n in c.items(): o[k] += n
print({k: (n, round(n / tot, 3)) for k, n in o.items()}); print("reports", dict(nrep))
# observed reporting rates against the generator's parameters
EX = json.load(open(S + "extra.json")); hit = [0, 0, 0, 0]; good = [0, 0]; exp = 0
import sys; sys.path.insert(0, S + "clone"); 
from audit.v06.confirm.worldpath import _generate
seeds = json.load(open(S + "myseeds.json"))
for a in range(30):
    w = _generate(seeds[f"world|{a}"]); base = set(w.base_facts); cand_t = len(base); cand_f = sum(1 for x in w.vocabulary if x.pred.startswith("r") and x not in w.true_atoms)
    nt = sum(r.atom in base for r in w.report_rows); nf = len(w.report_rows) - nt; hit[0] += nt; hit[1] += 8 * cand_t; hit[2] += nf; hit[3] += 8 * cand_f
    for r in w.report_rows: good[0] += (r.atom in w.true_atoms) == (r.polarity.name == "POS"); good[1] += 1; exp += w.source_reliabilities[r.source].value
print("reported: true base atoms", hit[0] / hit[1], "false atoms", hit[2] / hit[3], "| correct reports", good[0] / good[1], "expected", exp / good[1])
v = [eval(w["W"]["L"]["macro"]) for w in m]; mu = st.mean(v); s = st.pstdev(v); print("M_w skewness", round(sum((x - mu) ** 3 for x in v) / 30 / s ** 3, 2), "excess kurtosis", round(sum((x - mu) ** 4 for x in v) / 30 / s ** 4 - 3, 2))
