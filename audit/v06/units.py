"""Meaning units for the v0.6 evaluation passes (PLAN D2.3 C).

`relation_units` reproduces the relation block of `tesaron.encoder.core._build_units` for a given set of reports and a
given support: per polarity the max t-conorm of the reporters' support degrees (nothing = 0), provenance = the row ids in
row-id order, status OBSERVED, only atoms of the vocabulary. `class_units` takes the class units of the shared encoding;
the relation units of the shared encoding are never used.
"""

from __future__ import annotations

from audit.v04.diagnosis import KIND_CLS, kind_of
from tesaron.degrees import Membership, tconorm_max
from tesaron.enums import Channel, EpistemicStatus
from tesaron.meaning import MeaningUnit

__all__ = ["class_units", "relation_units"]


def _membership(value) -> Membership:
    return value if isinstance(value, Membership) else Membership(float(value))


def relation_units(reports, support: dict, vocab) -> dict:
    """{atom: MeaningUnit} of the relation atoms with at least one report in `reports`. `support` maps each source to a
    float or a Membership."""
    ids: dict = {}
    pos: dict = {}
    neg: dict = {}
    for rr in sorted(reports, key=lambda r: r.row_id):
        if rr.atom not in vocab:
            continue
        ids.setdefault(rr.atom, []).append(rr.row_id)
        target = pos if rr.polarity is Channel.POS else neg
        target.setdefault(rr.atom, []).append(_membership(support[rr.source]))
    return {
        atom: MeaningUnit(
            atom=atom,
            mu_pos=tconorm_max(*pos.get(atom, [])),
            mu_neg=tconorm_max(*neg.get(atom, [])),
            provenance=tuple(ids[atom]),
            status=EpistemicStatus.OBSERVED,
        )
        for atom in sorted(ids)
    }


def class_units(encoding) -> dict:
    """{atom: MeaningUnit} of the class atoms of the shared encoding (sorted by atom)."""
    return {a: u for a, u in sorted(encoding.units.items()) if kind_of(a) == KIND_CLS}
