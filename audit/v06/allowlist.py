"""The recursive output allowlist shared by the v0.6 runners (PLAN section 7, redaction boundary D).

A document passes only if every dict key (at any depth) is in the runner's allowlist or is a plain number spelling (an omega,
a fold index, a histogram bin), every list holds only numbers, every string is short and does not look like an atom, a row id,
an entity or a source name, and every other value is a number, a bool or None. Each runner owns its own allowlist.
"""

from __future__ import annotations

import re

__all__ = ["OutputRefused", "problems", "validate"]

_NUMERIC_KEY = re.compile(r"^\d+(\.\d+)?$")
_FORBIDDEN_STRING = re.compile(r"\w+\(|^[rfc]\d{3,}$|^e\d{2}$|^s\d+$")  # an atom, a row id, an entity, a source name
ALLOWED_STRING_MAX = 120


class OutputRefused(RuntimeError):
    """The document would carry a key outside the allowlist, a list of non-numbers or a string that looks like an identity."""


def problems(doc, allowed, path: str = "", constants=frozenset()) -> list:
    bad = []
    if isinstance(doc, dict):
        for k, v in doc.items():
            here = f"{path}/{k}"
            if not (isinstance(k, str) and (k in allowed or _NUMERIC_KEY.match(k))):
                bad.append(f"key not allowlisted: {here}")
                continue
            bad += problems(v, allowed, here, constants)
    elif isinstance(doc, (list, tuple)):
        for i, v in enumerate(doc):
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                bad.append(f"list element that is not a number: {path}[{i}]")
    elif isinstance(doc, str):
        if doc in constants:  # an exact, prespecified constant string of the runner (e.g. a fixed label)
            return bad
        if len(doc) > ALLOWED_STRING_MAX or _FORBIDDEN_STRING.search(doc):
            bad.append(f"string that may carry an identity: {path}")
    elif doc is not None and not isinstance(doc, (bool, int, float)):
        bad.append(f"unsupported value type {type(doc).__name__}: {path}")
    return bad


def validate(doc, allowed, constants=frozenset()) -> None:
    """Raises OutputRefused unless `doc` passes (see the module docstring). `constants`: exact strings the runner prespecifies (a
    fixed label longer than the string limit); any other string still faces the length and identity checks."""
    bad = problems(doc, allowed, constants=constants)
    if bad:
        raise OutputRefused("; ".join(bad[:5]))
