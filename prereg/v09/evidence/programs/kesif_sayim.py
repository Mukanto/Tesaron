"""My recount of the exploration's choice from the raw records; no code of v09, plain fractions."""
import json, math
from fractions import Fraction as F
from pathlib import Path
R=[json.loads(p.read_text()) for p in sorted(Path("kesif_kosusu/kayit").glob("pair_*.json"))]; assert [r["index"] for r in R]==list(range(1000)) and all(r[v]["eligible"] for r in R for v in ("on","off"))
X={v:{e:{q:[F(r[v]["values"][e][q]) for r in R] for q in ("G","Delta")} for e in R[0]["on"]["values"]} for v in ("on","off")}
def t(x): n=len(x); m=sum(x)/n; s=sum((a-m)**2 for a in x)/(n-1); return float(m),float(m)/math.sqrt(s/n),(m>0 and m*m*n>=9*s)
def d(v,a,b,q,k=F(1),mar=F(0)): return [x-k*y-mar*z for x,y,z in zip(X[v][a][q],X[v][b][q],X[v]["rho"][q])]
for a,b in (("s16","s15"),("s17","s16"),("s17","s15")): print(a,"against",b,"with margin:",{q:tuple(round(z,4) for z in t(d("on",a,b,q,mar=F(1,100)))[:2]) for q in ("G","Delta")})
for e in ("s16","s17"): print(e,"minus half:",{q:round(t(d("on",e,"rho",q,F(1,2)))[1],3) for q in ("G","Delta")},"| against",{b:{q:(round(t(d("on",e,b,q))[1],4),t(d("on",e,b,q))[2]) for q in ("G","Delta")} for b in ("s14","s14r","s15c")})
print("ratios"); [print(f"  {e:5}"," ".join(f"{v} {q} {float(sum(X[v][e][q])/sum(X[v]['rho'][q])):.3f}" for v in ("on","off") for q in ("G","Delta"))) for e in ("s13","s14","s14r","s15c","s15","s16","s17")]
