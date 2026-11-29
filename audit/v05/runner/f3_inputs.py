"""The F3 inputs of one test world (PREREG_v0.5 section 6.1): what the fresh F3 agent receives.

Per world one JSON document with the seeds, the entities, the vocabulary, the rules, the D_derive report rows, the class units
(atom, mu_pos as the repr of the float, status), the given support (the true reliabilities as the context carries them, repr of
the floats), the world's truth of every vocabulary atom, the 20 permutations of arm S (data: lists of source indices, `permutation[i]` being the
index, in the sorted `sources`, of the source whose learned d_s source i gets), and the floor 0.50 and alpha_e 0.7. It holds no run
result: no d_s, statement, band, outcome or verdict. `audit/v05/f3/INSTRUCTIONS_F3.md` says what the agent computes from it.
"""

from __future__ import annotations

from audit.v04.diagnosis import KIND_CLS, kind_of
from audit.run_v02 import _rule_json
from audit.v05.estimator import ALPHA_E


def f3_input(work, record, truth_fn) -> dict:
    """The F3 input of one test world; `record` is the world's draw record (draw, world_seed, enc_seed)."""
    world, ctx = work.world, work.context
    given_units = work.systems["given"].encoding.units
    class_units = [{"atom": str(a), "mu_pos": repr(u.mu_pos.value), "status": u.status.name}
                   for a, u in sorted(given_units.items()) if kind_of(a) == KIND_CLS]
    return {
        "world_seed": record["world_seed"], "enc_seed": record["enc_seed"], "draw_index": record["draw"],
        "entities": list(world.entities),
        "sources": sorted(ctx.support),
        "vocabulary": sorted(str(a) for a in ctx.vocabulary),
        "rules": [_rule_json(r) for r in ctx.rules],
        "reports_derive": [{"row_id": r.row_id, "source": r.source, "atom": str(r.atom), "polarity": r.polarity.name}
                           for r in work.reports],
        "class_units": class_units,
        "given_support": {s: repr(ctx.support[s].value) for s in sorted(ctx.support)},
        "permutations": [list(perm) for perm in work.permutations],
        "truth": {str(a): bool(truth_fn(a)) for a in sorted(ctx.vocabulary)},
        "floor": "0.5", "alpha_e": repr(ALPHA_E),
    }
