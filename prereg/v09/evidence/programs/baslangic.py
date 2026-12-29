"""Descriptive: do the degrees of S-16F depend on the start of the iteration? Second way of facts/, other starts, on records
of the selection run. The definition (start 3/4) does not change. baslangic.py FIRST LAST"""
import sys,json
from fractions import Fraction as F
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent; sys.path.insert(0,str(H.parent/"v09")); sys.dont_write_bytecode=True
import locate  # noqa: F401
from worlds import spec3
from evaluation import as_adapted
from counting import checks
from facts import second as S
a,b=int(sys.argv[1]),int(sys.argv[2]); out=[]
def solve(system,v,q):
    for k in range(50000):
        new,_=system.step(q,v); d=np.abs(new-q).max(); q=new
        if d<1e-12: break
    return q
def full(ad,start):
    found=checks.by_scan(ad); facts=S.facts_of(found,ad); names=(*ad.sources,checks.CLASS_FACTS); of=S.agreements(ad)
    three=[c for c in found if len(c.members)==3 and all(m.report for m in c.members)]
    q=solve(S.System(three,facts,names),np.ones(len(three)),start.copy()); an=S._degrees(ad.sources,q)
    w={k:S.weight_s16(an[k[0]]*an[k[1]]+(1-an[k[0]])*(1-an[k[1]]),m,h) for k,(m,h) in of.items() if h}
    oth=[c for c in found if len(c.members)==2 or all(m.report for m in c.members)]; v=np.array([float(w[tuple(sorted(m.owner for m in c.members))]) if len(c.members)==2 and c.holds else 1. for c in oth])
    d=S._degrees(ad.sources,solve(S.System(oth,facts,names),v,start.copy())); return [float(d[s]) for s in sorted(d)]
for i in range(a,b):
    r=json.loads((H.parent/"secim_kosusu/kayit"/f"pair_{i:04d}.json").read_text()); p=spec3.generate_pair(i,namespace="diagnostic",prefix="v09-select/"); ad=as_adapted(p.on.A.system_input); n=len(ad.sources)+1
    rng=np.random.default_rng([929,i]); L=[full(ad,x) for x in (np.full(n,.75),np.full(n,.55),np.full(n,.95),rng.uniform(.55,.95,n),rng.uniform(.55,.95,n))]
    names=sorted(r["on"]["degrees"]["s16f"]); assert max(abs(float(F(r["on"]["degrees"]["s16f"][s]))-x) for s,x in zip(names,L[0]))<1e-8
    acc=np.array([float(F(r["on"]["accuracies"][s])) for s in names]); G=lambda d:np.mean([np.sign(d[x]-d[y])*(acc[x]-acc[y]) for x in range(8) for y in range(x)]); out.append([[max(abs(u-w) for u,w in zip(x,L[0])),G(x)] for x in L])
np.save(H/f"basF_{a:04d}.npy",np.array(out)); print("done",a,b)
