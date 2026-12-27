"""Post-run check of the differences in M: are they the ties among weak claims, how large is the rounding, what does it touch?
Usage: m_yuvarlama.py REPO RUN TASK. Uses the frozen class fit for the 20 tabled pairs; for all pairs only the records."""
import sys, json, math
from fractions import Fraction as F
from pathlib import Path
REPO,RUN,TASK=map(Path,sys.argv[1:4]); sys.path.insert(0,str(REPO)); import numpy as np
from tesaron.encoder.pcm import pcm_fit, typicality
import inspect
rec={int(p.stem[-4:]):json.loads(p.read_text()) for p in (RUN/"kayit").glob("*.json")}
P=json.loads((TASK/"output/PAIRS.json").read_text())
Pr=np.array([[-2.0],[2.0]]); eta=np.array([0.125,0.125]); print("pcm_fit",inspect.signature(pcm_fit))
def shift(r,w):  # M if the AUC inside the weak claims were w, everything else as recorded
    (p,n),(pw,nw)=r["counts"]["D"],r["counts"]["D_WEAK"]; return (w-F(r["auc"]["rules"]["D_WEAK"]))*pw*nw/(p*n)/2
gap=0; far_all=[]; expl=0; diff=0
for i in range(0,1000,50):
    rows=[l.split("\t") for l in (TASK/f"inputs/part1_tables/pair_{i:04d}/B/features").read_text().splitlines()]
    pts=np.array([[float(x[2])] for x in rows]); fit=pcm_fit(pts,Pr,eta,m=2.0,max_iter=1000,tol=1e-6)
    c=np.asarray(fit.centers); ent={}
    for f,e,x in rows: ent.setdefault(e,[]).append(float(x))
    m=np.array([[sum(v)/len(v)] for v in ent.values()]); t=typicality(m,c,eta,2.0)
    far=[float(min(a)) for a in t]; near=[float(max(a)) for a in t]; far_all+=far; gap=max(gap,max(far)-min(far))
    r=rec[i]; D=[F(r["M"][k])-F(P[str(i)][n]) for k,n in (("rules","M_L"),("r","M_r"))]
    diff+=D[0]!=0
    # which AUC inside the weak claims turns the record into the agent's value?
    (p,n),(pw,nw)=r["counts"]["D"],r["counts"]["D_WEAK"]
    w=F(r["auc"]["rules"]["D_WEAK"]); wa=w-D[0]*2*p*n/(pw*nw) if pw*nw else w
    same=D[0]==D[1]; expl+= same and 0<=wa<=1 and (wa in (w,1-w,F(1,2)) or w==F(1,2))
    lo=min(F(x) for k in ("rules","r") for x in ([r["degrees"][k][s] for s in r["degrees"][k]] if k in r["degrees"] else ["1"]))
    if D[0]!=0: print(i,"record: weak AUC",w,"| the agent's value corresponds to",wa,"| same shift for L and r",same)
print("tabled pairs with a difference",diff,"| explained by the order of two far memberships",expl,"of 20")
print("far memberships: min %.17g max %.17g, largest gap inside a world %.3g"%(min(far_all),max(far_all),gap))
el=[r for r in rec.values() if r["eligible"]]
low=min(float(F(x)) for r in el for x in r["degrees"]["rules"].values()); print("smallest learned degree in 1,000 pairs %.4f; true reliabilities are at least 0.58"%low)
s=[float(shift(r,F(1,2))) if r["counts"]["D_WEAK"][0]*r["counts"]["D_WEAK"][1] else 0.0 for r in el]
print("pairs whose weak claims are not tied in the record:",sum(x!=0 for x in s),"| M with exact ties minus printed M: mean %.6f, largest %.4f"%(math.fsum(s)/len(s),max(map(abs,s))))
for k in ("rules","equal","r"): print("mean M",k,"printed %.6f, with exact ties %.6f"%(math.fsum(float(F(r["M"][k])) for r in el)/len(el), math.fsum(float(F(r["M"][k]))+x for r,x in zip(el,s))/len(el)))
