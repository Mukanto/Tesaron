"""Numbers for the v0.9 pre-registration, from the 1,000 exploration records alone (no new world is made).

Shares: the pair values are shifted so that the ratio of means is x; then experiments of 1,000 pairs are drawn with
replacement. This keeps the observed spread and the joint behaviour of the two tests.
"""
import json, sys
from fractions import Fraction as F
from math import sqrt
from pathlib import Path
import numpy as np
K=Path(__file__).resolve().parent.parent/"kesif_kosusu"/"kayit"
R=[json.loads(p.read_text(encoding="utf-8")) for p in sorted(K.glob("pair_*.json"))]
n=len(R); assert n==1000
ARMS=("s13","s14","s14r","s15c","s15","s16","s17","rho")
V={(w,a,q): np.array([float(F(r[w]["values"][a][q])) for r in R]) for w in ("on","off") for a in ARMS for q in ("G","Delta","delta_or","delta_d")}
def line(name,x):
    m,se=x.mean(),x.std(ddof=1)/sqrt(n); print(f"{name:26s} mean {m:+.6f} se {se:.6f} t {m/se:+.3f} 95% [{m-1.9623*se:+.6f}, {m+1.9623*se:+.6f}]")
for w in ("on","off"):
    print("==",w); g,d=V[w,"rho","G"],V[w,"rho","Delta"]; line("G(rho)",g); line("Delta(rho)",d)
    for a in ARMS[:-1]:
        x,y=V[w,a,"G"],V[w,a,"Delta"]; print(f"{a:5s} ratio G {x.mean()/g.mean():.3f} Delta {y.mean()/d.mean():.3f}"); line("  C2",x-g/2); line("  C4",y-d/2)
    for a in ("s14","s14r","s15c","s13","s15","s17"):
        line(f"s16-{a} G",V[w,"s16","G"]-V[w,a,"G"]); line(f"s16-{a} Delta",V[w,"s16","Delta"]-V[w,a,"Delta"])
print("== paired: on minus off, S-16")
for q in ("G","Delta"): line("s16 "+q,V["on","s16",q]-V["off","s16",q])
print("== parts of Delta (on)")
for q in ("delta_or","delta_d"):
    line("s16 "+q,V["on","s16",q]); line("rho "+q,V["on","rho",q]); print("  ratio %.3f"%(V["on","s16",q].mean()/V["on","rho",q].mean()))
print("== degrees and steps (on)")
D=[[F(x) for x in (r["on"]["degrees"]["s16"].values() if isinstance(r["on"]["degrees"]["s16"],dict) else r["on"]["degrees"]["s16"])] for r in R]
print("min %.4f max %.4f; pairs with a degree < 1/2: %d; at limit: %s"%(float(min(map(min,D))),float(max(map(max,D))),sum(any(x<F(1,2) for x in q) for q in D),sorted({str(r["on"]["at_limit"]) for r in R})[:3]))
P=[p for r in R for p in (r["on"]["pairs"].values() if isinstance(r["on"]["pairs"],dict) else r["on"]["pairs"])]; print("pair entry:",json.dumps(P[0])[:420])
C2=V["on","s16","G"]-V["on","rho","G"]/2; C4=V["on","s16","Delta"]-V["on","rho","Delta"]/2
print("corr C2,C4 %.3f"%np.corrcoef(C2,C4)[0,1])
c=1.7525; B=20000; rng=np.random.default_rng(20261229)
W=rng.multinomial(n,[1/n]*n,size=B).astype(float); Q=rng.multinomial(n,[1/n]*n,size=B).astype(float)
def tt(x):
    m=W@x/n; s2=(W@(x*x)-n*m*m)/(n-1); return m*sqrt(n)/np.sqrt(s2)
print("exploration taken as exact: %.4f"%((tt(C2)>=c)&(tt(C4)>=c)).mean())
sh=lambda x:(Q@x/n-x.mean())/(x.std(ddof=1)/sqrt(n))
print("with the exploration's own uncertainty: %.4f"%((tt(C2)+sh(C2)>=c)&(tt(C4)+sh(C4)>=c)).mean())
for x in (.50,.51,.52,.53,.54,.55,.56):
    a=tt(C2-C2.mean()+(x-.5)*V["on","rho","G"].mean())>=c; b=tt(C4-C4.mean()+(x-.5)*V["on","rho","Delta"].mean())>=c
    print("share %.2f: C2 %.3f C4 %.3f both %.3f"%(x,a.mean(),b.mean(),(a&b).mean()))
