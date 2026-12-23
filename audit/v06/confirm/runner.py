"""A10b (PREREG_v0.6 section 8.10, U3): the confirmatory run's entry point, and the ONLY module that imports `confirm.seal`.

`confirmatory_run(repo)` opens the seal (chain check and SALT pre-check; a failure is an invalid run with every counter "not yet
evaluated"), derives the 1,473 seeds (a failure is an invalid run), runs the attempt loop with the sealed truth access, analyses the
selected worlds and returns the outcome with the report lines. F6's fixture checks (they need no world) run before the generation. The command-line commands (`test`, `report`, `reproduce`, `dev`),
the single write at the end, the digest hand-over and the version lock belong to phase 3 (A56 to A60, `confirm.run_v06`); nothing is
written here. The command module reaches this runner through two callbacks only: `on_start(StartInfo)` is called when every pre-run
check has passed and BEFORE the first seed is derived (PREREG 8 step 12: the start of confirmatory execution), `on_seeds(table)` right
after the seed derivation, and `progress` goes to `attempts.run_attempts`; none of them carries a label, a score or a result.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from audit.v06.confirm import attempts as AT
from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import primary as PRIMARY
from audit.v06.confirm import report as REPORT
from audit.v06.confirm import seal
from audit.v06.confirm import seeds as SEEDS
from audit.v06.confirm.chain import ChainFailure
from audit.v06.confirm.failure import Failure
from audit.v06.confirm.salt import PrecheckFailure, digest as salt_digest

__all__ = ["ENTRY", "RunResult", "StartInfo", "confirmatory_run"]

ENTRY = Path(__file__).resolve()


@dataclass(frozen=True)
class StartInfo:
    """What the command module may know when execution starts: the verified manifest's core hash, the digest of the salt (never the
    salt), the freeze commit (the code commit run) and the salt commit; and what the chain check saw: HEAD, the public main and the number
    of public refs."""

    core: str
    salt_digest: str
    freeze_commit: str
    salt_commit: str
    head: str
    public_main: str
    n_public_refs: int


@dataclass(frozen=True)
class RunResult:
    result: PRIMARY.PrimaryResult
    lines: tuple
    further_error: str | None = None  # the type of the error that withheld the further analyses or the interpretation (PREREG 3.3, K1 (a))


def _finish(result) -> RunResult:
    data = PRIMARY.report_data(result)
    lines = tuple(REPORT.lines(result.outcome, data))
    return RunResult(result, lines, data.further_error)


def confirmatory_run(repo: Path = seal.ROOT, *, entry: Path | None = ENTRY, mode: str = "test", hooks=None, n_required: int = AT.N_REQUIRED,
                     max_attempts: int = AT.MAX_ATTEMPTS, crit: float | None = None, on_start: Callable | None = None,
                     on_seeds: Callable | None = None, progress: Callable | None = None) -> RunResult:
    try:
        sealed = seal.open_seal(repo, entry=entry, mode=mode)
    except ChainFailure as exc:
        return _finish(PRIMARY.invalid_result(None, Failure(exc.code, "chain")))
    except PrecheckFailure as exc:
        return _finish(PRIMARY.invalid_result(None, Failure(exc.code, "salt pre-check")))
    if on_start is not None:  # every pre-run check has passed: the start is recorded, then the first seed is derived
        token = sealed.token
        on_start(StartInfo(token.core, salt_digest(token.salt), token.freeze_commit, token.salt_commit, token.head, token.public_main,
                           token.n_public_refs))
    try:
        table = SEEDS.SeedTable.from_salt(sealed.token.core, sealed.token.salt)
    except ValueError:
        return _finish(PRIMARY.invalid_result(None, Failure("SEED_CHECK", "seeds")))
    if on_seeds is not None:
        on_seeds(table)
    f6_fixture = FID.f6_fixture()  # F6's fixture checks need no world: before the confirmatory generation (a failure withholds the H3 block and the S-dependent H2 quantities)
    attempts = AT.run_attempts(table, sealed.access, n_required=n_required, max_attempts=max_attempts, hooks=hooks, progress=progress)
    return _finish(PRIMARY.analyze(attempts, table.bootstrap, crit=crit, f6_fixture_problems=f6_fixture))
