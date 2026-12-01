"""The sealed workers: they build their worlds and their label interface themselves and return only world-level statistic arrays
(PLAN, implementation contract item 6 and the plasmode runner's entry points).

`_build_world(i)` is the only place of the plasmode that constructs a `SealedLabels`, from the `World` it holds. A `WorldPool`
owns K single-process executors (Windows spawn); executor k builds and keeps the worlds `indices[k::K]` in its memory (the
struct store), so every task about a world goes to the process that holds it. The results do not depend on K: every world draw is
a deterministic function of (world, parameters, draw index) and the arrays are assembled in the order of `indices`.
`LocalPool` is the same interface in-process (tests, `--workers 0`). Nothing is written; the workers print nothing.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from audit.v05.worlds import build_v05
from audit.v06.drawing import WORLD_M, encode_at
from audit.v06.outer import inputs_of
from audit.v06.plasmode.simulate import N_PERM, simulate_draws
from audit.v06.plasmode.structure import build_world_struct
from audit.v06.sealed_labels import SealedLabels
from audit.v06.seeds import dev_seeds

__all__ = ["LocalPool", "OMEGA", "WorldPool"]

OMEGA = 1.00
_STORE: dict = {}  # per worker process: world index -> WorldStruct


def _build_world(i: int):
    """The fixed real structure of development world i (m = 4, omega = 1.00, F = 4)."""
    world_seed, enc_seed, split_seed = dev_seeds(i)
    world, ctx, _ = build_v05(world_seed, enc_seed, WORLD_M)
    ctx_w, enc_w = encode_at(world, ctx, OMEGA)
    labels = SealedLabels(world)
    return build_world_struct(i, inputs_of(world, ctx_w, enc_w), labels, split_seed)


def _task_build(builder, i: int) -> int:
    _STORE[i] = builder(i)
    return i


def _evaluate(store: dict, indices, base, scenario, params, d0, d1, need_delta, guard, n_perm) -> np.ndarray:
    draws = range(d0, d1)
    return np.stack([simulate_draws(store[i], params, base, scenario, draws, need_delta, guard, n_perm) for i in indices])


def _task_eval(indices, base, scenario, params, d0, d1, need_delta, guard, n_perm) -> np.ndarray:
    return _evaluate(_STORE, indices, base, scenario, params, d0, d1, need_delta, guard, n_perm)


class LocalPool:
    """The in-process evaluator. `structs` maps world index -> WorldStruct (prebuilt, e.g. toy worlds), or is None and the
    worlds are built with `build()` from the development generator."""

    def __init__(self, indices, structs: dict | None = None, n_perm: int = N_PERM, builder=_build_world):
        self.indices = tuple(indices)
        self.n_worlds = len(self.indices)
        self.n_perm = n_perm
        self._store = dict(structs) if structs is not None else {}
        self._builder = builder

    def build(self, progress=None) -> None:
        for k, i in enumerate(self.indices):
            if i not in self._store:
                self._store[i] = self._builder(i)
            if progress is not None:
                progress(k + 1, self.n_worlds)

    def evaluate(self, base, scenario, params, d0, d1, need_delta, guard) -> np.ndarray:
        """(n_worlds, d1 - d0, 2): macro_L and Delta_H3 of draws d0..d1-1 of every world."""
        return _evaluate(self._store, self.indices, base, scenario, params, d0, d1, need_delta, guard, self.n_perm)

    def close(self) -> None:
        self._store.clear()


class WorldPool:
    """K single-process executors, each holding its own worlds."""

    def __init__(self, indices, workers: int, n_perm: int = N_PERM, builder=_build_world):
        if workers < 1:
            raise ValueError("workers must be at least 1")
        self.indices = tuple(indices)
        self.n_worlds = len(self.indices)
        self.n_perm = n_perm
        self._builder = builder  # a module-level function (picklable by reference); the tests pass a toy builder
        ctx = multiprocessing.get_context("spawn")
        k = min(workers, self.n_worlds)
        self._groups = [self.indices[j::k] for j in range(k)]
        self._pos = {i: p for p, i in enumerate(self.indices)}
        self._executors = [ProcessPoolExecutor(max_workers=1, mp_context=ctx) for _ in self._groups]

    def build(self, progress=None) -> None:
        futures = [ex.submit(_task_build, self._builder, i) for ex, grp in zip(self._executors, self._groups) for i in grp]
        for done, fut in enumerate(futures, start=1):
            fut.result()
            if progress is not None:
                progress(done, self.n_worlds)

    def evaluate(self, base, scenario, params, d0, d1, need_delta, guard) -> np.ndarray:
        futures = [ex.submit(_task_eval, grp, base, scenario, params, d0, d1, need_delta, guard, self.n_perm)
                   for ex, grp in zip(self._executors, self._groups)]
        out = np.empty((self.n_worlds, d1 - d0, 2))
        for grp, fut in zip(self._groups, futures):
            res = fut.result()
            for row, i in enumerate(grp):
                out[self._pos[i]] = res[row]
        return out

    def close(self) -> None:
        for ex in self._executors:
            ex.shutdown(wait=True, cancel_futures=True)
