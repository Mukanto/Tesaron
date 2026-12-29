"""Expected values of the hand-made example of v0.9 (PREREG v0.9 section 6), written before the code of part 4 exists.
World B, features and reliabilities are those of the hand-made example of v0.7; world A is new. Nothing of the project is
imported except the plain functions of prereg/v07/evidence/elle_ornek.py, which itself imports nothing of the project."""
import sys,json,itertools,math
from fractions import Fraction as F
from pathlib import Path
R=Path(__file__).resolve().parents[3]/"Tesaron"; sys.path.insert(0,str(R/"prereg/v07/evidence")); sys.dont_write_bytecode=True
import elle_ornek as e
d=json.loads((R/"v07/tests/ornek_ab.json").read_text(encoding="utf-8")); X=d["expected"]; tup=lambda L:[(s,q,tuple(a)) for s,q,a in L]
B=tup(d["B_reports"]); true={tuple(a) for a in d["B_true_atoms"]}; typ=e.fit(d["features_quarters"]); PAIRS=((0,1),(2,3),(4,5),(6,7))
cls=[1 if typ[x][1]>=.7 else 0 for x in range(4)]; assert all(max(t)>=.7 for t in typ)
# ---- world A: true values, then who reports what; a star means the report is wrong
ALL=list(itertools.permutations(range(4),2)); r0={a:(3*a[0]+a[1])%2 for a in ALL}; A=[]
def say(s,p,x,y,v,wrong=False): A.append((s,"POS" if bool(v)!=wrong else "NEG",("r",p,x,y)))
WHO=((0,1),(0,2),(3,1),(2,3),(0,4),(1,5),(5,2),(4,3),(1,2),(0,3),(4,1),(5,0))                # reporters of r0 and r1, in each of the 12 ordered pairs
for k,((x,y),(i,j)) in enumerate(zip(ALL,WHO)): say(i,0,x,y,r0[x,y]); say(j,1,x,y,cls[x]^r0[x,y],k in (4,7))    # two violated class checks
for (x,y),t,w in (((2,3),((0,1),(1,0),(2,1)),None),((3,2),((2,1),(3,1),(0,0)),None),((3,1),((0,0),(3,1),(5,1)),5),((2,1),((1,1),(0,1),(3,0)),None),((3,0),((2,0),(1,1),(4,1)),None)):
    for p,(s,v) in zip((2,3,4),t): say(s,p,x,y,v,s==w)                                     # three reports; one of five is violated
REST=((0,1),(0,2),(0,3),(1,0),(1,2),(1,3),(2,0))
for k,(x,y) in enumerate(REST): say(0,2,x,y,k%2); say(1,2,x,y,k%2,k==6)                    # s0 and s1: six agree, one not,
for x,y in REST[3:5]: say(0,3,x,y,1); say(1,3,x,y,1)                                       # and two more agree: 8 of 9
for k,(x,y) in enumerate(REST[:3]): say(2,3,x,y,1); say(3,3,x,y,1,k==1)                    # s2 and s3: two agree, one not
say(6,4,1,3,1); say(7,4,2,0,0)                                                              # in no check: two equal degrees 1/2
# ---- checks by enumeration
def checks(rep):
    by={}; C=[]
    for s,q,a in rep: by.setdefault(a,[]).append((s,int(q=="POS")))
    for a,v in by.items(): C+=[("same",(i[0],j[0]),i[1]==j[1],None) for i,j in itertools.combinations(v,2)]
    for x,y in itertools.permutations(range(4),2):
        for i in by.get(("r",0,x,y),()):
            for j in by.get(("r",1,x,y),()): C.append(("class",(i[0],j[0]),(cls[x]^i[1])==j[1],x))
        for t in itertools.product(*(by.get(("r",p,x,y),()) for p in (2,3,4))): C.append(("three",tuple(z[0] for z in t),(t[0][1]^t[1][1])==t[2][1],None))
    return C
# ---- learning: every probability from the sum over all patterns of errors, no formula of the specification
def learn(C,weight={}):
    q=[F(3,4)*1.0]*8; qc=.75; facts=sorted({c[3] for c in C if c[3] is not None})
    for step in range(1,50001):
        up=[[] for _ in range(8)]; dn=[[] for _ in range(8)]; pi={}
        def patterns(m,odd): return [(z,math.prod((1-q[s]) if b else q[s] for s,b in zip(m,z))) for z in itertools.product((0,1),repeat=len(m)) if sum(z)%2==odd]
        for x in facts:
            L=[(1-qc) if w else qc for w in (0,1)]
            for c in C:
                if c[3]==x:
                    for w in (0,1): L[w]*=sum(p for _,p in patterns(c[1],w^(not c[2])))
            pi[x]=L[1]/(L[0]+L[1])
        for kind,m,h,x in C:
            v=weight.get(m,1.) if kind=="same" and h else 1.
            for state,share in (((0,1-pi[x]),(1,pi[x])) if x is not None else ((0,1.),)):
                P=patterns(m,state^(not h)); T=sum(p for _,p in P)
                for i,s in enumerate(m): up[s].append(v*share*sum(p for z,p in P if not z[i])/T)
            for s in m: dn[s].append(v)
        new=[(math.fsum(u)+1)/(math.fsum(n)+2) for u,n in zip(up,dn)]; nc=(math.fsum(1-p for p in pi.values())+1)/(len(facts)+2)
        change=max([abs(nc-qc)]+[abs(a-b) for a,b in zip(new,q)]); q,qc=new,nc
        if change<1e-12: break
    return [F(round(z*10**9),10**9) for z in q],step
def weights(C,q):
    out={}
    for m in {c[1] for c in C if c[0]=="same"}:
        S=[c for c in C if c[0]=="same" and c[1]==m]; h=sum(c[2] for c in S); a=q[m[0]]*q[m[1]]+(1-q[m[0]])*(1-q[m[1]]); k=F(h,len(S)+2)
        if h: out[m]=min(F(1),(a/(1-a))/(k/(1-k)))
    return out
# ---- values in B
acc=[F(x) for x in X["accuracy_B"]]; auc=lambda deg:[e.auc(e.scores(B,typ,deg),true,c)[0] for c in ("OR","D")]
def arm(deg):
    u=auc(deg); m=e.permutation_means(B,typ,true,deg); m=[m["OR"],m["D"]]; blocks=[]
    for perm in itertools.permutations(range(4)):
        for flip in itertools.product((0,1),repeat=4):
            z=[None]*8
            for k,(p,f) in enumerate(zip(perm,flip)): z[PAIRS[k][0]],z[PAIRS[k][1]]=deg[PAIRS[p][f]],deg[PAIRS[p][1-f]]
            blocks.append(sum(auc(z))/2)
    assert len(blocks)==384
    return {"degrees":[str(x) for x in deg],"G":str(e.G(deg,acc)),"AUC_OR":str(u[0]),"AUC_D":str(u[1]),"mean_AUC_OR":str(m[0]),"mean_AUC_D":str(m[1]),"Delta":str((sum(u)-sum(m))/2),"Delta_P":str(sum(u)/2-sum(blocks)/384)}
if __name__=="__main__":
    C=checks(A); rf,n0=learn([c for c in C if c[0]!="same"]); w=weights(C,rf); f,n1=learn(C); s,n2=learn(C,{m:float(x) for m,x in w.items()})
    rho=[F(x,1000) for x in d["reliabilities_thousandths"]]; o={"s16f":arm(s),"s14rf":arm(rf),"s14f":arm(f),"rho":arm(rho)}
    assert (o["rho"]["G"],o["rho"]["Delta"])==(X["true"]["G"],X["true"]["Delta"])       # as in the example of v0.7
    v=lambda a,q:F(o[a][q]); out={"A_reports":[[s_,q,list(a)] for s_,q,a in A],"source_pairs":PAIRS,"everything_else":"v07/tests/ornek_ab.json",
     "checks":{k:[sum(c[0]==k for c in C),sum(c[0]==k and c[2] for c in C)] for k in ("same","class","three")},"weights":{f"s{m[0]},s{m[1]}":str(x) for m,x in sorted(w.items())},
     "steps":{"s14rf":n0,"s14f":n1,"s16f":n2},**o,"C2":str(v("s16f","G")-v("rho","G")/2),"C4":str(v("s16f","Delta")-v("rho","Delta")/2),"C4_P":str(v("s16f","Delta_P")-v("rho","Delta_P")/2)}
    Path(sys.argv[1]).write_text(json.dumps(out,indent=1)+"\n",encoding="utf-8",newline="\n"); print({k:x for k,x in out.items() if k!="A_reports"}); print({x:sum(c[3]==x for c in C) for x in range(4)})
