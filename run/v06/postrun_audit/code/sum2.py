import json, sys, statistics as st, math
r = json.load(open("dev30b.json")); r1 = json.load(open("dev30.json"))
def line(name, v):
    k = sum(x is None for x in v); v = [x for x in v if x is not None]; m, s = st.mean(v), st.stdev(v)
    print(f"{name:14s} n {len(v)} undefined {k} mean {m:.4f} sd {s:.4f} min {min(v):.3f} max {max(v):.3f} t(0.5) {(m-.5)/(max(s,1e-12)/math.sqrt(len(v))):.1f}")
for a in ("ANTI_L","ANTI_TRUE","FULLPERM","WALL_L","WALL_E"):
    line(a, [x[a][0] for x in r])
    for g in ("OC","OR","D"): line("  "+g, [x[a][1][g] for x in r])
for a in ("POOL_L","POOL_E"): line(a, [x[a] for x in r])
for k in r[0]["split"]: line("split "+k, [x["split"][k] for x in r])
S=[x["S"][0] for x in r1]; P=[x["FULLPERM"][0] for x in r]; E=[x["E"][0] for x in r1]; L=[x["L"][0] for x in r1]
line("L-FULLPERM",[a-b+0.5 for a,b in zip(L,P)]); line("S-FULLPERM",[a-b+0.5 for a,b in zip(S,P)]); line("FULLPERM-E",[a-b+0.5 for a,b in zip(P,E)])
for g in ("OR","D"):
    print(g, "S-FULLPERM", round(st.mean([a["S"][1][g]-b["FULLPERM"][1][g] for a,b in zip(r1,r)]),4), "FULLPERM-E", round(st.mean([b["FULLPERM"][1][g]-a["E"][1][g] for a,b in zip(r1,r)]),4), "L-S", round(st.mean([a["L"][1][g]-a["S"][1][g] for a in r1]),4))
