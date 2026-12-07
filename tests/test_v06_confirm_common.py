"""Hand-built folds shared by the v0.6 confirmatory-runner tests. Synthetic scores, groups and labels only: nothing here touches a
world, a truth function or the sealed label interface."""

from __future__ import annotations

from contextlib import contextmanager
from fractions import Fraction
from types import SimpleNamespace
from unittest import mock

from tesaron.atoms import Atom
from tesaron.enums import Channel

# (scores of the correct claims, scores of the wrong claims) giving the tie-free AUC named by the key, by hand:
# 2 correct x 2 wrong = 4 pairs; AUC = (2 wins + ties) / 8 = wins / 4
AUC_SETS = {
    Fraction(1): ([0.9, 0.8], [0.2, 0.1]),  # 4 wins
    Fraction(3, 4): ([0.9, 0.3], [0.5, 0.2]),  # 0.9 beats both, 0.3 beats 0.2: 3 wins
    Fraction(1, 2): ([0.9, 0.1], [0.5, 0.4]),  # 0.9 beats both: 2 wins
    Fraction(1, 4): ([0.6, 0.1], [0.9, 0.5]),  # 0.6 beats 0.5: 1 win
    Fraction(0): ([0.1, 0.2], [0.8, 0.9]),  # no win
}


def string_key(group: str, k: int) -> str:
    return f"{group}{k}"


def claim_key(group: str, k: int, fold_tag: str = "f"):
    """A production-style claim (Channel, Atom); groups use disjoint predicates so the keys are distinct."""
    pred = {"OC": "c0", "OR": "r0", "D": "r1"}[group]
    return (Channel.POS, Atom(pred, (f"e_{fold_tag}", f"x{k}")))


def build_fold(aucs, key=string_key) -> tuple:
    """(scores, groups, labels) of one evaluation fold whose OC, OR and D tie-free AUCs are the three Fractions in `aucs`."""
    scores, groups, labels = {}, {}, {}
    for g, auc in zip(("OC", "OR", "D"), aucs):
        correct, wrong = AUC_SETS[Fraction(auc)]
        k = 0
        for s in correct:
            c = key(g, k)
            scores[c], groups[c], labels[c] = s, g, True
            k += 1
        for s in wrong:
            c = key(g, k)
            scores[c], groups[c], labels[c] = s, g, False
            k += 1
    return scores, groups, labels


def build_world(fold_aucs, key=string_key) -> list:
    """Four folds from four AUC triples."""
    assert len(fold_aucs) == 4
    return [build_fold(a, key) for a in fold_aucs]


def make_attempts(world_aucs, n_required=None, max_attempts=64, failure=None, pad="generation_failed"):
    """An AttemptsResult whose selected worlds are hand-built: `world_aucs` is one list of four AUC triples per eligible world.
    If fewer than `n_required` worlds are given the attempts are padded to `max_attempts` with `pad` attempts that hold no world."""
    from audit.v06.confirm.attempts import AttemptRecord, AttemptsResult

    attempts, selected = [], []
    for i, aucs in enumerate(world_aucs):
        folds = build_world(aucs, key=claim_key)
        records = tuple(SimpleNamespace(scores={"L": f[0]}, groups=f[1], universe=tuple(f[0])) for f in folds)
        attempts.append(AttemptRecord(i, "eligible", record=SimpleNamespace(folds=records), labels=tuple(f[2] for f in folds)))
        selected.append(i)
    n_required = n_required or len(world_aucs)
    while len(attempts) < max_attempts and len(selected) < n_required:
        attempts.append(AttemptRecord(len(attempts), pad))
    invalid = () if failure is None else (failure.as_pair(),)
    return AttemptsResult(tuple(attempts), tuple(selected), invalid, n_required, max_attempts, (), failure)


@contextmanager
def hand_built_records():
    """For tests that run the runner or the analysis on hand-built records (not world records): the analysis is called with
    `descriptive=False` and the report is built without blocks 6 and 7. A run never does this (the runner passes neither)."""
    from audit.v06.confirm import primary as PRIMARY
    from audit.v06.confirm import report as REPORT

    real_analyze, real_lines = PRIMARY.analyze, REPORT.lines
    with mock.patch.object(PRIMARY, "analyze", lambda *a, **k: real_analyze(*a, descriptive=False, **k)),             mock.patch.object(REPORT, "lines", lambda outcome, data, **k: real_lines(outcome, data, h3_lines=(), h2_lines=(), further_lines_=(), **k)):
        yield


class TestHelperModule:  # keeps unittest discovery from treating the helpers as an empty test module
    pass
