"""Compare the v0.5 test run on Windows (run/v05/) with a rerun of its test step on Linux, and write COMPARE.json.

Post hoc (2026-11-30): this comparison was made after the v0.5 report and changes no verdict.

The Linux rerun is the manual CI job "Reproduce v0.5 on Linux" (.github/workflows/tests.yml): Ubuntu 24.04, Python 3.14.2,
NumPy 2.4.1, the result commit 2e3fa40, `python -m audit.v05.runner.run_v05 reproduce`. The job uploads its run/v05_repro/
folder as the artifact v05-repro-linux; download it and pass its folder:

    python run/v05_linux/compare.py PATH_TO_ARTIFACT_FOLDER

Standard library only.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WINDOWS = HERE.parent / "v05"
FILES = ("VERDICTS.json", "WORLDS.json", "PER_WORLD.json", "RUN_META.json")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(folder: Path, name: str):
    return json.loads((folder / name).read_text(encoding="utf-8"))


def differences(a, b, path, out):
    """Every leaf where a and b differ, as (path, a, b); a missing key or a list of another length is structural."""
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(set(a) | set(b), key=str):
            if key not in a or key not in b:
                out.append((f"{path}/{key}", "<missing>" if key not in a else a[key], "<missing>" if key not in b else b[key]))
            else:
                differences(a[key], b[key], f"{path}/{key}", out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append((f"{path}#len", len(a), len(b)))
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                differences(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append((path, a, b))
    return out


def as_float(value):
    if isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def main(linux: Path) -> dict:
    win_meta, lin_meta = load(WINDOWS, "RUN_META.json"), load(linux, "RUN_META.json")

    verdicts = differences(load(WINDOWS, "VERDICTS.json"), load(linux, "VERDICTS.json"), "", [])

    ww, wl = load(WINDOWS, "WORLDS.json")["worlds"], load(linux, "WORLDS.json")["worlds"]
    worlds = {
        "same_world_seeds_in_order": [w["world_seed"] for w in ww] == [w["world_seed"] for w in wl],
        "n_worlds": len(ww),
    }
    for key in ("world", "encoding_given", "encoding_learned"):
        worlds[f"seeds_whose_{key}_hash_differs"] = [x["world_seed"] for x, y in zip(ww, wl) if x[key] != y[key]]

    pw, pl = load(WINDOWS, "PER_WORLD.json")["worlds"], load(linux, "PER_WORLD.json")["worlds"]
    leaves = []
    for seed in sorted(pw):
        differences(pw[seed], pl.get(seed, "<missing>"), seed, leaves)
    numeric, other, max_rel, max_ulp = 0, [], 0.0, 0
    for leaf in leaves:
        path, a, b = leaf[0], leaf[1], leaf[2]
        fa, fb = as_float(a), as_float(b)
        if path.endswith("#len") or fa is None or fb is None:
            other.append(path)
            continue
        numeric += 1
        max_rel = max(max_rel, abs(fa - fb) / max(abs(fa), abs(fb)))
        max_ulp = max(max_ulp, round(abs(fa - fb) / math.ulp(fa)))
    per_world = {
        "n_differing_values": len(leaves),
        "n_numeric": numeric,
        "field_names_that_differ": sorted({p.rsplit("/", 1)[-1] for p, *_ in leaves}),
        "max_relative_difference": float(f"{max_rel:.3g}"),
        "max_units_in_last_place": max_ulp,
        "non_numeric_or_structural_differences": other,
        "n_worlds_with_a_difference": sum(1 for s in pw if pw[s] != pl.get(s)),
        "worlds_whose_t2_outcome_differs": [s for s in sorted(pw) if pw[s]["learned"].get("t2") != pl[s]["learned"].get("t2")
                                            or pw[s]["given"].get("t2") != pl[s]["given"].get("t2")],
    }

    f3w = {p.name: sha256(p) for p in sorted((WINDOWS / "F3_INPUTS").glob("*.json"))}
    f3l = {p.name: sha256(p) for p in sorted((linux / "F3_INPUTS").glob("*.json"))}
    f3_leaves = []
    for name in sorted(f3w):
        if (linux / "F3_INPUTS" / name).is_file():
            differences(load(WINDOWS / "F3_INPUTS", name), load(linux / "F3_INPUTS", name), name, f3_leaves)
    f3_other = [p for p, a, b in f3_leaves if p.endswith("#len") or as_float(a) is None or as_float(b) is None]
    f3_ulp = max((round(abs(as_float(a) - as_float(b)) / math.ulp(as_float(a))) for p, a, b in f3_leaves
                  if p not in f3_other and as_float(a)), default=0)

    return {
        "what": "the v0.5 test step on Windows (run/v05/) against a rerun on Linux; post hoc, changes no verdict",
        "windows": {"folder": "run/v05/", "environment": win_meta["environment"],
                    "sha256": {f: sha256(WINDOWS / f) for f in FILES}},
        "linux": {"source": "CI run 46415762498, job 'Reproduce v0.5 on Linux', artifact v05-repro-linux",
                  "checked_out_commit": "2e3fa40e15b31b423c910c10dd2c15a8adf412d0",
                  "environment": lin_meta["environment"], "sha256": {f: sha256(linux / f) for f in FILES}},
        "verdicts_json": {"n_differing_values": len(verdicts),
                          "differing_paths": [p for p, *_ in verdicts]},
        "worlds_json": worlds,
        "per_world_json": per_world,
        "f3_inputs": {"n_files": len(f3w), "same_file_names": sorted(f3w) == sorted(f3l),
                      "n_files_that_differ": sum(1 for k in f3w if f3w[k] != f3l.get(k)),
                      "n_differing_values": len(f3_leaves),
                      "field_names_that_differ": sorted({re.sub(r"\[\d+\]", "[]", p.split("/", 1)[-1]) for p, *_ in f3_leaves}),
                      "max_units_in_last_place": f3_ulp,
                      "non_numeric_or_structural_differences": f3_other},
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python run/v05_linux/compare.py PATH_TO_ARTIFACT_FOLDER")
    result = main(Path(sys.argv[1]))
    (HERE / "COMPARE.json").write_bytes((json.dumps(result, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    print(json.dumps({k: result[k] for k in ("verdicts_json", "worlds_json")}, indent=1))
    print(json.dumps({k: v for k, v in result["per_world_json"].items() if k != "non_numeric_or_structural_differences"}))
