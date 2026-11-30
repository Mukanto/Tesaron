"""Draws of valid development worlds for the observation-share study (PLAN D4 with omega instead of m).

World parameter: v0.5's m = 4, fixed (`build_v05(world_seed, enc_seed, 4)`). The observation share omega is the share of
report AND feature rows assigned to D_derive: `encode_at` re-encodes the world with `sampling_ratio = 1.0` and
`derive_fraction = omega` through the frozen encoder, so D_derive is nested across omega for one encoder seed.

A draw enters the study only if the frozen v0.5 validity rule (`check_valid_v05`, |H| dropped at once) holds at EVERY omega
of the grid; otherwise it is rejected and the reason is counted per omega. Draw i uses world seed 700000 + i, encoder seed
710000 + i and split seed 720000 + i (`audit.v06.seeds`). The world is held only here; `process`-style consumers get
`WorldInputs`, never a World. (The earlier m-grid study is void: the generator caps q_true = 0.1875 m at 1 for m > 16/3.)
"""

from __future__ import annotations

from dataclasses import replace

from audit.v05.worlds import build_v05, check_valid_v05
from audit.v06.outer import inputs_of
from audit.v06.seeds import dev_seeds
from audit.worldset import MAX_DRAWS, WorldSetError
from tesaron.encoder import encode
from tesaron.worlds import WorldGenerationError

__all__ = ["G_OMEGA", "MAX_DRAWS", "WORLD_M", "WorldSetError", "draw_valid_omega", "encode_at", "omega_key"]

WORLD_M = 4  # v0.5's multiplier, fixed
G_OMEGA = (0.56, 0.60, 0.64, 0.68, 0.72, 0.76, 0.80, 0.84, 0.88, 0.92, 0.96, 1.00)


def omega_key(omega: float) -> str:
    """Exact two-decimal key of a grid value ("0.56", "1.00"); never a float repr."""
    return f"{omega:.2f}"


def encode_at(world, ctx, omega: float):
    """(context, encoding) with every row selected and omega of the rows in D_derive (frozen encoder)."""
    ctx_w = replace(ctx, sampling_ratio=1.0, derive_fraction=omega)
    return ctx_w, encode(world, ctx_w)


def draw_valid_omega(grid, n_valid: int, log, max_draws: int = MAX_DRAWS, build=build_v05, keep=None) -> dict:
    """The first `n_valid` draws that are valid at every omega of `grid`.

    Returns {"worlds": [(i, {omega: WorldInputs})], "draws", "generator_failed", "n_rejected_draws",
    "by_omega": {key: {reason: count}}}. `keep` limits the omegas whose WorldInputs are stored (default: all of `grid`).
    Reasons are counted per omega (counts only); a draw that fails at several omegas is counted once in
    `n_rejected_draws`. Raises WorldSetError if the draw cap is exhausted."""
    grid = tuple(grid)
    keep = set(grid) if keep is None else set(keep)
    worlds: list = []
    by_omega: dict = {omega_key(w): {} for w in grid}
    generator_failed = rejected = draw = 0
    while len(worlds) < n_valid:
        if draw >= max_draws:
            raise WorldSetError(f"only {len(worlds)} valid worlds of {n_valid} within {max_draws} draws ({rejected} rejected)")
        i = draw
        draw += 1
        world_seed, enc_seed, _ = dev_seeds(i)
        try:
            world, ctx, _ = build(world_seed, enc_seed, WORLD_M)
        except WorldGenerationError:
            generator_failed += 1
            rejected += 1
            continue
        inputs, all_valid = {}, True
        for omega in grid:
            ctx_w, enc_w = encode_at(world, ctx, omega)
            ok, reason, _ = check_valid_v05(world, ctx_w, enc_w)  # |H| is dropped at once
            if not ok:
                all_valid = False
                counts = by_omega[omega_key(omega)]
                counts[reason] = counts.get(reason, 0) + 1
            elif omega in keep:
                inputs[omega] = inputs_of(world, ctx_w, enc_w)
        if not all_valid:
            rejected += 1
            continue
        worlds.append((i, inputs))
        log(f"{len(worlds)} of {n_valid} valid worlds done ({draw} draws)")
    return {"worlds": worlds, "draws": draw, "generator_failed": generator_failed, "n_rejected_draws": rejected,
            "by_omega": {k: dict(sorted(v.items())) for k, v in by_omega.items()}}
