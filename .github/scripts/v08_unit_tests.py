"""The unit tests of the `v0.8 code` jobs (.github/workflows/tests.yml): all of them, with a rule for one failure.

Run from v08/:  python -B ../.github/scripts/v08_unit_tests.py [module ...]

Why it exists. One test compares recorded values exactly, among them the descriptive M. The class fit uses a matrix
product, and OpenBLAS chooses its kernel by the processor, so the last digit of two memberships can differ, and with it
M, by the same amount for every arm; G, Delta, C2 and C4 do not (PREREG v0.8 section 8, "A difference that is expected
in step 7"). The records were made with the kernel SkylakeX. v08/ is frozen, so the test is not changed; this program
runs it as it is and judges its failure.

The rule. The kernel is printed ("unknown" if it cannot be found out). The whole suite then runs in this process as
`python -m unittest discover -t . -s tests` runs it; no test is left out, replaced or skipped. If every test passes,
that is all. Otherwise there must be no error, no unexpected success and exactly one failure (a failed subtest counts),
of the test TEST_ID, and the kernel must not be SkylakeX. Then every record of that test is computed again, also those
after the first mismatch: eligibility, G, Delta, C2 and C4 of every arm and C2 and C4 of the pair must equal the record
exactly; M may differ, by the same fraction for all arms of a pair, and it must differ in at least one pair.

With module names (such as tests.test_claims_records) only those are run, for trying the program out; the workflow
passes none. The rule is the same then.

Exit codes: 0 if every test passes, or if the second computation shows that only the described difference in M is there;
1 in every other case, also if no test was run.
"""

import ctypes
import json
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True

TEST_ID = "tests.test_claims_records.Exploration.test_values_of_the_records"
RECORDED_KERNEL = "SkylakeX"
CORENAME_FUNCTIONS = (
    "scipy_openblas_get_corename64_",
    "openblas_get_corename64_",
    "scipy_openblas_get_corename",
    "openblas_get_corename",
)


def kernel_name() -> str:
    """The kernel of the OpenBLAS that NumPy ships, or "unknown"."""
    try:
        import numpy

        libraries = Path(numpy.__file__).resolve().parents[1] / "numpy.libs"
        for path in sorted(libraries.glob("*openblas*")):
            library = ctypes.CDLL(str(path))
            for name in CORENAME_FUNCTIONS:
                function = getattr(library, name, None)
                if function is not None:
                    function.restype = ctypes.c_char_p
                    return function().decode("ascii")
    except Exception as error:  # not knowing the kernel is no failure: the second check decides then
        print(f"The OpenBLAS kernel could not be read: {type(error).__name__}: {error}")
    return "unknown"


def run_suite(modules: list) -> unittest.TestResult:
    """What `python -m unittest` does with these arguments, from the working directory."""
    sys.path[0] = str(Path.cwd())  # as with -m; without this the folder of this program would stand there
    arguments = modules or ["discover", "-t", ".", "-s", "tests"]
    return unittest.main(module=None, argv=["unittest", *arguments], exit=False).result


def second_check() -> int:
    """Every record of the failed test again. 0 if nothing but M differs, and M alike for all arms of a pair."""
    from tests import test_claims_records as recorded  # its records, arms, generator and evaluation

    records = json.loads(recorded.RECORDS.read_text(encoding="utf-8"))
    wrong = [] if len(records) >= 5 else [f"only {len(records)} records"]
    shifted = []
    for record in records:
        index = record["index"]
        pair = recorded.spec2.generate_pair(record["seed"], record["g"], record["J"], namespace=record["namespace"],
                                            prefix=record["prefix"])
        got = recorded.values.evaluate(pair, ways="fast", direct_mean=False)
        if not got.eligible:
            wrong.append(f"pair {index}: not eligible")
            continue
        r = got.arms["r"]
        compared = [("the pair", "C2", got.C2, record["values"]["s13"]["C2"]),
                    ("the pair", "C4", got.C4, record["values"]["s13"]["C4"])]
        of_m = {}
        for arm in recorded.ARMS:
            of, expected = got.arms[arm], record["values"][arm]
            computed = {"G": of.G, "Delta": of.delta["Delta"], "C2": of.G - r.G / 2,
                        "C4": of.delta["Delta"] - r.delta["Delta"] / 2}
            compared += [(arm, name, value, expected[name]) for name, value in computed.items()]
            of_m[arm] = of.M - Fraction(expected["M"])
        wrong += [f"pair {index}, {where}: {name}, computed minus recorded = {value - Fraction(expected)}"
                  for where, name, value, expected in compared if value != Fraction(expected)]
        if len(set(of_m.values())) > 1:
            differences = ", ".join(f"{arm} {difference}" for arm, difference in of_m.items())
            wrong.append(f"pair {index}: M, computed minus recorded, is not the same for all arms: {differences}")
        elif any(of_m.values()):
            shifted.append((index, next(iter(of_m.values()))))

    print(f"Second check: {len(records)} records computed again.")
    if not wrong and not shifted:
        wrong.append("nothing differs, M included: the test failed for another reason")
    if wrong:
        print("FAILED. This is not the expected difference:")
        for line in wrong:
            print(f"  {line}")
        return 1
    for index, difference in shifted:
        print(f"  pair {index}: M, computed minus recorded = {difference} (about {float(difference):.3g}), "
              f"the same for the arms {', '.join(recorded.ARMS)}")
    print("PASSED. Eligibility, G, Delta, C2 and C4 are exactly those of the records; only M differs, in the pairs "
          "above.")
    print("This is the difference that PREREG v0.8 section 8 describes.")
    return 0


def main(modules: list) -> int:
    kernel = kernel_name()
    print(f"OpenBLAS kernel: {kernel} (the records were made with {RECORDED_KERNEL})", flush=True)
    result = run_suite(modules)
    sys.stderr.flush()
    if result.testsRun == 0:
        print("No test was run.")
        return 1
    if result.wasSuccessful():
        return 0
    failed = [test.id() for test, _ in result.failures]  # failed subtests are among them
    if result.errors or result.unexpectedSuccesses or failed != [TEST_ID]:
        print(f"The tests failed: {len(result.errors)} errors, {len(result.unexpectedSuccesses)} unexpected successes, "
              f"{len(failed)} failures. The only failure that is looked at further is one of {TEST_ID}.")
        return 1
    if kernel == RECORDED_KERNEL:
        print(f"The kernel is that of the records ({kernel}): {TEST_ID} must pass here.")
        return 1
    print(f"Only {TEST_ID} failed, and the kernel is not that of the records.", flush=True)
    return second_check()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
