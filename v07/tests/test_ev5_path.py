"""The study path on the hand-made pair in the place of generation: order of the steps, their arguments, the record."""

from __future__ import annotations

import json
import sys
import unittest
from fractions import Fraction
from unittest import mock

from araclar import kosu
from evaluation import learn_process, pair as pairs, seal, study
from tests import test_ev2_common as hand
from tests import test_ev5_common as common


class StudyPath(common.Guarded):
    """Pairs 0, 1 and 2 of one prepared folder; pair 1 is ineligible."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.out = common.prepared(cls.base)
        with common.hand_made(cls.out) as used, common.child_inputs() as children:
            cls.code, cls.printed = common.run("parca", "--cikti", cls.out, "--cift", "0:3")
        cls.used, cls.children = used, children

    def test_it_ran(self):
        self.assertEqual(self.code, kosu.OK, self.printed)
        self.assertEqual(self.printed.split(), ["1/3", "2/3", "3/3"])
        self.assertFalse((self.out / study.STOP).exists())

    def test_the_records_hold_the_schedule(self):
        seeds = common.seeds_of(self.out)
        core = kosu.core_hash(kosu.code_hashes(), kosu.frozen_hashes())
        self.assertEqual(seeds, study.pair_seeds(core, common.SALT, 1000))
        for i in range(3):
            found = common.record(self.out, i)
            self.assertEqual((found["index"], found["seed"], found["mod"]), (i, str(seeds[i]), "study"))

    def test_an_ineligible_pair_keeps_its_place(self):
        found = common.record(self.out, 1)
        self.assertEqual(found["seed"], str(common.seeds_of(self.out)[1]))
        self.assertFalse(found["eligible"])
        self.assertEqual(sorted(found), sorted(["tur", "mod", "kosu", "code_sha256", "index", "seed", "eligible",
                                                "counts", "tables_sha256"]))
        self.assertTrue(common.record(self.out, 2)["eligible"])

    def test_the_values_are_those_of_the_hand_made_example(self):
        found, expected = common.record(self.out, 0), hand.EXPECTED
        for key in ("C2", "C4", "K"):
            self.assertEqual(Fraction(found[key]), Fraction(expected[key]), key)
        self.assertEqual(Fraction(found["G"]["rules"]), Fraction(expected["learned"]["G"]))
        self.assertEqual(Fraction(found["M"]["rules"]), Fraction(expected["learned"]["M"]))
        self.assertEqual(Fraction(found["delta"]["rules"]["Delta"]), Fraction(expected["learned"]["Delta"]))
        self.assertEqual(sorted(found["degrees"]), sorted(common.ARMS_M))
        self.assertEqual(sorted(found["accuracies"]), [f"s{s}" for s in range(8)])
        self.assertEqual(sorted(found["auc"]), sorted(common.AUC_ARMS))
        self.assertEqual(sorted(found["auc"]["rules"]), sorted(common.PARTS))
        self.assertEqual(sorted(found["tables_sha256"]["A"]), sorted(["reports", "features", "true_atoms",
                                                                      "reliabilities"]))

    def test_generation_and_admission_get_the_locked_setting(self):
        seeds = common.seeds_of(self.out)[:3]
        for calls in (self.used.generated, self.used.admitted):
            self.assertEqual([s for s, _ in calls], list(seeds))
            for _, configuration in calls:
                self.assertEqual((configuration.version, configuration.mode, configuration.g, configuration.J),
                                 ("WORLD-SPEC-2", "NORMAL", 2, 40))

    def test_every_pair_asks_the_second_generator_once(self):
        seeds = common.seeds_of(self.out)[:3]
        self.assertEqual(self.used.second, [(s, "study", "", 2, 40) for s in seeds])

    def test_the_separate_process_receives_a_and_nothing_else(self):
        seeds = common.seeds_of(self.out)[:3]
        self.assertEqual(len(self.children), 3)
        for seed, (command, text) in zip(seeds, self.children):
            self.assertEqual(command, [sys.executable, "-B", "-m", "evaluation.learn_process", "fast"])
            self.assertEqual(text, learn_process.dumps(self.used.made[seed].A.system_input))
            self.assertEqual(sorted(json.loads(text)), sorted(["features", "prototypes_quarters", "sigma_quarters",
                                                               "reports", "rules"]))

    def test_times_are_apart_from_the_records(self):
        for i in range(3):
            times = json.loads((self.out / study.TIMES / study.record_name(i)).read_text(encoding="utf-8"))
            self.assertEqual(sorted(times["seconds"]), sorted(["generation", "admission", "tables", "learning",
                                                               "evaluation", "opening", "eligibility"]))
            self.assertNotIn(b"seconds", common.records(self.out)[study.record_name(i)])


class Arguments(common.Guarded):
    def calls(self, index: int) -> tuple:
        """The keyword arguments `evaluate` got for pair `index`."""
        seen, original = [], pairs.evaluate

        def spy(made, **kwargs):
            seen.append(kwargs)
            return original(made, **kwargs)

        permit = seal.verify_permit(common.write_manifest(self.folder()))
        with common.hand_made(), mock.patch.object(pairs, "evaluate", spy):
            study.compute_pair(index, 5, rehearsal=False, permit=permit)
        return tuple(seen)

    def test_both_ways_and_the_first_pairs(self):
        for index, direct_mean, general in ((0, True, True), (49, True, True), (50, False, True), (99, False, True),
                                            (100, False, False), (999, False, False)):
            with self.subTest(index=index):
                self.assertEqual(self.calls(index), ({"ways": "both", "direct_mean": direct_mean,
                                                      "general_no_class": general, "full": True},))

    def test_a_study_pair_needs_a_permit(self):
        for permit in (None, object(), "permit"):
            with common.hand_made() as used:
                with self.assertRaises(study.Refused):
                    study.compute_pair(0, 5, rehearsal=False, permit=permit)
            self.assertEqual(used.generated, [])

    def test_the_study_result_is_opened_with_the_permit(self):
        opened = []
        original = seal.open_sealed

        def spy(sealed, permit):
            opened.append((type(sealed), type(permit)))
            return original(sealed, permit)

        permit = seal.verify_permit(common.write_manifest(self.folder()))
        with common.hand_made(), mock.patch.object(seal, "open_sealed", spy):
            content, _ = study.compute_pair(0, 5, rehearsal=False, permit=permit)
        self.assertEqual(opened, [(seal.Sealed, seal.Permit)])
        self.assertTrue(content["eligible"])


class Rehearsal(common.Guarded):
    """N1 pairs: no permit, fast ways beyond the first two pairs, the generator and admission of the study untouched."""

    def test_ways_and_no_permit(self):
        seen, original = [], pairs.evaluate

        def spy(made, **kwargs):
            seen.append((made.A.audit_data.mode, kwargs["ways"]))
            return original(made, **{**kwargs, "ways": "fast"})  # the slow way of an N1 pair takes 20 seconds

        with mock.patch.object(pairs, "evaluate", spy), mock.patch.object(seal, "verify_permit", common.never):
            for index in (0, 1, 2):
                content, _ = study.compute_pair(index, 100 + index, rehearsal=True)
                self.assertTrue(content["eligible"])
        self.assertEqual(seen, [("N1", "both"), ("N1", "both"), ("N1", "fast")])

    def test_prova_and_yinele_on_three_pairs(self):
        """The whole path with a schedule of three pairs, repeated and compared; then one changed byte is found."""
        with mock.patch.object(study, "N", 3), mock.patch.object(study, "REHEARSAL_BOTH_PAIRS", 0):
            folder = self.folder()
            out, new = folder / "prova", folder / "again"
            code, printed = common.run("prova", "--cikti", out)
            self.assertEqual(code, kosu.OK, printed)
            self.assertRegex(printed.split("\n")[-2], r"MANIFEST\.json [0-9a-f]{64}\Z")
            for path in common.all_files(out):
                self.assertIn(b"PROVA", path.read_bytes(), path.name)
            report = (out / kosu.REPORT).read_text(encoding="utf-8").rstrip("\n").split("\n")
            self.assertIn("PROVA", report[0])
            self.assertIn("PROVA", report[-1])
            self.assertIn("Hüküm yok", "\n".join(report))  # three pairs are outside the table
            code, printed = common.run("yinele", "--cikti", out, "--yeni", new)
            self.assertEqual(code, kosu.OK, printed)
            self.assertEqual(common.records(new), common.records(out))
            path = out / study.RECORDS / study.record_name(1)
            path.write_bytes(path.read_bytes().replace(b'"eligible": true', b'"eligible":  true'))
            code, printed = common.run("yinele", "--cikti", out, "--yeni", folder / "third")
            self.assertEqual(code, kosu.DIFFERS, printed)
            self.assertIn("cift_0001.json", printed)
            written = [n for n in (kosu.RESULT_JSON, kosu.REPORT, kosu.LISTING) if (folder / "third" / n).exists()]
            self.assertEqual(written, [])
            code, printed = common.run("yinele", "--cikti", out, "--yeni", new)  # it holds a result already
            self.assertEqual(code, kosu.REFUSED, printed)


if __name__ == "__main__":
    unittest.main()
