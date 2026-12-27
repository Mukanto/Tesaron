"""One pair: degrees from A, scores and labels of B, and the pair values (design sections 1, 2, 4, 7 and 8).

`evaluate` is the call of the study, of the hand-made example and of the gate worlds; it seals what it returns unless the
pair is hand-made or one of the open gate worlds, and of an N5 pair it returns K alone. `evaluate_given` and
`evaluate_given_many` take degrees that were not learned and return their values openly. All values are exact (`Fraction`); score and degree comparisons are binary64 comparisons.

The order in `_values` is that of design section 1: everything is learned from A before any scoring data is read.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from typing import NamedTuple

from worldgen import verify

from audit.v06.auc import tie_aware_auc  # noqa: E402  (path set up by the adapter)
from tesaron.enums import Channel  # noqa: E402

from evaluation import arms, as_adapted, forms, ranking, scoring, seal, truth
from evaluation.arms import WaysDiffer
from evaluation.degrees import LEARNED_ARMS

__all__ = ["G_ARMS", "M_ARMS", "PARTS", "SPLIT_ARMS", "Given", "HandPair", "HandWorld", "OnlyK", "Result", "StudyPair",
           "UnusableFit", "WaysDiffer", "evaluate", "evaluate_given", "evaluate_given_many", "hand_pair", "study_pair"]

SYSTEM, REFERENCE, BASELINE = "rules", "r", "no_rules"  # L, r and 0 of the design
G_ARMS = ("rules", "no_rules", "no_class", "count", "r")
M_ARMS = ("rules", "equal", "no_rules", "no_class", "count", "r")
SPLIT_ARMS = ("rules", "equal", "r")  # the arms whose AUCs are split into parts
DELTA_ARMS = (SYSTEM, REFERENCE)
PARTS = ("OC", "OR", "D", "OR_POS", "OR_NEG", "OR_SINGLE", "D_WEAK", "D_REST", "ALL")
OPEN_GATE_MODES = frozenset({"N1", "N5", "P1"})
ONLY_K_MODE = "N5"
HAND_MODE = "HAND"
GIVEN_ORIGINS = ("reliability", "structure", "synthetic")


class UnusableFit(RuntimeError):
    """The class fit of A or of B is not usable: the run stops (design section 4, rule 1). It holds no value."""


def _adapted(system_input, name: str):
    adapted = as_adapted(system_input)
    if not adapted.fit.usable:
        raise UnusableFit(f"the class fit of {name} is not usable")
    return adapted


# ------------------------------------------------------------------------------------------------ kinds of pairs
class _Truth(NamedTuple):
    true_atoms: tuple
    reliabilities: tuple  # thousandths, indexed by source


class _Mode(NamedTuple):
    mode: str


class HandWorld(NamedTuple):
    system_input: object
    scoring_data: _Truth
    audit_data: _Mode


class HandPair(NamedTuple):
    A: HandWorld
    B: HandWorld
    reliabilities: tuple


class StudyPair(NamedTuple):
    """A pair together with the namespace it was generated in."""

    A: object
    B: object
    reliabilities: tuple
    namespace: str


def hand_pair(system_input_A, system_input_B, *, true_atoms_B, reliabilities, true_atoms_A=()) -> HandPair:
    """A hand-made pair: two system inputs, the true atoms (`serialize.AtomId`) and the reliabilities in thousandths,
    indexed by source. Only B's true atoms enter a value."""
    vector = tuple(reliabilities)
    A, B = (HandWorld(system_input, _Truth(tuple(true), vector), _Mode(HAND_MODE))
            for system_input, true in ((system_input_A, true_atoms_A), (system_input_B, true_atoms_B)))
    return HandPair(A, B, vector)


def study_pair(pair, seed: int, locked_configuration) -> StudyPair:
    """The pair of `GenerateNormalPairV2(seed, locked_configuration)`, admitted by replaying its streams."""
    verify.verify_normal_pair(pair, seed, locked_configuration)
    return StudyPair(pair.A, pair.B, pair.reliabilities, seal.NAMESPACE)


def _is_open(pair) -> bool:
    """Hand-made input and the gate worlds N1, N5 and P1. Everything else is sealed."""
    modes = {pair.A.audit_data.mode, pair.B.audit_data.mode}
    if len(modes) != 1:
        raise ValueError("A and B do not have the same mode")
    mode = modes.pop()
    if mode == HAND_MODE:
        return type(pair) is HandPair
    return mode in OPEN_GATE_MODES


def _is_only_k(pair) -> bool:
    """N5: with differing reliabilities the degrees learned without rules, and their G, are distributed as on normal
    worlds, so nothing but K leaves the evaluation."""
    return pair.A.audit_data.mode == ONLY_K_MODE


# ------------------------------------------------------------------------------------------------ results
@dataclass(frozen=True, repr=False)
class Result:
    """An ineligible pair has `eligible`, `counts` and nothing else. With full=False an eligible one has, besides, `G` of
    "rules", "no_rules" and "r", `delta`, C2, C4 and K."""

    eligible: bool
    counts: dict  # {part: (correct statements, wrong statements)}
    degrees: dict | None = None  # {arm: arms.Degrees}
    accuracies: dict | None = None  # {source: Fraction}, of B
    labels: dict | None = None  # {statement key: bool}
    scores: dict | None = None  # {arm of SPLIT_ARMS: {statement key: float}}
    auc: dict | None = None  # {arm of SPLIT_ARMS: {part: Fraction or None}}
    G: dict | None = None  # {arm of G_ARMS: Fraction}
    M: dict | None = None  # {arm of M_ARMS: Fraction}
    delta: dict | None = None  # {"rules" and "r": the mapping of ranking.delta}
    C2: Fraction | None = None
    C4: Fraction | None = None
    K: Fraction | None = None

    def __repr__(self):
        return f"Result(eligible={self.eligible})"


@dataclass(frozen=True, repr=False, slots=True)
class OnlyK:
    """The whole result of an N5 pair; K is None if the pair is ineligible."""

    eligible: bool
    counts: dict
    K: Fraction | None = None

    def __repr__(self):
        return f"OnlyK(eligible={self.eligible})"


@dataclass(frozen=True, repr=False)
class Given:
    """The values of a degree vector that was not learned; C2 and C4 have it in the place of the learned degrees."""

    eligible: bool
    counts: dict
    G: Fraction | None = None
    M: Fraction | None = None
    delta: dict | None = None  # the mapping of ranking.delta; delta["Delta"] is Delta
    C2: Fraction | None = None
    C4: Fraction | None = None

    def __repr__(self):
        return f"Given(eligible={self.eligible})"


def _c_value(value: Fraction, reference: Fraction) -> Fraction:
    """C2 and C4: the value minus half of the reference's value."""
    return value - reference / 2


def _k_value(with_rules: Fraction, without_rules: Fraction) -> Fraction:
    return with_rules - without_rules


# ------------------------------------------------------------------------------------------------ B's side
class _Ground(NamedTuple):
    adapted: object  # B
    closed: forms.Forms
    class_scores: dict  # the OC statements, the same for every degree vector
    labels: dict
    parts: dict  # {part: statement keys}
    counts: dict
    means: dict  # filled by `_delta`: the table's means of this B, once computed


def _parts(adapted, closed, labels: dict) -> dict:
    reporters = Counter((r.polarity, r.atom) for r in adapted.reports)

    def weak_scored(key):
        return all(any(forms.is_weak(v) for v in values) for _, values in closed.statements[key])

    keys = list(labels)
    of = {component: [k for k in keys if k[0] == component] for component in scoring.COMPONENTS}
    return {**of,
            "OR_POS": [k for k in of["OR"] if k[1] is Channel.POS],
            "OR_NEG": [k for k in of["OR"] if k[1] is Channel.NEG],
            "OR_SINGLE": [k for k in of["OR"] if reporters[(k[1], k[2])] == 1],
            "D_WEAK": [k for k in of["D"] if weak_scored(k)],
            "D_REST": [k for k in of["D"] if not weak_scored(k)],
            "ALL": keys}


def _ground(world, adapted) -> _Ground:
    closed = forms.build(adapted)
    labels = truth.labels(world, adapted=adapted, closed=closed)
    parts = _parts(adapted, closed, labels)
    counts = {part: (sum(labels[k] for k in keys), sum(not labels[k] for k in keys)) for part, keys in parts.items()}
    class_scores = {("OC", *claim): value for claim, value in forms.class_memberships(adapted).items()}
    return _Ground(adapted, closed, class_scores, labels, parts, counts, {})


def _scores(ground: _Ground, vector: dict, both: bool) -> dict:
    """{statement key: score} of OC, OR and D: the closed forms, and with `both` the frozen scorer against them."""
    fast = {**ground.class_scores, **forms.evaluate(ground.closed, vector)}
    if both and scoring.general(ground.adapted, vector) != fast:
        raise WaysDiffer("the scores")
    return fast


def _auc(ground: _Ground, scores: dict, part: str, both: bool):
    sides = tuple([scores[k] for k in ground.parts[part] if ground.labels[k] is label] for label in (True, False))
    value = ranking.auc(*sides)
    if both and tie_aware_auc(*sides) != value:
        raise WaysDiffer(f"the AUC of {part}")
    return value


def _aucs(ground: _Ground, scores: dict, both: bool) -> tuple:
    """(AUC_OR, AUC_D); M is their mean."""
    return _auc(ground, scores, "OR", both), _auc(ground, scores, "D", both)


def _constant_mean(value: Fraction) -> Fraction:
    """The mean of an AUC over assignments that are all the same vector is that AUC."""
    return value


def _table_applies(ground: _Ground, vector: dict) -> bool:
    """The conditions of the table that depend on the vector (the shapes of the statements do not): pairwise different
    values, every one above every weak and below every strong class score."""
    values = vector.values()
    return (len(set(values)) == len(vector) == ranking.TABLE_SOURCES
            and all(v < min(values) if forms.is_weak(v) else v > max(values) for v in ground.closed.class_values))


def _mapping(aucs: tuple, means: tuple, method: str) -> dict:
    """The mapping of `ranking.delta` from the two AUCs and their two means."""
    m, mean_m = (aucs[0] + aucs[1]) / 2, (means[0] + means[1]) / 2
    return {"auc_or": aucs[0], "auc_d": aucs[1], "M": m, "mean_or": means[0], "mean_d": means[1], "mean_m": mean_m,
            "delta_or": aucs[0] - means[0], "delta_d": aucs[1] - means[1], "Delta": m - mean_m, "method": method}


def _delta(ground: _Ground, vector: dict, aucs: tuple, both: bool, direct_mean: bool) -> dict:
    """Delta and its parts. A vector of one value needs no mean. Where the table applies its means are the same for
    every vector, so they are read once per B. Else the assignments are enumerated, which is then the only way. With
    `both` and `direct_mean` the enumeration is compared with either short way."""
    if len(set(vector.values())) == 1:
        out = _mapping(aucs, (_constant_mean(aucs[0]), _constant_mean(aucs[1])), "constant")
    elif ground.means and _table_applies(ground, vector):
        out = _mapping(aucs, ground.means["table"], "table")
    else:
        try:
            out = ranking.delta(ground.closed, ground.labels, vector, "table")
            ground.means["table"] = out["mean_or"], out["mean_d"]
        except ranking.TableNotApplicable:
            return ranking.delta(ground.closed, ground.labels, vector, "direct")
    if both and direct_mean:
        other = ranking.delta(ground.closed, ground.labels, vector, "direct")
        if {**out, "method": None} != {**other, "method": None}:
            raise WaysDiffer("the permutation mean")
    return out


# ------------------------------------------------------------------------------------------------ the learned side
def _learning_input(pair):
    """What the estimators receive."""
    return pair.A.system_input


def _accuracy_world(pair):
    """The world whose accuracies G compares the degrees with."""
    return pair.B


def _refused(pair, counts: dict) -> Result:
    """An ineligible pair: no value, and no other pair in its place."""
    return Result(False, counts)


def _values(pair, ways: str, direct_mean: bool, full: bool = True, general_no_class: bool = True) -> Result:
    both = ways == "both"
    first = _adapted(_learning_input(pair), "A")
    second = _adapted(pair.B.system_input, "B")
    learned = LEARNED_ARMS if full else ("rules", "no_rules")
    vectors = {arm: arms.learn(first, arm, "fast" if arm == "no_class" and not general_no_class else ways)
               for arm in learned}
    if full:
        vectors["count"] = arms.learn(first, "count", ways)
        vectors["equal"] = arms.equal(vectors["rules"])

    vectors[REFERENCE] = arms.of_reliability(truth.reliabilities(pair))
    ground = _ground(pair.B, second)
    if not truth.eligible(ground.labels):
        return _refused(pair, ground.counts)
    accuracies = truth.accuracies(_accuracy_world(pair))

    g_arms = G_ARMS if full else ("rules", "no_rules", REFERENCE)
    numbers = {arm: vectors[arm].numbers() for arm in (M_ARMS if full else g_arms)}
    G = {arm: ranking.G(numbers[arm], accuracies) for arm in g_arms}
    scores = {arm: _scores(ground, numbers[arm], both) for arm in (M_ARMS if full else DELTA_ARMS)}
    aucs = {arm: _aucs(ground, scores[arm], both) for arm in scores}
    delta = {arm: _delta(ground, numbers[arm], aucs[arm], both, direct_mean) for arm in DELTA_ARMS}
    values = {"G": G, "delta": delta,
              "C2": _c_value(G[SYSTEM], G[REFERENCE]),
              "C4": _c_value(delta[SYSTEM]["Delta"], delta[REFERENCE]["Delta"]),
              "K": _k_value(G[SYSTEM], G[BASELINE])}
    if not full:
        return Result(True, ground.counts, **values)

    auc = {arm: {part: _auc(ground, scores[arm], part, both) for part in PARTS} for arm in SPLIT_ARMS}
    M = {arm: (aucs[arm][0] + aucs[arm][1]) / 2 for arm in M_ARMS}
    return Result(True, ground.counts, degrees=vectors, accuracies=accuracies, labels=ground.labels,
                  scores={arm: scores[arm] for arm in SPLIT_ARMS}, auc=auc, M=M, **values)


def _only_k(pair, ways: str) -> OnlyK:
    """K and nothing else is computed: no Delta, no other arm."""
    first = _adapted(_learning_input(pair), "A")
    second = _adapted(pair.B.system_input, "B")
    with_rules, without_rules = (arms.learn(first, arm, ways) for arm in ("rules", "no_rules"))
    truth.reliabilities(pair)  # the vectors of A, of B and of the pair are the same by name
    ground = _ground(pair.B, second)
    if not truth.eligible(ground.labels):
        return OnlyK(False, ground.counts)
    accuracies = truth.accuracies(_accuracy_world(pair))
    return OnlyK(True, ground.counts, _k_value(ranking.G(with_rules.numbers(), accuracies),
                                               ranking.G(without_rules.numbers(), accuracies)))


# ------------------------------------------------------------------------------------------------ public
def _check_ways(ways: str) -> None:
    if ways not in arms.WAYS:
        raise ValueError(f"unknown ways {ways!r}")


def evaluate(pair, *, ways: str, direct_mean: bool, full: bool = True, general_no_class: bool = True):
    """The pair values: a `Result` for hand-made input and the gate worlds N1 and P1, an `OnlyK` for N5, else a
    `seal.Sealed` holding the `Result`.

    ways="both": every degree, score of OR and D and AUC that is computed, two ways and, with `direct_mean`, the
    permutation mean by the short way and by enumeration; a difference raises `WaysDiffer`. ways="fast": the fast ways
    only, `direct_mean` has no effect. full=False: only L and 0 are learned and only G(L), G(0), G(r), Delta(L),
    Delta(r), C2, C4, K, eligibility and counts are computed. general_no_class=False: the degrees of "no_class" come
    from the local calculation alone. An error on a sealed or N5 pair is passed on without its message and traceback."""
    _check_ways(ways)
    only_k = _is_only_k(pair)
    open_pair = _is_open(pair)
    if open_pair and not only_k:
        return _values(pair, ways, direct_mean, full, general_no_class)
    failure = None
    try:
        result = _only_k(pair, ways) if only_k else _values(pair, ways, direct_mean, full, general_no_class)
    except (WaysDiffer, UnusableFit) as error:  # the two stop reasons of the run; their messages hold no value
        failure = type(error)(str(error))
    except Exception as error:
        failure = seal.SealedFailure(f"the evaluation failed ({type(error).__name__}); its message is withheld")
    if failure is not None:  # raised outside the handler: no context, no frames with values
        raise failure
    if only_k:
        return result
    return seal._seal(result, result.eligible, pair.namespace if type(pair) is StudyPair else None)


def _check_given(degrees) -> None:
    if not isinstance(degrees, arms.Degrees):
        raise TypeError("degrees with an origin are required (arms.Degrees)")
    if degrees.origin not in GIVEN_ORIGINS:
        raise ValueError(f"degrees of the origin {degrees.origin!r} are not evaluated openly")


def evaluate_given_many(pair, vectors: dict, *, ways: str = "fast", direct_mean: bool = False) -> dict:
    """{name: Given} of {name: degrees} on B: G, M and Delta of each, openly, and C2 and C4 with it in the place of the
    learned degrees. B's side and the reference's G and Delta are computed once. Learned degrees and degrees derived from
    them ("equal") are refused, and then nothing is computed."""
    _check_ways(ways)
    for degrees in vectors.values():
        _check_given(degrees)
    both = ways == "both"
    reference = arms.of_reliability(truth.reliabilities(pair)).numbers()
    ground = _ground(pair.B, _adapted(pair.B.system_input, "B"))
    if not truth.eligible(ground.labels):
        return {name: Given(False, ground.counts) for name in vectors}
    accuracies = truth.accuracies(_accuracy_world(pair))
    g_reference = ranking.G(reference, accuracies)

    def values(vector):
        G = ranking.G(vector, accuracies)
        aucs = _aucs(ground, _scores(ground, vector, both), both)
        return G, _delta(ground, vector, aucs, both, direct_mean)

    of_reference = values(reference)[1]["Delta"]

    def given(degrees):
        G, delta = values(degrees.numbers())
        return Given(True, ground.counts, G, delta["M"], delta,
                     C2=_c_value(G, g_reference), C4=_c_value(delta["Delta"], of_reference))

    return {name: given(degrees) for name, degrees in vectors.items()}


def evaluate_given(pair, degrees: arms.Degrees, *, ways: str = "fast", direct_mean: bool = False) -> Given:
    """`evaluate_given_many` with one vector."""
    return evaluate_given_many(pair, {"": degrees}, ways=ways, direct_mean=direct_mean)[""]
