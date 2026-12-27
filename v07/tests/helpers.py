"""Shared helpers: diagnostic worlds (every one checked for rule validity), stream interventions, forced report errors.

Seeds and prefixes: every world built here lies in the namespace `diagnostic` with the test identifier as prefix (the
gate and calibration constructors are called in their own namespaces where a test is about them).
"""

from __future__ import annotations

import contextlib
import json
import os
import unittest
from pathlib import Path
from unittest import mock

from worldgen import serialize as ser
from worldgen import spec1, spec2, streams as streams_module
from worldgen.serialize import AtomId
from worldgen.streams import Streams, Tape

FULL = os.environ.get("WORLDGEN_FULL") == "1"
full_only = unittest.skipUnless(FULL, "large test: set WORLDGEN_FULL=1")
FIXTURES_PATH = Path(__file__).with_name("fixtures.json")
WRITE_FIXTURES = os.environ.get("WORLDGEN_WRITE_FIXTURES") == "1"
ALL_CORRECT, ALL_WRONG = 0, 999  # trial values: v < R_s for every R_s / for none


def size(normal: int, full: int) -> int:
    return full if FULL else normal


# ------------------------------------------------------------------------------------------------ worlds
def diag_streams(test_id: str, seed: int, *, overrides=None, log=None, label: str = spec2.VERSION) -> Streams:
    return Streams(label, seed, "diagnostic", f"{test_id}/", overrides, log)


def diag_pair(test_id: str, seed: int, g: int = 3, J: int = 56, **kwargs) -> spec2.Pair:
    pair = spec2.generate_pair(seed, g, J, namespace="diagnostic", prefix=f"{test_id}/", **kwargs)
    check_validity(pair.A)
    check_validity(pair.B)
    return pair


def diag_world(test_id: str, seed: int, W: str = "A", g: int = 3, J: int = 56, *, reliabilities=None, overrides=None,
               log=None, valid: bool = True) -> spec2.World:
    streams = diag_streams(test_id, seed, overrides=overrides, log=log)
    R = spec2.draw_reliabilities(streams) if reliabilities is None else reliabilities
    world = spec2.generate_world(streams, W, g, J, R)
    if valid:
        check_validity(world)
    return world


def diag_p1_pair(test_id: str, seed: int, L: int = 12, J: int = 3, **kwargs) -> spec1.Pair:
    pair = spec1.generate_pair(seed, L, J, namespace="diagnostic", prefix=f"{test_id}/", **kwargs)
    check_validity(pair.A)
    check_validity(pair.B)
    return pair


# ------------------------------------------------------------------------------------------------ rule validity
def check_validity(world) -> int:
    """S2 7.8 / S1 7.8: in every ground instance of every rule, correct premises give a correct conclusion."""
    truth = set(world.scoring_data.true_atoms)
    n_entities = 1 + max(r.entity for r in world.system_input.features)
    pairs = [(x, y) for x in range(n_entities) for y in range(n_entities) if x != y]
    instances = 0
    for rule in world.system_input.rules:
        for x, y in pairs:
            theta = {"X": x, "Y": y}
            instances += 1
            premises_correct = all(
                (AtomId(lit.family, lit.index, tuple(theta[v] for v in lit.variables)) in truth) == (lit.polarity == ser.POS)
                for lit in rule.body)
            if premises_correct:
                head = rule.head
                atom = AtomId(head.family, head.index, tuple(theta[v] for v in head.variables))
                if (atom in truth) != (head.polarity == ser.POS):
                    raise AssertionError(f"rule {rule} is violated by the truth table at ({x}, {y})")
    expected = len(world.system_input.rules) * len(pairs)
    if instances != expected:
        raise AssertionError("not all ground instances were checked")
    return instances


def report_correct(world) -> dict:
    """{report id: the report's sign agrees with the truth}."""
    truth = set(world.scoring_data.true_atoms)
    return {r.id: (r.atom in truth) == (r.polarity == ser.POS) for r in world.system_input.reports}


# ------------------------------------------------------------------------------------------------ interventions
def tape_for_permutation(target) -> Tape:
    """The words that make Shuffle(range(len(target))) return `target`."""
    current = list(range(len(target)))
    words = []
    for i in range(len(target) - 1, 0, -1):
        j = current.index(target[i])
        words.append(j)
        current[i], current[j] = current[j], current[i]
    return Tape(words)


def core_keys(structure, source: int) -> list:
    return sorted(row.key for row in structure if row.source == source and row.key != spec2.EXTRA)


def error_overrides(structure, W: str, wrong_ids=(), wrong_keys=()) -> dict:
    """Tapes that make exactly the reports with these ids (or core keys) wrong and all others correct."""
    wrong_ids, wrong_keys = set(wrong_ids), set(wrong_keys)
    wrong_keys |= {row.key for row in structure if row.id in wrong_ids and row.key != spec2.EXTRA}
    out = {}
    for s in range(spec2.N_SOURCES):
        out[f"{W}/errors/core/s{s}"] = Tape(
            [ALL_WRONG if key in wrong_keys else ALL_CORRECT for key in core_keys(structure, s)])
        out[f"{W}/errors/extra/s{s}"] = Tape(
            [ALL_WRONG if row.id in wrong_ids else ALL_CORRECT
             for row in structure if row.source == s and row.key == spec2.EXTRA])
    return out


def flip_tape(flipped_groups) -> Tape:
    """The four flip draws: UniformBelow(4) == 0 flips the group."""
    return Tape([0 if b in set(flipped_groups) else 1 for b in range(4)])


@contextlib.contextmanager
def captured_streams():
    """Collects the Stream objects created inside the block (to count their draws)."""
    seen = []
    original = streams_module.Streams.stream

    def stream(self, name):
        out = original(self, name)
        seen.append(out)
        return out

    with mock.patch.object(streams_module.Streams, "stream", stream):
        yield seen


# ------------------------------------------------------------------------------------------------ bytes and fixtures
def structure_bytes(world) -> tuple:
    """Canonical bytes of the whole report structure (rows, keys, blocks)."""
    tables = spec2.tables(world)
    return tuple(tables.get(name) for name in ("structure", "keys", "blocks"))


def input_bytes(world, tables=spec2.tables) -> bytes:
    """Canonical bytes of what a world publishes and labels (everything but the audit data)."""
    t = tables(world)
    return b"\0".join(t[name] for name in ("features", "prototypes", "sigma", "reports", "rules", "true_atoms",
                                          "reliabilities"))


def world_digests(world) -> dict:
    module = spec1 if world.audit_data.generator_version == spec1.VERSION else spec2
    return ser.sha256_tables(module.tables(world))


def pair_digests(pair) -> dict:
    return {"A": world_digests(pair.A), "B": world_digests(pair.B)}


def check_fixture(case: unittest.TestCase, key: str, pair) -> None:
    """Compares the pair's table digests with tests/fixtures.json (WORLDGEN_WRITE_FIXTURES=1 records them)."""
    stored = json.loads(FIXTURES_PATH.read_text(encoding="utf-8")) if FIXTURES_PATH.exists() else {}
    got = pair_digests(pair)
    if WRITE_FIXTURES and key not in stored:
        stored[key] = got
        FIXTURES_PATH.write_text(json.dumps(stored, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    case.assertIn(key, stored, "no fixture recorded for this entry")
    case.assertEqual(got, stored[key], f"the bytes of {key} changed")
