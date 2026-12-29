"""The selection run of v0.9: the estimators of the exploration, S-14RF, S-14F, S-16F and the personal reliabilities on
1,000 new development pairs, and the written rule between S-16 and S-16F (SPEC_v0.9_S16F.md, section 4). `run` is the
command line, `records` one pair and the record files, `summary` the statistics and the rule.
"""

from __future__ import annotations

import locate  # noqa: F401  (finds the frozen repository and puts v07 and v08 on the path)
