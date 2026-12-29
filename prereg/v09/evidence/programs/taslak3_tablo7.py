"""Section 7 of the v0.9 pre-registration: 200,000 resampled studies for every share; and facts used in the text."""
import json, sys
from fractions import Fraction as F
from math import sqrt
from pathlib import Path
import numpy as np
K=Path(__file__).resolve().parent.parent/"secim_kosusu"/"kayit"; R=[json.loads(p.read_text(encoding="utf-8")) for p in sorted(K.glob("pair_*.json"))]
v=lambda a,q:np.array([float(F(r["on"]["values"][a][q])) for r in R]); n=1000; c=1.7525
gr,dr=v("rho","G"),v("rho","Delta"); a=v("s16f","G")-gr/2; b=v("s16f","Delta")-dr/2; ma,mb=a.mean(),b.mean(); a-=ma; b-=mb
if sys.argv[1]=="facts":
    print("checks per source:",{json.dumps(r["on"]["checks"],sort_keys=True)[:300] for r in R[:3]}); print("eligible:",sum(bool(r["on"]["eligible"]) for r in R),sum(bool(r["off"]["eligible"]) for r in R))
    print("below_low:",{json.dumps(r["on"]["below_low"]) for r in R}); print("namespaces:",{(r["namespace"],r["prefix"]) for r in R}); sys.exit()
rng=np.random.default_rng([912,int(sys.argv[1])]); H=(.5,.51,.52,.53,.54,.55,.56); k=np.zeros((len(H)+2,3)); N=0
for _ in range(5):
    B=10000; W=rng.multinomial(n,[1/n]*n,size=B).astype(float); N+=B
    def ms(x): m=W@x/n; return m,np.sqrt((W@(x*x)-n*m*m)/(n-1)/n)
    (m1,s1),(m2,s2)=ms(a),ms(b); Q=rng.multinomial(n,[1/n]*n,size=B)/n
    for i,h in enumerate(H): p=m1+(h-.5)*gr.mean()>=c*s1; q=m2+(h-.5)*dr.mean()>=c*s2; k[i]+=p.sum(),q.sum(),(p&q).sum()
    p=m1+ma>=c*s1; q=m2+mb>=c*s2; k[-2]+=p.sum(),q.sum(),(p&q).sum(); p=m1+ma+Q@a>=c*s1; q=m2+mb+Q@b>=c*s2; k[-1]+=p.sum(),q.sum(),(p&q).sum()
np.save(f"t8_{sys.argv[1]}.npy",np.vstack([k,[N]*3]))
