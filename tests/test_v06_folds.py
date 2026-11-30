"""v0.6 cross-fitting folds (PLAN D3): atom clusters, determinism, no redraw."""

import unittest

from audit.v06.folds import fold_reports, split_atoms
from tesaron.atoms import Atom
from tesaron.enums import Channel
from tesaron.worlds import ReportRow
from tests.test_v06_common import dev_worlds


def toy_reports():
    rows = []
    for k in range(40):
        atom = Atom("r0", (f"e{k:02d}", f"e{(k + 1) % 40:02d}"))
        for s, pol in (("s0", Channel.POS), ("s1", Channel.NEG), ("s2", Channel.POS)):
            if (k + len(s) + ord(s[1])) % 3:
                rows.append(ReportRow(f"r{len(rows):04d}", s, atom, pol))
    return tuple(rows)


class FoldTests(unittest.TestCase):
    def test_all_reports_of_an_atom_are_in_one_fold(self):
        for reports in (toy_reports(), dev_worlds(1)[0][4].reports):
            asg = split_atoms(reports, 720000)
            folds = fold_reports(reports, asg)
            self.assertEqual(sorted(asg), sorted({r.atom for r in reports}))
            self.assertEqual(set(asg.values()), {"A", "B"})
            atoms_a = {r.atom for r in folds["A"]}
            atoms_b = {r.atom for r in folds["B"]}
            self.assertFalse(atoms_a & atoms_b)
            self.assertEqual(len(folds["A"]) + len(folds["B"]), len(reports))
            self.assertEqual(sorted(r.row_id for r in folds["A"] + folds["B"]), sorted(r.row_id for r in reports))

    def test_deterministic_for_a_seed_and_different_for_another(self):
        reports = dev_worlds(1)[0][4].reports
        self.assertEqual(split_atoms(reports, 720000), split_atoms(reports, 720000))
        self.assertNotEqual(split_atoms(reports, 720000), split_atoms(reports, 720001))

    def test_the_assignment_does_not_depend_on_the_report_order(self):
        reports = toy_reports()
        self.assertEqual(split_atoms(reports, 5), split_atoms(tuple(reversed(reports)), 5))

    def test_folds_keep_the_input_order(self):
        reports = toy_reports()
        folds = fold_reports(reports, split_atoms(reports, 5))
        for part in folds.values():
            self.assertEqual([r.row_id for r in part], sorted(r.row_id for r in part))

    def test_the_split_is_one_plain_draw_per_sorted_atom(self):
        import numpy as np

        reports = toy_reports()
        atoms = sorted({r.atom for r in reports})
        rng = np.random.Generator(np.random.PCG64(77))
        expected = {a: "A" if rng.random() < 0.5 else "B" for a in atoms}
        self.assertEqual(split_atoms(reports, 77), expected)


if __name__ == "__main__":
    unittest.main()
