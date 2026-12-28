"""Driver of the one study run of v0.8. A real run needs the freeze and the owner's approval.

    python -B run_study.py prepare  --salt FILE --out DIR              # checks, then DIR with the schedule
    python -B run_study.py part     --out DIR --pairs a:b              # a worker: the pairs a .. b-1; resumes
    python -B run_study.py merge    --out DIR                          # RESULT.json, REPORT.txt, LISTING.json
    python -B run_study.py repeat   --out DIR --new DIR2 [--prepare-only]   # everything again, compared byte for byte
    python -B run_study.py rehearse --out DIR                          # the whole path on N1 pairs, no manifest

The manifest is that of the repository `paths.REPOSITORY`. To share a repetition: `repeat ... --prepare-only`, then
`part --out DIR2 --pairs a:b` in several workers, then `repeat` without the flag, which compares.

A folder of `repeat` is refused by `merge`. A lack of memory, and a learning process that cannot be started, interrupt
the run: nothing is stopped, and the same call goes on later.

Exit codes: 0 done, 1 `repeat` found a difference, 2 refused, 3 stopped, 4 interrupted, or an error outside a pair (its
type alone).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from studyrun import driver  # noqa: E402


class _Parser(argparse.ArgumentParser):
    def error(self, message):  # the message of argparse repeats arguments, and a salt must never be printed
        print("refused: the command line is not understood (see --help)", file=sys.stderr)
        sys.exit(driver.REFUSED)


def main(argv=None) -> int:
    parser = _Parser(description="the study run", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    of = {name: commands.add_parser(name, allow_abbrev=False)
          for name in ("prepare", "part", "merge", "repeat", "rehearse")}
    of["prepare"].add_argument("--salt", type=Path, required=True, metavar="FILE")
    of["part"].add_argument("--pairs", type=driver.kosu._range, required=True, metavar="a:b")
    of["repeat"].add_argument("--new", type=Path, required=True, metavar="DIR2")
    of["repeat"].add_argument("--prepare-only", action="store_true")
    for command in of.values():
        command.add_argument("--out", type=Path, required=True, metavar="DIR")
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            return driver.prepare(args.salt, args.out)
        if args.command == "part":
            return driver.part(args.out, *args.pairs)
        if args.command == "merge":
            return driver.merge(args.out)
        if args.command == "repeat":
            return driver.repeat(args.out, args.new, args.prepare_only)
        return driver.rehearse(args.out)
    except KeyboardInterrupt:  # no stop: the run goes on with the same command
        print("interrupted", file=sys.stderr)
        return driver.ERROR
    except MemoryError:
        print("interrupted: out of memory", file=sys.stderr)
        return driver.ERROR
    except driver.Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return driver.REFUSED
    except Exception as error:  # no message and no traceback: they could hold values
        print(f"error: {type(error).__name__}", file=sys.stderr)
        return driver.ERROR


if __name__ == "__main__":
    sys.exit(main())
