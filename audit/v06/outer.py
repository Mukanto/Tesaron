"""The outer loop's only contact with a generated world: the truth-free inputs of the per-world functions.

`inputs_of(world, ctx, enc)` lists the D_derive reports, the shared class units, the rules, the vocabulary and the source
names. Nothing else of the world is read; the per-world functions of the structural and density studies take a
`WorldInputs` and never a `World`. The source names come from the world's parameters (`s0`, `s1`, ...), not from the
context's support.
"""

from __future__ import annotations

from dataclasses import dataclass

from audit.v05.estimator import derive_reports_of
from audit.v06.units import class_units

__all__ = ["WorldInputs", "inputs_of"]


@dataclass(frozen=True)
class WorldInputs:
    reports: tuple  # the D_derive report rows, sorted by row id
    class_units: dict  # the class units of the shared encoding
    rules: tuple
    vocab: frozenset
    sources: tuple  # every source name, sorted


def inputs_of(world, ctx, enc) -> WorldInputs:
    return WorldInputs(
        reports=derive_reports_of(world, enc),
        class_units=class_units(enc),
        rules=tuple(ctx.rules),
        vocab=ctx.vocabulary,
        sources=tuple(sorted(f"s{k}" for k in range(world.params.n_sources))),
    )
