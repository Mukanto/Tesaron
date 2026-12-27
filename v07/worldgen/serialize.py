"""Canonical representation and canonical tables (S1 section 3.1, S2 section 3.1) with their SHA-256.

Tables are UTF-8, LF, no byte-order mark, no header, tab-separated, one final LF per row. All numbers that reach a table
are kept as integers until they are formatted here: coordinates in quarter units, reliabilities in thousandths.

The row types below are shared by `spec1` and `spec2`; neither generator's logic lives in this module.
"""

from __future__ import annotations

import hashlib
import re
from typing import NamedTuple

__all__ = ["CLASS", "NEG", "POS", "RELATION", "AtomId", "FeatureRec", "LiteralRec", "ReportRec", "RuleRec", "atom_str",
           "coordinate_str", "entity_str", "parse_rule", "parse_thousandths", "sha256_tables", "source_str", "table",
           "thousandths_str", "world_tables"]

CLASS = 0
RELATION = 1
POS = "POS"
NEG = "NEG"


class AtomId(NamedTuple):
    """An atom. Its tuple order is the canonical true-atom order: classes first, predicate number, argument numbers."""

    family: int  # CLASS or RELATION
    index: int
    args: tuple


class FeatureRec(NamedTuple):
    id: str
    entity: int
    quarters: tuple  # the feature vector in quarter units


class ReportRec(NamedTuple):
    id: str
    source: int
    atom: AtomId
    polarity: str


class LiteralRec(NamedTuple):
    polarity: str
    family: int
    index: int
    variables: tuple


class RuleRec(NamedTuple):
    head: LiteralRec
    body: tuple


_LITERAL = re.compile(r"(POS|NEG) ([cr])(\d+)\(([A-Z](?:,[A-Z])*)\)")


def _parse_literal(text: str) -> LiteralRec:
    match = _LITERAL.fullmatch(text.strip())
    if match is None:
        raise ValueError(f"not a literal: {text!r}")
    polarity, family, index, variables = match.groups()
    return LiteralRec(polarity, CLASS if family == "c" else RELATION, int(index), tuple(variables.split(",")))


def parse_rule(text: str) -> RuleRec:
    """"POS r1(X,Y) <- POS c0(X), POS r0(X,Y)" as a RuleRec."""
    head, body = text.split("<-")
    literals = re.findall(r"(?:POS|NEG) [cr]\d+\([^)]*\)", body)
    if ", ".join(literals) != body.strip():
        raise ValueError(f"not a rule body: {body!r}")
    return RuleRec(_parse_literal(head), tuple(_parse_literal(x) for x in literals))


def entity_str(x: int) -> str:
    return f"e{x:02d}"


def source_str(s: int) -> str:
    return f"s{s}"


def atom_str(atom: AtomId) -> str:
    """r0(e00,e01), c0(e00)."""
    prefix = "c" if atom.family == CLASS else "r"
    return f"{prefix}{atom.index}({','.join(entity_str(x) for x in atom.args)})"


def coordinate_str(quarters: int) -> str:
    """Two digits after the decimal point, exact."""
    sign = "-" if quarters < 0 else ""
    whole, rest = divmod(abs(quarters), 4)
    return f"{sign}{whole}.{25 * rest:02d}"


def thousandths_str(value: int) -> str:
    """Three digits after the decimal point, exact (0 <= value)."""
    whole, rest = divmod(value, 1000)
    return f"{whole}.{rest:03d}"


def parse_thousandths(text: str) -> int:
    whole, rest = text.split(".")
    if len(rest) != 3:
        raise ValueError(f"not a three-digit decimal: {text!r}")
    return int(whole) * 1000 + int(rest)


def _literal_str(literal: LiteralRec) -> str:
    prefix = "c" if literal.family == CLASS else "r"
    return f"{literal.polarity} {prefix}{literal.index}({','.join(literal.variables)})"


def table(rows) -> bytes:
    """Rows of strings as a canonical table."""
    return "".join("\t".join(row) + "\n" for row in rows).encode("utf-8")


def _field(value) -> str:
    """An audit field: a name string, an unsigned integer, or "-" for an absent field."""
    return "-" if value is None else str(value)


def _key_fields(key) -> tuple:
    if isinstance(key, str):  # the extra (arrangement E) rows have no canonical key
        return ("-",)
    return tuple(_field(v) for v in key)


def world_tables(system_input, scoring_data, audit_data) -> dict:
    """{table name: bytes} of one world of either version.

    Arrangement-specific tables (`keys`, `blocks`, `flips`) are written from what the audit data holds.
    """
    out = {
        "features": table((r.id, entity_str(r.entity), *(coordinate_str(q) for q in r.quarters))
                          for r in system_input.features),
        "prototypes": table((f"c{k}", *(coordinate_str(q) for q in p))
                            for k, p in enumerate(system_input.prototypes_quarters)),
        "sigma": table([(coordinate_str(system_input.sigma_quarters),)]),
        "reports": table((r.id, source_str(r.source), atom_str(r.atom), r.polarity) for r in system_input.reports),
        "rules": table((_literal_str(r.head), *(_literal_str(b) for b in r.body)) for r in system_input.rules),
        "structure": table((r.id, source_str(r.source), atom_str(r.atom)) for r in audit_data.structure),
        "true_atoms": table((atom_str(a),) for a in scoring_data.true_atoms),
        "reliabilities": table((source_str(s), thousandths_str(v)) for s, v in enumerate(scoring_data.reliabilities)),
    }
    if hasattr(audit_data.structure[0], "key"):
        out["keys"] = table((r.id, *_key_fields(r.key)) for r in audit_data.structure)
        out["blocks"] = table(tuple(_field(v) for v in block) for block in audit_data.blocks)
    else:  # WORLD-SPEC-1 blocks
        out["blocks"] = table((_field(b.slots[0]), _field(b.slots[1]), _field(b.topic[0]), _field(b.topic[1]), b.kind,
                               _field(b.rows[0]), _field(b.rows[1])) for b in audit_data.blocks)
    if hasattr(audit_data, "flips"):
        out["flips"] = table((str(b), str(f)) for b, f in enumerate(audit_data.flips))
    out["provenance"] = table([("version", audit_data.generator_version), ("mode", audit_data.mode),
                               *((name, _field(value)) for name, value in audit_data.configuration)])
    return out


def sha256_tables(tables: dict) -> dict:
    return {name: hashlib.sha256(tables[name]).hexdigest() for name in sorted(tables)}
