"""The gate of v0.9 (PREREG_v0.9, sections 4 and 6): what the chain says when there is nothing to find, whether it finds
something when it is there, and the identities that have to hold.

`pools` says which pairs a pool holds and which degree vectors and random draws the gate makes itself, `learning` and
`identities` hold what the single experiment of normal pairs asks of the estimators and of the two versions, `examples`
the hand-made inputs, `experiments` computes one record, `judge` reads the gate's table from a complete set of records
and `report` prints it in Turkish. The driver is `run_gate.py` beside this package.

Scores, AUCs, G, Delta and the t-test are those of `finding` and of the frozen packages; the drift, the N7 draw, the N3
vector and the Wilson bound are those of the frozen gate of v0.7. Nothing of `explore` or `choice` is imported.
"""

from __future__ import annotations

import locate  # noqa: F401  (finds the frozen repository and puts v07 and v08 on the path)
