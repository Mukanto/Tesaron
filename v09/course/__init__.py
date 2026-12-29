"""The driver of the one study run of v0.9 (PREREG_v0.9, sections 5, 6, 8 and 9).

It keeps the behaviour of `v08\\studyrun` and of the frozen `v07\\araclar\\kosu.py` and `v07\\evaluation\\study.py` and
imports from them what can be imported unchanged. `schedule` holds the pair seeds, `record` one pair and its record,
`learn_process` the learning apart, `gatefile` what is read of the gate's result, `manifest` what a run is made of and
`driver` the commands. `run_study.py` and `freeze.py` beside this package are the programs.

v07 has a package `second` too (its second generator, imported by the frozen `evaluation.study`). The first import
decides which one is loaded, so the one of v09 is imported here, before anything of v07 can ask for it: the frozen
`study` then holds the module of v09 under its name `generator`, and none of its functions that use it is called.
"""

from __future__ import annotations

import locate  # noqa: F401  (finds the frozen repository and puts v07 and v08 on the path)

from second import generator  # noqa: F401  (pins the package of v09, see above)
