"""Independent check of the v0.9 exploration. Second generator (mine), class fit, closure, scores and permutation mean from the published recomputation of v0.7 (core.py, set to 20 entities),
own checks, own reference implementation of the estimators (v09_plan/denetim/adaylar.py). Shares no code with v09\\worlds, v09\\sharing, v09\\explore.
bagimsiz_v09.py dene                         -> runs one own pair, prints no value
bagimsiz_v09.py karsilastir DIR a:b[:c]      -> recomputes pairs of the exploration and compares with its records"""
import sys, os, json, itertools, tempfile
from fractions import Fraction as F
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
sys.dont_write_bytecode=True; H=Path(__file__).resolve().parent; REPO=Path("E:/Claude Projects/Tesaron")
sys.path[:0]=[str(H),str(REPO/"run/v07/recomputation/agent/code"),str(H.parents[1]/"v09_plan/denetim")]
import core; core.N_ENT=20; core.GROUND=core.ground(core.RULES); assert len(core.GROUND)==3040
import adaylar as E, ikinci_uretec_v3 as U
def checks(rep,adm):
    by={}
    for s,(sg,p,a) in rep: by.setdefault((p,a),[]).append((s,sg==1))
    for p,a in adm: by.setdefault(("c1",a),[]).append((8,p=="c1"))
    C=[]
    for (p,a),v in by.items():
        if p!="c1": C+=[("same",(x[0],y[0]),x[1]==y[1]) for x,y in itertools.combinations(v,2)]
    for x,y in itertools.permutations(range(20),2):
        for t in ((("c1",(x,)),("r0",(x,y)),("r1",(x,y))),(("r2",(x,y)),("r3",(x,y)),("r4",(x,y)))):
            if all(k in by for k in t): C+=[("rule",tuple(z[0] for z in c),(c[0][1]^c[1][1])==c[2][1]) for c in itertools.product(*(by[k] for k in t))]
    return C
def simple(C): return [F(sum(h for k,m,h in C if s in m)+1,sum(1 for k,m,h in C if s in m)+2) for s in range(8)]
def world(t):
    with tempfile.TemporaryDirectory() as d:
        for n,b in t.items(): (Path(d)/n).write_bytes(b)
        return core.load_world(d)
def one(seed,prefix="v09-explore/"):
    o=U.tables(seed,"diagnostic",prefix); out={}
    for v in ("on","off"):
        A,B=world(o[v]["A"]),world(o[v]["B"]); ft=core.fit_classes(A["features"]); u=core.memberships(A["features"],ft["centers"],ft["bw"]); adm=[x for x,w in u.items() if w>=core.ALPHA_A]
        C=checks(A["reports"],adm); kinds=(sum(k=="same" for k,_,_ in C),sum(8 in m for k,m,_ in C),sum(k=="rule" and 8 not in m for k,m,_ in C)); assert kinds==(160,112,168),kinds
        s15,b15=E.S15(C); s15c,bc=E.cutoff(C); s16,w16=E.S16(C)
        D={"s13":simple(C),"s14":E.s14(C)[0],"s14r":E.s14(E.rules(C))[0],"s15":s15,"s15c":s15c,"s16":s16,"s17":E.S17(C)[0],"rho":o["reference_"+v]}
        fb=core.fit_classes(B["features"]); sc=core.Scorer(B["reports"],core.memberships(B["features"],fb["centers"],fb["bw"]),B["truth"],core.GROUND); a=core.accuracy(B["reports"],B["truth"])
        out[v]={"eligible":bool(sc.eligible),"accuracies":[str(x) for x in a],"filtered":{"s15":sorted(b15),"s15c":sorted(bc)},"w16":{str(k):x for k,x in w16.items()},
                "degrees":{n:[str(F(x)) for x in d] for n,d in D.items()},"values":{n:{"G":str(core.G(d,a)),"Delta":str(core.M_and_delta(sc,d)[1])} for n,d in D.items()} if sc.eligible else None}
    return seed,out,o["pairs"],{b:[x[0],x[1],str(x[2])] for b,x in o["habits"].items()}
if __name__=="__main__":
    import time
    if sys.argv[1]=="dene":
        t=time.time(); s,o,p,h=one(3,"v09-own/"); print("one pair",round(time.time()-t,1),"s; eligible",o["on"]["eligible"],"; eight vectors each:",{v:len(o[v]["values"]) for v in o},"; no value printed")
    else:
        D=Path(sys.argv[2]); idx=range(*map(int,sys.argv[3].split(":"))); prefix=sys.argv[4] if len(sys.argv)>4 else "v09-explore/"; bad=[]; n=0; big=F(0); w=0
        idx=[i for i in idx if (D/f"pair_{i:04d}.json").exists()]
        with ProcessPoolExecutor(4,max_tasks_per_child=1) as ex:
            for i,o,pairs,hab in ex.map(one,idx,[prefix]*len(idx)):
                r=json.loads((D/f"pair_{i:04d}.json").read_text())
                for v in ("on","off"):
                    a,b=o[v],r[v]; n+=1
                    if a["eligible"]!=b["eligible"] or a["accuracies"]!=[b["accuracies"][f"s{k}"] for k in range(8)]: bad.append((i,v,"eligible or accuracies"))
                    for e,d in a["degrees"].items():
                        n+=1; g=max(abs(F(x)-F(b["degrees"][e][f"s{k}"])) for k,x in enumerate(d)); lim=0 if e in ("s13","rho") else F(1,10**8); big=max(big,g if lim else 0)
                        if g>lim: bad.append((i,v,e,"degrees",float(g)))
                    for q in b["pairs"]:
                        s=tuple(int(x[1:]) for x in q["sources"]); act=[h for h in hab.values() if set(h[:2])==set(s)]; n+=3
                        if q["active"]!=bool(act) or (act and abs(float(q["c"])-int(act[0][2])/U.L)>1e-15): bad.append((i,v,s,"habit"))
                        for e in ("s15","s15c"):
                            if q["left_out"][e]!=(s in [tuple(x) for x in a["filtered"][e]]): bad.append((i,v,s,e))
                        if abs(float(F(q["weight"]["s16"]))-a["w16"][str(s)])>1e-6: bad.append((i,v,s,"weight"))
                    if a["values"]:
                        for e,x in a["values"].items():
                            for q in ("G","Delta"):
                                n+=1
                                if F(x[q])!=F(b["values"][e][q]): bad.append((i,v,e,q))
        print("pairs",len(idx),"compared",n,"differences",len(bad),bad[:12],"| largest difference of a degree",float(big))
