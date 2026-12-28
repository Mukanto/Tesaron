"""The pair seeds, the excluded ones and the salt file."""

from __future__ import annotations

import hashlib
import json
import unittest
from unittest import mock

from tests.study_common import SALT, temporary

import paths

from studyrun import driver, schedule
from studyrun.manifest import kosu

from evaluation import study

CORE = "c0" * 32  # invented


class Schedule(unittest.TestCase):
    def test_the_formula(self):
        seeds = schedule.pair_seeds(CORE, SALT, 5)
        for i, seed in enumerate(seeds):
            text = f"TESARON-V08-STUDY|{CORE}|{SALT}|pair|{i}".encode("utf-8")
            self.assertEqual(seed, int(hashlib.sha256(text).hexdigest()[:32], 16))
        self.assertEqual(schedule.N, 1000)
        self.assertEqual(len(set(schedule.pair_seeds(CORE, SALT, schedule.N))), 1000)

    def test_the_excluded_seeds_are_those_of_the_published_run(self):
        plan = json.loads((paths.REPOSITORY / "run/v07/run-f1a76a10/PLAN.json").read_text(encoding="utf-8"))
        self.assertTrue(schedule.V07_CORE == plan["core_sha256"] and schedule.V07_SALT == plan["salt"])
        published = {int(s) for s in plan["seeds"]}
        self.assertEqual(len(published), 1000)
        self.assertEqual(schedule.excluded_seeds(), published | {990000001, 990000002})

    def test_every_excluded_seed_refuses_the_schedule(self):
        real, excluded = schedule._seed, sorted(schedule.excluded_seeds())
        self.assertEqual(len(excluded), 1002)
        for seed in excluded:
            with mock.patch.object(schedule, "_seed", lambda c, s, i: seed if i == 1 else real(c, s, i)):
                with self.assertRaisesRegex(study.ScheduleError, "excluded"):
                    schedule.pair_seeds(CORE, SALT, 3)

    def test_a_doubled_seed_refuses_the_schedule(self):
        with mock.patch.object(schedule, "_seed", lambda c, s, i: 7):
            with self.assertRaisesRegex(study.ScheduleError, "twice"):
                schedule.pair_seeds(CORE, SALT, 2)

    def test_what_is_not_a_salt(self):
        folder = temporary(self.addCleanup)
        path = folder / "salt"
        for data in (SALT, SALT + "\n", SALT + "\r\n"):
            path.write_bytes(data.encode())
            self.assertTrue(kosu.read_salt(path) == SALT)
        for data in (SALT[:-1], SALT + "0", SALT.upper(), SALT + "\n\n", SALT + "\r\n\r\n", " " + SALT, ""):
            path.write_bytes(data.encode())
            with self.assertRaises(driver.Refused) as found:
                driver._plan(schedule.STUDY_MODE, CORE, kosu.read_salt(path))
            self.assertEqual(str(found.exception), "the salt must be 64 lower-case hexadecimal characters")
