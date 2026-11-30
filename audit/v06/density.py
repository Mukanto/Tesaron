"""The v0.6 density rule with the observation share omega (PLAN D4 revised: omega replaces the voided m-grid).

World parameter fixed at v0.5's m = 4. omega is the share of report and feature rows assigned to D_derive (see
`audit.v06.drawing`). With c_{s,w,p}(omega) the number of implicated reports of source s among the D_derive reports of the
training fold of pass p and C_{w,p} = median_s c_s,

    omega* = min { omega in G_OMEGA : median_w C_{w,A}(omega) >= 5 and median_w C_{w,B}(omega) >= 5 }.

Pass A trains on fold A, pass B on fold B; folds are assigned over the sorted relation atoms of the vocabulary, independently
of omega. All omegas of the grid use the same worlds: a draw must be valid at every omega of the grid. If no omega meets the
condition the result is "NO omega IN GRID"; the grid is never extended and there is no fallback. Truth-free: only the counts
c_s of the S-12 estimator are used. The per-world function takes a `WorldInputs`, never a `World`. By default the study stops
after the first omega (ascending) that meets the condition; `all_grid=True` computes the whole grid.
"""

from __future__ import annotations

import time
from fractions import Fraction

from audit.v06.drawing import G_OMEGA, MAX_DRAWS, draw_valid_omega, omega_key
from audit.v06.estimate import c_median, learn_support, median_fraction
from audit.v06.folds import fold_reports, split_relation_atoms
from audit.v06.seeds import dev_seeds

__all__ = ["CRITERION", "G_OMEGA", "GRID_QUICK", "NO_OMEGA", "choose_omega", "run_density", "summarize_omega", "world_c"]

GRID_QUICK = (0.56, 0.60)
N_VALID, N_VALID_QUICK = 100, 2
CRITERION = Fraction(5)
NO_OMEGA = "NO omega IN GRID"


def world_c(i: int, inputs) -> dict:
    """{"C_A", "C_B"} of one world at one omega: the median over the sources of c_s of the estimator trained on fold A, and on
    fold B (the D_derive reports of that fold). Also the estimator's counts of conflict atoms (truth-free)."""
    _, _, split_seed = dev_seeds(i)
    folds = fold_reports(inputs.reports, split_relation_atoms(inputs.vocab, split_seed))
    out = {}
    for fold in ("A", "B"):
        _, rec = learn_support(folds[fold], inputs.class_units, inputs.rules, inputs.vocab, inputs.sources)
        out["C_" + fold] = c_median(rec)
        out["n_conflict_atoms_" + fold] = rec["n_conflict_atoms"]
    return out


def summarize_omega(omega, records: list) -> dict:
    """The per-omega summary: exact medians over the worlds of C_{w,A} and C_{w,B}, and whether both reach the criterion."""
    med_a = median_fraction([r["C_A"] for r in records])
    med_b = median_fraction([r["C_B"] for r in records])
    return {
        "omega": omega,
        "n_valid": len(records),
        "median_C_A": med_a,
        "median_C_B": med_b,
        "meets": med_a >= CRITERION and med_b >= CRITERION,
        "C_A_range": {"min": min(r["C_A"] for r in records), "max": max(r["C_A"] for r in records)},
        "C_B_range": {"min": min(r["C_B"] for r in records), "max": max(r["C_B"] for r in records)},
    }


def choose_omega(per_omega_medians):
    """The smallest omega (ascending) whose two pass medians are both >= 5; NO_OMEGA if none does. `per_omega_medians` maps
    omega to (median_w C_{w,A}, median_w C_{w,B}), a mapping or an iterable of (omega, (median_A, median_B))."""
    items = per_omega_medians.items() if hasattr(per_omega_medians, "items") else per_omega_medians
    for omega, (med_a, med_b) in sorted(items, key=lambda kv: kv[0]):
        if Fraction(med_a) >= CRITERION and Fraction(med_b) >= CRITERION:
            return omega
    return NO_OMEGA


def run_density(n_valid: int, log, grid=G_OMEGA, all_grid: bool = False, max_draws: int = MAX_DRAWS, build=None) -> dict:
    """{"per_omega", "chosen_omega", "grid_computed", "selection"}. The worlds are valid at every omega of `grid` (so the
    world set does not depend on where the study stops); omega is computed ascending and the study stops at the first omega
    that meets unless `all_grid`."""
    grid = tuple(sorted(grid))
    kwargs = {} if build is None else {"build": build}
    sel = draw_valid_omega(grid, n_valid, log, max_draws, **kwargs)
    per_omega, done = {}, []
    for omega in grid:
        t0 = time.perf_counter()
        records = [world_c(i, by_omega[omega]) for i, by_omega in sel["worlds"]]
        per_omega[omega] = summarize_omega(omega, records)
        done.append(omega)
        log(f"omega = {omega_key(omega)} finished in {time.perf_counter() - t0:.1f} s")
        if per_omega[omega]["meets"] and not all_grid:
            break
    chosen = choose_omega({w: (s["median_C_A"], s["median_C_B"]) for w, s in per_omega.items()})
    selection = {k: sel[k] for k in ("draws", "generator_failed", "n_rejected_draws", "by_omega")}
    return {"per_omega": per_omega, "chosen_omega": chosen, "grid_computed": done, "selection": selection}
