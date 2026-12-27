"""The inside of a record, publication against a stop, the count of the pairs, the whole plan, and the general way on an
ineligible pair: each with a case that passes and cases that do not."""

from __future__ import annotations

import contextlib
import copy
import json
import shutil
import unittest
from fractions import Fraction
from unittest import mock

from araclar import kosu
from evaluation import pair as pairs
from evaluation import scoring, seal, study
from tests import test_ev2_common as hand
from tests import test_ev5_common as common

RESULTS = (kosu.RESULT_JSON, kosu.REPORT, kosu.LISTING)
INCONSISTENT = "a pair record is inconsistent"


def written(out) -> list:
    return [name for name in RESULTS if (out / name).exists()]


def whole_record(i: int) -> dict:
    return {"tur": "cift", "mod": "PROVA", "kosu": "k", "code_sha256": "c", "index": i, "seed": "1",
            **copy.deepcopy(common.content_of(i))}


def put(record: dict, path: tuple, value) -> dict:
    target = record
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return record


def bump(record: dict, *path) -> dict:
    """One value of a record made another."""
    target = record
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = str(Fraction(target[path[-1]]) + Fraction(1, 1000))
    return record


CHANGES = {  # name: the change of the eligible record 3
    **{f"G of {arm}": lambda r, arm=arm: bump(r, "G", arm) for arm in common.ARMS_G},
    "C2": lambda r: bump(r, "C2"),
    "C4": lambda r: bump(r, "C4"),
    "K alone": lambda r: bump(r, "K"),
    "a part of Delta of rules": lambda r: bump(r, "delta", "rules", "delta_or"),
    "a part of Delta of r": lambda r: bump(r, "delta", "r", "delta_d"),
    "Delta": lambda r: bump(r, "delta", "rules", "Delta"),
    "M of rules": lambda r: bump(r, "M", "rules"),
    "M of equal": lambda r: bump(r, "M", "equal"),
    "M of r": lambda r: bump(r, "M", "r"),
    "an AUC": lambda r: bump(r, "auc", "equal", "OR"),
    "a degree": lambda r: put(r, ("degrees", "no_class", "s0"), "99/100"),
    "an accuracy": lambda r: bump(r, "accuracies", "s0"),
    "eligible flipped": lambda r: put(r, ("eligible",), False),
    "ineligible by its fields, eligible by its counts": lambda r: put(
        {k: v for k, v in r.items() if k not in study._VALUE_FIELDS}, ("eligible",), False),
    "eligible by its fields, ineligible by its counts": lambda r: put(r, ("counts", "D"), [0, 2]),
    "a field more": lambda r: put(r, ("more",), 1),
    "a field less": lambda r: {k: v for k, v in r.items() if k != "K"},
    "a field more inside": lambda r: put(r, ("delta", "r", "more"), "1"),
    "an arm less": lambda r: put(r, ("degrees",), {k: v for k, v in r["degrees"].items() if k != "equal"}),
    "a number where a string belongs": lambda r: put(r, ("C2",), 0.5),
    "not a fraction": lambda r: put(r, ("C2",), "half"),
    "a table hash less": lambda r: put(r, ("tables_sha256", "A"), {}),
    "a count that is no count": lambda r: put(r, ("counts", "OC"), [1, -1]),
}


class Records(common.Guarded):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.whole = common.write_records(common.rehearsal_folder(cls.base, "whole"))

    def copied(self, index: int, change):
        out = self.folder() / "set"
        shutil.copytree(self.whole, out)
        path = out / study.RECORDS / study.record_name(index)
        path.write_bytes(study.to_bytes(change(json.loads(path.read_text(encoding="utf-8")))))
        return out, path

    def test_sound_records_pass(self):
        for i in (*range(30), *common.DROPPED):
            study.check_record(whole_record(i), i)

    def test_records_of_computed_pairs_pass(self):
        permit = seal.verify_permit(common.write_manifest(self.folder()))
        with common.hand_made() as used:
            used.ineligible = frozenset({6})
            contents = [study.compute_pair(i, seed, rehearsal=False, permit=permit)[0] for i, seed in ((0, 5), (1, 6))]
        contents.append(study.compute_pair(2, 100, rehearsal=True)[0])
        self.assertEqual([c["eligible"] for c in contents], [True, False, True])
        for content in contents:
            study.check_record({"tur": "cift", "mod": "PROVA", "kosu": "k", "code_sha256": "c", **content},
                               content["index"])

    def test_each_changed_value_stops(self):
        for name, change in CHANGES.items():
            with self.subTest(change=name):
                with self.assertRaises(study.StudyStop) as caught:
                    study.check_record(change(whole_record(3)), 3)
                self.assertEqual((caught.exception.reason, caught.exception.index, caught.exception.step),
                                 (INCONSISTENT, 3, "records"))

    def test_an_ineligible_record_made_eligible_stops(self):
        for i in common.DROPPED:
            with self.assertRaises(study.StudyStop):
                study.check_record(put(whole_record(i), ("eligible",), True), i)

    def check_stop(self, out, index: int):
        found = common.stop_of(out)
        self.assertEqual((found["reason"], found["pair"], found["step"]), (INCONSISTENT, index, "records"))
        self.assertEqual(written(out), [])

    def test_k_changed_alone_stops_the_merge(self):
        out, _ = self.copied(3, CHANGES["K alone"])
        code, printed = common.run("birlestir", "--cikti", out)
        self.assertEqual(code, kosu.STOPPED, printed)
        self.check_stop(out, 3)

    def test_at_resume_the_run_stops_and_the_record_stays(self):
        for name, index in (("K alone", 3), ("eligible flipped", 4), ("a field more", 5)):
            with self.subTest(change=name):
                out, path = self.copied(index, CHANGES[name])
                before = path.read_bytes()
                with mock.patch.object(study, "compute_pair", common.never):
                    code, printed = common.run("parca", "--cikti", out, "--cift", f"{index}:{index + 1}")
                self.assertEqual(code, kosu.STOPPED, printed)
                self.assertEqual(path.read_bytes(), before)
                self.check_stop(out, index)

    def test_at_resume_a_sound_record_is_kept(self):
        out = self.folder() / "set"
        shutil.copytree(self.whole, out)
        with mock.patch.object(study, "compute_pair", common.never):
            code, printed = common.run("parca", "--cikti", out, "--cift", "0:20")
        self.assertEqual(code, kosu.OK, printed)
        self.assertFalse((out / study.STOP).exists())


class Publication(common.Guarded):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.whole = common.write_records(common.rehearsal_folder(cls.base, "whole"))

    def copied(self):
        out = self.folder() / "set"
        shutil.copytree(self.whole, out)
        return out

    def mark(self, out):
        study.write_stop(out, "PROVA", study.StudyStop("another worker", 9, "tables"))

    def test_a_stop_between_reading_and_writing(self):
        out, original = self.copied(), kosu.outputs

        def outputs(plan, records):
            made = original(plan, records)
            self.mark(out)
            return made

        with mock.patch.object(kosu, "outputs", outputs):
            code, printed = common.run("birlestir", "--cikti", out)
        self.assertEqual((code, printed), (kosu.STOPPED, f"stopped: {out / study.STOP}\n"))
        self.assertEqual(written(out), [])

    def test_a_stop_while_the_last_file_is_written(self):
        out, original = self.copied(), kosu._write

        def write(path, data):
            original(path, data)
            if path.name == kosu.LISTING:
                self.mark(out)

        with mock.patch.object(kosu, "_write", write):
            code, printed = common.run("birlestir", "--cikti", out)
        self.assertEqual((code, printed), (kosu.STOPPED, f"stopped: {out / study.STOP}\n"))  # no path and hash

    def three_pairs(self):
        """Patches under which a whole rehearsal has three pairs, all by the fast ways."""
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(mock.patch.object(study, "N", 3))
        stack.enter_context(mock.patch.object(study, "REHEARSAL_BOTH_PAIRS", 0))
        folder = self.folder()
        out = folder / "prova"
        code, printed = common.run("prova", "--cikti", out)
        self.assertEqual(code, kosu.OK, printed)
        return folder, out

    def test_yinele_with_a_difference_writes_nothing(self):
        folder, out = self.three_pairs()
        for n, name in enumerate((kosu.REPORT, kosu.RESULT_JSON, f"{study.RECORDS}/{study.record_name(0)}")):
            with self.subTest(changed=name):
                path = out / name
                before = path.read_bytes()
                path.write_bytes(before + b"\n")
                new = folder / f"again{n}"
                code, printed = common.run("yinele", "--cikti", out, "--yeni", new)
                self.assertEqual(code, kosu.DIFFERS, printed)
                self.assertIn(str(new / name), printed)
                self.assertEqual(written(new), [])
                self.assertEqual(len(common.records(new)), 3)
                path.write_bytes(before)

    def test_yinele_writes_what_it_found_the_same(self):
        folder, out = self.three_pairs()
        code, printed = common.run("yinele", "--cikti", out, "--yeni", folder / "again")
        self.assertEqual(code, kosu.OK, printed)
        self.assertEqual(written(folder / "again"), list(RESULTS))

    def test_a_stop_during_yinele(self):
        folder, out = self.three_pairs()
        new, original = folder / "again", kosu.outputs

        def outputs(plan, records):
            made = original(plan, records)
            self.mark(new)
            return made

        with mock.patch.object(kosu, "outputs", outputs):
            code, printed = common.run("yinele", "--cikti", out, "--yeni", new)
        self.assertEqual(code, kosu.STOPPED, printed)
        self.assertEqual(written(new), [])


class Count(common.Guarded):
    def test_outputs_needs_the_n_pairs(self):
        out = common.write_records(common.rehearsal_folder(self.folder()))
        plan = kosu.Run(out).plan
        found = [common.record(out, i) for i in range(1000)]
        kosu.outputs(plan, found)
        for wrong_plan, records in ((plan, found[:-1]), (plan, [*found, found[0]]), ({**plan, "N": 999}, found),
                                    ({**plan, "N": 1001}, [*found, found[0]][:1000])):
            with self.assertRaises(kosu.Refused):
                kosu.outputs(wrong_plan, records)


class Plan(common.Guarded):
    def test_the_plan_as_it_was_made_is_accepted(self):
        folder = self.folder()
        for out in (common.prepared(folder), common.rehearsal_folder(folder)):
            self.assertEqual(kosu.Run(out).plan, json.loads((out / kosu.PLAN).read_text(encoding="utf-8")))

    def test_every_other_plan_is_refused(self):
        folder = self.folder()
        for out in (common.prepared(folder), common.rehearsal_folder(folder)):
            path = out / kosu.PLAN
            original = path.read_bytes()
            plan = json.loads(original)
            changed = {
                "N": {**plan, "N": 999}, "N as a float": {**plan, "N": 1000.0}, "g": {**plan, "g": 3},
                "J": {**plan, "J": 56}, "versions": {**plan, "versions": {**plan["versions"], "numpy": "2.4.2"}},
                "code": {**plan, "code_sha256": {**plan["code_sha256"], "evaluation/study.py": "0" * 64}},
                "frozen": {**plan, "frozen_sha256": {**plan["frozen_sha256"], "audit/v06/auc.py": "0" * 64}},
                "a frozen file less": {**plan, "frozen_sha256": dict(list(plan["frozen_sha256"].items())[1:])},
                "seeds": {**plan, "seeds": plan["seeds"][::-1]}, "a seed less": {**plan, "seeds": plan["seeds"][:-1]},
                "a field more": {**plan, "more": 1},
                **{f"no field {key}": {k: v for k, v in plan.items() if k != key} for key in plan},
            }
            for name, other in changed.items():
                with self.subTest(folder=out.name, plan=name):
                    path.write_bytes(study.to_bytes(other))
                    code, printed = common.run("parca", "--cikti", out, "--cift", "0:1")
                    self.assertEqual(code, kosu.REFUSED, printed)
            with self.subTest(folder=out.name, plan="written otherwise"):
                path.write_bytes(json.dumps(plan).encode("utf-8"))
                code, printed = common.run("parca", "--cikti", out, "--cift", "0:1")
                self.assertEqual(code, kosu.REFUSED, printed)
                self.assertIn("its written form", printed)
            path.write_bytes(original)
            self.assertEqual(common.records(out), {})
            self.assertFalse((out / study.STOP).exists())


class Ineligible(common.Guarded):
    """The hand-made ineligible pair: the general way must find what the fast way found."""

    def computed(self, *patches) -> dict:
        permit = seal.verify_permit(common.write_manifest(self.folder()))
        with common.hand_made() as used, contextlib.ExitStack() as stack:
            used.ineligible = frozenset({5})
            for patch in patches:
                stack.enter_context(patch)
            return study.compute_pair(0, 5, rehearsal=False, permit=permit)[0]

    def stops(self, *patches):
        with self.assertRaises(study.StudyStop) as caught:
            self.computed(*patches)
        self.assertEqual((caught.exception.reason, caught.exception.step),
                         ("two ways of computing differ", "eligibility"))

    def other_general(self, change):
        original = scoring.general

        def general(world, degrees):
            out = original(world, degrees)
            change(out)
            return out

        return mock.patch.object(scoring, "general", general)

    def test_the_two_ways_agree(self):
        content = self.computed()
        self.assertFalse(content["eligible"])

    def test_a_claim_the_general_way_does_not_find_stops(self):
        self.stops(self.other_general(lambda claims: claims.pop(next(k for k in claims if k[0] == "OR"))))

    def test_another_component_stops(self):
        def move(claims):
            key = next(k for k in claims if k[0] == "OR")
            claims[("D", *key[1:])] = claims.pop(key)

        self.stops(self.other_general(move))

    def test_a_claim_too_many_stops(self):
        def add(claims):
            key = next(k for k in claims if k[0] == "OR")
            claims[("OC", *key[1:])] = claims[key]

        self.stops(self.other_general(add))

    def test_other_counts_stop(self):
        original = pairs.truth._is_correct
        self.stops(mock.patch.object(pairs.truth, "_is_correct", lambda channel, known: not original(channel, known)))

    def test_no_degree_is_learned_for_it_and_an_eligible_pair_is_not_asked(self):
        seen, original = [], study._check_ineligible

        def spy(made, counts, index):
            seen.append(index)
            return original(made, counts, index)

        permit = seal.verify_permit(common.write_manifest(self.folder()))
        with common.hand_made() as used, mock.patch.object(study, "_check_ineligible", spy):
            used.ineligible = frozenset({5})
            for index, seed in ((0, 5), (1, 6)):
                study.compute_pair(index, seed, rehearsal=False, permit=permit)
        self.assertEqual(seen, [0])
        given = []
        general = scoring.general

        def record_degrees(world, degrees):
            given.append(sorted(set(degrees.values())))
            return general(world, degrees)

        self.computed(mock.patch.object(scoring, "general", record_degrees))
        self.assertEqual(given, [[0.5]])

    def test_the_driver_stops(self):
        out = common.prepared(self.folder())
        with common.hand_made(out), self.other_general(lambda claims: claims.popitem()):
            code, printed = common.run("parca", "--cikti", out, "--cift", "1:2")
        self.assertEqual(code, kosu.STOPPED, printed)
        found = common.stop_of(out)
        self.assertEqual((found["reason"], found["pair"], found["step"]),
                         ("two ways of computing differ", 1, "eligibility"))
        self.assertEqual(common.records(out), {})


class Labels(unittest.TestCase):
    """The labels say what `pair` computes: an independent reading on the hand-made pair."""

    def test_the_parts_are_what_the_labels_say(self):
        world = hand.example_pair().B
        adapted = pairs.as_adapted(world.system_input)
        closed = pairs.forms.build(adapted)
        labels = pairs.truth.labels(world, adapted=adapted, closed=closed)
        parts = pairs._parts(adapted, closed, labels)
        derived = [key for key in labels if key[0] == "D"]
        without_weak = [key for key in derived  # some derivation uses no weak class fact
                        if any(not any(pairs.forms.is_weak(v) for v in values) for _, values in closed.statements[key])]
        self.assertEqual(parts["D_REST"], without_weak)
        self.assertEqual(parts["D_WEAK"], [key for key in derived if key not in without_weak])
        sources = {}
        for report in adapted.reports:
            sources.setdefault((report.polarity, report.atom), set()).add(report.source)
        self.assertEqual(parts["OR_SINGLE"],
                         [key for key in labels if key[0] == "OR" and len(sources[key[1:]]) == 1])
        self.assertEqual(parts["ALL"], list(labels))
        self.assertEqual({key[0] for key in parts["ALL"]}, {"OC", "OR", "D"})


if __name__ == "__main__":
    unittest.main()
