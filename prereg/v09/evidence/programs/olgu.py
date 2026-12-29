"""The fact-level estimators on the 1,000 exploration pairs of the real generator, with G and Delta (development data that has been used before; decides nothing).
A class fact stands in several checks. S-14 lets it be wrong anew in each; F: it is right or wrong in all of them at once. One parameter for all class facts, as in S-14.
olgu.py FIRST LAST"""
import sys, json
from fractions import Fraction as F
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent; sys.path.insert(0,str(H.parent/"v09")); sys.dont_write_bytecode=True
import locate  # noqa: F401
from worlds import spec3
from counting import checks
from sharing import second as S, first as S1
from evaluation import pair as P, arms
from worldgen import adapter
ARMS=("s14rF","s14F","s16F","s17F"); ref={"s14rF":"s14r","s14F":"s14","s16F":"s16","s17F":"s17"}
def learn(ad):
    found=checks.by_scan(ad); atom={r.row_id:r.atom for r in ad.reports}; src=list(ad.sources); ix={s:i for i,s in enumerate(src)}; n=len(src)
    cls=[c for c in found if len(c.members)==3 and any(m.owner==checks.CLASS_FACTS for m in c.members)]; rest=[c for c in found if c not in set(cls)]
    ent=[]; ci=[]; cj=[]; z=[]
    for c in cls:
        a,b=[m for m in c.members if m.owner!=checks.CLASS_FACTS]; ent.append(atom[a.report].args[0]); ci.append(ix[a.owner]); cj.append(ix[b.owner]); z.append(1. if c.holds else -1.)
    ents=sorted(set(ent),key=str); fact=np.array([ents.index(e) for e in ent]); ci,cj,z=np.array(ci),np.array(cj),np.array(z); m=len(ents)
    M=np.full((len(rest),3),n+1); s=np.array([1. if c.holds else -1. for c in rest])[:,None]
    for k,c in enumerate(rest):
        for j,x in enumerate(c.members): M[k,j]=ix[x.owner]
    same=np.array([len(c.members)==2 for c in rest]); pairs=S.agreements(ad); key=[S._pair_of(c) if len(c.members)==2 else None for c in rest]; hold=s[:,0]>0
    def em(weight,use):
        q=np.full(n+2,.75); q[n+1]=1.
        for step in range(1,50001):
            v=weight(q)*use; x=q[M]; t=2*x-1; Q=np.stack([t[:,1]*t[:,2],t[:,0]*t[:,2],t[:,0]*t[:,1]],1); w=(1-x)*(1-s*Q)/(1+s*t*Q); w3=np.repeat(v[:,None],3,1).ravel()
            up=np.bincount(M.ravel(),(1-w).ravel()*w3,n+2); dn=np.bincount(M.ravel(),w3,n+2)
            a,b=q[ci],q[cj]; ta,tb=2*a-1,2*b-1; p=z*ta*tb; L=np.bincount(fact,np.log1p(-p)-np.log1p(p),m); bad=1/(1+np.exp(-(L+np.log((1-q[n])/q[n])))); B=bad[fact]
            wr=lambda y,o:(1-B)*(1-y)*(1-z*(2*o-1))/(1+p)+B*(1-y)*(1+z*(2*o-1))/(1-p)
            up=up+np.bincount(ci,1-wr(a,b),n+2)+np.bincount(cj,1-wr(b,a),n+2); dn=dn+np.bincount(ci,minlength=n+2)+np.bincount(cj,minlength=n+2)
            nq=(up+1)/(dn+2); nq[n]=((1-bad).sum()+1)/(m+2); nq[n+1]=1.; d=np.abs(nq-q).max(); q=nq
            if d<1e-12: break
        return q,step
    def ws(deg):
        w={k:float(S1.weight_s16(S1.expected_agreement(deg[k[0]],deg[k[1]]),mm,hh)) for k,(mm,hh) in pairs.items() if hh}; return np.array([w[k] if k and h else 1. for k,h in zip(key,hold)])
    one=np.ones(len(rest)); deg=lambda q:{s_:F(round(float(q[i])*10**9),10**9) for i,s_ in enumerate(src)}
    R,k1=em(lambda q:one,(~same)*1.); A=deg(R); w=ws(A); out={"s14rF":A}; q,k2=em(lambda q:one,one); out["s14F"]=deg(q); q,k3=em(lambda q:w,one); out["s16F"]=deg(q)
    q,k4=em(lambda q:ws({s_:float(q[i]) for i,s_ in enumerate(src)}),one); out["s17F"]=deg(q); return out,(k1,k2,k3,k4),(m,len(cls))
S1.weight_s17  # the same formula in binary64
if __name__=="__main__":
    a,b=int(sys.argv[1]),int(sys.argv[2]); out=[]; st=[]
    for i in range(a,b):
        p=spec3.generate_pair(i,namespace="diagnostic",prefix="v09-explore/"); row=[]
        for w in (p.on,p.off):
            d,k,mm=learn(adapter.adapt(w.A.system_input)); st.append((*k,*mm)); g=P.evaluate_given_many(w,{n:arms.synthetic(dict(v)) for n,v in d.items()},ways="fast"); row.append([[float(g[n].G),float(g[n].delta["Delta"]),min(float(x) for x in d[n].values())] for n in ARMS])
        out.append(row)
    np.save(H/f"olgu_{a:04d}.npy",np.array(out)); st=np.array(st); print("done",a,b,"largest steps",st[:,:4].max(0),"facts, class checks",set(map(tuple,st[:,4:])))
