"""Gate entry points (S2 section 6): N1, N3, N5 with the gate-only theory, the broken control B1 and P1.

Every gate pair carries its mode in the audit data, so that `verify` and the study driver reject it. Gate streams lie in
the namespace `gate` with the mode name as prefix; P1 keeps WORLD-SPEC-1 and its own stream names without a prefix.
"""

from __future__ import annotations

from fractions import Fraction

from worldgen import serialize as ser
from worldgen import spec1, spec2
from worldgen.serialize import AtomId
from worldgen.streams import Streams

__all__ = ["BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS", "EQUAL_RELIABILITY", "GenerateBrokenB1PairV2",
           "GenerateGateN1PairV2", "GenerateGateN3PairV2", "GenerateGateN5PairV2", "GenerateGateP1PairV1",
           "n3_structure_only_degrees"]

BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS = "BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS"
EQUAL_RELIABILITY = (775,) * spec2.N_SOURCES
MODE_N1, MODE_N3, MODE_N5, MODE_P1 = "N1", "N3", "N5", "P1"

N5_RULE_TEXT = (
    "POS r5(X,Y) <- POS r4(X,Y)",
    "NEG r5(X,Y) <- NEG r4(X,Y)",
)
N5_RULES = tuple(ser.parse_rule(t) for t in N5_RULE_TEXT)


def _with_r5(truth: dict) -> dict:
    """r5(x,y) = r4(x,y) for all ordered entity pairs."""
    out = dict(truth)
    for x, y in spec2.canonical_entity_pairs():
        out[AtomId(ser.RELATION, 5, (x, y))] = truth[AtomId(ser.RELATION, 4, (x, y))]
    return out


def _pair(streams: Streams, g: int, J: int, reliabilities: tuple, mode: str, *, configuration: tuple = (),
          rules: tuple | None = None, extend_truth=None) -> spec2.Pair:
    """A and B with the normal structure and the given reliabilities and theory."""
    spec2.check_parameters(g, J)
    worlds = []
    for W in ("A", "B"):
        structure, blocks = spec2.build_structure(streams.restricted(spec2.structure_stream_names(W)), W, g, J)
        worlds.append(spec2.assemble_world(streams, W, structure, blocks, reliabilities,
                                           configuration=(("g", g), ("J", J), *configuration), mode=mode, rules=rules,
                                           extend_truth=extend_truth))
    return spec2.Pair(worlds[0], worlds[1], reliabilities)


# ------------------------------------------------------------------------------------------------ N1, N3
def n1_pair(seed: int, g: int, J: int, *, namespace: str, prefix: str, overrides=None, log=None) -> spec2.Pair:
    """Equal reliabilities: no reliability draw at all."""
    streams = Streams(spec2.VERSION, seed, namespace, prefix, overrides, log)
    return _pair(streams, g, J, EQUAL_RELIABILITY, MODE_N1)


def GenerateGateN1PairV2(seed: int, locked_configuration: spec2.LockedConfiguration) -> spec2.Pair:
    spec2.check_configuration(locked_configuration)
    return n1_pair(seed, locked_configuration.g, locked_configuration.J, namespace="gate", prefix=f"{MODE_N1}/")


def GenerateGateN3PairV2(seed: int, locked_configuration: spec2.LockedConfiguration) -> spec2.Pair:
    """The ordinary generator; only the estimator of this gate differs."""
    spec2.check_configuration(locked_configuration)
    return spec2.generate_pair(seed, locked_configuration.g, locked_configuration.J, namespace="gate",
                               prefix=f"{MODE_N3}/", mode=MODE_N3)


def n3_structure_only_degrees(structure_table: bytes) -> dict:
    """d_s = n_s / (n_s + 1) from the public structure table (report id, source, atom); it reads nothing else."""
    counts: dict = {}
    for line in structure_table.decode("utf-8").splitlines():
        _, source, _ = line.split("\t")
        counts[source] = counts.get(source, 0) + 1
    return {s: Fraction(n, n + 1) for s, n in sorted(counts.items())}


# ------------------------------------------------------------------------------------------------ N5
def n5_pair(seed: int, g: int, J: int, *, namespace: str, prefix: str, overrides=None, log=None) -> spec2.Pair:
    """The mixture bit first, then the chosen branch under the same prefix.

    Bit 0: an N1 pair (equal reliabilities, normal theory). Bit 1: ordinary reliabilities and the gate-only theory."""
    streams = Streams(spec2.VERSION, seed, namespace, prefix, overrides, log)
    bit = streams.stream("pair/mixture").bit()
    if bit == 0:
        return _pair(streams, g, J, EQUAL_RELIABILITY, MODE_N5, configuration=(("mixture", bit),))
    reliabilities = spec2.draw_reliabilities(streams)
    return _pair(streams, g, J, reliabilities, MODE_N5, configuration=(("mixture", bit),), rules=N5_RULES,
                 extend_truth=_with_r5)


def GenerateGateN5PairV2(seed: int, locked_configuration: spec2.LockedConfiguration) -> spec2.Pair:
    spec2.check_configuration(locked_configuration)
    return n5_pair(seed, locked_configuration.g, locked_configuration.J, namespace="gate", prefix=f"{MODE_N5}/")


# ------------------------------------------------------------------------------------------------ B1
def _build_structure_b1(streams: Streams, W: str, g: int, J: int, reliabilities: tuple) -> tuple:
    """BuildStructure with one change: coverage slots go to the sources in ascending order of reliability."""
    c_rows, c_blocks = spec2.build_c(streams, W, g)
    r_rows, r_blocks, extra_topics = spec2.build_r(streams, W)
    topics = streams.stream(f"{W}/structure/extra-topics").shuffle(extra_topics)
    names = sorted(range(spec2.N_SOURCES), key=lambda s: reliabilities[s])
    extra_rows, extra_blocks = spec2.e_rows(names, topics, J)
    return spec2.finalize_structure(streams, W, c_rows + r_rows + extra_rows, c_blocks + r_blocks + extra_blocks)


def b1_pair(seed: int, g: int, J: int, *, namespace: str, prefix: str, overrides=None, log=None) -> spec2.Pair:
    spec2.check_parameters(g, J)
    streams = Streams(spec2.VERSION, seed, namespace, prefix, overrides, log)
    reliabilities = spec2.draw_reliabilities(streams)
    if len(set(reliabilities)) != spec2.N_SOURCES:
        raise AssertionError("the reliability strata are disjoint, so the order must be unique")
    worlds = []
    for W in ("A", "B"):
        structure, blocks = _build_structure_b1(streams, W, g, J, reliabilities)
        worlds.append(spec2.assemble_world(streams, W, structure, blocks, reliabilities,
                                           configuration=(("g", g), ("J", J)),
                                           mode=BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS))
    return spec2.Pair(worlds[0], worlds[1], reliabilities)


def GenerateBrokenB1PairV2(seed: int, locked_configuration: spec2.LockedConfiguration, *, switch: str) -> spec2.Pair:
    """The positive leakage control. The caller has to name the switch."""
    if switch != BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS:
        raise ValueError(f"B1 requires switch={BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS!r}")
    spec2.check_configuration(locked_configuration)
    return b1_pair(seed, locked_configuration.g, locked_configuration.J, namespace="gate", prefix="B1/")


# ------------------------------------------------------------------------------------------------ P1
def GenerateGateP1PairV1(seed: int) -> spec1.Pair:
    """The first-draft generator with its original defaults (L=12, J=3), namespace `gate`, no prefix."""
    return spec1.generate_pair(seed, spec1.DEFAULT_L, spec1.DEFAULT_J, namespace="gate", mode=MODE_P1)
