"""The unit tests of the `portability` jobs (.github/workflows/tests.yml): all tests but the ones listed below.

Run from the repository root:  python .github/portability.py [--list]

The pinned environment is Python 3.14.2 with NumPy 2.4.1; the `pinned` job runs all tests there. These jobs use other
Python versions and the newest NumPy, where two kinds of tests fail for reasons that say nothing about portability:

- By design: the runners refuse every environment but the pinned one, and audit/v06/f3/compare.py refuses packages other
  than those of its lock file. The modules in LEFT_OUT_MODULES have such failures and are left out whole.
- A weakness of the test itself: the two tests in LEFT_OUT_TESTS.

The tests are frozen, so they are not changed; this script leaves them out and says so. It ends with 1 if a listed module
or test is no longer found, if a test module cannot be imported, if the refusal of the v0.6 runner does not match the
environment, or if a test that was run does not pass. --list prints the counts and the left-out tests and runs nothing.
"""

import argparse
import collections
import os
import platform
import sys
import unittest

PINNED_PYTHON = "3.14.2"
PINNED_NUMPY = "2.4.1"

LEFT_OUT_MODULES = (
    "test_v03_dev_run",
    "test_v05s2_chain",
    "test_v05s2_run",
    "test_v06_confirm_package_write",
    "test_v06_confirm_run",
    "test_v06_confirm_run_e2e",
    "test_v06_freeze_path",
    "test_v06_highest_scored",
    "test_v06_prr_b_compare",
    "test_v06_prr_c_rehearsal",
)

LEFT_OUT_TESTS = {
    "test_v06_prefreeze_keepdir.UnchangedCodeTests.test_the_pinned_functions_are_those_of_cbe707d":
        "it pins the SHA-256 of `ast.dump`, whose text is another one on Python 3.12",
    "test_v06_confirm_further.FiveArmsTests."
    "test_the_a35_mask_is_built_once_per_world_fold_and_passed_as_the_same_object_to_all_five_arms":
        "it counts objects by `id()` and fails on Python 3.12 and 3.13, probably because an address is used again",
}


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def refusal_problem():
    """None if the v0.6 runner refuses this environment exactly when it is not the pinned one, else what is wrong."""
    import numpy

    from audit.v06.confirm.run_v06 import versions_problem

    python, numpy_version = platform.python_version(), numpy.__version__
    found = versions_problem()
    environment = f"Python {python} with NumPy {numpy_version}"
    if (python, numpy_version) == (PINNED_PYTHON, PINNED_NUMPY):
        return None if found is None else f"versions_problem() refuses the pinned environment ({environment}): {found!r}"
    if isinstance(found, str) and found:
        return None
    return f"versions_problem() does not refuse {environment}: {found!r}"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--list", action="store_true", help="print the counts and the left-out tests; run nothing")
    args = parser.parse_args(argv)

    # As `python -m unittest discover -s tests`: the root on the path (not this script's folder), modules named test_x.
    root = os.getcwd()
    sys.path[0] = root
    loader = unittest.TestLoader()
    tests = list(flatten(loader.discover(os.path.join(root, "tests"))))
    if loader.errors:
        for error in loader.errors:
            print(error)
        print(f"ERROR: {len(loader.errors)} test module(s) cannot be imported")
        return 1

    kept, left_out = [], []
    for test in tests:
        (left_out if type(test).__module__ in LEFT_OUT_MODULES or test.id() in LEFT_OUT_TESTS else kept).append(test)

    modules = collections.Counter(type(test).__module__ for test in left_out)
    ids = {test.id() for test in left_out}
    stale = [f"module {name}" for name in LEFT_OUT_MODULES if name not in modules]
    stale += [f"test {name}" for name in LEFT_OUT_TESTS if name not in ids]
    if stale:
        for name in stale:
            print(f"ERROR: listed in .github/portability.py but not found: {name}")
        return 1

    print(f"{len(tests)} tests found: {len(kept)} run, {len(left_out)} left out.")
    print("Left out, whole modules (the runners refuse this environment by design):")
    for name in LEFT_OUT_MODULES:
        print(f"  {name}: {modules[name]} tests")
    print("Left out, single tests (a weakness of the test itself):")
    for name, reason in LEFT_OUT_TESTS.items():
        print(f"  {name}: {reason}")
    if args.list:
        print("All left-out tests:")
        for test in left_out:
            print(f"  {test.id()}")
        return 0

    problem = refusal_problem()
    if problem:
        print(f"ERROR: {problem}")
        return 1
    sys.stdout.flush()  # the runner writes to stderr
    runner = unittest.TextTestRunner(warnings=None if sys.warnoptions else "default")  # as `python -m unittest`
    return 0 if runner.run(unittest.TestSuite(kept)).wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
