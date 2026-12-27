"""Deliberately broken generators (task item 5), made by patching inside the tests only.

For every variant the named test is first run unchanged (it must pass) and then with the patch: it must FAIL by an
assertion, not stop with another error."""

from __future__ import annotations

import unittest
from unittest import mock

from worldgen import gates
from worldgen import serialize as ser
from worldgen import spec2
from worldgen.streams import Streams

from tests import helpers

S7A, S7B, S7C = "tests.test_s7_01_05.", "tests.test_s7_06_10.", "tests.test_s7_11_14."
STRUCTURE_INDEPENDENCE = S7A + "S7_02_StructureIndependence.test_structure_is_unchanged_by_every_intervention"
ROLES = S7A + "S7_03_Exchangeability.test_role_frequencies_and_relabelling"
DISJOINT_STREAMS = S7A + "S7_03_Exchangeability.test_a_and_b_request_disjoint_world_streams"
ISOLATION = S7A + "S7_04_OnlyReliabilitiesShared.test_every_world_stream_of_one_world_leaves_the_other_unchanged"
ONE_TRIAL = S7A + "S7_05_IndependentErrors.test_core_keys_are_unique_and_every_report_consumes_one_trial"
ONE_STREAM = S7A + "S7_05_IndependentErrors.test_one_extra_error_stream_changes_only_that_sources_extra_reports"
ROW_ORDER = S7A + "S7_05_IndependentErrors.test_row_permutation_does_not_move_core_trials"
TRUTH_INTERVENTIONS = S7B + "S7_07_MultiplicityAndTruth.test_structure_and_multiplicities_ignore_the_truth"
VALIDITY = S7B + "S7_08_RuleValidity.test_every_ground_instance_and_the_closure_of_the_correct_facts"
CURSORS = S7B + "S7_10_Reproducibility.test_extra_and_core_error_cursors_are_independent"
FORCED_FLIP = S7C + "S7_11_RulesCombiningEvidence.test_a_admits_the_other_class_and_reverses_56_inferences"
COVERAGE = S7C + "S7_12_UnequalCounts.test_counts_change_only_with_the_coverage_permutation"
REGRESSION = S7C + "S7_14_EligibilityRegression.test_structure_interventions_keep_d_counts_and_eligibility"
BALANCE = "tests.test_s2_numbers.S2_6_ClassFacts.test_classes_are_balanced_within_groups_and_flips_act_on_groups"
ADMISSION = "tests.test_gates.S6_6_Admission.test_normal_pairs_are_admitted"

ORIGINAL = {name: getattr(spec2, name) for name in (
    "build_structure", "assemble_world", "build_r", "build_truth", "core_trials", "build_features", "e_rows",
    "finalize_structure")}


def unrestricted(streams: Streams) -> Streams:
    """The same streams without the restriction: what a leaking builder would have to get hold of."""
    return Streams(streams.label, streams.seed, streams.namespace, streams.prefix, streams.overrides, streams.log)


def relation(p, x, y):
    return ser.AtomId(ser.RELATION, p, (x, y))


def assemble(streams, W, structure, blocks, reliabilities, g, J, mode):
    return ORIGINAL["assemble_world"](streams, W, structure, blocks, reliabilities,
                                      configuration=(("g", g), ("J", J)), mode=mode)


# ------------------------------------------------------------------------------------------------ the variants
def structure_reads_a_reliability(streams, W, g, J, reliabilities, *, mode="NORMAL"):
    """The class source roles are rotated by the index of the most reliable source."""
    structure, blocks = spec2.build_structure(streams.restricted(spec2.structure_stream_names(W)), W, g, J)
    shift = max(range(8), key=reliabilities.__getitem__)
    structure = tuple(r._replace(source=(r.source + shift) % 8) if r.key != spec2.EXTRA and r.key[0] == "C" else r
                      for r in structure)
    return assemble(streams, W, structure, blocks, reliabilities, g, J, mode)


def source_order_follows_reliability(streams, W, g, J, reliabilities, *, mode="NORMAL"):
    """Coverage slots in ascending order of reliability, under the normal provenance."""
    structure, blocks = gates._build_structure_b1(streams, W, g, J, reliabilities)
    return assemble(streams, W, structure, blocks, reliabilities, g, J, mode)


def one_error_for_two_sources(streams, W, rows, truth, reliabilities):
    """Both reporters of a double atom of arrangement E share the first reporter's trial."""
    core = ORIGINAL["core_trials"](streams, W, rows)
    extra = [streams.stream(f"{W}/errors/extra/s{s}") for s in range(8)]
    shared, reports = {}, []
    for row in rows:
        s = row.source
        if row.key == spec2.EXTRA:
            if row.atom not in shared:
                shared[row.atom] = extra[s].uniform_below(1000)
            v = shared[row.atom]
        else:
            v = core[row.key]
        asserted = truth[row.atom] if v < reliabilities[s] else 1 - truth[row.atom]
        reports.append(ser.ReportRec(row.id, s, row.atom, ser.POS if asserted else ser.NEG))
    return tuple(reports)


def topics_chosen_by_truth(streams, W):
    """Arrangement R takes the pairs with a true r4 first."""
    rows, blocks, extra = ORIGINAL["build_r"](streams, W)
    truth, _ = spec2.build_truth(unrestricted(streams), W)
    drawn = [(b[1], b[2]) for b in blocks] + list(extra)
    chosen = sorted(drawn, key=lambda t: -truth[relation(4, *t)])
    moved = dict(zip(drawn[:168], chosen[:168]))
    rows = [(s, ser.AtomId(a.family, a.index, moved[a.args]), k) for s, a, k in rows]
    blocks = [("R", *moved[b[1], b[2]], *b[3:]) for b in blocks]
    return rows, blocks, chosen[168:]


def reporter_count_tied_to_truth(streams, W, J, extra_topics):
    """The double atoms of arrangement E are put on true r2 atoms."""
    names = streams.stream(f"{W}/structure/extra-sources").shuffle(range(8))
    topics = streams.stream(f"{W}/structure/extra-topics").shuffle(extra_topics)
    truth, _ = spec2.build_truth(unrestricted(streams), W)
    return ORIGINAL["e_rows"](names, sorted(topics, key=lambda t: -truth[relation(2, *t)]), J)


def core_trials_in_row_order(streams, W, rows):
    trials = {}
    for s in range(8):
        rng = streams.stream(f"{W}/errors/core/s{s}")
        for key in [r.key for r in rows if r.source == s and r.key != spec2.EXTRA]:
            trials[key] = rng.uniform_below(1000)
    return trials


def b_reuses_an_a_stream(streams, W, class_of):
    """Both worlds take their features from the A streams."""
    return ORIGINAL["build_features"](streams, "A", class_of)


def flip_on_a_single_entity(streams, W, class_of):
    """The group's flip bit acts on its first entity only."""
    rows, flips = ORIGINAL["build_features"](streams, W, class_of)
    out = []
    for row in rows:
        x = row.entity
        if flips[x // 4] and x % 4 != 0:
            row = row._replace(quarters=(row.quarters[0] - 2 * spec2.PROTOTYPES_QUARTERS[class_of[x] ^ 1][0],))
        out.append(row)
    return tuple(out), flips


def counts_not_permuted(streams, W, J, extra_topics):
    topics = streams.stream(f"{W}/structure/extra-topics").shuffle(extra_topics)
    return ORIGINAL["e_rows"](list(range(8)), topics, J)


def classes_not_balanced_within_groups(streams, W):
    truth, old = ORIGINAL["build_truth"](streams, W)
    order = streams.stream(f"{W}/truth/classes").shuffle(range(16))
    class_of = [0 if order.index(x) < 8 else 1 for x in range(16)]
    for x in range(16):
        for c in (0, 1):
            truth[ser.AtomId(ser.CLASS, c, (x,))] = int(class_of[x] == c)
    for x, y in spec2.canonical_entity_pairs():
        truth[relation(1, x, y)] = truth[relation(0, x, y)] ^ class_of[x]
    return truth, class_of


def extra_errors_from_the_core_streams(streams, W, rows, truth, reliabilities):
    rng = [streams.stream(f"{W}/errors/core/s{s}") for s in range(8)]
    core = {}
    for s in range(8):
        for key in sorted(r.key for r in rows if r.source == s and r.key != spec2.EXTRA):
            core[key] = rng[s].uniform_below(1000)
    reports = []
    for row in rows:
        s = row.source
        v = rng[s].uniform_below(1000) if row.key == spec2.EXTRA else core[row.key]
        asserted = truth[row.atom] if v < reliabilities[s] else 1 - truth[row.atom]
        reports.append(ser.ReportRec(row.id, s, row.atom, ser.POS if asserted else ser.NEG))
    return tuple(reports)


def feature_noise_not_balanced(streams, W, class_of):
    """Residuals are drawn independently instead of permuted."""
    rows, flips = ORIGINAL["build_features"](streams, W, class_of)
    rng = streams.stream(f"{W}/features/noise")
    out = []
    for row in rows:
        center = spec2.PROTOTYPES_QUARTERS[class_of[row.entity] ^ flips[row.entity // 4]][0]
        out.append(row._replace(quarters=(center + spec2.NOISE_QUARTERS[rng.uniform_below(8)],)))
    return tuple(out), flips


def head_reporter_among_the_inputs():
    every = [(k, i, j) for k in range(8) for i in range(8) for j in range(i + 1, 8)]
    return every[:168]


RULE_WITH_WRONG_SIGN = spec2.RULES[:2] + (ser.parse_rule("POS r1(X,Y) <- POS c1(X), POS r0(X,Y)"),) + spec2.RULES[3:]

# (number, name, attribute of spec2, replacement, catching tests)
VARIANTS = (
    (1, "structure reads a reliability", "generate_world", structure_reads_a_reliability, (STRUCTURE_INDEPENDENCE,)),
    (2, "source order follows reliability", "generate_world", source_order_follows_reliability,
     (ADMISSION, STRUCTURE_INDEPENDENCE)),
    (3, "one report error shared by two sources", "fill_reports", one_error_for_two_sources, (ONE_TRIAL, ONE_STREAM)),
    (4, "topic chosen by truth", "build_r", topics_chosen_by_truth, (TRUTH_INTERVENTIONS,)),
    (5, "wrong rule sign", "RULES", RULE_WITH_WRONG_SIGN, (VALIDITY,)),
    (6, "core trials consumed in row order", "core_trials", core_trials_in_row_order, (ROW_ORDER, REGRESSION)),
    (7, "B reuses an A stream", "build_features", b_reuses_an_a_stream, (DISJOINT_STREAMS, ISOLATION)),
    (8, "reporter count tied to truth", "build_e", reporter_count_tied_to_truth, (TRUTH_INTERVENTIONS,)),
    (9, "flip applied to single entities", "build_features", flip_on_a_single_entity, (FORCED_FLIP, BALANCE)),
    (10, "counts not permuted", "build_e", counts_not_permuted, (COVERAGE,)),
    (11, "classes not balanced within groups", "build_truth", classes_not_balanced_within_groups, (BALANCE,)),
    (12, "extra errors drawn from the core streams", "fill_reports", extra_errors_from_the_core_streams, (CURSORS,)),
    (13, "feature residuals drawn independently", "build_features", feature_noise_not_balanced, (BALANCE,)),
    (14, "head reporter among the inputs", "relation_assignments", head_reporter_among_the_inputs, (ROLES,)),
)


def run(test_id: str) -> unittest.TestResult:
    """The named test with the sample sizes of the normal suite (also when the full set is running)."""
    result = unittest.TestResult()
    with mock.patch.object(helpers, "FULL", False):
        unittest.defaultTestLoader.loadTestsFromName(test_id).run(result)
    return result


class BrokenGenerators(unittest.TestCase):
    def test_every_broken_variant_is_caught_by_its_named_test(self):
        self.assertGreaterEqual(len(VARIANTS), 12)
        passing = set()
        for number, name, attribute, replacement, tests in VARIANTS:
            for test_id in tests:
                with self.subTest(variant=number, name=name, test=test_id):
                    if test_id not in passing:
                        clean = run(test_id)
                        self.assertEqual((clean.testsRun, clean.failures, clean.errors), (1, [], []))
                        passing.add(test_id)
                    with mock.patch.object(spec2, attribute, replacement):
                        broken = run(test_id)
                    self.assertEqual(broken.testsRun, 1)
                    self.assertEqual([e[1][-800:] for e in broken.errors], [], "the variant crashed the test")
                    self.assertTrue(broken.failures, f"variant {number} ({name}) was not caught")


if __name__ == "__main__":
    unittest.main()
