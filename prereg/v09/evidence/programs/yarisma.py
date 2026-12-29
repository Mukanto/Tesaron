"""The contest of the two solutions (rules: v09_plan/YARISMA_kurallari.md). 500 fresh development pairs, prefix v09-cozum/. yarisma.py FIRST LAST
World A as generated or transformed (Astra's construction: 20 premise reports per source change places with its common reports, errors kept; B is never changed)."""
import sys, itertools
from fractions import Fraction as F
from math import comb
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent; sys.path.insert(0,str(H.parent/"v09")); sys.dont_write_bytecode=True
import locate  # noqa: F401
from worlds import spec3
from counting import checks
from sharing import second as S, first as S1
from evaluation import pair as P, arms
from worldgen import adapter, serialize as ser
CF=checks.CLASS_FACTS; ARMS=("R","S14","S16","A","RF","S14F","S16F","AF")
def base(world):
    """[(kind, owners, reports, z, fact)], kind: same, rule, class; errors of the reports; head reporter of every rule or class check"""
    si=world.A.system_input; true=frozenset(world.A.scoring_data.true_atoms); err={r.id:(r.atom in true)!=(r.polarity==ser.POS) for r in si.reports}
    ad=adapter.adapt(si); found=checks.by_scan(ad); atom={r.row_id:r.atom for r in ad.reports}; out=[]
    for c in found:
        m=[x for x in c.members if x.owner!=CF]; kind="same" if len(c.members)==2 else "class" if len(m)==2 else "rule"
        out.append([kind,[x.owner for x in m],[x.report for x in m],1 if c.holds else -1,atom[m[0].report].args[0] if kind=="class" else None,[atom[x.report].pred for x in m]])
    return ad,out,err
def plan(ad,C,seed):
    """which premise changes places with which common atom: {index of a check: (position of the premise, index of a same-atom check)}; structure only"""
    R=np.random.default_rng([20261229,seed]); src=sorted(ad.sources,key=str); same={}
    for k,c in enumerate(C):
        if c[0]=="same": same.setdefault(tuple(sorted(c[1],key=str)),[]).append(k)
    mate={}; [mate.update({a:b,b:a}) for a,b in same]; assert len(same)==4 and all(len(v)==40 for v in same.values()); chosen={s:[] for s in src}; tr={}
    for k,c in enumerate(C):
        if c[0]=="rule": tr.setdefault(tuple(sorted(c[1],key=str)),[]).append(k)
    for t,ks in tr.items():
        if len({frozenset((s,mate[s])) for s in t})<3: continue
        assert len(ks)==3
        for k in ks: h=C[k][1][C[k][5].index("r4")]; s=t[(t.index(h)+1)%3]; chosen[s].append((k,C[k][1].index(s)))
    ents=sorted({c[4] for c in C if c[0]=="class"},key=str); grp={e:int(str(e)[1:])//4 for e in ents}; gs=sorted(set(grp.values())); assert len(gs)==2
    for s in src:
        for g in gs:
            can=[(k,c[5].index("r0")) for k,c in enumerate(C) if c[0]=="class" and grp[c[4]]==g and c[1][c[5].index("r0")]==s and c[1][c[5].index("r1")]!=mate[s]]; assert len(can)==6,len(can)
            chosen[s]+=[can[i] for i in sorted(R.permutation(6)[:4])]
    out={}
    for (a,b),ks in same.items():
        sel=[(s,*x) for s in (a,b) for x in chosen[s]]; assert len(sel)==40; o=R.permutation(40)
        for (s,k,pos),i in zip(sel,o): assert k not in out; out[k]=(pos,ks[i],s,mate[s])
    return out
def move(C,err,pl):
    D=[]; 
    for k,c in enumerate(C):
        if k not in pl: D.append(c); continue
        pos,e,s,t=pl[k]; E=C[e]; es,et=(err[E[2][E[1].index(x)]] for x in (s,t)); z=c[3]*(-1 if err[c[2][pos]]!=es else 1); own=list(c[1]); D.append([c[0],own,None,z,c[4],None]); o2=list(own); o2[pos]=t; D.append([c[0],o2,None,z*(-1 if es!=et else 1),c[4],None])
    return D
def vA(a,m,h):
    a=float(a); u=[comb(h,j)*a**(h-j)*((j==0)+1/((m+1)*comb(m,j))) for j in range(h+1)]; return 1-sum(j*x for j,x in enumerate(u))/(h*sum(u))
def learn(src,C):
    ix={s:i for i,s in enumerate(src)}; n=len(src); K=len(C); kind=np.array([c[0] for c in C]); z=np.array([float(c[3]) for c in C]); M=np.full((K,3),n+1)
    for k,c in enumerate(C):
        for j,s in enumerate(c[1]): M[k,j]=ix[s]
        if c[0]=="class": M[k,2]=n
    isc=kind=="class"; issame=kind=="same"; ents=sorted({c[4] for c in C if c[0]=="class"},key=str); fact=np.array([ents.index(c[4]) for c in C if c[0]=="class"]); m=len(ents); ci,cj,zc=M[isc,0],M[isc,1],z[isc]
    pairs={}
    for c in C:
        if c[0]=="same": key=tuple(sorted(c[1],key=str)); a,b=pairs.get(key,(0,0)); pairs[key]=(a+1,b+(c[3]>0))
    key=[tuple(sorted(c[1],key=str)) if c[0]=="same" and c[3]>0 else None for c in C]
    def em(v,byfact):
        use=v*(~isc if byfact else 1.); s=z[:,None]; w3=np.repeat(use[:,None],3,1).ravel(); dn=np.bincount(M.ravel(),w3,n+2)
        if byfact: dn=dn+np.bincount(ci,minlength=n+2)+np.bincount(cj,minlength=n+2)
        q=np.full(n+2,.75); q[n+1]=1.
        for _ in range(50000):
            x=q[M]; t=2*x-1; Q=np.stack([t[:,1]*t[:,2],t[:,0]*t[:,2],t[:,0]*t[:,1]],1); w=(1-x)*(1-s*Q)/(1+s*t*Q); up=np.bincount(M.ravel(),(1-w).ravel()*w3,n+2)
            if byfact:
                a,b=q[ci],q[cj]; ta,tb=2*a-1,2*b-1; p=zc*ta*tb; L=np.bincount(fact,np.log1p(-p)-np.log1p(p),m); bad=1/(1+np.exp(-(L+np.log((1-q[n])/q[n])))); B=bad[fact]
                wr=lambda y,o:(1-B)*(1-y)*(1-zc*(2*o-1))/(1+p)+B*(1-y)*(1+zc*(2*o-1))/(1-p); up=up+np.bincount(ci,1-wr(a,b),n+2)+np.bincount(cj,1-wr(b,a),n+2)
            nq=(up+1)/(dn+2); nq[n+1]=1.
            if byfact: nq[n]=((1-bad).sum()+1)/(m+2)
            d=np.abs(nq-q).max(); q=nq
            if d<1e-12: break
        return {s_:F(round(float(q[i])*10**9),10**9) for i,s_ in enumerate(src)}
    out={}; one=np.ones(K)
    for f,t in ((False,""),(True,"F")):
        R=em((~issame)*1.,f); out["R"+t]=R; out["S14"+t]=em(one,f); ag={k:S1.expected_agreement(R[k[0]],R[k[1]]) for k in pairs}
        for nm,fn in (("S16",S1.weight_s16),("A",vA)): w={k:float(fn(ag[k],*mh)) for k,mh in pairs.items() if mh[1]}; out[nm+t]=em(np.array([w[k] if k else 1. for k in key]),f)
    return out
if __name__=="__main__":
    a,b=int(sys.argv[1]),int(sys.argv[2]); out=[]; refs=[]
    for i in range(a,b):
        p=spec3.generate_pair(i,namespace="diagnostic",prefix="v09-cozum/"); row=[]; ref=[]; pl=None
        for w,rh in ((p.on,p.reference_on),(p.off,p.reference_off)):
            ad,C,err=base(w); pl=pl or plan(ad,C,i); T=move(C,err,pl); assert len(T)==len(C)+160 and all(len(set(map(str,c[1])))==len(c[1]) for c in T); src=list(ad.sources); vec={}
            for tag,X in (("o",C),("t",T)): vec.update({tag+n:arms.synthetic(d) for n,d in learn(src,X).items()})
            if i==a: assert all(abs(float(vec["oS16"].values[s])-float(v))<2e-9 for s,v in S.run(ad,"s16").degrees.items()) if hasattr(vec["oS16"],"values") else True
            g=P.evaluate_given_many(w,{**vec,"rho":arms.of_reliability(dict(zip(adapter.SOURCES,rh,strict=True)))},ways="fast"); assert g["rho"].eligible
            f=lambda n:[float(g[n].G),float(g[n].delta["Delta"])]; row.append([[f(t+n) for n in ARMS] for t in "ot"]); ref.append(f("rho"))
        out.append(row); refs.append(ref)
    np.savez(H/f"yar_{a:04d}.npz",x=np.array(out),r=np.array(refs)); print("done",a,b)
