"""Eligibility of a B world (S2 sections 2.8, 3.9 and 7.9), computed two ways, and the study ledger.

First way: the actual closure and the frozen scorer's claims of the world, labelled with its truth. Second way: the
formula of section 7.9 on the realised report errors and the audit blocks (WORLD-SPEC-2 only). Source degrees do not enter
which claims exist, so the first way uses the constant degree 1 for every source.
"""

from __future__ import annotations

from dataclasses import dataclass

from worldgen import adapter
from worldgen import serialize as ser

from audit.v06.groups import assign_groups  # noqa: E402  (path set up by the adapter)
from audit.v06.scores import claim_scores, initial_facts  # noqa: E402
from audit.v06.units import relation_units  # noqa: E402
from tesaron.enums import Channel  # noqa: E402

__all__ = ["Counts", "closure_counts", "d_claims", "formula_counts", "formula_eligible", "is_eligible", "ledger",
           "true_atom_set"]


@dataclass(frozen=True)
class Counts:
    """Numbers of correct and wrong statements (generator accounting)."""

    or_correct: int
    or_wrong: int
    d_correct: int
    d_wrong: int

    @property
    def eligible(self) -> bool:
        """OR and D each hold a correct and a wrong statement."""
        return min(self.or_correct, self.or_wrong, self.d_correct, self.d_wrong) > 0


def true_atom_set(scoring_data) -> frozenset:
    return frozenset(adapter.atom(a) for a in scoring_data.true_atoms)


def _scores(adapted, class_units=None) -> tuple:
    """(claim scores with every source degree 1, groups)."""
    units = adapted.class_units if class_units is None else class_units
    support = {s: 1.0 for s in adapted.sources}
    all_units = {**units, **relation_units(adapted.reports, support, adapted.vocabulary)}
    scores = claim_scores(initial_facts(all_units, adapted.vocabulary), adapted.rules, adapted.vocabulary)
    return scores, assign_groups(frozenset(scores), units, adapted.reports)


def d_claims(world, adapted=None) -> dict:
    """{claim: score under constant degrees} of the group D."""
    adapted = adapter.adapt(world.system_input) if adapted is None else adapted
    scores, groups = _scores(adapted)
    return {claim: scores[claim] for claim in scores if groups[claim] == "D"}


def closure_counts(world, adapted=None) -> Counts:
    """Correct and wrong statements of OR and D from the actual closure and the truth of the world."""
    adapted = adapter.adapt(world.system_input) if adapted is None else adapted
    truth = true_atom_set(world.scoring_data)
    scores, groups = _scores(adapted)
    tally = {("OR", True): 0, ("OR", False): 0, ("D", True): 0, ("D", False): 0}
    for claim in scores:
        channel, atom = claim
        if groups[claim] in ("OR", "D"):
            tally[(groups[claim], (atom in truth) is (channel is Channel.POS))] += 1
    return Counts(tally["OR", True], tally["OR", False], tally["D", True], tally["D", False])


def is_eligible(world, adapted=None) -> bool:
    return closure_counts(world, adapted).eligible


# ------------------------------------------------------------------------------------------------ section 7.9
def report_errors(world) -> dict:
    """{(source, atom): 1 if the report is wrong, else 0}."""
    truth = frozenset(world.scoring_data.true_atoms)
    return {(r.source, r.atom): int((r.atom in truth) != (r.polarity == ser.POS)) for r in world.system_input.reports}


def formula_counts(world, usable_fit: bool = True) -> tuple:
    """(correct, wrong) statements in D by the formula of section 7.9. Without a usable fit arrangement C gives none."""
    errors = report_errors(world)

    def error(source, predicate, x, y):
        return errors[(source, ser.AtomId(ser.RELATION, predicate, (x, y)))]

    correct = wrong = 0
    for block in world.audit_data.blocks:
        if block[0] == "C" and usable_fit:
            _, _, x, y, _, j = block
            if error(j, 1, x, y):  # D_correct = head_error
                correct += 1
            else:
                wrong += 1
        elif block[0] == "R":
            _, x, y, k, i, j, bit = block
            inferred = error(i, 2 + bit, x, y) ^ error(j, 3 - bit, x, y)
            if inferred != error(k, 4, x, y):
                if inferred == 0:
                    correct += 1
                else:
                    wrong += 1
    return correct, wrong


def formula_eligible(world, usable_fit: bool = True) -> bool:
    correct, wrong = formula_counts(world, usable_fit)
    return correct > 0 and wrong > 0


# ------------------------------------------------------------------------------------------------ ledger
def ledger(seeds, judge) -> tuple:
    """((seed, eligible), ...): every proposed seed exactly once; an ineligible pair is not replaced."""
    seeds = tuple(seeds)
    if len(set(seeds)) != len(seeds):
        raise ValueError("a pair seed was proposed twice")
    return tuple((seed, bool(judge(seed))) for seed in seeds)
