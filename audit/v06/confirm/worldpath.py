"""The one implementation of the world path of the confirmatory attempts and of the gate (PREREG_v0.6 section 6.3, "One implementation of the world path",
author, 2026-12-07, option 2(a); moved mechanically out of `audit/v06/confirm/attempts.py`, whose objects keep their names and are re-exported from here).

    _generate(seed)              the v0.5 world of the development or confirmatory seed: `audit.v05.worlds.generate_world_v05(seed, WORLD_M)`; may raise
                                 WorldGenerationError
    _encode(world, enc_seed)     (context, encoding) at omega = 1.00: `Context.from_world`, then `audit.v06.drawing.encode_at(world, ctx, 1.0)`, then the scope
                                 check; EncodingScopeError if the encoding is not the omega = 1.00 scope (every row in D_derive, none in D_validate)
    EncodingScopeError           the scope error; defined here and nowhere else

The module reads no correctness label, no reliability result and no sealed data, and imports neither `attempts.py` nor a gate module (no cycle). It uses the
canonical functions `generate_world_v05`, `Context.from_world` and `encode_at` and does not imitate their semantics.
"""

from __future__ import annotations

from audit.v05.worlds import generate_world_v05
from audit.v06.drawing import WORLD_M, encode_at
from tesaron.encoder import Context

__all__ = ["EncodingScopeError", "_encode", "_generate"]


class EncodingScopeError(RuntimeError):
    """The encoding is not the omega = 1.00 scope of the protocol (every row in D_derive, none in D_validate)."""


def _generate(seed: int):
    return generate_world_v05(seed, WORLD_M)


def _encode(world, enc_seed: int):
    ctx = Context.from_world(world, enc_seed)
    ctx_w, enc_w = encode_at(world, ctx, 1.0)
    if ctx_w.sampling_ratio != 1.0 or ctx_w.derive_fraction != 1.0 or tuple(enc_w.validate_ids) != ():
        raise EncodingScopeError("the encoding is not the omega = 1.00 scope")
    return ctx_w, enc_w
