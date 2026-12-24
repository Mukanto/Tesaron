"""Auditor's probe 2 on DEVELOPMENT worlds: inverted degrees, full random permutations of L's degrees, safety wall, >=5/>=5, pooled."""
import sys, json, time
from fractions import Fraction as F
from multiprocessing import Pool
ROOT = sys.argv[1]; sys.path.insert(0, ROOT)
import numpy as np
from audit.v06.seeds import dev_seeds
from audit.v06.confirm.worldpath import _generate, _encode
from audit.v06.outer import inputs_of
from audit.v06.confirm.pipeline import build_world_record
from audit.v06.confirm import values as V, masks as M
from audit.v06.universe import evaluate_pass
from audit.v06.auc import tie_aware_auc
from audit.v06.sealed_labels import SealedLabels
from tesaron.degrees import support_degrees_from_world
from tesaron.enums import Channel
def macro(comps):
    wc = V.world_components(comps); fm = [V.fold_macro(c) for c in comps]
    return (None if any(m is None for m in fm) else float(V.world_value(fm))), {g: None if v is None else float(v) for g, v in wc.items()}
def one(i):
    ws, es, ss = dev_seeds(i)
    w = _generate(ws); ctx, enc = _encode(w, es); inp = inputs_of(w, ctx, enc)
    ts = {s: d.value for s, d in support_degrees_from_world(w).items()}
    rec = build_world_record(inp, ss, ts); lab = SealedLabels(w)
    labels = [lab.claim_labels(list(fr.universe)) for fr in rec.folds]
    out = {"i": i}; rng = np.random.default_rng(20_000 + i); K = 8
    arms = [{} for _ in rec.folds]
    for f, fr in enumerate(rec.folds):
        L = fr.arms.supports["L"]; hi, lo = max(L.values()), min(L.values())
        arms[f]["ANTI_L"] = {s: float(hi + lo - v) for s, v in L.items()}
        arms[f]["ANTI_TRUE"] = {s: float(1.52 - v) for s, v in ts.items()}
        for k in range(K):
            p = rng.permutation(8); src = list(inp.sources)
            arms[f][f"P{k}"] = {src[a]: L[src[int(p[a])]] for a in range(8)}
    sc = [evaluate_pass(inp.class_units, fr.eval_reports, arms[f], inp.rules, inp.vocab) for f, fr in enumerate(rec.folds)]
    for a in ("ANTI_L", "ANTI_TRUE"):
        out[a] = macro([V.component_aucs(sc[f][a], fr.groups, labels[f]) for f, fr in enumerate(rec.folds)])
    vals = [macro([V.component_aucs(sc[f][f"P{k}"], fr.groups, labels[f]) for f, fr in enumerate(rec.folds)]) for k in range(K)]
    out["FULLPERM"] = (float(np.mean([v[0] for v in vals])), {g: float(np.mean([v[1][g] for v in vals])) for g in ("OC", "OR", "D")})
    keep = [M.safety_wall(fr.train_reports, inp.class_units, inp.rules, inp.vocab, fr.universe) for fr in rec.folds]
    for a in ("L", "E"):
        out["WALL_" + a] = macro([M.subset_components(fr.scores[a], fr.groups, l, k) for fr, l, k in zip(rec.folds, labels, keep)])
        out["POOL_" + a] = float(np.mean([float(tie_aware_auc([fr.scores[a][c] for c in fr.groups if l[c]], [fr.scores[a][c] for c in fr.groups if not l[c]])) for fr, l in zip(rec.folds, labels)]))
    # D by claim type, arm L and E
    d = {}
    for a in ("L", "E"):
        for name, test in (("cls", lambda c: c[1].pred.startswith("c")), ("rel", lambda c: not c[1].pred.startswith("c"))):
            vs = []
            for fr, l in zip(rec.folds, labels):
                g = {c: x for c, x in fr.groups.items() if x == "D" and test(c)}
                vs.append(V.component_aucs(fr.scores[a], g, l)["D"])
            vs = [float(v) for v in vs if v is not None]; d[f"{a}|{name}"] = float(np.mean(vs)) if vs else None
        for pol in (Channel.POS, Channel.NEG):
            vs = []
            for fr, l in zip(rec.folds, labels):
                g = {c: x for c, x in fr.groups.items() if x == "OR" and c[0] is pol}
                vs.append(V.component_aucs(fr.scores[a], g, l)["OR"])
            vs = [float(v) for v in vs if v is not None]; d[f"{a}|OR|{pol.name}"] = float(np.mean(vs)) if vs else None
    out["split"] = d
    return out
if __name__ == "__main__":
    n = int(sys.argv[2]); t = time.time()
    with Pool(2) as p: res = p.map(one, range(n), chunksize=2)
    json.dump(res, open(sys.argv[3], "w")); print("done", n, round(time.time() - t, 1))
