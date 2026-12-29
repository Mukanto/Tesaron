"""Stream names, order and consumption (sections 4.1 and 5), what one changed draw may change, the copy trial's limits
and the two entry points."""

from __future__ import annotations

import hashlib
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from worlds_common import (NAMESPACE, PREFIX, Tape, intercepted_entry_points, recorded_streams, replaced,  # noqa: E402
                           spec3)

from worldgen import serialize as ser  # noqa: E402
from worldgen.streams import DrawFailure  # noqa: E402

L = 2**64 - 1
SEED = 11
CERTAIN = {"pair/copy/probability": Tape([L, L])}
STRUCTURE = ("class-topics", "class-assignments", "relation-topics", "relation-assignments", "orientations",
             "extra-topics", "row-order")


def expected_names(prefix: str, reliability: bool) -> list:
    names = ["pair/structure/matching", "pair/structure/extra-sources"]
    names += [f"{W}/structure/{n}" for W in "AB" for n in STRUCTURE]
    if reliability:
        names += ["pair/reliability-values", "pair/reliability-assignment"]
    names += ["pair/copy/selection", "pair/copy/direction", "pair/copy/probability"]
    for W in "AB":
        names += [f"{W}/truth/classes", f"{W}/truth/relations", f"{W}/features/flips", f"{W}/features/noise"]
        names += [f"{W}/errors/core/s{s}" for s in range(8)] + [f"{W}/errors/extra/s{s}" for s in range(8)]
        names += [f"{W}/copy/decisions"] * 2  # one fresh cursor for copying on, one for off: the same 80 trials
    return [prefix + n for n in names]


def expected_draws(name: str, extra) -> int:
    fixed = {"pair/structure/matching": 7, "pair/structure/extra-sources": 7, "pair/reliability-values": 8,
             "pair/reliability-assignment": 7, "pair/copy/selection": 3, "pair/copy/direction": 2,
             "pair/copy/probability": 2, "class-topics": 2 * 4 * 18, "class-assignments": 2 * 55,
             "relation-topics": 379, "relation-assignments": 167, "orientations": 168, "extra-topics": 211,
             "row-order": 1079, "truth/classes": 5 * 3, "truth/relations": 1140, "features/flips": 5,
             "features/noise": 20 * 7, "copy/decisions": 80}
    if name.startswith("pair/"):
        return fixed[name]
    part = name.split("/", 1)[1]
    if part.startswith("structure/"):
        return fixed[part.split("/")[1]]
    if part.startswith("errors/core/"):
        return 91
    if part.startswith("errors/extra/"):
        return 40 + extra[int(part[-1])]
    return fixed[part]


def generate(seed=SEED, **kwargs):
    return spec3.generate_pair(seed, namespace=NAMESPACE, prefix=PREFIX, **kwargs)


def view(p) -> dict:
    """The parts of a pair that an intervention may or may not move."""
    out = {"pairs": p.shared.pairs, "extra": p.shared.extra, "active": p.habits.active,
           "direction": (p.habits.original, p.habits.copier), "K": p.habits.K, "R": p.on.reliabilities,
           "reference_on": p.reference_on, "reference_off": p.reference_off}
    for W in "AB":
        on, off, record = getattr(p.on, W), getattr(p.off, W), p.records[W]
        out[f"{W} rows"] = tuple((r.id, r.source, r.atom) for r in on.audit_data.structure)
        out[f"{W} truth"] = on.scoring_data.true_atoms
        out[f"{W} features"] = (on.system_input.features, on.audit_data.flips)
        out[f"{W} own"] = record.own
        out[f"{W} trials"] = record.trials
        out[f"{W} common"] = record.common
        out[f"{W} on"] = on.system_input.reports
        out[f"{W} off"] = off.system_input.reports
    return out


def changed(a, b) -> set:
    x, y = view(a), view(b)
    return {key for key in x if x[key] != y[key]}


def differing_reports(a, b) -> set:
    """Identifiers of the reports that differ between two report tuples of one structure."""
    return {x.id for x, y in zip(a, b, strict=True) if x != y}


def report_of(p, W: str, b: int, t: int, source: int) -> str:
    row = p.records[W].common[40 * b + t]
    return row.low_report if p.shared.pairs[b][0] == source else row.high_report


def pair_reports(p, W: str, pairs) -> set:
    return {r for row in p.records[W].common if row.pair in pairs for r in (row.low_report, row.high_report)}


def copier_reports(p, W: str) -> set:
    return {report_of(p, W, b, t, p.habits.copier[b]) for b in p.habits.active for t in range(40)}


class Order(unittest.TestCase):
    def test_names_order_and_consumption(self):
        with recorded_streams() as recorder:
            p = generate()
        self.assertEqual(recorder.names, expected_names("", True))
        for name, stream, _ in recorder.opened:
            self.assertEqual(stream.name, PREFIX + name)
            self.assertEqual(stream.draws, expected_draws(name, p.shared.extra), name)
            self.assertEqual(stream.position, 8 * stream.draws, name)

    def test_structure_streams_are_restricted(self):
        with recorded_streams() as recorder:
            generate()
        for name, _, allowed in recorder.opened:
            if "/structure/" not in name:
                self.assertIsNone(allowed, name)
                continue
            owner = name.split("/")[0]
            expected = (spec3.SHARED_STREAMS if owner == "pair" else spec3.structure_stream_names(owner))
            self.assertEqual(allowed, frozenset(expected), name)

    def test_replaced_reliabilities_move_no_other_stream(self):
        base = generate()
        with recorded_streams() as recorder:
            same = generate(reliabilities=base.on.reliabilities)
        self.assertEqual(recorder.names, expected_names("", False))
        self.assertEqual(changed(base, same), set())
        other = generate(reliabilities=(500,) * 8)
        moved = changed(base, other)
        self.assertFalse(moved & {"pairs", "extra", "active", "direction", "K", "A rows", "B rows", "A truth",
                                  "B truth", "A features", "B features", "A trials", "B trials", "A common",
                                  "B common"}, moved)

    def test_determinism(self):
        self.assertEqual(changed(generate(), generate()), set())


class Interventions(unittest.TestCase):
    """A changed draw in one stream changes only what may depend on it."""

    @classmethod
    def setUpClass(cls):
        cls.base = generate()

    def intervene(self, name, wanted: str):
        for tag in range(64):
            other = generate(overrides=replaced(SEED, name, str(tag)))
            if wanted in changed(self.base, other):
                return other
        self.fail(f"no replacement of {name} changed {wanted}")

    def test_matching(self):
        base, other = self.base, self.intervene("pair/structure/matching", "pairs")
        moved = changed(base, other)
        self.assertFalse(moved & {"extra", "active", "K", "R", "A truth", "B truth", "A features", "B features"}, moved)
        for W in "AB":
            a, b = getattr(base.on, W), getattr(other.on, W)
            self.assertEqual([(r.id, r.atom) for r in a.audit_data.structure],
                             [(r.id, r.atom) for r in b.audit_data.structure])
            core = [n for n, row in enumerate(a.audit_data.structure) if row.key != "EXTRA"]
            for n in core:
                self.assertEqual(a.audit_data.structure[n], b.audit_data.structure[n])
                self.assertEqual(a.system_input.reports[n], b.system_input.reports[n])

    def test_coverage(self):
        base, other = self.base, self.intervene("pair/structure/extra-sources", "extra")
        moved = changed(base, other)
        self.assertFalse(moved & {"pairs", "active", "direction", "K", "R", "A truth", "B truth", "A features",
                                  "B features"}, moved)
        for W in "AB":
            a, b = getattr(base.on, W), getattr(other.on, W)
            links = [(c.pair, c.topic, c.x, c.y, c.low_report, c.high_report) for c in base.records[W].common]
            self.assertEqual(links, [(c.pair, c.topic, c.x, c.y, c.low_report, c.high_report)
                                     for c in other.records[W].common])
            for n, (row, moved_row) in enumerate(zip(a.audit_data.structure, b.audit_data.structure, strict=True)):
                self.assertEqual((row.id, row.atom), (moved_row.id, moved_row.atom))
                if row.key != "EXTRA":
                    self.assertEqual(a.system_input.reports[n], b.system_input.reports[n])

    def unchanged_below_the_habits(self, other):
        moved = changed(self.base, other)
        self.assertFalse(moved & {"pairs", "extra", "R", "reference_off", "A rows", "B rows", "A truth", "B truth",
                                  "A features", "B features", "A own", "B own", "A trials", "B trials", "A off",
                                  "B off"}, moved)

    def test_selection(self):
        other = self.intervene("pair/copy/selection", "active")
        self.unchanged_below_the_habits(other)
        for W in "AB":
            allowed = pair_reports(self.base, W, set(self.base.habits.active) | set(other.habits.active))
            moved = differing_reports(getattr(self.base.on, W).system_input.reports,
                                      getattr(other.on, W).system_input.reports)
            self.assertLessEqual(moved, allowed)

    def test_direction(self):
        other = self.intervene("pair/copy/direction", "direction")
        self.unchanged_below_the_habits(other)
        self.assertEqual((other.habits.active, other.habits.K), (self.base.habits.active, self.base.habits.K))
        turned = {b for b in other.habits.active if other.habits.copier[b] != self.base.habits.copier[b]}
        for W in "AB":
            moved = differing_reports(getattr(self.base.on, W).system_input.reports,
                                      getattr(other.on, W).system_input.reports)
            self.assertLessEqual(moved, pair_reports(self.base, W, turned))
        sources = {s for b in turned for s in self.base.shared.pairs[b]}
        for s in set(range(8)) - sources:
            self.assertEqual(other.reference_on[s], self.base.reference_on[s])

    def test_probability(self):
        other = self.intervene("pair/copy/probability", "K")
        self.unchanged_below_the_habits(other)
        self.assertEqual((other.habits.active, other.habits.copier), (self.base.habits.active, self.base.habits.copier))
        for W in "AB":
            moved = differing_reports(getattr(self.base.on, W).system_input.reports,
                                      getattr(other.on, W).system_input.reports)
            self.assertLessEqual(moved, copier_reports(self.base, W))
            self.assertEqual([c.q for c in other.records[W].common], [c.q for c in self.base.records[W].common])
        for s in set(range(8)) - set(self.base.habits.copier.values()):
            self.assertEqual(other.reference_on[s], self.base.reference_on[s])

    def test_copy_trials(self):
        other = self.intervene("A/copy/decisions", "A on")
        self.assertLessEqual(changed(self.base, other), {"A on", "A common"})
        self.assertLessEqual(differing_reports(self.base.on.A.system_input.reports, other.on.A.system_input.reports),
                             copier_reports(self.base, "A"))


class OneTrial(unittest.TestCase):
    """One personal trial of an original and of a copier, moved across the reliability threshold."""

    @classmethod
    def setUpClass(cls):
        cls.base = generate(overrides=CERTAIN)

    def flipped(self, source: int, report: str):
        """The pair with the trial of one E report of `source` changed, every other draw kept."""
        structure = self.base.on.A.audit_data.structure
        trials = self.base.records["A"].trials
        ids = [row.id for row in structure if row.source == source and row.key == "EXTRA"]
        words = [trials[int(i[1:])] for i in ids]
        n = ids.index(report)
        words[n] = 999 if words[n] < self.base.on.reliabilities[source] else 0
        overrides = {"pair/copy/probability": Tape([L, L]), f"A/errors/extra/s{source}": Tape(words)}
        return generate(overrides=overrides)

    def test_an_original_s_trial_moves_its_copy(self):
        p = self.base
        b = p.habits.active[0]
        own = report_of(p, "A", b, 3, p.habits.original[b])
        copy = report_of(p, "A", b, 3, p.habits.copier[b])
        other = self.flipped(p.habits.original[b], own)
        self.assertEqual(changed(p, other), {"A own", "A trials", "A on", "A off"})
        self.assertEqual(differing_reports(p.records["A"].own, other.records["A"].own), {own})
        self.assertEqual(differing_reports(p.off.A.system_input.reports, other.off.A.system_input.reports), {own})
        self.assertEqual(differing_reports(p.on.A.system_input.reports, other.on.A.system_input.reports), {own, copy})

    def test_an_overridden_copier_trial_moves_no_published_sign(self):
        p = self.base
        b = p.habits.active[1]
        own = report_of(p, "A", b, 5, p.habits.copier[b])
        other = self.flipped(p.habits.copier[b], own)
        self.assertEqual(changed(p, other), {"A own", "A trials", "A off"})
        self.assertEqual(differing_reports(p.records["A"].own, other.records["A"].own), {own})
        self.assertEqual(differing_reports(p.off.A.system_input.reports, other.off.A.system_input.reports), {own})


class CopyProbability(unittest.TestCase):
    def test_never(self):
        p = generate(overrides={"pair/copy/probability": Tape([0, 0])})
        for W in "AB":
            self.assertEqual(getattr(p.on, W), getattr(p.off, W))
            self.assertFalse(any(c.would_copy for c in p.records[W].common))
        self.assertEqual(p.reference_on, p.reference_off)
        spec3.check_pair(p)

    def test_always(self):
        p = generate(overrides={"pair/copy/probability": Tape([L, L])})
        spec3.check_pair(p)
        for W in "AB":
            own = {r.id: r.polarity for r in p.records[W].own}
            published = {r.id: r.polarity for r in getattr(p.on, W).system_input.reports}
            self.assertEqual(sum(c.used_on for c in p.records[W].common), 80)
            for b in p.habits.active:
                for t in range(40):
                    self.assertEqual(published[report_of(p, W, b, t, p.habits.copier[b])],
                                     own[report_of(p, W, b, t, p.habits.original[b])])
        for b in p.habits.active:
            s, o = p.habits.copier[b], p.habits.original[b]
            n = 131 + p.shared.extra[s]
            r = [Fraction(v, 1000) for v in p.on.reliabilities]
            self.assertEqual(p.reference_on[s], r[s] + Fraction(40, n) * (r[o] - r[s]))
            self.assertEqual(p.reference_on[o], r[o])

    def test_a_trial_equal_to_the_denominator_is_refused_64_times(self):
        with self.assertRaises(DrawFailure) as caught:
            generate(overrides={"A/copy/decisions": Tape([L] * 64 + [0] * 80)})
        self.assertEqual((caught.exception.stream_name, caught.exception.draw_index), (PREFIX + "A/copy/decisions", 0))
        p = generate(overrides={"A/copy/decisions": Tape([L] * 63 + [L - 1] + [0] * 79)})
        first = 40 * p.habits.active[0]
        self.assertEqual(p.records["A"].common[first].q, L - 1)
        self.assertEqual(p.records["A"].common[first + 1].q, 0)


class Bytes(unittest.TestCase):
    """The words straight from SHAKE256 of the input of section 4, written out here: the label, the seed, the namespace
    and the name, and the big-endian reading."""

    def words(self, name: str, count: int) -> list:
        data = b"WORLD-SPEC-3\0" + SEED.to_bytes(16, "big") + b"\0diagnostic\0v09-test/" + name.encode("ascii")
        out = hashlib.shake_256(data).digest(8 * count)
        return [int.from_bytes(out[8 * n:8 * n + 8], "big") for n in range(count)]

    def test_probabilities_and_copy_trials_are_big_endian_words(self):
        p = generate()
        self.assertEqual([p.habits.K[b] for b in p.habits.active], self.words("pair/copy/probability", 2))
        for W in "AB":
            drawn = [c.q for c in p.records[W].common if c.q is not None]
            self.assertEqual(drawn, self.words(f"{W}/copy/decisions", 80))  # no word of these streams equals L


class EntryPoints(unittest.TestCase):
    LOCKED = spec3.LockedConfiguration(spec3.VERSION, "NORMAL", 2, 40)

    def test_wrong_configurations_are_refused_before_any_stream(self):
        wrong = [(spec3.LockedConfiguration("WORLD-SPEC-2", "NORMAL", 2, 40), ValueError),
                 (spec3.LockedConfiguration(spec3.VERSION, "N1", 2, 40), ValueError),
                 (spec3.LockedConfiguration(spec3.VERSION, "NORMAL", 3, 40), ValueError),
                 (spec3.LockedConfiguration(spec3.VERSION, "NORMAL", 2, 56), ValueError),
                 ((spec3.VERSION, "NORMAL", 2, 40), TypeError),
                 (None, TypeError)]
        for entry in (spec3.GenerateNormalPairV3, spec3.GenerateGateN1PairV3):
            for configuration, error in wrong:
                with intercepted_entry_points() as recorder, self.assertRaises(error):
                    entry(0, configuration)
                self.assertEqual((recorder.constructed, recorder.opened), ([], []))

    def test_study_entry_point_asks_for_the_study_streams(self):
        with intercepted_entry_points() as recorder:
            p = spec3.GenerateNormalPairV3(5, self.LOCKED)
        self.assertEqual(recorder.constructed, [(spec3.VERSION, "study", "")])
        self.assertEqual(recorder.names, expected_names("", True))
        self.assertEqual(p.on.A.audit_data.mode, "NORMAL")

    def test_gate_entry_point_asks_for_the_n1_streams(self):
        with intercepted_entry_points() as recorder:
            p = spec3.GenerateGateN1PairV3(5, self.LOCKED)
        self.assertEqual(recorder.constructed, [(spec3.VERSION, "gate", "N1/")])
        self.assertEqual(recorder.names, expected_names("N1/", False))
        for version in (p.on, p.off):
            self.assertEqual(version.reliabilities, (775,) * 8)
            for W in "AB":
                world = getattr(version, W)
                self.assertEqual(world.audit_data.mode, "N1")
                self.assertEqual(world.scoring_data.reliabilities, (775,) * 8)
        self.assertEqual(p.reference_on, (Fraction(31, 40),) * 8)
        self.assertEqual(p.reference_off, (Fraction(31, 40),) * 8)
        self.assertEqual(len(p.habits.active), 2)
        self.assertTrue(any(c.used_on for c in p.records["A"].common))
        spec3.check_pair(p)

    def test_the_prefix_and_the_namespace_reach_the_streams(self):
        log = []
        p = spec3.generate_pair(3, namespace=NAMESPACE, prefix=PREFIX + "other/", log=log)
        self.assertEqual(log[0], PREFIX + "other/pair/structure/matching")
        self.assertIn("A rows", changed(p, generate(3)))

    def test_reliability_vectors_are_checked(self):
        for vector in ((775,) * 7, (775,) * 7 + (1001,), (0.775,) * 8):
            with self.assertRaises(ValueError):
                generate(reliabilities=vector)


class Truth(unittest.TestCase):
    def test_a_report_is_correct_iff_its_trial_is_below_the_threshold(self):
        p = generate()
        for W in "AB":
            truth = set(getattr(p.on, W).scoring_data.true_atoms)
            for r, v in zip(p.records[W].own, p.records[W].trials, strict=True):
                self.assertEqual((r.polarity == ser.POS) == (r.atom in truth), v < p.on.reliabilities[r.source])


if __name__ == "__main__":
    unittest.main()
