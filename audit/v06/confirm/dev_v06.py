"""A57 (PREREG_v0.6 section 8 step 5): the development mode of the confirmatory runner, `py -m audit.v06.confirm.run_v06 dev`.

A smoke test on development worlds (the development seeds of `audit.v06.seeds`, world seed 700000 + i): per valid world the truth-free
pipeline of the confirmatory path (fold split, S-12 estimates, scores, universe and groups of every arm) and the controls F1 to F4. It prints
definedness, F1 to F4 pass or fail and timing, and nothing else. It has NO truth path: it imports neither `confirm.seal`, nor
`audit.v06.sealed_labels`, nor the runner, no label of any world is read, no AUC function is called, and the true-reliability arm is not built
(`true_support` None). Definedness here is structural: whether each of the groups OC, OR and D is non-empty in each evaluation fold (the
condition any component AUC needs; whether both reference-correct and reference-incorrect claims exist needs the labels, which this mode never
reads). Every document is checked against the recursive output allowlist `audit.v06.allowlist` with the keys of `ALLOWED_KEYS` before anything
is printed or written; the allowlist refuses any key outside the list, so an AUC key (or any other result key) cannot pass.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Callable

from audit.v06.allowlist import OutputRefused, validate
from audit.v06.confirm import attempts as AT
from audit.v06.drawing import MAX_DRAWS, WORLD_M
from audit.v06.groups import GROUPS
from audit.v06.seeds import dev_seeds
from audit.v06.universe import InvariantViolation
from tesaron.worlds import WorldGenerationError

__all__ = ["ALLOWED_KEYS", "CONTROLS", "OutputRefused", "dev_document", "dev_lines", "validate_document", "write_document"]

CONTROLS = ("F1", "F2", "F3", "F4")
ALLOWED_KEYS = frozenset({
    "mode", "world_m", "n_valid", "n_drawn", "n_rejected_draws", "n_generation_failures", "n_validity_rejections",
    "score_invariant_failures", "controls", "passed", "failed", "not_run", "F1", "F2", "F3", "F4", "definedness", "folds_all_groups_nonempty",
    "worlds_all_folds_defined", "claims", "OC", "OR", "D", "min", "median", "max", "seconds", "per_world", "draw", "seconds_total", "ok",
    "n_folds_defined", "n_claims"})
MODE_LABEL = "dev"  # the one string value of the document


def validate_document(doc) -> None:
    """Refuses (OutputRefused) a document with a key outside ALLOWED_KEYS, a list of non-numbers or a string that looks like an identity."""
    validate(doc, ALLOWED_KEYS)


def _median(values: list):
    ordered = sorted(values)
    n = len(ordered)
    return ordered[n // 2] if n % 2 else round((ordered[n // 2 - 1] + ordered[n // 2]) / 2, 2)


def _spread(values: list) -> dict:
    return {"min": min(values), "median": _median(values), "max": max(values)} if values else {"min": None, "median": None, "max": None}


def _world(draw: int, hooks: AT.Hooks, clock: Callable[[], float]):
    """(rejection kind or None, per-world dict). No label is read; the true-reliability arm is not built."""
    world_seed, enc_seed, split_seed = dev_seeds(draw)
    t0 = clock()
    try:
        world = hooks.generate(world_seed)
    except WorldGenerationError:
        return "generation", None
    ctx, enc = hooks.encode(world, enc_seed)
    valid, _, _ = hooks.validate(world, ctx, enc)
    if not valid:
        return "validity", None
    inputs = hooks.inputs_of(world, ctx, enc)
    try:
        record = hooks.build_record(inputs, split_seed, None)
    except InvariantViolation:
        return "invariant", {"draw": draw, "seconds": round(clock() - t0, 2)}
    results = list(hooks.fidelity(record))
    by = {r.code: r.ok for r in results}
    claims = {g: [sum(1 for grp in fr.groups.values() if grp == g) for fr in record.folds] for g in GROUPS}
    defined = sum(1 for f in range(len(record.folds)) if all(claims[g][f] > 0 for g in GROUPS))
    return None, {"draw": draw, "controls": {c: by.get(c) for c in CONTROLS}, "n_folds_defined": defined, "claims": claims,
                  "seconds": round(clock() - t0, 2)}


def dev_document(n: int, *, hooks: AT.Hooks | None = None, max_draws: int = MAX_DRAWS, clock: Callable[[], float] = time.perf_counter,
                 log: Callable[[str], None] | None = None) -> dict:
    """The development document of the first `n` valid development worlds (at most `max_draws` draws). Only structural numbers: control
    outcomes, group sizes, definedness and seconds."""
    hooks = hooks or AT.Hooks()
    t_start = clock()
    worlds, rejected = [], {"generation": 0, "validity": 0, "invariant": 0}
    draw = 0
    while len(worlds) < n and draw < max_draws:
        kind, info = _world(draw, hooks, clock)
        draw += 1
        if kind in ("generation", "validity"):
            rejected[kind] += 1
        elif kind == "invariant":
            rejected["invariant"] += 1
            worlds.append({**info, "controls": {c: None for c in CONTROLS}, "n_folds_defined": 0, "claims": {g: [] for g in GROUPS}})
        else:
            worlds.append(info)
        if log is not None and kind is None:
            log(f"{len(worlds)} of {n} valid development worlds ({draw} draws)")
    ran = {c: [w["controls"][c] for w in worlds if w["controls"][c] is not None] for c in CONTROLS}
    controls = {c: {"passed": sum(1 for ok in ran[c] if ok), "failed": sum(1 for ok in ran[c] if not ok),
                    "not_run": len(worlds) - len(ran[c])} for c in CONTROLS}
    definedness = {"folds_all_groups_nonempty": _spread([w["n_folds_defined"] for w in worlds]),
                   "worlds_all_folds_defined": sum(1 for w in worlds if w["n_folds_defined"] == 4)}
    claims = {g: _spread([k for w in worlds for k in w["claims"][g]]) for g in GROUPS}
    return {"mode": MODE_LABEL, "world_m": WORLD_M, "n_valid": len(worlds), "n_drawn": draw, "n_generation_failures": rejected["generation"],
            "n_validity_rejections": rejected["validity"], "score_invariant_failures": rejected["invariant"], "controls": controls,
            "definedness": definedness, "claims": claims,
            "per_world": {str(i): {"draw": w["draw"], "seconds": w["seconds"]} for i, w in enumerate(worlds)},
            "seconds": _spread([w["seconds"] for w in worlds]), "seconds_total": round(clock() - t_start, 1)}


def dev_lines(doc: dict) -> list:
    """The console lines of a (validated) development document: definedness, F1 to F4 pass or fail, timing."""
    validate_document(doc)
    out = [f"dev: {doc['n_valid']} valid development worlds at m = {doc['world_m']} ({doc['n_drawn']} draws; {doc['n_generation_failures']} "
           f"generation failures, {doc['n_validity_rejections']} validity rejections, {doc['score_invariant_failures']} score-invariant failures)"]
    for c in CONTROLS:
        v = doc["controls"][c]
        out.append(f"  control {c}: {v['passed']} pass, {v['failed']} fail, {v['not_run']} not run (fail-fast)")
    d = doc["definedness"]
    s = d["folds_all_groups_nonempty"]
    out.append(f"  definedness (structural: OC, OR and D all non-empty in the fold): folds per world min {s['min']}, median {s['median']}, "
               f"max {s['max']}; worlds with all four folds {d['worlds_all_folds_defined']} of {doc['n_valid']}")
    for g in GROUPS:
        c = doc["claims"][g]
        out.append(f"  {g} claims per world-fold: min {c['min']}, median {c['median']}, max {c['max']}")
    t = doc["seconds"]
    out.append(f"  seconds per world: min {t['min']}, median {t['median']}, max {t['max']}; total {doc['seconds_total']}")
    return out


def write_document(doc: dict, out: Path, root: Path) -> Path:
    """Write the validated document to `out` (a .json file) outside prereg/ and run/; never overwrites."""
    import json

    validate_document(doc)
    out = Path(out).resolve()
    for forbidden in ("prereg", "run"):
        base = (Path(root) / forbidden).resolve()
        if out == base or base in out.parents:
            raise OutputRefused(f"development output must not go into {forbidden}/")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "x", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, indent=1, sort_keys=True, allow_nan=False)
        fh.write("\n")
    return out
