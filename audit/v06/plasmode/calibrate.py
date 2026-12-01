"""Calibration of the sealed plasmode (PLAN, implementation contract items 1 and 2). Label-free: the bank evaluator is injected.

Targets (tolerances on the TARGET FUNCTION, not on the parameter; equal relative precision, author 2026-12-01 after run 1: 2.5% of
each target's smallest effect of interest, TOL_H3 = 0.0005 and TOL_H1 = 0.0014): kappa through Delta_H3 = 0.020 (two-sided, TOL_H3);
the H1-only scenario through macro_L = 0.556 (two-sided, TOL_H1); the joint scenario's H1 condition is one-sided, macro_L >= 0.556,
met by the smallest lambda_T that reaches it (TOL_H1). Every step on a macro_L function (the A and pi pre-scans and midpoint checks,
the inner one-sided solve, the precision rules, the K0 reference) uses TOL_H1; every step on the Delta_H3 path (the outer pre-scan,
the bisection, the precision rule, the side thresholds 0.020 +- TOL_H3) uses TOL_H3. One parameter is solved at a time on a bounded scale: u = 1 - e^(-kappa) in [0, 1],
A = Phi(lambda_T / sqrt 2) in [0.5, 1], pi in [0, 1].

Before any bisection a monotonicity pre-scan runs on a fixed grid (u and pi in steps of 0.1, A in steps of 0.05): the target
must be non-decreasing in u and A and non-increasing in pi; a reversal larger than the step's tolerance (against the running extreme
of the grid) makes calibration_valid false and nothing is solved. The end points must bracket the target, else target_reached is
false and no parameter is forced (the range is never widened). Bisection runs in the first grid cell that brackets the target
(at most 40 halvings, it stops when the value is within the tolerance AND the precision rule below holds at that midpoint, or can
never hold at this bank size because 2 SE_w >= the step's tolerance; the stopping value is never loosened); every midpoint value
must lie within its bracket's values +- the step's tolerance, else calibration_valid is false.

The calibration bank has B draws per world (20 -> 40 -> 80 -> 160 -> 320 -> 640, new draws extend the same seed streams, so
earlier draws and the common random numbers are kept). At the solution |E_cal - target| + 2 SE_w <= the target's tolerance is
required, with
SE_w = sqrt(sum_i s_i^2 / B) / n_worlds (s_i^2 the variance over world i's B draws); otherwise the bank grows and the calibration
is rerun; not met at 640: calibration_precise is false (no growth beyond 640). For the one-sided joint H1 condition the precision
rule is E_cal - 2 SE_w >= 0.556 - TOL_H1 (the power-bank verification threshold with a 2 SE margin) and E_cal >= 0.556. Exactness guard: the final point
of a finished calibration is recomputed draw by draw with the frozen max-min fixpoint (`Bank.verify`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from audit.v06.plasmode.errors import PlasmodeError
from audit.v06.plasmode.simulate import CAL_BASE, FrozenParams, Params, freeze

__all__ = ["A_GRID", "Bank", "CalResult", "H1_TARGET", "H3_TARGET", "K0Reference", "PI_GRID", "SIDES", "SIZES", "Solve",
           "TOL_H1", "TOL_H3", "U_GRID", "calibrate_h", "calibrate_joint", "k0_reference", "run_with_growth", "solve"]

# Equal relative calibration precision (PLAN, "Decided (author, 2026-12-01, after run 1): equal relative calibration precision"):
# the tolerance of a target is 2.5% of its smallest effect of interest.
TOL_H3 = 0.0005  # = 0.025 * 0.020, the H3 smallest effect of interest
TOL_H1 = 0.0014  # = 0.025 * (0.556 - 0.500) = 0.025 * 0.056, the H1 smallest effect of interest above AUC 0.50
H1_TARGET, H3_TARGET = 0.556, 0.020
U_GRID = tuple(k / 10 for k in range(11))
PI_GRID = U_GRID
A_GRID = tuple(0.5 + 0.05 * k for k in range(11))
SIZES = (20, 40, 80, 160, 320, 640)
MAX_HALVINGS = 40
SIDES = ("below", "above", "not_applicable", "indeterminate", "not_evaluated_h1_gate")  # the codes of h3_unreachable_side


# ============================================================================================================== solver
@dataclass(frozen=True)
class Solve:
    reached: bool  # the target lies within the scanned range (end points bracket it)
    valid: bool  # monotone pre-scan and midpoint checks passed
    converged: bool  # |value - target| <= tol within the halvings
    x: float | None
    value: float | None


def solve(f_grid, f, grid, target: float, *, tol: float, increasing: bool = True, one_sided: bool = False,
          max_halvings: int = MAX_HALVINGS, accept=None, band: float | None = None) -> Solve:
    """Solve f(x) = target on `grid` by the pre-scan plus bisection described in the module docstring.

    `tol` is the tolerance of this step's target (TOL_H1 for a macro_L function, TOL_H3 for the Delta_H3 path; no default).
    `band` (one-sided only; default `tol`) is the search resolution: the one-sided solve stops at the first x with
    target <= f(x) <= target + band. It is a resolution, not a precision requirement: the joint scenario's inner H1 solve uses
    band = TOL_H3 so that lambda*(u) does not wander inside the wider H1 band from one u to the next (designer, before run 2).
    `f_grid(grid)` returns the values on the whole grid (the pre-scan), `f(x)` one value. one_sided (increasing only): the
    smallest x with f(x) >= target (x = grid[0] if it already is). `accept(x, value)`, if given, is a further condition on a
    two-sided bisection midpoint that is already within the tolerance (the calibration's precision rule: bisection keeps halving
    while it fails); it never loosens the tolerance."""
    if one_sided and not increasing:
        raise ValueError("one-sided solving is for non-decreasing functions")
    sign = 1.0 if increasing else -1.0
    t = sign * target
    stop_band = tol if band is None else band
    vals = [sign * float(v) for v in f_grid(list(grid))]
    run = -math.inf
    for v in vals:
        if run - v > tol:
            return Solve(False, False, False, None, None)
        run = max(run, v)
    # pick the accepted grid point or the bracketing cell
    cell = None
    if one_sided:
        if vals[-1] < t:
            return Solve(False, True, False, None, None)
        for k, v in enumerate(vals):
            if v >= t:
                if k == 0 or v - t <= stop_band:
                    return Solve(True, True, True, grid[k], sign * v)
                cell = k
                break
    else:
        if vals[0] > t + tol or vals[-1] < t - tol:
            return Solve(False, True, False, None, None)
        for k, v in enumerate(vals):
            if abs(v - t) <= tol and (accept is None or accept(grid[k], sign * v)):
                return Solve(True, True, True, grid[k], sign * v)
        for k in range(len(vals) - 1):
            if vals[k] < t <= vals[k + 1]:
                cell = k + 1
                break
        if cell is None:  # a grid point within the tolerance that cannot be refined (no bracket on its other side)
            k = min(range(len(vals)), key=lambda j: abs(vals[j] - t))
            return Solve(True, True, False, grid[k], sign * vals[k])
    lo, hi = grid[cell - 1], grid[cell]
    flo, fhi = vals[cell - 1], vals[cell]
    last = (hi, fhi)
    for _ in range(max_halvings):
        mid = 0.5 * (lo + hi)
        fm = sign * float(f(mid))
        if not (min(flo, fhi) - tol <= fm <= max(flo, fhi) + tol):
            return Solve(True, False, False, None, None)
        if one_sided:
            if fm >= t:
                hi, fhi = mid, fm
                last = (hi, fhi)
                if fm - t <= stop_band:
                    return Solve(True, True, True, hi, sign * fm)
            else:
                lo, flo = mid, fm
        else:
            last = (mid, fm)
            if abs(fm - t) <= tol and (accept is None or accept(mid, sign * fm)):
                return Solve(True, True, True, mid, sign * fm)
            if fm < t:
                lo, flo = mid, fm
            else:
                hi, fhi = mid, fm
    return Solve(True, True, False, last[0], sign * last[1])


# ============================================================================================================== the bank
def _on_grids(params) -> bool:
    """Is the point on the fixed pre-scan grids (u, A and pi each a grid value)?"""
    return all(any(abs(x - g) < 1e-12 for g in grid) for x, grid in zip(params, (U_GRID, A_GRID, PI_GRID)))


class Bank:
    """Per-draw statistics of one scenario's calibration bank, cached by parameters. `evaluator.evaluate(base, scenario,
    params, d0, d1, need_delta, guard)` returns an array (n_worlds, d1 - d0, 2) (macro_L, Delta_H3)."""

    def __init__(self, evaluator, scenario: int, size: int = SIZES[0], base: int = CAL_BASE):
        self.evaluator, self.scenario, self.base = evaluator, scenario, base
        self.size = size
        self.n_worlds = evaluator.n_worlds
        self._cache: dict = {}

    def grow(self, size: int) -> None:
        """Grow to `size` draws per world (the same seed streams are extended; earlier draws are kept). The cache keeps the points
        on the fixed pre-scan grids, which every rerun revisits; the bisection points of the previous size are dropped (they are
        not revisited and a bank of 640 draws per world is about 1 MB per point)."""
        if size < self.size:
            raise PlasmodeError("a calibration bank never shrinks")
        if size > self.size:
            self._cache = {k: v for k, v in self._cache.items() if _on_grids(k[0])}
        self.size = size

    def values(self, params: Params, need_delta: bool) -> np.ndarray:
        params = Params(*params)
        if not need_delta and (params, True) in self._cache:
            key = (params, True)
        else:
            key = (params, need_delta)
        have = self._cache.get(key)
        n_have = 0 if have is None else have.shape[1]
        if n_have < self.size:
            new = self.evaluator.evaluate(self.base, self.scenario, params, n_have, self.size, key[1], False)
            self._cache[key] = new if have is None else np.concatenate([have, new], axis=1)
        return self._cache[key][:, :self.size]

    def mean(self, params: Params, k: int) -> float:
        return float(self.values(params, k == 1)[:, :, k].mean())

    def macro(self, params: Params) -> float:
        return self.mean(params, 0)

    def delta(self, params: Params) -> float:
        return self.mean(params, 1)

    def se_w(self, params: Params, k: int) -> float:
        a = self.values(params, k == 1)[:, :, k]
        return float(math.sqrt(np.sum(a.var(axis=1, ddof=1) / a.shape[1])) / a.shape[0])

    def verify(self, params: Params, need_delta: bool) -> None:
        """The exactness guard: recompute every bank draw at `params` with the frozen fixpoint comparison on and assert that the
        values equal the cached ones."""
        params = Params(*params)
        fresh = self.evaluator.evaluate(self.base, self.scenario, params, 0, self.size, need_delta, True)
        cached = self.values(params, need_delta)
        columns = (0, 1) if need_delta else (0,)
        if not np.array_equal(fresh[:, :, columns], cached[:, :, columns], equal_nan=True):
            raise PlasmodeError("the guarded recomputation differs from the cached bank values")


# ======================================================================================================== calibrations
@dataclass(frozen=True)
class K0Reference:
    """K0 as a stand-alone diagnostic scenario (the joint target is unreachable from above): kappa = 0 and the smallest lambda_T
    that meets the H1 condition, calibrated on the joint scenario's calibration bank. `frozen` exists only if the inner
    one-sided solve is reached and valid, precise at (u = 0, A*) and guard-verified."""
    status: str  # "run_reference_above" | "not_run_h1_gate" | "not_run"
    flags: dict  # {"target_reached", "calibration_valid", "calibration_precise"}; None = not applicable
    frozen: FrozenParams | None = None


@dataclass
class CalResult:
    """Outcome of one calibration at one bank size. Flags per target; `frozen` exists only if all are true. For the joint scenario
    `side` is the classification of the H3 target (`SIDES`); `ambiguous` asks `run_with_growth` for a larger bank; `k0` is the
    stand-alone K0 reference of the `above` case."""
    flags: dict  # {target: {"target_reached", "calibration_valid"}}; None = not determined / not evaluated
    params: Params | None
    precise: dict | None  # {target: bool}; None if the calibration did not reach / was invalid (precision not assessed)
    frozen: FrozenParams | None = None
    side: str | None = None
    ambiguous: bool = False
    k0: K0Reference | None = None


def _precise_two_sided(bank: Bank, params: Params, k: int, target: float, tol: float) -> bool:
    return abs(bank.mean(params, k) - target) + 2.0 * bank.se_w(params, k) <= tol


def _refinable(bank: Bank, params: Params, k: int, target: float, tol: float):
    """The bisection's acceptance of a midpoint that is within the tolerance: the precision rule |E - target| + 2 SE_w <= tol
    holds, or it can never hold at this bank size (2 SE_w >= tol; the bank grows instead)."""
    se2 = 2.0 * bank.se_w(params, k)
    return se2 >= tol or abs(bank.mean(params, k) - target) + se2 <= tol


def calibrate_h(bank: Bank, h1_target: float = H1_TARGET, tol_h1: float = TOL_H1) -> CalResult:
    """H1-only scenario (kappa = 0): macro_L = 0.556 within tol_h1 by lambda_T (start below) or by pi (start above)."""
    tol = tol_h1
    start = Params(0.0, 0.5, 0.0)
    f0 = bank.macro(start)
    if abs(f0 - h1_target) <= tol and _refinable(bank, start, 0, h1_target, tol):
        res = Solve(True, True, True, None, f0)
        params = start
    elif f0 < h1_target:
        res = solve(lambda g: [bank.macro(Params(0.0, a, 0.0)) for a in g], lambda a: bank.macro(Params(0.0, a, 0.0)),
                    A_GRID, h1_target, increasing=True, tol=tol,
                    accept=lambda a, v: _refinable(bank, Params(0.0, a, 0.0), 0, h1_target, tol))
        params = Params(0.0, res.x, 0.0) if res.x is not None else None
    else:
        res = solve(lambda g: [bank.macro(Params(0.0, 0.5, p)) for p in g], lambda p: bank.macro(Params(0.0, 0.5, p)),
                    PI_GRID, h1_target, increasing=False, tol=tol,
                    accept=lambda p, v: _refinable(bank, Params(0.0, 0.5, p), 0, h1_target, tol))
        params = Params(0.0, 0.5, res.x) if res.x is not None else None
    flags = {"h1": {"target_reached": res.reached, "calibration_valid": res.valid}}
    if not (res.reached and res.valid and params is not None):
        return CalResult(flags, None, None)
    precise = {"h1": _precise_two_sided(bank, params, 0, h1_target, tol)}
    if precise["h1"]:
        bank.verify(params, False)
    return CalResult(flags, params, precise, freeze(params) if precise["h1"] else None)


def k0_reference(bank: Bank, inner, h1_target: float = H1_TARGET, tol_h1: float = TOL_H1) -> K0Reference:
    """The K0 reference of the `above` case. `inner` = (A*, Solve) of the inner one-sided solve at u = 0. The solve must be
    reached and valid and precise at (u = 0, A*): E - 2 SE_w >= h1_target - tol and E >= h1_target; then the guarded
    recomputation (`Bank.verify`) and the frozen parameter object (kappa = 0, lambda*(0), pi = 0). An unreached solve is
    `not_run_h1_gate`; an invalid or imprecise one is `not_run`."""
    tol = tol_h1
    a_star, res = inner
    if not res.valid:
        return K0Reference("not_run", {"target_reached": None, "calibration_valid": False, "calibration_precise": None})
    if not res.reached:
        return K0Reference("not_run_h1_gate", {"target_reached": False, "calibration_valid": True, "calibration_precise": None})
    params = Params(0.0, a_star, 0.0)
    value = bank.macro(params)
    precise = bool(value - 2.0 * bank.se_w(params, 0) >= h1_target - tol and value >= h1_target)
    flags = {"target_reached": True, "calibration_valid": True, "calibration_precise": precise}
    if not precise:
        return K0Reference("not_run", flags)
    bank.verify(params, False)
    return K0Reference("run_reference_above", flags, freeze(params))


def _monotone(vals, tol: float) -> bool:
    run = -math.inf
    for v in vals:
        if run - v > tol:
            return False
        run = max(run, v)
    return True


def calibrate_joint(bank: Bank, h1_target: float = H1_TARGET, h3_target: float = H3_TARGET, tol_h1: float = TOL_H1,
                    tol_h3: float = TOL_H3) -> CalResult:
    """Joint scenario, nested: for a kappa candidate lambda*(kappa) = 0 if macro_L(kappa, 0) >= 0.556, else the smallest lambda_T
    reaching it (inner solve on A), +infinity if even that does not reach it; the path D(kappa) = Delta_H3(kappa, lambda*(kappa))
    is solved for 0.020 on the u grid; both conditions are evaluated again at the end.

    The side of an unreachable H3 target is classified first, in this order (PLAN, "Designer's operationalization"): (1) the H1
    gate: an unreached inner solve at any u of the grid is `not_evaluated_h1_gate`, an invalid one `indeterminate`; (2) the
    monotonicity of D along the grid (tol_h3), else `indeterminate`; (3) the end points with a precision margin: D(0) - 2 SE_w >
    target + tol_h3 is `above`, D(1) + 2 SE_w < target - tol_h3 is `below`, D(0) <= target + tol_h3 and D(1) >= target - tol_h3 is
    reachable (`not_applicable`; the bisection and the precision rule follow), anything else is ambiguous (the caller grows the
    bank). Every step on a macro_L function (the inner solve, the H1 precision, the K0 reference) uses tol_h1."""
    inner: dict = {}

    def lam_star(u: float):
        if u not in inner:
            if bank.macro(Params(u, 0.5, 0.0)) >= h1_target:
                inner[u] = (0.5, Solve(True, True, True, 0.5, None))
            else:
                res = solve(lambda g: [bank.macro(Params(u, a, 0.0)) for a in g], lambda a: bank.macro(Params(u, a, 0.0)),
                            A_GRID, h1_target, increasing=True, one_sided=True, tol=tol_h1, band=tol_h3)
                inner[u] = (res.x if (res.reached and res.valid) else 1.0, res)
        return inner[u]

    def path(u: float) -> float:
        return bank.delta(Params(u, lam_star(u)[0], 0.0))

    undetermined = {"target_reached": None, "calibration_valid": None}
    # (1) the H1 gate over the whole grid of the outer pre-scan
    solves = [lam_star(u)[1] for u in U_GRID]
    if any(s.valid and not s.reached for s in solves):
        # K0 cannot run either if the H1 condition cannot be met at kappa = 0; the author asked for this to be reported
        s0 = solves[0]
        k0 = (K0Reference("not_run_h1_gate", {"target_reached": False, "calibration_valid": True, "calibration_precise": None})
              if (s0.valid and not s0.reached) else None)
        return CalResult({"h3": dict(undetermined), "h1": {"target_reached": False, "calibration_valid": True}}, None, None,
                         side="not_evaluated_h1_gate", k0=k0)
    if any(not s.valid for s in solves):
        return CalResult({"h3": dict(undetermined), "h1": {"target_reached": None, "calibration_valid": False}}, None, None,
                         side="indeterminate")
    # (2) monotonicity of the path along u
    vals = [path(u) for u in U_GRID]
    if not _monotone(vals, tol_h3):
        return CalResult({"h3": {"target_reached": None, "calibration_valid": False}, "h1": dict(undetermined)}, None, None,
                         side="indeterminate")
    # (3) the end points with a precision margin
    se0 = bank.se_w(Params(U_GRID[0], lam_star(U_GRID[0])[0], 0.0), 1)
    se1 = bank.se_w(Params(U_GRID[-1], lam_star(U_GRID[-1])[0], 0.0), 1)
    upper, lower = h3_target + tol_h3, h3_target - tol_h3
    not_reached = {"target_reached": False, "calibration_valid": True}
    if vals[0] - 2.0 * se0 > upper:
        return CalResult({"h3": dict(not_reached), "h1": dict(undetermined)}, None, None, side="above",
                         k0=k0_reference(bank, lam_star(U_GRID[0]), h1_target, tol_h1))
    if vals[-1] + 2.0 * se1 < lower:
        return CalResult({"h3": dict(not_reached), "h1": dict(undetermined)}, None, None, side="below")
    if not (vals[0] <= upper and vals[-1] >= lower):
        return CalResult({"h3": {"target_reached": None, "calibration_valid": True}, "h1": dict(undetermined)}, None, None,
                         ambiguous=True)
    # reachable: the bisection and the precision rule as before
    outer = solve(lambda g: [path(u) for u in g], path, U_GRID, h3_target, increasing=True, tol=tol_h3,
                  accept=lambda u, v: _refinable(bank, Params(u, lam_star(u)[0], 0.0), 1, h3_target, tol_h3))
    flags = {"h3": {"target_reached": outer.reached, "calibration_valid": outer.valid}}
    if not (outer.reached and outer.valid):
        flags["h1"] = {"target_reached": False, "calibration_valid": False}
        return CalResult(flags, None, None, side="not_applicable")
    u_star = outer.x
    a_star, inner_res = lam_star(u_star)
    params = Params(u_star, a_star, 0.0)
    flags["h1"] = {"target_reached": bool(inner_res.reached), "calibration_valid": bool(inner_res.valid)}
    # final step: both conditions again at (kappa*, lambda*(kappa*))
    h3_ok = _precise_two_sided(bank, params, 1, h3_target, tol_h3)
    h1_ok = (bank.macro(params) - 2.0 * bank.se_w(params, 0) >= h1_target - tol_h1) and bank.macro(params) >= h1_target
    all_flags = all(v for t in flags.values() for v in t.values())
    precise = {"h3": bool(h3_ok), "h1": bool(h1_ok)}
    if all_flags and all(precise.values()):
        bank.verify(params, True)
        return CalResult(flags, params, precise, freeze(params), side="not_applicable")
    return CalResult(flags, params if all_flags else None, precise if all_flags else None, side="not_applicable")


def _k0_imprecise(result: CalResult) -> bool:
    """An `above` classification whose K0 reference was reached and valid but not precise: the bank grows (same rule)."""
    k0 = result.k0
    return (result.side == "above" and k0 is not None and k0.status == "not_run"
            and k0.flags.get("calibration_valid") is True and k0.flags.get("calibration_precise") is False)


def run_with_growth(bank: Bank, driver, sizes=SIZES) -> tuple:
    """Run `driver(bank)` at the bank sizes in order until the precision rule is met or a flag is false (then precision is not
    assessed). An ambiguous end-point classification of the joint scenario grows the bank by the same rule and classifies again;
    still ambiguous at the largest size it becomes `indeterminate` (reachability undetermined). Returns (CalResult, final_size);
    the precision flag stays False if it is still not met at the largest size. The sealed runner never writes the size."""
    result = None
    for size in sizes:
        bank.grow(size)
        result = driver(bank)
        if result.ambiguous:
            continue
        if _k0_imprecise(result):  # the K0 reference of the `above` case follows the same growth rule (designer, before run 2)
            continue
        if result.precise is None or all(result.precise.values()):
            return result, size
    if result.ambiguous:
        result = replace(result, ambiguous=False, side="indeterminate")
    return result, sizes[-1]
