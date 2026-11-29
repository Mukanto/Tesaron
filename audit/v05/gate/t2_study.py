"""Layer-1 gate study for T-2 (PREREG_v0.5 section 6.3).

plus : the statement degrees of the learned system on a v0.5 development world at m = 4 (seeds 930000-930199 drawn by the study
       rng; a world with undefined bands is skipped and counted), with SYNTHETIC correctness: a statement is wrong iff its midrank
       position u is below 0.15. The errors then fall in band 0 only, so T-2 holds by construction. No real correctness is computed
       (PREREG section 2, no pilot).
minus: plus with the degree-reversal twin NT2 (every degree x replaced by 1 - x; the flags stay).
criterion: audit.v05.gate.common.judge_t2, which calls the T-2 function of the runner (Layer 2) on arrays collected and judged
           separately.
controls (K4): worsen_top_band: in plus, every statement of the top band is made wrong with probability 1/2;
               low_rate_conflict: in plus, the statements in degree order (a stable sort, ties in array order), the last
               ceil(0.05 n) wrong and all others correct. It stands where PREREG 6.3 would have a second minus world: Truth_Gate
               v0.5.1 runs one minus world only.

Run it with audit/v05/gate/certify.py (it imports the audit modules before the leak guard is armed).
"""

from truth_gate import Budget, Control, Criterion, Study, Targets, World

from audit.v05.gate import common as G

STUDY = Study(
    name="T-2: statements of higher degree are, within a tolerance, not less often correct than statements of lower degree",
    criteria=[Criterion("T-2", G.judge_t2)],
    worlds={
        "plus": World(G.plus_data),
        "minus": World(
            G.minus_data,
            derived_from="plus",
            change="the degree-reversal twin NT2: every statement's degree x is replaced by 1 - x before banding, so the bands "
                   "reverse while the correctness flags stay",
        ),
    },
    controls=[Control("worsen_top_band", ["T-2"], transform=G.worsen_top_band),
              Control("low_rate_conflict", ["T-2"], transform=G.low_rate_conflict)],
    budget=Budget(samples=100),
    targets=Targets(),
)
