"""Descriptive numbers for draft 3 of the v0.9 texts, from the 1,000 records of the selection run. No rule depends on them."""
import json
from fractions import Fraction as F
from math import sqrt
from pathlib import Path
import numpy as np
K=Path(__file__).resolve().parent.parent/"secim_kosusu"/"kayit"; R=[json.loads((K/f"pair_{i:04d}.json").read_text()) for i in range(1000)]; n=1000
E=("s13","s14","s14r","s15c","s15","s16","s17","s14rf","s14f","s16f","own","rho")
V={(w,a,q):np.array([float(F(r[w]["values"][a][q])) for r in R]) for w in ("on","off") for a in E for q in ("G","Delta","delta_or","delta_d","M")}
def line(name,x): m,se=x.mean(),x.std(ddof=1)/sqrt(n); print(f"{name:22s} {m:+.6f} se {se:.6f} t {m/se:+.2f} 95% [{m-1.9623*se:+.5f}, {m+1.9623*se:+.5f}]")
for w in ("on","off"):
    print("==",w)
    for a in ("s14rf","s14f","s14","s14r","s15c"): line(f"s16f-{a} G",V[w,"s16f","G"]-V[w,a,"G"]); line(f"s16f-{a} Delta",V[w,"s16f","Delta"]-V[w,a,"Delta"])
    line("C2",V[w,"s16f","G"]-V[w,"rho","G"]/2); line("C4",V[w,"s16f","Delta"]-V[w,"rho","Delta"]/2)
    for q in ("delta_or","delta_d"): print(q,"ratio s16f %.3f s14rf %.3f"%tuple(V[w,a,q].mean()/V[w,"rho",q].mean() for a in ("s16f","s14rf")))
    for act in (True,False):
        P=[p for r in R for p in r[w]["pairs"] if p["active"]==act]
        for e in ("s16","s16f"):
            v=np.array([float(F(p["weight"][e])) for p in P if p["weight"][e] is not None]); print(e,"copying pair" if act else "independent",len(P),"mean v %.3f share<1 %.3f"%(v.mean(),(v<1).mean()))
P=[p for r in R for p in r["on"]["pairs"] if p["active"]]; c=np.array([float(p["c"]) for p in P]); v=np.array([float(F(p["weight"]["s16f"])) for p in P])
for a in range(4): s=(c>=a/4)&(c<(a+1)/4+(a==3)); print("c %.2f-%.2f n %d mean v %.3f"%(a/4,(a+1)/4,s.sum(),v[s].mean()))
C=np.array([sum(float(p["c"]) for p in r["on"]["pairs"] if p["active"]) for r in R])
for lo,hi in ((0,2/3),(2/3,4/3),(4/3,2.01)):
    s=(C>=lo)&(C<hi); print("c1+c2 %.2f-%.2f n %d "%(lo,hi,s.sum())+" ".join("%s %.3f/%.3f"%(a,V["on",a,"G"][s].mean()/V["on","rho","G"][s].mean(),V["on",a,"Delta"][s].mean()/V["on","rho","Delta"][s].mean()) for a in ("s14","s14r","s15c","s16","s14rf","s14f","s16f")))
D=[sorted(F(x) for x in r["on"]["degrees"]["s16f"].values()) for r in R]; gap=min(b-a for d in D for a,b in zip(d,d[1:]))
print("degrees min %.4f max %.4f smallest gap %.3g ties %d; pairs below 1/2 %d"%(float(min(d[0] for d in D)),float(max(d[-1] for d in D)),float(gap),sum(b==a for d in D for a,b in zip(d,d[1:])),sum(d[0]<F(1,2) for d in D)))
print("below_low on:",{k:sum(r["on"]["below_low"][k] for r in R) for k in ("s16f","s16","s14rf")},"off:",{k:sum(r["off"]["below_low"][k] for r in R) for k in ("s16f","s16","s14rf")})
for e in ("s14rf","s14f","s16f"): s=np.array([r["on"]["steps"][e] for r in R]); print("steps",e,"median",np.median(s),"max",s.max(),"limit",sum(r["on"]["at_limit"][e] for r in R))
print("corr C2 C4 %.3f"%np.corrcoef(V["on","s16f","G"]-V["on","rho","G"]/2,V["on","s16f","Delta"]-V["on","rho","Delta"]/2)[0,1])
A={k:np.array([float(F(r["on"]["values"]["s16f"][k])) for r in R]) for k in ("G","Delta")}; print("share of pairs with s16f G<=0: %.3f"%(A["G"]<=0).mean())
print("s14rf same degrees on/off:",sum(r["on"]["degrees"]["s14rf"]==r["off"]["degrees"]["s14rf"] for r in R)); w=np.array([(float(f["pi"]),f["wrong"]) for r in R for f in r["on"]["facts"]]); print("facts wrong %.3f; pi>1/2 among wrong %.3f, among right %.3f"%(w[:,1].mean(),(w[w[:,1]==1,0]>.5).mean(),(w[w[:,1]==0,0]>.5).mean()))
