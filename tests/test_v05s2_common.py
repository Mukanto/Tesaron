"""Shared fixtures of the v0.5 stage-2 tests: real development worlds (seeds 930000+, encoder seeds +10000, m = 4) built once per
process. They are used for controls, band sizes and pipeline plumbing only: no test computes the correctness of a statement on
them with the world's truth (PREREG v0.5 section 2, no pilot); a synthetic truth function stands in where a test needs flags."""

import atexit
import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path

from audit.v05.runner.pipeline import build_work
from audit.v05.worlds import build_v05, check_valid_v05

M = 4
_WORKS: dict = {}
_BUILT: dict = {}


def built(i: int):
    """(world, context, given encoding) of development world 930000 + i, checked valid."""
    if i not in _BUILT:
        seed = 930000 + i
        world, ctx, enc = build_v05(seed, seed + 10000, M)
        ok, reason, _ = check_valid_v05(world, ctx, enc)
        assert ok, reason
        _BUILT[i] = (world, ctx, enc)
    return _BUILT[i]


def work(i: int):
    """The `Work` (no correctness) of development world 930000 + i."""
    if i not in _WORKS:
        _WORKS[i] = build_work(*built(i))
    return _WORKS[i]


def fake_truth_of(world):
    """A synthetic truth function: a pseudo-random value per atom, independent of the world's real truth. It lets the test-mode
    code run end to end without computing any real correctness."""
    def truth(atom):
        digest = hashlib.sha256(f"fake|{world.seed}|{atom}".encode("utf-8")).digest()
        return digest[0] % 2 == 0
    return truth


_RUNS: dict = {}


def make_run(tag: str = "a", n_test: int = 2) -> Path:
    """A folder with the outputs of the test step on `n_test` development worlds (seeds 930000+, the "dev" core) with the SYNTHETIC
    truth function above: the end-to-end plumbing runs, no real correctness is computed. Built once per tag and process."""
    key = (tag, n_test)
    if key not in _RUNS:
        from audit.v03.seeds import seeder
        from audit.v05.runner import run_v05

        folder = Path(tempfile.mkdtemp(prefix="v05s2_run_"))
        atexit.register(shutil.rmtree, folder, True)
        run_v05.run_test("dev", None, folder / "out", n_test=n_test, sd=seeder("dev"), truth_of=fake_truth_of)
        _RUNS[key] = folder / "out"
    return _RUNS[key]


class _Placeholder(unittest.TestCase):
    def test_nothing(self):
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
