"""Shared helpers of the v0.6 development-tool tests: the first valid development worlds at v0.5's m = 4 (seeds 700000+,
encoder 710000+), encoded at one observation share omega, built once. Nothing here reads a truth label; the validity rule is
the frozen v0.5 one (it reads |H| inside).
"""

from __future__ import annotations

from audit.v05.worlds import build_v05, check_valid_v05
from audit.v06.drawing import WORLD_M, encode_at
from audit.v06.outer import inputs_of
from audit.v06.seeds import dev_seeds

_CACHE: dict = {}


def dev_worlds(n: int = 2, omega: float = 0.72) -> list:
    """[(i, world, ctx_omega, enc_omega, inputs)] of the first n draws that are valid at `omega` (m = 4)."""
    key = (n, omega)
    if key not in _CACHE:
        out, i = [], 0
        while len(out) < n:
            assert i < 50, "no valid development world within 50 draws"
            ws, es, _ = dev_seeds(i)
            world, ctx, _ = build_v05(ws, es, WORLD_M)
            ctx_w, enc_w = encode_at(world, ctx, omega)
            ok, _, _ = check_valid_v05(world, ctx_w, enc_w)
            if ok:
                out.append((i, world, ctx_w, enc_w, inputs_of(world, ctx_w, enc_w)))
            i += 1
        _CACHE[key] = out
    return _CACHE[key]


class TestHelperModule:  # keeps unittest discovery from treating the helpers as an empty test module
    pass
