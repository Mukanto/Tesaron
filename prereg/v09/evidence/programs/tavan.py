"""Ceilings on the 1,000 exploration pairs (descriptive; selects nothing). What would S-16's way reach if more were known? tavan.py FIRST LAST
truew: weights from the true personal reliabilities and the true copying share. nocopy: it is known which reports are copies; those agreements are left out, all others count fully.
own: the personal reliabilities themselves as degrees (the planned arm)."""
import sys, json
from fractions import Fraction as F
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent; sys.path.insert(0,str(H.parent/"v09")); sys.dont_write_bytecode=True
import locate  # noqa: F401
from worlds import spec3
from counting import checks
from sharing import second as S
from evaluation import pair as P, arms
from worldgen import adapter
a,b=int(sys.argv[1]),int(sys.argv[2]); out=[]
for i in range(a,b):
    rec=json.loads((H.parent/"kesif_kosusu"/"kayit"/f"pair_{i:04d}.json").read_text(encoding="utf-8")); p=spec3.generate_pair(i,namespace="diagnostic",prefix="v09-explore/")
    ad=adapter.adapt(p.on.A.system_input); found=checks.by_scan(ad); names=(*ad.sources,checks.CLASS_FACTS); ar=S._Arrays(found,names)
    r=dict(zip(adapter.SOURCES,(F(x) for x in p.reference_off))); info={tuple(q["sources"]):q for q in (rec["on"]["pairs"] if isinstance(rec["on"]["pairs"],list) else rec["on"]["pairs"].values())}
    copied={row.low_report for row in p.records["A"].common if row.used_on}
    s16=np.ones(len(found)); tw=np.ones(len(found)); nc=np.ones(len(found)); nm={str(getattr(s,"value",s)):s for s in ad.sources}
    for k,c in enumerate(found):
        if len(c.members)==2:
            q=S._pair_of(c); e=info[tuple(q)] if tuple(q) in info else info[tuple(str(x) for x in q)]
            if c.holds:
                s16[k]=float(F(e["weight"]["s16"])); ra,rb=(float(r[x]) for x in q); t=ra*rb+(1-ra)*(1-rb); cc=float(e["c"]) if e["active"] else 0.; tw[k]=(1-cc)*t/(cc+(1-cc)*t)
            if any(m.report in copied for m in c.members): nc[k]=0.
    vec={n:S._degrees(ad.sources,S._fixed(len(names),ar,w)[0]) for n,w in (("s16",s16),("truew",tw),("nocopy",nc))}; vec["own"]=r
    assert max(abs(float(vec["s16"][s])-float(F(rec["on"]["degrees"]["s16"][str(s)]))) for s in ad.sources)<1e-7,i
    g=P.evaluate_given_many(p.on,{n:arms.synthetic({s:v for s,v in d.items()}) for n,d in vec.items()},ways="fast")
    out.append([[float(g[n].G),float(g[n].delta["Delta"]),float(g[n].delta["delta_or"]),float(g[n].delta["delta_d"])] for n in ("s16","truew","nocopy","own")])
np.save(H/f"tavan_{a:04d}.npy",np.array(out)); print("done",a,b)
