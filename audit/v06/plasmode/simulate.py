"""One synthetic world draw (PLAN D5, "One synthetic world draw") and the parameter objects.

RNG: `numpy.random.SeedSequence(entropy=base + i, spawn_key=(scenario_index, draw_index))` for world i, base = 760000
(calibration) or 770000 (power banks); PCG64. Consumption order within a draw (fixed; independent of every parameter, so draws are
common random numbers across parameter values):
  1. eps: 60 standard normals (one per class atom in sorted order), the same for all four folds;
  2. per fold f = 0..3, in this order:
       a. one uniform per opportunity report of the training fold (reports sorted by row id);
       b. a (P, n_sources) uniform matrix, P = 100: drawn and DISCARDED (run 2 turned it into the random S-arm permutations);
       c. per component OC, OR, D: one random order of its claims (rng.permutation) and then n iid uniform keys (dilution;
          drawn in every scenario, used only when pi > 0).
The statistics of a draw: macro_L and the conditional Delta_H3 = macro_L - mean over the within-pair permutations of macro_S, each
macro the mean over the four folds of the fold macro-AUC; E is computed in the batch and used by no statistic. The S arm is the 2^pairs
(16 for eight sources) ENUMERATED within-pair permutations of `audit.v06.pairs`, identity included (conditional H3, PLAN D5, "after
run 2"): each permutation gets its own scores, its own AUC per component and its own fold macro, and the AUCs are averaged; the
degrees are never averaged. A permutation applies to the whole fold. The (P, n_sources) uniform matrix of step b is still drawn
and DISCARDED, so that every other random number (eps, the blame uniforms, the dilution draws) is bit-identical to run 2 and the L arm
of every scenario reproduces it exactly.

Parameters live on the bounded scales u = 1 - exp(-kappa), A = Phi(lambda_T / sqrt 2), pi (see `mechanisms`). A power bank accepts
only a `FrozenParams`, which only a finished calibration (or `derive_*` of one) can construct.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np

from audit.v06.plasmode.compiled import assert_equal_frozen, evaluate, frozen_scores, reassigned_class_units
from audit.v06.plasmode import mechanisms as MX

__all__ = ["CAL_BASE", "FrozenParams", "N_PERM", "N_S_PERM", "POWER_BASE", "Params", "SCENARIO", "draw_generator", "freeze",
           "simulate_draws"]

CAL_BASE, POWER_BASE = 760000, 770000
N_PERM = MX.N_PERM_DEFAULT  # the width of the discarded uniform matrix of the random-number order (run 2's number of permutations)
N_S_PERM = 16  # the number of S-arm permutations: 2^4 within-pair swaps of the four pairs of eight sources
SCENARIO = {"J": 0, "H": 1, "K0": 2, "HB": 3}  # scenario indices of the spawn keys (calibration uses J = 0 and H = 1)
_TOKEN = object()


class Params(NamedTuple):
    u: float  # 1 - exp(-kappa) in [0, 1]
    A: float  # Phi(lambda_T / sqrt 2) in [0.5, 1]
    pi: float  # dilution in [0, 1]


class FrozenParams:
    """The parameters of a finished calibration (or one derived from it). Cannot be constructed outside this module's
    `freeze` / `derive_*` helpers; a power bank checks the type."""

    __slots__ = ("params",)

    def __init__(self, params: Params, _token=None):
        if _token is not _TOKEN:
            raise TypeError("frozen parameters come only from a finished calibration")
        object.__setattr__(self, "params", Params(*params))

    def __setattr__(self, name, value):
        raise TypeError("frozen parameters are immutable")

    def __repr__(self) -> str:
        return "FrozenParams()"

    def __reduce__(self):
        raise TypeError("frozen parameters are never serialized")


def freeze(params: Params) -> FrozenParams:
    """Called only by the calibration drivers after a finished calibration."""
    return FrozenParams(Params(*params), _TOKEN)


def draw_generator(base: int, world_index: int, scenario: int, draw: int) -> np.random.Generator:
    ss = np.random.SeedSequence(entropy=base + world_index, spawn_key=(scenario, draw))
    return np.random.Generator(np.random.PCG64(ss))


def _draw_randomness(struct, rng, n_perm: int) -> tuple:
    """(eps, [per fold: (uniforms, orders, keys)]) in the documented consumption order. The (n_perm, n_sources) uniform matrix of each
    fold is drawn and discarded (the S arm is enumerated, not random; the draw keeps every later number identical to run 2)."""
    eps = rng.standard_normal(len(struct.class_atoms))
    per_fold = []
    for fold in struct.folds:
        u = rng.random(fold.opp_source.size)
        rng.random((n_perm, len(struct.sources)))  # discarded
        orders, keys = [], []
        for rows in fold.comp_rows:
            orders.append(rng.permutation(rows.size))
            keys.append(rng.random(rows.size))
        per_fold.append((u, orders, keys))
    return eps, per_fold


def simulate_draws(struct, params: Params, base: int, scenario: int, draws, need_delta: bool, guard: bool,
                   n_perm: int = N_PERM) -> np.ndarray:
    """(len(draws), 2) array: macro_L and Delta_H3 (nan unless `need_delta`) of the given draw indices of one world.
    `guard`: the L arm of every fold is recomputed by the frozen max-min fixpoint and asserted equal (exact)."""
    lam = MX.lambda_of_A(params.A)
    r = MX.r_of_u(params.u)
    pis = [MX.blame_probabilities(f.M, f.W, f.C, r) for f in struct.folds]
    out = np.full((len(draws), 2), np.nan)
    for row, draw in enumerate(draws):
        rng = draw_generator(base, struct.index, scenario, draw)
        eps, per_fold = _draw_randomness(struct, rng, n_perm)
        class_deg = MX.reassign_typicalities(struct.typ_sorted, struct.class_truth, eps, lam)
        cu = reassigned_class_units(struct.class_units, struct.class_atoms, class_deg) if guard else None
        macros = []
        for fold, (u, orders, keys), (pi0, pi1) in zip(struct.folds, per_fold, pis):
            c_tilde = MX.draw_blame(u, fold.opp_source, fold.opp_wrong, pi0, pi1, len(struct.sources))
            d = MX.learned_degrees(fold.n_s, c_tilde)
            scores = evaluate(fold.compiled, class_deg, MX.arm_degrees(d, fold.pair_perms if need_delta else None))
            if guard:
                frozen = frozen_scores(cu, fold.eval_reports, dict(zip(struct.sources, d.tolist())), struct.rules,
                                       struct.vocab)
                assert_equal_frozen(fold.compiled, scores[:, 0], frozen)
            macros.append(MX.fold_macro(scores, fold.comp_rows, fold.comp_correct, orders, keys, params.pi))
        arms = np.mean(macros, axis=0)
        out[row, 0] = arms[0]
        if need_delta:
            out[row, 1] = arms[0] - arms[2:].mean()
    return out
