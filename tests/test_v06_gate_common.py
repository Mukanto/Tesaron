"""PREREG_v0.6 section 6.3 and Appendix A49, A51 (midrank u, the label rules, the repair), D1, D4 and D5: the pure functions of `audit.v06.gate.common` on
hand-built fixture structures. Synthetic scores and labels only; no real development world is built anywhere in these tests (the real world path is composed
from stand-ins)."""

from __future__ import annotations

import unittest
from fractions import Fraction
from types import SimpleNamespace
from unittest import mock

import numpy as np

from audit.v06.gate import common as G
from tesaron.worlds import WorldGenerationError

CLAIM_SCORES = (0.2, 0.3, 0.5, 0.9)  # the fixture's four claims of every component-fold, in canonical (name) order
GROUPS = ("OC", "OR", "D")


def fixture_record(world: int, scores=CLAIM_SCORES) -> SimpleNamespace:
    """A synthetic truth-free world record: four folds, three components, `len(scores)` claims each, claim names that sort in the order of `scores`."""
    folds = []
    for f in range(4):
        groups, score = {}, {}
        for g in GROUPS:
            for k, s in enumerate(scores):
                claim = f"w{world:02d}f{f}{g}{k:02d}"
                groups[claim] = g
                score[claim] = s
        folds.append(SimpleNamespace(fold=f, groups=groups, scores={"L": score}))
    return SimpleNamespace(folds=tuple(folds))


def fixture_structures(scores=CLAIM_SCORES, n_worlds: int = 30) -> G.Structures:
    return G.assemble([(w, G.structure_of_record(w, fixture_record(w, scores))) for w in range(n_worlds)])


def sample_of(structures: G.Structures, labels) -> dict:
    """A sample with the five keys in the order of D1 around the given labels (fresh arrays)."""
    return {"score": structures.score.copy(), "label": np.array(labels, dtype=np.int8), "world": structures.world.copy(), "fold": structures.fold.copy(),
            "component": structures.component.copy()}


def pattern_labels(structures: G.Structures, patterns: dict) -> np.ndarray:
    """Labels from {component code: the labels of its component-fold's claims in canonical order}, the same pattern in every component-fold."""
    out = np.zeros(structures.size, dtype=np.int8)
    for _, _, code, start, stop in structures.segments:
        out[start:stop] = patterns[code]
    return out


class ScriptedRng:
    """A recording generator: `random()` returns the next scripted draw, `integers(n)` the next scripted index; every call is logged."""

    def __init__(self, draws, picks=()):
        self.draws, self.picks, self.calls = list(draws), list(picks), []

    def random(self):
        self.calls.append(("random",))
        return self.draws.pop(0)

    def integers(self, n):
        self.calls.append(("integers", n))
        return self.picks.pop(0)


class FixedDrawRng:
    """`random()` always returns `draw`; `integers` is a real generator's (so the repair's choice can be studied on its own)."""

    def __init__(self, draw, seed):
        self.draw, self.real = draw, np.random.default_rng(seed)

    def random(self):
        return self.draw

    def integers(self, n):
        return self.real.integers(n)


def two_segment_structures(first=(0.1, 0.2, 0.3, 0.4), second=(0.1, 0.2, 0.3, 0.4)) -> G.Structures:
    def seg(scores, code):
        return (0, code, tuple(f"c{k}" for k in range(len(scores))), tuple(scores))

    return G.assemble([(0, (seg(first, 0), seg(second, 1)))])


def fixture_study_source(*, plus_raises=False, bad_minus_contract=False, paired_minus_raises=False, spy_criterion=False) -> str:
    """The source of a self-contained fixture gate study (the same declarations as `audit.v06.gate.h1_study`, fixture structures built inline from synthetic
    records, nothing read from a file): for the driver and dry-run tests. The options make it fail in one place; `spy_criterion` replaces the judge by a function
    that records its call in `builtins.GATE_CALLS`."""
    return f"""
import builtins
import numpy as np
from types import SimpleNamespace
from truth_gate import Budget, Control, Criterion, Study, Targets, World
from audit.v06.gate import common as G

PLUS_RAISES, BAD_MINUS, PAIRED_RAISES, SPY = {plus_raises!r}, {bad_minus_contract!r}, {paired_minus_raises!r}, {spy_criterion!r}
SCORES = {CLAIM_SCORES!r}


def _record(world):
    folds = []
    for f in range(4):
        groups, score = {{}}, {{}}
        for g in ("OC", "OR", "D"):
            for k, s in enumerate(SCORES):
                claim = "w%02df%d%s%02d" % (world, f, g, k)
                groups[claim] = g
                score[claim] = s
        folds.append(SimpleNamespace(fold=f, groups=groups, scores={{"L": score}}))
    return SimpleNamespace(folds=tuple(folds))


STRUCT = G.assemble([(w, G.structure_of_record(w, _record(w))) for w in range(30)])
CALLS = [0]


def plus_data(rng):
    if PLUS_RAISES:
        raise RuntimeError("plus failed")
    return G.plus_sample(STRUCT, rng)


def minus_data(rng):
    CALLS[0] += 1
    if BAD_MINUS:
        return {{"score": [1.0, 2.0]}}
    if PAIRED_RAISES and CALLS[0] >= 2:
        raise RuntimeError("the paired minus sample failed")
    return G.minus_sample(STRUCT, rng)


def null_data(rng):
    return G.null_sample(STRUCT, rng)


def spy(data):
    builtins.GATE_CALLS.append("criterion")
    return True


STUDY = Study(
    name="fixture H1 gate study",
    criteria=[Criterion("H1", spy if SPY else G.judge_h1)],
    worlds={{"plus": World(plus_data), "minus": World(minus_data, derived_from="plus", change="scores reversed"), "null": World(null_data)}},
    controls=[Control("two_components_reversed", ["H1"], transform=G.two_components_reversed)],
    budget=Budget(samples=100, base_seed=20261105),
    targets=Targets(power=0.80, size=0.05),
)
"""


class MidrankTests(unittest.TestCase):
    def test_u_is_two_l_plus_e_over_two_n_on_hand_built_ties(self):
        # [0.1, 0.2, 0.2, 0.5]: 0.1 has L = 0, E = 1; 0.2 has L = 1, E = 2; 0.5 has L = 3, E = 1; n = 4
        self.assertEqual(G.midrank([0.1, 0.2, 0.2, 0.5]), (Fraction(1, 8), Fraction(1, 2), Fraction(1, 2), Fraction(7, 8)))
        self.assertEqual(G.midrank([0.5, 0.2, 0.1, 0.2]), (Fraction(7, 8), Fraction(1, 2), Fraction(1, 8), Fraction(1, 2)))  # the order of the input
        self.assertEqual(G.midrank([0.3, 0.3, 0.3]), (Fraction(1, 2),) * 3)  # one tie group: L = 0, E = 3, n = 3
        self.assertEqual(G.midrank([0.1, 0.2, 0.3, 0.4]), (Fraction(1, 8), Fraction(3, 8), Fraction(5, 8), Fraction(7, 8)))
        self.assertEqual(G.midrank([0.7, 0.7, 0.1, 0.1, 0.9]), (Fraction(3, 5), Fraction(3, 5), Fraction(1, 5), Fraction(1, 5), Fraction(9, 10)))

    def test_a_low_score_gives_a_low_u_and_a_tie_group_shares_one_u(self):
        u = G.midrank([0.9, 0.1, 0.5, 0.5, 0.5])
        self.assertLess(u[1], u[2])
        self.assertLess(u[2], u[0])
        self.assertEqual(u[2], u[3])
        self.assertEqual(u[3], u[4])

    def test_ties_are_ieee_double_equality(self):
        self.assertEqual(G.midrank([0.0, -0.0, 1.0]), (Fraction(1, 3), Fraction(1, 3), Fraction(5, 6)))  # 0.0 == -0.0
        close = np.nextafter(0.5, 1.0)
        self.assertEqual(G.midrank([0.5, float(close)]), (Fraction(1, 4), Fraction(3, 4)))  # two doubles one ulp apart are not tied

    def test_a_score_that_is_not_finite_is_refused(self):
        for bad in (float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                G.midrank([0.1, bad])

    def test_the_stored_u_and_w_of_a_structure_follow_the_component_fold(self):
        s = two_segment_structures()
        self.assertEqual(s.u, (Fraction(1, 8), Fraction(3, 8), Fraction(5, 8), Fraction(7, 8)) * 2)
        self.assertEqual([Fraction(n, d) for n, d in s.plus_w[:4]], [Fraction(7, 20), Fraction(1, 4), Fraction(3, 20), Fraction(1, 20)])  # 2/5 (1 - u)


class LabelRuleTests(unittest.TestCase):
    def test_the_draw_decides_exactly_at_w_of_u(self):
        s = two_segment_structures(second=(0.1, 0.2, 0.3, 0.4))
        # claim 1 has w = 1/4, exactly representable: a draw of exactly 0.25 is NOT below w, one ulp less is
        draws = [0.99, 0.25, 0.99, 0.99] + [0.99] * 4
        self.assertEqual(G.draw_labels(s, ScriptedRng(draws), "plus").tolist(), [1] * 8)
        below = float(np.nextafter(0.25, 0.0))
        self.assertEqual(G.draw_labels(s, ScriptedRng([0.99, below, 0.99, 0.99] + [0.99] * 4), "plus").tolist(), [1, 0, 1, 1] + [1] * 4)

    def test_the_comparison_is_exact_not_a_float_comparison(self):
        s = two_segment_structures()
        # 0.3 as a double is a little BELOW 3/10, so under the exact comparison the claim is wrong (a float `0.3 < 0.3` would say not wrong)
        self.assertLess(Fraction(0.3), Fraction(3, 10))
        self.assertEqual(G.draw_labels(s, ScriptedRng([0.3] * 8), "null").tolist(), [0] * 8)
        above = float(np.nextafter(0.3, 1.0))
        self.assertGreater(Fraction(above), Fraction(3, 10))
        self.assertEqual(G.draw_labels(s, ScriptedRng([above] * 8), "null").tolist(), [1] * 8)

    def test_null_is_independent_of_the_score_and_plus_is_not(self):
        s = two_segment_structures(first=(0.1, 0.2, 0.3, 0.4), second=(0.4, 0.3, 0.2, 0.1))
        draws = [0.2] * 8  # below 3/10 for every claim; w(u) of plus is 7/20, 1/4, 3/20, 1/20
        self.assertEqual(G.draw_labels(s, ScriptedRng(draws), "null").tolist(), [0] * 8)
        # by hand, first segment: w = 7/20, 1/4, 3/20, 1/20 against the draw 0.2: wrong, wrong, correct, correct
        self.assertEqual(G.draw_labels(s, ScriptedRng(draws), "plus").tolist()[:4], [0, 0, 1, 1])
        self.assertEqual(G.draw_labels(s, ScriptedRng(draws), "plus").tolist()[4:], [1, 1, 0, 0])  # the second segment has the reversed scores

    def test_the_family_must_be_plus_or_null(self):
        with self.assertRaises(ValueError):
            G.draw_labels(two_segment_structures(), ScriptedRng([0.5] * 8), "minus")

    def test_the_rng_is_used_in_order_all_draws_first_then_the_repairs(self):
        s = two_segment_structures()
        rng = ScriptedRng([0.99] * 4 + [0.0] * 4, picks=[2, 1])  # segment 0: all correct (no wrong), segment 1: all wrong (no correct)
        labels = G.plus_labels(s, rng)
        self.assertEqual(rng.calls, [("random",)] * 8 + [("integers", 4), ("integers", 4)])
        self.assertEqual(labels.tolist(), [1, 1, 0, 1] + [0, 1, 0, 0])

    def test_a_two_claim_group_does_not_swing_back_and_forth(self):
        s = G.assemble([(0, ((0, 0, ("a", "b"), (0.2, 0.8)),))])
        rng = ScriptedRng([0.99, 0.99], picks=[1])  # both correct: one is made wrong; the elif is not run in the same pass
        labels = G.plus_labels(s, rng)
        self.assertEqual(rng.calls, [("random",), ("random",), ("integers", 2)])
        self.assertEqual(sorted(labels.tolist()), [0, 1])

    def test_the_repair_leaves_a_group_with_both_classes_alone(self):
        s = two_segment_structures()
        rng = ScriptedRng([0.0, 0.99, 0.99, 0.99] + [0.99, 0.99, 0.99, 0.0])
        labels = G.plus_labels(s, rng)
        self.assertEqual(rng.calls, [("random",)] * 8)  # no `integers` call at all
        self.assertEqual(labels.tolist(), [0, 1, 1, 1] + [1, 1, 1, 0])

    def test_the_repair_chooses_uniformly_over_the_canonical_claim_list(self):
        s = two_segment_structures()
        counts = np.zeros(4, dtype=int)
        for seed in range(4000):
            labels = G.plus_labels(s, FixedDrawRng(0.99, seed))  # every claim correct: the first segment is repaired, the second also
            wrong = np.flatnonzero(labels[:4] == 0)
            self.assertEqual(len(wrong), 1)
            counts[wrong[0]] += 1
        self.assertEqual(counts.sum(), 4000)
        self.assertTrue(all(abs(int(c) - 1000) < 120 for c in counts), counts.tolist())  # four sigma of Binomial(4000, 1/4) is about 110

    def test_the_repair_choice_does_not_depend_on_the_scores(self):
        rising, falling = two_segment_structures(first=(0.1, 0.2, 0.3, 0.4)), two_segment_structures(first=(0.9, 0.5, 0.4, 0.1))
        for seed in range(50):
            a = G.plus_labels(rising, FixedDrawRng(0.99, seed))
            b = G.plus_labels(falling, FixedDrawRng(0.99, seed))
            self.assertEqual(a.tolist(), b.tolist(), seed)  # the same generator state, other scores, the same claim chosen
        # a repair that looked at scores would choose the lowest or the highest: the choices over many seeds cover every position
        chosen = {int(np.flatnonzero(G.plus_labels(falling, FixedDrawRng(0.99, seed))[:4] == 0)[0]) for seed in range(50)}
        self.assertEqual(chosen, {0, 1, 2, 3})

    def test_the_same_generator_state_gives_the_same_output(self):
        s = fixture_structures()
        for family in (G.plus_labels, G.null_labels):
            self.assertEqual(family(s, np.random.default_rng(7)).tolist(), family(s, np.random.default_rng(7)).tolist())
        self.assertNotEqual(G.plus_labels(s, np.random.default_rng(7)).tolist(), G.plus_labels(s, np.random.default_rng(8)).tolist())

    def test_every_repaired_sample_has_both_classes_in_every_component_fold(self):
        s = fixture_structures()
        for seed in range(20):
            for family in (G.plus_labels, G.null_labels):
                labels = family(s, np.random.default_rng(seed))
                for _, _, _, start, stop in s.segments:
                    self.assertTrue(0 < int(labels[start:stop].sum()) < stop - start)

    def test_the_wrong_rates_follow_the_two_families(self):
        grid = tuple(float(x) for x in np.linspace(0.01, 0.99, 40))  # forty claims per component-fold: the repair is rare
        s = fixture_structures(scores=grid, n_worlds=6)
        plus = [G.plus_labels(s, np.random.default_rng(i)) for i in range(25)]
        null = [G.null_labels(s, np.random.default_rng(i)) for i in range(25)]
        # plus: w = 2/5 (1 - u) with u about uniform, mean 0.2; null: 0.3
        self.assertAlmostEqual(float(np.mean([1 - p.mean() for p in plus])), 0.2, delta=0.01)
        self.assertAlmostEqual(float(np.mean([1 - n.mean() for n in null])), 0.3, delta=0.01)
        low = float(np.mean([1 - p[s.score == grid[0]].mean() for p in plus]))
        high = float(np.mean([1 - p[s.score == grid[-1]].mean() for p in plus]))
        self.assertGreater(low, 0.3)  # w close to 0.4 at the lowest score
        self.assertLess(high, 0.1)  # w close to 0 at the highest


class StructureTests(unittest.TestCase):
    def test_the_structure_has_the_row_order_world_fold_component_claim(self):
        s = fixture_structures()
        self.assertEqual(s.size, 30 * 4 * 3 * 4)
        self.assertEqual([seg[:3] for seg in s.segments[:7]], [(0, 0, 0), (0, 0, 1), (0, 0, 2), (0, 1, 0), (0, 1, 1), (0, 1, 2), (0, 2, 0)])
        self.assertEqual(s.segments[0][3:], (0, 4))
        self.assertEqual(s.world[:48].tolist(), [0] * 48)
        self.assertEqual(s.component[:12].tolist(), [0] * 4 + [1] * 4 + [2] * 4)
        self.assertEqual(s.claims[0], ("w00f0OC00", "w00f0OC01", "w00f0OC02", "w00f0OC03"))  # the canonical (sorted) order

    def test_a_component_fold_of_fewer_than_two_claims_is_refused(self):
        with self.assertRaises(G.GateStructureError):
            G.structure_of_record(3, fixture_record(3, scores=(0.5,)))
        with self.assertRaises(G.GateStructureError):
            G.assemble([(0, ((0, 0, ("a",), (0.5,)),))])

    def test_the_canonical_order_is_the_sorted_order_whatever_the_dict_order(self):
        rec = fixture_record(0)
        shuffled = SimpleNamespace(folds=tuple(SimpleNamespace(fold=f.fold, groups=dict(reversed(list(f.groups.items()))), scores=f.scores) for f in rec.folds))
        self.assertEqual(G.structure_of_record(0, shuffled), G.structure_of_record(0, rec))

    def test_the_arrays_are_read_only_and_the_containers_are_tuples(self):
        s = fixture_structures()
        for name in ("score", "world", "fold", "component"):
            array = getattr(s, name)
            self.assertFalse(array.flags.writeable)
            with self.assertRaises(ValueError):
                array[0] = array[1]
        for name in ("u", "plus_w", "segments", "claims"):
            self.assertIsInstance(getattr(s, name), tuple)
        with self.assertRaises(Exception):
            s.score = s.score.copy()  # a frozen dataclass
        with self.assertRaises(TypeError):
            G.Structures(s.score.copy(), s.world, s.fold, s.component, s.u, s.plus_w, s.segments, s.claims)  # a writable array is refused

    def test_the_stored_structures_are_unchanged_after_many_samples_of_every_stream(self):
        s = fixture_structures()
        before = G.fingerprint(s)
        first = G.plus_sample(s, np.random.default_rng(0))
        first_copy = {k: v.copy() for k, v in first.items()}
        for i in range(120):
            plus = G.plus_sample(s, np.random.default_rng(i))
            G.minus_sample(s, np.random.default_rng(i + 1000))
            G.null_sample(s, np.random.default_rng(i + 2000))
            G.two_components_reversed(plus, None)
            G.one_component_reversed(plus)
        self.assertEqual(G.fingerprint(s), before)
        for key in G.KEYS:
            self.assertTrue(np.array_equal(first[key], first_copy[key]), key)  # an earlier sample is not changed by the later draws

    def test_every_call_creates_new_arrays(self):
        s = fixture_structures()
        a, b = G.plus_sample(s, np.random.default_rng(1)), G.plus_sample(s, np.random.default_rng(1))
        for key in G.KEYS:
            self.assertFalse(np.shares_memory(a[key], b[key]), key)
            for name in ("score", "world", "fold", "component"):
                if key == name:
                    self.assertFalse(np.shares_memory(a[key], getattr(s, name)), key)
            self.assertTrue(a[key].flags.writeable)  # the samples are ordinary arrays (the structures are the read-only ones)
        a["score"][0] = 0.123
        self.assertEqual(float(s.score[0]), CLAIM_SCORES[0])
        self.assertNotEqual(float(b["score"][0]), 0.123)

    def test_writing_to_the_read_only_structure_raises_value_error(self):
        s = fixture_structures()
        with self.assertRaises(ValueError):
            s.score[0] = 0.5


class SampleFormTests(unittest.TestCase):
    """D1: exactly five keys in the order score, label, world, fold, component with the stated dtypes, for every stream."""

    def test_every_stream_gives_the_five_keys_in_order_with_their_types(self):
        s = fixture_structures()
        plus = G.plus_sample(s, np.random.default_rng(3))
        outputs = {"plus": plus, "minus": G.minus_sample(s, np.random.default_rng(3)), "null": G.null_sample(s, np.random.default_rng(3)),
                   "control": G.two_components_reversed(plus, None), "outside": G.one_component_reversed(plus)}
        for name, data in outputs.items():
            self.assertEqual(list(data), ["score", "label", "world", "fold", "component"], name)
            for key, dtype in G.DTYPES.items():
                self.assertEqual(data[key].dtype, dtype, (name, key))
                self.assertEqual(data[key].shape, (s.size,), (name, key))
        self.assertEqual({k: str(v) for k, v in G.DTYPES.items()}, {"score": "float64", "label": "int8", "world": "int16", "fold": "int8", "component": "int8"})

    def test_the_rows_are_the_structures_rows(self):
        s = fixture_structures()
        data = G.plus_sample(s, np.random.default_rng(3))
        for key, stored in (("score", s.score), ("world", s.world), ("fold", s.fold), ("component", s.component)):
            self.assertTrue(np.array_equal(data[key], stored))
        self.assertTrue(set(np.unique(data["label"]).tolist()) <= {0, 1})


class ReversalTests(unittest.TestCase):
    """D4: 1 - s in IEEE double. Three properties, tested separately; no claim that the floating-point AUC equals the complement."""

    def test_the_reversed_order_is_kept(self):
        rng = np.random.default_rng(11)
        values = np.sort(np.concatenate([rng.random(2000), np.array([0.0, 1.0, 1e-17, 1e-16, 0.5, np.nextafter(0.5, 1)])]))
        reversed_ = 1.0 - values
        self.assertTrue((reversed_[:-1] >= reversed_[1:]).all())  # s1 < s2 implies 1 - s1 >= 1 - s2
        for s1, s2 in zip(values[:-1], values[1:]):
            if s1 < s2:
                self.assertGreaterEqual(1.0 - s1, 1.0 - s2)

    def test_the_reversed_scores_stay_in_the_unit_interval(self):
        values = np.concatenate([np.random.default_rng(5).random(5000), np.array([0.0, 1.0, np.nextafter(1.0, 0.0), np.nextafter(0.0, 1.0)])])
        reversed_ = 1.0 - values
        self.assertTrue(((reversed_ >= 0.0) & (reversed_ <= 1.0)).all())

    def test_a_new_tie_can_arise(self):
        s1, s2 = 0.0, 1e-17
        self.assertLess(s1, s2)
        self.assertEqual(1.0 - s1, 1.0 - s2)  # two scores that differ become equal: rounding can create a tie

    def test_the_control_reverses_the_scores_of_or_and_d_only_and_leaves_the_input_alone(self):
        s = fixture_structures()
        plus = G.plus_sample(s, np.random.default_rng(2))
        before = {k: v.copy() for k, v in plus.items()}
        control = G.two_components_reversed(plus, None)
        for key in G.KEYS:
            self.assertTrue(np.array_equal(plus[key], before[key]), key)  # the input is not changed
        oc = plus["component"] == 0
        self.assertTrue(np.array_equal(control["score"][oc], plus["score"][oc]))
        self.assertTrue(np.array_equal(control["score"][~oc], 1.0 - plus["score"][~oc]))
        for key in ("label", "world", "fold", "component"):
            self.assertTrue(np.array_equal(control[key], plus[key]), key)
            self.assertFalse(np.shares_memory(control[key], plus[key]), key)
        self.assertFalse(np.shares_memory(control["score"], plus["score"]))

    def test_the_outside_branch_reverses_the_oc_scores_only(self):
        s = fixture_structures()
        plus = G.plus_sample(s, np.random.default_rng(2))
        outside = G.one_component_reversed(plus)
        oc = plus["component"] == 0
        self.assertTrue(np.array_equal(outside["score"][oc], 1.0 - plus["score"][oc]))
        self.assertTrue(np.array_equal(outside["score"][~oc], plus["score"][~oc]))
        for key in ("label", "world", "fold", "component"):
            self.assertTrue(np.array_equal(outside[key], plus[key]), key)


class WorldRecordCompositionTests(unittest.TestCase):
    """The real world path is composed from the canonical functions in a fixed order. No real development world is built here: every canonical function is replaced
    by a recording stand-in, so the test shows the order, the seeds and the arguments (`true_support` None) only."""

    def patched(self, valid=True, generate_error=None):
        calls = []
        world, ctx, enc, inputs, record = (object() for _ in range(5))

        def generate(seed):
            calls.append(("generate", seed))
            if generate_error is not None:
                raise generate_error
            return world

        def encode(w, enc_seed):
            calls.append(("encode", w is world, enc_seed))
            return ctx, enc

        def validate(w, c, e):
            calls.append(("validate", w is world, c is ctx, e is enc))
            return valid, "" if valid else "no usable PCM", 10

        def make_inputs(w, c, e):
            calls.append(("inputs_of", w is world, c is ctx, e is enc))
            return inputs

        def build(i, split_seed, true_support):
            calls.append(("build", i is inputs, split_seed, true_support))
            return record

        stack = [mock.patch.object(G.WP, "_generate", generate), mock.patch.object(G.WP, "_encode", encode), mock.patch.object(G, "check_valid_v05", validate),
                 mock.patch.object(G, "inputs_of", make_inputs), mock.patch.object(G, "build_world_record", build)]
        return calls, record, stack

    def run_record(self, i, **options):
        calls, record, stack = self.patched(**options)
        for p in stack:
            p.start()
            self.addCleanup(p.stop)
        return calls, record

    def test_the_composition_is_seeds_then_the_world_path_then_validity_then_inputs_then_the_pipeline_without_a_truth(self):
        calls, record = self.run_record(7)
        self.assertIs(G.world_record(7), record)
        self.assertEqual(calls, [("generate", 700007), ("encode", True, 710007), ("validate", True, True, True), ("inputs_of", True, True, True),
                                 ("build", True, 720007, None)])

    def test_an_invalid_draw_is_an_error_and_nothing_follows_it(self):
        calls, _ = self.run_record(3, valid=False)
        with self.assertRaises(G.GateStructureError):
            G.world_record(3)
        self.assertEqual([c[0] for c in calls], ["generate", "encode", "validate"])  # no skip, no replacement draw

    def test_a_world_that_cannot_be_generated_is_a_structure_error(self):
        self.run_record(3, generate_error=WorldGenerationError("no world"))
        with self.assertRaises(G.GateStructureError):
            G.world_record(3)

    def test_the_scope_error_of_the_world_path_is_not_turned_into_a_structure_error(self):
        self.run_record(1)
        with mock.patch.object(G.WP, "_encode", side_effect=G.WP.EncodingScopeError("scope")):
            with self.assertRaises(G.WP.EncodingScopeError):
                G.world_record(1)

    def test_the_real_structures_are_built_once_from_draws_0_to_29_and_kept(self):
        built = []

        def record(i):
            built.append(i)
            return fixture_record(i)

        with mock.patch.object(G, "_MEMO", []), mock.patch.object(G, "world_record", record):
            first = G.real_structures()
            second = G.real_structures()
        self.assertIs(first, second)
        self.assertEqual(built, list(range(30)))  # once, in order
        self.assertEqual(first.size, 30 * 4 * 3 * 4)
        self.assertFalse(first.score.flags.writeable)

    def test_a_failing_world_leaves_no_half_built_memo_and_raises_again_next_time(self):
        def record(i):
            if i == 7:
                raise G.GateStructureError("world 7 is not valid")
            return fixture_record(i)

        with mock.patch.object(G, "_MEMO", []) as memo, mock.patch.object(G, "world_record", record):
            for _ in range(2):
                with self.assertRaises(G.GateStructureError):
                    G.real_structures()
            self.assertEqual(memo, [])

    def test_a_world_with_a_component_fold_of_fewer_than_two_claims_stops_the_build(self):
        def record(i):
            return fixture_record(i, scores=(0.5,)) if i == 2 else fixture_record(i)

        with mock.patch.object(G, "_MEMO", []), mock.patch.object(G, "world_record", record):
            with self.assertRaises(G.GateStructureError):
                G.real_structures()


class OutsideReportTests(unittest.TestCase):
    def test_the_report_counts_the_rejections_of_the_oc_reversed_plus_samples(self):
        s = fixture_structures()
        seen = []

        def make_rng(i):
            seen.append(i)
            return np.random.default_rng(i)

        report = G.outside_report(s, 6, make_rng)
        self.assertEqual(seen, list(range(6)))
        self.assertEqual((report["branch"], report["reversed_component"], report["samples"]), ("one_component_reversed", "OC", 6))
        expected = sum(int(G.judge_h1(G.one_component_reversed(G.plus_sample(s, np.random.default_rng(i))))) for i in range(6))
        self.assertEqual(report["h1_rejections"], expected)
        self.assertIn("outside the certificate", report["statement"])
        self.assertEqual(set(report), {"branch", "reversed_component", "samples", "h1_rejections", "statement"})


if __name__ == "__main__":
    unittest.main()
