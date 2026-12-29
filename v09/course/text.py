"""A value of a record as a string: an exact fraction ("3/4", "1") or a float with 17 significant digits ("7.5e-01"
form). The two cannot be mistaken for each other, and both are read back to the same value of the same type.
"""

from __future__ import annotations

from fractions import Fraction

__all__ = ["decode", "encode"]


def encode(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, float):
        return format(value, ".16e")
    if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
        raise TypeError("a value of a record is an int, a Fraction or a float")
    return str(Fraction(value))


def decode(text):
    if text is None:
        return None
    if not isinstance(text, str):
        raise TypeError("a value of a record is a string")
    return float(text) if "e" in text else Fraction(text)
