"""The step of the fact-level estimator against plain counting: one class fact in K checks, every pattern of errors (fact, two members per check) listed in exact fractions."""
import itertools, math, random
from fractions import Fraction as F
R=random.Random(5); worst=0
for trial in range(200):
    K=R.choice((1,2,3,4)); q=[F(R.randint(52,97),100) for _ in range(5)]; qc=F(R.randint(52,97),100); ch=[tuple(R.sample(range(5),2)) for _ in range(K)]; z=[R.choice((1,-1)) for _ in range(K)]
    tot=F(0); bad=F(0); wrong=[[F(0),F(0)] for _ in range(K)]
    for f in (0,1):
        for e in itertools.product((0,1),repeat=2*K):
            if any(((f+e[2*k]+e[2*k+1])%2==0)!=(z[k]==1) for k in range(K)): continue
            p=(1-qc) if f else qc
            for k in range(K):
                for m in (0,1): x=q[ch[k][m]]; p*=(1-x) if e[2*k+m] else x
            tot+=p; bad+=p*f
            for k in range(K):
                for m in (0,1): wrong[k][m]+=p*e[2*k+m]
    t=[float(2*x-1) for x in q]; pr=[z[k]*t[ch[k][0]]*t[ch[k][1]] for k in range(K)]; L=sum(math.log1p(-x)-math.log1p(x) for x in pr); pi=1/(1+math.exp(-(L+math.log(float((1-qc)/qc))))); worst=max(worst,abs(pi-float(bad/tot)))
    for k in range(K):
        for m in (0,1):
            i,j=ch[k][m],ch[k][1-m]; y=1-float(q[i]); w=(1-pi)*y*(1-z[k]*t[j])/(1+pr[k])+pi*y*(1+z[k]*t[j])/(1-pr[k]); worst=max(worst,abs(w-float(wrong[k][m]/tot)))
print("200 random cases, largest difference between the formula and counting: %.1e"%worst)
