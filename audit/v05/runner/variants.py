"""The systems of arms S and O (PREREG_v0.5 section 3.4) and the statement counts of section 3.1. No truth is read here.

The two arms change only the degrees of the relation units. The encoder builds a relation unit of an atom from the D_derive reports of
the atom (`tesaron.encoder.core._build_units`): mu_pos is the largest support degree among the POS reports, mu_neg among the NEG
reports, the provenance is the report row ids in ascending order, the status is OBSERVED. `relation_units` does the same for any
degree per report, so that S (a permuted per-source support) and O (a degree per report, S-12 with the report's own blame left out)
can be built from the D_derive rows without a new PCM fit. The class units, the PCM fit and the row
ids are those of the given encoding, which re-encoding with any support leaves unchanged (`audit.v05.estimator.reencode` asserts it);
`tests/test_v05s2_variants.py` shows that `relation_units` with a per-source support equals the encoder's relation units.

Arm S: K = 20 permutations per world. Permutation k of the world with draw index d is
`numpy.random.Generator(numpy.random.PCG64(seed("perm", 20 d + k))).permutation(8)`, with the run's seeder; with the sources in sorted
order, source i gets the learned d_s of source perm[i].
An arm with one degree for every source (E) was dropped before the freeze: it is undefined by construction (PREREG 3.4).
Arm O: report r of source s gets (n_s - c_s + [r implicated]) / (n_s + 1), exact, then float.
"""

from __future__ import annotations

from fractions import Fraction

import numpy as np

from audit.v04.diagnosis import KIND_CLS, kind_of
from tesaron.degrees import Membership, tconorm_max
from tesaron.enums import Channel, EpistemicStatus
from tesaron.meaning import MeaningUnit

N_PERMUTATIONS = 20
N_SOURCES = 8


# ================================================================================================== arm S: the permutations
def permutation_of(sd, draw: int, k: int, n_sources: int = N_SOURCES) -> tuple:
    """Permutation k (0 .. 19) of the world with draw index `draw`: `sd("perm", 20 draw + k)` is the seed (the run's seeder)."""
    seed = sd("perm", N_PERMUTATIONS * draw + k)
    return tuple(int(x) for x in np.random.Generator(np.random.PCG64(seed)).permutation(n_sources))


def permutations_of(sd, draw: int, n_sources: int = N_SOURCES) -> list:
    """The 20 permutations of one world, as tuples of ints."""
    return [permutation_of(sd, draw, k, n_sources) for k in range(N_PERMUTATIONS)]


def permuted_support(sources: list, d_s: dict, perm: tuple) -> dict:
    """{source: float}: with `sources` in sorted order, source i gets the learned d_s of source perm[i]."""
    if sorted(perm) != list(range(len(sources))):
        raise ValueError("perm must be a permutation of the source indices")
    return {s: float(d_s[sources[perm[i]]]) for i, s in enumerate(sources)}


# ================================================================================================ arm O: the degree per report
def own_blame_degrees(reports, record: dict) -> dict:
    """{row id: float}: report r of source s gets (n_s - c_s + [r implicated]) / (n_s + 1), exact, then float. `record` is the
    estimator's record (n_s, c_s per source and the implicated row ids)."""
    implicated = set(record["implicated_row_ids"])
    out = {}
    for r in reports:
        src = record["sources"][r.source]
        out[r.row_id] = float(Fraction(src["n_s"] - src["c_s"] + (1 if r.row_id in implicated else 0), src["n_s"] + 1))
    return out


# ======================================================================================================== the unit builder
def relation_units(reports, degree_of, vocab) -> dict:
    """The relation units of the D_derive `reports` (rows sorted by row id) with the degree `degree_of(report)` (a float in [0, 1])
    for every report: mu_pos (mu_neg) is the largest degree among the atom's POS (NEG) reports, 0.0 if none; the provenance is the
    row ids in ascending order; the status is OBSERVED; only atoms of `vocab` get a unit (as the encoder)."""
    pos, neg, ids = {}, {}, {}
    for r in sorted(reports, key=lambda x: x.row_id):
        if r.atom not in vocab:
            continue
        ids.setdefault(r.atom, []).append(r.row_id)
        (pos if r.polarity is Channel.POS else neg).setdefault(r.atom, []).append(Membership(degree_of(r)))
    return {a: MeaningUnit(a, tconorm_max(*pos.get(a, [])), tconorm_max(*neg.get(a, [])), tuple(ids[a]), EpistemicStatus.OBSERVED)
            for a in sorted(ids)}


def class_units_of(units: dict) -> dict:
    """The class units of an encoding's units (predicate starts with "c"): all that the estimator may read (PREREG 6.1)."""
    return {a: u for a, u in units.items() if kind_of(a) == KIND_CLS}


def system_units(given_units: dict, reports, degree_of, vocab) -> dict:
    """The units of a variant system: the class units of `given_units` as they are, plus `relation_units`; sorted by atom."""
    units = dict(class_units_of(given_units))
    units.update(relation_units(reports, degree_of, vocab))
    return {a: units[a] for a in sorted(units)}


# ============================================================================================================ the counts
def statement_counts(survival: dict) -> dict:
    """{"n_contested", "n_lost_to_ties"} of a survival map (PREREG 3.1). An atom is contested when both channels survive and
    s+ != s-; it is lost to a tie when s+ = s- > 0 (it has no statement). Truth-free."""
    atoms = {a for _, a in survival}
    contested = ties = 0
    for a in atoms:
        sp, sn = survival.get((Channel.POS, a), 0.0), survival.get((Channel.NEG, a), 0.0)
        if sp > 0.0 and sn > 0.0 and sp != sn:
            contested += 1
        if sp == sn:  # both are then above 0, the atom being in the map
            ties += 1
    return {"n_contested": contested, "n_lost_to_ties": ties}
