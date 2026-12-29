"""Independent check of the selection run of S-16F, written before the coder's program was seen. Uses my second generator, my checks and estimators (bagimsiz_v09, adaylar) and, for F, the code below:
one latent per class fact, evidence added as logarithms. Shares no code with v09\\facts, v09\\choice, v09\\sharing, v09\\explore, v09\\worlds.
bagimsiz_secim.py dene | karsilastir DIR a:b:c PREFIX"""
import sys, math, json, itertools
from fractions import Fraction as F
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import bagimsiz_v09 as V
E,U,core=V.E,V.U,V.core
def with_entity(rep,adm):
    """[(kind, members, holds, entity of the class fact or None)]"""
    by={}
    for s,(sg,p,a) in rep: by.setdefault((p,a),[]).append((s,sg==1))
    cl={a[0]:p=="c1" for p,a in adm}; assert len(cl)==len(adm); C=[]
    for (p,a),v in by.items(): C+=[("same",(x[0],y[0]),x[1]==y[1],None) for x,y in itertools.combinations(v,2)]
    for x,y in itertools.permutations(range(20),2):
        if x in cl:
            for i,a in by.get(("r0",(x,y)),()):
                for j,b in by.get(("r1",(x,y)),()): C.append(("rule",(i,j),(a^cl[x])==b,x))
        for i,a in by.get(("r2",(x,y)),()):
            for j,b in by.get(("r3",(x,y)),()):
                for k,c in by.get(("r4",(x,y)),()): C.append(("rule",(i,j,k),(a^b)==c,None))
    return C
def learnF(C,weight=None):
    """weight: {pair of sources: weight of an agreement}; returns (degrees, steps, {entity: pi})"""
    q=[.75]*8; qc=.75; facts={}
    for n,c in enumerate(C):
        if c[3] is not None: facts.setdefault(c[3],[]).append(n)
    den=[2.0]*8; v=[1.0]*len(C)
    for n,(k,m,h,x) in enumerate(C):
        if k=="same" and h and weight: v[n]=weight[tuple(sorted(m))]
    for s in range(8): den[s]=math.fsum([v[n] for n,c in enumerate(C) for z in c[1] if z==s])+2
    for step in range(1,50001):
        num=[[] for _ in range(8)]; pi={}; t=[2*x-1 for x in q]
        for x,ns in facts.items():
            e=[]
            for n in ns: (i,j),h=C[n][1],C[n][2]; p=t[i]*t[j]*(1 if h else -1); e.append(math.log((1-p)/(1+p)))
            L=math.fsum(e)+math.log((1-qc)/qc); pi[x]=1/(1+math.exp(-L)) if L>-700 else 0.0
            for n in ns:
                (i,j),h=C[n][1],C[n][2]
                for a,b in ((i,j),(j,i)):   # P(a right, outcome | state) / P(outcome | state)
                    good=q[a]*(q[b] if h else 1-q[b]); allg=good+(1-q[a])*((1-q[b]) if h else q[b]); goodb=q[a]*((1-q[b]) if h else q[b]); allb=goodb+(1-q[a])*(q[b] if h else 1-q[b])
                    num[a].append((1-pi[x])*good/allg+pi[x]*goodb/allb)
        for n,(k,m,h,x) in enumerate(C):
            if x is not None: continue
            for j,s in enumerate(m):
                P=math.prod(t[z] for i,z in enumerate(m) if i!=j); z=1 if h else -1; num[s].append(v[n]*(1-(1-q[s])*(1-z*P)/(1+z*t[s]*P)))
        new=[(math.fsum(a)+1)/d for a,d in zip(num,den)]; nc=(math.fsum(1-p for p in pi.values())+1)/(len(facts)+2); d=max([abs(nc-qc)]+[abs(a-b) for a,b in zip(new,q)]); q,qc=new,nc
        if d<1e-12: break
    return [F(round(x*10**9),10**9) for x in q],step,pi
def one(seed,prefix):
    s,out,pairs,hab=V.one(seed,prefix); o=U.tables(seed,"diagnostic",prefix)
    for v in ("on","off"):
        A,B=V.world(o[v]["A"]),V.world(o[v]["B"]); ft=core.fit_classes(A["features"]); u=core.memberships(A["features"],ft["centers"],ft["bw"]); adm=[x for x,w in u.items() if w>=core.ALPHA_A]
        C=with_entity(A["reports"],adm); three=[c[:3] for c in C]; assert sorted(len([c for c in C if c[3]==x]) for x in {c[3] for c in C if c[3] is not None})==[14]*8
        R=learnF([c for c in C if c[0]=="rule"]); w={k:float(E.share_weight(m,h,E.agree(R[0][k[0]],R[0][k[1]]))) for k,(m,h) in E.pairs(three).items()}; S=learnF(C); X=learnF(C,w)
        D={"s14rf":R[0],"s14f":S[0],"s16f":X[0],"own":o["reference_off"]}; out[v]["w16f"]={str(k):x for k,x in w.items()}; out[v]["pi"]=X[2]; out[v]["steps"]={"s14rf":R[1],"s14f":S[1],"s16f":X[1]}
        out[v]["degrees"].update({n:[str(F(x)) for x in d] for n,d in D.items()})
        if out[v]["eligible"]:
            fb=core.fit_classes(B["features"]); sc=core.Scorer(B["reports"],core.memberships(B["features"],fb["centers"],fb["bw"]),B["truth"],core.GROUND); a=core.accuracy(B["reports"],B["truth"])
            out[v]["values"].update({n:{"G":str(core.G(d,a)),"Delta":str(core.M_and_delta(sc,d)[1])} for n,d in D.items()})
    return s,out,pairs,hab
if __name__=="__main__":
    import time
    if sys.argv[1]=="dene":
        t=time.time(); s,o,p,h=one(4,"v09-own/"); print("one pair",round(time.time()-t,1),"s; vectors",sorted(o["on"]["values"]),"steps",o["on"]["steps"],"; no value printed")
        # against the enumeration of the SPEC's example, first step
        for h2,want in ((True,("19/28","13/21","13/21")),(False,("3/5","3/5","8/15"))):
            C=[("rule",(0,1),True,0),("rule",(0,2),h2,0)]; keep=math.fsum; q=None
            import types; g=learnF.__code__; f=types.FunctionType(g.replace(co_consts=tuple(2 if c==50001 else c for c in g.co_consts)),globals(),"f",learnF.__defaults__); r=f(C)[0]
            print([str(x) for x in want],"largest difference",max(abs(float(a)-float(F(b))) for a,b in zip(r[:3],want)))
    else:
        D=Path(sys.argv[2]); a,b,c=map(int,sys.argv[3].split(":")); prefix=sys.argv[4]; idx=list(range(a,b,c)); bad=[]; n=0; big=F(0)
        with ProcessPoolExecutor(4,max_tasks_per_child=1) as ex:
            for i,o,pairs,hab in ex.map(one,idx,[prefix]*len(idx)):
                r=json.loads((D/f"pair_{i:04d}.json").read_text())
                for v in ("on","off"):
                    x,y=o[v],r[v]; n+=1
                    if x["eligible"]!=y["eligible"] or x["accuracies"]!=[y["accuracies"][f"s{k}"] for k in range(8)]: bad.append((i,v,"eligible or accuracies"))
                    assert set(x["degrees"])==set(y["degrees"]),(set(x["degrees"])^set(y["degrees"]))
                    for e,d in x["degrees"].items():
                        n+=1; g=max(abs(F(z)-F(y["degrees"][e][f"s{k}"])) for k,z in enumerate(d)); lim=0 if e in ("s13","rho","own") else F(1,10**8); big=max(big,g if lim else 0)
                        if g>lim: bad.append((i,v,e,"degrees",float(g)))
                    for q in y["pairs"]:
                        s=str(tuple(int(z[1:]) for z in q["sources"])); n+=2
                        for e,w in (("s16","w16"),("s16f","w16f")):
                            if abs(float(F(q["weight"][e]))-x[w][s])>1e-6: bad.append((i,v,s,e,"weight"))
                    for e,z in (x["values"] or {}).items():
                        for q in ("G","Delta"):
                            n+=1
                            if F(z[q])!=F(y["values"][e][q]): bad.append((i,v,e,q))
        print("pairs",len(idx),"compared",n,"differences",len(bad),bad[:12],"| largest difference of a degree",float(big))
