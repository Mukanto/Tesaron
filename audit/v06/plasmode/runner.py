"""SEALED plasmode runner of Tesaron v0.6 (PLAN D5, "Designer's plasmode procedure" and its implementation contract).

    py -m audit.v06.plasmode.runner --out FILE [--workers K] [--quick]

Population: the 100 development worlds of the F study (the first 100 draws valid at omega = 1.00; m = 4, F = 4 balanced folds).
Workers (`audit.v06.plasmode.pool`) build their worlds and their label interface themselves and return only world-level statistic
arrays in memory. The run: calibration of the joint scenario J (nested) and of the H1-only scenario H on separate calibration
banks (seeds 760000 + i); then, from the frozen parameters, power banks (770000 + i) for J, H, K0 (the opportunity-conditional
blame null) and HB (the H1 boundary); the two-fold SD variance stress on J's bank; and the simulated experiments (780000).
Nothing intermediate is written; the console shows progress counters only; the one JSON passes the recursive key allowlist
(`audit.v06.plasmode.output`) and is never written over an existing file.

--quick: 2 worlds, calibration bank 2 draws, power bank 4 draws, 20 experiments, N grid {30, 35}; refused under prereg/ or run/;
the output omits all curve values and N's (only flags, counts, timing).
"""

from __future__ import annotations

import argparse
import platform
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from audit.v04.diagnosis import inside
from audit.v06 import seeds as SEEDS
from audit.v06.drawing import MAX_DRAWS, WORLD_M, draw_valid_omega
from audit.v06.plasmode import banks as BK
from audit.v06.plasmode import calibrate as CAL
from audit.v06.plasmode import experiments as EXP
from audit.v06.plasmode.output import K0_LABEL, S_ARM, OutputRefused, progress, stop, write_output
from audit.v06.plasmode.pool import OMEGA, LocalPool, WorldPool
from audit.v06.plasmode.simulate import CAL_BASE, N_S_PERM, POWER_BASE, SCENARIO
from audit.v06.plasmode.structure import N_FOLDS
from audit.v06.ttest import wilson_ucb

__all__ = ["Config", "FULL", "QUICK", "ROOT", "main", "run_plasmode"]

ROOT = Path(__file__).resolve().parent.parent.parent.parent
PROGRESS_EVERY = 25  # a progress line every 25th evaluation request


@dataclass(frozen=True)
class Config:
    n_worlds: int
    cal_sizes: tuple
    power_draws: int
    n_experiments: int
    n_grid: tuple
    quick: bool
    h1_target: float = CAL.H1_TARGET  # the design targets; only the tests of the machinery on toy structures change them
    h3_target: float = CAL.H3_TARGET
    tol_h1: float = CAL.TOL_H1
    tol_h3: float = CAL.TOL_H3


FULL = Config(n_worlds=100, cal_sizes=CAL.SIZES, power_draws=BK.BANK_DRAWS, n_experiments=EXP.N_EXPERIMENTS,
              n_grid=EXP.N_GRID, quick=False)
QUICK = Config(n_worlds=2, cal_sizes=(2,), power_draws=4, n_experiments=20, n_grid=(30, 35), quick=True)


class _Counting:
    """The evaluator seen by the calibration and the banks; counts its calls (the progress counter)."""

    def __init__(self, pool, label: str):
        self.pool, self.label, self.calls = pool, label, 0
        self.n_worlds = pool.n_worlds

    def evaluate(self, *args):
        self.calls += 1
        if self.calls == 1 or self.calls % PROGRESS_EVERY == 0:
            progress(self.label, self.calls, 0)
        return self.pool.evaluate(*args)


def _flags(result: CAL.CalResult, targets) -> dict:
    out = {}
    for t in targets:
        f = result.flags.get(t, {"target_reached": None, "calibration_valid": None})  # None: not determined / not evaluated
        out[t] = {"target_reached": None if f["target_reached"] is None else bool(f["target_reached"]),
                  "calibration_valid": None if f["calibration_valid"] is None else bool(f["calibration_valid"]),
                  "calibration_precise": None if result.precise is None else bool(result.precise.get(t, False)),
                  "verified": None}
    return out


def _all_true(flags: dict) -> bool:
    return all(v is True for t in flags.values() for v in t.values())


def _curve_rows(successes, n_exp: int) -> dict:
    return EXP.curve(successes, n_exp)


def _n_status(n_grid, lcb) -> dict:
    n = EXP.n_required(n_grid, lcb)
    return {"N": n, "status": "ok" if n is not None else "above_300"}


K0_SCREEN_LIMIT = 0.10  # U_Wilson,95%(P_K0(R1 and R3)) <= 0.10 at N0 (PLAN, "K0 stop rule"); a screen, not a type-I claim


def _k0_screen(n0: dict, curves: dict, grid, n_exp: int) -> dict:
    """The K0 screen at the candidate N0 = max(N_H1, N_joint): K0's R1 and R3 successes at that N and the one-sided 95% Wilson
    upper bound. Reported only: it changes no N and nothing else. Not evaluated (null fields) if N0 is not produced or K0's curve
    is not released."""
    if n0["status"] != "ok" or "K0" not in curves or n0["N"] not in tuple(grid):
        return {"status": "not_evaluated", "N": None, "successes": None, "upper": None, "pass": None}
    k = int(curves["K0"]["R1R3"]["successes"][tuple(grid).index(n0["N"])])
    upper = wilson_ucb(k, n_exp)
    return {"status": "evaluated", "N": n0["N"], "successes": k, "upper": upper, "pass": bool(upper <= K0_SCREEN_LIMIT)}


def run_plasmode(pool, cfg: Config, t0: float | None = None) -> dict:
    """The whole sealed run on an evaluator `pool` (WorldPool or LocalPool); returns the open document."""
    t0 = time.perf_counter() if t0 is None else t0
    timing = {}
    mark = time.perf_counter()

    # ------------------------------------------------------------------------------------------------- calibrations
    cal_ev = _Counting(pool, "calibration evaluations")
    res_j, _ = CAL.run_with_growth(CAL.Bank(cal_ev, SCENARIO["J"], cfg.cal_sizes[0]),
                                   lambda b: CAL.calibrate_joint(b, cfg.h1_target, cfg.h3_target, cfg.tol_h1, cfg.tol_h3), cfg.cal_sizes)
    res_h, _ = CAL.run_with_growth(CAL.Bank(cal_ev, SCENARIO["H"], cfg.cal_sizes[0]),
                                   lambda b: CAL.calibrate_h(b, cfg.h1_target, cfg.tol_h1), cfg.cal_sizes)
    flags = {"J": _flags(res_j, ("h3", "h1")), "H": _flags(res_h, ("h1",)),
             "K0": {"h1": {"target_reached": None, "calibration_valid": None, "calibration_precise": None, "verified": None}}}
    side = res_j.side if res_j.side in CAL.SIDES else "indeterminate"
    k0_status, k0_released = "not_run", False
    timing["calibration"] = round(time.perf_counter() - mark, 1)
    mark = time.perf_counter()
    progress("phase done", 1, 3)

    # ----------------------------------------------------------------------------------------------- power banks
    pb_ev = _Counting(pool, "power bank draws")
    banks: dict = {}
    scenarios_run = {name: False for name in SCENARIO}
    if res_j.frozen is not None:
        banks["J"] = BK.generate_power_bank(pb_ev, "J", res_j.frozen, cfg.power_draws, True)
        for t, ok in BK.verify_j(banks["J"], cfg.h1_target, cfg.h3_target, cfg.tol_h1, cfg.tol_h3).items():
            flags["J"][t]["verified"] = ok
        banks["K0"] = BK.generate_power_bank(pb_ev, "K0", BK.derive_k0(res_j.frozen), cfg.power_draws, True)
        scenarios_run.update(J=True, K0=True)
        k0_status, k0_released = "run_with_joint", True
    elif side == "above" and res_j.k0 is not None:  # J is not run; K0 runs on its own as a diagnostic reference scenario
        k0 = res_j.k0
        k0_status = k0.status
        flags["K0"]["h1"].update({k: k0.flags[k] for k in ("target_reached", "calibration_valid", "calibration_precise")})
        if k0.frozen is not None:
            banks["K0"] = BK.generate_power_bank(pb_ev, "K0", k0.frozen, cfg.power_draws, True)
            flags["K0"]["h1"]["verified"] = BK.verify_k0(banks["K0"], cfg.h1_target, cfg.tol_h1)
            k0_released = bool(flags["K0"]["h1"]["verified"])  # the curves are released only if verified; never an N
            scenarios_run["K0"] = True
    elif side == "not_evaluated_h1_gate" and res_j.k0 is not None:  # the H1 condition fails at kappa = 0: K0 cannot run
        k0_status = res_j.k0.status
        flags["K0"]["h1"].update({k: res_j.k0.flags[k] for k in ("target_reached", "calibration_valid", "calibration_precise")})
    if res_h.frozen is not None:
        banks["H"] = BK.generate_power_bank(pb_ev, "H", res_h.frozen, cfg.power_draws, False)
        flags["H"]["h1"]["verified"] = BK.verify_h(banks["H"], cfg.h1_target, cfg.tol_h1)["h1"]
        banks["HB"] = BK.generate_power_bank(pb_ev, "HB", BK.derive_hb(res_h.frozen), cfg.power_draws, False)
        scenarios_run.update(H=True, HB=True)
    timing["power_banks"] = round(time.perf_counter() - mark, 1)
    mark = time.perf_counter()
    progress("phase done", 2, 3)

    # ------------------------------------------------------------------------------ variance stress, experiments
    j_ok = "J" in banks and _all_true(flags["J"])
    h_ok = "H" in banks and _all_true(flags["H"])
    auc_s_prime_valid = None
    delta2 = None
    if "J" in banks:
        delta2, auc_s_prime_valid = BK.variance_stress(banks["J"])
    curves, monotone, n_out = {}, {}, {}
    n_exp, grid = cfg.n_experiments, cfg.n_grid

    def add(name: str, rows: dict) -> None:
        curves[name] = {k: _curve_rows(v, n_exp) for k, v in rows.items()}
        monotone[name] = {k: EXP.monotone_within_mc(curves[name][k]["p_hat"], n_exp) for k in rows}

    ex = dict(n_grid=grid, n_exp=n_exp, exhausted_ok=cfg.quick)
    if h_ok:
        add("H", {"R1": EXP.run_curves(banks["H"][:, :, 0], {}, SCENARIO["H"], **ex)["R1"]})
        add("HB", {"R1": EXP.run_curves(banks["HB"][:, :, 0], {}, SCENARIO["HB"], **ex)["R1"]})
    if j_ok:
        deltas = {"J1x": banks["J"][:, :, 1]}
        if auc_s_prime_valid:
            deltas["J2x"] = delta2
        res = EXP.run_curves(banks["J"][:, :, 0], deltas, SCENARIO["J"], **ex)
        add("J1x", {"R1": res["R1"], "R1R3": res["J1x"]})
        if auc_s_prime_valid:
            add("J2x", {"R1": res["R1"], "R1R3": res["J2x"]})
    if "K0" in banks and k0_released:
        res = EXP.run_curves(banks["K0"][:, :, 0], {"K0": banks["K0"][:, :, 1]}, SCENARIO["K0"], **ex)
        add("K0", {"R1": res["R1"], "R1R3": res["K0"]})
    timing["experiments"] = round(time.perf_counter() - mark, 1)
    progress("phase done", 3, 3)

    # ------------------------------------------------------------------------------------------------- the N's
    def n_of(name: str, key: str, allowed: bool) -> dict:
        if not allowed or name not in curves:
            return {"N": None, "status": "not_produced"}
        return _n_status(grid, curves[name][key]["lcb"])

    n_out["N_H1"] = n_of("H", "R1", h_ok)
    n_out["N_joint"] = n_of("J2x", "R1R3", j_ok and bool(auc_s_prime_valid))
    parts = (n_out["N_H1"], n_out["N_joint"])
    if any(p["status"] == "not_produced" for p in parts):
        n_out["N0"] = {"N": None, "status": "not_produced"}
    elif any(p["status"] == "above_300" for p in parts):
        n_out["N0"] = {"N": None, "status": "above_300"}
    else:
        n_out["N0"] = {"N": max(p["N"] for p in parts), "status": "ok"}

    doc = {
        "study": "sealed_plasmode",
        "quick": cfg.quick,
        "sealed": True,
        "world_m": WORLD_M,
        "omega": OMEGA,
        "n_folds": N_FOLDS,
        "n_worlds": pool.n_worlds,
        "sizes": {"calibration_bank_start": cfg.cal_sizes[0], "calibration_bank_max": cfg.cal_sizes[-1],
                  "power_bank_draws": cfg.power_draws, "n_perm": N_S_PERM, "experiments_per_N": n_exp, "grid_N": list(grid),
                  "tolerance_h1": cfg.tol_h1, "tolerance_h3": cfg.tol_h3},
        "seeds": {"calibration_base": CAL_BASE, "power_base": POWER_BASE, "experiment_base": EXP.EXP_BASE,
                  "world_base": SEEDS.WORLD_BASE, "enc_base": SEEDS.ENC_BASE, "split_base": SEEDS.SPLIT_BASE},
        "flags": flags,
        "reachable_H1_target": bool(flags["H"]["h1"]["target_reached"]),
        "reachable_H3_target": flags["J"]["h3"]["target_reached"],  # true, false (above / below) or null (not determined)
        "h3_unreachable_side": side,
        "k0_status": k0_status,
        "k0_label": K0_LABEL,
        "s_arm": S_ARM,
        "auc_s_prime_valid": auc_s_prime_valid,
        "scenarios_run": scenarios_run,
        "timing": timing,
        "runtime_seconds": round(time.perf_counter() - t0, 1),
        "python": platform.python_version(),
        "numpy": np.__version__,
    }
    if not cfg.quick:
        doc["decision_rule"] = "one-sided 95% Wilson lower bound >= 0.80 here and at every larger grid N"
        doc["lcb_threshold"] = EXP.THRESHOLD
        doc["curves"] = curves
        doc["monotone_within_mc"] = monotone
        doc["N"] = n_out
        doc["k0_screen"] = _k0_screen(n_out["N0"], curves, grid, n_exp)
    return doc


def _world_indices(n_valid: int) -> list:
    sel = draw_valid_omega((OMEGA,), n_valid, lambda msg: None, MAX_DRAWS, keep=())
    return [i for i, _ in sel["worlds"]]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -m audit.v06.plasmode.runner",
                                 description="Sealed plasmode of Tesaron v0.6 (reads truth; releases only the open outputs)")
    ap.add_argument("--out", type=Path, required=True, help="output .json file; never overwritten")
    ap.add_argument("--workers", type=int, default=1, help="worker processes (0 = in this process); results do not depend on it")
    ap.add_argument("--quick", action="store_true", help="smoke mode: 2 worlds, tiny banks; not under prereg/ or run/")
    args = ap.parse_args(argv)
    out = args.out
    if args.quick and (inside(out, ROOT / "prereg") or inside(out, ROOT / "run")):
        stop("quick_path")
        return 2
    if out.exists():
        stop("exists")
        return 2
    cfg = QUICK if args.quick else FULL
    t0 = time.perf_counter()
    pool = None
    try:
        indices = _world_indices(cfg.n_worlds)
        pool = WorldPool(indices, args.workers) if args.workers >= 1 else LocalPool(indices)
        pool.build(lambda done, total: progress("worlds built", done, total))
        doc = run_plasmode(pool, cfg, t0)
        write_output(out, doc)
    except OutputRefused:
        stop("refused")
        return 3
    except Exception as exc:  # noqa: BLE001 - a sealed run reports a constant line and the exception's class name only
        stop("failed", type(exc).__name__)
        return 3
    finally:
        if pool is not None:
            pool.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
