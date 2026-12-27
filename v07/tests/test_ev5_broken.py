"""Task test 8: deliberately broken forms of the driver, made by patching inside the tests only.

For every variant the named test is first run unchanged (it must pass) and then with the patch: it must FAIL by an
assertion, not stop with another error. What each broken form is, is written in `TESTLER_ev5.md`."""

from __future__ import annotations

import contextlib
import os
import sys
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

from araclar import kosu
from evaluation import study, tables
from tests import test_ev5_common as common

PATH = "tests.test_ev5_path.StudyPath."
SCHEDULE = "tests.test_ev5_schedule.Schedule."
STOPS = "tests.test_ev5_stops.Stops."
REFUSALS = "tests.test_ev5_refusals.Sets."
FROZEN = "tests.test_ev5_frozen.Pinned."
HARD = "tests.test_ev5_hardening."
SYNTHETIC = "tests.test_ev5_tables.Synthetic."

ORIGINAL_COMPUTE, ORIGINAL_SEEDS, ORIGINAL_SAME = study.compute_pair, study.pair_seeds, kosu._check_same


# ------------------------------------------------------------------------------------------------ the variants
def seeds_without_the_check(core, salt, n):
    return tuple(study._seed(core, salt, i) for i in range(n))


def next_seed_for_an_ineligible_pair(index, seed, **kwargs):
    content, seconds = ORIGINAL_COMPUTE(index, seed, **kwargs)
    if content["eligible"]:
        return content, seconds
    core = study.hashlib.sha256(b"").hexdigest()
    content, seconds = ORIGINAL_COMPUTE(index, ORIGINAL_SEEDS(core, core, 1)[0], **kwargs)
    return {**content, "index": index}, seconds


def no_second_generator(made, seed, rehearsal, index):
    return {W: {name: study.hashlib.sha256(data).hexdigest() for name, data in tables_.items()}
            for W, tables_ in study._first_tables(made).items()}


def child_given_b(made):
    return made.B.system_input


def overwriting(path, data):
    temporary = path.with_name(f"{path.name}.{os.getpid()}{study.TEMPORARY_SUFFIX}")
    temporary.write_bytes(data)
    os.replace(temporary, path)
    return True


def missing_pairs_accepted(out, header, seeds):
    folder = out / study.RECORDS
    return [study.json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))]


def merge_without_any_completeness_check():
    """Neither the look of `birlestir` at the record files, nor the backstop in `read_records`, nor the count of
    `outputs`."""
    return together(mock.patch.object(kosu, "_check_complete", lambda run: None),
                    mock.patch.object(study, "read_records", missing_pairs_accepted),
                    mock.patch.object(kosu, "_check_count", lambda plan, records, built: None))


@contextlib.contextmanager
def together(*patches):
    with contextlib.ExitStack() as stack:
        for patch in patches:
            stack.enter_context(patch)
        yield


def manifest_frozen_not_compared(what, of, now, then):
    if of != "the manifest":
        ORIGINAL_SAME(what, of, now, then)


def undefined_as_zero(values):
    return [Fraction(0) if v is None else v for v in values]


def as_read(records):
    return list(records)


def loaded_from_anywhere_in_the_repository():
    """The earlier form of `kosu.check_loaded_modules`: any place inside the frozen repository passes."""
    root = Path(kosu.adapter.FROZEN_REPOSITORY).resolve()
    for name, module in sorted(list(sys.modules.items())):
        if name.partition(".")[0] not in kosu.FROZEN_PACKAGES:
            continue
        file = getattr(module, "__file__", None)
        paths = [Path(p).resolve() for p in ([file] if file else list(getattr(module, "__path__", ())))]
        if not paths or not all(p.is_relative_to(root) and (not file or p.suffix == ".py") for p in paths):
            raise kosu.Refused(f"a module of the frozen package is loaded from elsewhere: {name}")


def patched(target, attribute, replacement):
    return lambda: mock.patch.object(target, attribute, replacement)


VARIANTS = (
    (1, "a seed used twice is not noticed", patched(study, "pair_seeds", seeds_without_the_check),
     SCHEDULE + "test_a_repeated_seed_is_fatal"),
    (2, "an ineligible pair replaced by the next seed", patched(study, "compute_pair", next_seed_for_an_ineligible_pair),
     PATH + "test_an_ineligible_pair_keeps_its_place"),
    (3, "the second generator not called", patched(study, "_check_tables", no_second_generator),
     PATH + "test_every_pair_asks_the_second_generator_once"),
    (4, "the separate learning process given B", patched(study, "_child_input", child_given_b),
     PATH + "test_the_separate_process_receives_a_and_nothing_else"),
    (5, "a record silently overwritten", patched(study, "write_new", overwriting),
     STOPS + "test_two_contents_for_one_pair_stop_and_the_first_stays"),
    (6, "the merge accepts a missing pair", merge_without_any_completeness_check, REFUSALS + "test_999_records"),
    (7, "undefined parts counted as zero", patched(tables, "_defined", undefined_as_zero),
     SYNTHETIC + "test_a_part_undefined_in_some_pairs_and_in_all"),
    (8, "the report built from the records as read", patched(tables, "ordered", as_read),
     SYNTHETIC + "test_the_order_of_the_records_does_not_matter"),
    (9, "an early merge stops the run", patched(kosu, "_check_complete", lambda run: None),
     STOPS + "test_an_early_merge_is_refused_and_the_run_goes_on"),
    (10, "loaded modules of the frozen package not checked", patched(kosu, "check_loaded_modules", lambda: None),
     FROZEN + "test_a_module_loaded_from_elsewhere_is_refused"),
    (11, "the manifest's frozen files not compared", patched(kosu, "_check_same", manifest_frozen_not_compared),
     FROZEN + "test_a_wrong_field_frozen_is_refused"),
    (12, "records not checked inside", patched(study, "check_record", lambda record, index: None),
     HARD + "Records.test_k_changed_alone_stops_the_merge"),
    (13, "no look for the stop before publication", patched(study, "stopped", lambda out: False),
     HARD + "Publication.test_a_stop_between_reading_and_writing"),
    (14, "yinele writes before it has compared", patched(kosu, "_differences", lambda *_: []),
     HARD + "Publication.test_yinele_with_a_difference_writes_nothing"),
    (15, "an ineligible pair judged by the fast way alone", patched(study, "_check_ineligible", lambda *_: None),
     HARD + "Ineligible.test_a_claim_the_general_way_does_not_find_stops"),
    (16, "a module anywhere in the repository accepted",
     patched(kosu, "check_loaded_modules", loaded_from_anywhere_in_the_repository),
     FROZEN + "test_a_module_elsewhere_inside_the_repository_is_refused"),
)


def run(test_id: str) -> unittest.TestResult:
    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromName(test_id).run(result)
    return result


class BrokenDriver(unittest.TestCase):
    def test_every_broken_variant_is_caught_by_its_named_test(self):
        self.assertEqual([v[0] for v in VARIANTS], list(range(1, 17)))
        for number, name, patch, test_id in VARIANTS:
            with self.subTest(variant=number, name=name, test=test_id):
                clean = run(test_id)
                self.assertEqual((clean.testsRun, clean.errors, clean.failures, clean.skipped), (1, [], [], []))
                with patch():
                    broken = run(test_id)
                self.assertEqual([text for _, text in broken.errors], [], "stopped with another error")
                self.assertGreaterEqual(len(broken.failures), 1, "not caught")
        self.assertFalse(common.TEMPORARY.joinpath("study").exists())


if __name__ == "__main__":
    unittest.main()
