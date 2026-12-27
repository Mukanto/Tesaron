"""My own recount of the three tests from the raw records of the run (exact fractions; no code of the study)."""
import json, sys, math
from fractions import Fraction as F
from pathlib import Path
rec=[json.loads(p.read_text(encoding="utf-8")) for p in sorted((Path(sys.argv[1])/"kayit").glob("*.json"))]
assert sorted(r["index"] for r in rec)==list(range(1000)); el=[r for r in rec if r["eligible"]]; n=len(el)
def delta(r,k):
    d={a:F(v) for a,v in r["delta"][k].items() if a!="method"}
    x=(d["auc_or"]-d["mean_or"]+d["auc_d"]-d["mean_d"])/2; assert x==d["Delta"]==d["M"]-d["mean_m"]; return x
V={"C2":[],"C4":[],"K":[]}; S={k:[] for k in ("GL","Gr","DL","Dr")}; bad=0
for r in el:
    G={k:F(v) for k,v in r["G"].items()}; dl,dr=delta(r,"rules"),delta(r,"r")
    v={"C2":G["rules"]-G["r"]/2,"C4":dl-dr/2,"K":G["rules"]-G["no_rules"]}
    bad+=sum(F(r[k])!=v[k] for k in v)
    for k in v: V[k].append(v[k])
    for k,x in zip(S,(G["rules"],G["r"],dl,dr)): S[k].append(x)
print("eligible",n,"record values that differ from my own",bad)
for k,crit in (("C2",1.7524687543425324),("C4",1.7524687543425324),("K",2.330086419039457)):   # 999 degrees of freedom; 0.04, 0.04, 0.01
    v=V[k]; m=sum(v)/n; var=sum((x-m)**2 for x in v)/(n-1); t=float(m)/math.sqrt(float(var)/n)
    print(f"{k}: mean {float(m):.6f}  t {t:.4f}  critical {crit:.4f}  passes {t>crit}")
print("ratio of means: G",round(float(sum(S["GL"])/sum(S["Gr"])),6)," delta",round(float(sum(S["DL"])/sum(S["Dr"])),6))
print("pairs with learned value below 0: G",sum(x<0 for x in S["GL"])," delta",sum(x<0 for x in S["DL"]))
