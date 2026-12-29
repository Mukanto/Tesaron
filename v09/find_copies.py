"""Finds the files that hold a secret, without showing it: the tool of v0.8, unchanged (`v08\\find_copies.py`, which
says what it does).

    python -B find_copies.py --secret FILE --in PATH [PATH ...]

This file has the same name as that of v08, so the latter is loaded by its path.
"""

from __future__ import annotations

import importlib.util
import sys

sys.dont_write_bytecode = True

import locate  # noqa: E402  (finds the frozen repository)


def _load():
    spec = importlib.util.spec_from_file_location("v08_find_copies", locate.REPOSITORY / "v08" / "find_copies.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = _load()
main = tool.main


if __name__ == "__main__":
    sys.exit(main())
