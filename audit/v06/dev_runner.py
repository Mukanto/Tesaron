"""Development runner of Tesaron v0.6: structural reports only (PLAN section 7, redaction boundary D).

    py -m audit.v06.dev_runner structural --n N --omega W --out FILE [--quick]
    py -m audit.v06.dev_runner density    --n N --out FILE [--all] [--quick]
    py -m audit.v06.dev_runner diagnose   --n N --out FILE [--quick]
    py -m audit.v06.dev_runner folds      --n N --out FILE [--quick]
    py -m audit.v06.dev_runner pairs      --n N --out FILE [--quick]

World parameter fixed at v0.5's m = 4; omega is the share of report and feature rows assigned to D_derive (grid
G_OMEGA = 0.56, 0.60, ..., 1.00). The earlier m-grid study is void and has no code path here.
`structural` writes the truth-free structural diagnostics of the cross-fitting design at one omega (group counts, score
variability, source-path sensitivity, tie groups, R4 retention, cross-fold overlap, safety-wall exclusions, C_{w,p}).
`density` runs the v0.6 density rule over the grid and reports omega* (the first omega that meets, unless --all). Both studies
use the same worlds: a draw must be valid at every omega of the grid (of the whole G_OMEGA for `structural`). This runner has
no access to the AUC functions: it computes no AUC, reads no truth label of a generated world, and compares no arms by
performance. Its output layer is a recursive allowlist (`ALLOWED_KEYS`): the JSON is written only if every key is allowlisted
and no list of anything but numbers occurs, so no claim, atom or row id can leave the runner.

`diagnose` is the truth-free diagnosis of why the training-fold blame counts are low (`audit.v06.diagnosis`): estimator
decomposition, rule instances cut by the split, single-supply shares, for every omega of the grid.

`folds` is the training-sufficiency study of F-fold atom-cluster cross-fitting (`audit.v06.foldstudy`; m = 4, omega = 1.00,
F in 2..8, worlds valid at omega = 1.00). Evaluation sufficiency needs labels and lives in the separate sealed module
`audit.v06.sealed_eligibility`, which this runner never imports.

`pairs` is the structural support audit of the matched within-pair H3 (`audit.v06.pairstudy`, `audit.v06.pairs`; m = 4, omega = 1.00,
F = 4, worlds valid at omega = 1.00): the weighted within-pair distances of the optimal pairing of the eight sources, within-pair
differences of M_s / n_s, n_s and M_s relative to their spread, the within-pair differences of the evaluation-side structural access
and coverage profile (r^OC, k^OR, k^D) with the counts of world-folds where each is constant, the best - second-best gap and
|Omega| = 16. Counts and ratios only; no label, no degree, no AUC.

--quick: 2 valid worlds (structural at the given omega; density over omega in (0.56, 0.60), whole grid computed; diagnose at
omega in (0.56, 1.00); folds with F in (2, 3)); the output may not be written under prereg/ or run/. Console: progress lines on stderr only. The output file is never overwritten; a
failed check writes nothing.
"""

from __future__ import annotations

import argparse
import platform
import sys
import time
from fractions import Fraction
from pathlib import Path

import numpy as np

from audit.v04.diagnosis import StudyCheckError, inside, write_json_new
from audit.v06 import density as DEN
from audit.v06.allowlist import OutputRefused, validate
from audit.v06.diagnosis import aggregate_diagnosis, diagnose_world
from audit.v06 import seeds as SEEDS
from audit.v06 import foldstudy as FS
from audit.v06 import pairstudy as PS
from audit.v06.drawing import G_OMEGA, MAX_DRAWS, WORLD_M, WorldSetError, draw_valid_omega, omega_key
from audit.v06.structural import aggregate_structural, world_structure
from audit.v06.universe import InvariantViolation

__all__ = ["ALLOWED_KEYS", "ROOT", "OutputRefused", "main", "run_density_study", "run_diagnosis_study", "run_folds_study",
           "run_pairs_study", "run_structural_study", "validate_output"]

# ===================================================================================================== output layer
ALLOWED_KEYS = frozenset({
    # document
    "study", "quick", "omega", "world_m", "n_valid", "draws", "rejected", "seeds", "aggregate", "runtime_seconds", "python",
    "numpy", "grid", "grid_computed", "criterion", "stop_rule", "per_omega", "chosen_omega", "all_grid", "plan",
    "world_base", "enc_base", "split_base", "test_vector_base", "half_base", "max_draws",
    # rejected draws: counts only, per omega and per reason (the reasons the frozen validity rule and generator return)
    "generator_failed", "n_rejected_draws", "by_omega", "pcm_unusable", "h_too_small",
    # summary statistics and groups, passes, folds
    "n", "n_undefined", "min", "median", "max", "world", "pass", "OC", "OR", "D", "A", "B",
    # per-world structural fields
    "n_reports", "n_reports_fold", "reports_per_source_fold", "r4_instances_passes", "r4_instances_full", "r4_retention",
    "claims_scored_twice", "claims_scored_once", "jaccard", "atom_report_overlap", "C_trainA", "C_trainB",
    # per-pass structural fields
    "n_universe", "n_claims", "d_composition", "rel_pos", "rel_neg", "cls_pos", "cls_neg", "variability_share",
    "path_sensitive_share", "tie_histogram", "r4_instances", "closure_overlap_share", "wall_excluded", "class_atoms",
    "relation_atoms", "wall_remaining", "C", "n_s", "n_conflict_atoms",
    # density summary
    "median_C_A", "median_C_B", "meets", "C_A_range", "C_B_range",
    # diagnosis (milestone 1c)
    "sum", "estimator", "cut", "single", "full", "half1", "half2", "foldA", "foldB", "conflict_class", "direct",
    "one_derived", "both_derived", "derived_by_rule", "R1", "R2", "R3", "R4", "R5", "R6", "implicated", "total", "own_atom",
    "remote", "counts", "retained", "head_cut", "premises_cut", "all", "R_cut", "R_retain", "n_facts", "n_single",
    "P_single", "pooled", "pos", "neg", "per_source",
    # fold study (milestone 1d, part 1)
    "grid_F", "per_F", "n_folds", "fold_median_C", "fold_C_range", "min_fold_median_C", "E_train", "eval_reports",
    "eval_source_min", "eval_source_median",
    # support audit of the matched within-pair H3
    "n_world_folds", "pair_distance", "smallest", "second", "third", "largest", "pooled", "total", "pair_diff", "M_over_n", "M",
    "access_diff", "oc_score_sensitivity", "gap", "ties", "constant", "undefined", "omega_size", "count_16", "q1", "q3",
})
ROOT = Path(__file__).resolve().parent.parent.parent


def validate_output(doc) -> None:
    """Raises OutputRefused unless every key of `doc` (at any depth) is allowlisted, every list holds only numbers and no
    string looks like an atom, a row id, an entity or a source name."""
    validate(doc, ALLOWED_KEYS)


def _plain(obj):
    """JSON-ready copy: Fractions become floats (exact for the half-integer medians of counts), numpy scalars Python ones."""
    if isinstance(obj, Fraction):
        return float(obj)
    if isinstance(obj, dict):
        return {str(k): _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj)
    return obj


# ========================================================================================================= studies
SEED_NOTE = {"world_base": SEEDS.WORLD_BASE, "enc_base": SEEDS.ENC_BASE, "split_base": SEEDS.SPLIT_BASE,
             "test_vector_base": SEEDS.TEST_VECTOR_BASE, "half_base": SEEDS.HALF_BASE, "max_draws": MAX_DRAWS}
DIAGNOSE_GRID_QUICK = (0.56, 1.00)


def _selection(sel: dict) -> dict:
    return {"generator_failed": sel["generator_failed"], "n_rejected_draws": sel["n_rejected_draws"],
            "by_omega": sel["by_omega"]}


def run_structural_study(n_valid: int, omega, log, quick: bool = False, max_draws: int = MAX_DRAWS, build=None) -> dict:
    """The structural diagnostics at one omega of G_OMEGA. The worlds are those valid at every omega of G_OMEGA (the same
    world set as the density study)."""
    if omega not in G_OMEGA:
        raise ValueError(f"omega must be a value of the grid {G_OMEGA}")
    t0 = time.perf_counter()
    kwargs = {} if build is None else {"build": build}
    sel = draw_valid_omega(G_OMEGA, n_valid, log, max_draws, keep=(omega,), **kwargs)
    records = []
    for i, by_omega in sel["worlds"]:
        records.append(world_structure(i, by_omega[omega]))
        log(f"omega = {omega_key(omega)}: structure of {len(records)} of {n_valid} worlds done")
    doc = {
        "study": "structural",
        "quick": quick,
        "world_m": WORLD_M,
        "omega": omega,
        "n_valid": len(records),
        "draws": sel["draws"],
        "rejected": _selection(sel),
        "seeds": dict(SEED_NOTE),
        "aggregate": aggregate_structural(records),
        "runtime_seconds": round(time.perf_counter() - t0, 1),
        "python": platform.python_version(),
        "numpy": np.__version__,
    }
    return _plain(doc)


def run_density_study(n_valid: int, log, quick: bool = False, all_grid: bool = False, grid=None,
                      max_draws: int = MAX_DRAWS, build=None) -> dict:
    t0 = time.perf_counter()
    grid = grid if grid is not None else (DEN.GRID_QUICK if quick else DEN.G_OMEGA)
    all_grid = all_grid or quick
    res = DEN.run_density(n_valid, log, grid, all_grid, max_draws, build)
    doc = {
        "study": "density",
        "quick": quick,
        "all_grid": all_grid,
        "world_m": WORLD_M,
        "grid": list(grid),
        "grid_computed": res["grid_computed"],
        "n_valid": n_valid,
        "draws": res["selection"]["draws"],
        "rejected": _selection(res["selection"]),
        "criterion": "median over worlds of C_{w,A} >= 5 and median over worlds of C_{w,B} >= 5, C = median over sources of c_s",
        "stop_rule": "ascending omega, stop at the first omega that meets unless all_grid; the grid is never extended",
        "seeds": dict(SEED_NOTE),
        "per_omega": {omega_key(w): s for w, s in res["per_omega"].items()},
        "chosen_omega": res["chosen_omega"],
        "runtime_seconds": round(time.perf_counter() - t0, 1),
        "python": platform.python_version(),
        "numpy": np.__version__,
    }
    return _plain(doc)


def run_diagnosis_study(n_valid: int, log, quick: bool = False, max_draws: int = MAX_DRAWS, build=None) -> dict:
    """The truth-free diagnosis at every omega of G_OMEGA (quick: 0.56 and 1.00). The worlds are those valid at every omega of
    G_OMEGA (the same world set as the other studies)."""
    t0 = time.perf_counter()
    omegas = DIAGNOSE_GRID_QUICK if quick else G_OMEGA
    kwargs = {} if build is None else {"build": build}
    sel = draw_valid_omega(G_OMEGA, n_valid, log, max_draws, keep=omegas, **kwargs)
    per_omega = {}
    for omega in omegas:
        records = []
        for i, by_omega in sel["worlds"]:
            records.append(diagnose_world(i, by_omega[omega]))
        per_omega[omega_key(omega)] = aggregate_diagnosis(records)
        log(f"omega = {omega_key(omega)}: diagnosis of {len(records)} worlds done")
    doc = {
        "study": "diagnosis",
        "quick": quick,
        "world_m": WORLD_M,
        "grid": list(omegas),
        "n_valid": n_valid,
        "draws": sel["draws"],
        "rejected": _selection(sel),
        "seeds": dict(SEED_NOTE),
        "per_omega": per_omega,
        "runtime_seconds": round(time.perf_counter() - t0, 1),
        "python": platform.python_version(),
        "numpy": np.__version__,
    }
    return _plain(doc)


def run_folds_study(n_valid: int, log, quick: bool = False, grid=None, max_draws: int = MAX_DRAWS, build=None) -> dict:
    """Training sufficiency of F-fold cross-fitting at m = 4, omega = 1.00 (every F of the grid is computed)."""
    t0 = time.perf_counter()
    grid = grid if grid is not None else (FS.G_F_QUICK if quick else FS.G_F)
    kwargs = {} if build is None else {"build": build}
    sel = draw_valid_omega((1.00,), n_valid, log, max_draws, keep=(1.00,), **kwargs)
    records = []
    for i, by_omega in sel["worlds"]:
        records.append(FS.world_fold_study(i, by_omega[1.00], grid))
        log(f"fold study of {len(records)} of {n_valid} worlds done")
    doc = {
        "study": "folds",
        "quick": quick,
        "world_m": WORLD_M,
        "omega": 1.00,
        "grid_F": list(grid),
        "n_valid": len(records),
        "draws": sel["draws"],
        "rejected": _selection(sel),
        "criterion": "E_train for a given F: the minimum over evaluation folds f of the median over worlds of C_{w,f} is at least 5",
        "seeds": dict(SEED_NOTE),
        "per_F": {str(F): s for F, s in FS.aggregate_fold_study(records, grid).items()},
        "runtime_seconds": round(time.perf_counter() - t0, 1),
        "python": platform.python_version(),
        "numpy": np.__version__,
    }
    return _plain(doc)


def run_pairs_study(n_valid: int, log, quick: bool = False, max_draws: int = MAX_DRAWS, build=None) -> dict:
    """The structural support audit of the matched within-pair H3 at m = 4, omega = 1.00, F = 4."""
    t0 = time.perf_counter()
    kwargs = {} if build is None else {"build": build}
    sel = draw_valid_omega((1.00,), n_valid, log, max_draws, keep=(1.00,), **kwargs)
    records = []
    for i, by_omega in sel["worlds"]:
        records.append(PS.world_pair_study(i, by_omega[1.00]))
        log(f"pair audit of {len(records)} of {n_valid} worlds done")
    doc = {
        "study": "pairs",
        "quick": quick,
        "world_m": WORLD_M,
        "omega": 1.00,
        "n_folds": PS.N_FOLDS,
        "n_valid": len(records),
        "draws": sel["draws"],
        "rejected": _selection(sel),
        "seeds": dict(SEED_NOTE),
        "aggregate": PS.aggregate_pair_study(records),
        "runtime_seconds": round(time.perf_counter() - t0, 1),
        "python": platform.python_version(),
        "numpy": np.__version__,
    }
    return _plain(doc)


# ============================================================================================================ the CLI
def _omega(text: str):
    """The grid value with this spelling ("0.56" or "0.6"), as the float literal of G_OMEGA."""
    try:
        x = float(text)
    except ValueError:
        x = None
    for w in G_OMEGA:
        if omega_key(w) == text or (x is not None and abs(x - w) < 1e-9):
            return w
    raise argparse.ArgumentTypeError(f"omega must be one of {', '.join(omega_key(w) for w in G_OMEGA)}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -m audit.v06.dev_runner",
                                 description="Structural development reports of Tesaron v0.6 (no AUC, no truth)")
    sub = ap.add_subparsers(dest="command", required=True)
    st = sub.add_parser("structural", help="truth-free structural diagnostics at one density m")
    st.add_argument("--n", type=int, default=100, help="valid worlds (default 100)")
    st.add_argument("--omega", type=_omega, required=True, help="observation share of the grid (m is fixed at 4)")
    de = sub.add_parser("density", help="the v0.6 density rule over the omega grid 0.56 ... 1.00")
    de.add_argument("--n", type=int, default=DEN.N_VALID, help="valid worlds per m (default 100)")
    de.add_argument("--all", action="store_true", help="compute the whole grid instead of stopping at the first m that meets")
    dg = sub.add_parser("diagnose", help="truth-free diagnosis of the low training-fold blame counts, every omega")
    dg.add_argument("--n", type=int, default=DEN.N_VALID, help="valid worlds (default 100)")
    fo = sub.add_parser("folds", help="training sufficiency of F-fold cross-fitting, F = 2..8, omega = 1.00")
    fo.add_argument("--n", type=int, default=DEN.N_VALID, help="valid worlds (default 100)")
    pa = sub.add_parser("pairs", help="support audit of the matched within-pair H3, omega = 1.00, F = 4")
    pa.add_argument("--n", type=int, default=DEN.N_VALID, help="valid worlds (default 100)")
    for p in (st, de, dg, fo, pa):
        p.add_argument("--out", type=Path, required=True, help="output .json file; never overwritten")
        p.add_argument("--quick", action="store_true", help="2 valid worlds (density: omega in (0.56, 0.60), whole grid); not under prereg/ or run/")
    args = ap.parse_args(argv)

    out = args.out
    if args.quick and (inside(out, ROOT / "prereg") or inside(out, ROOT / "run")):
        print("refusing: --quick must not write into prereg/ or run/", file=sys.stderr)
        return 2
    if out.exists():
        print(f"refusing: {out} already exists; the runner never overwrites its output", file=sys.stderr)
        return 2
    n = DEN.N_VALID_QUICK if args.quick else args.n
    t0 = time.perf_counter()

    def log(msg):
        print(f"[{time.perf_counter() - t0:7.1f} s] {msg}", file=sys.stderr, flush=True)

    try:
        if args.command == "structural":
            doc = run_structural_study(n, args.omega, log, quick=args.quick)
        elif args.command == "diagnose":
            doc = run_diagnosis_study(n, log, quick=args.quick)
        elif args.command == "folds":
            doc = run_folds_study(n, log, quick=args.quick)
        elif args.command == "pairs":
            doc = run_pairs_study(n, log, quick=args.quick)
        else:
            doc = run_density_study(n, log, quick=args.quick, all_grid=args.all)
        validate_output(doc)
    except (StudyCheckError, WorldSetError, InvariantViolation, OutputRefused) as exc:
        print(f"STOP: {type(exc).__name__}: {exc}; nothing was written", file=sys.stderr)
        return 3
    write_json_new(out, doc)
    log(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
