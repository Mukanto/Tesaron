"""A36 (PREREG_v0.6 section 3.3, R1-15, the author's text; section 4, outcome 2): the contested-atom diagnostic, L arm only.

A contested atom of an evaluation fold is an atom whose two claims, (POS, a) and (NEG, a), are both in the fold's universe; it is of type
D|OC or D|OR when its two claims fall into those two components (one in D, the other in OC, or one in D and the other in OR). For each
world and each pair type the eligible contested atoms of the FOUR evaluation folds are pooled; an atom contributes 1 if the
correct-side claim receives the higher final L score, 0.5 for a tie and 0 if it receives the lower score; the sum of the contributions
is divided by the total number of eligible atoms over the four folds, giving one proportion per world. Fold proportions are never
computed separately and averaged. A world with no contested atom of a type has an undefined value for it (None), never imputed.
Summaries (U4) are over the worlds with a defined proportion for that pair type, with the number of evaluable worlds; the number of
eligible atoms of each world and pair type is kept. Descriptive, L arm only: no p-value, interval, threshold, decision or comparison with
another arm.

An atom is eligible only if exactly one of its two claims is reference-correct (with real labels this holds for every atom: (POS, a) is
correct iff a is true and (NEG, a) iff a is false); an atom whose two labels do not differ is left out of the denominator and counted
in `n_inconsistent`.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from audit.v06.confirm import summary as SUMMARY
from tesaron.enums import Channel

__all__ = ["PAIR_TYPES", "ContestedResult", "WorldContested", "analyze", "contested_atoms", "world_proportion"]

PAIR_TYPES = ("D|OC", "D|OR")


def contested_atoms(scores: dict, groups: dict, labels: dict) -> tuple:
    """({pair type: [(contribution Fraction, atom)]}, [atoms left out as inconsistent]) of one fold: the eligible contested atoms of
    each type and what each contributes (1 / 1/2 / 0)."""
    out = {t: [] for t in PAIR_TYPES}
    left_out = []
    atoms = {c[1] for c in groups}
    for atom in sorted(atoms):
        pos, neg = (Channel.POS, atom), (Channel.NEG, atom)
        if pos not in groups or neg not in groups:
            continue
        kinds = {groups[pos], groups[neg]}
        if "D" not in kinds or len(kinds) != 2:
            continue
        other = (kinds - {"D"}).pop()
        if other not in ("OC", "OR"):
            continue
        pair_type = f"D|{other}"
        if bool(labels[pos]) == bool(labels[neg]):
            left_out.append(atom)
            continue
        correct, wrong = (pos, neg) if labels[pos] else (neg, pos)
        s_c, s_w = scores[correct], scores[wrong]
        out[pair_type].append((Fraction(1) if s_c > s_w else Fraction(1, 2) if s_c == s_w else Fraction(0), atom))
    return out, left_out


@dataclass(frozen=True)
class WorldContested:
    n_atoms: dict  # pair type -> number of eligible atoms pooled over the four folds
    proportion: dict  # pair type -> Fraction, or None if the world has no eligible atom of the type
    n_inconsistent: int


def world_proportion(folds_scores, folds_groups, folds_labels) -> WorldContested:
    """The pooled proportion of each pair type for one world, from the L scores, the groups and the labels of its four folds."""
    sums = {t: Fraction(0) for t in PAIR_TYPES}
    counts = {t: 0 for t in PAIR_TYPES}
    inconsistent = 0
    for scores, groups, labels in zip(folds_scores, folds_groups, folds_labels):
        found, left_out = contested_atoms(scores, groups, labels)
        inconsistent += len(left_out)
        for t in PAIR_TYPES:
            sums[t] += sum((c for c, _ in found[t]), Fraction(0))
            counts[t] += len(found[t])
    return WorldContested(counts, {t: (sums[t] / counts[t] if counts[t] else None) for t in PAIR_TYPES}, inconsistent)


@dataclass(frozen=True)
class ContestedResult:
    worlds: tuple
    summaries: dict  # pair type -> Summary over the evaluable worlds
    n_evaluable: dict  # pair type -> number of worlds with a defined proportion


def analyze(worlds) -> ContestedResult:
    worlds = tuple(worlds)
    summaries, evaluable = {}, {}
    for t in PAIR_TYPES:
        values = [w.proportion[t] for w in worlds if w.proportion[t] is not None]
        summaries[t] = SUMMARY.summarize(values)
        evaluable[t] = len(values)
    return ContestedResult(worlds, summaries, evaluable)
