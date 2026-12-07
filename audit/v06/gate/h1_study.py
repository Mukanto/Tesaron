"""Layer-1 gate study for H1 (PREREG_v0.6 section 6.3, "The design of part 3b"; Appendix A49 and A53).

The worlds are the first 30 development draws (indices 0 to 29) with the truth-free pipeline of the confirmatory path and SYNTHETIC correctness; no real
correctness label is read anywhere (PREREG section 2). The structures are built once by `audit.v06.gate.common.real_structures` at the first call, with the
leak guard armed, and never change; per sample only the labels vary. Truth_Gate passes every sample its own generator (`truth_gate.sampling.stream_rng`).

  plus   : each claim wrong with probability 2/5 (1 - u), u its midrank position in its component-fold; then the eligibility repair.
  minus  : the plus procedure run with the minus stream's OWN generator, then every score replaced by 1 - s, labels unchanged (declared change: the score
           key; `derived_from="plus"` states that minus follows the plus procedure, not a sample-by-sample pairing).
  null   : each claim wrong with probability 3/10 whatever its score; then the repair.
  control `two_components_reversed` (K4): derived from the plus sample, the OR and D scores replaced by 1 - s, OC unchanged. It need not fail by
           construction; K4 decides.
  criterion `H1`: `audit.v06.gate.common.judge_h1` (HOLDS iff H1 is rejected on the sample's 30-world experiment).

Truth_Gate's noise and zeros probes are its own; the study declares none. The outside report `one_component_reversed` is NOT declared here (it is computed
by `audit.v06.gate.certify` and recorded in GATE_TOOL.json). Run it with audit/v06/gate/certify.py, which imports every module before the guard is armed.
"""

from truth_gate import Budget, Control, Criterion, Study, Targets, World

from audit.v06.gate import common as G


def plus_data(rng):
    return G.plus_sample(G.real_structures(), rng)


def minus_data(rng):
    return G.minus_sample(G.real_structures(), rng)


def null_data(rng):
    return G.null_sample(G.real_structures(), rng)


STUDY = Study(
    name="H1: the equal-weight mean of the component AUCs of the L arm exceeds 0.50 over the 30 development worlds",
    criteria=[Criterion("H1", G.judge_h1)],
    worlds={
        "plus": World(plus_data),
        "minus": World(
            minus_data,
            derived_from="plus",
            change="the plus procedure run with the minus stream's own generator, then every score replaced by 1 - s (labels unchanged): "
                   "the scores are the changed key",
        ),
        "null": World(null_data),
    },
    controls=[Control("two_components_reversed", ["H1"], transform=G.two_components_reversed)],
    budget=Budget(samples=100, base_seed=20261105),
    targets=Targets(power=0.80, size=0.05),
)
