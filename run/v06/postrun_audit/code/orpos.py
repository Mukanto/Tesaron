import sys, statistics as st
sys.path.insert(0, sys.argv[1])
import numpy as np
from audit.v06.seeds import dev_seeds
from audit.v06.confirm.worldpath import _generate, _encode
from audit.v06.outer import inputs_of
from audit.v06.folds import split_relation_atoms_balanced, fold_reports_balanced
from audit.v06.auc import tie_aware_auc
from audit.v06.sealed_labels import SealedLabels
P, N = [], []
for i in range(30):
    ws, es, ss = dev_seeds(i); w = _generate(ws); ctx, enc = _encode(w, es); inp = inputs_of(w, ctx, enc)
    parts = fold_reports_balanced(inp.reports, split_relation_atoms_balanced(inp.vocab, ss, 4), 4); rng = np.random.default_rng(i); lab = SealedLabels(w)
    for ev in parts:
        l = lab.claim_labels(sorted({(r.polarity, r.atom) for r in ev}))
        for k in range(20):
            d = dict(zip(inp.sources, rng.uniform(.6, .95, 8))); s = {}
            for r in ev: s[(r.polarity, r.atom)] = max(s.get((r.polarity, r.atom), 0), d[r.source])
            for pol, out in (("POS", P), ("NEG", N)):
                a = tie_aware_auc([v for c, v in s.items() if c[0].name == pol and l[c]], [v for c, v in s.items() if c[0].name == pol and not l[c]])
                if a is not None: out.append(float(a))
print("random degrees: OR POS", round(st.mean(P), 4), "OR NEG", round(st.mean(N), 4))
