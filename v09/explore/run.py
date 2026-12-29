"""The exploration of v0.9.

    run.py compute --out DIR --pairs a:b   pairs with seed = index in [a, b), one JSON record per pair
    run.py summary --out DIR               SUMMARY.json and SUMMARY.txt from exactly the records 0 to 999

`--prefix PREFIX` replaces the stream prefix, for tests only. A record is written atomically; a complete record of the
same code and prefix is skipped, so an interrupted run resumes and several processes can share DIR. `compute` prints
progress only, no value.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import locate  # noqa: E402,F401

from explore import records, summary  # noqa: E402


def _range(text: str) -> tuple:
    first, last = (int(part) for part in text.split(":"))
    if not 0 <= first < last:
        raise argparse.ArgumentTypeError("a:b with 0 <= a < b is required")
    return first, last


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="v0.9 exploration")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("compute", "summary"):
        command = commands.add_parser(name)
        command.add_argument("--out", required=True, type=Path)
        command.add_argument("--prefix", default=records.PREFIX, help="for tests only")
        if name == "compute":
            command.add_argument("--pairs", required=True, type=_range)
    args = parser.parse_args(argv)
    if args.command == "compute":
        records.compute_range(args.out, *args.pairs, prefix=args.prefix)
    else:
        summary.write_summary(args.out, args.prefix)
        print("SUMMARY.json and SUMMARY.txt written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
