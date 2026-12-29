"""What the study run reads of the published result of the gate, `prereg/v09/evidence/GATE.json` (PREREG_v0.9, sections
5, 6 and 8). Its form is that of `run_gate.py`; nothing of the gate's code is imported.

`n1_delta` gives the mean of Delta of S-16F in N1, its standard error and the number of its values, for the report.
`problems` says why this is not the result of a gate that lets a study run, and names every file that the gate's records
name and that has another hash now. No message holds a value of the gate.
"""

from __future__ import annotations

import json
from fractions import Fraction

__all__ = ["GateFileError", "N", "n1_delta", "parse", "problems"]

N = 1000  # pairs of one experiment of a gate that counts


class GateFileError(ValueError):
    """Not a readable result of the gate. No message holds a value."""


def parse(data: bytes) -> dict:
    try:
        found = json.loads(data)
    except ValueError:
        raise GateFileError("the result of the gate is not a JSON file") from None
    if not isinstance(found, dict):
        raise GateFileError("the result of the gate is not a JSON object")
    return found


def n1_delta(data: bytes) -> tuple:
    """(mean as a Fraction, standard error as a float, number of values) of Delta of S-16F in N1."""
    try:
        of = parse(data)["reported"]["raw_delta"]["N1"]
        mean, error, count = of["mean"], of["se"], of["n"]
        if not isinstance(mean, str) or isinstance(error, bool) or not isinstance(error, (int, float)) \
                or type(count) is not int or count < 0 or not error >= 0:
            raise GateFileError("the result of the gate holds no mean of Delta in N1")
        return Fraction(mean), float(error), count
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        raise GateFileError("the result of the gate holds no mean of Delta in N1") from None


def problems(data: bytes, hashes: dict) -> list:
    """Why the result of the gate `data` is not one that lets a study run; `hashes` are {name: SHA-256} of the files
    that the manifest lists, as they are on disk now."""
    try:
        found = parse(data)
        n1_delta(data)
    except GateFileError as error:
        return [f"gate: {error}"]
    out = []
    if found.get("kind") != "gate" or found.get("trial") is not False or found.get("N") != N:
        out.append("gate: not the result of a gate run of 1000 pairs per experiment (a trial, or another file)")
    if found.get("passed") is not True:
        out.append("gate: the gate did not pass")
    named = found.get("code_sha256")
    if not isinstance(named, dict) or not named:
        return [*out, "gate: the records name no code file"]
    for name in sorted(named):
        if name not in hashes:
            out.append(f"gate: named by the gate, not listed or not there: {name}")
        elif hashes[name] != named[name]:
            out.append(f"gate: changed since the gate: {name}")
    return out
