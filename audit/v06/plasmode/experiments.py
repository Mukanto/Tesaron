"""Simulated experiments on a power bank and the sample-size rule (PLAN D5, implementation contract item 3). Label-free.

One experiment: N world units drawn with replacement from the 100 worlds (resampling from the empirical world distribution),
then one bank draw per unit, drawn without replacement within a world that repeats (distinct plasmode randomizations). H1: the
one-sided one-sample t test of macro_L against 0.50 at the 5% level; H3 only after H1 was rejected: the one-sided t test of
Delta_H3 against 0. The experiment's outcome is R1 (H1 rejected) or R1 and R3. 2,000 experiments per N and scenario on a grid
N = 30, 35, ..., 300; the resampling stream is SeedSequence(780000, spawn_key=(scenario index, N)) (the 1x and 2x curves of the
joint scenario use the same resampled indices, so they are paired).

Decision rule: the one-sided 95% Wilson lower bound of the rejection probability >= 0.80 (at 2,000 experiments: at least 1,630
successes). N_req is the smallest grid N at which the bound is >= 0.80 and stays >= 0.80 at every larger grid N. "Monotone within
Monte Carlo error" is false if some N1 < N2 has p(N1) - p(N2) > 2 sqrt(SE1^2 + SE2^2).
"""

from __future__ import annotations

import math

import numpy as np

from audit.v06.plasmode.errors import PlasmodeError
from audit.v06.ttest import t_crit_95, wilson_lcb

__all__ = ["EXP_BASE", "N_EXPERIMENTS", "N_GRID", "THRESHOLD", "curve", "monotone_within_mc", "n_required", "resample",
           "run_curves", "t_reject"]

EXP_BASE = 780000
N_GRID = tuple(range(30, 305, 5))
N_EXPERIMENTS = 2000
THRESHOLD = 0.80


def resample(rng, n_worlds: int, bank_size: int, n: int, n_exp: int, exhausted_ok: bool = False) -> tuple:
    """(world indices, draw indices), both (n_exp, n): worlds iid uniform with replacement; the bank draws uniform, and distinct
    within every world that appears more than once in an experiment. A world repeated more often than the bank is large is an
    error, except with `exhausted_ok` (the --quick smoke mode only, whose bank has 4 draws): then that world's draws are iid."""
    world = rng.integers(0, n_worlds, size=(n_exp, n))
    draw = rng.integers(0, bank_size, size=(n_exp, n))
    key = (np.arange(n_exp)[:, None] * n_worlds + world).ravel()
    order = np.argsort(key, kind="stable")
    _, starts, counts = np.unique(key[order], return_index=True, return_counts=True)
    flat = draw.ravel()
    for s, m in zip(starts[counts >= 2], counts[counts >= 2]):
        if m > bank_size and not exhausted_ok:
            raise PlasmodeError("a world repeats more often than its bank has draws")
        flat[order[s:s + m]] = rng.choice(bank_size, size=int(m), replace=bool(m > bank_size))
    return world, flat.reshape(n_exp, n)


def t_reject(x: np.ndarray, mu0: float) -> np.ndarray:
    """One-sided one-sample t test of every row of x (n_exp, n): reject iff t > t_{0.95, n-1} (zero spread: mean > mu0)."""
    n = x.shape[1]
    mean, sd = x.mean(axis=1), x.std(axis=1, ddof=1)
    crit = t_crit_95(n - 1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (mean - mu0) / (sd / math.sqrt(n))
    return np.where(sd > 0.0, t > crit, mean > mu0)


def run_curves(macro: np.ndarray, deltas: dict, scenario_index: int, n_grid=N_GRID, n_exp: int = N_EXPERIMENTS,
               base: int = EXP_BASE, exhausted_ok: bool = False) -> dict:
    """{"R1": [successes per N], name: [successes of R1 and R3 per N] for every name of `deltas`}. `macro` and the delta
    arrays are (n_worlds, bank_size); every delta variant uses the same resampled indices as the macro column."""
    n_worlds, bank_size = macro.shape
    out: dict = {"R1": []}
    for name in deltas:
        out[name] = []
    for n in n_grid:
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(base, spawn_key=(scenario_index, n))))
        world, draw = resample(rng, n_worlds, bank_size, n, n_exp, exhausted_ok)
        r1 = t_reject(macro[world, draw], 0.5)
        out["R1"].append(int(r1.sum()))
        for name, delta in deltas.items():
            out[name].append(int((r1 & t_reject(delta[world, draw], 0.0)).sum()))
    return out


def curve(successes, n_exp: int = N_EXPERIMENTS) -> dict:
    """Per-N rows {successes, n, p_hat, lcb}."""
    return {"successes": [int(k) for k in successes], "n": [n_exp] * len(successes),
            "p_hat": [k / n_exp for k in successes], "lcb": [wilson_lcb(int(k), n_exp) for k in successes]}


def n_required(n_grid, lcb, threshold: float = THRESHOLD):
    """The smallest grid N whose lower bound is >= threshold and stays so at every larger grid N; None if there is none."""
    answer = None
    for n, b in zip(reversed(tuple(n_grid)), reversed(tuple(lcb))):
        if b >= threshold:
            answer = n
        else:
            break
    return answer


def monotone_within_mc(p_hat, n_exp: int = N_EXPERIMENTS) -> bool:
    """False if some N1 < N2 has p(N1) - p(N2) > 2 sqrt(SE1^2 + SE2^2), SE = sqrt(p (1 - p) / n_exp)."""
    p = np.asarray(p_hat, dtype=float)
    se2 = p * (1.0 - p) / n_exp
    for i in range(len(p)):
        for j in range(i + 1, len(p)):
            if p[i] - p[j] > 2.0 * math.sqrt(se2[i] + se2[j]):
                return False
    return True
