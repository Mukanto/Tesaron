"""v0.6 truth-free diagnosis (milestone 1c): each classification on hand-built toy worlds (own atoms, rules and reports; no
generator truth), the pooling, and a quick run on development worlds through the truth guard."""

import json
import unittest

from audit.v06 import diagnosis as G
from audit.v06.dev_runner import _plain, validate_output
from audit.v06.estimate import s12_closure
from tesaron.atoms import Atom, build_vocabulary
from tesaron.decoder.datalog import Literal, Rule
from tesaron.degrees import Membership
from tesaron.enums import Channel, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tesaron.worlds import ReportRow
from tests.test_v06_common import dev_worlds

POS, NEG = Channel.POS, Channel.NEG
ENT = tuple(f"e{k}" for k in range(4))
VOCAB = build_vocabulary(ENT, 2, 3)
SOURCES = ("s0", "s1", "s2")


def a(pred, *args):
    return Atom(pred, tuple(args))


def lit(pred, *args, ch=POS):
    return Literal(pred, tuple(args), ch)


R1 = Rule("R1", lit("c1", "Y"), (lit("r0", "X", "Y"), lit("c0", "X")))
R3 = Rule("R3", lit("r1", "Y", "X"), (lit("r0", "X", "Y"),))
R4 = Rule("R4", lit("r2", "X", "Z"), (lit("r0", "X", "Y"), lit("r1", "Y", "Z")))
R5 = Rule("R5", lit("r1", "X", "Y", ch=NEG), (lit("r2", "X", "Y"), lit("c0", "X")))
R6 = Rule("R6", lit("c1", "X", ch=NEG), (lit("c0", "X"),))


def class_unit(atom, mu=0.9):
    return MeaningUnit(atom, Membership(mu), Membership(0.0), ("f",), EpistemicStatus.OBSERVED)


def report(n, source, atom, pol):
    return ReportRow(f"r{n:04d}", source, atom, pol)


def analyze(reports, rules, class_units=None):
    return G.analyze_estimator(tuple(reports), class_units or {}, tuple(rules), VOCAB, SOURCES)


class EstimatorClassificationTests(unittest.TestCase):
    def test_a_direct_conflict(self):
        x = a("r0", "e0", "e1")
        res = analyze([report(1, "s0", x, POS), report(2, "s1", x, NEG)], [R3])
        self.assertEqual(res["n_conflict_atoms"], 1)
        self.assertEqual(res["conflict_class"], {"direct": 1, "one_derived": 0, "both_derived": 0})
        self.assertEqual(res["derived_by_rule"], {k: 0 for k in G.RULE_IDS})
        self.assertEqual(res["implicated"], {"total": 2, "own_atom": 2, "remote": 0})
        self.assertEqual(res["C"], 1.0)  # c_s = (1, 1, 0) for the three sources: the median is 1
        self.assertEqual(res["n_reports"], 2)

    def test_a_conflict_through_r3_is_one_derived_with_a_remote_implicated_report(self):
        src, dst = a("r0", "e0", "e1"), a("r1", "e1", "e0")
        res = analyze([report(1, "s0", src, POS), report(2, "s1", dst, NEG)], [R3])
        self.assertEqual(res["conflict_class"], {"direct": 0, "one_derived": 1, "both_derived": 0})
        self.assertEqual(res["derived_by_rule"]["R3"], 1)
        self.assertEqual(res["implicated"], {"total": 2, "own_atom": 1, "remote": 1})
        # the report on the premise alone, or on the head alone, has no conflict
        self.assertEqual(analyze([report(1, "s0", src, POS)], [R3])["n_conflict_atoms"], 0)
        self.assertEqual(analyze([report(2, "s1", dst, NEG)], [R3])["n_conflict_atoms"], 0)

    def test_a_conflict_with_both_channels_derived(self):
        src, other = a("r0", "e0", "e1"), a("r2", "e1", "e0")
        cu = {a("c0", "e1"): class_unit(a("c0", "e1"), 0.8)}  # a class fact (mu+ >= 0.7) for R5
        res = analyze([report(1, "s0", src, POS), report(2, "s1", other, POS)], [R3, R5], cu)
        self.assertEqual(res["n_conflict_atoms"], 1)  # r1(e1, e0): POS by R3, NEG by R5
        self.assertEqual(res["conflict_class"], {"direct": 0, "one_derived": 0, "both_derived": 1})
        self.assertEqual((res["derived_by_rule"]["R3"], res["derived_by_rule"]["R5"]), (1, 1))
        self.assertEqual(res["implicated"], {"total": 2, "own_atom": 0, "remote": 2})

    def test_class_facts_below_the_threshold_are_not_evidence(self):
        src, other = a("r0", "e0", "e1"), a("r2", "e1", "e0")
        cu = {a("c0", "e1"): class_unit(a("c0", "e1"), 0.69)}
        self.assertEqual(analyze([report(1, "s0", src, POS), report(2, "s1", other, POS)], [R3, R5], cu)["n_conflict_atoms"], 0)

    def test_the_closure_helper_agrees_with_the_estimators_evidence(self):
        src = a("r0", "e0", "e1")
        reps = (report(1, "s0", src, POS),)
        cu = {a("c0", "e1"): class_unit(a("c0", "e1"), 0.8)}
        facts = G.s12_facts(reps, cu)
        self.assertEqual(facts, {(POS, src), (POS, a("c0", "e1"))})
        self.assertTrue(facts <= s12_closure(reps, cu, (R3,), VOCAB))


class CutClassificationTests(unittest.TestCase):
    def instances(self, reports, rules, class_units=None):
        closure = s12_closure(reports, class_units or {}, tuple(rules), VOCAB)
        return G.ground_rule_instances(closure, tuple(rules), VOCAB)

    def assign(self):
        return {x: "A" for x in VOCAB if not x.pred.startswith("c")}

    def test_head_cut_by_r3(self):
        src, dst = a("r0", "e0", "e1"), a("r1", "e1", "e0")
        inst = self.instances((report(1, "s0", src, POS),), [R3])
        self.assertEqual([i[0] for i in inst], ["R3"])
        same = G.cut_counts(inst, self.assign())
        self.assertEqual(same["counts"]["R3"], {"retained": 1, "head_cut": 0, "premises_cut": 0, "total": 1})
        cut = G.cut_counts(inst, {**self.assign(), dst: "B"})
        self.assertEqual(cut["counts"]["R3"], {"retained": 0, "head_cut": 1, "premises_cut": 0, "total": 1})
        self.assertEqual((cut["R_cut"]["R3"], cut["R_retain"]["R3"]), (1.0, 0.0))
        self.assertEqual(cut["counts"]["all"]["total"], 1)

    def test_premises_cut_by_r4_and_head_cut_by_r4(self):
        p1, p2, head = a("r0", "e0", "e1"), a("r1", "e1", "e2"), a("r2", "e0", "e2")
        reps = (report(1, "s0", p1, POS), report(2, "s1", p2, POS))
        inst = [i for i in self.instances(reps, [R4]) if i[0] == "R4"]
        self.assertEqual(len(inst), 1)
        base = self.assign()
        self.assertEqual(G.classify_cut(inst[0][2], inst[0][1], base), "retained")
        self.assertEqual(G.classify_cut(inst[0][2], inst[0][1], {**base, p2: "B"}), "premises_cut")
        self.assertEqual(G.classify_cut(inst[0][2], inst[0][1], {**base, head: "B"}), "head_cut")
        # premises in two folds: the head's fold does not matter
        self.assertEqual(G.classify_cut(inst[0][2], inst[0][1], {**base, p2: "B", head: "B"}), "premises_cut")
        res = G.cut_counts(inst, {**base, p2: "B"})
        self.assertEqual(res["counts"]["R4"]["premises_cut"], 1)
        self.assertEqual(res["R_cut"]["R4"], 1.0)

    def test_r1_is_retained_by_construction(self):
        rel = a("r0", "e0", "e1")
        cu = {a("c0", "e0"): class_unit(a("c0", "e0"), 0.8)}
        inst = [i for i in self.instances((report(1, "s0", rel, POS),), [R1], cu) if i[0] == "R1"]
        self.assertEqual(len(inst), 1)
        for fold in ("A", "B"):
            res = G.cut_counts(inst, {**self.assign(), rel: fold})
            self.assertEqual(res["counts"]["R1"], {"retained": 1, "head_cut": 0, "premises_cut": 0, "total": 1})
            self.assertEqual(res["R_cut"]["R1"], 0.0)

    def test_r6_and_empty_rules_are_not_counted(self):
        cu = {a("c0", "e0"): class_unit(a("c0", "e0"), 0.8)}
        inst = self.instances((), [R6], cu)
        self.assertEqual([i[0] for i in inst], ["R6"])
        res = G.cut_counts(inst, self.assign())
        self.assertEqual(res["counts"]["all"]["total"], 0)
        self.assertIsNone(res["R_cut"]["all"])
        self.assertNotIn("R6", res["counts"])

    def test_derived_premises_count_by_their_atoms_fold(self):
        # R3 derives r1(e1, e0); R4 then uses it as a premise: its fold is the atom's fold although nothing was reported on it
        p1, mid, head = a("r0", "e2", "e1"), a("r1", "e1", "e0"), a("r2", "e2", "e0")
        src = a("r0", "e0", "e1")
        reps = (report(1, "s0", src, POS), report(2, "s1", p1, POS))
        inst = [i for i in self.instances(reps, [R3, R4]) if i[0] == "R4" and i[1][1] == head]
        self.assertEqual(len(inst), 1)
        self.assertEqual(G.classify_cut(inst[0][2], inst[0][1], {**self.assign(), mid: "B"}), "premises_cut")
        self.assertEqual(G.classify_cut(inst[0][2], inst[0][1], {**self.assign(), head: "B"}), "head_cut")


class SingleSupplyTests(unittest.TestCase):
    def test_toy_shares(self):
        x, y = a("r0", "e0", "e1"), a("r0", "e1", "e2")
        reps = (report(1, "s0", x, POS), report(2, "s1", x, POS), report(3, "s0", y, POS), report(4, "s2", y, NEG))
        res = G.single_supply(reps)
        self.assertEqual((res["n_facts"], res["n_single"]), (3, 2))
        self.assertAlmostEqual(res["P_single"]["pooled"], 2 / 3)
        self.assertEqual(res["P_single"]["pos"], 1 / 2)  # (POS, x) has two sources, (POS, y) one
        self.assertEqual(res["P_single"]["neg"], 1.0)
        # s0: x is shared (0), y single (1) -> 1/2; s1: x shared -> 0; s2: y NEG single -> 1
        self.assertEqual(res["per_source"], {"min": 0.0, "median": 0.5, "max": 1.0})

    def test_a_fact_supplied_by_two_sources_is_not_single_even_if_opposite_polarities_exist(self):
        x = a("r0", "e0", "e1")
        res = G.single_supply((report(1, "s0", x, POS), report(2, "s1", x, NEG)))
        self.assertEqual(res["P_single"], {"pooled": 1.0, "pos": 1.0, "neg": 1.0})

    def test_empty(self):
        res = G.single_supply(())
        self.assertEqual(res["P_single"], {"pooled": None, "pos": None, "neg": None})
        self.assertEqual(res["per_source"]["median"], None)


class HalfSplitAndPoolingTests(unittest.TestCase):
    def test_the_half_split_is_one_draw_per_row_in_row_id_order(self):
        import numpy as np

        reps = tuple(report(n, "s0", a("r0", "e0", "e1"), POS) for n in range(40, 0, -1))  # unsorted row ids
        h1, h2 = G.half_split(reps, 750000)
        rng = np.random.Generator(np.random.PCG64(750000))
        expect = [rng.random() < 0.5 for _ in range(40)]
        ordered = sorted(reps, key=lambda r: r.row_id)
        self.assertEqual([r.row_id for r in h1], [r.row_id for r, e in zip(ordered, expect) if e])
        self.assertEqual(len(h1) + len(h2), 40)
        self.assertFalse({r.row_id for r in h1} & {r.row_id for r in h2})
        self.assertEqual(G.half_split(reps, 750000), (h1, h2))
        self.assertNotEqual(G.half_split(reps, 750001)[0], h1)

    def test_aggregation_pools_counts_and_shares(self):
        recs = [{"x": {"n": 3, "share": 0.5}}, {"x": {"n": 5, "share": None}}]
        agg = G.aggregate_diagnosis(recs)
        self.assertEqual(agg["x"]["n"], {"n": 2, "n_undefined": 0, "min": 3, "median": 4.0, "max": 5, "sum": 8})
        self.assertEqual(agg["x"]["share"], {"n": 1, "n_undefined": 1, "min": 0.5, "median": 0.5, "max": 0.5})


class DevelopmentWorldTests(unittest.TestCase):
    def test_record_shape_and_internal_consistency_on_development_worlds(self):
        for i, _, _, _, inp in dev_worlds(2):
            rec = G.diagnose_world(i, inp)
            self.assertEqual(set(rec["estimator"]), set(G.SETS))
            self.assertEqual(set(rec["single"]), set(G.SETS))
            full = rec["estimator"]["full"]
            self.assertEqual(full["n_reports"], len(inp.reports))
            self.assertEqual(rec["estimator"]["foldA"]["n_reports"] + rec["estimator"]["foldB"]["n_reports"], len(inp.reports))
            self.assertEqual(rec["estimator"]["half1"]["n_reports"] + rec["estimator"]["half2"]["n_reports"], len(inp.reports))
            for est in rec["estimator"].values():
                self.assertEqual(sum(est["conflict_class"].values()), est["n_conflict_atoms"])
                imp = est["implicated"]
                self.assertEqual(imp["own_atom"] + imp["remote"], imp["total"])
            counts = rec["cut"]["counts"]
            self.assertEqual(sum(counts[r]["total"] for r in G.CUT_RULES), counts["all"]["total"])
            for r in G.CUT_RULES:
                c = counts[r]
                self.assertEqual(c["retained"] + c["head_cut"] + c["premises_cut"], c["total"])
            self.assertEqual(counts["R1"]["retained"], counts["R1"]["total"])  # retained by construction
            self.assertEqual(counts["R2"]["premises_cut"] + counts["R3"]["premises_cut"] + counts["R5"]["premises_cut"], 0)
            self.assertGreater(counts["all"]["total"], 0)
            validate_output(_plain({"world": rec}))

    def test_a_quick_run_passes_the_output_layer_and_holds_no_identity(self):
        from audit.v06.dev_runner import run_diagnosis_study

        doc = run_diagnosis_study(1, lambda s: None, quick=True)
        validate_output(doc)
        self.assertEqual(sorted(doc["per_omega"]), ["0.56", "1.00"])
        self.assertEqual(doc["grid"], [0.56, 1.0])
        text = json.dumps(doc)
        self.assertNotIn("e00", text)
        self.assertNotIn("implicated_row_ids", text)
        r1 = doc["per_omega"]["1.00"]["cut"]["counts"]["R1"]
        self.assertEqual(r1["retained"]["sum"], r1["total"]["sum"])  # R1 is retained by construction


if __name__ == "__main__":
    unittest.main()
