"""v0.5 reference worlds (SPEC_v0.5 S-13): v0.3's final worlds with q_true and q_false scaled by one multiplier m.

`v05_world_params(seed, m)` = `replace(v03_world_params(seed), q_true=Q_TRUE * m, q_false=Q_FALSE * m)`, with the v0.3
constants Q_TRUE = 0.1875 and Q_FALSE = 0.0075. Everything else (8 sources, reliabilities U(0.55, 0.97) from their own
stream, overlap fraction 0.8, prototype radius 3.0) is v0.3's. World validity is v0.3's rule, unchanged.
"""

from __future__ import annotations

from dataclasses import replace

from audit.v03.worlds import Q_FALSE, Q_TRUE, v03_world_params
from audit.v03.worldset import check_valid_v03_run
from tesaron.encoder import Context, encode
from tesaron.worlds import World, WorldParams, generate_world

__all__ = ["build_v05", "check_valid_v05", "generate_world_v05", "v05_world_params"]


def v05_world_params(seed: int, m: float) -> WorldParams:
    """The parameters of a v0.5 world: v0.3's, with q_true = 0.1875 m and q_false = 0.0075 m."""
    return replace(v03_world_params(seed), q_true=Q_TRUE * m, q_false=Q_FALSE * m)


def generate_world_v05(seed: int, m: float) -> World:
    """May raise WorldGenerationError."""
    return generate_world(seed, v05_world_params(seed, m))


def build_v05(world_seed: int, enc_seed: int, m: float):
    """(world, given context, given encoding) of a v0.5 world: the context is `Context.from_world` (the true
    reliabilities as support), the encoding is the v0.3 system's. May raise WorldGenerationError."""
    world = generate_world_v05(world_seed, m)
    ctx = Context.from_world(world, enc_seed)
    return world, ctx, encode(world, ctx)


def check_valid_v05(world, context, encoding) -> tuple[bool, str, int]:
    """D5 validity (v0.3's `check_valid_v03_run`, calibration = False): (valid, reason, |H|). The given encoding is
    used; validity does not depend on the support degrees."""
    return check_valid_v03_run(world, context, encoding, calibration=False)
