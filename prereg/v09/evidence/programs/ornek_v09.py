import sys, random, types
from fractions import Fraction as F
from pathlib import Path
from adaylar import *
import numpy as np
src=Path("../oyuncak/oyuncak4.py").read_text(encoding="utf-8").replace("<1e-6","<1e-13"); src=src[:src.index('if __name__=="__main__":')]; T=types.ModuleType("t"); exec(src,T.__dict__)
R=random.Random(1); D=[]
for trial in range(5):
    r=[R.choice([.6,.65,.7,.75,.8,.85,.9,.95]) for _ in range(8)]; C=[]
    for h in range(8):
        for a in range(8):
            for b in range(a+1,8):
                if h not in(a,b): e=[R.random()>=r[s] for s in (h,a,b)]; C.append(("rule",(h,a,b),sum(e)%2==0))
    for l in range(4):
        o,j=2*l,2*l+1; c=[0,.4,.8,1][l]
        for _ in range(40): eo=R.random()>=r[o]; ej=eo if R.random()<c else R.random()>=r[j]; C.append(("same",(o,j),eo==ej))
    q,_=T.e14(np.array([[list(m)+[9]*(3-len(m)) for k,m,h in C]]),np.array([[h for k,m,h in C]]),steps=60000); D.append(max(abs(float(x)-y) for x,y in zip(S17(C)[0],q[0])))
print("closed form against the joint iteration with a tight stop:",[f"{d:.1e}" for d in D])
# the example: two rule checks with a class fact, one with three sources, six common atoms of s0 and s1, one common atom of s0 and s2
E=[("rule",(0,2,1),True),("rule",(8,0,2),True),("rule",(8,1,3),False)]+[("same",(0,1),True)]*6+[("same",(0,2),False)]
q,_=s14(rules(E)); print("q from the rules",[f"{float(x):.4f}" for x in q[:4]]); tr=[]; s14(rules(E),trace=tr)
def frac(x): return str(F(x).limit_denominator(5000))
print("its first step",[frac(x) for x in tr[0][:4]],"class facts",frac(tr[0][8]))
for k,(m,h) in pairs(E).items():
    a=agree(q[k[0]],q[k[1]]); print("pair",k,"m",m,"h",h,"a",f"{float(a):.4f}","tail",f"{float(tail(m,h,a)):.4f}","weight",f"{float(share_weight(m,h,a)):.4f}","| cutoff tail",f"{float(tail(m,h,F(5,8))):.4f}")
print("S-14 ",[f"{float(x):.4f}" for x in s14(E)[0][:4]]); d,b=S15(E); print("S-15 ",[f"{float(x):.4f}" for x in d[:4]],"filtered",b); d,b=cutoff(E); print("cutoff",[f"{float(x):.4f}" for x in d[:4]],"filtered",b)
t6=[]; d,V=S16(E,t6); print("S-16 ",[f"{float(x):.4f}" for x in d[:4]],V); t7=[]; d,s=S17(E,t7); print("S-17 ",[f"{float(x):.4f}" for x in d[:4]],"steps",s,"| first step",[frac(x) for x in t7[0][:4]])
print("table m=40, weight at a=5/8 and removal:",[(h,f"{float(share_weight(40,h,F(5,8))):.2f}",tail(40,h,F(5,8))<F(1,100)) for h in (24,27,30,32,33,36,40)])
