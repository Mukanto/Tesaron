"""A39 (PREREG_v0.6 section 3.3, R1-8; A.9): the secondary T-2 analyses on v0.6 worlds: T-2-L (v0.5's rule), the conservative line, H_min(N_d),
T-2-Flat and the reading table. The frozen v0.5 functions are imported, never copied. Hand-built statements; expected values worked out on
paper or taken from the frozen Wilson function (audit.aggregate.wilson_lower) and the PLAN table of H_min."""

import ast
import json
import re
import unittest
from fractions import Fraction
from pathlib import Path

from audit.aggregate import wilson_lower
from audit.v05 import statements as S5
from audit.v05.runner import arms as A
from audit.v06.confirm import t2 as T2
from audit.v06.outer import WorldInputs
from tesaron.atoms import Atom
from tesaron.enums import Belnap, Channel
from tests.test_v06_confirm_desc_common import fixture_labels, fixture_record
from tests.test_v06_confirm_report import PREREG_N, norm

F = Fraction
ROOT = Path(__file__).resolve().parent.parent
PREREG = (ROOT / "prereg" / "PREREG_v0.6.md").read_text(encoding="utf-8")


def statements(n, wrong_by_rank):
    """n statements of distinct degrees (rank 0 the lowest); the ranks in `wrong_by_rank` are wrong. Returns (statements, labels)."""
    out, labels = [], {}
    for k in range(n):
        atom = Atom("r0", (f"e{k}", f"x{k}"))
        st = S5.Statement(atom, Belnap.T, 0.5 + k / (2 * n + 2), False)
        out.append(st)
        labels[(Channel.POS, atom)] = k not in wrong_by_rank
    return out, labels


def world(outcome, sizes=(20, 20, 20), flat=F(1)):
    return T2.WorldT2(outcome, sizes, None, sum(sizes), 0, flat if outcome != "UNDEFINED" else None)


class WorldOutcomeTests(unittest.TestCase):
    def test_holds_fails_and_undefined_by_hand(self):
        # 60 distinct degrees: bands of 20 (lowest 20 = band 0, next 20 = band 1, highest 20 = band 2)
        holds = T2.world_outcome(*statements(60, set(range(0, 10)) | set(range(20, 28)) | set(range(40, 44))))
        self.assertEqual((holds.outcome, holds.band_sizes, holds.errors), ("HOLDS", (20, 20, 20), (F(1, 2), F(2, 5), F(1, 5))))
        self.assertEqual((holds.n_statements, holds.n_wrong), (60, 22))
        fails = T2.world_outcome(*statements(60, set(range(0, 10)) | set(range(20, 32))))  # e = (1/2, 3/5, 0): e1 > e0 + 1/20
        self.assertEqual((fails.outcome, fails.errors), ("FAILS", (F(1, 2), F(3, 5), F(0))))
        edge = T2.world_outcome(*statements(60, set(range(0, 10)) | set(range(20, 31))))  # e1 = 11/20 = e0 + 1/20: HOLDS (exact)
        self.assertEqual(edge.outcome, "HOLDS")
        undefined = T2.world_outcome(*statements(59, set()))  # bands (20, 19, 20): one band below 20
        self.assertEqual((undefined.outcome, undefined.band_sizes, undefined.errors, undefined.flat), ("UNDEFINED", (20, 19, 20), None, None))

    def test_the_flat_probability_of_a_defined_world_is_the_frozen_functions(self):
        no_wrong = T2.world_outcome(*statements(60, set()))
        self.assertEqual(no_wrong.flat, F(1))  # no wrong statement: every placement HOLDS
        some = T2.world_outcome(*statements(60, set(range(0, 10)) | set(range(20, 28)) | set(range(40, 44))))
        self.assertEqual(some.flat, A.flat_profile_probability((20, 20, 20), 22, A.TOLERANCE))

    def test_a_claim_is_positive_for_t_and_negative_for_f(self):
        atom = Atom("r0", ("e0", "x0"))
        self.assertEqual(T2.claim_of(S5.Statement(atom, Belnap.T, 0.7, False)), (Channel.POS, atom))
        self.assertEqual(T2.claim_of(S5.Statement(atom, Belnap.F, 0.7, False)), (Channel.NEG, atom))


class HMinTests(unittest.TestCase):
    def test_the_plan_table_and_the_n_30_value(self):
        for n, need in ((50, 45), (100, 87), (150, 129), (200, 170), (500, 415), (30, 28)):
            self.assertEqual(T2.h_min(n), need, n)

    def test_h_min_meets_the_wilson_criterion_and_one_less_does_not(self):
        for n in (16, 30, 50, 100, 150, 200, 500):
            h = T2.h_min(n)
            self.assertGreaterEqual(wilson_lower(h, n), 0.80, n)  # the frozen v0.5 function: the independent oracle
            self.assertLess(wilson_lower(h - 1, n), 0.80, n)


class AggregationTests(unittest.TestCase):
    def test_v05s_rule_the_conservative_line_and_the_table_by_hand(self):
        worlds = [world("HOLDS")] * 28 + [world("FAILS")] * 2  # N = 30 defined worlds, H_d = 28
        res = T2.run(worlds)
        self.assertEqual((res.n_planned, res.n_defined, res.n_undefined, res.n_holds), (30, 30, 0, 28))
        self.assertEqual(res.decision, "HOLDS")
        self.assertEqual(res.row["wilson_lower"], wilson_lower(28, 30))
        self.assertEqual(res.row_all["wilson_lower"], wilson_lower(28, 30))
        self.assertEqual(res.h_min, 28)
        worse = T2.run([world("HOLDS")] * 27 + [world("FAILS")] * 3)
        self.assertEqual((worse.n_holds, worse.decision), (27, "not HOLDS"))  # one HOLDS short of H_min(30) = 28

    def test_fewer_than_16_defined_worlds_is_insufficient_and_undefined_worlds_are_never_holds(self):
        worlds = [world("HOLDS")] * 15 + [world("UNDEFINED", (30, 19, 11))] * 15
        res = T2.run(worlds)
        self.assertEqual((res.n_planned, res.n_defined, res.n_undefined, res.n_holds), (30, 15, 15, 15))
        self.assertEqual(res.decision, "insufficient worlds")
        self.assertEqual(res.row_all["wilson_lower"], wilson_lower(15, 30))  # the conservative line: L(H_d, N) over all N worlds
        self.assertLess(res.row_all["wilson_lower"], 0.80)
        self.assertEqual(res.undefined_by_smallest_band, {11: 15})  # the structural reason, counts only
        self.assertEqual(res.h_min, T2.h_min(15))

    def test_the_conservative_line_can_fail_while_the_main_rule_holds(self):
        worlds = [world("HOLDS")] * 18 + [world("UNDEFINED", (20, 19, 21))] * 12  # defined: 18 of 18 HOLD
        res = T2.run(worlds)
        self.assertEqual(res.decision, "HOLDS")  # v0.5's rule excludes the undefined worlds from the share
        self.assertGreaterEqual(res.row["wilson_lower"], 0.80)
        self.assertLess(res.row_all["wilson_lower"], 0.80)  # the conservative line counts them as failures

    def test_the_flat_benchmark_is_over_the_defined_worlds_and_uses_the_frozen_functions(self):
        worlds = [world("HOLDS", flat=F(1, 2)), world("FAILS", flat=F(1, 4)), world("UNDEFINED", (30, 19, 11))]
        res = T2.run(worlds)
        flat = res.flat
        self.assertEqual((flat["n_defined"], flat["n_holds"], flat["sum_p"]), (2, 1, F(3, 4)))
        self.assertEqual(flat["p_at_least_h_d"], F(5, 8))  # P(X >= 1) = 1 - (1/2)(3/4) = 5/8 for independent trials 1/2 and 1/4
        self.assertEqual(flat["q95"], A.quantile_95([F(1, 2), F(1, 4)]))
        self.assertEqual(T2.run([]).flat["n_defined"], 0)

    def test_no_worlds_at_all(self):
        res = T2.run([])
        self.assertEqual((res.n_planned, res.decision), (0, "insufficient worlds"))


class FrozenImportsTests(unittest.TestCase):
    def test_the_frozen_functions_are_imported_never_copied(self):
        self.assertIs(T2.A.wilson_row, A.wilson_row)
        self.assertIs(T2.A.flat_profile_probability, A.flat_profile_probability)
        self.assertIs(T2.S5.statements, S5.statements)
        tree = ast.parse(Path(T2.__file__).read_text(encoding="utf-8"))
        defined = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        for frozen in ("band_outcome", "wilson_row", "undefined_as_fails_row", "flat_profile_probability", "poisson_binomial",
                       "tail_at_least", "quantile_95", "wilson_lower", "statements", "survival_cut_sweep"):
            self.assertNotIn(frozen, defined)

    def test_the_three_frozen_v05_files_it_reaches_are_pinned_and_unchanged(self):
        import hashlib
        import os

        files = json.loads((ROOT / "prereg/v05/FREEZE_v0.5.json").read_text(encoding="utf-8"))["files"]
        pinned = {os.path.normpath(ROOT / "prereg/v05" / k): v for k, v in files.items()}
        for rel in ("audit/v05/t2.py", "audit/v05/runner/__init__.py", "audit/v05/runner/arms.py", "audit/v05/statements.py"):
            path = ROOT / rel
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), pinned[os.path.normpath(path)], rel)


class InSampleStatementsTests(unittest.TestCase):
    def test_the_fixture_world_by_hand(self):
        """No conflict in the fixture: every source has n_s = 1 and c_s = 0, so d_s = (1 - 0 + 1) / (1 + 2) = 2/3. The units: the four class
        atoms at 0.9 (observed) and the eight reported r0 atoms at 2/3; the rule derives the eight r1 atoms at 2/3: 20 statements, all T."""
        record = fixture_record()
        inputs = WorldInputs(reports=record.folds[0].eval_reports, class_units=record.inputs.class_units, rules=record.inputs.rules,
                             vocab=record.inputs.vocab, sources=record.inputs.sources)
        statements_ = T2.insample_statements(inputs)
        self.assertEqual(len(statements_), 20)
        self.assertTrue(all(s.value is Belnap.T for s in statements_))
        by_pred = {}
        for s in statements_:
            by_pred.setdefault(s.atom.pred, []).append(s)
        self.assertEqual({k: len(v) for k, v in by_pred.items()}, {"c0": 4, "r0": 8, "r1": 8})
        self.assertTrue(all(abs(s.degree - 0.9) < 1e-12 for s in by_pred["c0"]))
        self.assertTrue(all(abs(s.degree - 2 / 3) < 1e-12 for s in by_pred["r0"] + by_pred["r1"]))
        self.assertEqual([s.derived for s in by_pred["r1"]], [True] * 8)  # only the derived atoms are "derived" in v0.5's sense
        self.assertEqual([s.derived for s in by_pred["r0"]], [False] * 8)


class ReadingTableTests(unittest.TestCase):
    def test_the_table_and_the_fixed_sentence_are_verbatim_in_the_prereg(self):
        self.assertIn(norm(T2.READING_FIXED_SENTENCE), PREREG_N)
        for h1, t2_, reading in T2.READING_ROWS:
            self.assertIn(f"| {h1} | {t2_} | {reading} |", PREREG_N, (h1, t2_))
        self.assertEqual(len(T2.READING_ROWS), 4)
        text = Path(ROOT / "prereg/PREREG_v0.6.md").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"\| (?:not )?supported \| (?:holds|fails) \|", text)), 4)

    def test_the_prereg_table_has_exactly_these_four_rows_and_none_says_rejected(self):
        lines = [line.strip() for line in PREREG.split("\n")]
        self.assertEqual(lines.count("| H1 | T-2-L (in-sample) | Reading |"), 1)
        start = lines.index("| H1 | T-2-L (in-sample) | Reading |") + 2  # past the header and its separator
        end = next(k for k in range(start, len(lines)) if not lines[k].startswith("|"))
        rows = lines[start:end]
        self.assertEqual(rows, [f"| {h1} | {t2_} | {reading} |" for h1, t2_, reading in T2.READING_ROWS])
        self.assertEqual(len(rows), 4)
        self.assertFalse(any("rejected" in row.lower() for row in rows))

    def test_the_interpretation_prints_the_table_verbatim_with_the_applicable_row_marked(self):
        from audit.v06.confirm import report as R
        from audit.v06.confirm.h1 import H1Result

        class Further:
            t2 = T2.run([world("HOLDS")] * 28 + [world("FAILS")] * 2)

        def data(reject):
            return R.ReportData(h1=H1Result(30, 29, F(3, 5), F(1, 100), 5.0, 0.0, 1.7, reject, False), further=Further())

        lines = R.interpretation_lines(data(True))
        self.assertEqual(lines[:4], [R.INTERPRETATION_HEADING, T2.READING_FIXED_SENTENCE, "| H1 | T-2-L (in-sample) | Reading |", "|---|---|---|"])
        self.assertIn(lines[2], [line.strip() for line in PREREG.split("\n")])  # the heading as the PREREG prints it
        for index, (h1, t2_, reading) in enumerate(T2.READING_ROWS):
            row = f"| {h1} | {t2_} | {reading} |"
            self.assertIn(row, norm(" ".join(lines)).replace("=> ", ""))  # the row text is verbatim; the marker is a prefix
            self.assertIn(("=> " if index == 0 else "") + row, lines)  # H1 supported, T-2 holds: row 0 is marked, no other row is
        self.assertIn("Applicable row: H1 supported, T-2 holds: " + T2.READING_ROWS[0][2], lines)
        self.assertEqual(sum(1 for line in lines if line.startswith("=> ")), 1)
        lines = R.interpretation_lines(data(False))
        self.assertIn("=> | not supported | holds | " + T2.READING_ROWS[2][2] + " |", lines)
        self.assertIn(norm(T2.READING_FIXED_SENTENCE), PREREG_N)
        for row in T2.READING_ROWS:
            self.assertIn(norm(row[2]), PREREG_N)


class SeededPermutationTests(unittest.TestCase):
    """2b-1 (a): T-2-S calls the frozen v0.5 permutation function unchanged, with the seeder of the seed table."""

    CORE = "0123456789abcdef" * 4
    SALT = "fedcba9876543210" * 4

    def table(self):
        from audit.v06.confirm import seeds as SEEDS

        return SEEDS.SeedTable.from_salt(self.CORE, self.SALT)

    def test_the_permutation_of_attempt_i_and_p_uses_the_table_seed_of_20_i_plus_p(self):
        import numpy as np

        from audit.v05.runner import variants as V5

        table = self.table()
        sd = table.seeder()
        for i, p in ((0, 0), (5, 7), (63, 19)):
            expected = tuple(int(x) for x in np.random.Generator(np.random.PCG64(table.seed("perm", 20 * i + p))).permutation(8))
            self.assertEqual(V5.permutation_of(sd, i, p), expected)  # the frozen function, PCG64 and permutation(8), v0.5's mapping
        self.assertEqual(len(V5.permutations_of(sd, 5, 8)), 20)

    def test_the_seeder_is_the_only_seed_mechanism_and_refuses_everything_else(self):
        from audit.v05.runner import variants as V5

        sd = self.table().seeder()
        with self.assertRaises(ValueError):
            sd("world", 0)
        with self.assertRaises(ValueError):
            V5.permutation_of(sd, 64, 0)  # raw attempt index 64: 20 * 64 = 1280 is outside the table
        self.assertEqual(sorted(V5.permutation_of(sd, 63, 19)), list(range(8)))

    def test_world_statements_use_the_raw_attempt_index_and_the_labels_are_not_needed_for_them(self):
        from unittest import mock

        from audit.v05.runner import variants as V5

        record = fixture_record()
        inputs = WorldInputs(reports=record.folds[0].eval_reports, class_units=record.inputs.class_units, rules=record.inputs.rules,
                             vocab=record.inputs.vocab, sources=record.inputs.sources)
        seen = []
        real = V5.permutations_of

        def spy(sd, draw, n=8):
            seen.append((draw, sd))
            return real(sd, draw, n)

        table = self.table()
        with mock.patch.object(T2.V5, "permutations_of", spy):
            ws = T2.world_statements(inputs, record, 17, table)
        self.assertEqual([d for d, _ in seen], [17])  # the raw attempt index, whatever the world's rank among the eligible ones
        self.assertEqual(len(ws.s), 20)
        self.assertEqual(len(ws.folds), 4)
        # the permuted statement sets differ from the in-sample one only through the degrees: the same atoms here (no conflicts)
        self.assertEqual({st.atom for st in ws.s[0]}, {st.atom for st in ws.l})

    def test_the_frozen_variants_file_is_pinned_and_unchanged(self):
        import hashlib
        import os

        files = json.loads((ROOT / "prereg/v05/FREEZE_v0.5.json").read_text(encoding="utf-8"))["files"]
        pinned = {os.path.normpath(ROOT / "prereg/v05" / k): v for k, v in files.items()}
        path = ROOT / "audit/v05/runner/variants.py"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), pinned[os.path.normpath(path)])

    def test_the_shuffle_block_by_hand(self):
        # two worlds with a defined T-2-L, one HOLDS and one FAILS; permutation outcomes: world A 12 HOLDS, 6 FAILS, 2 UNDEFINED;
        # world B 4 HOLDS, 16 FAILS. n_holds = 1; corrected probabilities (12 + 1) / 21 and (4 + 1) / 21;
        # P(X >= 1) = 1 - (8/21)(16/21) = 1 - 128/441 = 313/441; sum h_w = 12/20 + 4/20 = 4/5; undefined permutations 2
        a = T2.WorldT2("HOLDS", (20, 20, 20), None, 60, 20, F(1), s_outcomes=("HOLDS",) * 12 + ("FAILS",) * 6 + ("UNDEFINED",) * 2,
                       fold_outcomes=("HOLDS",) * 4)
        b = T2.WorldT2("FAILS", (20, 20, 20), None, 60, 20, F(1, 2), s_outcomes=("HOLDS",) * 4 + ("FAILS",) * 16, fold_outcomes=("HOLDS",) * 4)
        c = T2.WorldT2("UNDEFINED", (30, 19, 11), None, 60, 20, None, s_outcomes=("HOLDS",) * 20, fold_outcomes=("HOLDS",) * 4)
        block = T2.shuffle_block([a, b, c])  # the undefined world is not in the block
        self.assertEqual(block, {"n_defined_t2": 2, "n_holds": 1, "sum_h": F(4, 5), "sum_u": 2, "p_at_least": F(313, 441)})
        self.assertIsNone(T2.shuffle_block([world("HOLDS")]))  # no permutation outcomes


class CrossFittedTests(unittest.TestCase):
    """2b-2 (a): four rows, never pooled, Wilson lower bound over the defined results only, no decision."""

    def test_four_rows_by_hand_with_the_frozen_wilson_bound_over_the_defined_results(self):
        worlds = []
        for k in range(30):  # fold 0: 24 HOLDS, 3 FAILS, 3 undefined; fold 1: 30 HOLDS; fold 2: all undefined; fold 3: 10 HOLDS, 20 FAILS
            f0 = "HOLDS" if k < 24 else "FAILS" if k < 27 else "UNDEFINED"
            f3 = "HOLDS" if k < 10 else "FAILS"
            worlds.append(T2.WorldT2("HOLDS", (20, 20, 20), None, 60, 0, F(1), s_outcomes=("HOLDS",) * 20,
                                     fold_outcomes=(f0, "HOLDS", "UNDEFINED", f3)))
        rows = T2.run(worlds).cross_fitted
        self.assertEqual(len(rows), 4)
        self.assertEqual([(r["n_holds"], r["n_fails"], r["n_undefined"], r["n_defined"]) for r in rows],
                         [(24, 3, 3, 27), (30, 0, 0, 30), (0, 0, 30, 0), (10, 20, 0, 30)])
        self.assertEqual(rows[0]["wilson_lower"], wilson_lower(24, 27))  # the denominator is the defined results: undefined is not a FAILS
        self.assertNotEqual(rows[0]["wilson_lower"], wilson_lower(24, 30))
        self.assertEqual(rows[1]["wilson_lower"], wilson_lower(30, 30))
        self.assertIsNone(rows[2]["wilson_lower"])  # nothing evaluable
        self.assertEqual(rows[3]["wilson_lower"], wilson_lower(10, 30))
        for r in rows:
            self.assertEqual(r["status"], "descriptive; not a T-2 decision; not compared with v0.5")
            self.assertEqual(set(r), {"fold", "n_holds", "n_fails", "n_undefined", "n_defined", "wilson_lower", "status"})  # no decision field
        self.assertIn(norm("descriptive; not a T-2 decision; not compared with v0.5"), PREREG_N)

    def test_the_wilson_level_is_that_of_the_frozen_v05_function_not_truth_gates(self):
        self.assertEqual(wilson_lower(30, 30), A.wilson_row(["HOLDS"] * 30)["wilson_lower"])
        from audit import aggregate

        self.assertAlmostEqual(aggregate.Z_95_ONE_SIDED, 1.6448536, places=6)  # the one-sided 95% level of the frozen function
        self.assertNotEqual(wilson_lower(24, 27), 0.0)

    def test_the_fold_statements_are_those_of_the_fold_s_own_atoms_only(self):
        record = fixture_record()
        inputs = WorldInputs(reports=record.folds[0].eval_reports, class_units=record.inputs.class_units, rules=record.inputs.rules,
                             vocab=record.inputs.vocab, sources=record.inputs.sources)

        class Table:
            def seeder(self):
                return lambda role, index: 12345 + index

        record = type(record)(record.inputs, 0, {a: k % 4 for k, a in enumerate(sorted({r.atom for r in record.folds[0].eval_reports}))},
                              record.folds)
        ws = T2.world_statements(inputs, record, 0, Table())
        for f in range(4):
            for st in ws.folds[f]:
                self.assertEqual(record.assignment[st.atom], f)  # class atoms (in no fold) and the atoms of other folds are left out
        # the degrees 0.3 of the odd sources lie below v0.5's 0.50 floor: only the atoms of the even sources (atoms 0, 2, 4, 6, in folds
        # 0, 2, 0, 2) have a statement; no c0 statement (class atoms are in no fold) and no r1 atom (not in this split) either
        self.assertEqual([len(x) for x in ws.folds], [2, 0, 2, 0])
        self.assertTrue(all(st.atom.pred == "r0" for x in ws.folds for st in x))


class ReadingFunctionTests(unittest.TestCase):
    def h1(self, reject):
        from audit.v06.confirm.h1 import H1Result

        return H1Result(30, 29, F(3, 5), F(1, 100), 5.0, 0.0, 1.7, reject, False)

    def test_each_row_and_each_no_row_case_has_its_own_fixture(self):
        self.assertEqual(T2.reading(self.h1(True), "HOLDS"), ("row", 0))
        self.assertEqual(T2.reading(self.h1(True), "not HOLDS"), ("row", 1))
        self.assertEqual(T2.reading(self.h1(False), "HOLDS"), ("row", 2))
        self.assertEqual(T2.reading(self.h1(False), "not HOLDS"), ("row", 3))
        self.assertEqual(T2.reading(None, "HOLDS"), ("none", [T2.NO_H1]))  # H1 has no verdict only
        self.assertEqual(T2.reading(self.h1(True), "insufficient worlds"), ("none", [T2.NO_T2]))  # T-2 has no decision only
        self.assertEqual(T2.reading(None, "insufficient worlds"), ("none", [T2.NO_H1, T2.NO_T2]))  # both
        self.assertEqual(T2.reading(self.h1(True), "something else"), ("uncovered",))  # both have a result, no row covers it

    def test_the_row_of_h1_supported_or_not_is_the_marked_and_the_applicable_one(self):
        from audit.v06.confirm import report as R

        class Further:
            def __init__(self, decision):
                self.t2 = type("T", (), {"decision": decision})()

        cases = [(True, "HOLDS", "supported", "holds"), (True, "not HOLDS", "supported", "fails"),
                 (False, "HOLDS", "not supported", "holds"), (False, "not HOLDS", "not supported", "fails")]
        for reject, decision, h1_word, t2_word in cases:
            verdict = T2.reading(self.h1(reject), decision)
            self.assertEqual(verdict[0], "row")
            self.assertEqual(T2.READING_ROWS[verdict[1]][:2], (h1_word, t2_word))
            lines = R.interpretation_lines(R.ReportData(h1=self.h1(reject), further=Further(decision)))
            marked = [line for line in lines if line.startswith("=> ")]
            self.assertEqual(len(marked), 1)
            a, b, c = marked[0][len("=> | "):-len(" |")].split(" | ")
            self.assertEqual((a, b), (h1_word, t2_word))
            self.assertEqual(lines[-1], f"Applicable row: H1 {a}, T-2 {b}: {c}")

    def test_the_fixed_sentences_are_verbatim_in_the_prereg(self):
        for text in (T2.NO_ROW_PREFIX.strip(), T2.NO_H1, T2.NO_T2, T2.UNCOVERED_SENTENCE):
            self.assertIn(norm(text), PREREG_N)
        self.assertEqual(T2.NO_ROW_PREFIX, "No row of the H1 × T-2 reading table applies: ")

    def test_the_interpretation_prints_each_case(self):
        from audit.v06.confirm import report as R

        class Further:
            def __init__(self, decision):
                self.t2 = type("T", (), {"decision": decision})()

        cases = [(self.h1(True), "insufficient worlds", T2.NO_ROW_PREFIX + T2.NO_T2),
                 (None, "HOLDS", T2.NO_ROW_PREFIX + T2.NO_H1),
                 (None, "insufficient worlds", T2.NO_ROW_PREFIX + T2.NO_H1 + " " + T2.NO_T2),
                 (self.h1(False), "other", T2.UNCOVERED_SENTENCE)]
        for h1, decision, sentence in cases:
            lines = R.interpretation_lines(R.ReportData(h1=h1, further=Further(decision)))
            self.assertEqual(lines[-1], sentence)
            self.assertFalse(any(line.startswith("=> ") for line in lines))  # no row is marked
            self.assertEqual(sum(1 for line in lines if line.startswith("| ") and "|---|" not in line and "| H1 |" not in line), 4)


# the wording the printed report no longer holds (PREREG 3.2, V4): H1 is the claim, so it is "supported" or "not supported"
OLD_H1_WORDING = ("rejection of h1", "h1 is rejected", "h1 is not rejected", "h1 rejected", "h1 not rejected", "h1 rejection")


def old_h1_wording(lines) -> list:
    text = " ".join(" ".join(lines).split()).lower()
    return [phrase for phrase in OLD_H1_WORDING if phrase in text]


class PrintedWordingTests(unittest.TestCase):
    def printed(self, n_eligible, n_required, reverse=False, pad=0):
        from audit.v06.confirm import attempts as AT
        from audit.v06.confirm import primary as P
        from audit.v06.confirm import report as R
        from audit.v06.ttest import t_crit_95

        labels = fixture_labels()
        if reverse:  # every label turned over: the world value is 1 - 5/6, so H1 is not supported
            labels = tuple({claim: not value for claim, value in fold.items()} for fold in labels)
        attempts = [AT.AttemptRecord(i, "eligible", record=fixture_record(), labels=labels, t2=T2.WorldT2(
            "HOLDS", (20, 20, 20), None, 60, 0, F(1), s_outcomes=("HOLDS",) * 20, fold_outcomes=("HOLDS",) * 4))
                    for i in range(n_eligible)]
        attempts += [AT.AttemptRecord(n_eligible + i, "generation_failed") for i in range(pad)]
        result = AT.AttemptsResult(tuple(attempts), tuple(range(n_eligible)), (), n_required, max(n_required, len(attempts)), (), None)
        res = P.analyze(result, 2451656541, crit=t_crit_95(max(n_eligible - 1, 1)))
        return res.outcome, R.lines(res.outcome, P.report_data(res))

    def test_the_search_finds_the_old_sentences(self):
        self.assertEqual(old_h1_wording(["On the basis of ... considerations, rejection of H1 may be", "expected."]), ["rejection of h1"])
        self.assertEqual(old_h1_wording(["If H1 is not rejected, this would be a meaningful finding."]), ["h1 is not rejected"])
        self.assertEqual(old_h1_wording(["requiring H1 rejection followed by H3 rejection"]), ["h1 rejection"])
        self.assertEqual(old_h1_wording(["Applicable row: H1 rejected, T-2 holds"]), ["h1 rejected"])
        self.assertEqual(old_h1_wording(["Applicable row: H1 not rejected, T-2 holds"]), ["h1 not rejected"])
        self.assertEqual(old_h1_wording(["Results wording: IF H1 IS REJECTED"]), ["h1 is rejected"])

    def test_no_complete_report_speaks_of_h1_as_rejected(self):
        from audit.v06.confirm import report as R
        from audit.v06.confirm import verdict as VD

        for outcome, args, row in ((VD.SUPPORTED, (16, 16), "supported"), (VD.NOT_SUPPORTED, (16, 16, True), "not supported"),
                                   (VD.NOT_ENOUGH, (2, 3, False, 3), None)):
            found, lines = self.printed(*args)
            self.assertEqual(found, outcome)
            self.assertEqual(old_h1_wording(lines), [], outcome)
            if row is None:
                self.assertNotIn(R.INTERPRETATION_HEADING, lines)
            else:
                self.assertIn(R.INTERPRETATION_HEADING, lines)
                self.assertIn(f"Applicable row: H1 {row}, T-2 holds: ", "\n".join(lines))


if __name__ == "__main__":
    unittest.main()
