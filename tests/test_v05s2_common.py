"""Shared fixtures of the v0.5 stage-2 tests: real development worlds (seeds 930000+, encoder seeds +10000, m = 4) built once per
process. They are used for controls, band sizes and pipeline plumbing only: no test computes the correctness of a statement on
them with the world's truth (PREREG v0.5 section 2, no pilot); a synthetic truth function stands in where a test needs flags.

Since draft 3 (blind review 1, R1-4) the end-to-end runs also use a SYNTHETIC GIVEN SUPPORT: `synthetic_build` replaces the world's
true reliabilities in the context by sentinel values (0.55, 0.60, ... 0.90 in the sorted order of the sources) and re-encodes, so that
the given system, the F3 inputs and the Spearman values of a test run never carry a world's true reliabilities."""

import atexit
import hashlib
import shutil
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from audit.v03.seeds import dev_seed
from audit.v05.runner.pipeline import build_m1, build_work
from audit.v05.worlds import build_v05, check_valid_v05
from tesaron.degrees import Membership
from tesaron.encoder import encode

M = 4
_WORKS: dict = {}
_BUILT: dict = {}
SENTINEL_VALUES = tuple(round(0.55 + 0.05 * i, 2) for i in range(8))


def synthetic_support(ctx) -> dict:
    """The sentinel given support: the sorted sources get 0.55, 0.60, ..., 0.90 (never a world's true reliabilities)."""
    return {s: Membership(v) for s, v in zip(sorted(ctx.support), SENTINEL_VALUES)}


def synthetic_build(world_seed: int, enc_seed: int, m: float):
    """`build_v05` with a synthetic given support: the context's support is replaced and the world re-encoded. Reading the world's true
    reliabilities happens inside `build_v05` (the build, before validity), exactly as in a real run."""
    world, ctx, _ = build_v05(world_seed, enc_seed, m)
    ctx = replace(ctx, support=synthetic_support(ctx))
    return world, ctx, encode(world, ctx)


def built(i: int):
    """(world, context, given encoding) of development world 930000 + i, checked valid. The given support is the synthetic one."""
    if i not in _BUILT:
        seed = 930000 + i
        world, ctx, enc = synthetic_build(seed, seed + 10000, M)
        ok, reason, _ = check_valid_v05(world, ctx, enc)
        assert ok, reason
        _BUILT[i] = (world, ctx, enc)
    return _BUILT[i]


def work(i: int):
    """The `Work` (no correctness) of development world 930000 + i, with its arm-M1 world and the development permutations."""
    if i not in _WORKS:
        m1 = build_m1(930000 + i, 940000 + i, synthetic_build, check_valid_v05)
        _WORKS[i] = build_work(*built(i), draw=i, sd=dev_seed, m1=m1)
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
    truth function above and the SYNTHETIC given support: the end-to-end plumbing runs, no real correctness is computed and no
    world's true reliabilities reach the outputs. Built once per tag and process."""
    key = (tag, n_test)
    if key not in _RUNS:
        from audit.v03.seeds import seeder
        from audit.v05.runner import run_v05

        folder = Path(tempfile.mkdtemp(prefix="v05s2_run_"))
        atexit.register(shutil.rmtree, folder, True)
        run_v05.run_test("dev", None, folder / "out", n_test=n_test, sd=seeder("dev"), truth_of=fake_truth_of, build=synthetic_build)
        _RUNS[key] = folder / "out"
    return _RUNS[key]


class _Placeholder(unittest.TestCase):
    def test_nothing(self):
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
