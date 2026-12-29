"""Descriptive look at the exploration records: how S-16 discounts, and how the arms depend on the amount of copying."""
import json
from fractions import Fraction as F
from math import sqrt
from pathlib import Path
import numpy as np
K=Path(__file__).resolve().parent.parent/"kesif_kosusu"/"kayit"
R=[json.loads(p.read_text(encoding="utf-8")) for p in sorted(K.glob("pair_*.json"))]
lst=lambda x: list(x.values()) if isinstance(x,dict) else x
print("keys of a pair record:",list(R[0]["on"]["pairs"][0]) if isinstance(R[0]["on"]["pairs"],list) else "dict"); print("record keys:",list(R[0]),"| on:",list(R[0]["on"]))
for w in ("on","off"):
    for act in (True,False):
        P=[p for r in R for p in lst(r[w]["pairs"]) if p["active"]==act]
        v=np.array([float(F(p["weight"]["s16"])) if isinstance(p["weight"]["s16"],str) else float(p["weight"]["s16"]) for p in P]); h=np.array([p["h"] for p in P])
        print(w,"copying pair" if act else "independent pair",len(P),"mean h %.2f  mean v %.3f  share v<1 %.3f  v<1/2 %.3f"%(h.mean(),v.mean(),(v<1).mean(),(v<.5).mean()))
P=[p for r in R for p in lst(r["on"]["pairs"]) if p["active"]]; c=np.array([float(p["c"]) for p in P]); v=np.array([float(F(p["weight"]["s16"])) for p in P])
for a in range(4): s=(c>=a/4)&(c<(a+1)/4+(a==3)); print("c %.2f-%.2f n %d mean v %.3f"%(a/4,(a+1)/4,s.sum(),v[s].mean()))
C=np.array([sum(float(p["c"]) for p in lst(r["on"]["pairs"]) if p["active"]) for r in R])
g=lambda a,q:np.array([float(F(r["on"]["values"][a][q])) for r in R])
for lo,hi in ((0,2/3),(2/3,4/3),(4/3,2.01)):
    s=(C>=lo)&(C<hi); print("c1+c2 %.2f-%.2f n %d "%(lo,hi,s.sum())+" ".join("%s %.3f/%.3f"%(a,g(a,"G")[s].mean()/g("rho","G")[s].mean(),g(a,"Delta")[s].mean()/g("rho","Delta")[s].mean()) for a in ("s14","s14r","s15c","s16","s17")))
C2=g("s16","G")-g("rho","G")/2; C4=g("s16","Delta")-g("rho","Delta")/2
sk=lambda x:float((((x-x.mean())/x.std())**3).mean()); print("skewness C2 %.2f C4 %.2f"%(sk(C2),sk(C4)))
rng=np.random.default_rng(912); n=1000; k=[0,0,0]; N=0; c0=1.7525
a=C2-C2.mean(); b=C4-C4.mean()
for _ in range(20):
    W=rng.multinomial(n,[1/n]*n,size=10000).astype(float); N+=10000
    t=lambda x:(lambda m:m*sqrt(n)/np.sqrt((W@(x*x)-n*m*m)/(n-1)))(W@x/n)
    p=t(a)>=c0; q=t(b)>=c0; k[0]+=p.sum(); k[1]+=q.sum(); k[2]+=(p&q).sum()
print("at exactly one half, %d resampled studies: C2 %.4f C4 %.4f both %.4f"%(N,*[x/N for x in k]))
