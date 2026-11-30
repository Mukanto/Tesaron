"""SEALED evaluation-sufficiency check of F-fold atom-cluster cross-fitting (milestone 1d, part 2).

    py -m audit.v06.sealed_eligibility --n N --out FILE [--quick]

This is the only v0.6 module allowed to read a generated world's truth, and only inside `claim_labels`: a claim (ch, atom) is
correct iff (ch is POS and the atom is true) or (ch is NEG and the atom is false), by `World.truth`. The development runner
(`audit.v06.dev_runner`) never imports this module, and this module imports no AUC and no metric code of v0.6.

For each valid world (m = 4, omega = 1.00; the first draws valid at omega = 1.00 of the seed sequence 700000 + i / 710000 + i /
split 720000 + i), each F in G_F = (2, ..., 8) and each evaluation fold f of the balanced atom-cluster assignment: the evaluation
claim universe of fold f (fold f's reports plus the shared class units, all source supports 1.0: the claim set does not depend
on positive supports), the OC / OR / D groups and the labels. A fold is eligible iff each of OC, OR and D holds at least one
correct and at least one wrong claim; a world is eligible for F iff all its F folds are eligible.

Output, per F ONLY: n_worlds, n_eligible_worlds, eligibility_rate and, for each component, the number of worlds in which that
component failed in at least one fold. Never a count of correct or wrong claims, a claim, an atom or a per-fold label count.
The output layer is a recursive allowlist (`ALLOWED_KEYS`); the console shows progress lines only.
"""

from __future__ import annotations

import argparse
import platform
import sys
import time
from pathlib import Path

import numpy as np

from audit.v04.diagnosis import StudyCheckError, inside, write_json_new
from audit.v05.worlds import build_v05, check_valid_v05
from audit.v06 import seeds as SEEDS
from audit.v06.allowlist import OutputRefused, validate
from audit.v06.drawing import MAX_DRAWS, WORLD_M, WorldSetError, encode_at
from audit.v06.folds import fold_reports_balanced, split_relation_atoms_balanced
from audit.v06.foldstudy import G_F, G_F_QUICK
from audit.v06.groups import GROUPS, assign_groups
from audit.v06.outer import inputs_of
from audit.v06.seeds import dev_seeds
from audit.v06.universe import InvariantViolation, common_universe, evaluate_pass
from tesaron.enums import Channel
from tesaron.worlds import WorldGenerationError

__all__ = ["ALLOWED_KEYS", "ROOT", "claim_labels", "fold_failures", "main", "run_sealed", "validate_output",
           "world_eligibility"]

ROOT = Path(__file__).resolve().parent.parent.parent
OMEGA = 1.00
N_VALID, N_VALID_QUICK = 100, 2

ALLOWED_KEYS = frozenset({
    "study", "quick", "sealed", "world_m", "omega", "grid_F", "n_valid", "draws", "seeds", "per_F", "runtime_seconds",
    "python", "numpy", "world_base", "enc_base", "split_base", "max_draws", "n_worlds", "n_eligible_worlds",
    "eligibility_rate", "failed_worlds_by_component", "OC", "OR", "D",
})


def validate_output(doc) -> None:
    """Raises OutputRefused unless every key is allowlisted (no count of correct or wrong claims can leave this module)."""
    validate(doc, ALLOWED_KEYS)


# ======================================================================================== the only read of the truth
def claim_labels(world, claims) -> dict:
    """{claim: correct?}: (POS, a) is correct iff a is true, (NEG, a) iff a is false. The only truth read of v0.6."""
    truth = world.truth
    return {c: (bool(truth(c[1])) if c[0] is Channel.POS else not truth(c[1])) for c in claims}


# ============================================================================================== eligibility logic
def fold_failures(groups: dict, labels: dict) -> set:
    """The components among OC, OR, D that lack a correct or a wrong claim. `groups` maps claim -> component and `labels`
    claim -> correct?; both cover the universe."""
    failed = set()
    for g in GROUPS:
        flags = {labels[c] for c, v in groups.items() if v == g}
        if flags != {True, False}:
            failed.add(g)
    return failed


def world_eligibility(world, inputs, n_folds: int, split_seed: int) -> set:
    """The set of components that failed in at least one of the F evaluation folds (empty = the world is eligible for F)."""
    assignment = split_relation_atoms_balanced(inputs.vocab, split_seed, n_folds)
    folds = fold_reports_balanced(inputs.reports, assignment, n_folds)
    support = {s: 1.0 for s in inputs.sources}
    failed: set = set()
    for f in range(n_folds):
        scores = evaluate_pass(inputs.class_units, folds[f], {"all1": support}, inputs.rules, inputs.vocab)
        universe = common_universe(scores)
        groups = assign_groups(universe, inputs.class_units, folds[f])
        failed |= fold_failures(groups, claim_labels(world, universe))
    return failed


# ====================================================================================================== the study
def run_sealed(n_valid: int, log, quick: bool = False, grid=None, max_draws: int = MAX_DRAWS, build=build_v05) -> dict:
    t0 = time.perf_counter()
    grid = tuple(grid if grid is not None else (G_F_QUICK if quick else G_F))
    tally = {F: {"n_worlds": 0, "n_eligible_worlds": 0, "failed": {g: 0 for g in GROUPS}} for F in grid}
    done = draw = 0
    while done < n_valid:
        if draw >= max_draws:
            raise WorldSetError(f"only {done} valid worlds of {n_valid} within {max_draws} draws")
        i = draw
        draw += 1
        world_seed, enc_seed, split_seed = dev_seeds(i)
        try:
            world, ctx, _ = build(world_seed, enc_seed, WORLD_M)
        except WorldGenerationError:
            continue
        ctx_w, enc_w = encode_at(world, ctx, OMEGA)
        ok, _, _ = check_valid_v05(world, ctx_w, enc_w)  # |H| is dropped at once
        if not ok:
            continue
        inputs = inputs_of(world, ctx_w, enc_w)
        for F in grid:
            failed = world_eligibility(world, inputs, F, split_seed)
            t = tally[F]
            t["n_worlds"] += 1
            t["n_eligible_worlds"] += not failed
            for g in failed:
                t["failed"][g] += 1
        done += 1
        log(f"{done} of {n_valid} valid worlds done")
    per_F = {str(F): {"n_worlds": t["n_worlds"], "n_eligible_worlds": t["n_eligible_worlds"],
                      "eligibility_rate": t["n_eligible_worlds"] / t["n_worlds"],
                      "failed_worlds_by_component": dict(t["failed"])} for F, t in tally.items()}
    return {
        "study": "sealed_eligibility",
        "quick": quick,
        "sealed": True,
        "world_m": WORLD_M,
        "omega": OMEGA,
        "grid_F": list(grid),
        "n_valid": done,
        "draws": draw,
        "seeds": {"world_base": SEEDS.WORLD_BASE, "enc_base": SEEDS.ENC_BASE, "split_base": SEEDS.SPLIT_BASE,
                  "max_draws": max_draws},
        "per_F": per_F,
        "runtime_seconds": round(time.perf_counter() - t0, 1),
        "python": platform.python_version(),
        "numpy": np.__version__,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -m audit.v06.sealed_eligibility",
                                 description="Sealed evaluation-sufficiency check of F-fold cross-fitting (reads truth)")
    ap.add_argument("--n", type=int, default=N_VALID, help="valid worlds (default 100)")
    ap.add_argument("--out", type=Path, required=True, help="output .json file; never overwritten")
    ap.add_argument("--quick", action="store_true", help="2 valid worlds, F in (2, 3); not under prereg/ or run/")
    args = ap.parse_args(argv)
    out = args.out
    if args.quick and (inside(out, ROOT / "prereg") or inside(out, ROOT / "run")):
        print("refusing: --quick must not write into prereg/ or run/", file=sys.stderr)
        return 2
    if out.exists():
        print(f"refusing: {out} already exists; the runner never overwrites its output", file=sys.stderr)
        return 2
    t0 = time.perf_counter()

    def log(msg):
        print(f"[{time.perf_counter() - t0:7.1f} s] {msg}", file=sys.stderr, flush=True)

    try:
        doc = run_sealed(N_VALID_QUICK if args.quick else args.n, log, quick=args.quick)
        validate_output(doc)
    except (StudyCheckError, WorldSetError, InvariantViolation, OutputRefused) as exc:
        print(f"STOP: {type(exc).__name__}: {exc}; nothing was written", file=sys.stderr)
        return 3
    write_json_new(out, doc)
    log(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
