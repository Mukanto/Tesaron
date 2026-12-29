"""Common parts of the tests of the driver, the freeze tool and the copy finder (no test of its own).

No test makes a pair of the namespace "study" or "gate": `forbid_study` makes every generator of those namespaces fail,
so that not even a broken driver can. Rehearsal pairs lie in the namespace "diagnostic" under "v09-rehearsal/", other
pairs under "v09-code7/". Salts are invented strings. Temporary folders lie outside v09.

In the usual suite a pair is evaluated by the fast ways after its degrees are learned by the recorded way
(`quick_evaluate`), once for a test process; the record says that the second way orders its degrees as the first.
`learned_apart` gives, without a new process, what the learning process would give. The tests of the separate process
and the slow ones use the real functions.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import os
import shutil
import sys
import tempfile
from dataclasses import replace
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
V09 = TESTS.parent
for _path in (V09, TESTS):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import locate  # noqa: E402,F401

from course import learn_process, manifest, record, schedule  # noqa: E402

from evaluation import study  # noqa: E402

from finding import values  # noqa: E402

from second import generator  # noqa: E402

from worlds import spec3  # noqa: E402

__all__ = ["NAMESPACE", "PREFIX", "REAL_APART", "REAL_EVALUATE", "SALT", "SLOW", "V09", "call", "changed",
           "copy_code", "forbid_study", "forbidden", "invented_gate", "json_of", "learned", "learned_apart",
           "make_repository", "on_copy", "patch", "quick_evaluate", "slow", "small", "temporary"]

NAMESPACE, PREFIX = "diagnostic", "v09-code7/"
SALT = "5a" * 16 + "0123456789abcdef" * 2  # invented
SLOW = os.environ.get("TESARON_SLOW") == "1"
REAL_EVALUATE = values.evaluate
REAL_LEARN = values._learn
REAL_APART = learn_process.learn_separately
_LEARNED: dict = {}
_RESULTS: dict = {}


def slow(test):
    import unittest

    return unittest.skipUnless(SLOW, "slow: set TESARON_SLOW=1")(test)


def patch(case, target, name: str, value):
    patcher = mock.patch.object(target, name, value)
    patcher.start()
    case.addCleanup(patcher.stop)


def forbidden() -> list:
    """Patchers that make every generator of the namespaces "study" and "gate" fail."""
    def never(*args, **kwargs):
        raise AssertionError("a test reached a generator of a sealed namespace")

    def guarded(real, position):
        def call(*args, **kwargs):
            if kwargs.get("namespace", args[position] if len(args) > position else None) in ("study", "gate"):
                never()
            return real(*args, **kwargs)
        return call

    return [mock.patch.object(spec3, "GenerateNormalPairV3", never),
            mock.patch.object(spec3, "GenerateGateN1PairV3", never),
            mock.patch.object(spec3, "generate_pair", guarded(spec3.generate_pair, 1)),
            mock.patch.object(generator, "tables", guarded(generator.tables, 1))]


def forbid_study(case):
    for patcher in forbidden():
        patcher.start()
        case.addCleanup(patcher.stop)


# ------------------------------------------------------------------------------------------------ the quick learning
def learned(system_input, ways=None):
    """`values._learn` by the recorded way, once for a world in a test process."""
    if system_input not in _LEARNED:
        _LEARNED[system_input] = REAL_LEARN(system_input, "first")
    return _LEARNED[system_input]


def quick_evaluate(made, *, ways: str, direct_mean: bool):
    key = tuple(getattr(getattr(made, v), W).system_input for v in ("on", "off") for W in ("A", "B"))
    if key not in _RESULTS:
        with mock.patch.object(values, "_learn", learned):
            result = REAL_EVALUATE(made, ways="fast", direct_mean=False)
        if result.eligible:
            result = values.Result(*(replace(one, second_differs=False) for one in (result.on, result.off)))
        _RESULTS[key] = result
    return _RESULTS[key]


def learned_apart(inputs) -> dict:
    """What `learn_process.learn_separately` gives, from the learning of this process."""
    out = {}
    for version, one in zip(learn_process.VERSIONS, inputs, strict=True):
        _, results = learned(one)
        out[version] = {name: (dict(getattr(results[name], "degrees", None) or results[name].values),
                               getattr(results[name], "steps", None), getattr(results[name], "at_limit", None))
                        for name in values.LEARNED}
    return copy.deepcopy(out)


def small(n: int, *, direct: int) -> list:
    """Patchers for a short rehearsal."""
    return [mock.patch.object(schedule, "N", n), mock.patch.object(record, "DIRECT_MEAN_PAIRS", direct)]


# ------------------------------------------------------------------------------------------------ programs and folders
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
    folder = tempfile.TemporaryDirectory(prefix="v09-study-")
    cleanup(folder.cleanup)
    return Path(folder.name).resolve()


def copy_code(target: Path) -> Path:
    """A copy of v09 as it is, without byte code and temporary folders."""
    shutil.copytree(V09, target, ignore=shutil.ignore_patterns("__pycache__", manifest.TEMPORARY_PREFIX + "*"))
    return target


def invented_gate(root: Path, **changes) -> bytes:
    """A made-up result of a passed gate whose records name files of the copy `root`, as `run_gate.py` writes one."""
    names = ("v09/locate.py", "v09/finding/values.py", "v08/claims/values.py", "v07/araclar/kapi.py",
             "v07/evaluation/gate.py", "audit/freeze.py", "tesaron/atoms.py")
    found = {"kind": "gate", "trial": False, "passed": True, "N": 1000, "lines": [],
             "code_sha256": {name: manifest.sha256((root / name).read_bytes()) for name in names},
             "reported": {"raw_delta": {"N1": {"n": 499_000, "mean": "-3/10000", "mean_value": -0.0003,
                                               "se": 0.0001, "to_author": False}}}}
    found.update(changes)
    return study.to_bytes(found)


def make_repository(root: Path) -> Path:
    """A small copy of the repository in `root` with v09 inside it, invented documents and an invented gate."""
    real = locate.REPOSITORY
    bytecode = shutil.ignore_patterns("__pycache__")
    for name in (*manifest.V07_PACKAGES, "araclar"):
        shutil.copytree(real / "v07" / name, root / "v07" / name, ignore=bytecode)
    for name in manifest.V08_FILES:
        (root / "v08" / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(real / "v08" / name, root / "v08" / name)
    for package in ("audit", "tesaron"):
        for source in (real / package).rglob("*.py"):
            target = root / source.relative_to(real)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    for name in (manifest.V07_MANIFEST, manifest.V08_MANIFEST):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(real / name, root / name)
    copy_code(root / "v09")
    for name in manifest.DOCUMENTS:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        if not (root / name).is_file():
            (root / name).write_bytes(f"an invented text for the tests: {name}\n".encode())
    (root / manifest.GATE).write_bytes(invented_gate(root))
    return root


def on_copy(case, root: Path):
    """Points `course.manifest` at the copy `root`, for calls inside this process."""
    patch(case, manifest, "REPOSITORY", root)
    patch(case, manifest, "V09", root / "v09")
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


def json_of(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))
