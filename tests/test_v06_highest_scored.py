"""PREREG_v0.6 section 3.3, "The highest-scored claims, L arm only" (V1; Appendix A, A39c): `audit.v06.highest_scored`. The expected values are by
hand: on one component with ties at the cut, on a synthetic package of two worlds written here, and on the package of a small synthetic production
by the production code (the rehearsal driver; development worlds, synthetic labels). No real label and no sealed file."""

import ast
import contextlib
import functools
import hashlib
import io
import json
import shutil
import stat
import os
import sys
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path
from unittest import mock

from audit.v06 import highest_scored as HS
from audit.v06 import prr_rehearsal as R
from audit.v06.confirm.package import canonical_bytes
from audit.v06.confirm.summary import summarize

ROOT = Path(__file__).resolve().parent.parent


def rmtree(path):
    def onexc(function, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        function(p)

    shutil.rmtree(path, onexc=onexc)


# ------------------------------------------------------------------------------------------------ a synthetic package of two worlds
# the same four folds in every fold of a world: {claim: (group, score)}; the truth of each atom; (POS, a) is correct iff true, (NEG, a) iff false
TRUTH = {"c0(x)": True, "c0(y)": False, "r0(a,b)": True, "r1(a,b)": True, "r1(c,d)": True}
WORLD_A = {"POS c0(x)": ("OC", 0.9), "POS c0(y)": ("OC", 0.4), "POS r0(a,b)": ("OR", 0.8), "NEG r0(a,b)": ("OR", 0.8), "POS r1(a,b)": ("D", 0.2),
           "NEG r1(c,d)": ("D", 0.6)}
WORLD_B = {**WORLD_A, "POS c0(x)": ("OC", 0.4), "POS c0(y)": ("OC", 0.9)}
# AUC of world A: OC 1 (0.9 correct over 0.4 wrong), OR 1/2 (a tie), D 0 (correct 0.2 under wrong 0.6); world B: OC 0, the rest alike
CELLS = {"A": {"OC": (1, 1, 1, 0, "1/1"), "OR": (1, 1, 0, 1, "1/2"), "D": (1, 1, 0, 0, "0/1")},
         "B": {"OC": (1, 1, 0, 0, "0/1"), "OR": (1, 1, 0, 1, "1/2"), "D": (1, 1, 0, 0, "0/1")}}  # n_correct, n_wrong, wins, ties, auc
SELECTED = [0, 2]  # attempt 1 was not selected


def package(folder: Path, change_results=None, change_inputs=None, rehash=True) -> Path:
    folder.mkdir(parents=True)
    (folder / "F3_INPUTS").mkdir()
    inputs = {f"attempt_{k:02d}.json": {"attempt": k, "truth": dict(TRUTH)} for k in range(3)}
    hashes = {name: hashlib.sha256(canonical_bytes(doc)).hexdigest() for name, doc in inputs.items()}
    if change_inputs:
        change_inputs(inputs)
    if rehash:
        hashes = {name: hashlib.sha256(canonical_bytes(doc)).hexdigest() for name, doc in inputs.items()}
    for name, doc in inputs.items():
        (folder / "F3_INPUTS" / name).write_bytes(canonical_bytes(doc))
    manifest = canonical_bytes({"format": "tesaron-v0.6-prr-inputs-1", "files": hashes})
    (folder / "F3_INPUTS" / "MANIFEST.json").write_bytes(manifest)
    worlds, attempts = [], []
    for k, name in ((0, "A"), (1, "A"), (2, "B")):
        claims = WORLD_A if name == "A" else WORLD_B
        attempts.append({"attempt": k, "folds": [{"fold": f, "claims": {t: {"group": g, "correct": True} for t, (g, _) in claims.items()}}
                                                 for f in range(4)]})
        if k in SELECTED:
            cell = {g: dict(zip(("n_correct", "n_wrong", "wins", "ties", "auc"), CELLS[name][g])) for g in ("OC", "OR", "D")}
            worlds.append({"attempt": k, "components_L": {g: cell[g]["auc"] for g in cell},
                           "folds": [{"fold": f, "auc_L": json.loads(json.dumps(cell)), "scores_L": {t: repr(s) for t, (_, s) in claims.items()}}
                                     for f in range(4)]})
    results = {"outcome": "not_supported", "inputs_manifest_sha256": hashlib.sha256(manifest).hexdigest(), "selection": {"selected": list(SELECTED)},
               "attempts": attempts, "worlds": worlds, "components": {"OC": {"mean": "1/2"}, "OR": {"mean": "1/2"}, "D": {"mean": "0/1"}}}
    if change_results:
        change_results(results)
    (folder / "RESULTS.json").write_bytes(canonical_bytes(results))
    return folder


class SetTests(unittest.TestCase):
    def test_a_component_with_ties_at_the_cut_by_hand(self):
        # 23 claims: k = ceil(23/10) = 3, the 3rd largest score is 0.8, and all three claims at 0.8 belong to the set with the one at 0.9
        rows = [(0.9, False), (0.8, True), (0.8, False), (0.8, True)] + [(0.7, False)] * 3 + [(0.1, True)] * 16
        got = HS.highest_set(rows)
        self.assertEqual((got["n_claims"], got["n_wrong"], got["n_set"], got["n_set_wrong"]), (23, 5, 4, 2))
        self.assertEqual((got["error_rate_set"], got["error_rate_component"], got["difference"], got["share"]), (F(1, 2), F(5, 23), F(13, 46), F(4, 23)))

    def test_the_cut_is_the_ceiling_of_a_tenth(self):
        for n, k in ((1, 1), (9, 1), (10, 1), (11, 2), (20, 2), (21, 3)):
            rows = [(i / 100, True) for i in range(n)]  # distinct scores: the set holds exactly k claims
            self.assertEqual(HS.highest_set(rows)["n_set"], k, n)
        whole = HS.highest_set([(0.5, True), (0.5, False), (0.5, False)])  # every score tied: the set is the component
        self.assertEqual((whole["n_set"], whole["difference"], whole["share"]), (3, F(0), F(1)))

    def test_the_auc_counts_ties_as_one_half_and_is_none_without_a_wrong_claim(self):
        got = HS.component_auc([(0.9, True), (0.5, True), (0.5, False), (0.1, False)])
        self.assertEqual((got["wins"], got["ties"], got["auc"]), (3, 1, F(7, 8)))
        self.assertIsNone(HS.component_auc([(0.9, True)])["auc"])

    def test_u4_is_the_summary_of_the_run(self):
        for values in ([], [F(3, 5)], [F(1, 2), F(3, 4)], [F(k, 64) for k in range(1, 31)], [F(1, 3), F(1, 7), F(9, 10)]):
            mine, theirs = HS.u4(values), summarize(values)
            text = lambda x: None if x is None else f"{x.numerator}/{x.denominator}"
            self.assertEqual((mine["n"], mine["mean"], mine["variance"], mine["median"], mine["q1"], mine["q3"]),
                             (theirs.n, text(theirs.mean), text(theirs.variance), text(theirs.median), text(theirs.q1), text(theirs.q3)))
            self.assertEqual(mine["sd"], None if theirs.sd is None else repr(theirs.sd))


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="hs_"))
        self.addCleanup(rmtree, self.tmp)
        self._n = 0

    def make(self, **kw):
        self._n += 1
        return package(self.tmp / f"p{self._n}", **kw)

    def refused(self, needle, **kw):
        with self.assertRaises(HS.Refused) as cm:
            HS.analyze(self.make(**kw))
        self.assertIn(needle, str(cm.exception))

    def test_the_values_of_the_synthetic_package_by_hand(self):
        doc = HS.analyze(self.make())
        self.assertEqual((doc["label"], doc["outcome"], doc["n_component_fold_aucs_reproduced"]),
                         ("descriptive, defined before the run, computed after it", "not_supported", 24))
        self.assertEqual([w["attempt"] for w in doc["worlds"]], [0, 2])
        a, b = doc["worlds"]
        self.assertEqual(a["folds"][3]["OC"], {"n_claims": 2, "n_wrong": 1, "n_set": 1, "n_set_wrong": 0, "error_rate_set": "0/1",
                                               "error_rate_component": "1/2", "difference": "-1/2", "share": "1/2"})
        self.assertEqual(a["mean"]["OR"], {"error_rate_set": "1/2", "error_rate_component": "1/2", "difference": "0/1", "share": "1/1"})  # a tie
        self.assertEqual(a["mean"]["D"], {"error_rate_set": "1/1", "error_rate_component": "1/2", "difference": "1/2", "share": "1/2"})
        self.assertEqual(b["mean"]["OC"], {"error_rate_set": "1/1", "error_rate_component": "1/2", "difference": "1/2", "share": "1/2"})
        oc = doc["summaries"]["OC"]["error_rate_set"]  # the values 0 and 1
        self.assertEqual((oc["n"], oc["mean"], oc["variance"], oc["median"], oc["q1"], oc["q3"]), (2, "1/2", "1/2", "1/2", "0/1", "1/1"))
        self.assertEqual(doc["summaries"]["D"]["difference"]["mean"], "1/2")
        self.assertEqual(sorted(doc["summaries"]), ["D", "OC", "OR"])  # the components are never averaged

    def test_a_published_auc_or_count_that_is_not_reproduced_is_refused(self):
        def fold_auc(r):
            r["worlds"][1]["folds"][2]["auc_L"]["D"]["auc"] = "1/1"

        def count(r):
            r["worlds"][0]["folds"][0]["auc_L"]["OR"]["ties"] = 0

        def score(r):
            r["worlds"][0]["folds"][0]["scores_L"]["POS c0(x)"] = "0.1"

        def world_component(r):
            r["worlds"][0]["components_L"]["OC"] = "1/2"

        def mean(r):
            r["components"]["D"]["mean"] = "1/2"

        for change, needle in ((fold_auc, "component D, attempt 2, fold 2"), (count, "component OR, attempt 0, fold 0"),
                               (score, "component OC, attempt 0, fold 0"), (world_component, "world component AUC of OC"),
                               (mean, "mean component AUC of D")):
            self.refused(needle, change_results=change)

    def test_the_labels_come_from_the_truth_map_of_the_inputs_and_the_inputs_are_those_of_the_results(self):
        def flip(inputs):
            inputs["attempt_00.json"]["truth"]["c0(x)"] = False

        self.refused("is not reproduced", change_inputs=flip)  # other labels, the manifest of the inputs made again
        with mock.patch.object(HS, "_reproduced", side_effect=AssertionError("not reached")):
            self.refused("differs from the manifest of the inputs", change_inputs=flip, rehash=False)
            self.refused("is not the one that RESULTS.json names", change_results=lambda r: r.update(inputs_manifest_sha256="0" * 64))

    def test_without_a_valid_verdict_or_with_a_missing_file_nothing_is_made(self):
        self.refused("there is no H1 verdict", change_results=lambda r: r.update(outcome="not_enough_eligible_worlds"))
        self.refused("form of a run package", change_results=lambda r: r.pop("worlds"))
        folder = self.make()
        (folder / "F3_INPUTS" / "attempt_02.json").unlink()
        with self.assertRaises(HS.Refused):
            HS.analyze(folder)
        with self.assertRaises(HS.Refused):
            HS.analyze(self.tmp / "nowhere")

    def test_the_command_writes_a_new_file_once_and_prints_nothing_when_it_refuses(self):
        folder, out = self.make(), self.tmp / "highest.json"
        self.assertEqual(HS.main([str(folder), "--out", str(out)]), 0)
        self.assertEqual(json.loads(out.read_bytes()), HS.analyze(folder))
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(HS.main([str(folder), "--out", str(out)]), 2)  # never overwritten
        shown, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(shown), contextlib.redirect_stderr(errors):
            self.assertEqual(HS.main([str(self.make(change_results=lambda r: r.update(outcome="invalid")))]), 1)
        self.assertEqual(shown.getvalue(), "")
        self.assertIn("refusing", errors.getvalue())

    def test_the_module_uses_the_standard_library_only(self):
        tree = ast.parse((ROOT / "audit" / "v06" / "highest_scored.py").read_text(encoding="utf-8"))
        names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        names |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertEqual({n.split(".")[0] for n in names} - set(sys.stdlib_module_names), set())


class ProductionPackageTests(unittest.TestCase):
    """The package that the production code writes (a small synthetic production of the rehearsal driver)."""

    def test_every_component_auc_of_the_package_is_reproduced(self):
        tmp = Path(tempfile.mkdtemp(prefix="hs_prod_"))
        self.addCleanup(rmtree, tmp)
        plan = R.Plan("smallplan", 2, 5, frozenset({2}), ((3, "H_lt_10"),), frozenset({1}), True, 6.313751514675043)  # eligible: 0 and 4
        clean_path = functools.partial(R.RUN.python_path_problem, {}, [], None)  # the module path of the machine is not asked
        with mock.patch.object(sys, "dont_write_bytecode", True), mock.patch.object(R.RUN, "python_path_problem", clean_path):
            made = R.produce(plan, tmp / "production", git_state=lambda repo: ("0" * 40, ""))
        self.assertEqual((made.exit_status, made.messages), (0, []))
        doc = HS.analyze(made.run_dir)
        results = json.loads((made.run_dir / "RESULTS.json").read_bytes())
        self.assertIn(doc["outcome"], ("supported", "not_supported"))
        self.assertEqual(doc["n_component_fold_aucs_reproduced"], 2 * 4 * 3)
        self.assertEqual([w["attempt"] for w in doc["worlds"]], results["selection"]["selected"])
        for world, kept in zip(doc["worlds"], results["worlds"]):
            for fold, original in zip(world["folds"], kept["folds"]):
                for g in ("OC", "OR", "D"):
                    cell = original["auc_L"][g]
                    self.assertEqual((fold[g]["n_claims"], fold[g]["n_wrong"]), (cell["n_correct"] + cell["n_wrong"], cell["n_wrong"]))
                    self.assertTrue(1 <= fold[g]["n_set"] <= fold[g]["n_claims"])


if __name__ == "__main__":
    unittest.main()
