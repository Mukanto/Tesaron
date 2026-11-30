"""Development seeds of Tesaron v0.6 (designer's choice, development only).

Confirmatory seeds come later from a salted derivation; nothing here is used for the verdict. The range 700000..749999 is
unused anywhere else in the repository.

    world seed       700000 + i
    encoder seed     710000 + i
    fold split seed  720000 + i
    permutations     730000 + i   (reserved; no development tool draws permutations of the real arms)
    test vectors     740000 + i   (the two random support vectors of the structural study)
    report halves    750000 + i   (the random half-split of D_derive report rows of the diagnosis study)
"""

from __future__ import annotations

__all__ = ["ENC_BASE", "HALF_BASE", "PERM_BASE", "SPLIT_BASE", "TEST_VECTOR_BASE", "WORLD_BASE", "dev_seeds", "half_seed",
           "perm_seed", "test_vector_seed"]

WORLD_BASE, ENC_BASE, SPLIT_BASE, PERM_BASE, TEST_VECTOR_BASE, HALF_BASE = 700000, 710000, 720000, 730000, 740000, 750000


def _check(i: int) -> int:
    if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < 10000:
        raise ValueError("the seed index must be an int in [0, 10000)")
    return i


def dev_seeds(i: int) -> tuple[int, int, int]:
    """(world seed, encoder seed, fold split seed) of draw i."""
    _check(i)
    return WORLD_BASE + i, ENC_BASE + i, SPLIT_BASE + i


def perm_seed(i: int) -> int:
    return PERM_BASE + _check(i)


def half_seed(i: int) -> int:
    return HALF_BASE + _check(i)


def test_vector_seed(i: int) -> int:
    return TEST_VECTOR_BASE + _check(i)
