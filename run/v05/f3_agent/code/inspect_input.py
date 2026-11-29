import json, sys, os, glob
from collections import Counter

d = sys.argv[1]
files = sorted(glob.glob(os.path.join(d, "*.json")))
w = json.load(open(files[0]))
print("keys:", list(w.keys()))
for k, v in w.items():
    if isinstance(v, list):
        print(k, "list len", len(v), "first:", json.dumps(v[:2])[:300])
    elif isinstance(v, dict):
        items = list(v.items())[:3]
        print(k, "dict len", len(v), "first:", json.dumps(items)[:300])
    else:
        print(k, repr(v))
print("rules:")
for r in w["rules"]:
    print(json.dumps(r))
# aggregate checks
draws = []
for f in files:
    w = json.load(open(f))
    draws.append(w["draw_index"])
    assert os.path.basename(f) == f"{w['world_seed']}.json"
    assert w["floor"] == "0.5" and w["alpha_e"] == "0.7"
    assert len(w["sources"]) == 8 and w["sources"] == sorted(w["sources"])
    assert len(w["permutations"]) == 20
    st = Counter(u["status"] for u in w["class_units"])
    pols = Counter(r["polarity"] for r in w["reports_derive"])
    vocab = set(w["vocabulary"])
    assert set(w["truth"].keys()) == vocab
    # all report atoms in vocab?
    nv = sum(1 for r in w["reports_derive"] if r["atom"] not in vocab)
    ca = [u for u in w["class_units"] if not u["atom"].startswith("c")]
    dup = Counter((r["source"], r["atom"]) for r in w["reports_derive"])
    print(w["world_seed"], w["draw_index"], "ents", len(w["entities"]), "vocab", len(vocab), "reports", len(w["reports_derive"]), dict(pols),
          "cu", dict(st), "rep_notvocab", nv, "nonclass_cu", len(ca), "dup", max(dup.values()),
          "repclass", sum(1 for r in w["reports_derive"] if r["atom"].startswith("c")))
print(sorted(draws))
