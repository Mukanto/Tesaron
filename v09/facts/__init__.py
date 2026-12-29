"""The fact-level estimators S-14RF, S-14F and S-16F (SPEC_v0.9_S16F.md): a class fact is right or wrong in all its
checks at once.

`learn.learn(system_input_A, estimator, ways)` is the one call. `first` is the recorded way (the formulas of the
specification, scalar, products and `math.fsum`), `second` the one that checks it (NumPy, error patterns, evidence added
as logarithms); they share names and the form of a result (`common`) and no arithmetic. The estimators of v0.8 and of
`sharing` are untouched.

Every function reads the system input of world A, or what is derived from it alone.
"""

from __future__ import annotations

import locate  # noqa: F401  (finds the frozen repository and puts v07 and v08 on the path)
