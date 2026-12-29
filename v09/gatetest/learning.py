"""What the gate watches and changes in the iterations of `facts`, without a second estimator.

`anchor_limits` notes whether the S-14RF iteration inside the second way of S-16F ended at the step limit, so that it
need not be run a second time. `from_start` runs the second way of S-16F from another start: the start of the frozen
iteration (`sharing.common.START`) is replaced for the call, so the anchor and the last iteration both begin there, with
their own classes, the same stopping rule and the same limit.
"""

from __future__ import annotations

from contextlib import contextmanager

import numpy as np

import locate  # noqa: F401

from facts import second
from sharing import common as iteration

__all__ = ["anchor_limits", "from_start", "replaced"]


@contextmanager
def replaced(module, name: str, value):
    """`module.name` is `value` inside the block, and what it was after it."""
    before = getattr(module, name)
    setattr(module, name, value)
    try:
        yield
    finally:
        setattr(module, name, before)


@contextmanager
def anchor_limits():
    """A list that receives, for each anchor the second way computes inside the block, whether it ended at the limit."""
    seen: list = []
    real = second.anchor_of

    def watched(*arguments):
        anchor, solved = real(*arguments)
        seen.append(bool(solved[2]))
        return anchor, solved

    with replaced(second, "anchor_of", watched):
        yield seen


def from_start(adapted, start) -> tuple:
    """(degrees of S-16F, anchor at the limit, last iteration at the limit). `start`: the start value of every
    parameter, the sources in name order and then the class facts."""
    with replaced(iteration, "START", np.array(start, dtype=float)), anchor_limits() as seen:
        outcome = second.run(adapted, "s16f")
    return outcome.degrees, seen[-1], outcome.at_limit
