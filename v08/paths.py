"""Where the frozen repository is. No other module of v08 knows a path.

The environment variable TESARON_FROZEN if it is set, otherwise the parent folder of `v08\\`; in both cases the folder
must hold `v07\\`, `audit\\` and `tesaron\\`. Importing this module sets TESARON_FROZEN for the frozen adapter, puts
`<repository>\\v07` on the path and turns off byte code. The repository is only read.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

__all__ = ["MARKERS", "REPOSITORY", "RepositoryNotFound", "VARIABLE", "find_repository"]

sys.dont_write_bytecode = True

VARIABLE = "TESARON_FROZEN"  # read by worldgen.adapter at its import
MARKERS = ("v07", "audit", "tesaron")


class RepositoryNotFound(RuntimeError):
    """Neither the environment variable nor the parent folder of v08 is the repository."""


def find_repository(environment, here: Path) -> Path:
    """The repository; `here` is the folder of v08."""
    named = environment.get(VARIABLE)
    root = Path(os.path.abspath(named)) if named else here.parent
    missing = [name for name in MARKERS if not (root / name).is_dir()]
    if missing:
        origin = f"named by {VARIABLE}" if named else f"the parent folder of v08 ({VARIABLE} is not set)"
        raise RepositoryNotFound(f"{root}, {origin}, is not the repository: no folder {', '.join(missing)}")
    return root


REPOSITORY = find_repository(os.environ, Path(__file__).resolve().parent)
os.environ[VARIABLE] = str(REPOSITORY)
if str(REPOSITORY / "v07") not in sys.path:
    sys.path.append(str(REPOSITORY / "v07"))  # appended: nothing of v07 may hide a module of v08
