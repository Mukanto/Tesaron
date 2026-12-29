"""Does the order of the checks matter? S-16F by the first way with the checks of every fact reversed, 12 selection pairs."""
import sys,json
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"v09")); sys.dont_write_bytecode=True
import locate  # noqa: F401
from worlds import spec3
from evaluation import as_adapted
from facts import first
a,b=int(sys.argv[1]),int(sys.argv[2]); keep=first.facts_of; big=0; same=0
for i in range(a,b,83):
    ad=as_adapted(spec3.generate_pair(i,namespace="diagnostic",prefix="v09-select/").on.A.system_input); first.facts_of=keep; x=first.run(ad,"s16f")
    first.facts_of=lambda f,ad_:{e:c[::-1] for e,c in keep(f,ad_).items()}; y=first.run(ad,"s16f"); d=max(abs(x.q[s]-y.q[s]) for s in x.q); big=max(big,d); same+=x.degrees==y.degrees
print(a,b,"largest change of an unrounded parameter %.2e; same rounded degrees in %d pairs"%(big,same))
