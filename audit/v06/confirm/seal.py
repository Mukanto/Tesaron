"""A10 and A15 (PREREG_v0.6 section 8.10, "The truth boundary of the confirmatory run", U3): the ONLY module of the confirmatory
path that calls `audit.v06.sealed_labels.SealedLabels` and `tesaron.degrees.support_degrees_from_world`, and, by a static scan,
imported only by `audit.v06.confirm.runner`.

`open_seal(repo)` runs the chain check (`confirm.chain.check`, mode "test" or "reproduce") and the SALT pre-check
(`confirm.salt.precheck`) itself, before anything can be read, and takes no validity flag from its caller: its only arguments name
the repository, the entry file and the run mode. If a
check fails it raises and no reader exists, so nothing is read. On success it returns the `TruthAccess` whose two readers are the
real ones (the labels of a world through `SealedLabels`; the true reliabilities of a world), with the chain proof that
`confirm.access.grant` requires.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from audit.v06.confirm import chain, salt
from audit.v06.confirm.access import TruthAccess, grant
from audit.v06.sealed_labels import SealedLabels
from tesaron.degrees import support_degrees_from_world

__all__ = ["ROOT", "SealedRun", "open_seal"]

ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class SealedRun:
    access: TruthAccess
    token: chain.ChainResult
    precheck: salt.PrecheckResult


def _labels(world) -> SealedLabels:
    return SealedLabels(world)


def _true_support(world) -> dict:
    return {source: degree.value for source, degree in support_degrees_from_world(world).items()}


def open_seal(repo: Path = ROOT, *, entry: Path | None = None, mode: str = "test") -> SealedRun:
    """Chain check, then SALT pre-check, then the readers. Raises `chain.ChainFailure` or `salt.PrecheckFailure`; nothing is read
    in that case."""
    token = chain.check(repo, mode=mode, entry=entry)
    pre = salt.precheck(repo)
    if pre.salt != token.salt:
        raise salt.PrecheckFailure("SALT_HEX", "the salt of the pre-check differs from the salt of the chain check")
    return SealedRun(grant(token, _labels, _true_support), token, pre)
