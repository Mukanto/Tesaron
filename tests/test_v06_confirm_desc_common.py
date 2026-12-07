"""Fixtures shared by the phase-2 tests of the descriptive analyses (H3, H2, F6): the hand-built fold of
`audit.v06.confirm.h3_fixture` as a four-fold world record, with hand-written groups and labels. Synthetic only: no world, no truth
function, no real label."""

from __future__ import annotations

from fractions import Fraction

from audit.v06.confirm import h3_fixture as FX
from audit.v06.confirm.arms import FoldArms
from audit.v06.confirm.pipeline import FoldRecord, WorldRecord
from audit.v06.outer import WorldInputs
from audit.v06.universe import evaluate_pass

COMMON_DEGREE = 0.6


def fixture_t2():
    """A hand-written T-2 result of a world (a defined world that HOLDS: three bands of 20 statements, 60 statements, 20 wrong)."""
    from audit.v06.confirm.t2 import WorldT2

    return WorldT2("HOLDS", (20, 20, 20), (Fraction(1, 2), Fraction(2, 5), Fraction(1, 4)), 60, 20, Fraction(1, 3),
                   s_outcomes=("HOLDS",) * 12 + ("FAILS",) * 6 + ("UNDEFINED",) * 2,
                   fold_outcomes=("HOLDS", "HOLDS", "FAILS", "UNDEFINED"))  # the equal arm of the fixture: every source at one degree


def hand_groups(fx) -> dict:
    """The groups of the fixture's claims written by hand: c0(e_i) POS are OC, the eight r0 claims OR, the eight derived r1 claims D."""
    out = {}
    scores = evaluate_pass(fx.class_units, fx.eval_reports, {"L": fx.degrees}, fx.rules, fx.vocab)["L"]
    for claim in scores:
        pred = claim[1].pred
        out[claim] = {"c0": "OC", "r0": "OR", "r1": "D"}[pred]
    return out


def fixture_fold(fx, fold: int = 0, extra_arms: bool = False) -> FoldRecord:
    arms = {"L": fx.degrees, "E": {s: COMMON_DEGREE for s in fx.sources}}
    if extra_arms:  # the in-sample and the true-reliability arms: stand-ins at the learned degrees (L's scores)
        arms = {**arms, "IN": fx.degrees, "TRUE": fx.degrees}
    scores = evaluate_pass(fx.class_units, fx.eval_reports, arms, fx.rules, fx.vocab)
    groups = hand_groups(fx)
    fold_arms = FoldArms(arms, {}, {}, COMMON_DEGREE, tuple(fx.degrees[s] for s in fx.sources))
    return FoldRecord(fold, fx.train_reports, fx.eval_reports, fold_arms, scores, tuple(sorted(groups)), groups)


def fixture_record(fx=None, extra_arms: bool = False) -> WorldRecord:
    fx = fx or FX.build()
    inputs = WorldInputs(reports=(), class_units=fx.class_units, rules=fx.rules, vocab=fx.vocab, sources=fx.sources)
    return WorldRecord(inputs, 0, {}, tuple(fixture_fold(fx, f, extra_arms) for f in range(4)))


def fixture_labels(fx=None) -> tuple:
    """The four folds' hand-written labels {claim: bool}."""
    fx = fx or FX.build()
    groups = hand_groups(fx)
    return tuple({c: fx.label(c) for c in groups} for _ in range(4))


class TestHelperModule:  # keeps unittest discovery from treating the helpers as an empty test module
    pass
