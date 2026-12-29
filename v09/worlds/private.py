"""The private audit tables of one proposed pair (supplement, section 9).

Tab-separated UTF-8 with one header row, LF line endings including the last row, no byte-order mark, unsigned decimal
integers, 0 and 1 for Boolean fields and "-" for absent values. One bundle serves both matched versions.
"""

from __future__ import annotations

from collections import Counter

import locate  # noqa: F401

from worldgen import serialize as ser

__all__ = ["private_tables"]

PAIR_HEADER = ("pair", "low", "high", "active", "original", "copier", "c_num", "c_den")
SOURCE_HEADER = ("source", "own_milli", "single_E", "reports", "on_num", "on_den", "off_num", "off_den")
OWN_HEADER = ("report", "trial", "own_sign")
COMMON_HEADER = ("pair", "topic", "x", "y", "low_report", "high_report", "q", "would_copy", "used_on", "used_off")


def _table(header, rows) -> bytes:
    return ser.table([header, *rows])


def _pairs(shared, habits) -> list:
    rows = []
    for b, (low, high) in enumerate(shared.pairs):
        if b in habits.active:
            tail = ("1", ser.source_str(habits.original[b]), ser.source_str(habits.copier[b]), str(habits.K[b]),
                    str(habits.L))
        else:
            tail = ("0", "-", "-", "-", "-")
        rows.append((str(b), ser.source_str(low), ser.source_str(high), *tail))
    return rows


def _sources(pair) -> list:
    counts = Counter(r.source for r in pair.on.A.system_input.reports)
    rows = []
    for s, (own_milli, on, off) in enumerate(zip(pair.on.reliabilities, pair.reference_on, pair.reference_off,
                                                  strict=True)):
        rows.append((ser.source_str(s), str(own_milli), str(pair.shared.extra[s]), str(counts[s]), str(on.numerator),
                     str(on.denominator), str(off.numerator), str(off.denominator)))
    return rows


def _common(row) -> tuple:
    return (str(row.pair), str(row.topic), ser.entity_str(row.x), ser.entity_str(row.y), row.low_report, row.high_report,
            "-" if row.q is None else str(row.q), str(int(row.would_copy)), str(int(row.used_on)),
            str(int(row.used_off)))


def private_tables(pair) -> dict:
    """{relative path: bytes}."""
    out = {"pairs.tsv": _table(PAIR_HEADER, _pairs(pair.shared, pair.habits)),
           "sources.tsv": _table(SOURCE_HEADER, _sources(pair))}
    for W in ("A", "B"):
        record = pair.records[W]
        out[f"{W}/own.tsv"] = _table(OWN_HEADER, [(r.id, str(v), r.polarity)
                                                  for r, v in zip(record.own, record.trials, strict=True)])
        out[f"{W}/common.tsv"] = _table(COMMON_HEADER, [_common(row) for row in record.common])
    return out
