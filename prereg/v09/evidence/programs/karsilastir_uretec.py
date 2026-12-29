import os, sys, hashlib
os.environ["TESARON_FROZEN"]=r"E:\Claude Projects\Tesaron"; sys.dont_write_bytecode=True
sys.path[:0]=[r"E:\Claude Projects\Tesaron_taslak\v09_kod\v09",r"E:\Claude Projects\Tesaron_taslak\v09_kod\denetim"]
import locate, ikinci_uretec_v3 as U
from worlds import spec3
a,b=map(int,sys.argv[1:3]); bad=[]; n=0; dig=hashlib.sha256()
for z in range(a,b):
    for R in (None,(775,)*8) if z%5==0 else (None,):
        p=spec3.generate_pair(z,namespace="diagnostic",prefix="v09-own/",reliabilities=R); spec3.check_pair(p); o=U.tables(z,"diagnostic","v09-own/",R)
        for v in ("on","off"):
            w=getattr(p,v)
            for W in "AB":
                t=spec3.public_tables(getattr(w,W))
                for k,x in o[v][W].items():
                    n+=1; key=[q for q in t if q.split(".")[0]==k]; dig.update(x)
                    if len(key)!=1 or t[key[0]]!=x: bad.append((z,v,W,k))
            if list(getattr(p,"reference_"+v))!=o["reference_"+v]: bad.append((z,v,"reference"))
        t=spec3.private_tables(p)
        if set(t)!=set(o["private"]): bad.append((z,"names",sorted(t)))
        for k,x in o["private"].items():
            n+=1; dig.update(x)
            if t.get(k)!=x: bad.append((z,k))
print(a,b,"tables",n,"differences",len(bad),bad[:5],dig.hexdigest()[:12])
