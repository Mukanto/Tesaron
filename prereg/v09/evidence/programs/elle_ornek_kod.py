"""The hand-made example of v0.9 against the existing code (facts/, both ways, and the frozen evaluation)."""
import json,sys
from fractions import Fraction as F
from pathlib import Path
H=Path(__file__).resolve().parent; sys.path.insert(0,str(H.parent/"v09")); sys.dont_write_bytecode=True
import locate
from worldgen import serialize as ser, spec2
from evaluation import pair as P, arms
from facts import learn
D=json.loads((locate.REPOSITORY/"v07/tests/ornek_ab.json").read_text(encoding="utf-8")); O=json.loads((H.parent/"ORNEK_AB_v09.json").read_text())
at=lambda e:ser.AtomId(ser.CLASS if e[0]=="c" else ser.RELATION,e[1],tuple(e[2:]))
def inp(rep): return spec2.SystemInput(tuple(ser.FeatureRec(f"F{len(r)*x+t:03d}",x,(q,)) for x,r in enumerate(D["features_quarters"]) for t,q in enumerate(r)),tuple(tuple(p) for p in D["prototypes_quarters"]),D["sigma_quarters"],tuple(ser.ReportRec(f"R{n:04d}",s,at(a),q) for n,(s,q,a) in enumerate(rep)),spec2.RULES)
pair=P.hand_pair(inp(O["A_reports"]),inp(D["B_reports"]),true_atoms_B=tuple(at(a) for a in D["B_true_atoms"]),reliabilities=D["reliabilities_thousandths"]); bad=0
for n in ("s14rf","s14f","s16f"):
    L=learn.learn(pair.A.system_input,n,"both"); gap=max(abs(L.degrees[f"s{i}"]-F(x)) for i,x in enumerate(O[n]["degrees"])); g=P.evaluate_given_many(pair,{"x":arms.synthetic(dict(L.degrees))},ways="both",direct_mean=True)["x"]
    same=(g.G==F(O[n]["G"]),g.delta["Delta"]==F(O[n]["Delta"]),g.delta["auc_or"]==F(O[n]["AUC_OR"]),g.C2==F(O["C2"]) if n=="s16f" else True,g.C4==F(O["C4"]) if n=="s16f" else True,L.steps==O["steps"][n]); print(n,"largest difference of a degree %.1e"%float(gap),same); bad+=gap>F(1,10**8) or not all(same)
    if n=="s16f": print("weights",{",".join(p.sources):str(p.weight) for p in L.pairs},O["weights"])
print("bad",bad)
