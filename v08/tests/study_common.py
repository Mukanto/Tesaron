"""Common parts of the tests of the driver, the freeze tool and the copy finder (no test of its own).

No test makes a pair of the namespace "study": `forbid_study` makes every generator of that namespace fail, so that not
even a broken driver can. Rehearsal pairs lie in the namespace "diagnostic" under "v08-rehearsal/". Salts are invented
strings. Temporary folders lie outside v08.
"""

from __future__ import annotations

import contextlib
import copy
import io
import shutil
import tempfile
from pathlib import Path
from unittest import mock

import paths

from claims import values
from studyrun import learn_process, manifest, record, schedule

from second import generator
from worldgen import spec2

V08 = Path(__file__).resolve().parent.parent
SALT = "5a" * 16 + "0123456789abcdef" * 2  # invented
REAL_EVALUATE = values.evaluate
REAL_APART = learn_process.learn_separately
_MEMO: dict = {}
_APART: dict = {}


def patch(case, target, name: str, value):
    patcher = mock.patch.object(target, name, value)
    patcher.start()
    case.addCleanup(patcher.stop)


def _no_study(namespace):
    if namespace == "study":
        raise AssertionError("a test reached the generator of the namespace study")


def forbidden() -> list:
    """Patchers that make every generator of the namespace "study" fail."""
    def study_pair(*args, **kwargs):
        _no_study("study")

    def guarded(real, position):
        def call(*args, **kwargs):
            _no_study(kwargs.get("namespace", args[position] if len(args) > position else None))
            return real(*args, **kwargs)
        return call

    return [mock.patch.object(spec2, "GenerateNormalPairV2", study_pair),
            mock.patch.object(spec2, "generate_pair", guarded(spec2.generate_pair, 3)),
            mock.patch.object(generator, "tables", guarded(generator.tables, 1))]


def forbid_study(case):
    for patcher in forbidden():
        patcher.start()
        case.addCleanup(patcher.stop)


def memo_evaluate(made, *, ways: str, direct_mean: bool, general_s12: bool = False):
    """`values.evaluate`, computed once for a pair in a test process: the flow tests compute the same pairs often."""
    key = (made.A.system_input, made.B.system_input, ways, direct_mean, general_s12)
    if key not in _MEMO:
        _MEMO[key] = REAL_EVALUATE(made, ways=ways, direct_mean=direct_mean, general_s12=general_s12)
    return _MEMO[key]


def memo_apart(system_input_A):
    """`learn_process.learn_separately`, one process for a world in a test process."""
    if system_input_A not in _APART:
        _APART[system_input_A] = REAL_APART(system_input_A)
    return copy.deepcopy(_APART[system_input_A])


def small(n: int, *, direct: int, general: int) -> list:
    """Patchers for a short rehearsal."""
    return [mock.patch.object(schedule, "N", n), mock.patch.object(record, "DIRECT_MEAN_PAIRS", direct),
            mock.patch.object(record, "GENERAL_S12_PAIRS", general)]


def call(main, *argv) -> tuple:
    """(exit code, standard output, standard error) of a program's `main`."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main([str(a) for a in argv])
        except SystemExit as error:
            code = error.code
    return code, out.getvalue(), err.getvalue()


def temporary(cleanup) -> Path:
    folder = tempfile.TemporaryDirectory(prefix="v08-study-")
    cleanup(folder.cleanup)
    return Path(folder.name).resolve()


def copy_code(target: Path) -> Path:
    """A copy of v08 as it is, without byte code and temporary folders."""
    shutil.copytree(V08, target, ignore=shutil.ignore_patterns("__pycache__", manifest.TEMPORARY_PREFIX + "*"))
    return target


def make_repository(root: Path) -> Path:
    """A small copy of the repository in `root` with v08 inside it and invented documents."""
    real = paths.REPOSITORY
    bytecode = shutil.ignore_patterns("__pycache__")
    for name in (*manifest.V07_PACKAGES, "araclar"):
        shutil.copytree(real / "v07" / name, root / "v07" / name, ignore=bytecode)
    for package in ("audit", "tesaron"):
        for source in (real / package).rglob("*.py"):
            target = root / source.relative_to(real)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    (root / "prereg" / "v07").mkdir(parents=True)
    (root / "prereg" / "v08").mkdir()
    shutil.copyfile(real / manifest.V07_MANIFEST, root / manifest.V07_MANIFEST)
    shutil.copyfile(real / "prereg/v07/WORLD_SPEC.md", root / "prereg/v07/WORLD_SPEC.md")
    (root / "prereg/PREREG_v0.8.md").write_bytes(b"an invented text for the tests\n")
    (root / "prereg/v08/ESTIMATORS.md").write_bytes(b"another invented text for the tests\n")
    copy_code(root / "v08")
    return root


def on_copy(case, root: Path):
    """Points `studyrun.manifest` at the copy `root`, for calls inside this process."""
    patch(case, manifest, "REPOSITORY", root)
    patch(case, manifest, "V08", root / "v08")
    patch(case, manifest.kosu.adapter, "FROZEN_REPOSITORY", str(root))


@contextlib.contextmanager
def changed(path: Path, data: bytes | None):
    """`path` with other bytes (None: not there) for the length of the block, then as before."""
    before = path.read_bytes() if path.is_file() else None
    try:
        if data is None:
            path.unlink()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        yield
    finally:
        if before is None:
            path.unlink(missing_ok=True)
        else:
            path.write_bytes(before)
