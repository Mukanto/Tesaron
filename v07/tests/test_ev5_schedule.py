"""Task test 1: the schedule. The known answers are the first 16 bytes of SHA-256 sums made with `sha256sum` from the
text of the task; the core hash and the salt file are read by hand."""

from __future__ import annotations

import hashlib
import re
import unittest
from unittest import mock

from araclar import kosu
from evaluation import study
from tests import test_ev5_common as common

CORE, SALT = "a" * 64, "b" * 64
PAIR_0 = 0x829D8041865CD43B717E24385F309508
PAIR_999 = 0x6B7C4869E613A2A86D0EB1AED280B940


class Schedule(unittest.TestCase):
    def test_known_answers(self):
        seeds = study.pair_seeds(CORE, SALT, 1000)
        self.assertEqual((seeds[0], seeds[999]), (PAIR_0, PAIR_999))
        by_hand = tuple(int(hashlib.sha256(f"TESARON-V07-STUDY|{CORE}|{SALT}|pair|{i}".encode("utf-8")).hexdigest()[:32],
                            16) for i in range(1000))
        self.assertEqual(seeds, by_hand)

    def test_core_and_salt_are_told_apart(self):
        self.assertNotEqual(study.pair_seeds(CORE, SALT, 3), study.pair_seeds(SALT, CORE, 3))

    def test_the_seeds_are_distinct(self):
        self.assertEqual(len(set(study.pair_seeds(CORE, SALT, 1000))), 1000)

    def test_a_repeated_seed_is_fatal(self):
        original = study._seed
        with mock.patch.object(study, "_seed", lambda core, salt, i: original(core, salt, i // 2)):
            with self.assertRaises(study.ScheduleError):
                study.pair_seeds(CORE, SALT, 10)

    def test_a_development_seed_is_fatal(self):
        text = (common.ROOT / "DEV_SEEDS.md").read_text(encoding="utf-8")
        listed = tuple(int(s) for s in re.findall(r"^- `(\d+)`", text, re.MULTILINE))
        self.assertEqual(listed, study.DEV_SEEDS)
        original = study._seed
        for forbidden in listed:
            with mock.patch.object(study, "_seed", lambda c, s, i: forbidden if i == 3 else original(c, s, i)):
                with self.assertRaises(study.ScheduleError):
                    study.pair_seeds(CORE, SALT, 10)

    def test_malformed_inputs_are_refused(self):
        bad = ("a" * 63, "a" * 65, "", "A" * 64, "g" * 64, "a" * 63 + "B", "a" * 64 + "\n", None, int("1" * 64))
        for value in bad:
            with self.subTest(value=str(value)[:8]):
                with self.assertRaises(study.ScheduleError):
                    study.pair_seeds(value, SALT, 1)
                with self.assertRaises(study.ScheduleError):
                    study.pair_seeds(CORE, value, 1)


class CoreAndSalt(common.Guarded):
    def test_the_core_hash_is_that_of_v06(self):
        files = {"b/two.py": "22", "a/one.py": "11"}
        self.assertEqual(kosu.core_hash(files), hashlib.sha256(b"a/one.py:11\nb/two.py:22").hexdigest())
        both = b"a/one.py:11\nb/two.py:22\nfrozen/audit/z.py:33\nfrozen/tesaron/a.py:44"
        self.assertEqual(kosu.core_hash(files, {"tesaron/a.py": "44", "audit/z.py": "33"}),
                         hashlib.sha256(both).hexdigest())

    def test_the_salt_file(self):
        path = self.folder() / "salt"
        for data, text in ((SALT, SALT), (SALT + "\n", SALT), (SALT + "\r\n", SALT), (SALT + " \n", SALT + " "),
                           (SALT + "\n\n", SALT + "\n")):
            path.write_bytes(data.encode("ascii"))
            self.assertEqual(kosu.read_salt(path), text)

    def test_the_invented_strings_of_the_rehearsal(self):
        for value in (kosu.REHEARSAL_CORE, kosu.REHEARSAL_SALT):
            self.assertRegex(value, r"\A[0-9a-f]{64}\Z")


if __name__ == "__main__":
    unittest.main()
