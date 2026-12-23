"""A56, A57, A60 (PREREG_v0.6 section 8 steps 10.7, 11, 12 and 14; section 4; Appendix A.7): the commands of the confirmatory runner,
modelled on the frozen `audit.v05.runner.run_v05`. The decisions 3a-1 (the run log), 3a-2 (the receipt) and 3a-3 (the platform) are those of
section 8 step 12, "The run log, the receipt and the platform" (author, 2026-12-07, option (a) each).

    py -B -s -m audit.v06.confirm.run_v06 test                the confirmatory run; prints ONLY the output paths and the SHA-256 of the manifest
    py -m audit.v06.confirm.run_v06 report [--run-dir DIR]    prints the section 4 report of a finished package, after the receipt of the digest
    py -B -s -m audit.v06.confirm.run_v06 reproduce --repro-log PATH   recomputes the run and its manifest; the hash must equal the recorded one
    py -m audit.v06.confirm.run_v06 dev [--n N] [--out FILE]  development mode (A57): no truth path; definedness, F1 to F4 and timing only

`test` and `reproduce` are started with bytecode writing disabled (`py -B`, or PYTHONDONTWRITEBYTECODE) and no cache prefix: the pre-run check
BYTECODE requires `sys.dont_write_bytecode is True` and `sys.pycache_prefix is None` (`is None`: the empty string is not None; PREREG 8.10.5,
"Bytecode"). `-B` does NOT stop existing `.pyc` files from being read, it only stops new ones from being written: first the `__pycache__` contents are
removed (by the operator; nothing here deletes anything), then the clean-tree check with ignored paths passes, then Python is started with `-B`.

There are exactly these four commands; the receipt belongs to the Independent session's receiving process and has no command.

`test`. Pre-run checks, in order: PYTHON_PATH (PREREG 8.10.5, "The module path": `PYTHONPATH` and `PYTHONHOME` are not set and no user site folder
is on `sys.path`; the command is started from the repository root with `py -B -s`), the versions (A60: Python 3.14.2 and NumPy 2.4.1), BYTECODE, ENVIRONMENT (the whole ENVIRONMENT.json document is
computed and validated ONCE here, before the start; an error is a pre-run failure and the package records exactly this document), the started marker (an attempt that started for this salt
is never run again, PREREG 8.12), then the chain check (mode "test") and the SALT pre-check inside `runner.confirmatory_run`, then GITIGNORE (3a-1:
the freeze commit's `.gitignore` holds the line `run/v06/RUN_LOG.jsonl`, `.gitignore` is unchanged between the freeze commit and HEAD, git reports
the log path as ignored; a failure or a git error refuses, fail-closed). A failed pre-run check prints the invalid-run report of section 4 (every
counter "not yet evaluated"), computes nothing confirmatory, reads no label, is recorded in the run log and may be repeated with the same freeze
and salt. The edge of the start (2026-12-23): if the write of `started` fails or is interrupted, the log decides (`RunLog.holds_start`): the line
stands in full, so the execution has started and the failure package follows; if not, it is a failed pre-run check. The chain check's event in the
log records HEAD, the public main and the number of public refs. Execution STARTS when every pre-run check has passed: the `started` event (keyed by the salt digest) is appended to the run log and then
the first seed is derived. The chain check includes the clean tree with ignored paths (PREREG 8.10.5, "Ignored paths": only the ignored run log is
permitted). From then on any invalid outcome, stop, crash or interruption (KeyboardInterrupt included) before the writing of the package ends the
attempt with an immutable failure package; nothing is continued, restarted or retried, and every later `test` for this salt refuses (the started
event in the log, or an existing run directory).

The run log (3a-1) is `run/v06/RUN_LOG.jsonl`: append-only, structural events only (`confirm.runlog`), git-ignored, outside the manifest. Before the
end it is the only thing written. The end (PREREG 8 step 12, "Writing the run package"): the whole package and its canonical run manifest
(`package.build_manifest`) are built in memory, then `package.write_package` writes the manifest first, the run log records `package_started` with the
manifest's SHA-256, the other files are written with RUN_STATUS.json, RESULTS.json and REPORT.txt last, and the log records `written`. Only then does
the command print, and only the paths and the manifest's SHA-256, which goes to the Independent session. The package of a successful run holds no
time, no duration and no log (so that `reproduce` can recompute it byte for byte); a failure package also holds a copy of the log, listed with its
hash in the failure manifest.

An interrupted writing (anything raised from the creation of the run directory to the `written` event, KeyboardInterrupt included) leaves an
incomplete package and an invalid attempt: what was written stays, read-only as far as possible; `failure` with the code PACKAGE_WRITE and the
manifest's hash is logged if that is still possible, nothing is printed on stdout and the exit status is 130 for a keyboard interruption, 8
otherwise. A complete run does not go on writing when the log cannot take `package_started`; a failure package does. The writing is not atomic: a
result file written in full before the interruption stays readable. A failure package that cannot even be built is logged with the code
PACKAGE_WRITE and no hash, and no folder is created.

Layout: `run/v06/run-<first 16 hex of the salt digest>/` holds REPORT.txt (the report lines), RUN_STATUS.json (outcome, structural counters,
the failure location and exit status, and `further_error`: null, or the type of the exception that withheld the further descriptive analyses or the
interpretation, PREREG 3.3 K1 (a)), WORLDS.json (per attempt: status, seeds, canonical hashes of the world and of the encoding),
ENVIRONMENT.json (the eleven platform fields and the object `runtime_environment` of `environment`), in a failure package also RUN_LOG.jsonl, and RUN_MANIFEST.json (not listed in itself). A SUCCESSFUL run package (outcomes 2, 3
and 4) also holds `RESULTS.json` (the run's own post-run-recomputation object, `confirm.results`) and the folder `F3_INPUTS/` (`MANIFEST.json`, `RUN.json`,
`attempt_NN.json` for every attempt made and, with `n_required` selected worlds, `BOOTSTRAP.json`; `confirm.f3_inputs`), all listed in the run manifest. They are built
(F3_INPUTS first, then RESULTS.json with the SHA-256 of F3_INPUTS/MANIFEST.json), as the rest of a successful run's package and its manifest, inside the path
where an exception becomes the failure package: a failure of their construction, a consistency mismatch included, is a crash (code CRASH_<exception>, exit status 8) and gives a failure package WITHOUT these files, never a partial
package; a failure package never holds them and an invalid run (outcome 1) writes neither. `reproduce` builds them again and the manifest must be byte-identical;
RECEIPT.json (3a-2: exactly manifest_sha256, received_by, received_utc, in canonical form) is added later and stays outside the manifest. Beside the
run directories (`run/v06/`) the receiving process also leaves `RECEIPT_RECORD.json` (PREREG 8.12, "The run log at receipt": exactly manifest_sha256,
run_log_sha256, run_log_byte_length, received_by, received_utc, canonical) and the run log `RUN_LOG.jsonl` is there too (the helper of the receiving
process is `package.write_receipt_files`, a library function, not a command).

`report` (3a-2) recomputes the manifest from the files present (`package.recompute_manifest`: every file but the manifest and the receipt, the
manifest serialized again in the canonical form, equal to RUN_MANIFEST.json), then checks the receipt (present, canonical, three fields, digest equal
to the recomputed hash), then the receipt record `RECEIPT_RECORD.json` in the folder above the run directory (`package.check_record`: present,
canonical, exactly five fields of the right types, its three shared fields type-exactly equal to RECEIPT.json's), then the run log `RUN_LOG.jsonl` of
that folder (`runlog.check_receipt_prefix`, PREREG 8.12 "The mechanics" steps 5 to 7: the first `run_log_byte_length` bytes hash to `run_log_sha256`,
end with a line feed and are the events 1 to n; whatever follows is complete lines of known events whose sequence continues without a gap), then that
this log holds a `started` event of the manifest's salt digest and a later `written` event of the recomputed hash (`runlog.check_written`: an
incomplete package is never reported; a failure package is) and only then prints REPORT.txt; on any failure stdout stays empty, the message goes to
stderr and the exit status is 3.

`reproduce` takes a mandatory `--repro-log PATH`: the run log of its own events, a path OUTSIDE the repository, judged on its canonical form
(`repro_log_problem`: the parent folder exists and is resolved with links and junctions followed; no ancestor of it is the repository root by
`os.path.samefile`; an existing file is a regular file with one hard link and is none of the run's own files; the file is only appended to). A path
that fails, or no path, is a usage error, exit status 2: an invalid argument and not a state of the repository, so there is nothing to record in a log
yet. `reproduce` runs its checks in this order, each before any recomputation: PYTHON_PATH, the versions, BYTECODE and ENVIRONMENT (computed once); the recorded
package and its receipt (both required, the same equalities as `report`); the receipt record and the run log prefix (the same checks as `report`, and
both files must also be tracked by git, `git ls-files --error-unmatch`; code RECEIPT_RECORD, exit status 3); the platform (3a-3: the WHOLE recorded ENVIRONMENT.json equals the current
document, type-exactly, `runtime_environment` included; a difference refuses with the code PLATFORM before any run and names the differing key paths); the published run log (it is tracked, readable, with the sequence numbers 1 to n, exactly one
`started` event for the salt digest and a later `written` event of the recorded manifest hash; code RUN_LOG_PUBLISHED); then the chain check (mode
"reproduce", with the GITIGNORE conditions (i) and (ii)) inside the runner; then the recomputation, whose manifest bytes must equal the recorded
ones. It never writes inside the repository: its own events go to the log named by `--repro-log`.

This module never imports the seal: the runner (the only importer of the seal) is imported inside `test` and `reproduce` only, so that `dev` and
`report` load no truth path (a runtime test lists `sys.modules` after `dev`). Development mode writes no run log.

Exit codes: 0 done; 2 usage (an invalid or missing option, including an inside-the-repository `--repro-log`); 3 a pre-run check failed or the command refused; 5 invalid outcome (failure package); 7 reproduce: not reproduced;
8 crash (failure package, or an incomplete package); 130 interrupted (the same two).
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import site
import stat
import subprocess
import sys
import sysconfig
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from audit.run_v02 import EXIT_REFUSED, EXIT_REPRO, EXIT_USAGE
from audit.v06.confirm import attempts as AT
from audit.v06.confirm import dev_v06 as DEV
from audit.v06.confirm import f3_inputs as F3
from audit.v06.confirm import h1 as H1
from audit.v06.confirm import package as PKG
from audit.v06.confirm import primary as PRIMARY
from audit.v06.confirm import report as REPORT
from audit.v06.confirm import results as RESULTS
from audit.v06.confirm import runlog as RUNLOG
from audit.v06.confirm import salt as SALT
from audit.v06.confirm.failure import Failure
from audit.v06.confirm.pipeline import N_FOLDS
from audit.v06.confirm.verdict import INVALID
from audit.v06.drawing import WORLD_M

__all__ = ["ENVIRONMENT_FIELDS", "ENVIRONMENT_KEYS", "EnvironmentProblem", "RUNTIME_KEYS", "RUNTIME_VARIABLES", "runtime_environment", "EXIT_CRASH", "EXIT_INTERRUPT", "EXIT_INVALID", "EXIT_OK", "Outcome", "REQUIRED_NUMPY", "REQUIRED_PYTHON", "ROOT", "build_parser", "bytecode_problem", "check_gitignore", "environment", "main", "repro_log_problem", "report_lines",
           "run_dev", "run_report", "run_reproduce", "run_test", "python_path_problem", "versions_problem"]

ROOT = Path(__file__).resolve().parents[3]
ENTRY = Path(__file__).resolve()
REQUIRED_PYTHON = (3, 14, 2)
REQUIRED_NUMPY = "2.4.1"
EXIT_OK, EXIT_INVALID, EXIT_CRASH, EXIT_INTERRUPT = 0, 5, 8, 130
REFUSAL_STAGE = {"started": "start marker", "versions": "versions"}
CHECK_STAGES = ("chain", "salt pre-check", "python path", "versions", "bytecode", "environment", "start marker", "platform", "published log", "receipt", "receipt record")


# ===================================================================================================== the pre-run version check (A60)
def versions_problem(python=None, numpy_version=None):
    """None if Python and NumPy are the pinned versions, else a sentence naming what was found. The arguments inject other versions (tests)."""
    python = tuple(sys.version_info[:3]) if python is None else tuple(python)
    numpy_version = np.__version__ if numpy_version is None else numpy_version
    if python != REQUIRED_PYTHON or numpy_version != REQUIRED_NUMPY:
        return (f"needs Python {'.'.join(map(str, REQUIRED_PYTHON))} and NumPy {REQUIRED_NUMPY}, found Python {'.'.join(map(str, python))} "
                f"and NumPy {numpy_version}")
    return None


def _os_version() -> str:
    if sys.platform == "win32":
        v = sys.getwindowsversion()
        return f"{v.major}.{v.minor}.{v.build}"
    return os.uname().release


_REAL = object()


def bytecode_problem(dont_write_bytecode=_REAL, pycache_prefix=_REAL):
    """None if `sys.dont_write_bytecode is True` and `sys.pycache_prefix is None`; otherwise a sentence (PREREG 8.10.5, "Bytecode", made exact by the
    author on 2026-12-07). The test is `is None`, not "empty": the empty string is not None, and while a prefix is set compiled files can be read from
    and written to the alternative cache. NOTE: `-B` does NOT stop existing `.pyc` files from being read, it only stops new ones from being written;
    the security chain is therefore, in this order: remove the existing `__pycache__` contents, pass the ignored-path check (the chain's clean tree), start
    Python with `-B`, verify these two values, and do not start if any check fails. The arguments inject other values (tests)."""
    dont = sys.dont_write_bytecode if dont_write_bytecode is _REAL else dont_write_bytecode
    prefix = sys.pycache_prefix if pycache_prefix is _REAL else pycache_prefix
    if dont is not True or prefix is not None:
        return "needs bytecode writing disabled (py -B) and no cache prefix"
    return None


def python_path_problem(environ=_REAL, path=_REAL, user_site=_REAL):
    """None if `PYTHONPATH` and `PYTHONHOME` are not set (an empty value counts as set) and no user site folder is on `sys.path`; otherwise a
    sentence (PREREG 8.10.5, "The module path"): a module there could take the place of one of the standard library. The interpreter's own
    site-packages stay. The arguments inject other values (tests)."""
    environ = os.environ if environ is _REAL else environ
    path = sys.path if path is _REAL else path
    user_site = site.getusersitepackages() if user_site is _REAL else user_site

    def canonical(folder) -> str:
        return os.path.normcase(os.path.abspath(folder))

    found = [name for name in ("PYTHONPATH", "PYTHONHOME") if name in environ]
    if user_site:
        top = canonical(user_site)
        found += ["a user site folder on sys.path" for entry in path if canonical(entry) == top or canonical(entry).startswith(top + os.sep)][:1]
    if found:
        return f"needs py -B -s from the repository root, found {', '.join(found)}"
    return None


class EnvironmentProblem(Exception):
    """The environment document cannot be produced or validated (a pre-run failure ENVIRONMENT, never a fallback)."""


def _read_cpu_features() -> dict:
    """`numpy._core._multiarray_umath.__cpu_features__` whole, as {name: bool} with the keys in sorted order (PREREG 8.12, the author's review): the NumPy
    version is exactly 2.4.1 immediately before the private attribute is read; a missing attribute, a value that is not a dict, a key that is not a string
    or a value that is not exactly a bool is an error."""
    if np.__version__ != REQUIRED_NUMPY:
        raise EnvironmentProblem(f"the NumPy version is {np.__version__}, not {REQUIRED_NUMPY}: the private cpu feature table is not read")
    try:
        features = np._core._multiarray_umath.__cpu_features__
    except AttributeError as exc:
        raise EnvironmentProblem("NumPy has no __cpu_features__ attribute") from exc
    if type(features) is not dict or not features:
        raise EnvironmentProblem("__cpu_features__ is not a non-empty dict")
    if any(type(k) is not str or type(v) is not bool for k, v in features.items()):
        raise EnvironmentProblem("__cpu_features__ holds a key that is not a string or a value that is not a bool")
    return {k: features[k] for k in sorted(features)}


RUNTIME_VARIABLES = ("OPENBLAS_NUM_THREADS", "OPENBLAS_DEFAULT_NUM_THREADS", "GOTO_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_CORETYPE")
RUNTIME_KEYS = ("variables", "openblas_corename", "openblas_config", "openblas_num_threads", "openblas_parallel")
OPENBLAS_PATTERN = "libscipy_openblas64_-*"


def runtime_environment(environ=None, libs_dir=None, loader=None) -> dict:
    """The `runtime_environment` object of ENVIRONMENT.json (PREREG 8.12, the author's addition): the five OpenBLAS and OpenMP variables of the process
    environment (a string, an empty one included, or None if not set) and four values read from the OpenBLAS library bundled with NumPy (the single file
    `libscipy_openblas64_-*` in the `numpy.libs` folder beside the package, opened with ctypes). No match, more than one match or a missing function is an
    error, never a fallback; `threadpoolctl` is not used. No other function records the process environment (`python_path_problem` only asks
    whether two names are set)."""
    environ = os.environ if environ is None else environ
    libs = Path(libs_dir) if libs_dir is not None else Path(np.__file__).resolve().parent.parent / "numpy.libs"
    matches = sorted(libs.glob(OPENBLAS_PATTERN)) if libs.is_dir() else []
    if len(matches) != 1:
        raise EnvironmentProblem(f"expected exactly one {OPENBLAS_PATTERN} in {libs}, found {len(matches)}")
    library = (loader or ctypes.CDLL)(str(matches[0]))

    def call(name, restype):
        try:
            function = getattr(library, name)
        except AttributeError as exc:
            raise EnvironmentProblem(f"the OpenBLAS library has no function {name}") from exc
        function.restype, function.argtypes = restype, []
        return function()

    def text(value, name):
        if not isinstance(value, bytes):
            raise EnvironmentProblem(f"{name} returned no string")
        return value.decode("utf-8")

    return {"variables": {name: environ.get(name) for name in RUNTIME_VARIABLES},
            "openblas_corename": text(call("scipy_openblas_get_corename64_", ctypes.c_char_p), "scipy_openblas_get_corename64_"),
            "openblas_config": text(call("scipy_openblas_get_config64_", ctypes.c_char_p), "scipy_openblas_get_config64_"),
            "openblas_num_threads": int(call("scipy_openblas_get_num_threads64_", ctypes.c_int)),
            "openblas_parallel": int(call("scipy_openblas_get_parallel64_", ctypes.c_int))}


def environment() -> dict:
    """The platform information of ENVIRONMENT.json (PREREG 8.12, "The run log, the receipt and the platform", 3a-3, revised): the eleven fields and the
    object `runtime_environment`. The eleven fields are strings, lists of strings or (cpu_features) an object of names and booleans, taken as the source
    returns them (no change of case, no trimming), none from a WMI query or an environment variable (so no `platform.platform()`,
    `platform.machine()`, `platform.processor()`, no `platform_version`, and these functions never read `os.environ`). `simd_dispatch` is NumPy's
    runtime dispatch selection in this build, not the CPU's capability; `cpu_features` is the CPU's capability as NumPy detects it (a private attribute
    of the pinned NumPy 2.4.1, see `_read_cpu_features`). Only `runtime_environment` records the state of environment variables, as such."""
    config = np.show_config(mode="dicts")
    blas = config["Build Dependencies"]["blas"]
    return {"os": sys.platform, "os_version": _os_version(), "architecture": sysconfig.get_platform(), "byteorder": sys.byteorder,
            "simd_dispatch": list(config["SIMD Extensions"]["found"]), "cpu_features": _read_cpu_features(),
            "python_implementation": sys.implementation.name, "python": "{}.{}.{}".format(*sys.version_info[:3]), "python_build": sys.version,
            "numpy": np.__version__, "blas": f"{blas['name']} {blas['version']}", "runtime_environment": runtime_environment()}


ENVIRONMENT_FIELDS = ("os", "os_version", "architecture", "byteorder", "simd_dispatch", "cpu_features", "python_implementation", "python", "python_build",
                      "numpy", "blas")  # the eleven fields; the document has the twelfth key `runtime_environment` besides them
ENVIRONMENT_KEYS = ENVIRONMENT_FIELDS + ("runtime_environment",)


# ===================================================================================================== results of a command
@dataclass
class Outcome:
    exit_status: int
    lines: list  # what the command prints (stdout)
    messages: list = field(default_factory=list)  # what it prints on stderr
    run_dir: Path | None = None
    manifest_sha256: str | None = None


@dataclass
class _State:
    """What the callbacks of the runner saw (structural only)."""

    started: bool = False
    info: object = None  # runner.StartInfo
    table: object = None  # the SeedTable, once derived
    statuses: list = field(default_factory=list)  # [(attempt, status, world hash, encoding hash)]
    environment: dict | None = None  # ENVIRONMENT.json: computed and validated ONCE among the pre-run checks; the package records exactly this
    start_write_failed: bool = False  # the write of the start event failed or was interrupted and its line does not stand in the log


class _Refusal(Exception):
    """A pre-run refusal raised inside a callback: carries the code and stage of the invalid-run report."""

    def __init__(self, code: str, stage: str):
        super().__init__(code)
        self.failure = Failure(code, stage)


def _invalid_report(failure: Failure, attempts=None) -> list:
    return REPORT.lines(INVALID, PRIMARY.report_data(PRIMARY.invalid_result(attempts, failure)))


def _attempts_stub(statuses: list, n_required: int, max_attempts: int):
    """An AttemptsResult holding only the structural counters (no world, no label), for the report of a crash."""
    records = tuple(AT.AttemptRecord(a, s, world_hash=w or "", encoding_hash=e or "") for a, s, w, e in statuses)
    selected = tuple(a for a, s, _, _ in statuses if s == "eligible")
    return AT.AttemptsResult(records, selected, (), n_required, max_attempts)


def _counters(statuses: list) -> dict:
    return {s: sum(1 for _, st, _, _ in statuses if st == s) for s in AT.STATUSES} | {"attempts": len(statuses)}


# ===================================================================================================== the run package
def _location(exc: BaseException) -> str:
    tb = exc.__traceback__
    last = None
    while tb is not None:
        last = tb
        tb = tb.tb_next
    if last is None:
        return "unknown"
    return f"{last.tb_frame.f_globals.get('__name__', '?')}:{last.tb_frame.f_code.co_name}:{last.tb_lineno}"


def _utf8_lines(lines: list) -> bytes:
    return ("\n".join(lines) + "\n").encode("utf-8")


def _json_file(doc) -> bytes:
    return PKG.canonical_bytes(doc)


def _prr_files(result, table, crit) -> dict:
    """The files of the post-run recomputation of a successful run: `F3_INPUTS/...` first, then `RESULTS.json` with the SHA-256 of the bytes of
    `F3_INPUTS/MANIFEST.json` (part 3c-2 B). `crit`: the critical value the command was given (None: the pinned one). Any exception (a refused input, a
    consistency mismatch) propagates to the caller, which turns it into the crash path."""
    used = H1.T_CRIT_29 if crit is None else crit
    f6_ok = bool(result.f6.ok)
    inputs = F3.build_inputs(result, table, used, f6_ok)
    results = RESULTS.build_results(result, used, PKG.sha256_hex(inputs[f"{F3.DIR}/MANIFEST.json"]))
    return {**inputs, "RESULTS.json": _json_file(results)}


def _further_error(run) -> str | None:
    """The type of the error that withheld the further analyses or the interpretation of `run`, or None."""
    if run is None:
        return None
    return getattr(run, "further_error", None) or getattr(getattr(run.result, "further", None), "error", None)


def _package_files(kind: str, state: _State, lines: list, outcome, failure, exit_status: int, n_required: int, max_attempts: int,
                   log_bytes: bytes | None, prr: dict | None = None, further_error: str | None = None) -> dict:
    table = state.table
    worlds = []
    for a, s, w, e in state.statuses:
        worlds.append({"attempt": a, "encoding_sha256": e or None, "encoding_seed": None if table is None else table.encoding(a),
                       "split_seed": None if table is None else table.split(a), "status": s, "world_sha256": w or None,
                       "world_seed": None if table is None else table.world(a)})
    status = {"counters": _counters(state.statuses), "exit_status": exit_status, "failure": None, "further_error": further_error,
              "max_attempts": max_attempts, "n_required": n_required, "outcome": outcome, "package": kind}
    if failure is not None:
        status["failure"] = {"attempt": failure.attempt, "code": failure.code, "fold": failure.fold, "location": getattr(failure, "location", None),
                             "stage": failure.stage}
    files = {"REPORT.txt": _utf8_lines(lines), "RUN_STATUS.json": _json_file(status), "WORLDS.json": _json_file(worlds),
             "ENVIRONMENT.json": _json_file(state.environment)}
    if log_bytes is not None:  # a failure package keeps the run log; a successful run's package is recomputable and holds no time
        files["RUN_LOG.jsonl"] = log_bytes
    if prr:
        if kind != "run":
            raise ValueError("a failure package never holds the files of the post-run recomputation")
        files.update(prr)
    return files


def _manifest(kind: str, state: _State, files: dict, n_required: int, max_attempts: int) -> bytes:
    info = state.info
    configuration = {"entry": "audit/v06/confirm/run_v06.py", "max_attempts": max_attempts, "n_folds": N_FOLDS, "n_required": n_required,
                     "required_numpy": REQUIRED_NUMPY, "required_python": ".".join(map(str, REQUIRED_PYTHON)), "world_m": WORLD_M}
    checks = [{"name": "python_path", "passed": True}, {"name": "versions", "passed": True}, {"name": "bytecode", "passed": True}, {"name": "environment", "passed": True}, {"name": "chain", "passed": True}, {"name": "salt_precheck", "passed": True},
              {"name": "seeds", "passed": state.table is not None}]
    return PKG.build_manifest(kind, files, code_commit=info.freeze_commit, salt_commit=info.salt_commit, core=info.core,
                              salt_digest=info.salt_digest, seed_table=None if state.table is None else state.table.records,
                              configuration=configuration, checks=checks)


# ===================================================================================================== the GITIGNORE pre-run check (3a-1)
def check_gitignore(repo: Path, freeze_commit: str, mode: str = "test", *, run_git=subprocess.run) -> None:
    """The mechanical confirmation that the run log is git-ignored and that this was frozen (PREREG 8.12, "The run log, the receipt and the platform",
    3a-1): (i) `git show <freeze commit>:.gitignore` holds the line `run/v06/RUN_LOG.jsonl` exactly (a line match on LF line ends); (ii) `.gitignore` is
    unchanged between the freeze commit and HEAD (`git diff --quiet` succeeds); (iii) `git check-ignore -q run/v06/RUN_LOG.jsonl` succeeds. In mode
    "reproduce" only (i) and (ii) apply: there the log is a tracked file. A failed condition or any error of git (fail-closed) raises `_Refusal`
    (code GITIGNORE, stage "chain"): a pre-run failure, so no start and no package."""

    def git(*args):
        try:
            return run_git(["git", *args], cwd=repo, capture_output=True)
        except Exception as exc:  # noqa: BLE001  fail closed: a subprocess that cannot run is a failed check
            raise _Refusal("GITIGNORE", "chain") from exc

    shown = git("show", f"{freeze_commit}:.gitignore")
    if shown.returncode != 0 or RUNLOG.LOG_REL.encode("ascii") not in shown.stdout.split(b"\n"):
        raise _Refusal("GITIGNORE", "chain")
    if git("diff", "--quiet", freeze_commit, "HEAD", "--", ".gitignore").returncode != 0:
        raise _Refusal("GITIGNORE", "chain")
    if mode == "test" and git("check-ignore", "-q", RUNLOG.LOG_REL).returncode != 0:
        raise _Refusal("GITIGNORE", "chain")


def _git_tracks(repo: Path, rel: str) -> bool:
    try:
        return subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=repo, capture_output=True).returncode == 0
    except OSError:
        return False


# ===================================================================================================== the execution shared by test and reproduce
@dataclass
class _Execution:
    state: _State
    run: object | None = None  # runner.RunResult
    crash: BaseException | None = None


def _execute(repo: Path, mode: str, log: RUNLOG.RunLog, *, runner, hooks, n_required, max_attempts, crit, entry, run_root: str,
             gitignore=None, environment_doc=None) -> _Execution:
    """Call the runner with the callbacks. The start is recorded in `on_start`, which the runner calls when every pre-run check of the chain
    and the SALT pre-check has passed and BEFORE the first seed is derived. Any exception (KeyboardInterrupt included) ends here as `crash`."""
    state = _State(environment=environment_doc)
    gitignore = gitignore or check_gitignore

    def on_start(info):
        gitignore(repo, info.freeze_commit, mode)  # 3a-1: before the checks are logged as passed and before the start event
        digest_dir = Path(repo) / run_root / PKG.run_dir_name(info.salt_digest)
        if mode == "test":
            if log.started(info.salt_digest) or digest_dir.exists():
                raise _Refusal("RUN_STARTED", REFUSAL_STAGE["started"])
        log.append({"event": "check", "check": "chain", "passed": True, "mode": mode, "head": info.head, "public_main": info.public_main,
                    "n_public_refs": info.n_public_refs})
        log.append({"event": "check", "check": "salt_precheck", "passed": True, "mode": mode})
        try:
            log.append({"event": "started" if mode == "test" else "reproduce", "mode": mode, "salt_digest": info.salt_digest})
            state.started, state.info = True, info  # from here on the failure-package rule applies
        except BaseException:  # noqa: BLE001  raised again; PREREG 8 step 12, "The edge of the start": the log decides
            if mode == "test":
                if log.holds_start(info.salt_digest):
                    state.started, state.info = True, info
                else:
                    state.start_write_failed = True
            raise

    def on_seeds(table):
        state.table = table
        log.append({"event": "seeds", "n_seeds": len(table.records)})

    def progress(attempt, status, world_hash, encoding_hash):
        state.statuses.append((attempt, status, world_hash, encoding_hash))
        log.append({"event": "attempt", "attempt": attempt, "status": status})

    ex = _Execution(state)
    try:
        ex.run = runner(repo, entry=entry, mode=mode, hooks=hooks, n_required=n_required, max_attempts=max_attempts, crit=crit,
                        on_start=on_start, on_seeds=on_seeds, progress=progress)
    except BaseException as exc:  # noqa: BLE001  KeyboardInterrupt included: PREREG 8.12
        ex.crash = exc
    return ex


def _default_runner():
    from audit.v06.confirm import runner as RUNNER  # the only importer of the seal; imported only by test and reproduce

    return RUNNER.confirmatory_run


def _compute_environment(current_environment=None) -> dict:
    """The whole ENVIRONMENT.json document, computed once and validated: the eleven fields and `runtime_environment` have exactly their keys. Any
    error is an EnvironmentProblem (a pre-run failure ENVIRONMENT)."""
    try:
        doc = (current_environment or environment)()
    except EnvironmentProblem:
        raise
    except Exception as exc:  # noqa: BLE001  any failure to read the platform is a failed pre-run check, never a crash after the start
        raise EnvironmentProblem(f"{type(exc).__name__} while reading the platform") from exc
    if not isinstance(doc, dict) or sorted(doc) != sorted(ENVIRONMENT_KEYS):
        raise EnvironmentProblem("the environment document does not hold exactly its twelve keys")
    runtime = doc["runtime_environment"]
    if not isinstance(runtime, dict) or sorted(runtime) != sorted(RUNTIME_KEYS) or sorted(runtime["variables"]) != sorted(RUNTIME_VARIABLES):
        raise EnvironmentProblem("runtime_environment does not hold exactly its keys")
    return doc


def _pre_run_failure(log: RUNLOG.RunLog, mode: str, failure: Failure, exit_status: int = EXIT_REFUSED) -> Outcome:
    """A pre-run check failed before the start: the invalid-run report (counters "not yet evaluated"), the run log, nothing else."""
    lines = _invalid_report(failure)
    messages = ["refusing: a pre-run check failed; nothing confirmatory was computed and no label was read"]
    try:
        if failure.stage in CHECK_STAGES:
            log.append({"event": "check", "check": failure.stage.replace(" ", "_").replace("-", "_"), "passed": False, "code": failure.code, "mode": mode})
        log.append({"event": "pre_run_failure", "code": failure.code, "stage": failure.stage, "mode": mode, "exit_status": exit_status})
    except RUNLOG.RunLogError:
        messages.append("the failed check could not be recorded in the run log")
    return Outcome(exit_status, lines, messages)


def _log_quietly(log: RUNLOG.RunLog, event: dict) -> None:
    """After the start the package must be written even if the log can no longer be (a log failure is not a reason to lose the package)."""
    try:
        log.append(event)
    except RUNLOG.RunLogError:
        pass


def _failure_of(ex: _Execution, n_required: int, max_attempts: int) -> tuple:
    """(Failure with its location, exit status, lines of the invalid-run report) of an execution that started and failed."""
    state = ex.state
    stub = _attempts_stub(state.statuses, n_required, max_attempts) if state.statuses else None
    if ex.crash is not None:
        interrupted = isinstance(ex.crash, KeyboardInterrupt)
        code = "INTERRUPT" if interrupted else f"CRASH_{type(ex.crash).__name__}"
        failure = _LocatedFailure(code, "execution", None, None, _location(ex.crash))
        return failure, (EXIT_INTERRUPT if interrupted else EXIT_CRASH), _invalid_report(failure, stub)
    result = ex.run.result
    failure = result.failure
    located = _LocatedFailure(failure.code, failure.stage, failure.attempt, failure.fold, None)
    return located, EXIT_INVALID, list(ex.run.lines)


@dataclass(frozen=True)
class _LocatedFailure(Failure):
    location: str | None = None


# ===================================================================================================== test
def run_test(repo: Path = ROOT, *, hooks=None, n_required: int = AT.N_REQUIRED, max_attempts: int = AT.MAX_ATTEMPTS, crit=None,
             entry: Path | None = None, log: RUNLOG.RunLog | None = None, runner=None, versions: tuple = (None, None),
             run_root: str = PKG.RUN_ROOT, gitignore=None, bytecode: tuple | None = None, current_environment=None,
             python_path: tuple | None = None) -> Outcome:
    """The confirmatory run (PREREG 8 steps 11 and 12). `runner`, `hooks`, `n_required`, `max_attempts`, `crit`, `versions`, `bytecode`
    (`sys.dont_write_bytecode` and `sys.pycache_prefix` as injected values), `python_path` (the environment, `sys.path` and the user site folder
    as injected values), `log` and `gitignore` (the GITIGNORE check) inject the pieces a test
    replaces; the command line passes none of them."""
    repo = Path(repo)
    entry = ENTRY if entry is None else Path(entry)
    try:
        log = log or RUNLOG.RunLog(RUNLOG.default_log_path(repo))
        if python_path_problem(*(python_path or ())) is not None:
            return _pre_run_failure(log, "test", Failure("PYTHON_PATH", "python path"))
        log.append({"event": "check", "check": "python_path", "passed": True, "mode": "test"})
        problem = versions_problem(*versions)
        if problem is not None:
            return _pre_run_failure(log, "test", Failure("VERSIONS", "versions"))
        log.append({"event": "check", "check": "versions", "passed": True, "mode": "test"})
        if bytecode_problem(*(bytecode or ())) is not None:
            return _pre_run_failure(log, "test", Failure("BYTECODE", "bytecode"))
        log.append({"event": "check", "check": "bytecode", "passed": True, "mode": "test"})
        try:
            environment_doc = _compute_environment(current_environment)  # once, before the start (3a-3)
        except EnvironmentProblem:
            return _pre_run_failure(log, "test", Failure("ENVIRONMENT", "environment"))
        log.append({"event": "check", "check": "environment", "passed": True, "mode": "test"})
        if _already_started(repo, log, run_root):
            return _pre_run_failure(log, "test", Failure("RUN_STARTED", "start marker"))
    except (RUNLOG.RunLogError, OSError) as exc:  # a log that cannot be read or written: the start cannot be recorded, so nothing starts
        return Outcome(EXIT_REFUSED, _invalid_report(Failure("RUN_LOG", "run log")), [f"refusing: {type(exc).__name__}: the run log is unusable"])
    runner = runner or _default_runner()
    ex = _execute(repo, "test", log, runner=runner, hooks=hooks, n_required=n_required, max_attempts=max_attempts, crit=crit, entry=entry,
                  run_root=run_root, gitignore=gitignore, environment_doc=environment_doc)
    state = ex.state
    if not state.started:  # a pre-run check failed (or the run was interrupted before the start): no package
        if state.start_write_failed:  # the edge of the start: the line does not stand in the log, so this is a failed pre-run check
            status = EXIT_INTERRUPT if isinstance(ex.crash, KeyboardInterrupt) else EXIT_REFUSED
            return _pre_run_failure(log, "test", Failure(f"PRERUN_{type(ex.crash).__name__}", "pre-run checks"), status)
        if isinstance(ex.crash, KeyboardInterrupt):
            _log_quietly(log, {"event": "interrupted_before_start", "mode": "test"})
            return Outcome(EXIT_INTERRUPT, [], ["interrupted before the start of execution: nothing was computed"])
        if isinstance(ex.crash, _Refusal):
            return _pre_run_failure(log, "test", ex.crash.failure)
        if ex.crash is not None:
            return _pre_run_failure(log, "test", Failure(f"PRERUN_{type(ex.crash).__name__}", "pre-run checks"))
        failure = ex.run.result.failure
        return _pre_run_failure(log, "test", failure)
    # the start was recorded: from here on every outcome but a valid report leaves a failure package
    if ex.crash is None and ex.run.result.outcome != INVALID:  # the whole package is built here: an exception is a crash (failure package, exit 8)
        try:
            prr = _prr_files(ex.run.result, state.table, crit)
            files = _package_files("run", state, list(ex.run.lines), ex.run.result.outcome, None, EXIT_OK, n_required, max_attempts, None, prr,
                                   _further_error(ex.run))
            manifest = _manifest("run", state, files, n_required, max_attempts)
        except BaseException as exc:  # noqa: BLE001  as in `_execute`: KeyboardInterrupt included
            ex.crash = exc
        else:
            return _write_package(repo, log, state, "run", files, manifest, EXIT_OK, run_root)
    try:  # the failure package, built whole before anything of it is written
        failure, exit_status, lines = _failure_of(ex, n_required, max_attempts)
        _log_quietly(log, {"event": "failure", "code": failure.code, "stage": failure.stage, "attempt": failure.attempt, "fold": failure.fold,
                           "exit_status": exit_status, "location": failure.location})
        try:
            log_bytes = log.path.read_bytes()
        except OSError:
            log_bytes = b""
        files = _package_files("failure", state, lines, None, failure, exit_status, n_required, max_attempts, log_bytes,
                               further_error=_further_error(ex.run))
        manifest = _manifest("failure", state, files, n_required, max_attempts)
    except BaseException as exc:  # noqa: BLE001  no package then: the log says so, without a hash
        return _package_write_failure(log, exc, f"the failure package could not be built: {type(exc).__name__}; no package was written")
    return _write_package(repo, log, state, "failure", files, manifest, exit_status, run_root)


def _already_started(repo: Path, log: RUNLOG.RunLog, run_root: str) -> bool:
    """The started marker before the chain check: a started event of the salt in SALT.json, or a run directory of it (PREREG 8.12). The salt
    is read only to key the marker; an unreadable SALT.json is left to the chain check."""
    try:
        doc = json.loads((Path(repo) / "run/v06/SALT.json").read_text(encoding="utf-8"))
        digest = SALT.digest(doc["salt"])
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return log.started(digest) or (Path(repo) / run_root / PKG.run_dir_name(digest)).exists()


def _package_write_failure(log: RUNLOG.RunLog, exc: BaseException, message: str, manifest_sha256: str | None = None) -> Outcome:
    """A package that was not written completely (or, without a hash, not even built): `failure` PACKAGE_WRITE in the log if it can still take it,
    no stdout line, exit status 130 for a KeyboardInterrupt and 8 otherwise."""
    status = EXIT_INTERRUPT if isinstance(exc, KeyboardInterrupt) else EXIT_CRASH
    event = {"event": "failure", "code": "PACKAGE_WRITE", "stage": "package", "exit_status": status, "exception_type": type(exc).__name__}
    if manifest_sha256 is not None:
        event["manifest_sha256"] = manifest_sha256
    _log_quietly(log, event)
    return Outcome(status, [], [message])


def _write_package(repo, log, state, kind, files, manifest, exit_status, run_root) -> Outcome:
    """Write the built package (PREREG 8 step 12, "Writing the run package"). The output lines are returned only after `written` is in the log."""
    run_dir = Path(repo) / run_root / PKG.run_dir_name(state.info.salt_digest)
    digest = PKG.sha256_hex(manifest)

    def package_started():  # the manifest is on disk, no other file yet
        event = {"event": "package_started", "outcome_kind": kind, "manifest_sha256": digest, "n_files": len(files) + 1}
        if kind == "run":
            log.append(event)  # a log that cannot take it stops the writing: no file that states a result is written without it
        else:
            _log_quietly(log, event)  # a failure package holds no result and is evidence: it is written on

    try:
        written = PKG.write_package(run_dir, files, manifest, after_manifest=package_started)
        log.append({"event": "written", "outcome_kind": kind, "manifest_sha256": digest, "n_files": len(written)})
    except BaseException as exc:  # noqa: BLE001  KeyboardInterrupt included: an incomplete package, not raised again
        return _package_write_failure(log, exc, f"the package could not be written completely: {type(exc).__name__}", digest)
    out_lines = [str(p) for p in written[:-1]] + [f"{written[-1]}  sha256 {digest}"]
    return Outcome(exit_status, out_lines, [], run_dir, digest)


# ===================================================================================================== reproduce
def _recorded_dir(repo: Path, run_dir: Path | None, run_root: str) -> Path:
    if run_dir is not None:
        return Path(run_dir)
    found = sorted(p for p in (Path(repo) / run_root).glob("run-*") if p.is_dir())
    if len(found) != 1:
        raise PKG.PackageProblem(f"expected exactly one run directory under {run_root}, found {len(found)}")
    return found[0]


def _platform_differences(recorded, current, path: str = "") -> list:
    """The key paths where the two environment documents differ (type-exactly, N1), each with the recorded and the current value."""
    if isinstance(recorded, dict) and isinstance(current, dict):
        out = []
        for key in sorted(set(recorded) | set(current)):
            here = f"{path}.{key}" if path else str(key)
            if key not in recorded or key not in current:
                out.append(f"{here}: recorded {recorded.get(key)!r}, current {current.get(key)!r}")
            else:
                out += _platform_differences(recorded[key], current[key], here)
        return out
    return [] if SALT.strict_equal(recorded, current) else [f"{path or '<document>'}: recorded {recorded!r}, current {current!r}"]


def repro_log_problem(repo: Path, path) -> str | None:
    """Why `path` cannot be the reproduce log, or None (PREREG 8.10.5, "Scope": the author's additions and the designer's mechanics). In this order:
    (1) the parent folder exists and is resolved with symbolic links and junctions followed (`resolve(strict=True)`), the file name is joined to it and is
    neither `.` nor `..` and holds no separator; (2) neither the resolved parent nor any of its ancestors is the repository root, compared with
    `os.path.samefile` (never as text, so a `subst` drive or a junction is caught too); (3) if the file exists it is a regular file (not a symbolic link,
    not a reparse point), has a single hard link and is not, by `os.path.samefile`, a `RUN_LOG.jsonl`, `RECEIPT.json` or `RUN_MANIFEST.json` under
    `run/v06/` or `run/v06/SALT.json`; (4) the log is only appended to (`RunLog.append`), never truncated. Any failure (any error of the file system
    too) is a usage refusal, before anything is computed."""
    if path is None:
        return "reproduce needs --repro-log PATH, a run log outside the repository"
    try:
        head, name = os.path.split(os.fspath(path))
        if name in ("", ".", "..") or "/" in name or "\\" in name or os.sep in name:
            return f"the file name of the reproduce log is not a file name: {name!r}"
        parent = Path(head or ".").resolve(strict=True)
        if not parent.is_dir():
            return f"the folder of the reproduce log is not a folder: {parent}"
        for ancestor in (parent, *parent.parents):
            if os.path.samefile(ancestor, repo):
                return "the reproduce log must be outside the repository"
        target = parent / name
        if os.path.lexists(target):
            info = os.lstat(target)
            if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
                return "the reproduce log exists and is not a regular file (a link or a reparse point)"
            if info.st_nlink != 1:
                return "the reproduce log exists with more than one hard link"
            base = Path(repo) / PKG.RUN_ROOT
            protected = [base / "SALT.json"]
            for protected_name in ("RUN_LOG.jsonl", "RECEIPT.json", "RUN_MANIFEST.json"):
                protected += list(base.rglob(protected_name))
            if any(f.exists() and os.path.samefile(target, f) for f in protected):
                return "the reproduce log is a file of the run (a log, a receipt, a manifest or the salt)"
    except OSError as exc:
        return f"the reproduce log path cannot be checked ({type(exc).__name__})"
    return None


def run_reproduce(repo: Path = ROOT, *, hooks=None, n_required: int = AT.N_REQUIRED, max_attempts: int = AT.MAX_ATTEMPTS, crit=None,
                  entry: Path | None = None, log: RUNLOG.RunLog | None = None, runner=None, versions: tuple = (None, None),
                  run_dir: Path | None = None, run_root: str = PKG.RUN_ROOT, gitignore=None, current_environment=None,
                  is_tracked=None, bytecode: tuple | None = None, python_path: tuple | None = None) -> Outcome:
    """PREREG 8.10 step 8 and 8.12 ("The run log, the receipt and the platform"). `log` is REQUIRED: the reproduce log (`--repro-log`), a file outside
    the repository whose folder exists (otherwise EXIT_USAGE: an invalid argument, not a state of the repository; nothing can be recorded yet). In this
    order, each before any recomputation: PYTHON_PATH, the versions and BYTECODE; the recorded package, recomputed from its files, and its receipt (required); the
    platform (3a-3: the recorded ENVIRONMENT.json equals the current `environment()` type-exactly, else PLATFORM); the published run log (readable,
    tracked, sequence 1 to n, one `started` for the salt digest, a later `written` of the recorded manifest hash, else RUN_LOG_PUBLISHED); then the
    chain check in mode "reproduce" (with GITIGNORE (i) and (ii)) inside the runner; then the run recomputed in memory and its manifest compared byte
    for byte with the recorded one. It writes nothing inside the repository, only events of its own to `log`. `current_environment`, `is_tracked`,
    `python_path`, `bytecode` and `versions` inject the platform, the git-tracking test and the interpreter state."""
    repo = Path(repo)
    entry = ENTRY if entry is None else Path(entry)
    published = Path(repo) / run_root / RUNLOG.LOG_NAME
    problem = repro_log_problem(repo, None if log is None else log.path)
    if problem is not None:
        return Outcome(EXIT_USAGE, [], [f"usage: {problem}"])
    try:
        if python_path_problem(*(python_path or ())) is not None:
            return _pre_run_failure(log, "reproduce", Failure("PYTHON_PATH", "python path"), EXIT_REFUSED)
        problem = versions_problem(*versions)
        if problem is not None:
            return _pre_run_failure(log, "reproduce", Failure("VERSIONS", "versions"), EXIT_REFUSED)
        if bytecode_problem(*(bytecode or ())) is not None:
            return _pre_run_failure(log, "reproduce", Failure("BYTECODE", "bytecode"), EXIT_REFUSED)
        try:
            environment_doc = _compute_environment(current_environment)  # once, before the start
        except EnvironmentProblem:
            return _pre_run_failure(log, "reproduce", Failure("ENVIRONMENT", "environment"), EXIT_REFUSED)
        recorded = _recorded_dir(repo, run_dir, run_root)
        doc, _, recorded_sha = PKG.recompute_manifest(recorded)
        if doc["package"] != "run":
            raise PKG.PackageProblem("the recorded package is a failure package: a failed attempt is preserved, never reproduced")
        receipt_doc = PKG.check_receipt(recorded, recorded_sha)  # required here, not only in `report`
        env_recorded = json.loads((recorded / "ENVIRONMENT.json").read_bytes().decode("utf-8"))
    except (PKG.PackageProblem, RUNLOG.RunLogError, OSError, ValueError, KeyError) as exc:
        return Outcome(EXIT_REFUSED, [], [f"refusing: {exc}"])
    try:
        check_receipt_record(recorded, receipt_doc, repo=repo, is_tracked=is_tracked)
    except (PKG.PackageProblem, RUNLOG.RunLogError, OSError, ValueError) as exc:
        out = _pre_run_failure(log, "reproduce", Failure("RECEIPT_RECORD", "receipt record"))
        return Outcome(EXIT_REFUSED, out.lines, [f"refusing: {exc}"])
    differences = _platform_differences(env_recorded, environment_doc)
    if differences:
        out = _pre_run_failure(log, "reproduce", Failure("PLATFORM", "platform"))
        return Outcome(EXIT_REFUSED, out.lines, ["refusing: the recorded platform differs from the current one:"] + [f"  {d}" for d in differences])
    try:
        tracked = (is_tracked or _git_tracks)(repo, f"{run_root}/{RUNLOG.LOG_NAME}")
        if not tracked:
            raise RUNLOG.RunLogError("the published run log is not tracked by git")
        RUNLOG.check_published(RUNLOG.RunLog(published), doc["salt_digest"], recorded_sha)
    except RUNLOG.RunLogError as exc:
        out = _pre_run_failure(log, "reproduce", Failure("RUN_LOG_PUBLISHED", "published log"))
        return Outcome(EXIT_REFUSED, out.lines, [f"refusing: {exc}"])
    runner = runner or _default_runner()
    ex = _execute(repo, "reproduce", log, runner=runner, hooks=hooks, n_required=n_required, max_attempts=max_attempts, crit=crit, entry=entry,
                  run_root=run_root, gitignore=gitignore, environment_doc=environment_doc)
    state = ex.state
    if not state.started:
        if isinstance(ex.crash, KeyboardInterrupt):
            _log_quietly(log, {"event": "interrupted_before_start", "mode": "reproduce"})
            return Outcome(EXIT_INTERRUPT, [], ["interrupted before the start of the recomputation"])
        if ex.crash is not None:
            failure = ex.crash.failure if isinstance(ex.crash, _Refusal) else Failure(f"PRERUN_{type(ex.crash).__name__}", "pre-run checks")
        else:
            failure = ex.run.result.failure
        return _pre_run_failure(log, "reproduce", failure)
    if ex.crash is not None or ex.run.result.outcome == INVALID:
        return Outcome(EXIT_REPRO, [f"{recorded / PKG.MANIFEST_NAME}  sha256 {recorded_sha}", "NOT REPRODUCED: the recomputation did not give a valid run"])
    try:
        prr = _prr_files(ex.run.result, state.table, crit)  # the post-run recomputation files are rebuilt too
    except Exception as exc:  # noqa: BLE001  a recomputation that cannot build them is not a reproduction
        return Outcome(EXIT_REPRO, [f"{recorded / PKG.MANIFEST_NAME}  sha256 {recorded_sha}",
                                    f"NOT REPRODUCED: the post-run recomputation files could not be built ({type(exc).__name__})"])
    files = _package_files("run", state, list(ex.run.lines), ex.run.result.outcome, None, EXIT_OK, n_required, max_attempts, None, prr,
                           _further_error(ex.run))
    manifest = _manifest("run", state, files, n_required, max_attempts)
    again = PKG.sha256_hex(manifest)
    same = manifest == (recorded / PKG.MANIFEST_NAME).read_bytes()
    lines = [f"{recorded / PKG.MANIFEST_NAME}  sha256 {recorded_sha}", f"recomputed manifest  sha256 {again}",
             "REPRODUCED: byte-identical" if same else "NOT REPRODUCED: the manifests differ"]
    return Outcome(EXIT_OK if same else EXIT_REPRO, lines, [], recorded, again)


# ===================================================================================================== report
def check_receipt_record(run_dir: Path, receipt: dict, *, repo: Path | None = None, is_tracked=None) -> dict:
    """The receipt record and the run log beside the run directory (PREREG 8.12, "The run log at receipt"; both in `run_dir.parent`): the record is valid
    and agrees with `receipt` in its shared fields (`package.check_record`), the log has the recorded prefix and well-formed additions
    (`runlog.check_receipt_prefix`). With `repo` (reproduce) both files must also be tracked by git. PackageProblem or RunLogError otherwise."""
    run_dir = Path(run_dir)
    record_path = run_dir.parent / PKG.RECORD_NAME
    log_path = run_dir.parent / RUNLOG.LOG_NAME
    record = PKG.check_record(record_path, receipt)
    RUNLOG.check_receipt_prefix(log_path, record["run_log_sha256"], record["run_log_byte_length"])
    if repo is not None:
        for path in (record_path, log_path):
            try:
                rel = path.resolve().relative_to(Path(repo).resolve()).as_posix()
            except (ValueError, OSError) as exc:
                raise PKG.PackageProblem(f"{path.name} is not inside the repository") from exc
            if not (is_tracked or _git_tracks)(Path(repo), rel):
                raise PKG.PackageProblem(f"{path.name} is not tracked by git")
    return record


def report_lines(run_dir: Path) -> list:
    """The lines of REPORT.txt of a verified package with a matching receipt, receipt record and run log (PREREG 8.12, "The mechanics"). In this order:
    the package recomputed, RECEIPT.json, the record, the run log prefix and additions, the `written` event of the recomputed hash after the start of
    the attempt (PREREG 8 step 12, "Writing the run package"). PackageProblem or RunLogError otherwise; the report is never printed on a mismatch."""
    run_dir = Path(run_dir)
    doc, digest = PKG.verify_package(run_dir)
    receipt = PKG.check_receipt(run_dir, digest)
    check_receipt_record(run_dir, receipt)
    RUNLOG.check_written(RUNLOG.RunLog(run_dir.parent / RUNLOG.LOG_NAME), doc.get("salt_digest"), digest)
    text = (run_dir / "REPORT.txt").read_bytes().decode("utf-8")
    return text.rstrip("\n").split("\n")


def run_report(repo: Path = ROOT, *, run_dir: Path | None = None, run_root: str = PKG.RUN_ROOT) -> Outcome:
    try:
        return Outcome(EXIT_OK, report_lines(_recorded_dir(repo, run_dir, run_root)))
    except (PKG.PackageProblem, RUNLOG.RunLogError, OSError, ValueError) as exc:
        return Outcome(EXIT_REFUSED, [], [f"refusing: {exc}"])


# ===================================================================================================== dev
def run_dev(n: int, out: Path | None = None, *, versions: tuple = (None, None), root: Path = ROOT, hooks=None, log=None) -> Outcome:
    problem = versions_problem(*versions)
    if problem is not None:
        return Outcome(EXIT_REFUSED, [], [f"refusing: {problem}"])
    doc = DEV.dev_document(n, hooks=hooks, log=log)
    lines = DEV.dev_lines(doc)  # validates against the allowlist before anything is printed
    if out is not None:
        lines.append(f"wrote {DEV.write_document(doc, out, root)}")
    return Outcome(EXIT_OK, lines)


# ===================================================================================================== main
MODES = ("test", "report", "reproduce", "dev")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="py -m audit.v06.confirm.run_v06", description=__doc__.split("\n\n")[0])
    ap.add_argument("mode", choices=MODES)
    ap.add_argument("--run-dir", type=Path, default=None, help="report only: the run directory (default: the one under run/v06)")
    ap.add_argument("--n", type=int, default=4, help="dev only: the number of valid development worlds")
    ap.add_argument("--out", type=Path, default=None, help="dev only: a .json file outside prereg/ and run/")
    ap.add_argument("--repro-log", type=str, default=None, help="reproduce only (required there): the run log of its own events, outside the repository")
    return ap


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.run_dir is not None and args.mode != "report" or (args.mode != "dev" and (args.out is not None or args.n != 4)):
        print("--run-dir is for report only; --n and --out are for dev only", file=sys.stderr)
        return EXIT_USAGE
    if args.repro_log is not None and args.mode != "reproduce":
        print("--repro-log is for reproduce only", file=sys.stderr)
        return EXIT_USAGE
    if args.mode == "reproduce":
        problem = repro_log_problem(ROOT, args.repro_log)
        if problem is not None:
            print(f"usage: {problem}", file=sys.stderr)
            return EXIT_USAGE
    if args.mode == "dev" and args.n < 1:
        print("dev needs --n >= 1", file=sys.stderr)
        return EXIT_USAGE
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    t0 = time.perf_counter()
    progress = lambda msg: print(f"[{time.perf_counter() - t0:7.1f} s] {msg}", file=sys.stderr, flush=True)  # noqa: E731
    if args.mode == "dev":
        out = run_dev(args.n, args.out, log=progress)
    elif args.mode == "report":
        out = run_report(ROOT, run_dir=args.run_dir)
    elif args.mode == "reproduce":
        out = run_reproduce(ROOT, log=RUNLOG.RunLog(Path(args.repro_log)))
    else:
        out = run_test(ROOT)
    for line in out.lines:
        print(line)
    for line in out.messages:
        print(line, file=sys.stderr)
    return out.exit_status


if __name__ == "__main__":
    sys.exit(main())
