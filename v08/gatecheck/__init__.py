"""The gate of v0.8 (TASARIM_v0.8.md section 5): only what is new beside the frozen v0.7 gate.

`worlds` makes the pairs of the three pools, `experiments` computes the record of one experiment and `judge` accepts a
complete set of records and reads the gate's table from it. The driver is `run_gate.py`, beside this folder. The form is
that of the frozen `evaluation.gate`, and what can be imported from it unchanged is imported.
"""

from __future__ import annotations

import paths  # noqa: F401  (sets up the path to the frozen repository, before any import from it)
