"""Independent check of the v0.8 exploration: second generator, class fit, closure and scores from the published recomputation of v0.7 (core.py), own checks and own EM.
bagimsiz.py dene                      -> trial on three published pairs of v0.7 (known S-12 values)
bagimsiz.py karsilastir DIR a:b[:c]   -> recomputes pairs of an exploration folder and compares with its records"""
import sys, os, json, math, itertools, tempfile
from fractions import Fraction as F
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
REPO=Path("E:/Claude Projects/Tesaron"); os.environ.setdefault("TESARON_FROZEN",str(REPO)); sys.dont_write_bytecode=True
sys.path[:0]=[str(REPO/"v07"),str(REPO/"run/v07/recomputation/agent/code")]
import core
def checks(rep,adm):
    by={}
    for i,(s,(sg,p,a)) in enumerate(rep): by.setdefault((p,a),[]).append((i,s,sg==1))
    for p,a in adm: by.setdefault(("c1",a),[]).append((None,8,p=="c1"))
    C=[]
    for v in by.values(): C+=[((x[1],y[1]),x[2]==y[2]) for x,y in itertools.combinations(v,2)]
    for x,y in itertools.permutations(range(16),2):
        for t in ((("c1",(x,)),("r0",(x,y)),("r1",(x,y))),(("r2",(x,y)),("r3",(x,y)),("r4",(x,y)))):
            if all(k in by for k in t): C+=[(tuple(z[1] for z in c),(c[0][2]^c[1][2])==c[2][2]) for c in itertools.product(*(by[k] for k in t))]
    return C
def simple(C):
    return [F(sum(h for m,h in C if s in m)+1,sum(1 for m,h in C if s in m)+2) for s in range(8)]
def weighted(C):
    q=[.75]*9
    for step in range(200000):
        acc=[[] for _ in q]
        for m,h in C:
            # by enumeration of the error patterns, not by the closed formula
            tot=0.; wrong=[0.]*len(m)
            for e in itertools.product((0,1),repeat=len(m)):
                if (sum(e)%2==0)==h:
                    p=math.prod((1-q[s]) if b else q[s] for s,b in zip(m,e)); tot+=p
                    for j,b in enumerate(e): wrong[j]+=p*b
            for j,s in enumerate(m): acc[s].append(1-wrong[j]/tot)
        n=[(math.fsum(a)+1)/(len(a)+2) for a in acc]; d=max(abs(x-y) for x,y in zip(n,q)); q=n
        if d<1e-12: return [F(round(x*10**9),10**9) for x in q[:8]],step+1
    raise RuntimeError
def world(tables):
    with tempfile.TemporaryDirectory() as t:
        for n,b in tables.items(): (Path(t)/n).write_bytes(b)
        return core.load_world(t)
def values(A,B):
    ft=core.fit_classes(A["features"]); u=core.memberships(A["features"],ft["centers"],ft["bw"]); adm=[x for x,v in u.items() if v>=core.ALPHA_A]
    fb=core.fit_classes(B["features"]); sc=core.Scorer(B["reports"],core.memberships(B["features"],fb["centers"],fb["bw"]),B["truth"],core.GROUND)
    if not sc.eligible: return None
    C=checks(A["reports"],adm); w,steps=weighted(C); a=core.accuracy(B["reports"],B["truth"])
    D={"S-12":core.learn(A["reports"],adm,core.GROUND)["degrees"],"S-13":simple(C),"S-14":w,"r":A["reliabilities"]}
    return {n:{"degrees":[str(x) for x in d],"G":str(core.G(d,a)),"Delta":str(core.M_and_delta(sc,d)[1])} for n,d in D.items()},steps
def fresh(i):
    from second import generator
    t=generator.tables(i,"diagnostic","v08-explore/",2,40); return i,values(world(t["A"]),world(t["B"]))
def old(k):
    f=REPO/f"run/v07/recomputation/part1_tables/pair_{k:04d}"; return k,values(core.load_world(str(f/"A")),core.load_world(str(f/"B")))
if __name__=="__main__":
    with ProcessPoolExecutor(3) as ex:
        if sys.argv[1]=="dene":
            pub=json.loads((REPO/"run/v07/recomputation/agent/PAIRS.json").read_text())
            for k,(v,steps) in ex.map(old,(0,50,100)):
                assert v["S-12"]["G"]==pub[str(k)]["G_L"] and v["S-12"]["Delta"]==pub[str(k)]["Delta_L"] and v["r"]["Delta"]==pub[str(k)]["Delta_r"]
                print("pair",k,"S-12 and r as published; steps of S-14",steps,"| S-14 degrees",[round(float(F(x)),3) for x in v["S-14"]["degrees"]],"| true",[float(F(x)) for x in v["r"]["degrees"]])
        else:
            D=Path(sys.argv[2]); idx=range(*map(int,sys.argv[3].split(":"))); bad=[]; n=0
            for i,(v,steps) in ex.map(fresh,idx):
                r=json.loads((D/f"pair_{i:04d}.json").read_text())
                for mine,theirs in (("S-12","s12"),("S-13","s13"),("S-14","s14"),("r","r")):
                    x=[F(q) for q in v[mine]["degrees"]]; y=[F(r["degrees"][theirs][f"s{k}"]) for k in range(8)]; n+=3
                    if (max(abs(a-b) for a,b in zip(x,y))>(F(2,10**9) if mine=="S-14" else 0)): bad.append((i,mine,"degrees"))
                    for q in ("G","Delta"):
                        if F(v[mine][q])!=F(r["values"][theirs][q]): bad.append((i,mine,q))
            print("pairs",len(idx),"compared",n,"differences",len(bad),bad[:12])
