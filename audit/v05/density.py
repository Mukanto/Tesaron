"""Density study S5 of Tesaron v0.5 (prereg/v05/PLAN.md section 3, SPEC_v0.5 S-15).

    py -m audit.v05.density [--quick] [--out PATH_OR_DIR]

For each multiplier m of the grid it draws worlds (world seed 850000 + i, encoder seed 860000 + i, the same sequence for
every m) until 100 are valid, runs the estimator of S-12 and the statements and bands of S-14 / PLAN section 5 on the
learned arm (the encoding with the estimated support) and on the given arm (the v0.3 system), and chooses the smallest m
whose median over the worlds of the per-world median over the 8 sources of c_s is at least 5. If no m does, the study
stops (`chosen_m` null, `stop` true) and the author decides; there is no fallback.

No truth is used. The outer loop holds the `World` (to generate, encode, check validity, list the D_derive reports and
re-encode); the per-world functions `truth_free_estimate` and `truth_free_arms` receive no `World`. World validity returns
only (valid, reason); |H| is dropped at once. The document is scanned for forbidden keys (S-15) and the run fails if the
scan finds one. Everything is held in memory and written once, at the end; a failed check or an exhausted draw cap writes
nothing.

`--quick`: 2 valid worlds for m in (1, 3), written to --out (outside prereg/ and run/), no numeric result on the console.
"""

from __future__ import annotations

import argparse
import hashlib
import platform
import statistics
import sys
import time
from fractions import Fraction
from pathlib import Path

import numpy as np

from audit.v04.diagnosis import StudyCheckError, check, inside, to_jsonable, write_json_new
from audit.v05.estimator import derive_reports_of, estimate_support, reencode
from audit.v05.statements import statements
from audit.v05.t2 import world_bands
from audit.v05.worlds import build_v05, check_valid_v05
from audit.worldset import MAX_DRAWS, WorldSetError
from tesaron.worlds import WorldGenerationError

ROOT = Path(__file__).resolve().parent.parent.parent
PLAN_COMMIT = "f6fb78a"
PLAN_REL = "prereg/v05/PLAN.md"
SPEC_REL = "SPEC_v0.5.md"
DEFAULT_OUT_REL = "prereg/v05/DENSITY_STUDY.json"
DEFAULT_NAME, QUICK_NAME = "DENSITY_STUDY.json", "DENSITY_QUICK.json"

GRID = (1, 1.5, 2, 3, 4, 5)
GRID_QUICK = (1, 3)
N_VALID, N_VALID_QUICK = 100, 2
WORLD_SEED_BASE, ENC_SEED_BASE = 850000, 860000
CRITERION = Fraction(5)  # the median over worlds of the per-world median c_s must be at least this
# S-15: no key of the document may contain one of these parts
FORBIDDEN_KEY_PARTS = ("truth", "correct", "wrong", "false_", "reliab", "new_true", "new_false", "error")

IMPLEMENTER_INTERPRETATIONS = [
    "v05_world_params uses the v0.3 module constants Q_TRUE = 0.1875 and Q_FALSE = 0.0075 times m, which is the formula of "
    "S-13 (0.1875 * m, 0.0075 * m) evaluated on the same floats",
    "the estimator's `sources` is sorted(context.support), i.e. only the key names of the context's support; its values (the "
    "given degrees) are never read; the estimator takes the D_derive reports, the encoding's units, the rules and the "
    "vocabulary",
    "derive_reports_of lists every report row whose row id is in encoding.derive_ids (sorted by row id); the study stops if one "
    "of them names an atom outside the vocabulary, because the estimator would count it in n_s while the encoder gives it no "
    "unit (no such row occurs in the generator's worlds)",
    "supply count: a fact (polarity, atom) is supplied once by each report that gives it (a source reports an atom at most "
    "once, so every singly supplied report fact belongs to exactly one report) and once more by a class fact; a class fact is "
    "(POS, atom) of a unit whose atom's predicate starts with 'c', whose status is OBSERVED (a NOT_COMPUTED unit gives none) "
    "and whose mu_pos >= alpha_e = 0.7, compared as the interface compares degrees (floats)",
    "the implicated reports are computed by the 'cone' method: a report whose fact is outside the backward cone of the "
    "conflict facts over the ground rule instances of the closure of F is skipped without a closure (proof in "
    "audit/v05/estimator.py); the reports inside the cone get the S-12 counterfactual closure. tests/test_v05_estimator.py "
    "asserts equality with the brute-force definition on development worlds",
    "the estimator's support record also lists the implicated row ids; the study JSON does not store them",
    "a derived statement's own degrees mu+ and mu- are 0 for an atom with no unit and for an atom whose unit is NOT_COMPUTED "
    "(such a unit produces no interface fact, so the atom is outside I); the density study does not use the derived flag",
    "a ground rule instance with an empty body would be a way of degree max(initial degrees) in the max-min fixpoint (the level "
    "of the first cut of the sweep); no rule of the generator has an empty body",
    "survival: the cut sweep is the reported map and the max-min fixpoint is asserted equal for every world of the study "
    "(both for the learned and for the given arm)",
    "the population of a world is every vocabulary atom with a statement (s+ != s-, so a degree > 0); band sizes and the "
    "definedness flag are of that population",
    "--out: a path ending in .json is the output file; any other path is a directory that receives DENSITY_STUDY.json "
    "(DENSITY_QUICK.json for --quick); the study never overwrites; --quick refuses an output inside prereg/ or run/",
    "the draw cap is v0.3's MAX_DRAWS (200 draws per m); a generator failure (WorldGenerationError) is a rejected draw with "
    "reason generator_failed; the validity reasons are those of check_valid_v03_run (pcm_unusable, h_too_small) as it returns "
    "them; |H| is dropped, never stored",
    "median of an even count is the mean of the two middle values (an exact Fraction); the per-world median is over the 8 "
    "sources' c_s; median_n_s is pooled over all (world, source) pairs of the m, median_n_conflict_atoms and "
    "median_distinct_d_s are over the worlds; 'distinct d_s' counts distinct exact fractions among the 8 sources",
    "definedness share = worlds with defined T-2 bands / valid worlds, for each arm (learned, given)",
    "seconds per world = wall clock of the whole valid draw (generation, encoding, validity, estimator, re-encoding, "
    "statements and bands for both arms); the time of rejected draws is not included; it is the only non-reproducible field",
    "the criterion 'median >= 5' is evaluated on exact Fractions; chosen_m is the smallest m of the grid for which it holds "
    "(every m of the grid is run, so the summaries of the larger m are also reported)",
    "the console shows progress per m (valid worlds done, draws used, elapsed seconds) on stderr and never a result",
]


# ===================================================================================== truth-free per-world code
def truth_free_estimate(reports, enc_given, rules, vocab, sources):
    """(support, support record) of S-12 from the D_derive reports and the given encoding's units. No World."""
    return estimate_support(reports, enc_given.units, rules, vocab, sources)


def arm_record(units, rules, vocab) -> dict:
    """Number of statements, band sizes and definedness of the statements of an encoding. No World."""
    stm = statements(units, rules, vocab)
    wb = world_bands([s.degree for s in stm])
    return {"n_statements": wb["n"], "band_sizes": list(wb["band_sizes"]), "defined": wb["defined"]}


def truth_free_arms(enc_given, enc_learned, rules, vocab) -> dict:
    """Statements, bands and definedness for the learned arm (the encoding with the estimated support) and the given arm
    (the v0.3 system). No World."""
    return {"learned": arm_record(enc_learned.units, rules, vocab), "given": arm_record(enc_given.units, rules, vocab)}


def median_fraction(values) -> Fraction:
    """Median of a non-empty list of numbers as an exact Fraction (mean of the two middle values for an even count)."""
    v = sorted(Fraction(x) for x in values)
    mid = len(v) // 2
    return v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2


def estimator_record(record: dict) -> dict:
    """The per-world fields of the estimator's record that the study keeps."""
    srcs = record["sources"]
    return {
        "per_source": {s: {"n_s": v["n_s"], "c_s": v["c_s"], "d_s": v["d_s"]} for s, v in srcs.items()},
        "n_conflict_atoms": record["n_conflict_atoms"],
        "n_singly_supplied": record["n_singly_supplied"],
        "median_c_s": median_fraction([v["c_s"] for v in srcs.values()]),
        "distinct_d_s": len({v["d_s"] for v in srcs.values()}),
    }


# ============================================================================================== the outer loop
def process_valid_world(world, ctx, enc_given, m, draw: int, ws: int, es: int, t_start: float) -> dict:
    """The record of one valid world. The world is used only to list the D_derive reports and to re-encode; the estimator
    and the arms get no World."""
    reports = derive_reports_of(world, enc_given)
    sources = sorted(ctx.support)
    support, rec = truth_free_estimate(reports, enc_given, ctx.rules, ctx.vocabulary, sources)
    enc_learned = reencode(world, ctx, enc_given, support)
    arms = truth_free_arms(enc_given, enc_learned, ctx.rules, ctx.vocabulary)
    return {
        "m": m, "draw": draw, "world_seed": ws, "enc_seed": es, "valid": True,
        **estimator_record(rec),
        "arms": arms,
        "seconds": round(time.perf_counter() - t_start, 3),
    }


def run_m(m, n_valid: int, log, max_draws: int = MAX_DRAWS, build=build_v05, world_base: int = WORLD_SEED_BASE,
          enc_base: int = ENC_SEED_BASE) -> dict:
    """The first `n_valid` valid worlds of the seed sequence for multiplier m: {"worlds", "rejected"}. The seed bases
    are the study's (850000, 860000); a test passes development bases instead."""
    worlds, rejected = [], []
    draw = 0
    while len(worlds) < n_valid:
        if draw >= max_draws:
            raise WorldSetError(f"m = {m}: only {len(worlds)} valid worlds of {n_valid} within {max_draws} draws "
                                f"({len(rejected)} rejected)")
        i = draw
        draw += 1
        ws, es = world_base + i, enc_base + i
        t0 = time.perf_counter()
        try:
            world, ctx, enc = build(ws, es, m)
        except WorldGenerationError:
            rejected.append({"draw": i, "world_seed": ws, "reason": "generator_failed"})
            continue
        ok, reason, _ = check_valid_v05(world, ctx, enc)  # |H| is dropped at once
        if not ok:
            rejected.append({"draw": i, "world_seed": ws, "reason": reason})
            continue
        worlds.append(process_valid_world(world, ctx, enc, m, i, ws, es, t0))
        log(f"m = {m}: {len(worlds)} of {n_valid} valid worlds done ({draw} draws)")
    return {"worlds": worlds, "rejected": rejected}


def share_record(num: int, den: int) -> dict:
    return {"num": num, "den": den, "exact": Fraction(num, den)}


def summarize_m(m, worlds: list, rejected: list) -> dict:
    """The per-m summary of the density study (all truth-free)."""
    per_world_median = [w["median_c_s"] for w in worlds]
    median_c = median_fraction(per_world_median)
    by_reason: dict = {}
    for r in rejected:
        by_reason[r["reason"]] = by_reason.get(r["reason"], 0) + 1
    n = len(worlds)
    return {
        "m": m,
        "n_valid": n,
        "n_rejected": len(rejected),
        "rejections_by_reason": dict(sorted(by_reason.items())),
        "median_of_world_median_c_s": median_c,
        "criterion_met": median_c >= CRITERION,
        "median_n_s": median_fraction([v["n_s"] for w in worlds for v in w["per_source"].values()]),
        "median_n_conflict_atoms": median_fraction([w["n_conflict_atoms"] for w in worlds]),
        "median_distinct_d_s": median_fraction([w["distinct_d_s"] for w in worlds]),
        "share_all_d_s_distinct": share_record(sum(1 for w in worlds if w["distinct_d_s"] == len(w["per_source"])), n),
        "definedness_share_learned": share_record(sum(1 for w in worlds if w["arms"]["learned"]["defined"]), n),
        "definedness_share_given": share_record(sum(1 for w in worlds if w["arms"]["given"]["defined"]), n),
        "median_seconds_per_world": round(float(statistics.median(w["seconds"] for w in worlds)), 3),
    }


def choose_m(summaries: list):
    """(chosen m or None, stop flag): the smallest m of the grid whose criterion holds; no fallback."""
    for s in summaries:
        if s["criterion_met"]:
            return s["m"], False
    return None, True


def forbidden_keys(doc, path: str = "") -> list:
    """Paths of every dict key (at any depth) that contains a forbidden part of S-15."""
    bad = []
    if isinstance(doc, dict):
        for k, v in doc.items():
            here = f"{path}/{k}"
            if any(part in str(k).lower() for part in FORBIDDEN_KEY_PARTS):
                bad.append(here)
            bad += forbidden_keys(v, here)
    elif isinstance(doc, (list, tuple)):
        for i, v in enumerate(doc):
            bad += forbidden_keys(v, f"{path}[{i}]")
    return bad


def code_hashes(root: Path = ROOT) -> dict:
    return {f"audit/v05/{p.name}": hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((root / "audit" / "v05").glob("*.py"))}


def run_study(quick: bool, log, grid=None, n_valid=None, max_draws: int = MAX_DRAWS, build=build_v05,
              world_base: int = WORLD_SEED_BASE, enc_base: int = ENC_SEED_BASE) -> dict:
    grid = grid if grid is not None else (GRID_QUICK if quick else GRID)
    n_valid = n_valid if n_valid is not None else (N_VALID_QUICK if quick else N_VALID)
    t0 = time.perf_counter()
    per_m, summaries = {}, []
    for m in grid:
        t_m = time.perf_counter()
        res = run_m(m, n_valid, log, max_draws, build, world_base, enc_base)
        s = summarize_m(m, res["worlds"], res["rejected"])
        summaries.append(s)
        per_m[str(m)] = {"summary": s, "rejected": res["rejected"], "worlds": res["worlds"]}
        log(f"m = {m} finished in {time.perf_counter() - t_m:.1f} s")
    chosen, stop = choose_m(summaries)
    doc = {
        "study": "S5 density study, Tesaron v0.5",
        "quick": quick,
        "plan": {"path": PLAN_REL, "commit": PLAN_COMMIT},
        "spec": SPEC_REL,
        "code_sha256": code_hashes(),
        "grid": list(grid),
        "n_valid_per_m": n_valid,
        "seeds": {"rule": f"world seed {world_base} + i, encoder seed {enc_base} + i for draw i = 0, 1, ...; the same "
                          "sequence for every m",
                  "max_draws": max_draws},
        "criterion": "median over the valid worlds of the per-world median over the 8 sources of c_s is at least 5",
        "per_m": per_m,
        "chosen_m": chosen,
        "stop": stop,
        "implementer_interpretations": IMPLEMENTER_INTERPRETATIONS,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "runtime_seconds": round(time.perf_counter() - t0, 1),
    }
    bad = forbidden_keys(to_jsonable(doc))
    check(not bad, f"the document has forbidden keys: {bad[:3]}")
    doc["forbidden_key_scan"] = {"parts": list(FORBIDDEN_KEY_PARTS), "found": []}
    return doc


def resolve_out(out: Path | None, quick: bool) -> Path:
    if out is None:
        return ROOT / DEFAULT_OUT_REL
    if out.suffix.lower() == ".json":
        return out
    return out / (QUICK_NAME if quick else DEFAULT_NAME)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -m audit.v05.density", description="Density study S5 of Tesaron v0.5")
    ap.add_argument("--quick", action="store_true", help="2 valid worlds for m in (1, 3); needs --out outside prereg/ and run/; "
                                                          "no numeric result is printed")
    ap.add_argument("--out", type=Path, help=f"output file (.json) or directory (default {DEFAULT_OUT_REL}); never overwritten")
    args = ap.parse_args(argv)

    if args.quick:
        if args.out is None:
            print("refusing: --quick needs --out outside prereg/ and run/", file=sys.stderr)
            return 2
        if inside(args.out, ROOT / "prereg") or inside(args.out, ROOT / "run"):
            print("refusing: --quick must not write into prereg/ or run/", file=sys.stderr)
            return 2
    out = resolve_out(args.out, args.quick)
    if out.exists():
        print(f"refusing: {out} already exists; the study never overwrites its output", file=sys.stderr)
        return 2

    t0 = time.perf_counter()

    def log(msg):
        print(f"[{time.perf_counter() - t0:7.1f} s] {msg}", file=sys.stderr, flush=True)

    try:
        doc = run_study(args.quick, log)
    except (StudyCheckError, WorldSetError) as exc:
        print(f"STOP: {exc}; nothing was written", file=sys.stderr)
        return 3
    write_json_new(out, doc)
    print(f"wrote {out}")
    if args.quick:
        print(f"runtime {round(time.perf_counter() - t0, 1)} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
