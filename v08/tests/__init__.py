"""Tests of v08 (from `v08\\`: python -B -m unittest discover -t . -s tests).

Generated pairs lie in the namespace "diagnostic" under the prefix "v08-code1/" (tests of `counting`) or "v08-code2/"
(tests of `claims`), with one exception: the records of the exploration, whose worlds have the prefix "v08-explore/".
The tests of `counting` compute no G, Delta, C2 or C4; no assertion on a generated pair gives a degree or an estimate.
Slow tests run only with V08_SLOW=1. While `v08\\` does not stand in the repository, TESARON_FROZEN names the
repository.

This module takes the state of the frozen repository before anything of it is imported.
"""

from __future__ import annotations

import os

import paths


def snapshot() -> dict:
    """{path: (size, modification time)} of the repository's files, .git left out."""
    out = {}
    for folder, folders, files in os.walk(paths.REPOSITORY):
        folders[:] = [f for f in folders if f != ".git"]
        for name in files:
            status = os.stat(os.path.join(folder, name))
            out[os.path.join(folder, name)] = (status.st_size, status.st_mtime_ns)
    return out


BEFORE = snapshot()
