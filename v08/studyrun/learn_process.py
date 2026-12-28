"""The learning of A in a separate process: the frozen `evaluation.learn_process` again, for `counting.learn`.

The child receives one thing, the system input of A as JSON on standard input (written and read by the frozen `dumps`
and `loads`), and writes the degrees, steps and step limits of the three estimators as JSON on standard output. The
driver compares them with those of the main process. Its command line holds nothing of the run.

A child that runs out of memory ends with the exit code `NO_MEMORY`, which the parent raises as a `MemoryError`; a child
that cannot be started raises `NotStarted`. Both interrupt the run and do not stop it. The large packages are imported
inside the functions, so that a lack of memory while the child loads them is told the same way.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import paths  # noqa: F401  (the path to the frozen repository)

__all__ = ["NO_MEMORY", "NotStarted", "WAYS", "command", "learn_all", "learn_separately"]

# the ways whose degrees `claims.values.evaluate` keeps with ways="both"
WAYS = {"s12": "fast", "s13": "first", "s14": "first"}
NO_MEMORY = 75  # the exit code of a child that ran out of memory
_ROOT = Path(__file__).resolve().parent.parent


class NotStarted(RuntimeError):
    """The separate process could not be started. It holds no message."""


def command() -> list:
    return [sys.executable, "-B", "-m", "studyrun.learn_process"]


def learn_all(system_input_A) -> dict:
    """{estimator: (degrees, steps, at_limit)}; steps and at_limit are None for s12 and s13."""
    from counting.learn import ESTIMATORS, learn

    out = {}
    for name in ESTIMATORS:
        found = learn(system_input_A, name, WAYS[name])
        out[name] = (dict(found.values), found.steps, found.at_limit)
    return out


def learn_separately(system_input_A) -> dict:
    """The same, computed in a new process."""
    from evaluation import learn_process as frozen

    sent = frozen.dumps(system_input_A)
    try:
        done = subprocess.run(command(), input=sent, capture_output=True, text=True, encoding="utf-8", cwd=_ROOT,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    except OSError:
        raise NotStarted() from None
    if done.returncode == NO_MEMORY:
        raise MemoryError()
    if done.returncode != 0:
        raise RuntimeError(f"the learning process failed with code {done.returncode}")  # its messages are not passed on
    return {name: ({s: Fraction(v) for s, v in of["values"].items()}, of["steps"], of["at_limit"])
            for name, of in json.loads(done.stdout).items()}


def main() -> None:
    try:
        from evaluation import learn_process as frozen

        found = learn_all(frozen.loads(sys.stdin.read()))
        sys.stdout.write(json.dumps({name: {"values": {s: str(v) for s, v in values.items()}, "steps": steps,
                                            "at_limit": at_limit}
                                     for name, (values, steps, at_limit) in found.items()}))
    except MemoryError:
        sys.exit(NO_MEMORY)


if __name__ == "__main__":
    main()
