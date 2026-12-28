"""Numbers for sections 2 and 7 of the v0.8 pre-registration, from the 1,000 exploration records alone.

Shares: the pair values are shifted so that the ratio of means is x; then experiments of 1,000 pairs are drawn with
replacement. This keeps the observed spread and the joint behaviour of the tests; it uses no new world.
"""
import json
from fractions import Fraction as F
from math import sqrt
from pathlib import Path
import numpy as np
R=[json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path("kesif_kosusu").glob("pair_*.json"))]
v=lambda arm,q: np.array([float(F(r["values"][arm][q])) for r in R])
G={a:v(a,"G") for a in ("s12","s13","s14","r")}; D={a:v(a,"Delta") for a in ("s12","s13","s14","r")}
C=dict(C2=G["s13"]-G["r"]/2,C4=D["s13"]-D["r"]/2,D2=G["s14"]-G["s13"],D4=D["s14"]-D["s13"])
n=len(R); crit={"0.04":1.7525,"0.05":1.6464,"0.01":2.3301}
for k,x in C.items(): print(k,"mean %.6f sd %.4f t %.2f"%(x.mean(),x.std(ddof=1),x.mean()/x.std(ddof=1)*sqrt(n)))
print("SD(C2)/mean G(r) %.3f  SD(C4)/mean Delta(r) %.3f"%(C["C2"].std(ddof=1)/G["r"].mean(),C["C4"].std(ddof=1)/D["r"].mean()))
print("corr C2,C4 %.3f  D2,D4 %.3f"%(np.corrcoef(C["C2"],C["C4"])[0,1],np.corrcoef(C["D2"],C["D4"])[0,1]))
for a in ("s13","s14","r"):
    d=[float(F(x)) for r in R for x in r["degrees"][a].values()]; print(a,"degrees min %.4f max %.6f"%(min(d),max(d)))
print("pairs with an S-14 degree below 1/2:",sum(any(F(x)<F(1,2) for x in r["degrees"]["s14"].values()) for r in R),
      "| S-13:",sum(any(F(x)<F(1,2) for x in r["degrees"]["s13"].values()) for r in R))
rng=np.random.default_rng(20261228); B=20000
W=rng.multinomial(n,[1/n]*n,size=B).astype(float)
def tt(x):
    m=W@x/n; s2=(W@(x*x)-n*m*m)/(n-1); return m*sqrt(n)/np.sqrt(s2)
def both(a,b,c): return (tt(a)>=c)&(tt(b)>=c)
main=both(C["C2"],C["C4"],1.7525)
sec5=both(C["D2"],C["D4"],1.6464); sec1=both(C["D2"],C["D4"],2.3301)
print("exploration taken as the truth: main %.3f, second %.3f"%(main.mean(),np.where(main,sec5,sec1).mean()))
# own uncertainty of the exploration: centre itself drawn once more
P=rng.multinomial(n,[1/n]*n,size=B).astype(float)
def pred(a,b,c):
    ok=np.ones(B,bool)
    for x in (a,b): ok&= tt(x)+(P@x/n-x.mean())/(x.std(ddof=1)/sqrt(n))>=c
    return ok
pm=pred(C["C2"],C["C4"],1.7525); print("with the uncertainty of the exploration: main %.3f, second at 0.05 %.3f"%(pm.mean(),pred(C["D2"],C["D4"],1.6464).mean()))
for x in (.50,.51,.52,.53,.54,.55,.56):
    a=C["C2"]-C["C2"].mean()+(x-.5)*G["r"].mean(); b=C["C4"]-C["C4"].mean()+(x-.5)*D["r"].mean()
    A=tt(a)>=1.7525; Bb=tt(b)>=1.7525; print("share %.2f: C2 %.3f C4 %.3f both %.3f"%(x,A.mean(),Bb.mean(),(A&Bb).mean()))
