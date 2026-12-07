"""Shared pieces of the v0.6 Layer-1 gate study for H1 (PREREG_v0.6 section 6.3, "The design of part 3b", D1 to D6; Appendix A49 to A53).

A gate study file is loaded by Truth_Gate with its leak guard armed: no file may be opened while the study runs, and a module that is
not yet imported cannot be imported then (its source file would be opened). Everything this module uses is therefore imported at the top of
the module, nothing is imported inside a function, and `audit.v06.gate.certify` imports every module before the guard is armed. Nothing
here reads a file, starts a process or uses the network.

The study reads no real correctness label. It builds the first 30 development worlds (draw indices 0 to 29), runs the truth-free pipeline of
`audit.v06.confirm.pipeline` (split, S-12 on the training folds, scores, universe, groups) and keeps, per world, evaluation fold and
component (OC, OR, D), the claims in canonical order (the sorted order of `values.component_aucs`), the L-arm scores and the exact midrank
positions u. Those structures are built once, at the first call, and never change afterwards (D5): they sit in tuples and read-only arrays.
Per sample only the synthetic labels vary.

  D1  the data of a sample: exactly five numeric arrays, inserted in the order score (float64), label (int8, 1 correct), world (int16),
      fold (int8), component (int8: 0 OC, 1 OR, 2 D), one row per claim, the rows in the order world, fold, component, canonical claim order.
  D2  the labels: one `rng.random()` per claim in that order; a claim is wrong iff `Fraction(draw) < w(u)` (w = 2/5 (1 - u) for plus and
      minus, 3/10 for null; compared exactly); only after every draw the repair, per component-fold in the same order: no wrong label gives
      `rng.integers(n)` made wrong, `elif` no correct label gives `rng.integers(n)` made correct (n the claims of the component-fold).
  D3  `judge_h1`: validate, then `confirm.values`, then `confirm.h1.h1_test`; True iff H1 is rejected. A malformed sample is False; an
      unexpected exception is never turned into False (it reaches Truth_Gate as a hard UNDEFINED).
  D4  reversing scores: 1.0 - s in IEEE double.

The rng of every sample is Truth_Gate's (`truth_gate.sampling.stream_rng`); the functions here take it as an argument. No global generator.
"""

from __future__ import annotations

import hashlib
import math
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from fractions import Fraction

import numpy as np

from audit.v05.worlds import check_valid_v05
from audit.v06.confirm import h1 as H1
from audit.v06.confirm import values as VALUES
from audit.v06.confirm import worldpath as WP
from audit.v06.confirm.pipeline import build_world_record
from audit.v06.gate import lock as LOCK
from audit.v06.groups import GROUPS
from audit.v06.outer import inputs_of
from audit.v06.seeds import dev_seeds
from tesaron.worlds import WorldGenerationError

__all__ = ["COMPONENTS", "DTYPES", "GateStructureError", "KEYS", "N_FOLDS", "N_WORLDS", "NULL_RATE", "PLUS_FACTOR", "Structures",
           "assemble", "draw_labels", "fingerprint", "is_valid_sample", "judge_h1", "midrank", "minus_sample",
           "null_labels", "null_sample", "one_component_reversed", "outside_report", "plus_labels", "plus_sample", "real_structures", "repair",
           "reverse_components", "structure_of_record", "two_components_reversed", "world_record"]

N_WORLDS = 30
N_FOLDS = 4
COMPONENTS = GROUPS  # ("OC", "OR", "D"): the component code of a row is its index here
KEYS = ("score", "label", "world", "fold", "component")  # D1: the insertion order
DTYPES = {"score": np.dtype(np.float64), "label": np.dtype(np.int8), "world": np.dtype(np.int16), "fold": np.dtype(np.int8),
          "component": np.dtype(np.int8)}
PLUS_FACTOR = Fraction(2, 5)  # plus and minus: a claim is wrong with probability 2/5 (1 - u)
NULL_RATE = Fraction(3, 10)  # null: a claim is wrong with probability 3/10, whatever its score


class GateStructureError(RuntimeError):
    """A world structure that the gate refuses (an invalid or ungeneratable development world, fewer than two claims in a component-fold)."""


# ------------------------------------------------------------------------------------------------ the development worlds (A49)
def world_record(i: int):
    """The truth-free `WorldRecord` of development draw `i` through the canonical functions: `dev_seeds`, the world path of `confirm.worldpath` (the one
    implementation, shared with the confirmatory attempts: `_generate`, then `_encode` at omega 1.00 with its scope check), `check_valid_v05`, `inputs_of`,
    `build_world_record` with `true_support` None. A draw that cannot be generated or is not valid is an error (no skip, no replacement draw); the scope error
    of `worldpath` propagates. No truth, no label, no correctness is read."""
    world_seed, enc_seed, split_seed = dev_seeds(i)
    try:
        world = WP._generate(world_seed)
    except WorldGenerationError as exc:
        raise GateStructureError(f"development draw {i} cannot be generated") from exc
    ctx, enc = WP._encode(world, enc_seed)
    valid, reason, _ = check_valid_v05(world, ctx, enc)
    if not valid:
        raise GateStructureError(f"development draw {i} is not valid: {reason}")
    return build_world_record(inputs_of(world, ctx, enc), split_seed, None)


# ------------------------------------------------------------------------------------------------ the midrank position (A51)
def midrank(scores) -> tuple:
    """u = (2L + E) / (2n) as exact Fractions, one per score, in the order of `scores`: L the number of scores below x, E the size of x's tie group
    (itself included), n the number of scores; ties are IEEE double equality, a low score gives a low u. ValueError for a score that is not finite."""
    values = [float(x) for x in scores]
    if any(not math.isfinite(x) for x in values):
        raise ValueError("a score is not finite")
    ordered = sorted(values)
    n = len(values)
    out = []
    for x in values:
        below = bisect_left(ordered, x)
        equal = bisect_right(ordered, x) - below
        out.append(Fraction(2 * below + equal, 2 * n))
    return tuple(out)


# ------------------------------------------------------------------------------------------------ the stored structures (D5)
def _frozen(array: np.ndarray) -> np.ndarray:
    array.flags.writeable = False
    return array


@dataclass(frozen=True, eq=False)
class Structures:
    """The memoised structures of the gate worlds, in the row order of D1. Held in tuples and read-only arrays; never modified after `assemble`."""

    score: np.ndarray  # float64, the L-arm score of each claim
    world: np.ndarray  # int16
    fold: np.ndarray  # int8
    component: np.ndarray  # int8
    u: tuple  # the exact midrank position of each claim (Fractions), per component-fold
    plus_w: tuple  # (numerator, denominator) of w(u) = 2/5 (1 - u), reduced, per claim
    segments: tuple  # (world, fold, component, start, stop) of every component-fold, in row order
    claims: tuple  # per segment, the claims in canonical order (as given to `assemble`)

    def __post_init__(self):
        for name in ("score", "world", "fold", "component"):
            array = getattr(self, name)
            if not isinstance(array, np.ndarray) or array.flags.writeable:
                raise TypeError(f"the stored array {name} must be a read-only ndarray")
        for name in ("u", "plus_w", "segments", "claims"):
            if not isinstance(getattr(self, name), tuple):
                raise TypeError(f"the stored {name} must be a tuple")

    @property
    def size(self) -> int:
        return len(self.score)


def structure_of_record(world_index: int, record, arm: str = "L") -> tuple:
    """The segments of one world from its truth-free `WorldRecord`: ((fold, component, claims, scores), ...) in the order fold 0 to 3, then OC, OR, D,
    the claims of a component in the canonical order (`sorted(groups)` filtered by the group, as in `values.component_aucs`) with the scores of `arm`.
    A component-fold with fewer than two claims is refused (D5)."""
    out = []
    for fr in sorted(record.folds, key=lambda f: f.fold):
        ordered = sorted(fr.groups)
        for code, group in enumerate(COMPONENTS):
            claims = tuple(c for c in ordered if fr.groups[c] == group)
            if len(claims) < 2:
                raise GateStructureError(f"world {world_index}, fold {fr.fold}, component {group} holds fewer than two claims")
            out.append((fr.fold, code, claims, tuple(float(fr.scores[arm][c]) for c in claims)))
    return tuple(out)


def assemble(parts) -> Structures:
    """The immutable `Structures` of [(world_index, segments)] (segments as `structure_of_record` gives them), in the given order."""
    score, world, fold, component, u, plus_w, segments, claims = [], [], [], [], [], [], [], []
    start = 0
    for world_index, segs in parts:
        for f, code, cl, sc in segs:
            if len(cl) < 2 or len(cl) != len(sc):
                raise GateStructureError(f"world {world_index}, fold {f}, component {code}: fewer than two claims or unequal lengths")
            positions = midrank(sc)
            n = len(cl)
            score.extend(float(x) for x in sc)
            world.extend([world_index] * n)
            fold.extend([f] * n)
            component.extend([code] * n)
            u.extend(positions)
            for p in positions:
                w = PLUS_FACTOR * (1 - p)
                plus_w.append((w.numerator, w.denominator))
            segments.append((world_index, f, code, start, start + n))
            claims.append(tuple(cl))
            start += n
    return Structures(_frozen(np.array(score, dtype=np.float64)), _frozen(np.array(world, dtype=np.int16)), _frozen(np.array(fold, dtype=np.int8)),
                      _frozen(np.array(component, dtype=np.int8)), tuple(u), tuple(plus_w), tuple(segments), tuple(claims))


_MEMO: list = []  # at most one entry: the Structures of the real development worlds, built at the first call


def real_structures() -> Structures:
    """The structures of development draws 0 to 29, built at the first call (an invalid draw, a failure or a component-fold of fewer than two claims
    raises) and returned unchanged by every later call."""
    if not _MEMO:
        _MEMO.append(assemble([(i, structure_of_record(i, world_record(i))) for i in range(N_WORLDS)]))
    return _MEMO[0]


def fingerprint(structures: Structures) -> str:
    """SHA-256 over every stored datum (scores, row keys, u, w, segments, claims): equal before and after any number of samples if nothing changed."""
    digest = hashlib.sha256()
    for array in (structures.score, structures.world, structures.fold, structures.component):
        digest.update(array.tobytes())
    digest.update(repr((structures.u, structures.plus_w, structures.segments, structures.claims)).encode("utf-8"))
    return digest.hexdigest()


# ------------------------------------------------------------------------------------------------ the synthetic labels (A51)
def draw_labels(structures: Structures, rng, family: str) -> np.ndarray:
    """The labels before the repair: one `rng.random()` per claim in row order; wrong (0) iff `Fraction(draw) < w`, compared exactly with integers
    (a draw d = p/q, a threshold a/b: d < a/b iff p b < a q). `family` is "plus" (w = 2/5 (1 - u), also minus) or "null" (w = 3/10)."""
    if family not in ("plus", "null"):
        raise ValueError("the family is plus or null")
    thresholds = structures.plus_w if family == "plus" else None
    null = (NULL_RATE.numerator, NULL_RATE.denominator)
    out = np.ones(structures.size, dtype=np.int8)
    for k in range(structures.size):
        num, den = null if thresholds is None else thresholds[k]
        p, q = float(rng.random()).as_integer_ratio()
        if p * den < num * q:
            out[k] = 0
    return out


def repair(structures: Structures, labels: np.ndarray, rng) -> np.ndarray:
    """The eligibility repair (normative, D2), after every label has been drawn, per component-fold in row order: if it has no wrong label, one claim
    chosen by `rng.integers(n)` over its canonical claim list is made wrong; `elif` it has no correct label, one chosen the same way is made correct.
    The choice never looks at a score. `labels` is changed in place and returned."""
    for _, _, _, start, stop in structures.segments:
        n = stop - start
        block = labels[start:stop]
        if not (block == 0).any():
            block[int(rng.integers(n))] = 0
        elif not (block == 1).any():
            block[int(rng.integers(n))] = 1
    return labels


def plus_labels(structures: Structures, rng) -> np.ndarray:
    return repair(structures, draw_labels(structures, rng, "plus"), rng)


def null_labels(structures: Structures, rng) -> np.ndarray:
    return repair(structures, draw_labels(structures, rng, "null"), rng)


# ------------------------------------------------------------------------------------------------ the samples (D1, A53)
def _sample(structures: Structures, labels: np.ndarray) -> dict:
    """Fresh arrays of the five keys in the order of D1 (copies of the stored arrays, so no sample shares memory with another or with the structures)."""
    return {"score": structures.score.copy(), "label": labels, "world": structures.world.copy(), "fold": structures.fold.copy(),
            "component": structures.component.copy()}


def plus_sample(structures: Structures, rng) -> dict:
    return _sample(structures, plus_labels(structures, rng))


def null_sample(structures: Structures, rng) -> dict:
    return _sample(structures, null_labels(structures, rng))


def minus_sample(structures: Structures, rng) -> dict:
    """The plus procedure run with the minus stream's own generator, then every score replaced by 1 - s, labels unchanged (the declared change: the score
    key). A pure function of the generator: it carries no state."""
    data = plus_sample(structures, rng)
    data["score"] = 1.0 - data["score"]  # the same key position
    return data


def reverse_components(data: dict, components) -> dict:
    """A new sample from `data` with the scores of the rows of the given component codes replaced by 1.0 - s; every other array is copied and the input
    is not changed. The key order is the input's."""
    mask = np.isin(data["component"], list(components))
    out = {key: np.array(value, copy=True) for key, value in data.items()}
    out["score"] = np.where(mask, 1.0 - data["score"], data["score"])
    return out


def two_components_reversed(data: dict, rng=None) -> dict:
    """The control: OR and D scores become 1 - s, OC stays (it is a Truth_Gate transform, so the generator is unused)."""
    return reverse_components(data, (1, 2))


def one_component_reversed(data: dict) -> dict:
    """The outside report's branch: the OC scores become 1 - s (never declared to Truth_Gate)."""
    return reverse_components(data, (0,))


# ------------------------------------------------------------------------------------------------ the judge (A52, D3)
def is_valid_sample(data) -> bool:
    """The seven points of D3, in this order of work (type and shape first, values later): (1) exactly the five keys with exactly the dtypes of D1 (the
    insertion order is not examined); (2) one-dimensional arrays of equal length; (3) the worlds are exactly 0 to 29; (4) every world has the four folds;
    (5) every world-fold has the three components; (6) every component-fold has at least two claims and both label classes; (7) scores finite and in
    [0, 1], labels 0 or 1. False for anything else; it raises nothing for any dict of ndarrays of any dtype and shape."""
    if not isinstance(data, dict) or set(data) != set(KEYS):
        return False
    arrays = {key: data[key] for key in KEYS}
    if not all(isinstance(a, np.ndarray) and a.dtype == DTYPES[key] for key, a in arrays.items()):
        return False
    if any(a.ndim != 1 for a in arrays.values()) or len({a.shape[0] for a in arrays.values()}) != 1 or arrays["score"].shape[0] == 0:
        return False
    score, label, world, fold, component = (arrays[k] for k in KEYS)
    if not np.isfinite(score).all() or score.min() < 0.0 or score.max() > 1.0 or not np.isin(label, (0, 1)).all():
        return False
    if world.min() < 0 or world.max() >= N_WORLDS or fold.min() < 0 or fold.max() >= N_FOLDS or component.min() < 0 or component.max() >= len(COMPONENTS):
        return False
    if len(np.unique(world)) != N_WORLDS:
        return False
    key = world.astype(np.int64) * (N_FOLDS * len(COMPONENTS)) + fold.astype(np.int64) * len(COMPONENTS) + component.astype(np.int64)
    cells = N_WORLDS * N_FOLDS * len(COMPONENTS)
    count = np.bincount(key, minlength=cells)
    if (count == 0).any():  # a missing fold or component of some world
        return False
    if (count < 2).any():
        return False
    correct = np.bincount(key, weights=label.astype(np.float64), minlength=cells)
    return bool(((correct > 0) & (correct < count)).all())


def _world_values(data: dict) -> list:
    """M_w of worlds 0 to 29 from a validated sample, through `confirm.values` (component AUCs, fold macro, world value), claim identity = the row."""
    score, label, world, fold, component = (data[k] for k in KEYS)
    cells = N_FOLDS * len(COMPONENTS)
    key = world.astype(np.int64) * cells + fold.astype(np.int64) * len(COMPONENTS) + component.astype(np.int64)
    order = np.argsort(key, kind="stable")
    sorted_key = key[order]
    bounds = np.searchsorted(sorted_key, np.arange(N_WORLDS * cells + 1))
    values = []
    for w in range(N_WORLDS):
        macros = []
        for f in range(N_FOLDS):
            scores, groups, labels = {}, {}, {}
            for c, group in enumerate(COMPONENTS):
                cell = w * cells + f * len(COMPONENTS) + c
                for j in order[bounds[cell]:bounds[cell + 1]].tolist():
                    scores[j] = float(score[j])
                    groups[j] = group
                    labels[j] = bool(label[j] == 1)
            macros.append(VALUES.fold_macro(VALUES.component_aucs(scores, groups, labels)))
        values.append(VALUES.world_value(macros))
    return values


def judge_h1(data) -> bool:
    """HOLDS iff H1 is rejected on this sample's 30-world experiment. Validates (D3), then `confirm.values`, then `confirm.h1.h1_test`; returns
    `bool(result.reject)`. A malformed sample is False. An unexpected exception (in `values`, in `h1_test` or here) is not caught: Truth_Gate records
    it as a hard UNDEFINED. Never None."""
    if not is_valid_sample(data):
        return False
    return bool(H1.h1_test(_world_values(data)).reject)


# ------------------------------------------------------------------------------------------------ the outside report (D6)
def outside_report(structures: Structures, samples: int, make_rng) -> dict:
    """`one_component_reversed`, reported only: the plus samples i = 0 to samples - 1 (regenerated with `make_rng(i)`, the generator of `world:plus`
    for sample i), the OC scores replaced by 1 - s, `judge_h1`. It is not declared to Truth_Gate and never changes the certificate's verdict."""
    rejections = sum(int(judge_h1(one_component_reversed(plus_sample(structures, make_rng(i))))) for i in range(samples))
    return {"branch": LOCK.OUTSIDE_BRANCH, "reversed_component": LOCK.OUTSIDE_COMPONENT, "samples": samples, "h1_rejections": rejections,
            "statement": LOCK.OUTSIDE_STATEMENT}  # the constants live in `lock`, which checks GATE_TOOL.json against the same ones
