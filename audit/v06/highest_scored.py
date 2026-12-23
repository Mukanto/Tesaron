"""The highest-scored claims of arm L (PREREG_v0.6 section 3.3, V1): a descriptive analysis, defined before the run and computed after it, from a
published run package. It is not part of the run: nothing here is read by a verdict. Standard library only.

    py -B -m audit.v06.highest_scored RUN_DIR [--out FILE]

It reads `RUN_DIR/RESULTS.json` and `RUN_DIR/F3_INPUTS/` and writes one JSON document to stdout, or to the new file FILE. It first computes every
component AUC of arm L again (the labels from the truth map of F3_INPUTS, the scores and the groups from RESULTS.json): the fold values with their
counts, the world components and the means over the worlds. If one differs, or the files are not those of one package with a valid H1 verdict
(outcomes "supported" and "not_supported"), it refuses and reports no number.

The set: in one evaluation fold and one component with n claims, k = ceil(n/10) and the cut is the k-th largest score of the component; the set holds
every claim with a score at or above the cut, so all ties at the cut are in it. The values, exact fractions: the error rate of the set, the error rate
of the whole component, their difference (set minus component) and the share of the component's claims that the set holds. The summary: the mean over a
world's four folds, then U4's summary over the worlds (PREREG section 4), for OC, OR and D separately; the components are never averaged. No test,
interval, threshold or success criterion.

Exit status: 0 done; 1 refused; 2 usage (FILE exists, or cannot be written).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

__all__ = ["FORMAT", "LABEL", "Refused", "analyze", "component_auc", "highest_set", "main", "u4"]

FORMAT = "tesaron-v0.6-highest-scored-1"
LABEL = "descriptive, defined before the run, computed after it"
GROUPS = ("OC", "OR", "D")
N_FOLDS = 4
VERDICTS = ("supported", "not_supported")
VALUES = ("error_rate_set", "error_rate_component", "difference", "share")


class Refused(Exception):
    """The package cannot be analysed: a file is missing or not of the package, there is no valid verdict, or a published AUC is not reproduced."""


def _text(x: Fraction) -> str:
    return f"{x.numerator}/{x.denominator}"


def component_auc(rows) -> dict:
    """{"n_correct", "n_wrong", "wins", "ties", "auc"} of one component of one fold: `rows` is [(score, correct?)]; the AUC is exact, None if the
    component holds no correct or no wrong claim."""
    correct = [s for s, ok in rows if ok]
    wrong = [s for s, ok in rows if not ok]
    wins = sum(1 for c in correct for w in wrong if c > w)
    ties = sum(1 for c in correct for w in wrong if c == w)
    auc = Fraction(2 * wins + ties, 2 * len(correct) * len(wrong)) if correct and wrong else None
    return {"n_correct": len(correct), "n_wrong": len(wrong), "wins": wins, "ties": ties, "auc": auc}


def highest_set(rows) -> dict:
    """The set of one component of one fold (`rows`: [(score, correct?)], not empty) and its values (see the module docstring)."""
    n = len(rows)
    if not n:
        raise Refused("a component of a fold holds no claim")
    k = (n + 9) // 10  # ceil(n / 10)
    cut = sorted((s for s, _ in rows), reverse=True)[k - 1]
    chosen = [ok for s, ok in rows if s >= cut]
    n_wrong = sum(1 for _, ok in rows if not ok)
    set_wrong = sum(1 for ok in chosen if not ok)
    rate_set, rate_all = Fraction(set_wrong, len(chosen)), Fraction(n_wrong, n)
    return {"n_claims": n, "n_wrong": n_wrong, "n_set": len(chosen), "n_set_wrong": set_wrong, "error_rate_set": rate_set,
            "error_rate_component": rate_all, "difference": rate_set - rate_all, "share": Fraction(len(chosen), n)}


def _median(xs: list) -> Fraction:
    mid = len(xs) // 2
    return xs[mid] if len(xs) % 2 else (xs[mid - 1] + xs[mid]) / 2


def u4(values) -> dict:
    """U4 (PREREG section 4): n, mean, sample variance, SD, median and the inclusive Tukey hinges of exact values."""
    xs = sorted(Fraction(v) for v in values)
    n = len(xs)
    if not n:
        return {"n": 0, "mean": None, "variance": None, "sd": None, "median": None, "q1": None, "q3": None}
    mean = sum(xs, Fraction(0)) / n
    variance = sum(((x - mean) ** 2 for x in xs), Fraction(0)) / (n - 1) if n >= 2 else None
    half = (n + 1) // 2
    return {"n": n, "mean": _text(mean), "variance": None if variance is None else _text(variance),
            "sd": None if variance is None else repr(math.sqrt(float(variance))), "median": _text(_median(xs)),
            "q1": _text(_median(xs[:half])), "q3": _text(_median(xs[n - half:]))}


def _read(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise Refused(f"{path.name} cannot be read ({type(exc).__name__})") from exc


def _load(raw: bytes, name: str):
    try:
        return json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        raise Refused(f"{name} is not readable JSON") from exc


def _inputs(folder: Path, manifest_sha256: str) -> dict:
    """{file name: document} of F3_INPUTS: the manifest is the one RESULTS.json names, and every file has the hash it lists."""
    raw = _read(folder / "MANIFEST.json")
    if hashlib.sha256(raw).hexdigest() != manifest_sha256:
        raise Refused("F3_INPUTS/MANIFEST.json is not the one that RESULTS.json names")
    out = {}
    for name, sha in _load(raw, "F3_INPUTS/MANIFEST.json")["files"].items():
        data = _read(folder / name)
        if hashlib.sha256(data).hexdigest() != sha:
            raise Refused(f"F3_INPUTS/{name} differs from the manifest of the inputs")
        out[name] = _load(data, f"F3_INPUTS/{name}")
    return out


def _fold_rows(claims: dict, scores: dict, truth: dict) -> dict:
    """{group: [(score, correct?)]} of one fold: (POS, a) is correct iff the truth map says true of a, (NEG, a) iff it says false."""
    if set(claims) != set(scores):
        raise Refused("the claims and the scores of a fold are not the same set")
    rows = {g: [] for g in GROUPS}
    for text in sorted(claims):
        channel, atom = text.split(" ", 1)
        if channel not in ("POS", "NEG"):
            raise Refused("a claim is neither POS nor NEG")
        rows[claims[text]["group"]].append((float(scores[text]), truth[atom] is (channel == "POS")))
    return rows


def _reproduced(results: dict, files: dict) -> list:
    """Every component AUC of arm L computed again and compared with the published one; per selected world (attempt, four {group: rows})."""
    selected = results["selection"]["selected"]
    worlds = results["worlds"]
    if [w["attempt"] for w in worlds] != selected or not selected:
        raise Refused("the worlds of RESULTS.json are not the selected attempts")
    out, per_world = [], {g: [] for g in GROUPS}
    for world in worlds:
        a = world["attempt"]
        attempt = results["attempts"][a]
        truth = files[f"attempt_{a:02d}.json"]["truth"]
        if attempt["attempt"] != a or len(world["folds"]) != N_FOLDS or len(attempt["folds"]) != N_FOLDS:
            raise Refused(f"attempt {a} does not hold its four folds")
        folds, aucs = [], {g: [] for g in GROUPS}
        for f, (kept, fold) in enumerate(zip(world["folds"], attempt["folds"])):
            if kept["fold"] != f or fold["fold"] != f:
                raise Refused(f"the folds of attempt {a} are not in their order")
            rows = _fold_rows(fold["claims"], kept["scores_L"], truth)
            for g in GROUPS:
                mine = component_auc(rows[g])
                theirs = kept["auc_L"][g]
                auc = None if mine["auc"] is None else _text(mine["auc"])
                if (auc, mine["n_correct"], mine["n_wrong"], mine["wins"], mine["ties"]) != (
                        theirs["auc"], theirs["n_correct"], theirs["n_wrong"], theirs["wins"], theirs["ties"]):
                    raise Refused(f"the AUC of component {g}, attempt {a}, fold {f} is not reproduced")
                if mine["auc"] is None:
                    raise Refused(f"the AUC of component {g}, attempt {a}, fold {f} is undefined in a selected world")
                aucs[g].append(mine["auc"])
            folds.append(rows)
        for g in GROUPS:
            mean = sum(aucs[g], Fraction(0)) / N_FOLDS
            if _text(mean) != world["components_L"][g]:
                raise Refused(f"the world component AUC of {g}, attempt {a}, is not reproduced")
            per_world[g].append(mean)
        out.append((a, folds))
    for g in GROUPS:
        if u4(per_world[g])["mean"] != results["components"][g]["mean"]:
            raise Refused(f"the mean component AUC of {g} over the worlds is not reproduced")
    return out


def analyze(run_dir) -> dict:
    """The document of the analysis of the package in `run_dir` (see the module docstring); Refused otherwise."""
    run_dir = Path(run_dir)
    raw = _read(run_dir / "RESULTS.json")
    results = _load(raw, "RESULTS.json")
    try:
        if results["outcome"] not in VERDICTS:
            raise Refused(f"there is no H1 verdict (outcome {results['outcome']!r}): this analysis is not made")
        files = _inputs(run_dir / "F3_INPUTS", results["inputs_manifest_sha256"])
        reproduced = _reproduced(results, files)
        worlds, means = [], {g: {name: [] for name in VALUES} for g in GROUPS}
        for a, folds in reproduced:
            sets = [{g: highest_set(rows[g]) for g in GROUPS} for rows in folds]
            mean = {g: {name: sum((s[g][name] for s in sets), Fraction(0)) / N_FOLDS for name in VALUES} for g in GROUPS}
            for g in GROUPS:
                for name in VALUES:
                    means[g][name].append(mean[g][name])
            worlds.append({"attempt": a,
                           "folds": [{"fold": f, **{g: {k: _text(v) if isinstance(v, Fraction) else v for k, v in s[g].items()} for g in GROUPS}}
                                     for f, s in enumerate(sets)],
                           "mean": {g: {name: _text(mean[g][name]) for name in VALUES} for g in GROUPS}})
    except (KeyError, IndexError, TypeError, AttributeError, ValueError) as exc:
        raise Refused(f"the package does not have the form of a run package ({type(exc).__name__})") from exc
    return {"format": FORMAT, "label": LABEL, "outcome": results["outcome"], "results_sha256": hashlib.sha256(raw).hexdigest(),
            "n_component_fold_aucs_reproduced": len(worlds) * N_FOLDS * len(GROUPS), "worlds": worlds,
            "summaries": {g: {name: u4(means[g][name]) for name in VALUES} for g in GROUPS}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -B -m audit.v06.highest_scored", description=__doc__.split("\n\n")[0])
    ap.add_argument("run_dir", type=Path, help="the folder of a published run package (it holds RESULTS.json and F3_INPUTS/)")
    ap.add_argument("--out", type=Path, default=None, help="write the document to this new file (default: stdout)")
    args = ap.parse_args(argv)
    try:
        doc = analyze(args.run_dir)
    except Refused as exc:
        print(f"refusing: {exc}", file=sys.stderr)
        return 1
    data = (json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    if args.out is None:
        sys.stdout.write(data.decode("utf-8"))
        return 0
    try:
        with open(args.out, "xb") as fh:  # never overwritten
            fh.write(data)
    except OSError as exc:
        print(f"cannot write {args.out}: {type(exc).__name__}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
