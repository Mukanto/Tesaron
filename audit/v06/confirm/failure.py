"""U6 and U7 (PREREG_v0.6 section 4, outcome 1): the first failed correctness check of a run, with what the invalid-run report
prints: its fixed code, its stage, the attempt index and the evaluation fold where it failed (None where the check has none)."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Failure"]


@dataclass(frozen=True)
class Failure:
    code: str
    stage: str  # "chain", "salt pre-check", "seeds", "attempt i", "selection", "selected worlds"
    attempt: int | None = None
    fold: int | None = None

    def as_pair(self) -> tuple:
        return (self.code, self.stage)
