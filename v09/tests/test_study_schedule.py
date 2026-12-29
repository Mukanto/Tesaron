"""The pair seeds, the excluded ones, the salt file and the second generator."""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import unittest
from unittest import mock

from study_common import NAMESPACE, PREFIX, SALT, V09, forbid_study, temporary

import locate

from course import driver, record, schedule
from course.manifest import kosu

from evaluation import study

from second import generator

from worlds import spec3

CORE = "c0" * 32  # invented
ORIGINAL = V09 / "tests" / "data" / "ikinci_uretec_v3.py"  # the designer's file, as it was written


class Schedule(unittest.TestCase):
    def test_the_formula(self):
        seeds = schedule.pair_seeds(CORE, SALT, 5)
        for i, seed in enumerate(seeds):
            text = f"TESARON-V09-STUDY|{CORE}|{SALT}|pair|{i}".encode("utf-8")
            self.assertEqual(seed, int(hashlib.sha256(text).hexdigest()[:32], 16))
        self.assertEqual(schedule.N, 1000)
        self.assertEqual(len(set(schedule.pair_seeds(CORE, SALT, schedule.N))), 1000)

    def test_the_excluded_seeds_are_those_of_both_published_runs(self):
        published = set()
        for run in ("run/v07/run-f1a76a10/PLAN.json", "run/v08/run-7aa48276/PLAN.json"):
            plan = json.loads((locate.REPOSITORY / run).read_text(encoding="utf-8"))
            seeds = {int(s) for s in plan["seeds"]}
            self.assertEqual(len(seeds), 1000, run)
            published |= seeds
            if "v08" in run:
                self.assertTrue((schedule.V08_CORE, schedule.V08_SALT) == (plan["core_sha256"], plan["salt"]))
        self.assertEqual(len(published), 2000)
        self.assertEqual(schedule.excluded_seeds(), published | {990000001, 990000002})

    def test_every_excluded_seed_refuses_the_schedule(self):
        real, excluded = schedule._seed, sorted(schedule.excluded_seeds())
        self.assertEqual(len(excluded), 2002)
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


class Pairs(unittest.TestCase):
    """The generator of a pair of the study, without making one."""

    def setUp(self):
        forbid_study(self)

    def test_the_study_takes_the_locked_entry_point(self):
        seen = []
        with mock.patch.object(spec3, "GenerateNormalPairV3", lambda seed, configuration: seen.append(
                (seed, configuration)) or "made"):
            self.assertEqual(record._generate(123, False), "made")
        (seed, configuration), = seen
        self.assertEqual(seed, 123)
        self.assertEqual((configuration.version, configuration.mode, configuration.g, configuration.J),
                         ("WORLD-SPEC-3", "NORMAL", 2, 40))
        spec3.check_configuration(configuration)

    def test_the_second_generator_of_the_study_has_the_study_namespace(self):
        seen = []
        with mock.patch.object(generator, "tables", lambda *arguments: seen.append(arguments) or "made"):
            self.assertEqual(record._second_tables(9, False), "made")
            self.assertEqual(record._second_tables(9, True), "made")
        self.assertEqual(seen, [(9, "study", ""), (9, "diagnostic", "v09-rehearsal/", (775,) * 8)])


class Second(unittest.TestCase):
    """`second\\generator.py` is the designer's file."""

    def original(self):
        spec = importlib.util.spec_from_file_location("ikinci_uretec_v3", ORIGINAL)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_the_content_is_unchanged(self):
        def tree(path):
            found = ast.parse(path.read_text(encoding="utf-8"))
            if isinstance(found.body[0], ast.Expr) and isinstance(found.body[0].value, ast.Constant):
                found.body = found.body[1:]  # the docstring
            return ast.dump(found)

        self.original()
        self.assertEqual(tree(V09 / "second" / "generator.py"), tree(ORIGINAL))

    def test_the_tables_of_twenty_development_pairs_are_the_same(self):
        original = self.original()
        for seed in range(20):
            reliabilities = (775,) * 8 if seed % 5 == 0 else None
            arguments = (seed, NAMESPACE, PREFIX, reliabilities)
            self.assertTrue(generator.tables(*arguments) == original.tables(*arguments), seed)

    def test_the_tables_are_those_of_the_generator(self):
        for seed in (1, 2):
            made = spec3.generate_pair(seed, NAMESPACE, PREFIX)
            second = generator.tables(seed, NAMESPACE, PREFIX)
            for version in ("on", "off"):
                for W in ("A", "B"):
                    tables = spec3.public_tables(getattr(getattr(made, version), W))
                    self.assertEqual(tuple(second[version][W]), record.SECOND_TABLES)
                    self.assertTrue(all(tables[name] == data for name, data in second[version][W].items()))
            self.assertTrue(spec3.private_tables(made) == second["private"])
            self.assertEqual(sorted(second["private"]), sorted(record.PRIVATE_TABLES))

    def test_it_is_the_package_of_v09(self):
        from pathlib import Path

        self.assertEqual(Path(generator.__file__).resolve(), (V09 / "second" / "generator.py").resolve())
        self.assertIs(study.generator, generator)  # v07 has a package of the same name


if __name__ == "__main__":
    unittest.main()
