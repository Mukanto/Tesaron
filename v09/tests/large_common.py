"""Shared helpers of the large generator tests (task 5): sizes and prefixes, the frozen statistics, the generator in
the namespace `diagnostic`, the count invariants from the serialized reports, three exact or asymptotic distributions
and the tally that the parts of the large run write and the merge adds up.

Every world of these tests lies in the namespace `diagnostic` under `v09-large/<item>/`; the small runs of the unittest
files add `small/`, so that they never read the streams of the large run. All sizes are fixed here.
"""

from __future__ import annotations

import importlib.util
import math
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import worlds_common  # noqa: E402  (puts v09 on the path and imports locate and spec3)
from worlds_common import Tape, shuffle_words, spec3  # noqa: E402,F401

import locate  # noqa: E402

from worldgen import serialize as ser  # noqa: E402
from worldgen.streams import Streams  # noqa: E402

NAMESPACE = "diagnostic"
L = 2**64 - 1
SOURCES = range(8)
SLOTS = (0, 1, 2, 3, 5, 6, 7, 8)  # written here a second time, not imported from the generator
WORLDS = ("A", "B")


def _frozen(name: str):
    """A module of the frozen tests under another name: `tests` is also the name of the folder of v09."""
    full = f"frozen_{name}"
    if full not in sys.modules:
        spec = importlib.util.spec_from_file_location(full, locate.REPOSITORY / "v07" / "tests" / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[full] = module
        spec.loader.exec_module(module)
    return sys.modules[full]


stats = _frozen("stats")
helpers = _frozen("helpers")


# ------------------------------------------------------------------------------------------------ sizes
@dataclass(frozen=True)
class Config:
    """The sizes of one run. LARGE holds those of the texts and of the frozen model tests (their full sizes)."""

    tag: str  # part of every prefix
    seeds1: int  # section 7.2
    perm_step: int  # section 7.3: 1 is every one of the 40,320 permutations
    roles2: int
    streams2: int
    seeds3: int  # section 7.4
    trials4: int  # section 7.5, deterministic
    threshold4: int
    all_common4: int
    share4: int
    extra4: int
    worlds4: int  # section 7.5, statistical
    det6: int  # section 7.7
    worlds6: int
    pairs7: int  # section 7.8
    seeds8: int  # section 7.9
    variants8: tuple  # () means every variant
    repro9: int  # section 7.10
    coverage9: int  # section 7.12
    stratum9: int  # section 7.1
    replicates: int
    habits10: int
    det10: int
    chunk: int = 64


LARGE = Config(tag="", seeds1=1024, perm_step=1, roles2=64, streams2=16, seeds3=8, trials4=32, threshold4=16,
               all_common4=2, share4=16, extra4=16, worlds4=4096, det6=128, worlds6=4096, pairs7=64, seeds8=2,
               variants8=(), repro9=32, coverage9=8192, stratum9=8192, replicates=9999, habits10=8192, det10=32)
SMALL = Config(tag="small/", seeds1=2, perm_step=499, roles2=1, streams2=1, seeds3=1, trials4=2, threshold4=2,
               all_common4=0, share4=2, extra4=1, worlds4=4, det6=1, worlds6=4, pairs7=1, seeds8=1,
               variants8=("base", "extra allocations", "copy always, originals' common reports wrong"), repro9=2,
               coverage9=4, stratum9=16, replicates=99, habits10=4, det10=2, chunk=4)


def prefix(item: int, config: Config, part: str = "") -> str:
    return f"v09-large/{item}/{config.tag}{part}"


def chunks(kind: str, count: int, size: int) -> list:
    """Units (kind, low, high) that cover 0..count-1."""
    return [(kind, low, min(count, low + size)) for low in range(0, count, size)]


def singles(kind: str, count: int) -> list:
    return [(kind, n) for n in range(count)]


# ------------------------------------------------------------------------------------------------ the generator
def generate(seed: int, stream_prefix: str, **kwargs):
    return spec3.generate_pair(seed, namespace=NAMESPACE, prefix=stream_prefix, **kwargs)


def diag_streams(seed: int, stream_prefix: str, **kwargs) -> Streams:
    return Streams(spec3.VERSION, seed, NAMESPACE, stream_prefix, **kwargs)


def replaced(seed: int, stream_prefix: str, names, tag: str = "intervention") -> dict:
    """An independent input for each of the named streams."""
    streams = diag_streams(seed, stream_prefix)
    return {name: streams.replacement(name, tag) for name in names}


def report_bytes(reports) -> bytes:
    return ser.table((r.id, ser.source_str(r.source), ser.atom_str(r.atom), r.polarity) for r in reports)


def structure_bytes(pair, W: str) -> bytes:
    """Keys, atoms, reporters, row order, blocks, counts and common links of one world, in both matched versions."""
    parts = []
    for version in (pair.on, pair.off):
        world = getattr(version, W)
        tables = spec3.public_tables(world)
        parts += [tables["structure"], tables["keys"], tables["blocks"]]
        parts.append(ser.table((r.id, ser.source_str(r.source), ser.atom_str(r.atom))
                               for r in world.system_input.reports))
        counts = Counter(r.source for r in world.system_input.reports)
        parts.append(repr([counts[s] for s in SOURCES]).encode())
    parts.append(repr([(c.pair, c.topic, c.x, c.y, c.low_report, c.high_report)
                       for c in pair.records[W].common]).encode())
    return b"\0".join(parts)


def all_structure(pair) -> tuple:
    return (repr((pair.shared.pairs, pair.shared.extra)), structure_bytes(pair, "A"), structure_bytes(pair, "B"))


def world_bytes(pair, W: str) -> bytes:
    """Everything that belongs to one world: the public tables of both versions and its private tables."""
    private = spec3.private_tables(pair)
    parts = []
    for version in (pair.on, pair.off):
        tables = spec3.public_tables(getattr(version, W))
        parts += [tables[name] for name in sorted(tables)]
    parts += [private[f"{W}/own.tsv"], private[f"{W}/common.tsv"]]
    return b"\0".join(parts)


def content(pair) -> tuple:
    """Everything that is not the structure."""
    habits = pair.habits
    out = [pair.on.reliabilities, habits.active, sorted(habits.original.items()), sorted(habits.copier.items()),
           sorted(habits.K.items())]
    for W in WORLDS:
        world = getattr(pair.on, W)
        record = pair.records[W]
        out += [world.scoring_data.true_atoms, world.system_input.features, world.system_input.reports, record.own,
                record.trials, [(c.q, c.used_on) for c in record.common]]
    return tuple(out)


def relation_atoms() -> list:
    return [ser.AtomId(ser.RELATION, p, (x, y)) for p in range(5) for x in range(20) for y in range(20) if x != y]


# ------------------------------------------------------------------------------------------------ counts (section 7.6)
def count_failures(pair) -> list:
    """The count invariants of section 7.6 as amended, from the final serialized tables of all four worlds."""
    out, vectors = [], set()
    slot_of = list(pair.shared.extra)
    for version, chosen in (("on", pair.on), ("off", pair.off)):
        for W in WORLDS:
            tables = spec3.public_tables(getattr(chosen, W))
            rows = [line.split("\t") for line in tables["reports"].decode().splitlines()]
            keys = dict(line.split("\t")[:2] for line in tables["keys"].decode().splitlines())
            name = f"{version}.{W}"
            if [r[0] for r in rows] != [f"R{n:04d}" for n in range(1080)]:
                out.append(f"{name}: not the 1,080 identifiers in order")
                continue
            sources = [int(r[1][1:]) for r in rows]
            counts = Counter(sources)
            vectors.add(tuple(counts[s] for s in SOURCES))
            if sorted(counts[s] for s in SOURCES) != [131 + d for d in SLOTS]:
                out.append(f"{name}: the total counts are {sorted(counts.values())}")
            if [counts[s] - 131 for s in SOURCES] != slot_of or sorted(slot_of) != list(SLOTS):
                out.append(f"{name}: the counts do not follow the coverage permutation")
            kinds = Counter("E" if keys[r[0]] == "-" else keys[r[0]] for r in rows)
            if (kinds["C"], kinds["R"], kinds["E"]) != (224, 504, 352):
                out.append(f"{name}: C, R and E report counts are {dict(kinds)}")
            core = Counter(int(r[1][1:]) for r in rows if keys[r[0]] != "-")
            if any(core[s] != 91 for s in SOURCES):
                out.append(f"{name}: a source does not have 91 core reports")
            if len({(r[1], r[2]) for r in rows}) != len(rows):
                out.append(f"{name}: a source reports one atom twice")
            reporters: dict = {}
            for _, source, atom, _ in rows:
                reporters.setdefault(atom, []).append(int(source[1:]))
            multiplicity = Counter(len(v) for v in reporters.values())
            if multiplicity != Counter({1: 760, 2: 160}) or len(reporters) != 920:
                out.append(f"{name}: the multiplicities are {dict(multiplicity)}")
            overlaps = Counter(tuple(sorted(v)) for v in reporters.values() if len(v) == 2)
            if overlaps != Counter({tuple(p): 40 for p in pair.shared.pairs}):
                out.append(f"{name}: the overlaps are not forty per matched pair and none elsewhere")
            for atom, v in reporters.items():
                if len(v) == 2 and (not atom.startswith("r2(") or "r3" + atom[2:] in reporters
                                    or "r4" + atom[2:] in reporters):
                    out.append(f"{name}: the common atom {atom} takes part in a complete rule check")
                    break
    if len(vectors) > 1:
        out.append("the counts differ between the worlds or versions")
    return out


# ------------------------------------------------------------------------------------------------ distributions
def chi_square_sf_5(x: float) -> float:
    """Upper tail of chi-square with 5 degrees of freedom."""
    return math.erfc(math.sqrt(x / 2)) + math.sqrt(2 * x / math.pi) * math.exp(-x / 2) * (1 + x / 3)


def binomial_two_sided(used: int, n: int, numerator: int, denominator: int) -> float:
    """Exact two-sided binomial test with success probability numerator / denominator: the sum of the probabilities that
    are not above the observed one, in integers throughout."""
    other = denominator - numerator
    if numerator == 0 or other == 0:
        return 1.0 if used == (0 if numerator == 0 else n) else 0.0
    weights, weight = [], other**n  # weight of k is comb(n, k) numerator^k other^(n - k)
    for k in range(n + 1):
        weights.append(weight)
        if k < n:
            weight = weight * (n - k) * numerator // ((k + 1) * other)
    observed = weights[used]
    return sum(w for w in weights if w <= observed) / denominator**n


def kolmogorov_smirnov_uniform(values) -> tuple:
    """(D, p) of one sample against the uniform distribution on [0, 1]: the Kolmogorov distribution at
    (sqrt(n) + 0.12 + 0.11 / sqrt(n)) D (Stephens' finite-sample form)."""
    x = sorted(values)
    n = len(x)
    d = max(max((i + 1) / n - v, v - i / n) for i, v in enumerate(x))
    t = (math.sqrt(n) + 0.12 + 0.11 / math.sqrt(n)) * d
    if t < 1.18:
        p = 1 - math.sqrt(2 * math.pi) / t * sum(math.exp(-((2 * k - 1) * math.pi) ** 2 / (8 * t * t))
                                                 for k in range(1, 21))
    else:
        p = 2 * sum((-1) ** (k - 1) * math.exp(-2 * k * k * t * t) for k in range(1, 101))
    return d, min(1.0, max(0.0, p))


# ------------------------------------------------------------------------------------------------ tallies
def _add(a, b):
    """Elementwise sum of two nested lists of integers."""
    if isinstance(a, list):
        return [_add(x, y) for x, y in zip(a, b, strict=True)]
    return a + b


class Tally:
    """Intermediate results without a judgement: failures of deterministic checks, counters, integer tables to add up
    and rows to collect."""

    def __init__(self):
        self.failures: list = []
        self.counts: Counter = Counter()
        self.tables: dict = {}
        self.rows: dict = {}

    def check(self, condition, text: str) -> bool:
        self.counts["checks"] += 1
        if not condition:
            self.failures.append(text)
        return bool(condition)

    def table(self, name: str, values) -> None:
        self.tables[name] = _add(self.tables[name], values) if name in self.tables else values

    def row(self, name: str, values) -> None:
        self.rows.setdefault(name, []).append(values)

    def merge(self, other: "Tally") -> None:
        self.failures += other.failures
        self.counts.update(other.counts)
        for name, values in other.tables.items():
            self.table(name, values)
        for name, values in other.rows.items():
            self.rows.setdefault(name, []).extend(values)

    def to_json(self) -> dict:
        return {"failures": self.failures, "counts": dict(self.counts), "tables": self.tables, "rows": self.rows}

    @classmethod
    def from_json(cls, data: dict) -> "Tally":
        out = cls()
        out.failures = list(data["failures"])
        out.counts = Counter(data["counts"])
        out.tables = dict(data["tables"])
        out.rows = dict(data["rows"])
        return out
