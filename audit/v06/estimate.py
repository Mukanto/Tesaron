"""Source degrees of the v0.6 arms (PLAN section 4, D3).

`learn_support`: the frozen S-12 estimator on the training fold's reports and the shared class units.
`s12_closure`: the closure the estimator works on (training-fold report facts plus the class facts with mu+ >= alpha_e);
the safety-wall mask of the cross-fold analysis is built from it.
`equal_c`: the common degree of the equal arm, the median of the learned degrees.
`shuffled`: the learned degrees permuted among the sources.
"""

from __future__ import annotations

import statistics
from fractions import Fraction

import numpy as np

from audit.v04.diagnosis import KIND_CLS, closure_of, kind_of
from audit.v05.estimator import ALPHA_E, estimate_support
from tesaron.enums import Channel, EpistemicStatus

__all__ = ["c_median", "equal_c", "learn_support", "median_fraction", "s12_closure", "s12_facts", "shuffled"]


def learn_support(train_reports, shared_class_units: dict, rules, vocab, sources) -> tuple:
    """(support {source: float}, record): S-12 on the training reports. `record` is the frozen estimator's record (it lists
    implicated row ids; development outputs must keep only counts)."""
    support, record = estimate_support(tuple(train_reports), shared_class_units, rules, vocab, tuple(sources))
    return {s: support[s].value for s in sorted(support)}, record


def s12_facts(train_reports, shared_class_units: dict) -> frozenset:
    """The initial evidence F of S-12: {report facts} + {(POS, a): a class atom, unit OBSERVED, mu+ >= alpha_e}."""
    facts = {(r.polarity, r.atom) for r in train_reports}
    for atom, unit in shared_class_units.items():
        if kind_of(atom) == KIND_CLS and unit.status is EpistemicStatus.OBSERVED and unit.mu_pos >= ALPHA_E:
            facts.add((Channel.POS, atom))
    return frozenset(facts)


def s12_closure(train_reports, shared_class_units: dict, rules, vocab) -> frozenset:
    """closure_of(s12_facts(...))."""
    return closure_of(s12_facts(train_reports, shared_class_units), rules, vocab)


def equal_c(support: dict) -> float:
    """The common degree c of the equal arm: the median of the support values."""
    return statistics.median(support[s] for s in sorted(support))


def shuffled(support: dict, perm_seed: int) -> dict:
    """The values of `support` permuted among its sources (PCG64(perm_seed) permutation of the sorted sources)."""
    sources = sorted(support)
    values = [support[s] for s in sources]
    perm = np.random.Generator(np.random.PCG64(perm_seed)).permutation(len(sources))
    return {s: values[int(perm[k])] for k, s in enumerate(sources)}


def median_fraction(values) -> Fraction:
    """Median of a non-empty list as an exact Fraction (mean of the two middle values for an even count)."""
    v = sorted(Fraction(x) for x in values)
    mid = len(v) // 2
    return v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2


def c_median(record: dict) -> Fraction:
    """C_{w,p}: the median over the sources of c_s (implicated reports) in an estimator record."""
    return median_fraction([v["c_s"] for v in record["sources"].values()])
