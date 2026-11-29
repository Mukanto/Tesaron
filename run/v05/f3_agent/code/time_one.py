import json, sys, time, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f3

w = json.load(open(sys.argv[1], encoding="utf-8"))
t = time.time()
o, m = f3.process_world(w)
print("time", round(time.time() - t, 2))
print("sources", o["sources"])
print("sources_c", o["sources_c"])
print("n stmts learned", len(o["learned"]["statements"]), "given", len(o["given"]["statements"]))
print("t2 L", {k: v for k, v in o["learned"]["t2"].items() if k != "errors"}, "defined", o["learned"]["t2"]["defined"])
print("t2 G sizes", o["given"]["t2"]["band_sizes"])
print("arms L sizes", {k: v["band_sizes"] for k, v in o["learned"]["arms"].items()})
print("c sizes", o["learned_c"]["t2"]["band_sizes"], "o sizes", o["arm_o"]["band_sizes"])
print("spearman", o["spearman"])
print("n implicated", sum(m["implicated"].values()), "c", sum(m["implicated_c"].values()))
