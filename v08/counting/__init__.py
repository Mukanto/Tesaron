"""The estimators of v0.8, each computed in two ways (SPEC_v0.8_estimators.md).

`checks` finds the checks of a world, `plain` is S-13, `weighted` is S-14 and `learn` is the one call that says which
estimator made the degrees. Every function reads the system input of world A, or what is derived from it alone (the
`adapter.Adapted` made from it): no truth, no reliability and nothing of world B.
"""

from __future__ import annotations

import paths  # noqa: F401  (sets up the path to the frozen repository, before any import from it)
