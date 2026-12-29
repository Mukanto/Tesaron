"""My reference implementation of the v0.9 candidates and competitors, for the hand example and later for checking the coder's program. Own code, slow and plain.
A check is (members, holds); members are source numbers, 8 = class fact; a same-atom check has exactly two source members and kind 'same', a rule check kind 'rule'."""
import math
from fractions import Fraction as F
def s14(C,weight=None,anchor=None,limit=50000,trace=None):
    """C: list of (kind, members, holds). weight(q, i) -> weight of check i (None: 1)."""
    q=[.75]*9
    for step in range(1,limit+1):
        num=[[] for _ in q]; den=[[] for _ in q]
        for i,(kind,m,h) in enumerate(C):
            v=1.0 if weight is None else weight(q,i)
            t=[2*q[s]-1 for s in m]
            for j,s in enumerate(m):
                P=1.0
                for k in range(len(m)):
                    if k!=j: P*=t[k]
                w=(1-q[s])*(1-P)/(1+t[j]*P) if h else (1-q[s])*(1+P)/(1-t[j]*P)
                num[s].append(v*(1-w)); den[s].append(v)
        n=[(math.fsum(a)+1)/(math.fsum(b)+2) for a,b in zip(num,den)]; d=max(abs(x-y) for x,y in zip(n,q)); q=n
        if trace is not None: trace.append(list(q))
        if d<1e-12: break
    return [F(round(x*10**9),10**9) for x in q[:8]],step
def pairs(C):
    M={}
    for kind,m,h in C:
        if kind=="same": k=tuple(sorted(m)); a=M.setdefault(k,[0,0]); a[0]+=1; a[1]+=h
    return M
def agree(x,y): return x*y+(1-x)*(1-y)
def tail(m,h,a): return sum(math.comb(m,k)*a**k*(1-a)**(m-k) for k in range(h,m+1))
def rules(C): return [c for c in C if c[0]=="rule"]
def filtered(C,q):
    bad={k for k,(m,h) in pairs(C).items() if tail(m,h,agree(q[k[0]],q[k[1]]))<F(1,100)}
    return [c for c in C if c[0]=="rule" or tuple(sorted(c[1])) not in bad],bad
def S15(C): q,_=s14(rules(C)); D,bad=filtered(C,q); return s14(D)[0],bad
def cutoff(C): D,bad=filtered(C,[F(3,4)]*8); return s14(D)[0],bad
def share_weight(m,h,a):
    k=F(h,m+2); return F(1) if h==0 else min(F(1),a*(1-k)/((1-a)*k))
def S16(C,trace=None):
    q,_=s14(rules(C)); V={k:float(share_weight(m,h,agree(q[k[0]],q[k[1]]))) for k,(m,h) in pairs(C).items()}
    return s14(C,lambda _,i: V[tuple(sorted(C[i][1]))] if C[i][0]=="same" and C[i][2] else 1.0,trace=trace)[0],V
def S17(C,trace=None):
    K={k:h/(m+2) for k,(m,h) in pairs(C).items()}
    def w(q,i):
        kind,m,h=C[i]
        if kind=="rule" or not h: return 1.0
        a=q[m[0]]*q[m[1]]+(1-q[m[0]])*(1-q[m[1]]); k=K[tuple(sorted(m))]; return min(1.0,(a*(1-k))/((1-a)*k))
    return s14(C,w,trace=trace)
if __name__=="__main__":
    import sys, random, numpy as np
    sys.path.insert(0,"../oyuncak"); sys.argv=["x"]; import oyuncak4 as T
    R=random.Random(1); worst=0
    for trial in range(6):
        r=[R.choice([.6,.65,.7,.75,.8,.85,.9,.95]) for _ in range(8)]; C=[]
        for h in range(8):
            for a in range(8):
                for b in range(a+1,8):
                    if h not in(a,b): e=[R.random()>=r[s] for s in (h,a,b)]; C.append(("rule",(h,a,b),sum(e)%2==0))
        for l in range(4):
            o,j=2*l,2*l+1; c=[0,.4,.8,1][l]
            for _ in range(40): eo=R.random()>=r[o]; ej=eo if R.random()<c else R.random()>=r[j]; C.append(("same",(o,j),eo==ej))
        M=np.array([[list(m)+[9]*(3-len(m)) for k,m,h in C]]); H=np.array([[h for k,m,h in C]]); q,c=T.e14(M,H,steps=60000)
        mine,steps=S17(C); d=max(abs(float(x)-y) for x,y in zip(mine,q[0])); worst=max(worst,d)
        print("trial",trial,"steps",steps,"largest difference between the closed form and the toy's joint iteration",f"{d:.1e}")
    for (x,y) in ((F(3,4),F(3,4)),(F(9,10),F(9,10))):
        for h in (13,16,18,20): a=agree(x,y); print("q",x,y,"a",a,"m 20 h",h,"tail",f"{float(tail(20,h,a)):.5f}","weight",share_weight(20,h,a),f"{float(share_weight(20,h,a)):.3f}")
    print("common cutoff: smallest number of agreements that is filtered:",{m:min([h for h in range(m+1) if tail(m,h,F(5,8))<F(1,100)] or [None]) for m in (5,9,10,20,40)})
