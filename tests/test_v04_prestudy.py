"""Unit tests of the v0.4 pre-study (audit/v04/prestudy.py) on tiny hand-made inputs.

The pure core works on facts, degrees, rules, a vocabulary and a truth function, so each test builds a few constants, a few
rules and a world (a set of true atoms). No real world is generated here, and no outcome is computed anywhere.
"""

import contextlib
import io
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from audit.exact import ExactTaus
from audit.v04 import diagnosis as D
from audit.v04 import prestudy as P
from tesaron.atoms import Atom, build_vocabulary
from tesaron.decoder.datalog import Literal, Rule
from tesaron.degrees import Membership
from tesaron.enums import Channel, ComputationalStatus, EpistemicStatus
from tesaron.meaning import MeaningUnit

POS, NEG = Channel.POS, Channel.NEG
ENTITIES = tuple(f"e{i}" for i in range(5))
VOCAB = build_vocabulary(ENTITIES, 3, 2)


def a(pred, *args):
    return Atom(pred, tuple(args))


def pf(pred, *args):
    return (POS, a(pred, *args))


def nf(pred, *args):
    return (NEG, a(pred, *args))


# A: c1(Y) :- r0(X,Y), c0(X)    B: c1(Y) :- c2(Y)    C: NEG c1(Y) :- r1(X,Y)
RULE_A = Rule("A", Literal("c1", ("Y",)), (Literal("r0", ("X", "Y")), Literal("c0", ("X",))))
RULE_B = Rule("B", Literal("c1", ("Y",)), (Literal("c2", ("Y",)),))
RULE_C = Rule("C", Literal("c1", ("Y",), NEG), (Literal("r1", ("X", "Y")),))
RULES = (RULE_A, RULE_B, RULE_C)


def closure_fn(facts):
    return D.closure_of(facts, RULES, VOCAB)


def unit(atom, pos, neg=0.0, status=EpistemicStatus.OBSERVED):
    return MeaningUnit(atom, Membership(pos), Membership(neg), ("r",), status)


class DegreeTests(unittest.TestCase):
    def test_fact_degrees_take_the_channel_value_above_the_floor(self):
        units = {
            a("c0", "e0"): unit(a("c0", "e0"), 0.9),
            a("c0", "e1"): unit(a("c0", "e1"), 0.4),                     # below the floor: no fact
            a("r0", "e0", "e1"): unit(a("r0", "e0", "e1"), 0.8, 0.6),    # both channels
            a("c1", "e2"): unit(a("c1", "e2"), 0.9, status=ComputationalStatus.NOT_COMPUTED),  # no facts
            a("r0", "e0", "e0"): unit(a("r0", "e0", "e0"), 0.9),         # outside the vocabulary
        }
        self.assertEqual(
            P.fact_degrees(units, VOCAB),
            {pf("c0", "e0"): 0.9, pf("r0", "e0", "e1"): 0.8, nf("r0", "e0", "e1"): 0.6})

    def test_a_degree_equal_to_the_floor_is_admitted(self):
        units = {a("c0", "e0"): unit(a("c0", "e0"), 0.5)}
        self.assertEqual(P.fact_degrees(units, VOCAB), {pf("c0", "e0"): 0.5})


class InconsistencyLevelTests(unittest.TestCase):
    def test_no_conflict_gives_none(self):
        degrees = {pf("c0", "e0"): 0.9, pf("r0", "e0", "e1"): 0.8, nf("c1", "e3"): 0.6}
        self.assertIsNone(P.inconsistency_level(degrees, closure_fn))
        self.assertIsNone(P.inconsistency_level({}, closure_fn))

    def test_encoded_b_gives_the_lower_of_its_two_degrees(self):
        degrees = {pf("r0", "e0", "e1"): 0.8, nf("r0", "e0", "e1"): 0.6, pf("c0", "e2"): 0.9}
        self.assertEqual(P.inconsistency_level(degrees, closure_fn), 0.6)

    def test_derived_conflict_is_at_the_minimum_of_its_premises(self):
        # POS c1(e1) from r0(e0,e1) 0.9 and c0(e0) 0.7; NEG c1(e1) from r1(e2,e1) 0.8: the conflict needs all three
        degrees = {pf("r0", "e0", "e1"): 0.9, pf("c0", "e0"): 0.7, nf("c1", "e4"): 0.55, pf("r1", "e2", "e1"): 0.8}
        self.assertEqual(P.inconsistency_level(degrees, closure_fn), 0.7)

    def test_the_largest_of_several_conflicts_is_taken(self):
        degrees = {pf("r0", "e0", "e1"): 0.6, nf("r0", "e0", "e1"): 0.5, pf("c0", "e2"): 0.9, nf("c0", "e2"): 0.85}
        self.assertEqual(P.inconsistency_level(degrees, closure_fn), 0.85)

    def test_facts_below_the_floor_are_not_in_the_scan(self):
        units = {a("r0", "e0", "e1"): unit(a("r0", "e0", "e1"), 0.8, 0.4)}  # the NEG fact (0.4) is below 0.50
        degrees = P.fact_degrees(units, VOCAB)
        self.assertIsNone(P.inconsistency_level(degrees, closure_fn))


class OutputRuleTests(unittest.TestCase):
    def setUp(self):
        self.degrees = {pf("r0", "e0", "e1"): 0.9, pf("c0", "e0"): 0.7, pf("r1", "e2", "e1"): 0.8, pf("c0", "e3"): 0.95}
        self.inc = P.inconsistency_level(self.degrees, closure_fn)

    def test_inc(self):
        self.assertEqual(self.inc, 0.7)

    def test_above_inc_the_output_is_the_crisp_cut(self):
        for alpha in (0.95, 0.9, 0.8, 0.75):
            self.assertEqual(P.output_facts(self.degrees, self.inc, alpha), P.cut_facts(self.degrees, alpha))

    def test_at_and_below_inc_the_output_is_the_closure_of_the_facts_above_inc(self):
        expected = frozenset({pf("r0", "e0", "e1"), pf("r1", "e2", "e1"), pf("c0", "e3")})
        for alpha in (0.7, 0.65, 0.5):
            facts = P.output_facts(self.degrees, self.inc, alpha)
            self.assertEqual(facts, expected)
            self.assertFalse(P.conflict_atoms(closure_fn(facts)))
        # the crisp cut at those levels does hold the conflict
        self.assertEqual(P.conflict_atoms(closure_fn(P.cut_facts(self.degrees, 0.7))), frozenset({a("c1", "e1")}))

    def test_without_a_conflict_it_is_always_the_crisp_cut(self):
        degrees = {pf("c0", "e0"): 0.9, pf("c0", "e1"): 0.6}
        for alpha in (0.9, 0.6, 0.5):
            self.assertEqual(P.output_facts(degrees, None, alpha), P.cut_facts(degrees, alpha))

    def test_a_conflict_at_the_top_leaves_an_empty_output(self):
        degrees = {pf("c0", "e0"): 0.9, nf("c0", "e0"): 0.9}
        inc = P.inconsistency_level(degrees, closure_fn)
        self.assertEqual(inc, 0.9)
        self.assertEqual(P.output_facts(degrees, inc, 0.5), frozenset())


class FourMetricsTests(unittest.TestCase):
    def setUp(self):
        self.units = {a("c0", "e0"): unit(a("c0", "e0"), 0.9), a("r0", "e0", "e1"): unit(a("r0", "e0", "e1"), 0.6, 0.7)}
        self.truth = lambda x: x in {a("c0", "e0"), a("r0", "e0", "e1"), a("c1", "e1")}
        self.K = sorted(set(self.units) | {a("c1", "e1")})

    def test_a_decided_output(self):
        # alpha 0.65: enc(c0) = T, enc(r0) = F (0.6 < 0.65 <= 0.7); the closure has POS c0 and NEG r0
        m = P.four_metrics({pf("c0", "e0"), nf("r0", "e0", "e1")}, self.units, 0.65, self.K, self.truth)
        self.assertEqual(m, {"fidelity": Fraction(1, 2), "deviation": Fraction(0), "consistency": Fraction(1),
                             "uncertainty": Fraction(1, 3)})

    def test_a_conflict_and_a_derived_atom(self):
        closure = {pf("c0", "e0"), pf("r0", "e0", "e1"), nf("r0", "e0", "e1"), pf("c1", "e1")}
        m = P.four_metrics(closure, self.units, 0.5, self.K, self.truth)  # enc(r0) = B
        self.assertEqual(m, {"fidelity": Fraction(1, 2), "deviation": Fraction(0), "consistency": Fraction(2, 3),
                             "uncertainty": Fraction(0)})

    def test_empty_i_gives_no_fidelity_and_no_deviation_denominator(self):
        m = P.four_metrics(set(), self.units, 0.95, self.K, self.truth)
        self.assertIsNone(m["fidelity"])
        self.assertEqual(m["deviation"], Fraction(0))
        self.assertEqual(m["uncertainty"], Fraction(1))

    def test_distinct_feasible_uncertainty_counts_feasible_points_only(self):
        taus = ExactTaus(Fraction(1, 2), Fraction(1, 10), Fraction(1, 2), Fraction(1, 2))
        pts = [
            {"fidelity": Fraction(1), "deviation": Fraction(0), "consistency": Fraction(1), "uncertainty": Fraction(1, 4)},
            {"fidelity": Fraction(1), "deviation": Fraction(0), "consistency": Fraction(1), "uncertainty": Fraction(1, 4)},
            {"fidelity": Fraction(1), "deviation": Fraction(0), "consistency": Fraction(1), "uncertainty": Fraction(1, 3)},
            {"fidelity": None, "deviation": Fraction(0), "consistency": Fraction(1), "uncertainty": Fraction(1, 5)},
            {"fidelity": Fraction(1), "deviation": Fraction(0), "consistency": Fraction(1), "uncertainty": Fraction(3, 4)},
        ]
        self.assertEqual(P.distinct_feasible_uncertainty(pts, taus), 2)  # 1/4 and 1/3; None fidelity and 3/4 are infeasible


class ExposureTests(unittest.TestCase):
    TRUE = {a("c0", "e0"), a("r0", "e0", "e1"), a("c1", "e1")}

    def run_step(self, new_facts):
        f_hi = frozenset({pf("c0", "e0"), pf("r0", "e0", "e1")})
        f_lo = f_hi | frozenset(new_facts)
        return P.exposure_step(f_lo, f_hi, lambda x: x in self.TRUE, closure_fn)

    def test_a_fact_needed_for_a_conflict_is_exposed_and_an_unrelated_one_is_not(self):
        ex = self.run_step({pf("r1", "e2", "e1"), pf("r1", "e3", "e4")})  # NEG c1(e1) clashes with the derived POS c1(e1)
        self.assertEqual(ex["n_conflict_atoms"], 1)
        self.assertEqual(dict(ex["rows"]), {pf("r1", "e2", "e1"): True, pf("r1", "e3", "e4"): False})

    def test_a_redundant_fact_is_not_exposed_by_itself(self):
        ex = self.run_step({pf("r1", "e2", "e1"), pf("r1", "e4", "e1")})  # two wrong facts derive the same NEG c1(e1)
        self.assertEqual(ex["n_conflict_atoms"], 1)
        self.assertEqual(dict(ex["rows"]), {pf("r1", "e2", "e1"): False, pf("r1", "e4", "e1"): False})

    def test_no_conflict_exposes_nothing(self):
        ex = self.run_step({pf("r1", "e3", "e4")})
        self.assertEqual(ex["n_conflict_atoms"], 0)
        self.assertEqual(ex["rows"], [(pf("r1", "e3", "e4"), False)])

    def test_only_newly_admitted_wrong_facts_are_counted(self):
        # a correct new fact and a wrong fact already admitted at alpha_hi are not in N
        f_hi = frozenset({pf("c0", "e0"), pf("r1", "e2", "e1")})
        f_lo = f_hi | {pf("r0", "e0", "e1")}
        ex = P.exposure_step(f_lo, f_hi, lambda x: x in self.TRUE, closure_fn)
        self.assertEqual(ex["rows"], [])
        self.assertEqual(ex["n_conflict_atoms"], 1)


class CutCountTests(unittest.TestCase):
    TRUE = {a("c0", "e0")}

    def setUp(self):
        self.degrees = {
            pf("c0", "e0"): 0.9,          # correct
            pf("c0", "e1"): 0.6,          # wrong (c0(e1) is false)
            pf("r0", "e2", "e1"): 0.55,   # wrong
            nf("c0", "e0"): 0.5,          # wrong (c0(e0) is true)
            nf("c0", "e2"): 0.5,          # correct
        }
        self.truth = lambda x: x in self.TRUE

    def test_removed_and_admitted_wrong(self):
        c = P.cut_counts(self.degrees, 0.6, self.truth)
        self.assertEqual(c, {"n_admitted": 5, "n_admitted_wrong": 3, "n_removed": 4, "n_removed_wrong": 3,
                             "n_removed_correct": 1})

    def test_no_conflict_removes_nothing(self):
        c = P.cut_counts(self.degrees, None, self.truth)
        self.assertEqual((c["n_removed"], c["n_removed_wrong"], c["n_admitted_wrong"]), (0, 0, 3))

    def test_precision_and_recall_are_pooled_over_worlds(self):
        worlds = [{"cut_050": P.cut_counts(self.degrees, 0.6, self.truth)},
                  {"cut_050": P.cut_counts(self.degrees, 0.55, self.truth)}]  # 4 removed / 3 wrong, 3 removed / 2 wrong
        r4 = P.reading_r4(worlds)
        self.assertEqual((r4["precision"]["num"], r4["precision"]["den"]), (5, 7))
        self.assertEqual((r4["recall"]["num"], r4["recall"]["den"]), (5, 6))
        self.assertEqual(r4["precision"]["exact"], "5/7")
        self.assertEqual(r4["precision"]["float"], 0.7143)
        self.assertEqual(r4["label_precision"], P.LABELS["P-R4"]["ge"])

    def test_precision_below_one_half_is_drowning(self):
        worlds = [{"cut_050": {"n_admitted": 9, "n_admitted_wrong": 2, "n_removed": 5, "n_removed_wrong": 2,
                               "n_removed_correct": 3}}]
        self.assertEqual(P.reading_r4(worlds)["label_precision"], P.LABELS["P-R4"]["lt"])

    def test_no_removal_leaves_precision_undefined(self):
        worlds = [{"cut_050": P.cut_counts(self.degrees, None, self.truth)}]
        r4 = P.reading_r4(worlds)
        self.assertIsNone(r4["precision"])
        self.assertIsNone(r4["label_precision"])
        self.assertEqual((r4["recall"]["num"], r4["recall"]["den"]), (0, 3))


class ReadingTests(unittest.TestCase):
    def test_r1_exposure_share_and_labels(self):
        worlds = [{"exposure": [{"n_N": 3, "n_exposed": 2}, {"n_N": 1, "n_exposed": 0}]},
                  {"exposure": [{"n_N": 0, "n_exposed": 0}]}]
        r1 = P.reading_r1(worlds)
        self.assertEqual((r1["share_exposed"]["num"], r1["share_exposed"]["den"]), (2, 4))
        self.assertEqual(r1["label"], P.LABELS["P-R1"]["ge"])  # exactly one half counts as ">= 0.5"
        worlds[0]["exposure"][0]["n_exposed"] = 1
        self.assertEqual(P.reading_r1(worlds)["label"], P.LABELS["P-R1"]["lt"])
        self.assertIsNone(P.reading_r1([{"exposure": []}])["share_exposed"])

    def test_r2_inc_list_median_quartiles_and_share(self):
        worlds = [{"inc": v} for v in (None, 0.9, 0.7, 0.6, 0.5)]
        r2 = P.reading_r2(worlds)
        self.assertEqual(r2["inc_values"], [0.5, 0.6, 0.7, 0.9])
        self.assertAlmostEqual(r2["median"], 0.65)
        for got, want in zip(r2["quartiles"], (0.575, 0.65, 0.75)):
            self.assertAlmostEqual(got, want)
        self.assertEqual(r2["n_worlds_inc_none"], 1)
        self.assertEqual((r2["share_inc_ge_alpha0"]["num"], r2["share_inc_ge_alpha0"]["den"]), (2, 5))
        self.assertEqual(r2["label"], P.LABELS["P-R2"]["lt"])
        r2 = P.reading_r2([{"inc": 0.7}, {"inc": 0.9}, {"inc": None}, {"inc": 0.8}])  # 3 of 4 are >= 0.70
        self.assertEqual(r2["label"], P.LABELS["P-R2"]["ge"])
        self.assertAlmostEqual(r2["median"], 0.8)

    def test_r2_with_one_value_has_no_quartiles(self):
        r2 = P.reading_r2([{"inc": 0.8}, {"inc": None}])
        self.assertIsNone(r2["quartiles"])
        self.assertEqual(r2["median"], 0.8)
        self.assertIsNone(P.reading_r2([{"inc": None}])["median"])

    def test_r3_labels_by_the_stated_thresholds(self):
        self.assertEqual(P.defined_label(50), P.LABELS["P-R3_defined"]["adequate"])
        self.assertEqual(P.defined_label(30), P.LABELS["P-R3_defined"]["adequate"])
        self.assertEqual(P.defined_label(29), P.LABELS["P-R3_defined"]["low"])
        self.assertEqual(P.defined_label(16), P.LABELS["P-R3_defined"]["low"])
        self.assertEqual(P.defined_label(15), P.LABELS["P-R3_defined"]["insufficient"])
        self.assertEqual(P.defined_label(0), P.LABELS["P-R3_defined"]["insufficient"])

    def test_definedness_counts_and_median_over_all_worlds_zeros_included(self):
        worlds = [{"distinct_feasible_uncertainty": {"conflict_aware": c, "crisp": c + 3}} for c in (0, 0, 1, 2, 2, 3)]
        r = P.reading_definedness(worlds, "conflict_aware")
        self.assertEqual(r["n_t1_defined"], 3)  # 2, 2 and 3
        self.assertEqual(r["median_distinct_feasible_uncertainty"]["exact"], "3/2")  # (1 + 2) / 2
        self.assertEqual(r["label_median"], P.LABELS["P-R3_median"]["single"])
        self.assertEqual(r["label_defined"], P.LABELS["P-R3_defined"]["insufficient"])
        r = P.reading_definedness(worlds, "crisp")
        self.assertEqual(r["n_t1_defined"], 6)
        self.assertEqual(r["median_distinct_feasible_uncertainty"]["exact"], "9/2")
        self.assertEqual(r["label_median"], P.LABELS["P-R3_median"]["more"])


class ForbiddenKeyTests(unittest.TestCase):
    def test_clean_document(self):
        self.assertEqual(P.forbidden_keys({"a": [{"b": 1, "fidelity": "1/2"}], "feasible": True}), [])

    def test_finds_a_forbidden_key_at_any_depth(self):
        doc = {"worlds": [{"levels": [{"crisp": {"metrics": {"New_False": "1/3"}}}]}],
               "x": {"t1_outcome": "HOLDS"}, "y": [[{"n_violating_pairs": 2}]], "z": {"NEW_TRUE": 1}}
        bad = P.forbidden_keys(doc)
        self.assertEqual(len(bad), 4)
        self.assertTrue(any("New_False" in b for b in bad))
        self.assertTrue(any("t1_outcome" in b for b in bad))
        self.assertTrue(any("n_violating_pairs" in b for b in bad))
        self.assertTrue(any("NEW_TRUE" in b for b in bad))

    def test_a_forbidden_word_in_a_value_is_not_a_key(self):
        self.assertEqual(P.forbidden_keys({"note": "no new_false here"}), [])

    def test_the_readings_of_hand_made_worlds_hold_no_forbidden_key(self):
        worlds = [{"inc": 0.8, "exposure": [{"n_N": 2, "n_exposed": 1}],
                   "distinct_feasible_uncertainty": {"conflict_aware": 3, "crisp": 4},
                   "cut_050": {"n_admitted": 4, "n_admitted_wrong": 2, "n_removed": 2, "n_removed_wrong": 1,
                               "n_removed_correct": 1}}] * 3
        rd = P.readings(worlds)
        self.assertEqual(P.forbidden_keys(rd), [])
        self.assertEqual(P.forbidden_keys(P.LABELS), [])
        self.assertTrue(P.readings_defined(rd))


class SeedTests(unittest.TestCase):
    def test_seed_rule(self):
        self.assertEqual(P.prestudy_seed("world-test", 0), 980000)
        self.assertEqual(P.prestudy_seed("enc-test", 7), 990007)
        self.assertEqual(P.prestudy_seed("world-cal", 3), 980503)
        self.assertEqual(P.prestudy_seed("enc-cal", 3), 990503)

    def test_every_possible_draw_is_in_range(self):
        for role in ("world-test", "enc-test", "world-cal", "enc-cal"):
            for i in range(200):
                s = P.prestudy_seed(role, i)
                self.assertLess(s, 1_000_000)
                self.assertFalse(930000 <= s <= 979999)

    def test_no_auxiliary_role_and_no_seed_at_or_above_a_million(self):
        with self.assertRaises(ValueError):
            P.prestudy_seed("aux", 0)
        with self.assertRaises(P.StudyCheckError):
            P.prestudy_seed("world-test", 20000)  # 1 000 000


class CommandLineTests(unittest.TestCase):
    def run_main(self, argv):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = P.main(argv)
        return code, err.getvalue()

    def test_quick_refuses_an_out_inside_prereg_or_run(self):
        for folder in ("prereg/v04", "run"):
            target = P.ROOT / folder / "zz_prestudy_quick_test.json"
            code, err = self.run_main(["run", "--quick", "--out", str(target)])
            self.assertEqual(code, 2)
            self.assertIn("must not write", err)
            self.assertFalse(target.exists())

    def test_quick_needs_an_out(self):
        code, err = self.run_main(["run", "--quick"])
        self.assertEqual(code, 2)
        self.assertIn("needs --out", err)

    def test_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "exists.json"
            target.write_text("keep", encoding="utf-8")
            for argv in (["run", "--out", str(target)], ["run", "--quick", "--out", str(target)]):
                code, err = self.run_main(argv)
                self.assertEqual(code, 2)
                self.assertIn("already exists", err)
            self.assertEqual(target.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
