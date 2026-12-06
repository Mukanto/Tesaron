"""F4 (PREREG_v0.6 section 6.1): the common claim universe of an evaluation pass, written again, and the first mandatory test of
R1-5: U_L = U_S = U_E = U_in-sample = U_true.

The universe of an arm is the set of facts of the closure of the arm's initial facts (every positive degree, no emission
threshold); every claim must score above 0. Built from plain data with the independent scores of `audit.v06.indep.scores`.
"""

from __future__ import annotations

from audit.v06.indep import scores as S
from audit.v06.indep.closure import fact_key
from audit.v06.indep.s12 import vocab_keys

__all__ = ["arm_scores", "compare_pass", "key_of_claim"]


def key_of_claim(claim) -> tuple:
    """The (channel name, pred, args) key of a production claim (channel enum, atom)."""
    return fact_key(*claim)


def arm_scores(class_units, eval_reports, source_degree: dict, rules, vocab) -> dict:
    """{fact key: score} of one arm in one evaluation pass."""
    vkeys = vocab_keys(vocab)
    initial = S.initial_degrees(class_units, eval_reports, source_degree, vkeys)
    return S.claim_scores(initial, rules, vkeys)


def compare_pass(class_units, eval_reports, arm_supports: dict, production_scores: dict, rules, vocab, mine=None) -> list:
    """Disagreements between the production scores {arm: {claim: score}} of one pass and the independent ones (exact float
    equality), and failures of test (1): every arm has the same claim set and every score is > 0. `mine`: the independent scores
    {arm: {fact key: score}} if the caller has them already."""
    problems = []
    if mine is None:
        mine = {arm: arm_scores(class_units, eval_reports, sup, rules, vocab) for arm, sup in arm_supports.items()}
    if set(mine) != set(production_scores):
        return [f"the arms differ: {sorted(mine)} against {sorted(production_scores)}"]
    universes = {arm: frozenset(sc) for arm, sc in mine.items()}
    first = next(iter(universes.values()))
    for arm, u in universes.items():
        if u != first:
            problems.append(f"test (1): the universe of arm {arm} differs from the others")
    for arm, sc in mine.items():
        if any(not v > 0.0 for v in sc.values()):
            problems.append(f"test (1): arm {arm} has a claim that does not score above 0")
        theirs = {key_of_claim(c): v for c, v in production_scores[arm].items()}
        if set(theirs) != set(sc):
            problems.append(f"arm {arm}: the claim set differs from the production universe")
        elif any(theirs[k] != sc[k] for k in sc):
            problems.append(f"arm {arm}: {sum(1 for k in sc if theirs[k] != sc[k])} score(s) differ")
    return problems
