"""Power banks, the verification pass and the two-fold SD variance stress (PLAN, implementation contract items 2 and 4).

`generate_power_bank` accepts ONLY a `FrozenParams` (the parameter object of a finished calibration, or `derive_k0` /
`derive_hb` of one): the type is checked, so a bank can never be generated from loose numbers. A bank has 500 independent draws
per world and scenario on the separate seed streams 770000 + i, spawn key (scenario index, draw index); it lives in the sealed
process's memory only, with every draw guarded by the frozen max-min fixpoint (the exactness guard of every power-bank draw).

Verification is pass/fail only and never re-tunes: J: |E[Delta] - 0.020| <= TOL_H3 (0.0005) and E[macro_L] >= 0.556 - TOL_H1
(0.5546); H: |E[macro_L] - 0.556| <= TOL_H1 (0.0014). K0 (kappa = 0 at the joint's lambda*) and HB (the H1-only parameters with pi = 1) are not calibrated.

Variance stress on J's bank: Delta' = D_ref + 2 (Delta - D_ref) with D_ref the bank's own pre-transformation mean (unrounded, taken
once); macro_L is unchanged; the gate AUC_S' = macro_L - Delta' must lie in [0, 1] for every draw (unrounded; no clipping).
"""

from __future__ import annotations

import numpy as np

from audit.v06.plasmode.calibrate import H1_TARGET, H3_TARGET, TOL_H1, TOL_H3
from audit.v06.plasmode.simulate import POWER_BASE, SCENARIO, FrozenParams, Params, freeze

__all__ = ["BANK_DRAWS", "derive_hb", "derive_k0", "generate_power_bank", "variance_stress", "verify_h", "verify_j",
           "verify_k0"]

BANK_DRAWS = 500


def derive_k0(joint: FrozenParams) -> FrozenParams:
    """kappa = 0 (u = 0) at the joint scenario's lambda_T and pi = 0: the opportunity-conditional blame null; no calibration."""
    if not isinstance(joint, FrozenParams):
        raise TypeError("a frozen parameter object from a finished calibration is required")
    return freeze(Params(0.0, joint.params.A, joint.params.pi))


def derive_hb(h1_only: FrozenParams) -> FrozenParams:
    """The H1-only parameters with pi = 1: the H1 boundary."""
    if not isinstance(h1_only, FrozenParams):
        raise TypeError("a frozen parameter object from a finished calibration is required")
    return freeze(Params(h1_only.params.u, h1_only.params.A, 1.0))


def generate_power_bank(evaluator, scenario_name: str, frozen: FrozenParams, n_draws: int = BANK_DRAWS, need_delta: bool = True,
                        base: int = POWER_BASE, guard: bool = True) -> np.ndarray:
    """(n_worlds, n_draws, 2): macro_L and Delta_H3 (nan unless `need_delta`) of the power bank of one scenario."""
    if not isinstance(frozen, FrozenParams):
        raise TypeError("a frozen parameter object from a finished calibration is required")
    return evaluator.evaluate(base, SCENARIO[scenario_name], frozen.params, 0, n_draws, need_delta, guard)


def verify_j(bank: np.ndarray, h1_target: float = H1_TARGET, h3_target: float = H3_TARGET, tol_h1: float = TOL_H1,
             tol_h3: float = TOL_H3) -> dict:
    """{"h3": bool, "h1": bool}: |E[Delta] - 0.020| <= tol_h3 and E[macro_L] >= 0.556 - tol_h1 (pass/fail only)."""
    return {"h3": bool(abs(float(bank[:, :, 1].mean()) - h3_target) <= tol_h3),
            "h1": bool(float(bank[:, :, 0].mean()) >= h1_target - tol_h1)}


def verify_h(bank: np.ndarray, h1_target: float = H1_TARGET, tol_h1: float = TOL_H1) -> dict:
    """{"h1": bool}: |E[macro_L] - 0.556| <= tol_h1 (pass/fail only)."""
    return {"h1": bool(abs(float(bank[:, :, 0].mean()) - h1_target) <= tol_h1)}


def verify_k0(bank: np.ndarray, h1_target: float = H1_TARGET, tol_h1: float = TOL_H1) -> bool:
    """The K0 reference's power bank (pass/fail only): E[macro_L] >= h1_target - tol_h1. Never a statement about H3."""
    return bool(float(bank[:, :, 0].mean()) >= h1_target - tol_h1)


def variance_stress(bank: np.ndarray) -> tuple:
    """(delta_prime (n_worlds, n_draws), valid): Delta' = D_ref + 2 (Delta - D_ref), D_ref = the bank's own mean of Delta taken once
    (unrounded); valid = (0 <= macro_L - Delta' <= 1 for every draw). No clipping: an invalid stress is a statistic-level
    transformation only."""
    macro, delta = bank[:, :, 0], bank[:, :, 1]
    d_ref = float(delta.mean())
    delta2 = d_ref + 2.0 * (delta - d_ref)
    s_prime = macro - delta2
    valid = bool(np.all((s_prime >= 0.0) & (s_prime <= 1.0)))
    return delta2, valid
