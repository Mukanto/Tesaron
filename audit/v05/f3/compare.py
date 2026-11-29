"""F3 comparison of Tesaron v0.5: the run's own numbers against the F3 agent's results (PREREG_v0.5 sections 6.1 and 8), frozen
with audit/.

    py -m audit.v05.f3.compare RUN_DIR AGENT_DIR [-o F3_COMPARE.json]

RUN_DIR is the run folder (run/v05): its PER_WORLD.json ("worlds": one document per test world, keyed by world seed) and
VERDICTS.json ("verdict_table"). AGENT_DIR holds what the fresh F3 agent wrote: <world_seed>.json for every test world and
verdict_table.json (the schema is audit/v05/f3/OUTPUT_SCHEMA.json). The comparison is fixed here, before the run, so that what
counts as a disagreement is not chosen after the numbers are seen:

  - every field of the schema, at every depth, is compared exactly: the same keys, the same list lengths, the same JSON types and
    the same values (a fraction is a "p/q" string, a float is the repr string of the double, a count is an integer);
  - the one exception is a Spearman value (a world's "spearman" and the verdict table's "spearman.median"): both numbers, or both
    null, and an absolute difference of at most 1e-9;
  - a world file missing on either side, a missing or an extra field, a different type: a disagreement.
  Fields of the run's per-world document that the schema does not list (the controls, the pooled counts, the draw index) are not
  compared.

Every disagreement carries "affected_tests", the classes of this fixed field map (PREREG section 6.1), "affects_verdict" =
("T-2" in affected_tests) and "affects_interpretation" = ("interpretation" in affected_tests):
  class "T-2" (every field that feeds T-2's verdict):
  - world_seed, sources (n_s, c_s, d_s), learned.statements and learned.t2                                 -> T-2
  - nt2 (it feeds the qualifier of a HOLDS verdict, PREREG 4) and the table's t2 and nt2 blocks            -> T-2
  class "interpretation" (the fields that select a printed sentence or a meaning row):
  - given.statements and given.t2 (the reference arm R), the table's arms/R                                -> interpretation
  - arm_s (arm S) and the table's s block                                                                  -> interpretation
  - flat_profile (the flat-profile benchmark) and the table's flat block                                   -> interpretation
  class "none":
  - learned.arms, given.arms, sources_c and learned_c (arm C), arm_o (arm O), spearman, the table's other
    arms (D, L, B2, B5, Z, C, U, O), pooled and spearman blocks                                            -> none
  - an extra field the schema does not know                                                                -> none
  - a missing or an extra world file, an unreadable document, a missing verdict table                      -> both classes
F3_COMPARE.json says what was compared, lists every disagreement, and counts them per class. Exit code 0 iff there is no
disagreement at all, 1 if there is one, 2 on a usage or I/O error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

T2, INTERPRETATION = "T-2", "interpretation"
TESTS = (T2, INTERPRETATION)  # the classes a disagreement can fall in; "none" is the empty tuple
NON_WORLD_FILES = ("verdict_table",)
WORLD_FIELDS = ("world_seed", "sources", "sources_c", "learned", "given", "learned_c", "nt2", "spearman", "arm_s", "arm_o", "flat_profile")
TABLE_FIELDS = ("t2", "arms", "nt2", "pooled", "flat", "s", "spearman")
TOLERANCE = 1e-9
#: world document: first path segment (and, under learned and given, the second) -> the classes the field belongs to
WORLD_MAP = {"world_seed": (T2,), "sources": (T2,), "nt2": (T2,), "sources_c": (), "learned_c": (), "spearman": (), "arm_o": (),
             "arm_s": (INTERPRETATION,), "flat_profile": (INTERPRETATION,)}
LEARNED_MAP = {"statements": (T2,), "t2": (T2,), "arms": ()}
GIVEN_MAP = {"statements": (INTERPRETATION,), "t2": (INTERPRETATION,), "arms": ()}  # t2 is the reference arm R
TABLE_MAP = {"t2": (T2,), "nt2": (T2,), "arms": (), "pooled": (), "spearman": (), "flat": (INTERPRETATION,), "s": (INTERPRETATION,)}
TABLE_ARMS_MAP = {"R": (INTERPRETATION,)}  # every other row of the table's arms is "none"


def _union(mapping: dict) -> tuple:
    return tuple(t for t in TESTS if any(t in v for v in mapping.values()))


def tests_for_world_path(parts: tuple) -> tuple:
    """The classes a disagreement at `parts` (the path segments inside one world document) belongs to."""
    if not parts:
        return TESTS
    for head, mapping in (("learned", LEARNED_MAP), ("given", GIVEN_MAP)):
        if parts[0] == head:
            return mapping.get(parts[1], ()) if len(parts) > 1 else _union(mapping)
    return WORLD_MAP.get(parts[0], ())


def tests_for_table_path(parts: tuple) -> tuple:
    if not parts:
        return TESTS
    if parts[0] == "arms":
        return TABLE_ARMS_MAP.get(parts[1], ()) if len(parts) > 1 else _union(TABLE_ARMS_MAP)
    return TABLE_MAP.get(parts[0], ())


def _dis(world, field, run, agent, affected) -> dict:
    affected = sorted(set(affected))
    return {"world_seed": world, "field": field, "run": run, "agent": agent, "affected_tests": affected,
            "affects_verdict": T2 in affected, "affects_interpretation": INTERPRETATION in affected}


def _is_number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _differs(a, b) -> bool:
    return a != b or type(a) is not type(b)


def is_spearman_path(scope: str, parts: tuple) -> bool:
    return (scope == "world" and parts == ("spearman",)) or (scope == "table" and parts == ("spearman", "median"))


def _walk(run, agent, parts: tuple, scope: str, world, out: list) -> None:
    """Append the disagreements between two parsed JSON values at `parts`."""
    tests_fn = tests_for_world_path if scope == "world" else tests_for_table_path
    here = "/".join(parts) or "<document>"
    if is_spearman_path(scope, parts):
        same = (run is None and agent is None) or (_is_number(run) and _is_number(agent) and abs(run - agent) <= TOLERANCE)
        if not same:
            out.append(_dis(world, here, run, agent, tests_fn(parts)))
        return
    if isinstance(run, dict) and isinstance(agent, dict):
        for key in sorted(set(run) | set(agent), key=str):
            sub = parts + (str(key),)
            if key not in agent or key not in run:
                out.append(_dis(world, "/".join(sub), run.get(key, "<missing>"), agent.get(key, "<missing>"), tests_fn(sub)))
            else:
                _walk(run[key], agent[key], sub, scope, world, out)
    elif isinstance(run, list) and isinstance(agent, list):
        if len(run) != len(agent):
            out.append(_dis(world, f"{here} (length)", len(run), len(agent), tests_fn(parts)))
            return
        for i, (a, b) in enumerate(zip(run, agent)):
            _walk(a, b, parts + (str(i),), scope, world, out)
    elif _differs(run, agent):
        out.append(_dis(world, here, run, agent, tests_fn(parts)))


def compare_world(seed, run: dict, agent) -> list:
    """Disagreements between the run's document of a test world and the agent's."""
    if not isinstance(agent, dict):
        return [_dis(seed, "world document", "object", type(agent).__name__, TESTS)]
    found = []
    for key in sorted(set(agent) - set(WORLD_FIELDS)):
        found.append(_dis(seed, f"extra field {key}", "<absent>", "<present>", ()))
    for key in WORLD_FIELDS:
        a, b = run.get(key, "<missing>"), agent.get(key, "<missing>")
        if key not in agent or key not in run:
            found.append(_dis(seed, key, a, b, tests_for_world_path((key,))))
        else:
            _walk(a, b, (key,), "world", seed, found)
    return found


def compare_table(run_table: dict, agent_table) -> list:
    """Disagreements between the run's verdict table and the agent's verdict_table.json."""
    if not isinstance(agent_table, dict):
        return [_dis(None, "verdict_table", "object", type(agent_table).__name__, TESTS)]
    found = []
    for key in sorted(set(agent_table) - set(TABLE_FIELDS)):
        found.append(_dis(None, f"verdict_table extra field {key}", "<absent>", "<present>", ()))
    for key in TABLE_FIELDS:
        a, b = run_table.get(key, "<missing>"), agent_table.get(key, "<missing>")
        if key not in agent_table or key not in run_table:
            found.append(_dis(None, f"verdict_table/{key}", a, b, tests_for_table_path((key,))))
        else:
            _walk(a, b, (key,), "table", None, found)
    return found


def _load(path: Path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def compare_dirs(run_dir: Path, agent_dir: Path) -> dict:
    """The whole comparison as the F3_COMPARE.json document."""
    run_worlds = _load(run_dir / "PER_WORLD.json")["worlds"]
    run_table = _load(run_dir / "VERDICTS.json")["verdict_table"]
    agent_files = {p.stem: p for p in sorted(agent_dir.glob("*.json")) if p.stem not in NON_WORLD_FILES}
    disagreements = []
    for seed in sorted(set(run_worlds) | set(agent_files), key=str):
        if seed not in agent_files or seed not in run_worlds:
            disagreements.append(_dis(seed, "world file", "present" if seed in run_worlds else "<missing>",
                                      "present" if seed in agent_files else "<missing>", TESTS))
            continue
        try:
            agent = _load(agent_files[seed])
        except (OSError, ValueError):
            disagreements.append(_dis(seed, "world document", "readable JSON", "unreadable", TESTS))
            continue
        disagreements += compare_world(seed, run_worlds[seed], agent)
    table_path = agent_dir / "verdict_table.json"
    if not table_path.is_file():
        disagreements.append(_dis(None, "verdict_table.json", "present", "<missing>", TESTS))
    else:
        try:
            disagreements += compare_table(run_table, _load(table_path))
        except (OSError, ValueError):
            disagreements.append(_dis(None, "verdict_table.json", "readable JSON", "unreadable", TESTS))
    by_test = {t: sum(t in d["affected_tests"] for d in disagreements) for t in TESTS}
    return {
        "what": "F3: the run's numbers against the F3 agent's results (audit/v05/f3/compare.py, frozen before the run)",
        "n_worlds_run": len(run_worlds),
        "n_worlds_agent": len(agent_files),
        "n_disagreements": len(disagreements),
        "n_affecting_verdict": sum(d["affects_verdict"] for d in disagreements),
        "n_affecting_interpretation": sum(d["affects_interpretation"] for d in disagreements),
        "affected_tests": sorted(t for t, n in by_test.items() if n),
        "n_disagreements_by_affected_test": by_test,
        "all_equal": not disagreements,
        "disagreements": disagreements,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -m audit.v05.f3.compare", description=__doc__.split("\n\n")[0])
    ap.add_argument("run_dir")
    ap.add_argument("agent_dir")
    ap.add_argument("-o", "--output", default=None, help="default: RUN_DIR/F3_COMPARE.json")
    args = ap.parse_args(argv)
    run_dir, agent_dir = Path(args.run_dir), Path(args.agent_dir)
    for folder in (run_dir, agent_dir):
        if not folder.is_dir():
            print(f"cannot compare: {folder} is not a folder", file=sys.stderr)
            return 2
    try:
        doc = compare_dirs(run_dir, agent_dir)
        out = Path(args.output) if args.output else run_dir / "F3_COMPARE.json"
        with open(out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(doc, fh, indent=1, sort_keys=True)
            fh.write("\n")
    except (OSError, ValueError, KeyError) as exc:
        print(f"cannot compare: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(f"F3: {doc['n_disagreements']} disagreements ({doc['n_affecting_verdict']} affect the verdict, "
          f"{doc['n_affecting_interpretation']} an interpretation; classes: {', '.join(doc['affected_tests']) or 'none'}); wrote {out}")
    return 0 if doc["all_equal"] else 1


if __name__ == "__main__":
    sys.exit(main())
