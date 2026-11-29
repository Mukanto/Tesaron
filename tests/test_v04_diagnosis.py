"""Unit tests of the v0.4 diagnosis study (audit/v04/diagnosis.py) on tiny hand-made worlds.

The pure core works on facts, rules, a vocabulary and a truth function, so each test builds a few constants, a few rules and
a world (a set of true atoms) that is closed under the rules. No real world is generated here.
"""

import json
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

from audit.v04 import diagnosis as D
from tesaron.atoms import Atom, build_vocabulary
from tesaron.belnap import encoded_values, interface_facts
from tesaron.decoder import decode
from tesaron.decoder.datalog import Literal, Rule
from tesaron.degrees import Membership
from tesaron.enums import Belnap, Channel, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tesaron.worlds.generator import ReportRow

POS, NEG = Channel.POS, Channel.NEG
ENTITIES = tuple(f"e{i}" for i in range(5))
VOCAB = build_vocabulary(ENTITIES, 3, 2)


def a(pred, *args):
    return Atom(pred, tuple(args))


def pf(pred, *args):
    return (POS, a(pred, *args))


def nf(pred, *args):
    return (NEG, a(pred, *args))


# A: c1(Y) :- r0(X,Y), c0(X)    B: c1(Y) :- c2(Y)    C: NEG c1(Y) :- r1(X,Y)    D (unsound in every world below): c2(Y) :- c0(Y)
RULE_A = Rule("A", Literal("c1", ("Y",)), (Literal("r0", ("X", "Y")), Literal("c0", ("X",))))
RULE_B = Rule("B", Literal("c1", ("Y",)), (Literal("c2", ("Y",)),))
RULE_C = Rule("C", Literal("c1", ("Y",), NEG), (Literal("r1", ("X", "Y")),))
RULE_D = Rule("D", Literal("c2", ("Y",)), (Literal("c0", ("Y",)),))
TRUE_RULES = (RULE_A, RULE_B, RULE_C)


def make_level(alpha, facts, true_atoms, rules=TRUE_RULES, inside=None, contested=(), sources_of=None):
    facts = list(facts)
    inside = {f[1] for f in facts} if inside is None else inside
    return D.Level(alpha, facts, inside, contested, rules, VOCAB, lambda x: x in true_atoms, sources_of)


class PureHelperTests(unittest.TestCase):
    def test_wrong_fact_and_kind(self):
        true = {a("c0", "e0")}
        truth = lambda x: x in true
        self.assertFalse(D.is_wrong_fact(pf("c0", "e0"), truth))
        self.assertTrue(D.is_wrong_fact(pf("c0", "e1"), truth))
        self.assertTrue(D.is_wrong_fact(nf("c0", "e0"), truth))
        self.assertFalse(D.is_wrong_fact(nf("r0", "e0", "e1"), truth))
        self.assertEqual(D.kind_of(a("c2", "e0")), D.KIND_CLS)
        self.assertEqual(D.kind_of(a("r1", "e0", "e1")), D.KIND_REL)

    def test_decided_and_false(self):
        true = {a("c1", "e0")}
        truth = lambda x: x in true
        closure = {pf("c1", "e0"), pf("c1", "e1"), nf("c1", "e2"), nf("c1", "e3"), pf("c1", "e4"), nf("c1", "e4")}
        n, false = D.decided_and_false(closure, {a("c1", "e3")}, truth)
        # e0 T correct, e1 T false, e2 F correct, e3 inside I, e4 B (not decided)
        self.assertEqual(n, 3)
        self.assertEqual(false, frozenset({a("c1", "e1")}))
        n, false = D.decided_and_false({nf("c1", "e0")}, set(), truth)  # F on a true atom
        self.assertEqual((n, false), (1, frozenset({a("c1", "e0")})))

    def test_attribute_partition(self):
        self.assertEqual(D.attribute(False, False), "joint")
        self.assertEqual(D.attribute(False, True), "relation_only")
        self.assertEqual(D.attribute(True, False), "class_only")
        self.assertEqual(D.attribute(True, True), "redundant")

    def test_share_and_median_and_labels(self):
        self.assertIsNone(D.share(0, 0))
        sh = D.share(2, 6)
        self.assertEqual((sh["exact"], sh["float"], sh["num"], sh["den"]), ("1/3", 0.3333, 2, 6))
        self.assertEqual(D.median_fraction([Fraction(1), Fraction(3), Fraction(2)]), Fraction(2))
        self.assertEqual(D.median_fraction([Fraction(1), Fraction(2), Fraction(4), Fraction(8)]), Fraction(3))
        self.assertIsNone(D.median_fraction([]))
        self.assertIsNone(D._label(None, "D-R1"))
        self.assertEqual(D._label(D.share(1, 2), "D-R1"), D.LABELS["D-R1"]["ge"])  # the threshold 1/2 reads "mainly new evidence"
        self.assertEqual(D._label(D.share(1, 3), "D-R3"), D.LABELS["D-R3"]["lt"])

    def test_closure_equals_the_decoder_at_k0(self):
        facts = [pf("c0", "e0"), pf("r0", "e0", "e2"), pf("c2", "e3")]
        level = make_level(0.7, facts, set())
        out = decode({f: () for f in facts}, TRUE_RULES, VOCAB, 0)
        self.assertEqual(frozenset(out.facts), level.closure())


class AttributionTests(unittest.TestCase):
    """The four classes, one false conclusion each, in one hand-made world closed under rules A, B, C."""

    TRUE = {a("c0", "e0"), a("c0", "e2"), a("r0", "e3", "e0")}
    FACTS = [
        pf("c0", "e0"), pf("r0", "e0", "e2"),                      # relation only: wrong relation + correct class -> c1(e2)
        pf("r0", "e3", "e0"), pf("c0", "e3"),                      # class only: correct relation + wrong class -> c1(e0)
        pf("r0", "e1", "e4"), pf("c0", "e1"),                      # joint: both wrong -> c1(e4)
        pf("c0", "e2"), pf("r0", "e2", "e3"), pf("c2", "e3"),      # redundant: two derivations of c1(e3)
    ]

    def level(self, rules=TRUE_RULES):
        return make_level(0.7, self.FACTS, self.TRUE, rules)

    def test_four_classes(self):
        level = self.level()
        self.assertEqual(level.fc, frozenset(a("c1", e) for e in ("e0", "e2", "e3", "e4")))
        self.assertEqual(level.attribution(), {
            a("c1", "e2"): "relation_only", a("c1", "e0"): "class_only",
            a("c1", "e4"): "joint", a("c1", "e3"): "redundant"})
        self.assertEqual(level.n, 4)

    def test_soundness_holds_for_true_rules_and_correct_facts(self):
        level = self.level()
        self.assertEqual(level.soundness_exceptions(), frozenset())
        rec = D.level_record(level)
        self.assertTrue(rec["soundness"]["ok"])
        self.assertEqual(rec["attribution_counts"], {"relation_only": 1, "class_only": 1, "joint": 1, "redundant": 1})
        self.assertEqual((rec["n_wrong_relation"], rec["n_wrong_class"]), (3, 3))
        self.assertEqual(rec["created"], {"without_wrong_relation": 0, "without_wrong_class": 0, "without_all_wrong": 0})

    def test_an_unsound_rule_is_reported(self):
        level = self.level(TRUE_RULES + (RULE_D,))  # c0(e0) is true but c2(e0) is false: D is unsound
        exceptions = level.soundness_exceptions()
        self.assertIn(a("c2", "e0"), exceptions)
        rec = D.level_record(level)
        self.assertFalse(rec["soundness"]["ok"])
        self.assertIn("c2(e0)", rec["soundness"]["exceptions"])
        worlds = [{"levels": [rec]}]
        reading = D.readings_soundness(worlds)
        self.assertEqual(reading["n_exception_levels"], 1)
        self.assertTrue(reading["readings_unreliable"])
        self.assertEqual(reading["label"], D.LABELS["D-R5"]["anomaly"])

    def test_created_conclusions_are_counted(self):
        # c1(e1) is false in the world. B gives it POS (from the wrong class fact c2(e1)), C gives it NEG (from the wrong
        # relation fact r1(e0,e1)): verdict B, so it is not a false conclusion. Without the wrong relation facts it would
        # be a false T: created by the counterfactual, reported only.
        level = make_level(0.7, [pf("c2", "e1"), pf("r1", "e0", "e1")], set(), (RULE_B, RULE_C))
        self.assertEqual(level.verdict(a("c1", "e1")), Belnap.B)
        self.assertEqual(level.fc, frozenset())
        rec = D.level_record(level)
        self.assertEqual(rec["created"], {"without_wrong_relation": 1, "without_wrong_class": 0, "without_all_wrong": 0})
        self.assertTrue(rec["soundness"]["ok"])

    def test_planted_wrong_fact_is_a_wrong_fact_of_its_kind_only(self):
        level = self.level()
        self.assertEqual(level.wrong_rel, frozenset({pf("r0", "e0", "e2"), pf("r0", "e1", "e4"), pf("r0", "e2", "e3")}))
        self.assertEqual(level.wrong_cls, frozenset({pf("c0", "e3"), pf("c0", "e1"), pf("c2", "e3")}))


class StepTests(unittest.TestCase):
    TRUE = {a("c0", "e0"), a("r0", "e1", "e2")}
    HI = [pf("c0", "e0"), pf("c0", "e1")]                         # c0(e1) is a wrong class fact, admitted early
    LO_NEW = [pf("r0", "e1", "e2"), pf("r0", "e0", "e3")]         # a correct relation fact and a wrong one
    BAND = [{"id": "s1", "rho": 0.72}]

    @staticmethod
    def sources_of(fact, alpha):
        return [{"id": "s1", "rho": 0.72}] if fact == pf("r0", "e0", "e3") else [{"id": "s0", "rho": 0.95}]

    def levels(self):
        hi = make_level(0.8, self.HI, self.TRUE, sources_of=self.sources_of)
        lo = make_level(0.7, self.HI + self.LO_NEW, self.TRUE, sources_of=self.sources_of)
        return hi, lo

    def test_new_wrong_evidence_and_enabled(self):
        hi, lo = self.levels()
        self.assertEqual(hi.fc, frozenset())
        self.assertEqual(lo.fc, frozenset({a("c1", "e2"), a("c1", "e3")}))
        step = D.analyze_step(hi, lo, self.BAND)
        classes = {d["atom"]: d["class"] for d in step["dfc"]}
        # c1(e2): the old wrong class fact c0(e1), activated by the new correct r0(e1,e2): enabled
        self.assertEqual(classes, {"c1(e3)": D.NEW_WRONG, "c1(e2)": D.ENABLED})
        self.assertEqual((step["n_dfc"], step["n_new_wrong"], step["n_enabled"]), (2, 1, 1))
        # the new wrong evidence is the relation fact: it disappears without N's relation facts, not without N's class facts
        self.assertEqual(step["new_wrong_attribution_counts"],
                         {"relation_only": 1, "class_only": 0, "joint": 0, "redundant": 0})
        self.assertEqual((step["gone_without_N_rel"], step["gone_without_N_cls"]), (1, 0))
        self.assertEqual((step["n_N"], step["n_N_rel"], step["n_N_cls"]), (1, 1, 0))
        self.assertFalse(step["N_has_class_fact"])
        self.assertEqual(step["fan_out"], "1/1")
        self.assertEqual(step["silence"], "1/1")  # nothing contested
        self.assertEqual(step["lowest_new_rho"], 0.72)
        self.assertEqual(step["N"][0]["sources"], [{"id": "s1", "rho": 0.72}])

    def test_a_new_wrong_class_fact(self):
        true = {a("r0", "e3", "e0")}
        hi = make_level(0.8, [pf("r0", "e3", "e0")], true)
        lo = make_level(0.7, [pf("r0", "e3", "e0"), pf("c0", "e3")], true)
        step = D.analyze_step(hi, lo, [])
        self.assertEqual([d["class"] for d in step["dfc"]], [D.NEW_WRONG])
        self.assertEqual(step["new_wrong_attribution_counts"]["class_only"], 1)
        self.assertEqual((step["gone_without_N_rel"], step["gone_without_N_cls"]), (0, 1))
        self.assertTrue(step["N_has_class_fact"])
        self.assertIsNone(step["lowest_new_rho"])

    def test_no_new_wrong_fact_leaves_fan_out_and_silence_undefined(self):
        true = {a("r0", "e1", "e2")}
        hi = make_level(0.8, [pf("c0", "e1")], true)
        lo = make_level(0.7, [pf("c0", "e1"), pf("r0", "e1", "e2")], true)
        step = D.analyze_step(hi, lo, [])
        self.assertEqual(step["n_N"], 0)
        self.assertIsNone(step["fan_out"])
        self.assertIsNone(step["silence"])
        self.assertEqual([d["class"] for d in step["dfc"]], [D.ENABLED])

    def test_accounting_identity_and_lost_cases(self):
        true = {a("c0", "e0"), a("r1", "e1", "e3")}
        hi_facts = [pf("c0", "e0"), pf("r0", "e0", "e3")]           # wrong r0(e0,e3) -> c1(e3) false at hi
        hi = make_level(0.8, hi_facts, true)
        self.assertEqual(hi.fc, frozenset({a("c1", "e3")}))
        # (a) the atom enters I: a correct NEG c1(e3) is admitted
        lo_i = make_level(0.7, hi_facts + [nf("c1", "e3")], true)
        step = D.analyze_step(hi, lo_i, [])
        self.assertEqual((step["lost_entered_I"], step["lost_became_B"]), (["c1(e3)"], []))
        self.assertTrue(step["identity_ok"])
        self.assertEqual((step["fc_hi"], step["fc_lo"], step["n_lost"], step["n_dfc"]), (1, 0, 1, 0))
        # (b) the verdict becomes B: the correct r1(e1,e3) derives NEG c1(e3) through rule C
        lo_b = make_level(0.7, hi_facts + [pf("r1", "e1", "e3")], true)
        self.assertEqual(lo_b.verdict(a("c1", "e3")), Belnap.B)
        step = D.analyze_step(hi, lo_b, [])
        self.assertEqual((step["lost_entered_I"], step["lost_became_B"]), ([], ["c1(e3)"]))
        self.assertTrue(step["identity_ok"])
        self.assertEqual((step["fc_hi"], step["fc_lo"], step["n_lost"]), (1, 0, 1))
        # (c) both a new false conclusion and a lost one: the identity holds with all terms
        lo_both = make_level(0.7, hi_facts + [pf("r1", "e1", "e3"), pf("r0", "e0", "e4")], true)
        step = D.analyze_step(hi, lo_both, [])
        self.assertEqual((step["fc_hi"], step["fc_lo"], step["n_lost"], step["n_dfc"]), (1, 1, 1, 1))
        self.assertTrue(step["identity_ok"])

    def test_a_step_must_run_downwards_and_grow(self):
        hi, lo = self.levels()
        with self.assertRaises(D.StudyCheckError):
            D.analyze_step(lo, hi, [])


class SourceAttributionTests(unittest.TestCase):
    """A planted wrong report is attributed to its source; contested and silent wrong facts are flagged."""

    def setUp(self):
        r01, r12 = a("r0", "e0", "e1"), a("r0", "e1", "e2")
        self.units = {
            r01: MeaningUnit(r01, Membership(0.6), Membership(0.9), ("r0000", "r0001"), EpistemicStatus.OBSERVED),
            r12: MeaningUnit(r12, Membership(0.65), Membership(0.0), ("r0002",), EpistemicStatus.OBSERVED),
        }
        self.world = SimpleNamespace(report_rows=(
            ReportRow("r0000", "s0", r01, NEG),   # correct (the atom is false in this world)
            ReportRow("r0001", "s1", r01, POS),   # the planted wrong report: s1 (rho 0.6) says POS on a false atom
            ReportRow("r0002", "s2", r12, POS)))  # a wrong report with no contradiction
        self.ctx = SimpleNamespace(support={"s0": Membership(0.9), "s1": Membership(0.6), "s2": Membership(0.65)})
        self.sources_of = D.make_sources_of(self.world, self.ctx, self.units)

    def level(self, alpha):
        values = encoded_values(self.units, alpha)
        inside = {x for x, v in values.items() if v is not Belnap.U}
        contested = {x for x, v in values.items() if v is Belnap.B}
        return D.Level(alpha, interface_facts(self.units, alpha), inside, contested, TRUE_RULES, VOCAB,
                       lambda x: False, self.sources_of)

    def test_sources_contested_and_silent(self):
        lo = self.level(0.55)
        rec = D.level_record(lo)
        rows = {r["fact"]: r for r in rec["wrong_facts"]}
        self.assertEqual(set(rows), {"POS r0(e0,e1)", "POS r0(e1,e2)"})
        self.assertEqual(rows["POS r0(e0,e1)"]["sources"], [{"id": "s1", "rho": 0.6}])
        self.assertTrue(rows["POS r0(e0,e1)"]["contested"])      # s0's correct NEG report is admitted as well: B
        self.assertEqual(rows["POS r0(e1,e2)"]["sources"], [{"id": "s2", "rho": 0.65}])
        self.assertFalse(rows["POS r0(e1,e2)"]["contested"])     # silent
        # a higher alpha admits neither wrong report (their sources are below it)
        hi = self.level(0.7)
        self.assertEqual(hi.wrong, frozenset())
        step = D.analyze_step(hi, lo, D.band_sources({"s0": 0.9, "s1": 0.6, "s2": 0.65}, 0.55, 0.7))
        self.assertEqual([s["id"] for s in step["newly_admitted_sources"]], ["s1", "s2"])
        self.assertEqual(step["lowest_new_rho"], 0.6)
        self.assertEqual((step["n_N"], step["n_N_uncontested"]), (2, 1))
        self.assertEqual(step["silence"], "1/2")

    def test_a_wrong_relation_fact_must_have_a_source(self):
        lo = self.level(0.55)
        lo.sources_of = lambda fact, alpha: []
        with self.assertRaises(D.StudyCheckError):
            D.level_record(lo)


class ReadingTests(unittest.TestCase):
    @staticmethod
    def step(**kw):
        base = {"n_dfc": 0, "n_new_wrong": 0, "n_enabled": 0, "n_N": 0, "n_N_uncontested": 0, "gone_without_N_rel": 0,
                "gone_without_N_cls": 0, "n_lost": 0, "fc_hi": 0, "n_hi": 1, "fc_lo": 0, "n_lo": 1,
                "newly_admitted_sources": [], "lowest_new_rho": None, "N_has_class_fact": False}
        return {**base, **kw}

    def test_pooled_readings_and_labels(self):
        steps = [self.step(n_dfc=4, n_new_wrong=3, n_enabled=1, n_N=2, n_N_uncontested=2, gone_without_N_rel=3),
                 self.step(n_dfc=2, n_new_wrong=1, n_enabled=1, n_N=2, n_N_uncontested=0, gone_without_N_cls=1)]
        r = D.readings_r1_r3(steps)
        self.assertEqual(r["D-R1"]["share_new_wrong_evidence"]["exact"], "2/3")
        self.assertEqual(r["D-R1"]["label"], D.LABELS["D-R1"]["ge"])
        self.assertEqual(r["D-R2"]["relation"]["share_gone_without_N_relation"]["exact"], "3/4")
        self.assertEqual(r["D-R2"]["class"]["share_gone_without_N_class"]["exact"], "1/4")
        self.assertEqual(r["D-R2"]["relation"]["label"], D.LABELS["D-R2"]["ge"])
        self.assertEqual(r["D-R2"]["class"]["label"], D.LABELS["D-R2"]["lt"])
        self.assertEqual(r["D-R3"]["share_uncontested"]["exact"], "1/2")
        self.assertEqual(r["D-R3"]["label"], D.LABELS["D-R3"]["ge"])

    def test_pair_readings_fan_out_and_report_only(self):
        pair = {"p_alpha": 0.9, "q_alpha": 0.8}
        entries = [(1, pair, self.step(n_dfc=2, n_new_wrong=2, n_N=2, lowest_new_rho=0.81)),
                   (2, pair, self.step(n_dfc=1, n_new_wrong=1, n_N=4)),
                   (3, pair, self.step(n_dfc=1, n_enabled=1))]  # no N: out of D-R4
        r = D.readings_pairs(entries)
        self.assertEqual(r["D-R4"]["n_pairs_with_N"], 2)
        self.assertEqual(r["D-R4"]["median"]["exact"], "5/8")  # mean of 1/4 and 1/1
        self.assertEqual((r["D-R4"]["min"]["exact"], r["D-R4"]["max"]["exact"]), ("1/4", "1/1"))
        self.assertEqual(len(r["D-R6"]["pairs"]), 3)
        self.assertEqual(r["D-R7"]["pairs"][0]["lowest_new_rho"], 0.81)

    def test_empty_denominators_are_null(self):
        r = D.readings_r1_r3([self.step()])
        self.assertIsNone(r["D-R1"]["share_new_wrong_evidence"])
        self.assertIsNone(r["D-R1"]["label"])
        self.assertIsNone(r["D-R3"]["share_uncontested"])


class CommandLineTests(unittest.TestCase):
    def run_main(self, *argv):
        import contextlib
        import io

        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = D.main(list(argv))
        return code, err.getvalue()

    def test_quick_refuses_an_out_inside_prereg_or_run_and_without_out(self):
        for folder in ("prereg", "run", "prereg/v04"):
            target = D.ROOT / folder / "diagnosis_quick_test_must_not_exist.json"
            code, err = self.run_main("run", "--quick", "--out", str(target))
            self.assertEqual(code, 2, folder)
            self.assertIn("refusing", err)
            self.assertFalse(target.exists())
        code, err = self.run_main("run", "--quick")
        self.assertEqual(code, 2)

    def test_an_existing_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "out.json"
            target.write_text("keep", encoding="utf-8")
            code, err = self.run_main("run", "--quick", "--out", str(target))
            self.assertEqual(code, 2)
            self.assertEqual(target.read_text(encoding="utf-8"), "keep")
            with self.assertRaises(FileExistsError):
                D.write_json_new(target, {"a": 1})

    def test_json_is_sorted_indented_lf_and_fractions_are_strings(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sub" / "out.json"
            D.write_json_new(target, {"b": Fraction(2, 4), "a": [1, {"z": None, "y": 0.5}]})
            raw = target.read_bytes()
            self.assertNotIn(b"\r", raw)
            self.assertTrue(raw.endswith(b"}\n"))
            self.assertEqual(json.loads(raw), {"a": [1, {"y": 0.5, "z": None}], "b": "1/2"})
            self.assertLess(raw.index(b'"a"'), raw.index(b'"b"'))
            self.assertIn(b'\n "a"', raw)  # indent 1


if __name__ == "__main__":
    unittest.main()
