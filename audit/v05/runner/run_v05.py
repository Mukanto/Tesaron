"""Development, test and reproduce runner for Tesaron v0.5 (PREREG_v0.5 sections 7, 8 and 9).

    py -m audit.v05.runner.run_v05 dev --out PATH [--n N]   # smoke test on development worlds; no correctness anywhere
    py -m audit.v05.runner.run_v05 test                     # real mode: writes run/v05/ (WORLDS, PER_WORLD, VERDICTS, F3_INPUTS, RUN_META)
                                                            #   and prints only the output paths and the SHA-256 of VERDICTS.json (R2-5)
    py -m audit.v05.runner.run_v05 report [--run-dir DIR]   # prints the report lines of DIR/VERDICTS.json (default run/v05); no recomputation
    py -m audit.v05.runner.run_v05 reproduce                # real mode, in a clone of the result commit: reruns the test step
                                                            #   into run/v05_repro/ and compares the SHA-256 of VERDICTS.json

Common per-world pipeline (SPEC_v0.5 S-12 to S-14, PREREG 3 and 6.1): build the world at m = 4, check validity (D5), take the
D_derive reports, estimate the support (from the class units only), re-encode, compute the statements of the learned system, of the
given system and of arm C's, O's and S's systems, build the same seeds at m = 1 (arm M1), and run the controls F1, F2, F4 and F5
(audit.v05.runner.controls). Any control disagreement raises `ControlDisagreement` and the run stops with nothing written.

`dev` (PREREG 8 step 3): development seeds (world 930000 + i, encoder 940000 + i), the first N valid worlds (default 10). It runs
the controls and computes band sizes and definedness of T-2, of every arm (S: the share of the 20 permutations that are defined; O,
M1 and the twin), and the counts of contested statements and of atoms lost to ties. It has no code path to the world's truth after
validity: the correctness functions are never called. It prints only definedness counts, control pass or fail and timing, and writes a
JSON with no correctness-derived field (a forbidden-key scan, as in audit.v05.density) to --out, which must lie outside prereg/ and
run/.

`test` (PREREG 8 step 9) refuses unless every chain check holds (audit.v05.runner.chain), then draws 50 valid worlds (at most 200
draws) from the salted seeds of audit.v03.seeds (roles world-test and enc-test), runs the controls on all of them first, and only
then computes correctness, T-2, NT2, the arms, the flat-profile benchmark, the pooled errors and the Spearman values. The test function
`run_test` has no default truth function: only `main`'s real path passes the world's truth, after the chain checks (R1-10). Everything
is held in memory and written at the end, into run/v05/. `test` prints no verdict and no report line: only the output paths and the SHA-256 of VERDICTS.json,
which the designer sends to the Independent session before any result is read (PREREG 8 step 9, R2-5); `report` prints the report
lines of a finished run afterwards. `reproduce` repeats the test step into run/v05_repro/ and compares VERDICTS.json byte for byte.

Exit codes: 0 done; 2 usage error; 3 a precondition failed; 5 a fidelity control disagreed; 6 not enough valid worlds;
7 reproduce: the rerun's VERDICTS.json differs from the committed one.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from fractions import Fraction
from pathlib import Path

from audit.exact import frac_str
from audit.hashing import encoding_hash
from audit.run_v02 import (
    ControlDisagreement, EXIT_CONTROL, EXIT_REFUSED, EXIT_REPRO, EXIT_USAGE, EXIT_WORLDS, Refused, _sha, _write_json,
    check_committed_clean, check_versions, env_info,
)
from audit.v03.seeds import DEV_CORE, seeder
from audit.v04.diagnosis import inside
from audit.v05.density import FORBIDDEN_KEY_PARTS, forbidden_keys
from audit.v05.runner import chain, report
from audit.v05.runner.controls import run_controls
from audit.v05.runner.f3_inputs import f3_input
from audit.v05.runner.pipeline import SYSTEMS, build_m1, build_work, size_document, world_result
from audit.v05.worlds import build_v05, check_valid_v05
from audit.worldset import MAX_DRAWS, WorldSetError
from tesaron.serialize import canonical_hash
from tesaron.worlds import WorldGenerationError

ROOT = Path(__file__).resolve().parent.parent.parent.parent
M = 4  # the multiplier chosen by the density study S5 (PREREG 7)
N_TEST = 50
N_DEV = 10
OUT_REL = "run/v05"
REPRO_REL = "run/v05_repro"
DEV_NAME = "DEV_V05.json"
OUTPUT_NAMES = ("WORLDS.json", "PER_WORLD.json", "VERDICTS.json", "RUN_META.json", "F3_INPUTS")
CONTROL_NAMES = ("F1", "F2", "F4", "F5")
DEV_ARMS = ("T2", "D", "L", "B2", "B5", "Z")

IMPLEMENTER_INTERPRETATIONS = [
    "locations (R1-11): all stage-2 code is in subpackages of audit/v05/, as PREREG draft 3 names them: audit/v05/runner/ (run_v05, "
    "chain, freeze, clone_verify, prefreeze_check, arms, twin, variants, report, pipeline, controls, f3_inputs), audit/v05/f3/ "
    "(INSTRUCTIONS_F3.md, OUTPUT_SCHEMA.json, compare.py), audit/v05/indep/ and audit/v05/gate/ (certify.py, common.py, t2_study.py); "
    "no top-level file of audit/v05/ is added or changed, because the density study's JSON records their hashes",
    "bands for B bands: u = (2 L + E) / (2 n) exactly, band = floor(B u); B = 3 is asserted equal to audit.v05.t2.bands_of",
    "arms D and L (and every population arm): the bands are computed within the sub-population (u uses the sub-population's own "
    "statements and n), each band must hold at least 20 statements of the sub-population; the correctness flags are those of the "
    "same statements (PREREG 3.1)",
    "arm L: the relation atoms are the atoms whose predicate does not start with 'c' (as kind_of in audit/v04/diagnosis.py)",
    "arm D: the derived statements are those with the derived flag of S-14",
    "the estimator receives only the class units of the encoding (R1-18): the learned system passes the units whose predicate starts "
    "with 'c'; arm C passes no unit at all (F = the report facts only, no class fact in F or in the supply counts); the C system is then "
    "re-encoded with that support and its statements still include the class statements and the class units' degrees; F1 and F2 run on "
    "the learned and the given system only, not on C (C has no verdict)",
    "arm R is the given system's T-2; arms D, L, B2, B5, Z are computed for the learned and the given system (learned: arms[...] "
    "of 'learned'; given: arms[...] of 'given'); arm U is the learned system's T-2 outcomes with UNDEFINED counted as FAILS, over "
    "all test worlds, by the same Wilson rule",
    "a table row's 'holds' flag is T-2's rule applied without a verdict: at least 16 defined worlds and a Wilson lower bound of at "
    "least 0.80 compared unrounded; 'R holds' of PREREG 4 is the R row's flag, and the meaning rows for R 'not demonstrated or "
    "insufficient worlds' are those where that flag is false",
    "NT2: the degree of every statement x becomes 1.0 - x (exact for x in [0.5, 1], so equal to the exact 1 - x and strictly "
    "decreasing), the flags stay; it is run for the learned system only",
    "PREREG 4 and 6.2 (draft 3): the twin sentence says the twin held on <n> of the <d> worlds where T-2 is defined (n = the worlds "
    "where T-2 is defined and NT2's outcome is HOLDS) and that T-2 and the twin both held on <m> of them; the qualifier 'the detector "
    "did not separate on <m> worlds' counts the worlds where both hold (nt2.n_both_hold) and is appended to the verdict sentence in "
    "parentheses, only for a HOLDS verdict with m > 0",
    "the pooled error per band is over all test worlds (undefined worlds included) and the three bands of the whole population, "
    "for the learned and the given system",
    "Spearman: ranks of the exact fractions d_s and of the given support's values (the true reliabilities as the context carries "
    "them), average ranks for ties, Pearson on the ranks computed exactly and converted once (cov / sqrt(vx vy) in doubles); None "
    "if either list is constant; the median of an even count is the mean of the two middle doubles; the sentence prints it with "
    "three decimals, 'n/a' if no world is defined",
    "the Wilson lower bound is printed with three decimals (format '.3f') in the sentences and in the table, and the decision uses "
    "the unrounded double, as in v0.3",
    "the first failing world is the world_seed of the T-2 FAILS world with the smallest draw index ('none' if there is none)",
    "an invalid draw is replaced by the next draw index, a draw whose world seed repeats one already used is rejected as "
    "duplicate_seed, and a generator failure is a rejected draw; more than 200 draws stop the run (WorldSetError)",
    "a control disagreement raises ControlDisagreement and stops the run with nothing written (no STOPPED.json): PREREG 6.1 says "
    "'with no verdict' and 8 step 9 says the run holds everything in memory",
    "F2 and F4 run on both the learned and the given system, F5 on both; F1 on the estimator of the learned system; F4's interface "
    "facts are compared at every level of the grid (0.95 ... 0.50), a superset of the 0.50 level of PREREG 6.1; F5 (R1-8) decodes at "
    "every grid alpha, at every distinct initial degree t >= 0.50 of the system and at math.nextafter(t, 2.0) of each such t (for "
    "t = 1.0 that is a threshold no fact reaches)",
    "the chain checks use the local remote-tracking ref origin/main and do no fetch (as v0.3's runner); `git fetch origin` is the "
    "operator's step before `test`",
    "the dev mode draws worlds with the development mapping of audit.v03.seeds (world 930000 + i, encoder 940000 + i, perm 960000 + "
    "20 d + k) and uses world validity from check_valid_v05; the spearman definedness it reports is whether the 8 learned d_s are not "
    "all equal",
    "VERDICTS.json holds the canonical hash of every world and of the given and the learned encoding so that a reproduction that "
    "drew different worlds cannot match; it holds no timing, platform or date",
    "F3_INPUTS carry the truth of every vocabulary atom, the given support and arm S's 20 permutations, and no run result",
    "arm S: K = 20 permutations per world, permutation k of the world with draw index d from seed('perm', 20 d + k) of the run's seeder "
    "(PCG64, permutation(8)); with the sources in sorted order source i gets the learned d_s of source perm[i]; the 20 outcomes are "
    "computed on every world, H_w = the number of HOLDS, U_w = the number of UNDEFINED (UNDEFINED counts as not holding), h_w = H_w / 20 "
    "(exact), and the aggregate is over the worlds where the learned T-2 is defined: the sum of h_w (exact, uncorrected), the sum of U_w, "
    "and P(X >= n_holds) of the Poisson-binomial with the corrected success probabilities (H_w + 1) / 21 (exact, then the correctly "
    "rounded double; R2-2); the sentence prints the sum with two decimals and the probability with three significant digits "
    "(format '.3g'), '< 0.001' for an exact value below 1/1000, as PREREG 3.4 and 4 say",
    "arms S and O build the relation units of the D_derive rows directly (audit.v05.runner.variants.relation_units: mu_pos / mu_neg "
    "= the largest degree among the POS / NEG reports of the atom, provenance the row ids, status OBSERVED), with the class units of "
    "the given encoding as they are (a re-encoding leaves them, the PCM fit and the row ids unchanged); "
    "tests/test_v05s2_variants.py shows that the builder equals the encoder's relation units for the learned support",
    "arm E (equal source degrees) is dropped before the freeze (PREREG 3.4: undefined by construction); arm O: report r "
    "of source s gets float((n_s - c_s + [r implicated]) / (n_s + 1)); a unit's mu is the largest per-report degree on that polarity",
    "arm M1: build_v05(world_seed, enc_seed, 1) on the test world's seeds; validity D5; no fidelity control is run on it; the learned "
    "and the given system's T-2 outcomes are computed with the truth function of the m = 1 world (`truth_of` applied to that world); an "
    "invalid world, or a generator failure, is UNDEFINED in both rows with its reason; the arm's rows are in VERDICTS.json under 'm1', "
    "not in the verdict table (F3 does not cover M1)",
    "flat-profile benchmark (PREREG 3.4): for the learned and the given system, over the worlds where that system's T-2 is defined, P_w "
    "is the exact probability that T-2 HOLDS when W wrong statements are placed at random with the band sizes fixed, W being the number "
    "of wrong statements of the world's population; sum P_w is exact (printed with two decimals), q95 comes from the exact "
    "Poisson-binomial distribution, n_holds is that system's observed number of HOLDS worlds, and the pooled statement error is the "
    "total of wrong statements over the total of statements of those defined worlds, as an exact fraction and with three decimals",
    "the flat-profile follow-up sentence (R2-1) is chosen by the verdict (HOLDS, or FAILS / insufficient worlds) and by n_holds > q95 of the "
    "learned system (integers); with q95 = d, the number of defined worlds, the note of PREREG 4 is appended to the chosen sentence in the "
    "same list entry (including the case of no defined world, q95 = d = 0); the sentence describes the learned system, the given system's "
    "benchmark is in the verdict table",
    "R2-5: `test` prints only the paths of its outputs and the SHA-256 of VERDICTS.json (no verdict, no report line, no count of worlds "
    "that hold); the stderr progress lines name seeds only; `report` reads RUN_DIR/VERDICTS.json (default run/v05) and prints "
    "`report.print_lines`; it needs no chain check and recomputes nothing",
    "R2-6: the guard of the end-to-end tests blocks `World.params` too (it holds the true reliabilities); the independent F4 therefore "
    "takes the number of classes from `len(context.eta)` (one entry per class) instead of `world.params.n_classes`",
    "counts (PREREG 3.1): per system (learned, given) and world, n_contested = atoms with both channels surviving and s+ != s-, "
    "n_lost_to_ties = atoms with s+ = s- > 0; truth-free, in the development output and in PER_WORLD.json ('contested'), and the totals "
    "in VERDICTS.json; PREREG 6.1 lists them as not covered by an independent implementation, so F3 does not recompute them",
    "the meaning table of PREREG 4 is keyed by (T-2 verdict, R holds); with 'insufficient worlds' for T-2 no meaning row is printed",
    "compare.py classes (PREREG 6.1): 'T-2' for every field that feeds T-2's verdict (the sources, the learned statements and t2, nt2); "
    "'interpretation' for R (the given system's statements and t2, the table's arms/R), the flat-profile benchmark and arm S (per "
    "world and in the table); 'none' for the other arms (D, L, B2, B5, Z, C, O), the pooled errors and the Spearman values; a missing "
    "or extra world file, an unreadable document or a missing verdict table affects both classes",
    "R1-10: run_test, evaluate_test and reproduce have no default truth function; main's real test and reproduce paths pass "
    "the truth function of the world, after the chain checks",
]


# ================================================================================================ json
def fr_json(obj):
    """Fractions as "p/q" strings, tuples as lists, recursively (everything else as is)."""
    if isinstance(obj, Fraction):
        return frac_str(obj)
    if isinstance(obj, dict):
        return {str(k): fr_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [fr_json(v) for v in obj]
    return obj


# ================================================================================================ valid worlds
@dataclasses.dataclass
class WorldRec:
    draw: int
    world_seed: int
    enc_seed: int
    world: object
    context: object
    encoding: object


def generate_valid_v05(n: int, sd, m: float = M, max_draws: int = MAX_DRAWS, build=build_v05, world_role="world-test",
                       enc_role="enc-test", log=None):
    """(valid records, rejected draws as dicts): the first n valid worlds of the seed sequence, an invalid draw replaced by the
    next index, at most `max_draws` draws (WorldSetError otherwise). Validity is `check_valid_v05` (|H| is dropped at once)."""
    records, rejected, used = [], [], set()
    draw = 0
    while len(records) < n:
        if draw >= max_draws:
            raise WorldSetError(f"only {len(records)} valid worlds of {n} within {max_draws} draws ({len(rejected)} rejected)")
        this = draw
        draw += 1
        ws, es = sd(world_role, this), sd(enc_role, this)
        if ws in used:
            rejected.append({"draw": this, "world_seed": ws, "reason": "duplicate_seed"})
            continue
        try:
            world, ctx, enc = build(ws, es, m)
        except WorldGenerationError:
            rejected.append({"draw": this, "world_seed": ws, "reason": "generator_failed"})
            continue
        ok, reason, _ = check_valid_v05(world, ctx, enc)
        if not ok:
            rejected.append({"draw": this, "world_seed": ws, "reason": reason})
            continue
        used.add(ws)
        records.append(WorldRec(this, ws, es, world, ctx, enc))
        if log:
            log(f"{len(records)} of {n} valid worlds ({draw} draws)")
    return records, rejected


def check_controls(work, seed: int) -> dict:
    """Run F1, F2, F4 and F5; raise ControlDisagreement if any disagrees. Returns {name: {"ok": True, "detail": ""}}."""
    res = run_controls(work, CONTROL_NAMES)
    bad = {k: v[1] for k, v in res.items() if not v[0]}
    if bad:
        raise ControlDisagreement(f"world {seed}: {bad}")
    return {k: {"ok": v[0], "detail": v[1]} for k, v in res.items()}


# ================================================================================================ development mode
def dev_document(n: int, log=None, build=build_v05) -> tuple:
    """(document, console lines) of the development smoke test. No correctness is computed anywhere on this path."""
    t0 = time.perf_counter()
    sd = seeder(DEV_CORE)
    records, rejected = generate_valid_v05(n, sd, M, build=build, log=log)
    worlds, secs = [], []
    for rec in records:
        t1 = time.perf_counter()
        m1 = build_m1(rec.world_seed, rec.enc_seed, build, check_valid_v05)  # arm M1: the same seeds at m = 1
        work = build_work(rec.world, rec.context, rec.encoding, draw=rec.draw, sd=sd, m1=m1)
        controls = check_controls(work, rec.world_seed)
        sizes = size_document(work)
        d_s = {v["d_s"] for v in work.record["sources"].values()}
        secs.append(time.perf_counter() - t1)
        worlds.append({"draw": rec.draw, "world_seed": rec.world_seed, "enc_seed": rec.enc_seed,
                       "controls": {k: v["ok"] for k, v in controls.items()}, "sizes": sizes,
                       "n_distinct_d_s": len(d_s), "d_s_not_all_equal": len(d_s) > 1, "seconds": round(secs[-1], 2)})
    defined = {}
    for system in ("learned", "given"):
        for arm in DEV_ARMS:
            defined[f"{system}_{arm}"] = sum(1 for w in worlds if w["sizes"][system]["arms"][arm]["defined"])
    defined["learned_c_T2"] = sum(1 for w in worlds if w["sizes"]["learned_c"]["T2"]["defined"])
    defined["twin_NT2"] = sum(1 for w in worlds if w["sizes"]["nt2"]["defined"])
    defined["arm_o_T2"] = sum(1 for w in worlds if w["sizes"]["arm_o"]["defined"])
    defined["arm_s_all_20_defined"] = sum(1 for w in worlds
                                          if w["sizes"]["arm_s"]["n_defined"] == w["sizes"]["arm_s"]["n_permutations"])
    defined["m1_valid"] = sum(1 for w in worlds if w["sizes"]["m1"]["valid"])
    for system in ("learned", "given"):
        defined[f"m1_{system}_T2"] = sum(1 for w in worlds if w["sizes"]["m1"]["valid"] and w["sizes"]["m1"][system]["defined"])
    defined["spearman_not_all_equal"] = sum(1 for w in worlds if w["d_s_not_all_equal"])
    passed = {name: sum(1 for w in worlds if w["controls"][name]) for name in CONTROL_NAMES}
    s_shares = [Fraction(w["sizes"]["arm_s"]["n_defined"], w["sizes"]["arm_s"]["n_permutations"]) for w in worlds]
    counts = {system: {key: sum(w["sizes"]["contested"][system][key] for w in worlds) for key in ("n_contested", "n_lost_to_ties")}
              for system in ("learned", "given")}
    doc = {
        "mode": "dev", "m": M, "n_valid": len(worlds), "n_rejected_draws": len(rejected), "rejected_draws": rejected,
        "seeds": "development mapping of audit.v03.seeds: world 930000 + i, encoder 940000 + i, perm 960000 + i",
        "definedness": {"n_worlds": len(worlds), "defined": defined, "arm_s_defined_share_per_world": s_shares,
                        "arm_s_defined_share_mean": sum(s_shares) / len(s_shares) if s_shares else None},
        "contested_totals": counts,
        "controls_passed": {"n_worlds": len(worlds), **passed},
        "worlds": worlds,
        "seconds_per_world": [w["seconds"] for w in worlds],
        "implementer_interpretations": IMPLEMENTER_INTERPRETATIONS,
        "environment": env_info(),
        "runtime_seconds": round(time.perf_counter() - t0, 1),
    }
    bad = forbidden_keys(doc)
    if bad:
        raise AssertionError(f"the development document has forbidden keys: {bad[:3]}")
    doc["forbidden_key_scan"] = {"parts": list(FORBIDDEN_KEY_PARTS), "found": []}
    lines = [f"dev: {len(worlds)} valid worlds at m = {M} ({len(rejected)} draws rejected)"]
    lines += [f"  defined {k}: {v} of {len(worlds)}" for k, v in defined.items()]
    lines += [f"  arm S: share of the 20 permutations defined, per world: {', '.join(format(float(x), '.2f') for x in s_shares)}"]
    lines += [f"  {system}: {c['n_contested']} contested statements, {c['n_lost_to_ties']} atoms lost to ties (all worlds)"
              for system, c in counts.items()]
    lines += [f"  control {k}: {v} of {len(worlds)} pass, {len(worlds) - v} fail" for k, v in passed.items()]
    lines += [f"  seconds per world: min {min(secs):.1f}, median {sorted(secs)[len(secs) // 2]:.1f}, max {max(secs):.1f}"
              if secs else "  no world"]
    return doc, lines


def run_dev(out: Path, n: int, log=None) -> list:
    """Write the development document to `out` (a .json file, or a folder that receives DEV_V05.json); outside prereg/ and run/."""
    if inside(out, ROOT / "prereg") or inside(out, ROOT / "run"):
        raise Refused("development output must not go into prereg/ or run/")
    path = out if out.suffix.lower() == ".json" else out / DEV_NAME
    if path.exists():
        raise Refused(f"{path} already exists; the development runner never overwrites")
    doc, lines = dev_document(n, log)
    _write_json(path, fr_json(doc), overwrite=False)
    return lines + [f"wrote {path}"]


# ================================================================================================ test mode
@dataclasses.dataclass
class TestBundle:
    __test__ = False  # not a pytest class
    records: list
    rejected: list
    works: list
    controls: list
    results: list
    seconds: list
    f3: list


def evaluate_test(records: list, rejected: list, *, truth_of, sd, build=build_v05, log=None) -> TestBundle:
    """Controls on all worlds first, then correctness (PREREG 8 step 9). `truth_of(world)` gives the truth function of a world; it has
    no default (R1-10). `sd` is the run's seeder (arm S's permutations) and `build` the world builder (arm M1)."""
    works, controls, secs = [], [], []
    for rec in records:
        t0 = time.perf_counter()
        m1 = build_m1(rec.world_seed, rec.enc_seed, build, check_valid_v05)  # arm M1 (validity only, no correctness)
        work = build_work(rec.world, rec.context, rec.encoding, draw=rec.draw, sd=sd, m1=m1)
        controls.append(check_controls(work, rec.world_seed))  # a disagreement raises here, before any correctness
        works.append(work)
        secs.append(time.perf_counter() - t0)
        if log:
            log(f"controls pass on world {rec.world_seed} ({len(works)} of {len(records)})")
    results, f3 = [], []
    for rec, work in zip(records, works):
        t0 = time.perf_counter()
        truth_fn = truth_of(rec.world)
        res = world_result(work, truth_fn, truth_of(work.m1.world) if work.m1.valid else None)
        res["world_seed"], res["draw"] = rec.world_seed, rec.draw
        results.append(res)
        f3.append(f3_input(work, {"world_seed": rec.world_seed, "enc_seed": rec.enc_seed, "draw": rec.draw}, truth_fn))
        secs[len(results) - 1] += time.perf_counter() - t0
    return TestBundle(records, rejected, works, controls, results, secs, f3)


def documents(core: str, bundle: TestBundle) -> list:
    """[(relative path, document)] of the outputs of the test step."""
    recs, works = bundle.records, bundle.works
    verdicts = report.build_verdicts(bundle.results)
    world_hashes = {str(r.world_seed): {"world": canonical_hash(r.world),
                                        "encoding_given": encoding_hash(w.systems["given"].encoding),
                                        "encoding_learned": encoding_hash(w.systems["learned"].encoding)}
                    for r, w in zip(recs, works)}
    verdict_doc = {"core_sha256": core, **verdicts, "n_rejected_draws": len(bundle.rejected), "world_hashes": world_hashes}
    worlds_doc = {"core_sha256": core, "m": M,
                  "worlds": [{"draw": r.draw, "world_seed": r.world_seed, "enc_seed": r.enc_seed, **world_hashes[str(r.world_seed)]}
                             for r in recs],
                  "rejected_draws": bundle.rejected}
    per_world = {"core_sha256": core, "worlds": {}}
    for r, res, ctl in zip(recs, bundle.results, bundle.controls):
        per_world["worlds"][str(r.world_seed)] = {**res, "controls": ctl}
    meta = {"core_sha256": core, "environment": env_info(), "m": M, "n_test": len(recs),
            "seconds_per_world": [round(s, 2) for s in bundle.seconds], "seconds_total": round(sum(bundle.seconds), 1),
            "implementer_interpretations": IMPLEMENTER_INTERPRETATIONS}
    docs = [("WORLDS.json", worlds_doc), ("PER_WORLD.json", per_world), ("VERDICTS.json", verdict_doc), ("RUN_META.json", meta)]
    docs += [(f"F3_INPUTS/{r.world_seed}.json", doc) for r, doc in zip(recs, bundle.f3)]
    return docs


def run_test(core: str, salt: str | None, out: Path, n_test: int = N_TEST, sd=None, *, truth_of,
             build=build_v05, max_draws: int = MAX_DRAWS, log=None) -> dict:
    """The test step. Nothing is written until the verdicts are built; a control disagreement or a short world set raises
    before anything is written. `sd` is the seed function (default: the salted seeder of the core and salt). `truth_of` is required:
    the function that gives the truth function of a world; no default exists, so that no path reaches the truth by omission (R1-10)."""
    existing = [name for name in OUTPUT_NAMES if (out / name).exists()]
    if existing:
        raise Refused(f"{out} already holds {', '.join(existing)}; a real run never overwrites its outputs")
    sd = sd or seeder(core, salt)
    records, rejected = generate_valid_v05(n_test, sd, M, max_draws, build, log=log)
    bundle = evaluate_test(records, rejected, truth_of=truth_of, sd=sd, build=build, log=log)
    docs = documents(core, bundle)
    for rel, doc in docs:  # only now does anything reach the disk
        _write_json(out / rel, fr_json(doc), overwrite=False)
    verdicts = next(d for rel, d in docs if rel == "VERDICTS.json")
    return {"verdicts": verdicts, "seconds": bundle.seconds, "n_worlds": len(records)}


def output_lines(out: Path) -> list:
    """What `test` prints (R2-5): the paths of the outputs and the SHA-256 of VERDICTS.json, and nothing derived from a result."""
    lines = [f"wrote {out / name}" for name in OUTPUT_NAMES]
    return lines + [f"{out / 'VERDICTS.json'}  sha256 {_sha(out / 'VERDICTS.json')}"]


def report_lines(run_dir: Path) -> list:
    """What `report` prints: the report lines (`audit.v05.runner.report.print_lines`) of RUN_DIR/VERDICTS.json."""
    path = run_dir / "VERDICTS.json"
    if not path.is_file():
        raise Refused(f"{path} does not exist; run `test` first")
    return report.print_lines(json.loads(path.read_text(encoding="utf-8")))


def reproduce(root: Path, core: str, salt: str, *, truth_of, test_fn=None) -> dict:
    """PREREG 8 step 10: rerun the test step into run/v05_repro/ and compare the SHA-256 of the two VERDICTS.json files.
    `truth_of` is passed on to `run_test`; it has no default (R1-10)."""
    run_dir, out = root / OUT_REL, root / REPRO_REL
    if out.exists():
        raise Refused(f"{out} already exists; reproduce never overwrites")
    check_committed_clean(root, f"{OUT_REL}/VERDICTS.json")
    if test_fn is not None:
        test_fn(core, salt, out)
    else:
        run_test(core, salt, out, truth_of=truth_of)
    repro, original = _sha(out / "VERDICTS.json"), _sha(run_dir / "VERDICTS.json")
    return {"equal": repro == original, "repro_sha256": repro, "run_sha256": original}


# ================================================================================================ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -m audit.v05.runner.run_v05", description=__doc__.split("\n\n")[0])
    ap.add_argument("mode", choices=("dev", "test", "reproduce", "report"))
    ap.add_argument("--out", type=Path, help="dev only: the output file (.json) or folder, outside prereg/ and run/")
    ap.add_argument("--n", type=int, default=N_DEV, help="dev only: the number of valid worlds (default 10)")
    ap.add_argument("--run-dir", type=Path, default=None, help="report only: the run folder (default run/v05)")
    args = ap.parse_args(argv)
    if args.run_dir is not None and args.mode != "report":
        print("--run-dir is for report only", file=sys.stderr)
        return EXIT_USAGE
    if args.mode != "dev" and (args.out is not None or args.n != N_DEV):
        print("--out and --n are for dev only", file=sys.stderr)
        return EXIT_USAGE
    if args.mode == "dev" and (args.out is None or args.n < 1):
        print("dev needs --out PATH and --n >= 1", file=sys.stderr)
        return EXIT_USAGE
    t0 = time.perf_counter()

    def log(msg):
        print(f"[{time.perf_counter() - t0:7.1f} s] {msg}", file=sys.stderr, flush=True)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        if args.mode == "report":
            for line in report_lines(args.run_dir or ROOT / OUT_REL):
                print(line)
            return 0
        check_versions()
        if args.mode == "dev":
            for line in run_dev(args.out, args.n, log):
                print(line)
            return 0
        core, salt = chain.real_preconditions(Path(__file__).resolve(), ROOT)
        real_truth_of = lambda world: world.truth  # noqa: E731  the only place the world's truth enters a test path (R1-10)
        if args.mode == "reproduce":
            info = reproduce(ROOT, core, salt, truth_of=real_truth_of)
            print(f"{OUT_REL}/VERDICTS.json    sha256 {info['run_sha256']}")
            print(f"{REPRO_REL}/VERDICTS.json sha256 {info['repro_sha256']}")
            print("REPRODUCED: byte-identical" if info["equal"] else "NOT REPRODUCED: the files differ")
            return 0 if info["equal"] else EXIT_REPRO
        info = run_test(core, salt, ROOT / OUT_REL, truth_of=real_truth_of, log=log)
        for line in output_lines(ROOT / OUT_REL):  # only the paths and the SHA-256: no verdict, no report line (R2-5)
            print(line)
        chain.verify_freeze(chain.ROOT / chain.MANIFEST_REL, Path(__file__).resolve())  # the freeze must still hold
    except Refused as exc:
        print(f"refusing: {exc}", file=sys.stderr)
        return EXIT_REFUSED
    except ControlDisagreement as exc:
        print(f"STOP: a fidelity control disagrees ({exc}); no verdict is given, nothing was written", file=sys.stderr)
        return EXIT_CONTROL
    except WorldSetError as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return EXIT_WORLDS
    return 0


if __name__ == "__main__":
    sys.exit(main())
