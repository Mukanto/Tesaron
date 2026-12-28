"""The claims of v0.8 around the frozen evaluation of v0.7 (TASARIM_v0.8.md sections 2, 3, 4, 6 and 7).

`values` computes what one pair gives, `verdict` decides the two claims, `report` prints the Turkish report (its
sentences are in `texts.json`) and `tables` the descriptive tables. Scores, AUCs, G, Delta, the t-test, the critical
values, the intervals and the ratio bound are those of the frozen package `evaluation`.
"""

from __future__ import annotations

import paths  # noqa: F401  (sets up the path to the frozen repository, before any import from it)
