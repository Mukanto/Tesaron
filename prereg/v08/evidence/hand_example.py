"""Expected values of the v0.7 hand-made A/B example for S-13 and S-14 (own checks and EM by enumeration; scores, AUCs, permutation means and G from elle_ornek.py, which imports nothing of the project)."""
import sys, json, itertools
from fractions import Fraction as F
from pathlib import Path
sys.path[:0]=["E:/Claude Projects/Tesaron/prereg/v07/evidence","E:/Claude Projects/Tesaron_taslak/v08_kod/denetim"]; sys.dont_write_bytecode=True
import elle_ornek as e, bagimsiz as b
d=json.loads(Path("E:/Claude Projects/Tesaron/v07/tests/ornek_ab.json").read_text(encoding="utf-8")); X=d["expected"]
tup=lambda L:[(s,q,tuple(a)) for s,q,a in L]; B=tup(d["B_reports"]); true={tuple(a) for a in d["B_true_atoms"]}; typ=e.fit(d["features_quarters"])
def checks(rep):
    by={}
    for s,q,a in rep: by.setdefault(a,[]).append((s,q=="POS"))
    for x in range(4):
        for k in (0,1):
            if typ[x][k]>=.7: by.setdefault(("c",1,x),[]).append((8,k==1))
    C=[((i[0],j[0]),i[1]==j[1]) for a,v in by.items() if a[0]=="r" for i,j in itertools.combinations(v,2)]
    for x,y in itertools.permutations(range(4),2):
        for t in ((("c",1,x),("r",0,x,y),("r",1,x,y)),(("r",2,x,y),("r",3,x,y),("r",4,x,y))):
            if all(a in by for a in t): C+=[(tuple(z[0] for z in c),(c[0][1]^c[1][1])==c[2][1]) for c in itertools.product(*(by[a] for a in t))]
    return C
def arm(deg):
    acc=[F(x) for x in X["accuracy_B"]]; sc=e.scores(B,typ,deg); m=e.permutation_means(B,typ,true,deg); u={c:e.auc(sc,true,c)[0] for c in ("OR","D")}
    return {"degrees":[str(x) for x in deg],"G":str(e.G(deg,acc)),"AUC_OR":str(u["OR"]),"AUC_D":str(u["D"]),"mean_AUC_OR":str(m["OR"]),"mean_AUC_D":str(m["D"]),"Delta":str(sum(u[c]-m[c] for c in u)/2)}
def solve(rep):
    C=checks(rep); w,steps=b.weighted(C); o={"checks":len(C),"held":sum(h for _,h in C),"s13":arm(b.simple(C)),"s14":arm(w),"s14_steps":steps}
    g=lambda a:F(o[a]["G"]); D=lambda a:F(o[a]["Delta"]); r=X["true"]
    o.update(C2=str(g("s13")-F(r["G"])/2),C4=str(D("s13")-F(r["Delta"])/2),D2=str(g("s14")-g("s13")),D4=str(D("s14")-D("s13"))); return o
if __name__=="__main__":
    A=tup(d["A_reports"]); t=arm([F(x) for x in X["arms"]["rules"]["d"]]); assert (t["G"],t["Delta"])==(X["learned"]["G"],X["learned"]["Delta"]); print("S-12 as in v0.7")
    ren=d["rename_only_A"]["new_name_of_source"]; out={"source":"v07/tests/ornek_ab.json","as_given":solve(A),"rename_only_A":solve([(ren[s],q,a) for s,q,a in A])}
    Path(sys.argv[1]).write_text(json.dumps(out,indent=1)+"\n",encoding="utf-8",newline="\n")
    for k in ("as_given","rename_only_A"): print(k,{x:(y if not isinstance(y,dict) else {i:j for i,j in y.items() if i in("degrees","G","Delta")}) for x,y in out[k].items()})
