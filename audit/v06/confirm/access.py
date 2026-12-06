"""A10 and A15 (PREREG_v0.6 section 3.1, 8 step 11): the injected truth access of the confirmatory runner.

The reference correctness labels and the true source reliabilities are the only things the runner reads from a world's truth.
They are never read by the code of this package directly: every function that needs them takes a `TruthAccess`, and a
production `TruthAccess` is built only by `grant`, which needs the `ChainResult` of a passed chain check. Without an access the
attempt loop refuses before it generates anything.

    labels(world)        -> an object with `claim_labels(claims) -> {claim: correct?}` (the sealed label interface in production)
    true_support(world)  -> {source: reliability in (0, 1]} (the true-reliability arm), or None if that arm is not computed

The production bindings (`SealedLabels` and the true reliabilities of a world) are made only in `audit/v06/confirm/seal.py`, which
builds its `TruthAccess` through `grant` after its own chain check and SALT pre-check, and which only `runner.py` imports. Tests
inject synthetic labels and a synthetic support directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from audit.v06.confirm.chain import require_passed

__all__ = ["TruthAccess", "TruthRefused", "grant", "require_access"]


class TruthRefused(RuntimeError):
    """The truth was asked for without a granted access. The message is a constant."""


@dataclass(frozen=True)
class TruthAccess:
    labels: Callable
    true_support: Callable | None = None


def grant(token, labels: Callable, true_support: Callable | None = None) -> TruthAccess:
    """A TruthAccess for the given readers, only for the ChainResult of a passed chain check (TypeError otherwise)."""
    require_passed(token)
    return TruthAccess(labels, true_support)


def require_access(access) -> TruthAccess:
    if not isinstance(access, TruthAccess):
        raise TruthRefused("no truth access has been granted")
    return access
