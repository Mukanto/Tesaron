"""Claim scores of the v0.6 universe (PLAN D2.3 A and B).

`initial_facts`: every channel of a unit with a strictly positive degree; a channel with degree 0 and a NOT_COMPUTED unit
give none. It does not use the Belnap threshold interface nor `audit.v04.prestudy.fact_degrees`.
`claim_scores`: s(f) = max { lambda in (0, 1] : f is in the deductive closure of the initial facts with degree >= lambda },
computed twice (the frozen v0.5 cut sweep and the max-min fixpoint) and asserted equal. Abduction is off.
"""

from __future__ import annotations

from audit.v05.statements import assert_survival_equal, survival_cut_sweep, survival_fixpoint
from tesaron.enums import Channel, ComputationalStatus

__all__ = ["claim_scores", "initial_facts"]


def initial_facts(units: dict, vocab) -> dict:
    """{(channel, atom): degree} of the channels with degree > 0 of the computed units of vocabulary atoms."""
    out = {}
    for atom in sorted(units):
        unit = units[atom]
        if atom not in vocab or unit.status is ComputationalStatus.NOT_COMPUTED:
            continue
        for channel, degree in ((Channel.POS, unit.mu_pos), (Channel.NEG, unit.mu_neg)):
            if degree.value > 0.0:
                out[(channel, atom)] = degree.value
    return out


def claim_scores(initial: dict, rules, vocab) -> dict:
    """{claim: score} with score > 0; the cut-sweep map, asserted equal to the max-min fixpoint."""
    by_sweep = survival_cut_sweep(initial, rules, vocab)
    assert_survival_equal(by_sweep, survival_fixpoint(initial, rules, vocab))
    return by_sweep
