"""A10b (PREREG_v0.6 section 8.10, U3): the confirmatory run's entry point, and the ONLY module that imports `confirm.seal`.

`confirmatory_run(repo)` opens the seal (chain check and SALT pre-check; a failure is an invalid run with every counter "not yet
evaluated"), derives the 193 seeds (a failure is an invalid run), runs the attempt loop with the sealed truth access, analyses the
selected worlds and returns the outcome with the report lines. F6's fixture checks (they need no world) run before the generation. The command-line commands (`test`, `report`, `reproduce`, `dev`),
the single write at the end, the digest hand-over and the version lock belong to phase 3 (A56 to A60); nothing is written here.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from audit.v06.confirm import attempts as AT
from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import primary as PRIMARY
from audit.v06.confirm import report as REPORT
from audit.v06.confirm import seal
from audit.v06.confirm import seeds as SEEDS
from audit.v06.confirm.chain import ChainFailure
from audit.v06.confirm.failure import Failure
from audit.v06.confirm.salt import PrecheckFailure

__all__ = ["ENTRY", "RunResult", "confirmatory_run"]

ENTRY = Path(__file__).resolve()


@dataclass(frozen=True)
class RunResult:
    result: PRIMARY.PrimaryResult
    lines: tuple


def _finish(result) -> RunResult:
    return RunResult(result, tuple(REPORT.lines(result.outcome, PRIMARY.report_data(result))))


def confirmatory_run(repo: Path = seal.ROOT, *, entry: Path | None = ENTRY, mode: str = "test", hooks=None, n_required: int = AT.N_REQUIRED,
                     max_attempts: int = AT.MAX_ATTEMPTS, crit: float | None = None) -> RunResult:
    try:
        sealed = seal.open_seal(repo, entry=entry, mode=mode)
    except ChainFailure as exc:
        return _finish(PRIMARY.invalid_result(None, Failure(exc.code, "chain")))
    except PrecheckFailure as exc:
        return _finish(PRIMARY.invalid_result(None, Failure(exc.code, "salt pre-check")))
    try:
        table = SEEDS.SeedTable.from_salt(sealed.token.core, sealed.token.salt)
    except ValueError:
        return _finish(PRIMARY.invalid_result(None, Failure("SEED_CHECK", "seeds")))
    f6_fixture = FID.f6_fixture()  # F6's fixture checks need no world: before the confirmatory generation (a failure withholds the H3 block and the S-dependent H2 quantities)
    attempts = AT.run_attempts(table, sealed.access, n_required=n_required, max_attempts=max_attempts, hooks=hooks)
    return _finish(PRIMARY.analyze(attempts, table.bootstrap, crit=crit, f6_fixture_problems=f6_fixture))
