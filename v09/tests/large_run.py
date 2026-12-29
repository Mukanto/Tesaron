"""The large tests of the generator, computed in parts and judged once.

    python -B tests/large_run.py --item I --part i:n --out DIR      (items 1-4 and 6-11, i from 0 to n-1)
    python -B tests/large_run.py merge --out DIR

A part writes its intermediate counts as JSON, without a judgement. `merge` requires every unit of every item exactly
once, judges and writes BUYUK_SINAMALAR.json. Item 5 (the counts) is collected from the worlds of the statistical runs
of items 4, 6, 9 and 10. The sizes are `large_common.LARGE`; the unittest files call the same functions with
`large_common.SMALL`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import large_common as lc  # noqa: E402
import large_broken  # noqa: E402
import large_items as items  # noqa: E402
import large_items_b as items_b  # noqa: E402
import large_judge as judge  # noqa: E402

RESULT_NAME = "BUYUK_SINAMALAR.json"


def units11(config) -> list:
    return lc.singles("variant", len(large_broken.VARIANTS))


def run11(unit, config, tally) -> None:
    tally.row("variants", large_broken.run_variant(unit[1] + 1))


ITEMS = {1: (items.units1, items.run1), 2: (items.units2, items.run2), 3: (items.units3, items.run3),
         4: (items.units4, items.run4), 6: (items_b.units6, items_b.run6), 7: (items_b.units7, items_b.run7),
         8: (items_b.units8, items_b.run8), 9: (items_b.units9, items_b.run9),
         10: (items_b.units10, items_b.run10), 11: (units11, run11)}


def compute(item: int, index: int, parts: int, config) -> dict:
    """Part `index` of `parts`: every parts-th unit of the item. No judgement."""
    if not 0 <= index < parts:
        raise ValueError("a part is i:n with 0 <= i < n")
    start = time.perf_counter()
    units_of, run = ITEMS[item]
    tally = lc.Tally()
    chosen = units_of(config)[index::parts]
    for unit in chosen:
        run(unit, config, tally)
    out = {"item": item, "part": index, "of": parts, "units": [list(u) for u in chosen], "tally": tally.to_json()}
    if item == 9:
        out["digests"] = items_b.digests(config)
    out["seconds"] = round(time.perf_counter() - start, 1)
    return out


def merge_item(item: int, parts: list, config) -> "lc.Tally":
    """The sum of the parts of one item; every unit exactly once."""
    units_of, _ = ITEMS[item]
    wanted = sorted(json.dumps(list(u)) for u in units_of(config))
    done = sorted(json.dumps(u) for part in parts for u in part["units"])
    of = {part["of"] for part in parts}
    if len(of) != 1 or sorted(part["part"] for part in parts) != list(range(of.pop())) or done != wanted:
        raise ValueError(f"item {item}: the parts do not cover every unit exactly once")
    tally = lc.Tally()
    for part in sorted(parts, key=lambda p: p["part"]):
        tally.merge(lc.Tally.from_json(part["tally"]))
    return tally


def merge(found: dict, config) -> dict:
    """{item: [parts]} -> the report with every statistic, its p value, its limit and the result."""
    missing = sorted(set(ITEMS) - set(found))
    if missing:
        raise ValueError(f"no parts of the items {missing}")
    tallies = {item: merge_item(item, found[item], config) for item in ITEMS}
    entries = []
    for item, function in ((1, judge.judge1), (2, judge.judge2), (3, judge.judge3), (4, judge.judge4)):
        entries += function(tallies[item], config)
    entries += judge.judge5([tallies[i] for i in (4, 6, 9, 10)], config)
    for item, function in ((6, judge.judge6), (7, judge.judge7), (8, judge.judge8)):
        entries += function(tallies[item], config)
    entries += judge.judge9(tallies[9], config, [part["digests"] for part in found[9]])
    entries += judge.judge10(tallies[10], config)
    entries += judge.judge11(tallies[11], config, len(large_broken.VARIANTS))
    return {"task": "v0.9 generator, large tests", "namespace": lc.NAMESPACE, "prefix": "v09-large/<item>/",
            "sizes": asdict(config), "python": sys.version.split()[0], "files": file_hashes(),
            "cpu_seconds_by_item": {str(i): round(sum(p["seconds"] for p in found[i]), 1) for i in ITEMS},
            "result": judge.verdict(all(e["result"] == "PASS" for e in entries)), "entries": entries}


def file_hashes() -> dict:
    here = Path(__file__).resolve().parent
    files = sorted((here.parent / "worlds").glob("*.py")) + sorted(here.glob("large_*.py"))
    files += sorted(here.glob("test_large_*.py"))
    return {f"{f.parent.name}/{f.name}": hashlib.sha256(f.read_bytes()).hexdigest() for f in files}


def write_json(path: Path, data: dict) -> None:
    path.write_bytes(json.dumps(data, indent=None, separators=(",", ":")).encode("utf-8") + b"\n")


def low_priority() -> None:
    if os.name == "nt":
        import ctypes

        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
        if not kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x40):  # IDLE_PRIORITY_CLASS
            raise OSError("the priority could not be lowered")
    else:
        os.nice(19)


def main(arguments=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", nargs="?", choices=["merge"])
    parser.add_argument("--item", type=int, choices=sorted(ITEMS))
    parser.add_argument("--part")
    parser.add_argument("--out", required=True)
    options = parser.parse_args(arguments)
    out = Path(options.out)
    out.mkdir(parents=True, exist_ok=True)
    low_priority()
    if options.command == "merge":
        found: dict = {}
        for path in sorted(out.glob("item*_part*of*.json")):
            part = json.loads(path.read_text(encoding="utf-8"))
            found.setdefault(part["item"], []).append(part)
        report = merge(found, lc.LARGE)
        write_json(out / RESULT_NAME, report)
        for entry in report["entries"]:
            p = f"  p={entry['p_value']:.6g}" if "p_value" in entry else ""
            print(f"{entry['result']}  item {entry['item']}: {entry['name']}{p}  [{entry['limit']}]")
        print(report["result"])
        return 0 if report["result"] == "PASS" else 1
    if options.item is None or options.part is None:
        parser.error("--item and --part are required")
    index, parts = (int(v) for v in options.part.split(":"))
    result = compute(options.item, index, parts, lc.LARGE)
    write_json(out / f"item{options.item:02d}_part{index}of{parts}.json", result)
    failures = len(result["tally"]["failures"])
    print(f"item {options.item} part {index}:{parts} done, {len(result['units'])} units, "
          f"{result['seconds']} s, deterministic failures {failures}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
