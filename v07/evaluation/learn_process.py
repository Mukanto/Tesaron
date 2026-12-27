"""The learning of A in a separate process (design section 5).

The child receives one thing, the system input of A as JSON on standard input, and writes the exact degrees of the three
learned arms as JSON on standard output. The study driver compares them with the degrees of the main process.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from worldgen import serialize as ser

from evaluation import arms
from evaluation.degrees import LEARNED_ARMS

__all__ = ["dumps", "learn_separately", "loads"]

_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class _Input:
    features: tuple
    prototypes_quarters: tuple
    sigma_quarters: int
    reports: tuple
    rules: tuple


def dumps(system_input) -> str:
    """The five fields of a system input and nothing else."""
    def literal(x):
        return [x.polarity, x.family, x.index, list(x.variables)]

    return json.dumps({
        "features": [[r.id, r.entity, list(r.quarters)] for r in system_input.features],
        "prototypes_quarters": [list(p) for p in system_input.prototypes_quarters],
        "sigma_quarters": system_input.sigma_quarters,
        "reports": [[r.id, r.source, [r.atom.family, r.atom.index, list(r.atom.args)], r.polarity]
                    for r in system_input.reports],
        "rules": [[literal(r.head), [literal(b) for b in r.body]] for r in system_input.rules],
    })


def loads(text: str) -> _Input:
    data = json.loads(text)

    def literal(x):
        polarity, family, index, variables = x
        return ser.LiteralRec(polarity, family, index, tuple(variables))

    return _Input(
        tuple(ser.FeatureRec(i, entity, tuple(quarters)) for i, entity, quarters in data["features"]),
        tuple(tuple(p) for p in data["prototypes_quarters"]),
        data["sigma_quarters"],
        tuple(ser.ReportRec(i, source, ser.AtomId(atom[0], atom[1], tuple(atom[2])), polarity)
              for i, source, atom, polarity in data["reports"]),
        tuple(ser.RuleRec(literal(head), tuple(literal(b) for b in body)) for head, body in data["rules"]),
    )


def learn_separately(system_input_A, *, ways: str = "fast") -> dict:
    """{arm: Degrees} of the three learned arms, computed in a new process."""
    if ways not in arms.WAYS:
        raise ValueError(f"unknown ways {ways!r}")
    done = subprocess.run([sys.executable, "-B", "-m", "evaluation.learn_process", ways], input=dumps(system_input_A),
                          capture_output=True, text=True, encoding="utf-8", cwd=_ROOT,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    if done.returncode != 0:
        raise RuntimeError(f"the learning process failed with code {done.returncode}:\n{done.stderr}")
    return {arm: arms.Degrees({s: Fraction(v) for s, v in values.items()}, "learned")
            for arm, values in json.loads(done.stdout).items()}


def main(argv) -> None:
    (ways,) = argv
    system_input = loads(sys.stdin.read())
    out = {arm: {s: str(v) for s, v in arms.learn(system_input, arm, ways).values.items()} for arm in LEARNED_ARMS}
    sys.stdout.write(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1:])
