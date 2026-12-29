"""Descriptive, on the 1,000 exploration pairs (nothing is selected with it): Delta against the 384 assignments that keep the matched
source pairs together, for degrees read from the exploration records. blok_dagitim.py FIRST LAST"""
import sys, json, itertools
from fractions import Fraction as F
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent; sys.path.insert(0,str(H.parent/"v09")); sys.dont_write_bytecode=True
import locate  # noqa: F401
from worlds import spec3
from evaluation import pair as P, ranking, arms
from worldgen import adapter
A=("s16f","rho","s14rf","s14f","s14"); a,b=int(sys.argv[1]),int(sys.argv[2]); out=[]
full=ranking.assignments
for i in range(a,b):
    rec=json.loads((H.parent/"secim_kosusu"/"kayit"/f"pair_{i:04d}.json").read_text(encoding="utf-8")); p=spec3.generate_pair(i,namespace="diagnostic",prefix="v09-select/")
    B=p.on.B; g=P._ground(B,adapter.adapt(B.system_input)); names=sorted(rec["on"]["degrees"]["s16"]); pos={s:k for k,s in enumerate(names)}
    pairs=[tuple(pos[s] for s in q["sources"]) for q in (rec["on"]["pairs"] if isinstance(rec["on"]["pairs"],list) else rec["on"]["pairs"].values())]
    assert sorted(x for q in pairs for x in q)==list(range(8))
    orders=[]
    for perm in itertools.permutations(range(4)):
        for flip in itertools.product((0,1),repeat=4):
            row=[0]*8
            for t,(k,f) in enumerate(zip(perm,flip)): row[pairs[t][0]]=pairs[k][f]; row[pairs[t][1]]=pairs[k][1-f]
            orders.append(row)
    orders=np.array(orders,dtype=np.int8); assert orders.shape==(384,8) and len({tuple(r) for r in orders})==384
    line=[]
    for n in A:
        d=arms.synthetic({s:F(v) for s,v in rec["on"]["degrees"][n].items()}) if n!="rho" else arms.of_reliability({s:F(v) for s,v in rec["on"]["degrees"][n].items()})
        vec=d.numbers(); aucs=P._aucs(g,P._scores(g,vec,False),False); m=(aucs[0]+aucs[1])/2
        assert m==F(rec["on"]["values"][n]["M"]),(i,n)
        ranking.assignments=lambda n_: orders; mb=ranking.permutation_mean_direct(g.closed,g.labels,vec); ranking.assignments=full
        line.append([float(m-mb["M"]),float(aucs[0]-mb["OR"]),float(aucs[1]-mb["D"])])
    out.append(line)
np.save(H/f"blokF_{a:04d}.npy",np.array(out)); print("done",a,b)
