"""The candidate estimators of v0.9 and their two competitors (SPEC_v0.9_estimators_taslak1.md).

`learn.learn(system_input_A, estimator, ways)` is the one call. `first` is the recorded way (closed formulas, exact
fractions, scalar), `second` the one that checks it (NumPy, error patterns, integers); they share names and the form of
a result (`common`) and no arithmetic. S-13 and S-14 are not here: they come unchanged from the frozen `counting` of v0.8.

Every function reads the system input of world A, or what is derived from it alone: nothing of the pairs of sources, of
copying, of the truth or of the reliabilities.
"""

from __future__ import annotations

import locate  # noqa: F401  (finds the frozen repository and puts v07 and v08 on the path)
