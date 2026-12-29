"""The unit tests of the `v0.9 code` jobs (.github/workflows/tests.yml): every test module in a process of its own.

Run from v09/:  python -B ../.github/scripts/v09_unit_tests.py [--jobs N] [module ...]

Why it exists. The gate of v0.9 refuses code that is loaded later than itself, so its tests cannot share one process
with those of the other modules, as `python -m unittest discover -s tests` would have it. This program runs
`python -B -m unittest discover -s tests -p NAME` once for every tests/test_*.py, with the environment passed on. It
prints one line for each module (tests, skipped tests, seconds), the complete output of a module that fails, and the
totals. With --jobs N, N modules run at a time; the output of a module stays together, and the lines appear in the
order in which the modules end.

With module names (such as test_worlds_streams) only those are run.

Exit codes: 0 if every module passes; 1 if a module fails or runs no test, if a named module is not there, or if no
module is found.
"""

import argparse
import concurrent.futures
import re
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

TESTS = "tests"
RAN = re.compile(rb"^Ran (\d+) tests? in ", re.MULTILINE)
SKIPPED = re.compile(rb"^(?:OK|FAILED|NO TESTS RAN) \([^\r\n]*?\bskipped=(\d+)", re.MULTILINE)  # after the line of RAN


def run_module(name: str) -> tuple:
    """(name, exit code, tests, skipped tests, seconds, complete output) of one module, in a process of its own."""
    command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", TESTS, "-p", f"{name}.py"]
    start = time.monotonic()
    done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    seconds = time.monotonic() - start
    ran = list(RAN.finditer(done.stdout))  # the last one: a test may run tests of its own and print their output
    tests = int(ran[-1][1]) if ran else 0
    found = SKIPPED.search(done.stdout, ran[-1].end()) if ran else None
    return name, done.returncode, tests, int(found[1]) if found else 0, seconds, done.stdout


def report(name: str, code: int, tests: int, skipped: int, seconds: float, output: bytes) -> bool:
    """Prints the line of a module, and its output if it did not pass. True if it passed."""
    passed = code == 0 and tests > 0
    verdict = "ok" if passed else "FAILED: no test was run" if tests == 0 else "FAILED"
    print(f"{name:32} {tests:4} tests, {skipped:3} skipped, {seconds:8.1f} s  {verdict} (exit {code})", flush=True)
    if not passed:
        print(f"---- the output of {name} ----", flush=True)
        sys.stdout.buffer.write(output)  # as the bytes it is: no encoding of this console can refuse it
        sys.stdout.buffer.flush()
        print(f"---- end of the output of {name} ----", flush=True)
    return passed


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="every test module of the working directory in a process of its own")
    parser.add_argument("--jobs", type=int, default=1, help="modules that run at a time (default 1)")
    parser.add_argument("modules", nargs="*", help="run only these modules")
    args = parser.parse_args(argv)
    if args.jobs < 1:
        parser.error("--jobs must be at least 1")

    found = sorted(path.stem for path in Path(TESTS).glob("test_*.py"))
    if not found:
        print(f"No test module was found: no {TESTS}/test_*.py under {Path.cwd()}.")
        return 1
    names = [name.removeprefix(f"{TESTS}.").removesuffix(".py") for name in args.modules] or found
    unknown = [name for name in names if name not in found]
    if unknown:
        print(f"No such test module: {', '.join(unknown)}")
        return 1

    print(f"{len(names)} of {len(found)} test modules, {args.jobs} at a time.", flush=True)
    start = time.monotonic()
    tests = skipped = 0
    failed = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:  # a thread only waits for its process
        for future in concurrent.futures.as_completed([pool.submit(run_module, name) for name in names]):
            result = future.result()
            tests += result[2]
            skipped += result[3]
            if not report(*result):
                failed.append(result[0])

    print(f"Total: {len(names)} modules, {tests} tests, {skipped} skipped, {time.monotonic() - start:.1f} s.")
    if failed:
        print(f"FAILED: {len(failed)} modules: {', '.join(sorted(failed))}")
        return 1
    print("All modules passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
