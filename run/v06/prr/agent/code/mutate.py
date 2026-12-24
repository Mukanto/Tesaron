"""Sensitivity test of verify.py: write a copy of the result with one small change in each of many fields to scratch."""
import json, os, sys
task = sys.argv[1]
with open(os.path.join(task, "output", "PRR_RESULT.json"), encoding="utf-8") as fh:
    R = json.load(fh)
w = R["worlds"]
n = 0
def ch(o, k):
    global n
    n += 1
    v = o[k]
    o[k] = (not v) if isinstance(v, bool) else v + 1 if isinstance(v, int) else "1/7" if "/" in v else repr(float(v) * (1 + 1e-12))
c = next(iter(R["attempts"][3]["folds"][2]["claims"].values())); ch(c, "correct")
a = R["attempts"][4]["assignment"]; k = next(iter(a)); a[k] = (a[k] + 1) % 4; n += 1
ch(w[5]["folds"][1]["s12"]["sources"]["s3"], "c_s")
w[6]["folds"][0]["s12"]["implicated"].append("zz"); n += 1
s = w[7]["folds"][3]["scores_L"]; ch(s, next(iter(s)))
ch(w[8]["folds"][0]["auc_L"]["D"], "ties"); ch(w[9]["folds"][0], "macro_L"); ch(w[10]["folds"][2]["mirror"], "OC")
ch(w[11]["folds"][2]["E"], "c"); ch(w[12]["folds"][2]["E"]["auc"]["OR"], "wins")
for i, q in enumerate(("M", "n", "rOC", "kOR", "kD")):
    ch(w[13 + i]["folds"][i % 4]["S"]["features"][q], 2)
m = w[18]["folds"][0]["S"]["matching"]; m[0], m[1] = m[1], m[0]; n += 1
ch(w[19]["folds"][0]["S"]["permutations"][9], "D"); ch(w[20]["folds"][0]["S"]["mean"], "OR")
ch(w[21], "M_L"); ch(w[22], "M_S"); ch(w[23]["delta_h3"], "D"); ch(w[24]["h2"]["OC"], "Het"); ch(w[25]["mirror"], "M_rev")
ch(R["h1"], "variance"); ch(R["bootstrap"], "lower_bound"); ch(R["components"]["D"], "q1"); ch(R["h3"]["summaries"]["OR"], "sd")
ch(R["h2"]["intervals"]["Het"], 1); ch(R["selection"], "n_attempts"); ch(R["mirror"], "t_rev")
with open(os.path.join(task, "output", "scratch", "mutated.json"), "w", encoding="utf-8") as fh:
    json.dump(R, fh)
print("changes:", n)
