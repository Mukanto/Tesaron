"""The broken generators (item 11): one change at a time of a copy of one function of `spec3`, each caught by a named
test.

The copy is the source text of the function with the stated replacements, compiled and run among the names of the real
module, so that every other part of the generator is the unchanged one. For every variant each named test is first run
on the unchanged generator (it must pass) and then on the changed one: it must fail by an assertion, not stop with an
error.

Run as a script for the table: `python -B tests/large_broken.py` from `v09`.
"""

from __future__ import annotations

import inspect
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import large_common  # noqa: E402,F401
import worlds_common  # noqa: E402
from worlds_common import spec3  # noqa: E402

FUNCTIONS = ("_generate", "apply_copying", "fill_personal_reports", "build_e", "build_shared_structure",
             "reference_degrees")
ORIGINAL = {name: getattr(spec3, name) for name in FUNCTIONS}

STRUCT = "test_large_structure.Independence.test_structure_unchanged_under_every_intervention"
ISOLATION = "test_large_structure.Isolation.test_a_world_stream_leaves_the_other_world"
PERMUTATIONS = "test_large_structure.Exchangeability.test_sampled_permutations"
ONE_TRIAL = "test_large_errors.Errors.test_one_trial_per_report"
THRESHOLD = "test_large_errors.Errors.test_one_trial_across_its_threshold"
COPIES = "test_large_errors.Copying.test_published_signs_are_the_original_s_report"
MATCHED = "test_large_errors.Copying.test_the_version_without_copying"
REFERENCE = "test_large_errors.Copying.test_reference_formula"
COUNTS = "test_large_errors.Counts.test_counts_from_the_serialized_reports"
TRUTH = "test_large_world.Truth.test_structure_and_multiplicities_ignore_the_truth"
HABITS = "test_large_statistics.Habits.test_habits_ignore_the_reliabilities"
BOUNDARY = "test_worlds_example.WorkedExample.test_private_common_rows"

_COPY_LINE = "final[s] = final[s]._replace(polarity=own[o].polarity)"
_RELIABILITY_LINE = "    R = draw_reliabilities(streams) if reliabilities is None else reliabilities\n"
_HABITS_LINE = "    habits = draw_habits(streams, shared.pairs)\n"
_ON_LINE = "        published_on, copies_on = apply_copying(streams, W, own, links, habits, True)\n"
_REBUILD = ("    structures = {W: build_structure(streams.restricted(structure_stream_names(W)), W, shared)"
            " for W in (\"A\", \"B\")}\n")


def _after(line: str, added: str) -> tuple:
    return line, line + added


# (number, name, function, replacements, named tests)
VARIANTS = (
    (1, "the copier copies the truth instead of the original's report", "apply_copying",
     [(_COPY_LINE, "final[s] = final[s]._replace(polarity=ser.POS if build_truth(streams, W)[0][own[o].atom] "
                   "else ser.NEG)")], (COPIES,)),
    (2, "copies depend on the copier's own correctness", "apply_copying",
     [("            if used:\n", "            if used and (own[s].polarity == ser.POS) != "
                                 "bool(build_truth(streams, W)[0][own[s].atom]):\n")], (COPIES,)),
    (3, "copying also outside the common atoms", "apply_copying",
     [("    return tuple(final), trials\n",
       "    for b in habits.active if enabled else ():\n"
       "        theirs = [r for r in own if r.source == habits.original[b] and r.atom.index == 4]\n"
       "        mine = [n for n, r in enumerate(own) if r.source == habits.copier[b] and r.atom.index == 4]\n"
       "        for n, r in zip(mine, theirs):\n"
       "            final[n] = final[n]._replace(polarity=r.polarity)\n"
       "    return tuple(final), trials\n")], (COPIES,)),
    (4, "the direction follows the reliability", "_generate",
     [_after(_HABITS_LINE,
             "    habits = Habits(habits.active, {b: max(shared.pairs[b], key=R.__getitem__) for b in habits.active},\n"
             "                    {b: min(shared.pairs[b], key=R.__getitem__) for b in habits.active}, habits.K)\n")],
     (HABITS,)),
    (5, "c is drawn anew in B", "_generate",
     [(_ON_LINE,
       "        used_habits = habits\n"
       "        if W == \"B\":\n"
       "            rng = streams.stream(\"B/copy/probability\")\n"
       "            used_habits = Habits(habits.active, habits.original, habits.copier,\n"
       "                                 {b: rng.uniform_below(1 << 64) for b in habits.active})\n"
       "        published_on, copies_on = apply_copying(streams, W, own, links, used_habits, True)\n")], (COPIES,)),
    (6, "the copying trial is shared by A and B", "apply_copying",
     [('streams.stream(f"{W}/copy/decisions")', 'streams.stream("A/copy/decisions")')], (ISOLATION,)),
    (7, "the matching depends on the reliability", "_generate",
     [_after(_RELIABILITY_LINE,
             "    order = sorted(range(N_SOURCES), key=R.__getitem__)\n"
             "    matched = [tuple(sorted(order[2 * b:2 * b + 2])) for b in range(N_PAIRS)]\n"
             "    shared = SharedStructure(tuple(sorted(matched)), shared.extra)\n" + _REBUILD)], (STRUCT, HABITS)),
    (8, "an override of a copier trial leaks into the published sign", "apply_copying",
     [(_COPY_LINE, "final[s] = final[s]._replace(polarity=ser.POS if ser.POS in (own[o].polarity, own[s].polarity) "
                   "else ser.NEG)")], (THRESHOLD, COPIES)),
    (9, "the version without copying uses other personal trials", "_generate",
     [("apply_copying(streams, W, own, links, habits, False)",
       "apply_copying(streams, W, fill_personal_reports(streams, \"B\" if W == \"A\" else \"A\", structure, truth, "
       "R)[0], links, habits, False)")], (MATCHED,)),
    (10, "rho without the factor c", "reference_degrees",
     [("J * habits.K[b] *", "J * habits.L *")], (REFERENCE,)),
    (11, "the coverage follows the reliability", "_generate",
     [_after(_RELIABILITY_LINE,
             "    order = sorted(range(N_SOURCES), key=R.__getitem__)\n"
             "    extra = [EXTRA_SLOTS[order.index(s)] for s in range(N_SOURCES)]\n"
             "    shared = SharedStructure(shared.pairs, tuple(extra))\n" + _REBUILD)], (STRUCT,)),
    (12, "the copying pairs are chosen by reliability", "_generate",
     [_after(_HABITS_LINE,
             "    weakest = sorted(range(N_PAIRS), key=lambda b: sum(R[s] for s in shared.pairs[b]))[:N_ACTIVE]\n"
             "    active = tuple(sorted(weakest))\n"
             "    habits = Habits(active, {b: shared.pairs[b][0] for b in active},\n"
             "                    {b: shared.pairs[b][1] for b in active}, dict(zip(active, habits.K.values())))\n")],
     (HABITS,)),
    (13, "the copying probability depends on the reliability", "_generate",
     [_after(_HABITS_LINE,
             "    habits = Habits(habits.active, habits.original, habits.copier,\n"
             "                    {b: habits.K[b] // 2 if R[habits.copier[b]] < R[habits.original[b]]\n"
             "                     else habits.K[b] for b in habits.active})\n")], (HABITS,)),
    (14, "one personal trial for both reporters of a common atom", "fill_personal_reports",
     [("    reports, trials = [], []\n", "    reports, trials = [], []\n    seen = {}\n"),
      ("        v = extra[s].uniform_below(1000) if row.key == EXTRA else core[row.key]\n",
       "        if row.key == EXTRA:\n"
       "            if row.atom not in seen:\n"
       "                seen[row.atom] = extra[s].uniform_below(1000)\n"
       "            v = seen[row.atom]\n"
       "        else:\n"
       "            v = core[row.key]\n")], (ONE_TRIAL,)),
    (15, "the common atoms are put on true r2 atoms", "build_e",
     [_after('    topics = streams.stream(f"{W}/structure/extra-topics").shuffle(available)\n',
             "    every = Streams(streams.label, streams.seed, streams.namespace, streams.prefix, streams.overrides)\n"
             "    truth = build_truth(every, W)[0]\n"
             "    topics = sorted(topics, key=lambda t: -truth[_relation(2, *t)])\n")], (TRUTH,)),
    (16, "B takes its E errors from an A stream", "fill_personal_reports",
     [('streams.stream(f"{W}/errors/extra/s{s}")', 'streams.stream(f"A/errors/extra/s{s}")')], (ISOLATION,)),
    (17, "a common topic also carries an r3 report", "build_e",
     [("            rows.append((s, _relation(2, x, y), EXTRA))\n",
       "            rows.append((s, _relation(3, *topics[u - 1 - N_PAIRS * J]), EXTRA))\n")], (COUNTS,)),
    (18, "the coverage slots are not permuted", "build_shared_structure",
     [("        extra[names[t]] = EXTRA_SLOTS[t]\n", "        extra[t] = EXTRA_SLOTS[t]\n")], (PERMUTATIONS,)),
    (19, "the version without copying copies as well", "apply_copying",
     [("used = enabled and would_copy", "used = would_copy")], (MATCHED,)),
    (20, "the copy decision is q <= K", "apply_copying",
     [("would_copy = q < habits.K[b]", "would_copy = q <= habits.K[b]")], (BOUNDARY,)),
)


def changed_function(name: str, edits):
    """A copy of one function of the generator with the replacements, each of which must occur exactly once."""
    source = inspect.getsource(ORIGINAL[name])
    for old, new in edits:
        if source.count(old) != 1:
            raise ValueError(f"the text to replace in {name} occurs {source.count(old)} times: {old!r}")
        source = source.replace(old, new)
    namespace = dict(vars(spec3))
    exec(compile("from __future__ import annotations\n" + source, f"<{name}, changed>", "exec"), namespace)
    changed = namespace[name]
    return types.FunctionType(changed.__code__, vars(spec3), name, changed.__defaults__)


def run_test(test_id: str) -> unittest.TestResult:
    worlds_common.pair.cache_clear()
    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromName(test_id).run(result)
    worlds_common.pair.cache_clear()
    return result


def run_variant(number: int, passed: set | None = None) -> dict:
    """One variant; `passed` remembers the tests already seen to pass on the unchanged generator."""
    number_, name, function, edits, tests = VARIANTS[number - 1]
    assert number_ == number
    passed = set() if passed is None else passed
    replacement = changed_function(function, edits)
    outcomes = []
    for test_id in tests:
        if test_id not in passed:
            clean = run_test(test_id)
            if clean.testsRun == 1 and not clean.failures and not clean.errors and not clean.skipped:
                passed.add(test_id)
        with mock.patch.object(spec3, function, replacement):
            broken = run_test(test_id)
        errors = [text[-600:] for _, text in broken.errors]
        outcomes.append({"test": test_id, "passes unchanged": test_id in passed, "failures": len(broken.failures),
                         "errors": errors,
                         "caught": test_id in passed and broken.testsRun == 1 and bool(broken.failures) and not errors})
    return {"number": number, "name": name, "function": function, "tests": outcomes,
            "caught": all(o["caught"] for o in outcomes)}


def main() -> int:
    passed: set = set()
    rows = [run_variant(n, passed) for n in range(1, len(VARIANTS) + 1)]
    for row in rows:
        print(f"{row['number']:2d} {'caught' if row['caught'] else 'NOT CAUGHT'}  {row['name']}: "
              + ", ".join(o["test"].rsplit(".", 1)[1] for o in row["tests"]))
        for outcome in row["tests"]:
            for text in outcome["errors"]:
                print(text)
    return 0 if all(row["caught"] for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
