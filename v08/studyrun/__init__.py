"""The driver of the one study run of v0.8 (TASARIM_v0.8.md sections 3, 4, 6 and 7).

It keeps the behaviour of the frozen `v07\\araclar\\kosu.py` and `v07\\evaluation\\study.py` and imports from them what
can be imported unchanged. `schedule` holds the pair seeds, `manifest` what a run is made of, `record` one pair and its
record, `learn_process` the learning apart and `driver` the commands. `run_study.py` and `freeze.py` beside this package
are the programs.
"""

from __future__ import annotations

import paths  # noqa: F401  (sets up the path to the frozen repository, before any import from it)
