"""v0.5: survival degrees (cut sweep == max-min fixpoint), statements, the derived flag and the decoder agreement.
Real worlds are development worlds (seeds 930000+)."""

import random
import unittest
from dataclasses import replace

from audit.checks import ALPHAS
from audit.v04.diagnosis import StudyCheckError
from audit.v05 import estimator as E
from audit.v05 import statements as S
from audit.v05.worlds import build_v05, check_valid_v05
from tesaron.atoms import Atom
from tesaron.decoder.datalog import Literal, Rule
from tesaron.degrees import Membership
from tesaron.enums import Belnap, Channel, ComputationalStatus, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tesaron.pipeline import decode_encoding

POS, NEG = Channel.POS, Channel.NEG
ENTS = ("e0", "e1", "e2")
VOCAB = frozenset([Atom(p, (e,)) for p in ("c0", "c1") for e in ENTS]
                  + [Atom(p, (x, y)) for p in ("r0", "r1") for x in ENTS for y in ENTS if x != y])
VARS = ("X", "Y", "Z")


def random_rules(rng):
    rules = []
    for i in range(rng.randint(1, 4)):
        body = []
        for _ in range(rng.randint(1, 2)):
            pred = rng.choice(("c0", "c1", "r0", "r1"))
            arity = 1 if pred.startswith("c") else 2
            body.append(Literal(pred, tuple(rng.choice(VARS) for _ in range(arity)), rng.choice((POS, NEG))))
        body_vars = sorted({v for lit in body for v in lit.args})
        pred = rng.choice(("c0", "c1", "r0", "r1"))
        arity = 1 if pred.startswith("c") else 2
        head = Literal(pred, tuple(rng.choice(body_vars) for _ in range(arity)), rng.choice((POS, NEG)))
        rules.append(Rule(f"R{i}", head, tuple(body)))
    return tuple(rules)


def random_degrees(rng):
    atoms = sorted(VOCAB)
    levels = [0.5, 0.55, 0.7, 0.8, 0.95]
    return {(rng.choice((POS, NEG)), rng.choice(atoms)): rng.choice(levels) for _ in range(rng.randint(3, 25))}


class SurvivalTests(unittest.TestCase):
    def test_randomized_small_cases_cut_sweep_equals_fixpoint(self):
        rng = random.Random(900001)
        derived = 0
        for _ in range(300):
            rules, degrees = random_rules(rng), random_degrees(rng)
            sweep = S.survival_cut_sweep(degrees, rules, VOCAB)
            fix = S.survival_fixpoint(degrees, rules, VOCAB)
            self.assertEqual(sweep, fix)
            S.assert_survival_equal(sweep, fix)
            for f, d in degrees.items():
                self.assertGreaterEqual(sweep[f], d)  # an initial fact survives at least at its own degree
            derived += len(sweep) - len(degrees)
        self.assertGreater(derived, 50)  # rules did fire

    def test_a_hand_case(self):
        a, b, c = Atom("c0", ("e0",)), Atom("r0", ("e0", "e1")), Atom("c1", ("e1",))
        rule = Rule("R", Literal("c1", ("Y",)), (Literal("r0", ("X", "Y")), Literal("c0", ("X",))))
        degrees = {(POS, a): 0.6, (POS, b): 0.9}
        s = S.survival_degrees(degrees, (rule,), VOCAB)
        self.assertEqual(s, {(POS, a): 0.6, (POS, b): 0.9, (POS, c): 0.6})  # min of the premises

    def test_a_fact_with_two_derivations_gets_the_larger(self):
        a, a2, b, c = Atom("c0", ("e0",)), Atom("c1", ("e0",)), Atom("r0", ("e0", "e1")), Atom("c1", ("e1",))
        r1 = Rule("R1", Literal("c1", ("Y",)), (Literal("r0", ("X", "Y")), Literal("c0", ("X",))))
        r2 = Rule("R2", Literal("c1", ("Y",)), (Literal("r0", ("X", "Y")), Literal("c1", ("X",))))
        degrees = {(POS, a): 0.6, (POS, a2): 0.8, (POS, b): 0.9}
        s = S.survival_degrees(degrees, (r1, r2), VOCAB)
        self.assertEqual(s[(POS, c)], 0.8)

    def test_inequality_is_caught(self):
        with self.assertRaises(StudyCheckError):
            S.assert_survival_equal({(POS, Atom("c0", ("e0",))): 0.7}, {(POS, Atom("c0", ("e0",))): 0.6})
        with self.assertRaises(StudyCheckError):
            S.assert_survival_equal({(POS, Atom("c0", ("e0",))): 0.7}, {})

    def test_empty(self):
        self.assertEqual(S.survival_degrees({}, (), VOCAB), {})


def unit(atom, pos=0.0, neg=0.0, status=EpistemicStatus.OBSERVED):
    return MeaningUnit(atom, Membership(pos), Membership(neg), ("x",), status)


class StatementTests(unittest.TestCase):
    A = {n: Atom("c0", (n,)) for n in ("a", "b", "c", "d", "e", "f")}

    def test_the_t_f_none_rule(self):
        self.assertEqual(S.statement_of(0.8, 0.6), (Belnap.T, 0.8))
        self.assertEqual(S.statement_of(0.6, 0.8), (Belnap.F, 0.8))
        self.assertIsNone(S.statement_of(0.7, 0.7))
        self.assertIsNone(S.statement_of(0.0, 0.0))
        self.assertEqual(S.statement_of(0.5, 0.0), (Belnap.T, 0.5))
        self.assertEqual(S.statement_of(0.0, 0.5), (Belnap.F, 0.5))

    def test_statements_and_the_derived_flag_from_a_survival_map(self):
        A = self.A
        survival = {
            (POS, A["a"]): 0.8, (NEG, A["a"]): 0.6,   # T 0.8, unit mu+ = 0.8: not derived (0.8 < 0.8 is false)
            (POS, A["b"]): 0.7, (NEG, A["b"]): 0.7,   # equal: no statement
            (NEG, A["c"]): 0.7,                       # F 0.7, unit mu- = 0.7: not derived
            (POS, A["d"]): 0.6,                       # T 0.6, no unit: derived
            (POS, A["e"]): 0.9,                       # T 0.9, unit mu+ = 0.6: derived
            (POS, A["f"]): 0.9, (NEG, A["f"]): 0.5,   # T 0.9, unit mu+ = 0.9 and mu- = 0.5: not derived
        }
        units = {A["a"]: unit(A["a"], 0.8), A["c"]: unit(A["c"], 0.0, 0.7), A["e"]: unit(A["e"], 0.6),
                 A["f"]: unit(A["f"], 0.9, 0.5)}
        got = {s.atom: s for s in S.statements_from_survival(survival, units)}
        self.assertEqual(sorted(got), [A["a"], A["c"], A["d"], A["e"], A["f"]])
        self.assertEqual((got[A["a"]].value, got[A["a"]].degree, got[A["a"]].derived), (Belnap.T, 0.8, False))
        self.assertEqual((got[A["c"]].value, got[A["c"]].degree, got[A["c"]].derived), (Belnap.F, 0.7, False))
        self.assertEqual((got[A["d"]].value, got[A["d"]].degree, got[A["d"]].derived), (Belnap.T, 0.6, True))
        self.assertEqual((got[A["e"]].value, got[A["e"]].degree, got[A["e"]].derived), (Belnap.T, 0.9, True))
        self.assertEqual((got[A["f"]].value, got[A["f"]].degree, got[A["f"]].derived), (Belnap.T, 0.9, False))

    def test_a_not_computed_unit_counts_as_no_unit(self):
        a = self.A["a"]
        units = {a: unit(a, 0.99, 0.0, ComputationalStatus.NOT_COMPUTED)}
        (st,) = S.statements_from_survival({(POS, a): 0.6}, units)
        self.assertTrue(st.derived)

    def test_statements_through_the_rules(self):
        c0e1, r01, c1e2 = Atom("c0", ("e1",)), Atom("r0", ("e1", "e2")), Atom("c1", ("e2",))
        vocab = frozenset({c0e1, r01, c1e2})
        rule = Rule("R", Literal("c1", ("Y",)), (Literal("r0", ("X", "Y")), Literal("c0", ("X",))))
        units = {c0e1: unit(c0e1, 0.6), r01: unit(r01, 0.8)}
        got = {s.atom: s for s in S.statements(units, (rule,), vocab)}
        self.assertEqual(got[c0e1].degree, 0.6)
        self.assertFalse(got[c0e1].derived)
        self.assertEqual(got[r01].degree, 0.8)
        self.assertEqual(got[c1e2].degree, 0.6)  # min over the premises
        self.assertTrue(got[c1e2].derived)
        self.assertEqual(got[c1e2].value, Belnap.T)

    def test_correct_uses_a_truth_function(self):
        a = self.A["a"]
        self.assertTrue(S.correct(Belnap.T, lambda x: True, a))
        self.assertFalse(S.correct(Belnap.T, lambda x: False, a))
        self.assertTrue(S.correct(Belnap.F, lambda x: False, a))
        self.assertFalse(S.correct(Belnap.F, lambda x: True, a))
        with self.assertRaises(StudyCheckError):
            S.correct(Belnap.B, lambda x: True, a)

    def test_correct_is_the_only_truth_taking_function(self):
        import inspect
        for name in S.__all__:
            obj = getattr(S, name)
            if inspect.isfunction(obj) and name != "correct":
                self.assertFalse([p for p in inspect.signature(obj).parameters if "truth" in p or "world" in p], name)


class RealWorldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = []
        for seed, m in ((930000, 3), (930001, 3), (930002, 5)):
            world, ctx, enc = build_v05(seed, seed + 10000, m)
            assert check_valid_v05(world, ctx, enc)[0]
            support, _ = E.estimate_support(E.derive_reports_of(world, enc), enc.units, ctx.rules, ctx.vocabulary,
                                            sorted(ctx.support))
            cls.cases.append((world, ctx, enc, E.reencode(world, ctx, enc, support)))

    def test_cut_sweep_equals_fixpoint_on_real_worlds(self):
        for world, ctx, given, learned in self.cases:
            for enc in (given, learned):
                degrees = S.initial_degrees(enc.units, ctx.vocabulary)
                self.assertTrue(degrees)
                sweep = S.survival_cut_sweep(degrees, ctx.rules, ctx.vocabulary)
                self.assertEqual(sweep, S.survival_fixpoint(degrees, ctx.rules, ctx.vocabulary))
                self.assertGreater(len(sweep), len(degrees))  # something was derived
                for f, d in degrees.items():
                    self.assertGreaterEqual(sweep[f], d)

    def test_decoder_agreement_at_every_alpha(self):
        """The unchanged decoder at (alpha, k = 0) gives T/F/B/U equal to Belnap.from_channels(s+ >= alpha, s- >= alpha)."""
        for world, ctx, given, learned in self.cases[:2]:
            surv = S.survival_degrees(S.initial_degrees(learned.units, ctx.vocabulary), ctx.rules, ctx.vocabulary)
            self.assertTrue(any(f for f in surv))
            for alpha in ALPHAS:
                out = decode_encoding(replace(ctx, alpha=alpha, k_abduction=0), learned)
                for atom in sorted(ctx.vocabulary):
                    expected = Belnap.from_channels(surv.get((POS, atom), 0.0) >= alpha,
                                                    surv.get((NEG, atom), 0.0) >= alpha)
                    self.assertEqual(out.verdict(atom), expected, (alpha, atom))

    def test_a_statement_is_what_the_decoder_says_for_every_alpha_between_its_degrees(self):
        world, ctx, given, learned = self.cases[0]
        surv = S.survival_degrees(S.initial_degrees(learned.units, ctx.vocabulary), ctx.rules, ctx.vocabulary)
        stm = S.statements(learned.units, ctx.rules, ctx.vocabulary)
        self.assertTrue(stm)
        for st in stm[:40]:
            s_pos, s_neg = surv.get((POS, st.atom), 0.0), surv.get((NEG, st.atom), 0.0)
            lo, hi = (s_neg, s_pos) if st.value is Belnap.T else (s_pos, s_neg)
            self.assertEqual(st.degree, hi)
            for alpha in ALPHAS:
                if lo < alpha <= hi:
                    out = decode_encoding(replace(ctx, alpha=alpha, k_abduction=0), learned)
                    self.assertEqual(out.verdict(st.atom), st.value)

    def test_statements_have_a_positive_degree_and_the_flag_is_defined(self):
        for world, ctx, given, learned in self.cases:
            stm = S.statements(learned.units, ctx.rules, ctx.vocabulary)
            self.assertTrue(all(s.degree >= 0.5 and s.value in (Belnap.T, Belnap.F) for s in stm))
            self.assertEqual([s.atom for s in stm], sorted(s.atom for s in stm))
            self.assertTrue(any(s.derived for s in stm))


if __name__ == "__main__":
    unittest.main()
