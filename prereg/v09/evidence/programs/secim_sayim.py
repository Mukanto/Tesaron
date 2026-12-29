"""The rule of SPEC_v0.9_S16F.md, section 4, counted again from the raw records of the selection run (written while the run
was going on, before any value was seen). Shares no code with choice/summary.py. usage: secim_sayim.py DIR"""
import json,math,sys
from fractions import Fraction as F
from pathlib import Path
import numpy as np
D=Path(sys.argv[1]); R=[json.loads((D/f"pair_{i:04d}.json").read_text()) for i in range(1000)]
assert len(list(D.glob("pair_*.json")))==1000 and all(r["prefix"]=="v09-select/" and r["namespace"]=="diagnostic" and r["seed"]==i for i,r in enumerate(R))
assert len({json.dumps(r["code_sha256"],sort_keys=True) for r in R})==1
E=("s13","s14","s14r","s15c","s15","s16","s17","s14rf","s14f","s16f","own","rho")
def tcrit(df):   # one-sided 0.05 by bisection on the t distribution (Simpson)
    c=math.exp(math.lgamma((df+1)/2)-math.lgamma(df/2))/math.sqrt(df*math.pi)
    def tail(t):
        n=20000; h=(60-t)/n; f=lambda x:c*(1+x*x/df)**(-(df+1)/2)
        return h/3*(f(t)+f(60)+4*sum(f(t+h*k) for k in range(1,n,2))+2*sum(f(t+h*k) for k in range(2,n,2)))
    a,b=1.,3.
    for _ in range(40):
        m=(a+b)/2; a,b=(m,b) if tail(m)>.05 else (a,m)
    return (a+b)/2
def t2(x):       # exact mean and t
    n=len(x); m=sum(x,F(0))/n; v=sum((a-m)**2 for a in x)/(n-1)/n; return m,v,float(m)/math.sqrt(float(v))
out={}
for ver in ("on","off"):
    K=[r[ver] for r in R if r[ver]["eligible"]]; X={e:{q:[F(k["values"][e][q]) for k in K] for q in ("G","Delta")} for e in E}
    print(f"\n=== copying {ver}: eligible {len(K)}")
    for e in E:
        s=f"{e:6}"
        for q in ("G","Delta"):
            m,v,t=t2([a-b/2 for a,b in zip(X[e][q],X["rho"][q])]); s+=f" | {q}: {float(sum(X[e][q])/len(K)):.5f} ratio {float(sum(X[e][q])/sum(X['rho'][q])):.4f}, minus half t {t:+.2f}"
        print(s)
    for a,b in (("s16f","s16"),("s16f","s14rf"),("s16f","s14f"),("s16f","s14"),("s16f","s15c"),("s16f","s17"),("s14rf","s14r"),("s14f","s14"),("s16","s14r")):
        print(f"{a}-{b}: "+"; ".join(f"{q} {float(m):+.5f} ({float(m)/float(sum(X['rho'][q])/len(K)):+.4f} of rho), t {t:+.2f}" for q in ("G","Delta") for m,v,t in [t2([x-y for x,y in zip(X[a][q],X[b][q])])]))
    if ver=="on":
        c=tcrit(len(K)-1); one=[t2([x-y-z/100 for x,y,z in zip(X["s16f"][q],X["s16"][q],X["rho"][q])]) for q in ("G","Delta")]
        takes=all(t>c for _,_,t in one); h="s16f" if takes else "s16"
        two={e:[t2([x-z/2 for x,z in zip(X[e][q],X["rho"][q])]) for q in ("G","Delta")] for e in ("s16","s16f")}
        ok=all(m>0 and m*m>=9*v for m,v,_ in two[h])
        out=dict(critical=c,step1=[t for *_,t in one],takes=takes,holder=h,step2=[t for *_,t in two[h]],decision="enter" if ok else "stop",other=[t for *_,t in two["s16" if takes else "s16f"]])
    print("a degree below 1/2:",{e:sum(any(F(z)<F(1,2) for z in k["degrees"][e].values()) for k in K) for e in E[:-1]},"| at limit:",{e:sum(bool(k["at_limit"][e]) for k in K) for e in E[:-2]})
    P=np.array([(float(f["pi"]),f["wrong"]) for k in K for f in k["facts"]]); print("facts",len(P),"wrong",int(P[:,1].sum()),"mean pi wrong %.3f right %.3f"%(P[P[:,1]==1,0].mean(),P[P[:,1]==0,0].mean()))
print("\nRULE",out)
