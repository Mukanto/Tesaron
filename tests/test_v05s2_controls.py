"""v0.5 stage 2: the fidelity controls F1, F2, F4 and F5 on real development worlds (930000+, m = 4). No correctness is computed."""

import ast
import unittest
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
from unittest import mock

import test_v05s2_common as common
from audit.checks import ALPHAS
from audit.v05 import t2
from audit.v05.indep import (
    check_f4, compare_estimate, compare_system, independent_bands, independent_estimate, independent_initial_degrees,
    independent_statements, independent_survival,
)
from audit.v05.runner import controls as C
from tesaron.belnap import interface_facts
from tesaron.enums import Belnap

ROOT = Path(__file__).resolve().parent.parent
INDEP = ROOT / "audit" / "v05" / "indep"
FORBIDDEN_IMPORTS = ("tesaron.decoder", "tesaron.encoder", "tesaron.belnap", "audit.v05.estimator", "audit.v05.statements",
                     "audit.v05.t2", "audit.v05.runner", "tesaron.pipeline")


class ImportHygieneTests(unittest.TestCase):
    def test_the_independent_code_imports_none_of_the_system_it_checks(self):
        files = sorted(INDEP.glob("*.py"))
        self.assertEqual([f.name for f in files], ["__init__.py", "f1.py", "f2.py", "f4.py"])
        for path in files:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                for name in names:
                    for bad in FORBIDDEN_IMPORTS:
                        self.assertFalse(name == bad or name.startswith(bad + "."), f"{path.name} imports {name}")


class ControlsOnRealWorlds(unittest.TestCase):
    def test_f1_f2_f4_equal_the_system_on_three_development_worlds(self):
        for i in range(3):
            res = C.run_controls(common.work(i), ("F1", "F2", "F4"))
            self.assertEqual({k: v[0] for k, v in res.items()}, {"F1": True, "F2": True, "F4": True}, (i, res))

    def test_f5_on_one_development_world(self):
        ok, detail = C.f5_check(common.work(0))
        self.assertTrue(ok, detail)

    def test_the_independent_estimate_without_class_facts_equals_arm_c(self):
        w = common.work(1)
        ctx = w.context
        got = independent_estimate(w.reports, w.systems["given"].encoding.units, ctx.rules, ctx.vocabulary, w.world.entities,
                                   sorted(ctx.support), use_class_facts=False)
        self.assertEqual(compare_estimate(got, w.record_c), [])
        # and it is a different estimator from the one with class facts (they agree only by chance on every source)
        with_class = independent_estimate(w.reports, w.systems["given"].encoding.units, ctx.rules, ctx.vocabulary,
                                          w.world.entities, sorted(ctx.support))
        self.assertEqual(compare_estimate(with_class, w.record), [])

    def test_the_independent_bands_equal_the_stage_one_bands_on_real_degrees(self):
        w = common.work(0)
        for name in ("learned", "given", "learned_c"):
            d = w.systems[name].degrees
            self.assertEqual(independent_bands(d), t2.bands_of(d))


class ControlsDetectDisagreement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = common.work(0)
        cls.ctx = cls.w.context

    def estimate(self):
        return independent_estimate(self.w.reports, self.w.systems["given"].encoding.units, self.ctx.rules, self.ctx.vocabulary,
                                    self.w.world.entities, sorted(self.ctx.support))

    def test_f1_sees_a_changed_degree_a_changed_count_and_a_changed_row_list(self):
        record = {k: (dict(v) if isinstance(v, dict) else v) for k, v in self.w.record.items()}
        record["sources"] = {s: dict(v) for s, v in self.w.record["sources"].items()}
        self.assertEqual(compare_estimate(self.estimate(), record), [])
        s = sorted(record["sources"])[0]
        bad = {**record, "sources": {**record["sources"], s: {**record["sources"][s], "d_s": record["sources"][s]["d_s"] + F(1, 100)}}}
        self.assertTrue(compare_estimate(self.estimate(), bad))
        bad = {**record, "sources": {**record["sources"], s: {**record["sources"][s], "c_s": record["sources"][s]["c_s"] + 1}}}
        self.assertTrue(compare_estimate(self.estimate(), bad))
        bad = {**record, "implicated_row_ids": record["implicated_row_ids"][1:]}
        self.assertTrue(compare_estimate(self.estimate(), bad))
        self.assertTrue(compare_estimate(self.estimate(), {**record, "n_conflict_atoms": record["n_conflict_atoms"] + 1}))
        self.assertTrue(compare_estimate(self.estimate(), {**record, "n_singly_supplied": 0}))

    def test_f1_sees_an_estimator_that_ignores_a_class_fact(self):
        with_no_class = independent_estimate(self.w.reports, self.w.systems["given"].encoding.units, self.ctx.rules,
                                             self.ctx.vocabulary, self.w.world.entities, sorted(self.ctx.support), use_class_facts=False)
        if with_no_class["sources"] != self.w.record["sources"]:  # the two estimators differ on this world
            self.assertTrue(compare_estimate(with_no_class, self.w.record))

    def test_f2_sees_a_changed_degree_a_dropped_statement_and_a_changed_survival(self):
        sd = self.w.systems["learned"]
        units, rules, vocab, ents = sd.encoding.units, self.ctx.rules, self.ctx.vocabulary, self.w.world.entities
        bands = t2.bands_of(sd.degrees)
        self.assertEqual(compare_system(units, rules, vocab, ents, sd.survival, sd.statements, bands), [])
        stm = list(sd.statements)
        stm[3] = replace(stm[3], degree=stm[3].degree * 0.999)
        self.assertTrue(compare_system(units, rules, vocab, ents, sd.survival, stm, bands))
        self.assertTrue(compare_system(units, rules, vocab, ents, sd.survival, sd.statements[1:], bands[1:]))
        stm = list(sd.statements)
        stm[0] = replace(stm[0], derived=not stm[0].derived)
        self.assertTrue(compare_system(units, rules, vocab, ents, sd.survival, stm, bands))
        key = sorted(sd.survival)[5]
        surv = {**sd.survival, key: sd.survival[key] * 0.999}
        self.assertTrue(compare_system(units, rules, vocab, ents, surv, sd.statements, bands))
        wrong_bands = list(bands)
        wrong_bands[0] = 2 - wrong_bands[0] if wrong_bands[0] != 1 else 0
        self.assertTrue(compare_system(units, rules, vocab, ents, sd.survival, sd.statements, wrong_bands))

    def test_the_independent_survival_equals_the_cut_sweep_on_a_real_world(self):
        sd = self.w.systems["given"]
        mine = independent_survival(independent_initial_degrees(sd.encoding.units, self.ctx.vocabulary), self.ctx.rules,
                                    self.ctx.vocabulary, self.w.world.entities)
        theirs = {(ch.name, a.pred, tuple(a.args)): d for (ch, a), d in sd.survival.items()}
        self.assertEqual(mine, theirs)
        stm = independent_statements(mine, sd.encoding.units)
        self.assertEqual(len(stm), len(sd.statements))

    def test_f4_sees_a_wrong_support_a_wrong_provenance_and_a_changed_unit(self):
        sd = self.w.systems["learned"]
        enc = sd.encoding
        res = check_f4(self.w.world, self.ctx, enc, self.w.support, interface_facts, ALPHAS)
        self.assertTrue(res["ok"], res["problems"])
        self.assertLessEqual(res["max_center_difference"], 1e-12)
        # the learned encoding checked against the GIVEN support: relation units differ
        res = check_f4(self.w.world, self.ctx, enc, self.ctx.support, interface_facts, ALPHAS)
        self.assertFalse(res["ok"])
        self.assertTrue(any("relation units" in p for p in res["problems"]))
        # one source's support moved: some relation unit differs
        s = sorted(self.w.support)[0]
        moved = {**self.w.support, s: type(self.w.support[s])(0.123456)}
        self.assertFalse(check_f4(self.w.world, self.ctx, enc, moved, interface_facts, ALPHAS)["ok"])

    def test_f4_sees_a_bad_interface(self):
        enc = self.w.systems["given"].encoding
        res = check_f4(self.w.world, self.ctx, enc, self.ctx.support, lambda units, alpha: {}, [0.5])
        self.assertFalse(res["ok"])
        self.assertTrue(any("interface facts" in p for p in res["problems"]))

    def test_f5_sees_a_decoder_that_disagrees(self):
        class Out:
            def verdict(self, atom):
                return Belnap.U

        with mock.patch.object(C, "decode_encoding", lambda ctx, enc: Out()):
            ok, detail = C.f5_check(self.w)
        self.assertFalse(ok)
        self.assertIn("decoder", detail)


if __name__ == "__main__":
    unittest.main()
