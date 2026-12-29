"""The claim of v0.9 around the frozen evaluation of v0.7 (PREREG_v0.9, sections 4, 5, 6 and Appendix A).

`values` computes what one pair gives, `verdict` decides the claim, `report` prints the Turkish report (its sentences
are in `texts.json`) and `tables` the descriptive tables. Scores, AUCs, G, Delta, the t-test, the critical values, the
intervals and the ratio bound are those of the frozen package `evaluation`; the estimators are those of `facts`,
`sharing` and the frozen `counting`. Nothing of the finished development runs (`explore`, `choice`) is imported.
"""

from __future__ import annotations

import locate  # noqa: F401  (finds the frozen repository and puts v07 and v08 on the path)
