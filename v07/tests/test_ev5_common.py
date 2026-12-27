"""Shared helpers of the tests of part 5 (no test of its own).

No world of the namespace `study` is made: every test class that touches a run folder derives from `Guarded`, which makes
`GenerateNormalPairV2` fail, and the study path is run on the hand-made pair put in its place (`hand_made`). The hand-made
pair is made to look like a study pair; the manifests with the purpose of the study and the invented salt lie in temporary
folders under `_gecici7` only.

Rehearsal pairs are N1 pairs of the namespace `diagnostic` under `evaluation-part5/`.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from unittest import mock

from araclar import kosu
from second import generator
from worldgen import spec2, verify

from evaluation import seal, study
from tests import test_ev2_common as hand

ROOT = Path(__file__).resolve().parent.parent
TEMPORARY = ROOT / "_gecici7"
SALT = hashlib.sha256(b"an invented salt of the tests of part 5").hexdigest()
INELIGIBLE = frozenset({1})  # pair numbers of the hand-made schedule that are given the ineligible pair
PROGRESS = re.compile(r"\d+/\d+")


def never(*_args, **_kwargs):
    raise AssertionError("a study world was about to be generated")


def remove(base) -> None:
    shutil.rmtree(base, ignore_errors=True)
    with contextlib.suppress(OSError):  # not empty: somebody else's files stay
        TEMPORARY.rmdir()


class Guarded(unittest.TestCase):
    """A temporary folder, and no study world whatever a test does."""

    @classmethod
    def setUpClass(cls):
        TEMPORARY.mkdir(exist_ok=True)
        cls.base = Path(tempfile.mkdtemp(prefix="ev5-", dir=TEMPORARY))
        cls.addClassCleanup(remove, cls.base)

    def setUp(self):
        guard = mock.patch.object(spec2, "GenerateNormalPairV2", never)
        guard.start()
        self.addCleanup(guard.stop)

    def folder(self) -> Path:
        return Path(tempfile.mkdtemp(prefix="t-", dir=self.base))


def run(*argv) -> tuple:
    """(exit code, what was printed) of a driver command."""
    out = io.StringIO()
    with contextlib.redirect_stderr(out), contextlib.redirect_stdout(out):
        code = kosu.main([str(a) for a in argv])
    return code, out.getvalue()


# ------------------------------------------------------------------------------------------------ manifests and folders
def write_manifest(folder: Path, files: dict | None = None, **over) -> Path:
    manifest = {"purpose": seal.PURPOSE, "namespace": seal.NAMESPACE,
                "files": kosu.code_hashes() if files is None else files, "frozen": kosu.frozen_hashes(), **over}
    if manifest["frozen"] is None:  # frozen=None: no such field
        del manifest["frozen"]
    path = folder / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return path


def write_salt(folder: Path, text: str = SALT) -> Path:
    path = folder / "salt.txt"
    path.write_bytes(text.encode("ascii") + b"\n")
    return path


def prepared(folder: Path) -> Path:
    """A study folder made by `hazirla` from a test manifest and the invented salt."""
    out = folder / "study"
    code, printed = run("hazirla", "--manifest", write_manifest(folder), "--salt", write_salt(folder), "--cikti", out)
    assert code == kosu.OK, printed
    return out


def rehearsal_folder(folder: Path, name: str = "prova") -> Path:
    """The folder `prova` would make, without computing a pair."""
    out = folder / name
    kosu._create(out, kosu._plan(study.REHEARSAL_MODE, kosu.REHEARSAL_CORE, kosu.REHEARSAL_SALT))
    return out


def records(out: Path) -> dict:
    return {p.name: p.read_bytes() for p in sorted((out / study.RECORDS).glob("*.json"))}


def record(out: Path, index: int) -> dict:
    return json.loads((out / study.RECORDS / study.record_name(index)).read_text(encoding="utf-8"))


def stop_of(out: Path) -> dict:
    return json.loads((out / study.STOP).read_text(encoding="utf-8"))


def seeds_of(out: Path) -> tuple:
    return tuple(int(s) for s in json.loads((out / kosu.PLAN).read_text(encoding="utf-8"))["seeds"])


def secrets() -> list:
    """Written forms of values of the hand-made pair."""
    expected = hand.EXPECTED
    return [expected["C2"], expected["C4"], expected["learned"]["Delta"], expected["learned"]["G"],
            expected["learned"]["M"], "Fraction(", "0.857142", "0.571428"]


# ------------------------------------------------------------------------------------------------ the hand-made study
def fake_tables(world) -> dict:
    """Four tables of a hand-made world, which has no audit structure."""
    return {name: f"{name}:{getattr(world, part)!r}".encode("utf-8") for name, part in
            (("reports", "system_input"), ("features", "system_input"), ("true_atoms", "scoring_data"),
             ("reliabilities", "scoring_data"))}


class HandMade:
    """What the patched study path did: the calls of the generator, of the admission and of the second generator."""

    def __init__(self, ineligible_seeds=()):
        self.ineligible = frozenset(ineligible_seeds)
        self.made, self.generated, self.admitted, self.second = {}, [], [], []

    def generate(self, seed, configuration):
        self.generated.append((seed, configuration))
        pair = hand.ineligible_pair() if seed in self.ineligible else hand.example_pair()
        self.made[seed] = hand.like_a_generated_pair(pair, "study")
        return self.made[seed]

    def admit(self, made, seed, configuration):
        self.admitted.append((seed, configuration))

    def second_tables(self, seed, namespace, prefix, g, J):
        self.second.append((seed, namespace, prefix, g, J))
        return {W: fake_tables(getattr(self.made[seed], W)) for W in "AB"}


@contextlib.contextmanager
def hand_made(out: Path | None = None, ineligible=INELIGIBLE):
    """The study path with hand-made pairs in the place of generation, admission and both generators."""
    seeds = () if out is None else seeds_of(out)
    used = HandMade(seeds[i] for i in ineligible if i < len(seeds))
    with mock.patch.object(spec2, "GenerateNormalPairV2", used.generate), \
            mock.patch.object(verify, "verify_normal_pair", used.admit), \
            mock.patch.object(spec2, "tables", fake_tables), \
            mock.patch.object(generator, "tables", used.second_tables):
        yield used


@contextlib.contextmanager
def child_inputs():
    """The command line and the standard input of every learning process."""
    seen, original = [], subprocess.run

    def spy(command, **kwargs):
        seen.append((command, kwargs.get("input")))
        return original(command, **kwargs)

    with mock.patch.object(subprocess, "run", spy):
        yield seen


# ------------------------------------------------------------------------------------------------ records by hand
SOURCES = tuple(f"s{s}" for s in range(8))
ACCURACY = {s: Fraction(8 + n, 16) for n, s in enumerate(SOURCES)}
SWAPS = {"rules": 2, "r": 1, "no_rules": 4, "no_class": 3, "count": 5, "equal": 0}  # from the order of the accuracies
ARMS_G = ("rules", "no_rules", "no_class", "count", "r")
ARMS_M = ("rules", "equal", "no_rules", "no_class", "count", "r")
AUC_ARMS = ("rules", "equal", "r")
PARTS = ("OC", "OR", "D", "OR_POS", "OR_NEG", "OR_SINGLE", "D_WEAK", "D_REST", "ALL")
DROPPED = frozenset({7, 500})  # the ineligible pairs of the synthetic set
F = Fraction


def auc_of(i: int, arm: str, part: str):
    """An AUC by hand. OR_SINGLE is undefined in every fifth pair, OR_POS in every eleventh, D_WEAK in all pairs."""
    if part == "D_WEAK" or (part == "OR_SINGLE" and i % 5 == 0) or (part == "OR_POS" and i % 11 == 0):
        return None
    return F(1, 2) + F((i + 3 * AUC_ARMS.index(arm) + PARTS.index(part)) % 13, 40)


def degrees_of(i: int, arm: str) -> dict:
    """The degrees of synthetic pair i: (k + 1) / 10 in the order of the accuracies, a few of them exchanged."""
    values = [F(k + 1, 10) for k in range(8)]
    generator_of_swaps = random.Random(f"{i}-{arm}")
    for _ in range(SWAPS[arm]):
        a, b = generator_of_swaps.randrange(8), generator_of_swaps.randrange(8)
        values[a], values[b] = values[b], values[a]
    if arm == "equal":
        values = [F(1, 2)] * 8
    return dict(zip(SOURCES, values))


def g_of(degrees: dict) -> Fraction:
    """Mean over the 28 source pairs of sign(d_i - d_j) (a_i - a_j)."""
    total = F(0)
    for first, second in combinations(SOURCES, 2):
        sign = (degrees[first] > degrees[second]) - (degrees[first] < degrees[second])
        total += sign * (ACCURACY[first] - ACCURACY[second])
    return total / 28


@lru_cache(maxsize=None)
def values_of(i: int) -> dict:
    """The exact values of synthetic pair i, each consistent with what it is made of."""
    g = {arm: g_of(degrees_of(i, arm)) for arm in ARMS_G}
    parts = {"rules": (F(i % 6 + 3, 100), F(i % 4 + 2, 100)), "r": (F(i % 5 + 4, 100), F(i % 3 + 3, 100))}
    m = {arm: F(1, 2) + F((i + n) % (5 + n), 30 + n) for n, arm in enumerate(ARMS_M)}
    m.update({arm: (auc_of(i, arm, "OR") + auc_of(i, arm, "D")) / 2 for arm in AUC_ARMS})
    delta = {arm: (a + b) / 2 for arm, (a, b) in parts.items()}
    return {"G": g, "parts": parts, "Delta": delta, "M": m, "C2": g["rules"] - g["r"] / 2,
            "C4": delta["rules"] - delta["r"] / 2, "K": g["rules"] - g["no_rules"]}


def content_of(i: int) -> dict:
    """The content of a synthetic record, without its header, index and seed."""
    counts = {part: [1, 1] for part in PARTS}
    hashes = {W: dict.fromkeys(generator.TABLES, "0" * 64) for W in "AB"}
    if i in DROPPED:
        counts["D"] = [0, 2]
        return {"eligible": False, "counts": counts, "tables_sha256": hashes}
    v = values_of(i)
    delta = {}
    for arm, (a, b) in v["parts"].items():
        of_or, of_d = auc_of(i, arm, "OR"), auc_of(i, arm, "D")
        delta[arm] = {"auc_or": str(of_or), "auc_d": str(of_d), "M": str(v["M"][arm]), "mean_or": str(of_or - a),
                      "mean_d": str(of_d - b), "mean_m": str(v["M"][arm] - v["Delta"][arm]), "delta_or": str(a),
                      "delta_d": str(b), "Delta": str(v["Delta"][arm]), "method": "table"}
    auc = {arm: {part: None if auc_of(i, arm, part) is None else str(auc_of(i, arm, part)) for part in PARTS}
           for arm in AUC_ARMS}
    return {"eligible": True, "counts": counts, "tables_sha256": hashes,
            "accuracies": {s: str(a) for s, a in ACCURACY.items()},
            "degrees": {arm: {s: str(d) for s, d in degrees_of(i, arm).items()} for arm in ARMS_M},
            "G": {arm: str(x) for arm, x in v["G"].items()}, "M": {arm: str(x) for arm, x in v["M"].items()},
            "delta": delta, "auc": auc, "C2": str(v["C2"]), "C4": str(v["C4"]), "K": str(v["K"])}


def write_records(out: Path, indices=range(1000)) -> Path:
    """Synthetic records of the run of the folder."""
    checked = kosu.Run(out)
    for i in indices:
        data = {"tur": "cift", **checked.header, "index": i, "seed": str(checked.seeds[i]), **content_of(i)}
        (out / study.RECORDS / study.record_name(i)).write_bytes(study.to_bytes(data))
    return out


def all_files(out: Path) -> list:
    return sorted(p for p in out.rglob("*") if p.is_file())


def environment(**more) -> dict:
    return {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", **more}


def child(*argv, root: Path = ROOT, **more) -> subprocess.Popen:
    """A driver command in a process of its own; `more` are environment variables."""
    return subprocess.Popen([sys.executable, "-B", str(root / "araclar" / "kosu.py"), *(str(a) for a in argv)],
                            cwd=root, env=environment(**more), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding="utf-8")
