"""Pure functions on scores, labels and mappings: AUC, M, the permutation mean, Delta and G (design section 2).

Labels are {statement key: bool} and come from the caller, as do the accuracies of `G`. Counts and results are exact
(`Fraction`); score and degree comparisons are binary64 comparisons; nothing is rounded.

The permutation mean is taken over all n! assignments of the degree vector's own n values to the source names, the
identity included. "table" reads it from an integer table over ordered pairs of the 233 shapes and refuses outside its
conditions; "direct" enumerates the assignments.
"""

from __future__ import annotations

import itertools
from bisect import bisect_left, bisect_right
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from math import factorial

import numpy as np

from evaluation import check_degrees, forms as forms_module

__all__ = ["COMPONENTS", "G", "M", "TableNotApplicable", "auc", "delta", "permutation_mean", "permutation_mean_direct",
           "permutation_mean_table", "split", "table_failures"]

COMPONENTS = ("OR", "D")  # the components of M
TABLE_SOURCES = 8


class TableNotApplicable(ValueError):
    """A condition of the table does not hold."""


# ------------------------------------------------------------------------------------------------ AUC
def pair_counts(correct, wrong) -> tuple:
    """(wins, ties) over all pairs (correct score, wrong score)."""
    ordered = sorted(wrong)
    wins = ties = 0
    for score in correct:
        below = bisect_left(ordered, score)
        wins += below
        ties += bisect_right(ordered, score) - below
    return wins, ties


def combine(wins: int, ties: int, n_correct: int, n_wrong: int) -> Fraction:
    """A tie counts one half."""
    return Fraction(2 * wins + ties, 2 * n_correct * n_wrong)


def auc(correct, wrong) -> Fraction | None:
    """None if a side is empty."""
    if not correct or not wrong:
        return None
    return combine(*pair_counts(correct, wrong), len(correct), len(wrong))


def split(scores: dict, labels: dict) -> dict:
    """{component: (correct, wrong)} of OR and D, each side a list of (key, score). OC is left out."""
    out = {component: ([], []) for component in COMPONENTS}
    for key, score in scores.items():
        if key[0] not in out:
            continue
        label = labels.get(key)
        if not isinstance(label, bool):
            raise ValueError(f"no boolean label for the statement {key!r}")
        out[key[0]][0 if label else 1].append((key, score))
    return out


def _aucs(scores: dict, labels: dict) -> dict:
    return {component: auc([s for _, s in correct], [s for _, s in wrong])
            for component, (correct, wrong) in split(scores, labels).items()}


def M(scores: dict, labels: dict) -> Fraction | None:
    """(AUC_OR + AUC_D) / 2; None if one of them is undefined."""
    values = _aucs(scores, labels)
    if None in values.values():
        return None
    return (values["OR"] + values["D"]) / 2


# ------------------------------------------------------------------------------------------------ G
def _number_of_pairs(n: int) -> int:
    return n * (n - 1) // 2


def _paired(degrees: dict, accuracies: dict) -> list:
    """[(degree, accuracy)] matched by source name."""
    if set(degrees) != set(accuracies):
        raise ValueError("degrees and accuracies must name the same sources")
    return [(degrees[s], accuracies[s]) for s in sorted(degrees)]


def G(degrees: dict, accuracies: dict) -> Fraction:
    """Mean over the source pairs of sign(d_i - d_j) (a_i - a_j). `accuracies` are exact (int or Fraction)."""
    if any(not isinstance(a, (int, Fraction)) for a in accuracies.values()):
        raise TypeError("accuracies must be exact (int or Fraction)")
    total = Fraction(0)
    for (d_i, a_i), (d_j, a_j) in itertools.combinations(_paired(degrees, accuracies), 2):
        total += ((d_i > d_j) - (d_i < d_j)) * (a_i - a_j)
    return total / _number_of_pairs(len(degrees))


# ------------------------------------------------------------------------------------------------ permutation mean
def assignments(n: int) -> np.ndarray:
    """All n! assignments as an (n!, n) array: row k gives source i the value number row[i]."""
    return np.array(list(itertools.permutations(range(n))), dtype=np.int8)


@lru_cache(maxsize=None)
def _table() -> tuple:
    """({shape: index}, T): T[f, g] = sum over all 8! rank assignments of 2 [f > g] + [f = g], exact integers.

    The weak shape lies below every degree; T[weak, weak] is 0, those pairs are counted from the actual values."""
    shapes = forms_module.shape_list(TABLE_SOURCES)
    ranks = assignments(TABLE_SOURCES)
    values = np.full((len(ranks), len(shapes)), -1, dtype=np.int8)  # -1 stays in the weak column
    for column, (kind, *who) in enumerate(shapes):
        if kind == "one":
            values[:, column] = ranks[:, who[0]]
        elif kind == "max":
            values[:, column] = np.maximum(ranks[:, who[0]], ranks[:, who[1]])
        elif kind == "min":
            values[:, column] = np.minimum(ranks[:, who[0]], ranks[:, who[1]])
        elif kind == "maxmin":
            values[:, column] = np.maximum(ranks[:, who[0]], np.minimum(ranks[:, who[1]], ranks[:, who[2]]))
    table = np.zeros((len(shapes), len(shapes)), dtype=np.int64)
    for f in range(len(shapes)):
        first = values[:, f:f + 1]
        table[f] = 2 * np.count_nonzero(first > values, axis=0) + np.count_nonzero(first == values, axis=0)
    index = {s: i for i, s in enumerate(shapes)}
    table[index["weak",], index["weak",]] = 0
    return index, table


def _shapes(forms, degrees: dict) -> dict:
    """{proofs: shape or None} of the distinct forms, sources by position in sorted name order."""
    position = {s: i for i, s in enumerate(sorted(degrees))}
    return {proofs: forms_module.shape(proofs, position) for proofs in set(forms.statements.values())}


def table_failures(forms, degrees: dict) -> list:
    """The conditions of the table that do not hold, in words (empty: the table applies)."""
    check_degrees(forms.sources, degrees)
    if len(degrees) != TABLE_SOURCES:
        return ["the table is built for eight sources"]
    out = []
    values = list(degrees.values())
    if len(set(values)) != len(values):
        out.append("two degrees are equal")
    weak = [v for v in forms.class_values if forms_module.is_weak(v)]
    strong = [v for v in forms.class_values if not forms_module.is_weak(v)]
    if weak and not min(values) > max(weak):
        out.append("a degree does not lie above every weak class score")
    if strong and not max(values) < min(strong):
        out.append("a degree does not lie below every strong class score")
    if None in _shapes(forms, degrees).values():
        out.append("a statement has none of the 233 shapes")
    return out


def _labelled_proofs(forms, labels: dict) -> dict:
    """{component: (correct, wrong)}, each side a list of (key, proofs)."""
    return split(forms.statements, labels)


def permutation_mean_table(forms, labels: dict, degrees: dict) -> dict | None:
    """{"OR": mean AUC_OR, "D": mean AUC_D, "M": their mean} from the table; None if an AUC is undefined."""
    failures = table_failures(forms, degrees)
    if failures:
        raise TableNotApplicable("; ".join(failures))
    index, table = _table()
    shapes = _shapes(forms, degrees)
    weak_index = index["weak",]
    orders = factorial(TABLE_SOURCES)
    out = {}
    for component, sides in _labelled_proofs(forms, labels).items():
        if not all(sides):
            return None
        counts, weak = [], []
        for side in sides:
            count = np.zeros(len(index), dtype=np.int64)
            values = []
            for _, proofs in side:
                number = index[shapes[proofs]]
                count[number] += 1
                if number == weak_index:
                    values.append(forms_module.weak_value(proofs))
            counts.append(count)
            weak.append(values)
        wins, ties = pair_counts(*weak)  # the same in every assignment
        total = int(counts[0] @ table @ counts[1]) + orders * (2 * wins + ties)
        out[component] = Fraction(total, 2 * orders * len(sides[0]) * len(sides[1]))
    out["M"] = (out["OR"] + out["D"]) / 2
    return out


def permutation_mean_direct(forms, labels: dict, degrees: dict) -> dict | None:
    """The same means by enumerating all n! assignments. Values are replaced by their order codes, ties kept."""
    check_degrees(forms.sources, degrees)
    names = sorted(degrees)
    memberships = {v for proofs in forms.statements.values() for _, values in proofs for v in values}
    levels = sorted(memberships | set(degrees.values()))
    code = {v: i for i, v in enumerate(levels)}
    orders = assignments(len(names))
    codes = np.array([code[degrees[s]] for s in names], dtype=np.int16)[orders]  # (n!, n)
    position = {s: i for i, s in enumerate(names)}
    columns: dict = {}

    def column(proofs):
        if proofs not in columns:
            out = None
            for sources, values in proofs:
                parts = [codes[:, position[s]] for s in sources]
                parts += [np.full(len(orders), code[v], dtype=np.int16) for v in values]
                value = np.minimum.reduce(parts)
                out = value if out is None else np.maximum(out, value)
            columns[proofs] = out
        return columns[proofs]

    rows = np.arange(len(orders))
    out = {}
    for component, sides in _labelled_proofs(forms, labels).items():
        if not all(sides):
            return None
        histograms = []
        for side in sides:
            histogram = np.zeros((len(orders), len(levels)), dtype=np.int64)
            for proofs, count in Counter(proofs for _, proofs in side).items():
                histogram[rows, column(proofs)] += count  # one cell per row: no index is repeated
            histograms.append(histogram)
        correct, wrong = histograms
        below = np.cumsum(wrong, axis=1) - wrong
        total = int((correct * (2 * below + wrong)).sum())
        out[component] = Fraction(total, 2 * len(orders) * len(sides[0]) * len(sides[1]))
    out["M"] = (out["OR"] + out["D"]) / 2
    return out


def permutation_mean(forms, labels: dict, degrees: dict, method: str = "auto") -> dict | None:
    """{"OR", "D", "M", "method"}; "auto" uses the table where it applies and enumerates otherwise."""
    if method == "auto":
        method = "direct" if table_failures(forms, degrees) else "table"
    if method not in ("table", "direct"):
        raise ValueError(f"unknown method {method!r}")
    out = (permutation_mean_table if method == "table" else permutation_mean_direct)(forms, labels, degrees)
    return None if out is None else {**out, "method": method}


# ------------------------------------------------------------------------------------------------ Delta
def _difference(value: Fraction, mean: Fraction) -> Fraction:
    return value - mean


def delta(forms, labels: dict, degrees: dict, method: str = "auto") -> dict | None:
    """Delta = M - its permutation mean, and the parts; None if an AUC is undefined.

    "delta_or" and "delta_d" are AUC minus its own mean per component, so Delta = (delta_or + delta_d) / 2."""
    values = _aucs(forms_module.evaluate(forms, degrees), labels)
    if None in values.values():
        return None
    mean = permutation_mean(forms, labels, degrees, method)
    m = (values["OR"] + values["D"]) / 2
    return {"auc_or": values["OR"], "auc_d": values["D"], "M": m,
            "mean_or": mean["OR"], "mean_d": mean["D"], "mean_m": mean["M"],
            "delta_or": _difference(values["OR"], mean["OR"]), "delta_d": _difference(values["D"], mean["D"]),
            "Delta": _difference(m, mean["M"]), "method": mean["method"]}
