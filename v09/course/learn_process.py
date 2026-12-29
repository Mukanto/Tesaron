"""The learning of the two versions of world A in a separate process (PREREG_v0.9, section 6), after
`v08\\studyrun\\learn_process.py`.

The child receives one thing, the two system inputs of A (with and without copying) as JSON on standard input (each
written and read by the frozen `dumps` and `loads`), learns the ten estimators of `finding.values.LEARNED` on each by
the recorded way alone (ways="first") and writes their degrees, steps and step limits as JSON on standard output. The
driver compares them with those of the main process. Its command line holds nothing of the run.

A child that runs out of memory ends with the exit code `NO_MEMORY`, which the parent raises as a `MemoryError`; a child
that cannot be started raises `NotStarted`. Both interrupt the run and do not stop it. A child that finds the class fit
of A unusable ends with `NO_FIT`, which the parent raises as `UnusableFit`, so that the stop names it (the child learns
before this process does). The large packages are imported inside the functions, so that a lack of memory while the
child loads them is told the same way.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import locate  # noqa: F401  (the path to the frozen repository)

from course.text import decode, encode

__all__ = ["NO_FIT", "NO_MEMORY", "NotStarted", "VERSIONS", "WAY", "command", "learn_all", "learn_separately"]

VERSIONS = ("on", "off")  # with copying, without
WAY = "first"  # the recorded way: the one that `finding.values.evaluate` keeps with ways="both"
NO_MEMORY = 75  # the exit code of a child that ran out of memory
NO_FIT = 76  # of a child that found the class fit unusable
_ROOT = Path(__file__).resolve().parent.parent


class NotStarted(RuntimeError):
    """The separate process could not be started. It holds no message."""


def command() -> list:
    return [sys.executable, "-B", "-m", "course.learn_process"]


def _learn(system_input_A) -> dict:
    """{estimator: (degrees, steps, at_limit)} of one version; steps and at_limit are None without an iteration."""
    from evaluation import as_adapted

    from counting.learn import learn as counting_learn
    from facts import learn as facts_learn
    from finding import values
    from sharing import learn as sharing_learn

    adapted = as_adapted(system_input_A)
    found = {name: facts_learn.learn(adapted, name, WAY) for name in values.FACT_ESTIMATORS}
    found.update({name: counting_learn(adapted, name, WAY) for name in values.COUNTING_ESTIMATORS})
    found.update({name: sharing_learn.learn(adapted, name, WAY) for name in values.SHARING_ESTIMATORS})
    return {name: (dict(one.degrees if hasattr(one, "degrees") else one.values),
                   getattr(one, "steps", None), getattr(one, "at_limit", None))
            for name, one in ((name, found[name]) for name in values.LEARNED)}


def learn_all(inputs) -> dict:
    """{version: _learn(...)} of the two system inputs of A, `inputs` = (with copying, without)."""
    return {version: _learn(one) for version, one in zip(VERSIONS, inputs, strict=True)}


def learn_separately(inputs) -> dict:
    """The same, computed in a new process."""
    from evaluation import learn_process as frozen

    sent = json.dumps([frozen.dumps(one) for one in inputs])
    try:
        done = subprocess.run(command(), input=sent, capture_output=True, text=True, encoding="utf-8", cwd=_ROOT,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    except OSError:
        raise NotStarted() from None
    if done.returncode == NO_MEMORY:
        raise MemoryError()
    if done.returncode == NO_FIT:
        from counting.learn import UnusableFit

        raise UnusableFit("the class fit of A is not usable")
    if done.returncode != 0:
        raise RuntimeError(f"the learning process failed with code {done.returncode}")  # its messages are not passed on
    return {version: {name: ({s: decode(v) for s, v in of["values"].items()}, of["steps"], of["at_limit"])
                      for name, of in found.items()}
            for version, found in json.loads(done.stdout).items()}


def main() -> None:
    try:
        from evaluation import learn_process as frozen

        from counting.learn import UnusableFit

        try:
            found = learn_all([frozen.loads(text) for text in json.loads(sys.stdin.read())])
        except UnusableFit:
            sys.exit(NO_FIT)
        sys.stdout.write(json.dumps(
            {version: {name: {"values": {s: encode(v) for s, v in degrees.items()}, "steps": steps,
                              "at_limit": at_limit}
                       for name, (degrees, steps, at_limit) in of.items()}
             for version, of in found.items()}))
    except MemoryError:
        sys.exit(NO_MEMORY)


if __name__ == "__main__":
    main()
