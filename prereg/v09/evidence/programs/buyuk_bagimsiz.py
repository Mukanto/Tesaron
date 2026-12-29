"""Own recount of the large generator tests: my second generator and formulas written here. buyuk_bagimsiz.py PART (0..3) | p"""
import json,math,sys,itertools
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
H=Path(__file__).resolve().parent; sys.path.insert(0,str(H)); import ikinci_uretec_v3 as U
J=json.loads((H.parent/"buyuk_sinamalar/BUYUK_SINAMALAR.json").read_text(encoding="utf-8")); E=lambda s:next(e for e in J["entries"] if s in e["name"]); L=2**64-1
if sys.argv[1]!="p":
    k=int(sys.argv[1]); o={"sel":Counter(),"low":0,"cop":[],"slot":Counter(),"mt":Counter(),"bad":0}
    for z in range(k,8192,4):   # item 10: the habits from their streams; item 9: the coverage slots
        st=lambda n,p:U.S(z,"diagnostic",p+n); p="v09-large/10/"; m=st("pair/structure/matching",p).sh(range(8)); P=sorted(tuple(sorted(m[2*b:2*b+2])) for b in range(4)); a,b_=st("pair/reliability-values",p),st("pair/reliability-assignment",p); v=[600+50*h+a.u(41)-20 for h in range(8)]; nn=b_.sh(range(8)); R={nn[h]:v[h] for h in range(8)}
        act=sorted(st("pair/copy/selection",p).sh(range(4))[:2]); o["sel"]["%d%d"%tuple(act)]+=1; di,pr=st("pair/copy/direction",p),st("pair/copy/probability",p)
        for b in act: i,j=P[b]; og,c=(i,j) if di.u(2)==0 else (j,i); K=pr.w(); w=int(R[c]<R[og]); o["low"]+=w; o["cop"].append((K/L,w))
        for s,x in zip(st("pair/structure/extra-sources","v09-large/9/coverage/").sh(range(8)),range(8)): o["slot"][s,x]+=1
    rows={(r[0],r[1]):r for r in E("used copying decisions")["tests"]}
    for z in range(k,400,4):    # items 4 and 6: whole worlds
        t=U.tables(z,"diagnostic","v09-large/4/stat/",(600,650,700,750,800,850,900,950)); com=[l.split("\t") for l in t["private"]["A/common.tsv"].decode().splitlines()[1:]]
        for b,(og,c,K) in t["habits"].items(): u=sum(int(l[8]) for l in com if int(l[0])==b); r=rows[z,b]; o["bad"]+=(r[2],int(r[3]))!=(u,K)
        t=U.tables(z,"diagnostic","v09-large/6/stat/")["on"]["A"]; m=Counter(l.split("\t")[2] for l in t["reports"].decode().splitlines()); tr=set(t["true_atoms"].decode().split("\n"))
        for p in range(5):
            for x in range(20):
                for y in range(20):
                    if x!=y: a=U.rel(p,x,y); o["mt"][p,m[a],a in tr]+=1
    import pickle; pickle.dump(o,open(H/f"buyuk_{k}.pkl","wb")); sys.exit()
import pickle,glob; O=[pickle.load(open(H/f"buyuk_{k}.pkl","rb")) for k in range(4)]; sel=sum((x["sel"] for x in O),Counter()); low=sum(x["low"] for x in O); cop=[c for x in O for c in x["cop"]]; slot=sum((x["slot"] for x in O),Counter()); mt=sum((x["mt"] for x in O),Counter())
print("item 10 selection same:",dict(sel)==E("(a) which")["counts"],"| lower",low,E("(b) the copier")["with_the_lower_reliability"],"| copiers",len(cop)); print("item 9 slot by source same:",all(E("7.12: coverage slot by source")["table"][s][x]==slot[s,x] for s in range(8) for x in range(8))); print("item 4 copying rows of 400 worlds different:",sum(x["bad"] for x in O))
sys.path.insert(0,str(H.parent/"v09"/"tests")); import large_common as lc,large_items_b as b6; T=lc.Tally(); b6.truth_statistics(0,400,lc.LARGE,T); print("item 6 table of 400 worlds same:",all(T.tables["multiplicity and truth"][p][m][w]==mt[p,m,bool(w)] for p in range(5) for m in range(3) for w in (0,1)))
# p values by formulas of my own
def chi(x,df,n=200000):
    c=1/(2**(df/2)*math.gamma(df/2)); f=lambda u:c*u**(df/2-1)*math.exp(-u/2)*1 if u>0 else (0.5 if df==2 else 0.0)
    hi=x+200; h=(hi-x)/n; return h/3*(f(x)+f(hi)+4*sum(f(x+h*i) for i in range(1,n,2))+2*sum(f(x+h*i) for i in range(2,n,2)))
lf=lambda n:math.lgamma(n+1); C=lambda n,k:lf(n)-lf(k)-lf(n-k)
def fisher(a,b,c,d):
    r,s,n=a+b,a+c,a+b+c+d; w=lambda x:C(s,x)+C(n-s,r-x)-C(n,r); q=w(a); return sum(math.exp(w(x)) for x in range(max(0,r+s-n),min(r,s)+1) if w(x)<=q+1e-7)
f=E("Fisher tests"); P=sorted((fisher(*t),k) for k,t in f["tables"].items()); th={t["name"]:t["p"] for t in f["tests"]}; print("Fisher: smallest %.5f"%P[0][0],"largest difference %.1e"%max(abs(p-th[k]) for p,k in P),"| Holm rejects:",P[0][0]<=.01/36)
g=E("used copying decisions"); big=0; small=1
for z,b,u,K,p in g["tests"]:
    c=int(K)/L; w=[C(40,k)+k*math.log(c)+(40-k)*math.log1p(-c) for k in range(41)]; q=sum(math.exp(x) for x in w if x<=w[u]+1e-9); big=max(big,abs(q-p)); small=min(small,q)
print("binomial: 8,192 tests, smallest %.6f, largest difference %.1e, Holm rejects: %s"%(small,big,small<=.01/8192))
for p in range(5):
    e=E(f"truth of r{p}"); t=[r for r in e["table_by_reporter_count"] if sum(r)]; N=sum(map(sum,t)); co=[sum(r[j] for r in t) for j in (0,1)]; x=sum((r[j]-sum(r)*co[j]/N)**2/(sum(r)*co[j]/N) for r in t for j in (0,1)); print(f"r{p}: chi {x:.4f} df {len(t)-1} p {chi(x,len(t)-1) if len(t)-1>1 else math.erfc(math.sqrt(x/2)):.4f} / {e['p_value']:.4f}")
x=sum((v-8192/6)**2/(8192/6) for v in sel.values()); n=len(cop); print("selection p %.4f / %.4f; direction p (normal) %.4f / %.4f"%(chi(x,5),E("(a) which")["p_value"],math.erfc((abs(low-n/2)-.5)/math.sqrt(n/4)/math.sqrt(2)),E("(b) the copier")["p_value"]))
for name,v in (("all copiers",[c for c,_ in cop]),("lower reliability",[c for c,w in cop if w])):
    v.sort(); n=len(v); D=max(max((i+1)/n-a,a-i/n) for i,a in enumerate(v)); l=D*math.sqrt(n); print("KS",name,"D %.4f p %.4f / %.4f"%(D,min(1,2*sum((-1)**(k-1)*math.exp(-2*k*k*l*l) for k in range(1,60))),E(name if name=="all copiers" else "copiers with the lower")["p_value"]))
x=sum((slot[s,k]-1024)**2/1024 for s in range(8) for k in range(8))*7/8; print("slot by source: chi-square form, df 49: %.1f p %.3f (permutation p %.4f)"%(x,chi(x,49),E("coverage slot by source")["p_value"]))
