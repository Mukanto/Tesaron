"""Astra's R3 (review of draft 3): two holding checks of one class fact, six agreements and one disagreement of s0 and s1, the
anchor 3/4 and 1/2 handed in, start 3/4. First step in both ways of facts/ and in exact fractions."""
import sys
from fractions import Fraction as F
from pathlib import Path
from types import SimpleNamespace as N
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"v09")); sys.dont_write_bytecode=True
import locate  # noqa: F401
import numpy as np
from counting import checks
from facts import first,second
from sharing.first import expected_agreement,weight_s16
C=checks.CLASS_FACTS; m=lambda o,r:N(owner=o,report=r)
cls=[N(kind="with_class_fact",members=(m("s0",1),m(s,2),m(C,None)),holds=True) for s in ("s1","s2")]
same=[N(kind="pair",members=(m("s0",10+i),m("s1",20+i)),holds=i<6) for i in range(7)]
v=weight_s16(expected_agreement(F(3,4),F(1,2)),7,6); w=[float(v) if c.holds else 1. for c in same]
new,pi=first.fact_step(same,w,{"e":cls},{s:.75 for s in ("s0","s1","s2",C)})
names=("s0","s1","s2",C); S=second.System(same,{"e":[("s0","s1",0),("s0","s2",0)]},names); two,_=S.step(np.full(4,.75),np.array(w))
# exact, by plain counting of error patterns
q=F(3,4); good=q*q+(1-q)**2; R=good**2; W=(1-good)**2; p=(1-q)*W/((1-q)*W+q*R)
right=(1-p)*q*q/good+p*q*(1-q)/(1-good); ag=q*q/good; dis=q*(1-q)/(2*q*(1-q)); V=F(1,2)
E={"s0":(2*right+6*V*ag+dis+1)/(2+6*V+1+2),"s1":(right+6*V*ag+dis+1)/(1+6*V+1+2),"s2":(right+1)/3,C:(1-p+1)/3}
want=dict(zip(names,(F(207,280),F(177,245),F(13,21),F(53,84)))); print("v",v,"| exact equals Astra's values:",E==want)
print("largest difference first way %.2e, second way %.2e"%(max(abs(new[s]-float(want[s])) for s in names),max(abs(two[i]-float(want[s])) for i,s in enumerate(names))))
ones,_=first.fact_step(same,[1.]*7,{"e":cls},{s:.75 for s in names}); print("a program that ignores the weights gives s0 %.4f instead of %.4f"%(ones["s0"],float(want["s0"])))
import json; K=Path("../secim_kosusu/kayit"); Q=[json.loads((K/f"pair_{i:04d}.json").read_text())["on"]["values"] for i in range(1000)]
for k in ("G","Delta"):
    x=np.array([float(F(r["s16f"][k])-F(r["rho"][k])/2) for r in Q]); g=((x-x.mean())**3).mean()/x.std()**3; c=1.7525; print(k,"skewness %.2f, first-order size of the test %.2f%%"%(g,4-100*g*(2*c*c+1)*np.exp(-c*c/2)/np.sqrt(2*np.pi)/6/np.sqrt(1000)))
