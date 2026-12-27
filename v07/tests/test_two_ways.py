"""Two ways to the same result (task item 1; S2 4.4, 7.8 last sentence, 7.9): the frozen general estimator and scorer
against the local oracle and the formulas of 2.5 and 7.9 on the realised errors.

18 diagnostic worlds with WORLDGEN_FULL=1 (A and B of one pair per grid point); two worlds in the normal suite.
"""

from __future__ import annotations

import unittest
from collections import Counter

from worldgen import adapter, eligibility, measures
from worldgen import serialize as ser
from worldgen import spec2

from audit.v04.diagnosis import closure_of
from audit.v04.prestudy import conflict_atoms
from audit.v05.estimator import estimate_support
from audit.v06.estimate import s12_facts

from tests.helpers import diag_pair, size
from tests.test_s7_11_14 import parity_conflicts

GRID = [(3, 56)] + [(g, J) for g in spec2.G_VALUES for J in spec2.J_VALUES if (g, J) != (3, 56)]


def counts_of_section_2_5(world) -> Counter:
    """D statements of a usable world by (arrangement and derivation, correct), from head error, input errors and flips."""
    errors = eligibility.report_errors(world)

    def error(source, predicate, x, y):
        return errors[source, ser.AtomId(ser.RELATION, predicate, (x, y))]

    out = Counter()
    for block in world.audit_data.blocks:
        if block[0] == "C":
            _, _, x, y, i, j = block
            near_wrong = error(i, 0, x, y) ^ world.audit_data.flips[x // 4]
            if near_wrong != error(j, 1, x, y):  # the near derivation disagrees with the head report
                out["near", not near_wrong] += 1
            else:
                out["weak", bool(near_wrong)] += 1
        elif block[0] == "R":
            _, x, y, k, i, j, bit = block
            wrong_inputs = error(i, 2 + bit, x, y) + error(j, 3 - bit, x, y)
            head_wrong = error(k, 4, x, y)
            if head_wrong and wrong_inputs in (0, 2):  # a wrong head alone, or three wrong reports
                out["R", True] += 1
            elif not head_wrong and wrong_inputs == 1:  # a correct head and exactly one wrong input
                out["R", False] += 1
    return out


class TwoWays(unittest.TestCase):
    def compare(self, world):
        adapted = adapter.adapt(world.system_input)
        support, record = estimate_support(adapted.reports, adapted.class_units, adapted.rules, adapted.vocabulary,
                                           adapted.sources)
        observed = measures.observed_classes(adapted.class_units)
        implicated, conflicts = measures.local_oracle(adapted.reports, observed)
        self.assertEqual(record["implicated_row_ids"], implicated)
        self.assertEqual((conflicts, implicated), parity_conflicts(world))
        closure = closure_of(s12_facts(adapted.reports, adapted.class_units), adapted.rules, adapted.vocabulary)
        self.assertEqual(conflict_atoms(closure), conflicts)
        degrees = measures.degrees(adapted.reports, implicated, adapted.sources)
        self.assertEqual({s: record["sources"][s]["d_s"] for s in adapted.sources}, degrees)
        self.assertEqual({s: record["sources"][s]["c_s"] for s in adapted.sources},
                         {s: sum(r.source == s and r.row_id in set(implicated) for r in adapted.reports)
                          for s in adapted.sources})

        counts = eligibility.closure_counts(world, adapted)
        claims = eligibility.d_claims(world, adapted)
        self.assertEqual(len(claims), counts.d_correct + counts.d_wrong)
        self.assertEqual(eligibility.formula_counts(world), (counts.d_correct, counts.d_wrong))
        by_pattern = counts_of_section_2_5(world)
        self.assertEqual(counts.d_correct, sum(n for (_, ok), n in by_pattern.items() if ok))
        self.assertEqual(counts.d_wrong, sum(n for (_, ok), n in by_pattern.items() if not ok))
        truth = eligibility.true_atom_set(world.scoring_data)
        from tesaron.enums import Channel
        scored = Counter()
        for (channel, atom), score in claims.items():
            kind = "R" if atom.pred == "r4" else ("near" if score > 0.5 else "weak")
            scored[kind, (atom in truth) is (channel is Channel.POS)] += 1
        self.assertEqual(scored, by_pattern)
        self.assertEqual(counts.eligible, eligibility.formula_eligible(world))

    def test_general_and_local_calculations_agree(self):
        worlds = 0
        for g, J in GRID[:size(1, len(GRID))]:
            pair = diag_pair("two-ways", 10 * g + J, g, J)
            for name, world in (("A", pair.A), ("B", pair.B)):
                with self.subTest(g=g, J=J, world=name):
                    self.compare(world)
                    worlds += 1
        self.assertEqual(worlds, size(2, 18))


if __name__ == "__main__":
    unittest.main()
