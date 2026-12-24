"""Auditor's probe on DEVELOPMENT worlds (draws 0..n-1). Computes real AUCs of the arms: post-run, audit use only."""
import sys, json, time, random
from collections import defaultdict
from fractions import Fraction as F
from multiprocessing import Pool
ROOT = sys.argv[1]; sys.path.insert(0, ROOT)
import numpy as np
from audit.v06.seeds import dev_seeds
from audit.v06.confirm.worldpath import _generate, _encode
from audit.v05.worlds import check_valid_v05
from audit.v06.outer import inputs_of
from audit.v06.confirm.pipeline import build_world_record
from audit.v06.confirm import values as V, h3 as H3
from audit.v06.universe import evaluate_pass
from audit.v06.sealed_labels import SealedLabels
from tesaron.degrees import support_degrees_from_world
from tesaron.enums import Channel
def macro(comps):
    return float(V.world_value([V.fold_macro(c) for c in comps])), {g: float(v) for g, v in V.world_components(comps).items()}
def one(i):
    ws, es, ss = dev_seeds(i)
    w = _generate(ws); ctx, enc = _encode(w, es)
    ok, reason, h = check_valid_v05(w, ctx, enc)
    inp = inputs_of(w, ctx, enc)
    ts = {s: d.value for s, d in support_degrees_from_world(w).items()}
    rec = build_world_record(inp, ss, ts)
    lab = SealedLabels(w)
    labels = [lab.claim_labels(list(fr.universe)) for fr in rec.folds]
    out = {"i": i, "h": h, "valid": ok}
    for arm in ("L", "E", "IN", "TRUE"):
        out[arm] = macro([V.component_aucs(fr.scores[arm], fr.groups, l) for fr, l in zip(rec.folds, labels)])
    h3 = H3.world_h3(rec, labels)
    out["S"] = (float(h3.m_s), {g: float(v) for g, v in h3.comp_s.items()})
    # random degrees: iid uniform(0.6,0.95) independent of everything, 5 draws
    rng = np.random.default_rng(10_000 + i)
    vals = []
    for k in range(5):
        cs = []
        for fr, l in zip(rec.folds, labels):
            sup = {s: float(x) for s, x in zip(inp.sources, rng.uniform(0.6, 0.95, len(inp.sources)))}
            sc = evaluate_pass(inp.class_units, fr.eval_reports, {"R": sup}, inp.rules, inp.vocab)["R"]
            cs.append(V.component_aucs(sc, fr.groups, l))
        vals.append(macro(cs))
    out["RAND"] = (float(np.mean([v[0] for v in vals])), {g: float(np.mean([v[1][g] for v in vals])) for g in ("OC", "OR", "D")})
    # counts and polarity structure
    cnt = defaultdict(int); orpol = []; rep = defaultdict(list); single = []
    minc = []
    for fr, l in zip(rec.folds, labels):
        nrep = defaultdict(int)
        for r in fr.eval_reports: nrep[(r.polarity, r.atom)] += 1
        for c, g in fr.groups.items():
            pol = "POS" if c[0] is Channel.POS else "NEG"
            kind = "cls" if c[1].pred.startswith("c") else "rel"
            cnt[f"{g}|{kind}|{pol}|{'ok' if l[c] else 'wrong'}"] += 1
            if g == "OR": rep[f"{pol}|{'ok' if l[c] else 'wrong'}"].append(nrep[c])
        for g in ("OC", "OR", "D"):
            a = sum(1 for c, x in fr.groups.items() if x == g and l[c]); b = sum(1 for c, x in fr.groups.items() if x == g and not l[c])
            minc.append((g, a, b))
        # OR restricted to singly reported claims, arms L
        g1 = {c: g for c, g in fr.groups.items() if g == "OR" and nrep[c] == 1}
        s1 = V.component_aucs(fr.scores["L"], g1, l)["OR"]
        t1 = V.component_aucs(fr.scores["TRUE"], g1, l)["OR"]
        # number of reporters as the score
        cntauc = V.component_aucs({c: float(nrep[c]) for c in fr.groups}, fr.groups, l)["OR"]
        # polarity as the score : NEG=1, POS=0
        polauc = V.component_aucs({c: float(c[0] is Channel.NEG) for c in fr.groups}, fr.groups, l)
        single.append((None if s1 is None else float(s1), None if t1 is None else float(t1), float(cntauc), float(polauc["OR"]), float(polauc["D"])))
    out["cnt"] = dict(cnt); out["rep"] = {k: float(np.mean(v)) for k, v in rep.items()}; out["single"] = single; out["minc"] = minc
    return out
if __name__ == "__main__":
    n = int(sys.argv[2]); t = time.time()
    with Pool(2) as p: res = p.map(one, range(n), chunksize=2)
    json.dump(res, open(sys.argv[3], "w"))
    print("done", n, round(time.time() - t, 1))
