import json, sys, statistics as st, math
r = json.load(open(sys.argv[1])); n = len(r)
print("n", n, "valid", sum(x["valid"] for x in r))
def line(name, v):
    m, s = st.mean(v), st.stdev(v); print(f"{name:14s} mean {m:.4f} sd {s:.4f} min {min(v):.3f} max {max(v):.3f} t(0.5) {(m-.5)/(s/math.sqrt(n)):.1f}" if s else f"{name} {m}")
for a in ("L","S","E","IN","TRUE","RAND"):
    line(a, [x[a][0] for x in r])
    for g in ("OC","OR","D"):
        line("  "+a+" "+g, [x[a][1][g] for x in r])
line("(OR+D)/2 L", [(x["L"][1]["OR"]+x["L"][1]["D"])/2 for x in r])
line("(OR+D)/2 E", [(x["E"][1]["OR"]+x["E"][1]["D"])/2 for x in r])
print("OC identical L/E worlds", sum(x["L"][1]["OC"]==x["E"][1]["OC"] for x in r))
line("L-S", [x["L"][0]-x["S"][0] for x in r]); line("S-E", [x["S"][0]-x["E"][0] for x in r]); line("L-E", [x["L"][0]-x["E"][0] for x in r])
cnt = {}
for x in r:
    for k, v in x["cnt"].items(): cnt[k] = cnt.get(k, 0) + v
print({k: cnt[k] for k in sorted(cnt)})
for k in ("POS|ok","POS|wrong","NEG|ok","NEG|wrong"): print("reporters", k, round(st.mean([x["rep"][k] for x in r if k in x["rep"]]), 2))
for j, nm in enumerate(("OR singly L","OR singly TRUE","OR count score","OR polarity score","D polarity score")):
    v = [s[j] for x in r for s in x["single"] if s[j] is not None]; print(nm, round(st.mean(v), 4))
mc = {}
for x in r:
    for g, a, b in x["minc"]: mc.setdefault(g, []).append(min(a, b))
print({g: (min(v), sorted(v)[len(v)//2]) for g, v in mc.items()})
