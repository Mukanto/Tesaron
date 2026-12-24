"""Which in-run control sees which injected error? Development draw 0, production objects altered in memory."""
import sys, dataclasses as dc
sys.path.insert(0, sys.argv[1])
from audit.v06.seeds import dev_seeds
from audit.v06.confirm.worldpath import _generate, _encode
from audit.v06.outer import inputs_of
from audit.v06.confirm.pipeline import build_world_record, WorldRecord
from audit.v06.confirm import fidelity as FID, pipeline as P
from audit.v06.confirm.arms import build_fold_arms
from audit.v06.universe import evaluate_pass, common_universe
from audit.v06.groups import assign_groups
ws, es, ss = dev_seeds(0); w = _generate(ws); ctx, enc = _encode(w, es); inp = inputs_of(w, ctx, enc)
rec = build_world_record(inp, ss, None)
show = lambda n, r: print(n, [(x.code, x.ok, x.detail[:80]) for x in FID.run_f1_f4(r)], flush=True)
show("unaltered", rec)
def with_fold(k, **kw): return dc.replace(rec, folds=tuple(dc.replace(f, **kw) if f.fold == k else f for f in rec.folds))
f0 = rec.folds[0]
# a: the evaluated fold leaks into the training set, everything downstream consistent
tr = tuple(inp.reports); arms = build_fold_arms(tr, f0.eval_reports, inp.class_units, inp.rules, inp.vocab, inp.sources)
sc = evaluate_pass(inp.class_units, f0.eval_reports, arms.supports, inp.rules, inp.vocab)
show("a leak into training", with_fold(0, train_reports=tr, arms=arms, scores=sc))
# b: degrees of two sources exchanged after S-12, scores consistent with the exchanged degrees
sup = dict(f0.arms.supports["L"]); s = sorted(sup, key=sup.get); sup[s[0]], sup[s[-1]] = sup[s[-1]], sup[s[0]]
ar = dc.replace(f0.arms, supports={**f0.arms.supports, "L": sup}); sc = evaluate_pass(inp.class_units, f0.eval_reports, ar.supports, inp.rules, inp.vocab)
show("b degrees exchanged after S-12", with_fold(0, arms=ar, scores=sc))
# c: one score altered
sl = dict(f0.scores["L"]); c = sorted(sl)[0]; sl[c] = sl[c] * 0.999
show("c one score", with_fold(0, scores={**f0.scores, "L": sl}))
# d: one group altered
g = dict(f0.groups); c = next(x for x in sorted(g) if g[x] == "OR"); g[c] = "D"; show("d one group", with_fold(0, groups=g))
# e: a wrong PCM (eta doubled): the class units are wrong and every control still passes
from tesaron.encoder.context import Context
bad = dc.replace(ctx, eta=tuple(4 * e for e in ctx.eta)); from tesaron.encoder import encode
enc2 = encode(w, bad); inp2 = inputs_of(w, bad, enc2); show("e wrong eta in the PCM", build_world_record(inp2, ss, None))
