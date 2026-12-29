"""Second implementation of WORLD-SPEC-3 (Tesaron v0.9), written by the main session from the supplement and the v0.7
specification, before the coder's generator was seen.
Standard library only.

tables(seed, ns, prefix, reliabilities=None) ->
    {"on": {"A": {...}, "B": {...}}, "off": ..., "private": {path: bytes},
     "reference_on": [...], "reference_off": [...]}

Taken over from `ikinci_uretec_v3.py` with its content unchanged: only long lines are broken and this text is added.
"""
import hashlib
from fractions import Fraction as F
L=2**64-1
class S:
    def __init__(s,seed,ns,name):
        s.b=hashlib.shake_256(
            b"WORLD-SPEC-3\0"+seed.to_bytes(16,"big")+b"\0"+ns.encode()+b"\0"+name.encode()).digest(1<<17)
        s.p=0
    def w(s):
        if s.p+8>len(s.b): raise RuntimeError("tape")
        v=int.from_bytes(s.b[s.p:s.p+8],"big"); s.p+=8; return v
    def u(s,n):
        for _ in range(64):
            v=s.w()
            if v<2**64//n*n: return v%n
        raise RuntimeError
    def copy_trial(s):
        for _ in range(64):
            v=s.w()
            if v<L: return v
        raise RuntimeError
    def sh(s,a):
        a=list(a)
        for i in range(len(a)-1,0,-1): j=s.u(i+1); a[i],a[j]=a[j],a[i]
        return a
ent=lambda x:"e%02d"%x
rel=lambda p,x,y:f"r{p}({ent(x)},{ent(y)})"
num=lambda q:("-" if q<0 else "")+"%d.%02d"%(abs(q)//4,25*(abs(q)%4))
T=lambda rows:"".join("\t".join(map(str,r))+"\n" for r in rows).encode()
sg=lambda b:"POS" if b else "NEG"
def structure(st,W,pairs,extra):
    f=lambda n:st(f"{W}/structure/{n}"); rows=[]; ct,ca=f("class-topics"),f("class-assignments")
    for b in (0,1):
        top=[]
        for x in range(4*b,4*b+4): top+=[(x,y) for y in ct.sh([y for y in range(20) if y!=x])[:14]]
        for (x,y),(i,j) in zip(top,ca.sh([(i,j) for i in range(8) for j in range(8) if i!=j])):
            rows+=[(i,0,x,y,(0,b,i,j,0)),(j,1,x,y,(0,b,i,j,1))]
    P=f("relation-topics").sh([(x,y) for x in range(20) for y in range(20) if x!=y]); o=f("orientations")
    A=f("relation-assignments").sh(
        [(k,i,j) for k in range(8) for i in range(8) for j in range(i+1,8) if k not in (i,j)])
    for (x,y),(k,i,j) in zip(P[:168],A):
        b=o.u(2); rows+=[(i,2+b,x,y,(1,k,i,j,0)),(j,3-b,x,y,(1,k,i,j,1)),(k,4,x,y,(1,k,i,j,2))]
    X=f("extra-topics").sh(P[168:380]); link={}; n=0
    for b,(i,j) in enumerate(pairs):
        for t in range(40): x,y=X[n]; n+=1; link[b,t]=(x,y); rows+=[(i,2,x,y,None),(j,2,x,y,None)]
    for s in range(8):
        for t in range(extra[s]): x,y=X[n]; n+=1; rows.append((s,2,x,y,None))
    assert n==192
    return f("row-order").sh(rows),link
def tables(seed,ns,prefix,reliabilities=None):
    st=lambda name:S(seed,ns,prefix+name)
    m=st("pair/structure/matching").sh(range(8)); pairs=sorted(tuple(sorted(m[2*b:2*b+2])) for b in range(4))
    extra=dict(zip(st("pair/structure/extra-sources").sh(range(8)),(0,1,2,3,5,6,7,8)))
    str_={W:structure(st,W,pairs,extra) for W in "AB"}
    if reliabilities is None:
        a,b=st("pair/reliability-values"),st("pair/reliability-assignment")
        v=[600+50*h+a.u(41)-20 for h in range(8)]; n=b.sh(range(8)); R={n[h]:v[h] for h in range(8)}
    else: R=dict(enumerate(reliabilities))
    act=sorted(st("pair/copy/selection").sh(range(4))[:2])
    di,pr=st("pair/copy/direction"),st("pair/copy/probability"); hab={}
    for b in act: i,j=pairs[b]; o,c=(i,j) if di.u(2)==0 else (j,i); hab[b]=(o,c,pr.w())
    out={"on":{},"off":{},"private":{}}
    for W in "AB":
        rows,link=str_[W]; f=lambda n:st(f"{W}/{n}"); cl=[0]*20; c=f("truth/classes")
        for b in range(5):
            for t,x in enumerate(c.sh(range(4*b,4*b+4))): cl[x]=int(t>=2)
        r=f("truth/relations"); tr={}
        for x in range(20):
            for y in range(20):
                if x!=y: a,b,d=r.u(2),r.u(2),r.u(2); tr[x,y]=(a,a^cl[x],b,d,b^d)
        fl,no=f("features/flips"),f("features/noise"); flip=[fl.u(4)==0 for _ in range(5)]; feat=[]
        for x in range(20):
            c0=8 if cl[x]^flip[x//4] else -8
            feat+=[("F%03d"%(8*x+t),ent(x),num(c0+q)) for t,q in enumerate(no.sh([0,0,0,0,0,0,-2,2]))]
        trial={}
        for s in range(8):
            e=f(f"errors/core/s{s}")
            for k in sorted(q[4] for q in rows if q[0]==s and q[4]): trial[k]=e.u(1000)
        ex=[f(f"errors/extra/s{s}") for s in range(8)]; own=[]; tri=[]; at={}
        for n,(s,p,x,y,k) in enumerate(rows):
            v=trial[k] if k else ex[s].u(1000); tri.append(v); own.append(tr[x,y][p]^(v>=R[s])); at[s,p,x,y]=n
        q=f("copy/decisions"); fin=list(own); common=[]
        for b,(i,j) in enumerate(pairs):
            for t in range(40):
                x,y=link[b,t]; li,lj=at[i,2,x,y],at[j,2,x,y]; row=[b,t,ent(x),ent(y),"R%04d"%li,"R%04d"%lj]
                if b in hab:
                    o,cp,K=hab[b]; z=q.copy_trial(); w=int(z<K)
                    if w: fin[at[cp,2,x,y]]=own[at[o,2,x,y]]
                    row+=[z,w,w,0]
                else: row+=["-",0,0,0]
                common.append(row)
        ta=([(f"c{c}({ent(x)})",) for c in (0,1) for x in range(20) if cl[x]==c]
            +[(rel(p,x,y),) for p in range(5) for (x,y) in sorted(tr) if tr[x,y][p]])
        for v,sig in (("on",fin),("off",own)):
            out[v][W]={
                "reports":T(("R%04d"%n,f"s{s}",rel(p,x,y),sg(sig[n])) for n,(s,p,x,y,k) in enumerate(rows)),
                "features":T(feat),"true_atoms":T(ta),"reliabilities":T((f"s{s}","0.%03d"%R[s]) for s in range(8))}
        out["private"][f"{W}/own.tsv"]=T(
            [("report","trial","own_sign")]+[("R%04d"%n,tri[n],sg(own[n])) for n in range(len(rows))])
        out["private"][f"{W}/common.tsv"]=T(
            [("pair","topic","x","y","low_report","high_report","q","would_copy","used_on","used_off")]+common)
    off=[F(R[s],1000) for s in range(8)]; on=list(off)
    for b,(o,c,K) in hab.items():
        n=131+extra[c]; on[c]=((n-40)*off[c]+40*(F(K,L)*off[o]+(1-F(K,L))*off[c]))/n
    out["reference_on"],out["reference_off"]=on,off
    out["private"]["pairs.tsv"]=T(
        [("pair","low","high","active","original","copier","c_num","c_den")]
        +[(b,f"s{i}",f"s{j}",1,f"s{hab[b][0]}",f"s{hab[b][1]}",hab[b][2],L) if b in hab
          else (b,f"s{i}",f"s{j}",0,"-","-","-","-") for b,(i,j) in enumerate(pairs)])
    out["private"]["sources.tsv"]=T(
        [("source","own_milli","single_E","reports","on_num","on_den","off_num","off_den")]
        +[(f"s{s}",R[s],extra[s],131+extra[s],on[s].numerator,on[s].denominator,off[s].numerator,off[s].denominator)
          for s in range(8)])
    out["pairs"],out["habits"],out["extra"]=pairs,hab,extra
    return out
if __name__=="__main__":
    import time, collections
    t=time.time(); n=60; C=collections.Counter(); ag=[]
    for z in range(n):
        o=tables(z,"diagnostic","v09-own/"); C["reports"]+=o["on"]["A"]["reports"].count(b"\n")
        C["features"]+=o["on"]["A"]["features"].count(b"\n"); C["true"]+=o["on"]["A"]["true_atoms"].count(b"\n")
        for W in "AB":
            for l in o["private"][f"{W}/common.tsv"].decode().splitlines()[1:]: C["copies"]+=int(l.split("\t")[8])
            for v in ("on","off"):
                D=collections.defaultdict(list)
                for l in o[v][W]["reports"].decode().splitlines(): D[l.split("\t")[2]].append(l.split("\t")[3])
                C[v+" agree"]+=sum(len(x)==2 and x[0]==x[1] for x in D.values())
                C[v+" double"]+=sum(len(x)==2 for x in D.values()); assert max(map(len,D.values()))==2
    print("per world:",{k:round(v/n/(1 if k in("reports","features","true") else 2),2) for k,v in C.items()},
          "expected 1080, 160, 970, copies 40, on agree 117.7 of 160, off agree 103.6",
          f"| {(time.time()-t)/n:.2f}s per pair")
    print(o["private"]["pairs.tsv"].decode()); print(o["private"]["sources.tsv"].decode()[:200])
