"""v0.5 stage 2: the frozen F3 comparison script on hand-built run and agent outputs, and its field-to-class map (T-2,
interpretation, none; PREREG 6.1)."""

import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from audit.v05.f3 import compare as CMP

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "audit" / "v05" / "f3" / "OUTPUT_SCHEMA.json").read_text(encoding="utf-8"))


def outcome(o="HOLDS"):
    return {"n": 150, "n_bands": 3, "band_sizes": [50, 50, 50], "defined": True, "errors": ["1/4", "1/5", "1/8"], "outcome": o}


def system():
    return {"statements": {"c0(e00)": {"value": "T", "degree": "0.7", "derived": False, "band": 2, "correct": True},
                           "r0(e00,e01)": {"value": "F", "degree": "0.5", "derived": True, "band": 0, "correct": False}},
            "t2": outcome(), "arms": {k: outcome() for k in ("D", "L", "B2", "B5", "Z")}}


def world_doc(seed):
    src = {"s0": {"n_s": 10, "c_s": 2, "d_s": "3/4"}, "s1": {"n_s": 12, "c_s": 0, "d_s": "13/14"}}
    return {"world_seed": seed, "sources": copy.deepcopy(src), "sources_c": copy.deepcopy(src), "learned": system(), "given": system(),
            "learned_c": {"t2": outcome()}, "nt2": outcome("FAILS"), "spearman": 0.5,
            "arm_s": {"outcomes": ["HOLDS"] * 12 + ["FAILS"] * 6 + ["UNDEFINED"] * 2, "h": "3/5"},
            "arm_o": outcome(), "flat_profile": {"learned": "0.8050343950591301", "given": None}}


def arm_row():
    return {"n_holds": 45, "n_fails": 5, "n_undefined": 0, "n_defined": 50, "wilson_lower": "0.790", "holds": False}


def table():
    return {"t2": {"verdict": "FAILS", "n_holds": 45, "n_fails": 5, "n_undefined": 0, "n_defined": 50, "wilson_lower": "0.790",
                   "first_failing_world": 1003},
            "arms": {"R": arm_row(), "C": arm_row(), "U": arm_row(), "O": arm_row()},
            "nt2": {"n_defined_t2": 50, "n_nt2_holds_on_t2_defined": 3, "n_both_hold": 2},
            "pooled": {"learned": [{"n": 100, "wrong": 25, "error": "1/4"}] * 3, "given": [{"n": 100, "wrong": 20, "error": "1/5"}] * 3},
            "flat": {"learned": {"n_defined": 50, "n_holds": 45, "sum_p": "38.5", "q95": 43, "n_statements": 5000, "n_wrong": 400,
                                 "pooled_error": "2/25"},
                     "given": {"n_defined": 50, "n_holds": 44, "sum_p": "38.25", "q95": 43, "n_statements": 5000, "n_wrong": 380,
                               "pooled_error": "19/250"}},
            "s": {"n_defined_t2": 50, "n_holds": 45, "sum_h": "76/3", "sum_u": 3, "p_at_least": "0.0123"},
            "spearman": {"median": 0.5, "n_defined": 48, "n_positive": 40, "n_undefined": 2}}


class CompareBase(unittest.TestCase):
    seeds = ("1001", "1002")

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="v05s2_cmp_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.run_dir, self.agent = self.tmp / "run", self.tmp / "agent"
        self.run_dir.mkdir()
        self.agent.mkdir()
        worlds = {s: {**world_doc(int(s)), "controls": {"F1": {"ok": True, "detail": ""}}, "draw": i, "counts": {"learned": [[1, 0]]}}
                  for i, s in enumerate(self.seeds)}
        self.write(self.run_dir / "PER_WORLD.json", {"core_sha256": "x", "worlds": worlds})
        self.write(self.run_dir / "VERDICTS.json", {"core_sha256": "x", "verdict_table": table(), "report": {}})
        for s in self.seeds:
            self.write(self.agent / f"{s}.json", world_doc(int(s)))
        self.write(self.agent / "verdict_table.json", table())

    @staticmethod
    def write(path, doc):
        path.write_text(json.dumps(doc), encoding="utf-8")

    def agent_doc(self, seed="1001"):
        return json.loads((self.agent / f"{seed}.json").read_text(encoding="utf-8"))

    def edit_world(self, fn, seed="1001"):
        doc = self.agent_doc(seed)
        fn(doc)
        self.write(self.agent / f"{seed}.json", doc)

    def edit_table(self, fn):
        doc = json.loads((self.agent / "verdict_table.json").read_text(encoding="utf-8"))
        fn(doc)
        self.write(self.agent / "verdict_table.json", doc)

    def compare(self):
        return CMP.compare_dirs(self.run_dir, self.agent)

    def only(self, res):
        self.assertEqual(len(res["disagreements"]), 1, res["disagreements"])
        return res["disagreements"][0]


class MatchingTests(CompareBase):
    def test_matching_outputs_have_no_disagreement(self):
        res = self.compare()
        self.assertTrue(res["all_equal"])
        self.assertEqual((res["n_disagreements"], res["n_worlds_run"], res["n_worlds_agent"]), (0, 2, 2))
        self.assertEqual(res["affected_tests"], [])

    def test_fields_the_schema_does_not_list_are_not_compared(self):
        # the run's per-world document has controls, draw and counts; the agent never writes them
        self.assertTrue(self.compare()["all_equal"])

    def test_the_command_line(self):
        out = self.tmp / "o.json"
        self.assertEqual(CMP.main([str(self.run_dir), str(self.agent), "-o", str(out)]), 0)
        self.assertTrue(json.loads(out.read_text(encoding="utf-8"))["all_equal"])
        self.edit_world(lambda d: d["sources"]["s0"].update(c_s=3))
        self.assertEqual(CMP.main([str(self.run_dir), str(self.agent), "-o", str(out)]), 1)
        self.assertEqual(CMP.main([str(self.run_dir), str(self.tmp / "nowhere")]), 2)
        default = self.run_dir / "F3_COMPARE.json"
        self.assertEqual(CMP.main([str(self.run_dir), str(self.agent)]), 1)
        self.assertTrue(default.exists())


class FieldToTestMap(CompareBase):
    def check(self, fn, field, tests, seed="1001"):
        self.edit_world(fn, seed)
        d = self.only(self.compare())
        self.assertEqual((d["field"], d["affected_tests"], d["affects_verdict"], d["affects_interpretation"]),
                         (field, tests, "T-2" in tests, "interpretation" in tests))
        return d

    def test_every_field_that_feeds_t2_maps_to_t2(self):
        self.check(lambda d: d["sources"]["s1"].update(d_s="1/2"), "sources/s1/d_s", ["T-2"])
        self.edit_world(lambda d: d["sources"]["s1"].update(d_s="13/14"))
        self.check(lambda d: d["sources"]["s1"].update(n_s=11), "sources/s1/n_s", ["T-2"])
        self.edit_world(lambda d: d["sources"]["s1"].update(n_s=12))
        self.check(lambda d: d["learned"]["statements"]["c0(e00)"].update(degree="0.71"), "learned/statements/c0(e00)/degree", ["T-2"])
        self.edit_world(lambda d: d["learned"]["statements"]["c0(e00)"].update(degree="0.7"))
        self.check(lambda d: d["learned"]["statements"]["c0(e00)"].update(band=1), "learned/statements/c0(e00)/band", ["T-2"])
        self.edit_world(lambda d: d["learned"]["statements"]["c0(e00)"].update(band=2))
        self.check(lambda d: d["learned"]["statements"]["c0(e00)"].update(correct=False), "learned/statements/c0(e00)/correct", ["T-2"])
        self.edit_world(lambda d: d["learned"]["statements"]["c0(e00)"].update(correct=True))
        self.check(lambda d: d["learned"]["t2"]["errors"].__setitem__(2, "1/4"), "learned/t2/errors/2", ["T-2"])
        self.edit_world(lambda d: d["learned"]["t2"]["errors"].__setitem__(2, "1/8"))
        self.check(lambda d: d["learned"]["t2"].update(outcome="FAILS"), "learned/t2/outcome", ["T-2"])
        self.edit_world(lambda d: d["learned"]["t2"].update(outcome="HOLDS"))
        self.check(lambda d: d["learned"]["t2"]["band_sizes"].__setitem__(0, 49), "learned/t2/band_sizes/0", ["T-2"])
        self.edit_world(lambda d: d["learned"]["t2"]["band_sizes"].__setitem__(0, 50))
        self.check(lambda d: d["learned"]["statements"].pop("r0(e00,e01)"), "learned/statements/r0(e00,e01)", ["T-2"])
        self.edit_world(lambda d: d["learned"]["statements"].update({"r0(e00,e01)": system()["statements"]["r0(e00,e01)"]}))
        self.check(lambda d: d["nt2"].update(outcome="HOLDS"), "nt2/outcome", ["T-2"])  # it feeds the qualifier of a HOLDS verdict
        self.edit_world(lambda d: d["nt2"].update(outcome="FAILS"))
        self.check(lambda d: d.update(world_seed=7), "world_seed", ["T-2"])

    def test_the_interpretation_fields(self):
        # R: the given system's statements and t2
        self.check(lambda d: d["given"]["t2"].update(outcome="FAILS"), "given/t2/outcome", ["interpretation"])  # arm R
        self.edit_world(lambda d: d["given"]["t2"].update(outcome="HOLDS"))
        self.check(lambda d: d["given"]["statements"]["c0(e00)"].update(degree="0.9"), "given/statements/c0(e00)/degree",
                   ["interpretation"])
        self.edit_world(lambda d: d["given"]["statements"]["c0(e00)"].update(degree="0.7"))
        # arm S, the flat-profile benchmark
        self.check(lambda d: d["arm_s"]["outcomes"].__setitem__(0, "FAILS"), "arm_s/outcomes/0", ["interpretation"])
        self.edit_world(lambda d: d["arm_s"]["outcomes"].__setitem__(0, "HOLDS"))
        self.check(lambda d: d["arm_s"].update(h="2/5"), "arm_s/h", ["interpretation"])
        self.edit_world(lambda d: d["arm_s"].update(h="3/5"))
        self.check(lambda d: d["arm_s"]["outcomes"].pop(), "arm_s/outcomes (length)", ["interpretation"])
        self.edit_world(lambda d: d["arm_s"]["outcomes"].append("UNDEFINED"))
        self.check(lambda d: d["flat_profile"].update(learned="0.805034395059130"), "flat_profile/learned", ["interpretation"])
        self.edit_world(lambda d: d["flat_profile"].update(learned="0.8050343950591301"))
        self.check(lambda d: d["flat_profile"].update(given="0.5"), "flat_profile/given", ["interpretation"])  # null against a value
        self.edit_world(lambda d: d["flat_profile"].update(given=None))
        self.check(lambda d: d.pop("arm_s"), "arm_s", ["interpretation"])
        self.edit_world(lambda d: d.update(arm_s={"outcomes": ["HOLDS"] * 12 + ["FAILS"] * 6 + ["UNDEFINED"] * 2, "h": "3/5"}))
        self.check(lambda d: d.pop("flat_profile"), "flat_profile", ["interpretation"])
        self.edit_world(lambda d: d.update(flat_profile={"learned": "0.8050343950591301", "given": None}))
        self.check(lambda d: d.pop("given"), "given", ["interpretation"])
        self.edit_world(lambda d: d.update(given=system()))
        # the table: R, the flat block and the S block
        for edit, field in ((lambda t: t["arms"]["R"].update(n_holds=44), "arms/R/n_holds"),
                            (lambda t: t["flat"]["learned"].update(q95=44), "flat/learned/q95"),
                            (lambda t: t["flat"]["given"].update(sum_p="38.0"), "flat/given/sum_p"),
                            (lambda t: t["s"].update(p_at_least="0.0124"), "s/p_at_least"),
                            (lambda t: t["s"].update(sum_h="25/1"), "s/sum_h"),
                            (lambda t: t["s"].update(sum_u=4), "s/sum_u")):
            saved = json.loads((self.agent / "verdict_table.json").read_text(encoding="utf-8"))
            self.edit_table(edit)
            d = self.only(self.compare())
            self.assertEqual((d["field"], d["affected_tests"]), (field, ["interpretation"]))
            self.write(self.agent / "verdict_table.json", saved)
        self.assertTrue(self.compare()["all_equal"])
        self.edit_table(lambda t: t.pop("flat"))
        d = self.only(self.compare())
        self.assertEqual((d["field"], d["affected_tests"]), ("verdict_table/flat", ["interpretation"]))

    def test_arm_spearman_and_pooled_fields_map_to_none(self):
        self.check(lambda d: d["learned"]["arms"]["D"].update(outcome="FAILS"), "learned/arms/D/outcome", [])
        self.edit_world(lambda d: d["learned"]["arms"]["D"].update(outcome="HOLDS"))
        self.check(lambda d: d["learned"]["arms"]["B5"]["errors"].__setitem__(0, "1/3"), "learned/arms/B5/errors/0", [])
        self.edit_world(lambda d: d["learned"]["arms"]["B5"]["errors"].__setitem__(0, "1/4"))
        self.check(lambda d: d["given"]["arms"]["Z"].update(outcome="FAILS"), "given/arms/Z/outcome", [])  # the given system's other arms
        self.edit_world(lambda d: d["given"]["arms"]["Z"].update(outcome="HOLDS"))
        self.check(lambda d: d["arm_o"].update(outcome="FAILS"), "arm_o/outcome", [])  # arm O
        self.edit_world(lambda d: d["arm_o"].update(outcome="HOLDS"))
        self.check(lambda d: d["sources_c"]["s0"].update(d_s="1/2"), "sources_c/s0/d_s", [])  # arm C
        self.edit_world(lambda d: d["sources_c"]["s0"].update(d_s="3/4"))
        self.check(lambda d: d["learned_c"]["t2"].update(outcome="FAILS"), "learned_c/t2/outcome", [])
        self.edit_world(lambda d: d["learned_c"]["t2"].update(outcome="HOLDS"))
        self.check(lambda d: d.update(spearman=0.6), "spearman", [])
        self.edit_world(lambda d: d.update(spearman=0.5))
        for name in ("C", "U", "O"):  # the other arms of the table
            self.edit_table(lambda t: t["arms"][name].update(n_holds=44))
            self.assertEqual(self.only(self.compare())["affected_tests"], [], name)
            self.edit_table(lambda t: t["arms"][name].update(n_holds=45))
        self.edit_table(lambda t: t["pooled"]["given"][1].update(wrong=21))
        d = self.only(self.compare())
        self.assertEqual((d["field"], d["affected_tests"]), ("pooled/given/1/wrong", []))
        self.edit_table(lambda t: t["pooled"]["given"][1].update(wrong=20))
        self.edit_table(lambda t: t["spearman"].update(n_positive=39))
        self.assertEqual(self.only(self.compare())["affected_tests"], [])

    def test_the_verdict_table_blocks(self):
        for edit, field, tests in (
            (lambda t: t["t2"].update(verdict="HOLDS"), "t2/verdict", ["T-2"]),
            (lambda t: t["t2"].update(first_failing_world=1004), "t2/first_failing_world", ["T-2"]),
            (lambda t: t["t2"].update(wilson_lower="0.791"), "t2/wilson_lower", ["T-2"]),
            (lambda t: t["nt2"].update(n_both_hold=3), "nt2/n_both_hold", ["T-2"]),
            (lambda t: t["nt2"].update(n_defined_t2=49), "nt2/n_defined_t2", ["T-2"]),
        ):
            saved = json.loads((self.agent / "verdict_table.json").read_text(encoding="utf-8"))
            self.edit_table(edit)
            d = self.only(self.compare())
            self.assertEqual((d["field"], d["affected_tests"]), (field, tests))
            self.write(self.agent / "verdict_table.json", saved)
        self.assertTrue(self.compare()["all_equal"])

    def test_a_missing_or_extra_world_a_missing_table_and_unreadable_files_map_to_t2(self):
        both = ["T-2", "interpretation"]
        (self.agent / "1002.json").unlink()
        d = self.only(self.compare())
        self.assertEqual((d["field"], d["affected_tests"]), ("world file", both))
        self.write(self.agent / "1002.json", world_doc(1002))
        self.write(self.agent / "1003.json", world_doc(1003))
        d = self.only(self.compare())
        self.assertEqual((d["field"], d["run"], d["agent"], d["affected_tests"]), ("world file", "<missing>", "present", both))
        (self.agent / "1003.json").unlink()
        (self.agent / "verdict_table.json").unlink()
        d = self.only(self.compare())
        self.assertEqual((d["field"], d["affected_tests"]), ("verdict_table.json", both))
        self.write(self.agent / "verdict_table.json", table())
        (self.agent / "1001.json").write_text("{not json", encoding="utf-8")
        d = self.only(self.compare())
        self.assertEqual((d["field"], d["affected_tests"]), ("world document", both))
        (self.agent / "1001.json").write_text("[]", encoding="utf-8")
        self.assertEqual(self.compare()["disagreements"][0]["affected_tests"], both)
        self.write(self.agent / "verdict_table.json", [])
        self.assertIn(both, [d["affected_tests"] for d in self.compare()["disagreements"] if d["field"] == "verdict_table"])

    def test_missing_and_extra_fields(self):
        self.check(lambda d: d.update(extra=1), "extra field extra", [])
        self.edit_world(lambda d: d.pop("extra"))
        self.check(lambda d: d.pop("nt2"), "nt2", ["T-2"])
        self.edit_world(lambda d: d.update(nt2=outcome("FAILS")))
        self.check(lambda d: d.pop("spearman"), "spearman", [])
        self.edit_world(lambda d: d.update(spearman=0.5))
        self.check(lambda d: d.pop("arm_o"), "arm_o", [])
        self.edit_world(lambda d: d.update(arm_o=outcome()))
        self.check(lambda d: d["learned"].update(extra=1), "learned/extra", [])
        self.edit_world(lambda d: d["learned"].pop("extra"))
        self.check(lambda d: d["sources"].update(s2={"n_s": 1, "c_s": 0, "d_s": "2/3"}), "sources/s2", ["T-2"])
        self.edit_world(lambda d: d["sources"].pop("s2"))
        self.edit_table(lambda t: t.update(extra=1))
        d = self.only(self.compare())
        self.assertEqual((d["field"], d["affected_tests"]), ("verdict_table extra field extra", []))

    def test_a_list_of_another_length_and_a_value_of_another_type(self):
        self.check(lambda d: d["learned"]["t2"]["errors"].pop(), "learned/t2/errors (length)", ["T-2"])
        self.edit_world(lambda d: d["learned"]["t2"].update(errors=["1/4", "1/5", "1/8"]))
        self.check(lambda d: d["sources"]["s0"].update(c_s="2"), "sources/s0/c_s", ["T-2"])  # a string is not the integer 2
        self.edit_world(lambda d: d["sources"]["s0"].update(c_s=2))
        self.check(lambda d: d["learned"]["t2"].update(defined=1), "learned/t2/defined", ["T-2"])  # 1 is not True
        self.edit_world(lambda d: d["learned"]["t2"].update(defined=True))
        self.check(lambda d: d["learned"]["t2"].update(errors=None), "learned/t2/errors", ["T-2"])

    def test_a_float_degree_is_compared_as_its_repr_string(self):
        self.check(lambda d: d["learned"]["statements"]["c0(e00)"].update(degree="0.7000000000000001"),
                   "learned/statements/c0(e00)/degree", ["T-2"])


class SpearmanTolerance(CompareBase):
    def test_a_difference_within_1e_9_is_equal_and_beyond_it_is_not(self):
        self.edit_world(lambda d: d.update(spearman=0.5 + 5e-10))
        self.assertTrue(self.compare()["all_equal"])
        self.edit_world(lambda d: d.update(spearman=0.5 + 2e-9))
        self.assertEqual(self.only(self.compare())["field"], "spearman")

    def test_null_equals_null_only(self):
        for path in (self.run_dir / "PER_WORLD.json",):
            doc = json.loads(path.read_text(encoding="utf-8"))
            doc["worlds"]["1001"]["spearman"] = None
            self.write(path, doc)
        self.assertEqual(self.only(self.compare())["field"], "spearman")
        self.edit_world(lambda d: d.update(spearman=None))
        self.assertTrue(self.compare()["all_equal"])
        self.edit_world(lambda d: d.update(spearman=True))  # a boolean is not a number
        self.assertEqual(self.only(self.compare())["field"], "spearman")

    def test_the_median_of_the_table_has_the_same_tolerance(self):
        self.edit_table(lambda t: t["spearman"].update(median=0.5 + 1e-10))
        self.assertTrue(self.compare()["all_equal"])
        self.edit_table(lambda t: t["spearman"].update(median=0.6))
        d = self.only(self.compare())
        self.assertEqual((d["field"], d["affected_tests"]), ("spearman/median", []))
        self.edit_table(lambda t: t["spearman"].update(median=None))
        self.assertEqual(self.only(self.compare())["field"], "spearman/median")

    def test_counts_are_never_tolerated(self):
        self.edit_table(lambda t: t["spearman"].update(n_defined=49))
        self.assertEqual(self.only(self.compare())["field"], "spearman/n_defined")


class CountsAndSchema(CompareBase):
    def test_the_summary_counts_per_affected_test(self):
        self.edit_world(lambda d: d["sources"]["s0"].update(c_s=3))
        self.edit_world(lambda d: d.update(spearman=0.9), "1002")
        self.edit_world(lambda d: d["arm_s"].update(h="1/5"), "1002")
        res = self.compare()
        self.assertEqual((res["n_disagreements"], res["n_affecting_verdict"], res["n_affecting_interpretation"]), (3, 1, 1))
        self.assertEqual(res["affected_tests"], ["T-2", "interpretation"])
        self.assertEqual(res["n_disagreements_by_affected_test"], {"T-2": 1, "interpretation": 1})

    def test_the_schema_and_the_script_name_the_same_fields(self):
        self.assertEqual(sorted(SCHEMA["per_world_file"]["required"]), sorted(CMP.WORLD_FIELDS))
        self.assertEqual(sorted(SCHEMA["verdict_table_file"]["required"]), sorted(CMP.TABLE_FIELDS))
        self.assertEqual(sorted(SCHEMA["per_world_file"]["properties"]), sorted(CMP.WORLD_FIELDS))
        self.assertEqual(sorted(SCHEMA["verdict_table_file"]["properties"]), sorted(CMP.TABLE_FIELDS))
        self.assertEqual(sorted(SCHEMA["per_world_file"]["properties"]["learned"]["properties"]), sorted(CMP.LEARNED_MAP))

    def test_the_map_is_the_prereg_map(self):
        # PREREG 6.1: every field feeding T-2 -> T-2; R, the flat-profile benchmark and S -> interpretation; the rest -> none
        self.assertEqual(CMP.WORLD_MAP["sources"], ("T-2",))
        self.assertEqual(CMP.LEARNED_MAP, {"statements": ("T-2",), "t2": ("T-2",), "arms": ()})
        self.assertEqual(CMP.GIVEN_MAP, {"statements": ("interpretation",), "t2": ("interpretation",), "arms": ()})
        for key in ("learned_c", "sources_c", "spearman", "arm_o"):
            self.assertEqual(CMP.WORLD_MAP[key], ())
        for key in ("arm_s", "flat_profile"):
            self.assertEqual(CMP.WORLD_MAP[key], ("interpretation",))
        self.assertEqual(CMP.TABLE_MAP["arms"], ())
        self.assertEqual(CMP.TABLE_ARMS_MAP, {"R": ("interpretation",)})
        self.assertEqual(CMP.TABLE_MAP["pooled"], ())
        self.assertEqual(CMP.TABLE_MAP["spearman"], ())
        self.assertEqual(CMP.TABLE_MAP["t2"], ("T-2",))
        self.assertEqual(CMP.TABLE_MAP["flat"], ("interpretation",))
        self.assertEqual(CMP.TABLE_MAP["s"], ("interpretation",))
        self.assertEqual(CMP.TESTS, ("T-2", "interpretation"))

    def test_every_schema_field_has_a_class(self):
        # every path the schema names resolves to a class (a tuple of classes, possibly empty), none to an unknown one
        for key in CMP.WORLD_FIELDS:
            self.assertTrue(set(CMP.tests_for_world_path((key,))) <= set(CMP.TESTS), key)
        for key in CMP.TABLE_FIELDS:
            self.assertTrue(set(CMP.tests_for_table_path((key,))) <= set(CMP.TESTS), key)
        self.assertEqual(CMP.tests_for_world_path(()), CMP.TESTS)
        self.assertEqual(CMP.tests_for_table_path(("arms", "O")), ())
        self.assertEqual(CMP.tests_for_table_path(("arms", "R")), ("interpretation",))


if __name__ == "__main__":
    unittest.main()
