"""Part 3c-2 B (B-K1, B-K2, B-K6 cross test 2): the files of `F3_INPUTS/` (`confirm.f3_inputs`) and what they rest on: the truth map read in the attempt loop,
the redrawn split permutation and the kept bootstrap array.

The real-world checks use the shared fixtures of `test_v06_prr_b_results` (real development worlds, synthetic labels, no real truth); the order and the
fail-fast checks of the truth map use hand-built worlds (a spy reader), as the attempt-loop tests do."""

import ast
import dataclasses
import hashlib
import json
import re
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np

from audit.v06 import folds as FOLDS
from audit.v06.confirm import access as ACCESS
from audit.v06.confirm import attempts as AT
from audit.v06.confirm import bootstrap as BOOT
from audit.v06.confirm import f3_inputs as F3
from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import primary as P
from audit.v06.confirm.failure import Failure
from tesaron.atoms import Atom
from tesaron.enums import Channel
from tests.test_v06_confirm_common import make_attempts
from tests.test_v06_prr_b_results import CRIT_LOW, FixtureSeeds, full_size_fixtures, prr_fixtures, run_fixture_attempts

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_WORDS = ("eligib", "universe", "group", "score", "auc", "macro", "m_w", "statistic", "decision", "selected", "selection", "reject", "outcome",
                   "t_squared", "lower_bound", "discordant", "h1", "h2", "h3")


def load(files: dict, name: str):
    return json.loads(files[f"{F3.DIR}/{name}"].decode("utf-8"))


def all_keys(doc):
    if isinstance(doc, dict):
        for k, v in doc.items():
            yield k
            yield from all_keys(v)
    elif isinstance(doc, list):
        for v in doc:
            yield from all_keys(v)


# --------------------------------------------------------------------------------------------------------------------- hand-built worlds
def claim(atom):
    return (Channel.POS, atom)


class HandWorlds:
    """Hooks that build eligible worlds from hand-built folds and a spy reader that logs, in order, what is read from the truth and when eligibility is
    evaluated. The vocabulary is a few relation atoms and a class atom; the truth map is read for it."""

    ATOMS = tuple(Atom("r0", ("e0", f"x{k}")) for k in range(3)) + (Atom("c0", ("e0",)),)

    def __init__(self, plan: str, truth_map=True, fidelity_failure_at=None):
        self.plan, self.log, self.fidelity_failure_at = plan, [], fidelity_failure_at
        self.hooks = AT.Hooks(generate=self.generate, encode=lambda w, s: ("ctx", "enc"), validate=lambda w, c, e: (True, "", 0),
                              inputs_of=lambda w, c, e: SimpleNamespace(i=w.i, sources=("s0", "s1"), vocab=frozenset(self.ATOMS)),
                              build_record=self.build, fidelity=self.fidelity, truth_map_claims=AT.pos_claims_of if truth_map else None)
        self.access = ACCESS.TruthAccess(labels=self.labels)

    def generate(self, seed):
        return SimpleNamespace(i=seed - 1000)

    def build(self, inputs, split_seed, true_support):
        folds = []
        for f in range(4):
            claims = [(Channel.POS, Atom("r1", (f"e{inputs.i}", f"y{f}_{k}"))) for k in range(6)]
            groups = {c: g for c, g in zip(claims, ["OC", "OC", "OR", "OR", "D", "D"])}
            folds.append(SimpleNamespace(universe=tuple(claims), groups=groups, scores={"L": {c: 0.5 for c in claims}}))
        return SimpleNamespace(folds=tuple(folds))

    def fidelity(self, record):
        self.log.append(("fidelity",))
        ok = self.fidelity_failure_at is None
        return [FID.FidelityResult("F1", ok)]

    def labels(self, world):
        self.log.append(("labels", world.i))
        outer = self

        class Reader:
            def claim_labels(self, claims):
                claims = list(claims)
                kind = "map" if claims and all(c[1] in HandWorlds.ATOMS for c in claims) else "fold"
                outer.log.append((kind, len(claims), id(self)))
                # a claim is correct iff its hash bit is set, except in the fold labels where half of each group is wrong
                bits = {c: bool(hashlib.sha256(repr(c).encode()).digest()[0] & 1) for c in claims}
                if kind == "fold":
                    bits = {c: (k % 2 == 0) for k, c in enumerate(claims)}
                return bits

        return Reader()


class SeedsOf:
    def world(self, i):
        return 1000 + i

    def encoding(self, i):
        return 2000 + i

    def split(self, i):
        return 3000 + i


class TruthMapReadTests(unittest.TestCase):
    def run_plan(self, plan="E", **kw):
        w = HandWorlds(plan, **kw)
        real_eligible = AT.world_eligible

        def spy(groups, labels):
            w.log.append(("eligibility",))
            return real_eligible(groups, labels)

        with mock.patch.object(AT, "world_eligible", spy):
            ar = AT.run_attempts(SeedsOf(), w.access, n_required=1, max_attempts=3, hooks=w.hooks)
        return ar, w

    def test_the_truth_map_is_read_after_the_fold_labels_through_the_same_reader_and_before_eligibility(self):
        ar, w = self.run_plan("E")
        kinds = [e[0] for e in w.log]
        self.assertEqual(kinds, ["fidelity", "labels", "fold", "fold", "fold", "fold", "map", "eligibility"])
        readers = {e[2] for e in w.log if e[0] in ("fold", "map")}
        self.assertEqual(len(readers), 1)  # the SAME reader object answered the four folds and the map
        self.assertEqual(sum(1 for e in w.log if e[0] == "labels"), 1)  # `access.labels(world)` was asked once for the world
        (a,) = ar.attempts
        self.assertEqual(set(a.truth_map), set(HandWorlds.ATOMS))  # exactly the vocabulary atoms, class atoms included
        self.assertTrue(all(isinstance(v, bool) for v in a.truth_map.values()))
        self.assertEqual(w.log[6][1], len(HandWorlds.ATOMS))  # one claim per vocabulary atom

    def test_the_claims_of_the_map_are_the_pos_claims_in_the_form_of_the_universe(self):
        asked = []
        w = HandWorlds("E")
        real = w.labels

        def labels(world):
            reader = real(world)
            inner = reader.claim_labels

            def claim_labels(claims):
                claims = list(claims)
                asked.append(claims)
                return inner(claims)

            reader.claim_labels = claim_labels
            return reader

        access = ACCESS.TruthAccess(labels=labels)
        AT.run_attempts(SeedsOf(), access, n_required=1, max_attempts=2, hooks=w.hooks)
        self.assertEqual(sorted(asked[-1]), sorted((Channel.POS, a) for a in HandWorlds.ATOMS))
        self.assertTrue(all(isinstance(c, tuple) and c[0] is Channel.POS for c in asked[-1]))
        self.assertEqual(asked[0][0][0], asked[-1][0][0])  # the fold claims and the map claims have the same form

    def test_no_read_after_a_fail_fast_stop_and_no_map_for_a_world_that_stops_the_run_before_its_labels(self):
        ar, w = self.run_plan("E", fidelity_failure_at=0)
        self.assertEqual([e[0] for e in w.log], ["fidelity"])  # F1 failed: no reader, no fold label, no map
        self.assertEqual(ar.attempts[-1].status, "run_invalid")
        self.assertIsNone(ar.attempts[-1].truth_map)

    def test_a_hand_built_hooks_object_reads_no_map(self):
        ar, w = self.run_plan("E", truth_map=False)
        self.assertEqual([e[0] for e in w.log], ["fidelity", "labels", "fold", "fold", "fold", "fold", "eligibility"])
        self.assertIsNone(ar.attempts[0].truth_map)

    def test_the_production_hooks_read_the_map(self):
        self.assertIs(AT.production_hooks().truth_map_claims, AT.pos_claims_of)
        self.assertIsNone(AT.Hooks().truth_map_claims)

    def test_the_map_must_hold_exactly_the_vocabulary_atoms_and_the_pos_claims(self):
        w = HandWorlds("E")
        inputs = SimpleNamespace(vocab=frozenset(HandWorlds.ATOMS))
        reader = w.labels(SimpleNamespace(i=0))
        with self.assertRaises(ValueError):
            AT._read_truth_map(reader, inputs, lambda i: {a: (Channel.POS, a) for a in HandWorlds.ATOMS[:-1]})  # one atom missing
        with self.assertRaises(ValueError):
            AT._read_truth_map(reader, inputs, lambda i: {**{a: (Channel.POS, a) for a in HandWorlds.ATOMS}, Atom("r9", ("a", "b")): (Channel.POS, Atom("r9", ("a", "b")))})
        with self.assertRaises(ValueError):
            AT._read_truth_map(reader, inputs, lambda i: {a: (Channel.NEG, a) for a in HandWorlds.ATOMS})  # the NEG claim is not the map's
        short = SimpleNamespace(claim_labels=lambda claims: {c: True for c in list(claims)[:-1]})  # a reader that answers too little
        with self.assertRaises(ValueError):
            AT._read_truth_map(short, inputs, AT.pos_claims_of)

    def test_no_analysis_uses_the_map(self):
        """The identifier `truth_map` occurs in the attempt loop that reads it and in the module that writes it to F3_INPUTS, and nowhere else of the package."""
        found = set()
        for path in (ROOT / "audit").rglob("*.py"):
            if "truth_map" in path.read_text(encoding="utf-8"):
                found.add(path.relative_to(ROOT).as_posix())
        self.assertEqual(found, {"audit/v06/confirm/attempts.py", "audit/v06/confirm/f3_inputs.py"})

    def test_perturbing_the_map_changes_no_analysis(self):
        base = make_attempts([[(Fraction(1), Fraction(3, 4), Fraction(3, 4))] * 4, [(Fraction(3, 4), Fraction(3, 4), Fraction(3, 4))] * 4], n_required=2)
        atoms = {Atom("r0", ("a", "b")): True, Atom("r0", ("a", "c")): False}
        a1 = dataclasses.replace(base, attempts=tuple(dataclasses.replace(a, truth_map=dict(atoms)) for a in base.attempts))
        a2 = dataclasses.replace(base, attempts=tuple(dataclasses.replace(a, truth_map={k: not v for k, v in atoms.items()}) for a in base.attempts))
        r1 = P.analyze(a1, 5, crit=1.0, descriptive=False)
        r2 = P.analyze(a2, 5, crit=1.0, descriptive=False)
        self.assertEqual(dataclasses.replace(r1, attempts=None), dataclasses.replace(r2, attempts=None))  # every analysis value is the same
        self.assertTrue(np.array_equal(r1.bootstrap_index, r2.bootstrap_index))
        self.assertNotEqual(a1.attempts[0].truth_map, a2.attempts[0].truth_map)  # and the maps did differ


# --------------------------------------------------------------------------------------------------------------------- the files
class InputFilesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fx = prr_fixtures()
        cls.o3 = F3.build_inputs(cls.fx.res[("o3", True)], cls.fx.seeds, CRIT_LOW, True)
        cls.o2 = F3.build_inputs(cls.fx.res[("o2", True)], cls.fx.seeds, CRIT_LOW, True)

    def test_the_files_of_a_full_run_and_of_a_partial_run(self):
        names = lambda files: sorted(p.split("/", 1)[1] for p in files)
        expected = ["BOOTSTRAP.json", "MANIFEST.json", "RUN.json"] + [f"attempt_{k:02d}.json" for k in range(5)]
        self.assertEqual(names(self.o3), sorted(expected))  # two required worlds selected: the bootstrap array is there
        self.assertEqual(names(self.o2), sorted(set(expected) - {"BOOTSTRAP.json"}))  # fewer than required: none
        self.assertTrue(all(p.startswith("F3_INPUTS/") for p in self.o3))
        self.assertTrue(all(isinstance(v, bytes) for v in self.o3.values()))

    def test_the_manifest_lists_every_other_file_with_its_sha256(self):
        manifest = load(self.o3, "MANIFEST.json")
        self.assertEqual(sorted(manifest), ["files", "format"])
        self.assertEqual(manifest["format"], "tesaron-v0.6-prr-inputs-1")
        listed = manifest["files"]
        self.assertEqual(sorted(listed), sorted(p.split("/", 1)[1] for p in self.o3 if not p.endswith("/MANIFEST.json")))
        for name, digest in listed.items():
            self.assertEqual(digest, hashlib.sha256(self.o3[f"{F3.DIR}/{name}"]).hexdigest(), name)

    def test_attempt_files_are_contiguous_and_the_status_mapping(self):
        ar = self.fx.ar
        self.assertEqual([a.status for a in ar.attempts], ["generation_failed", "invalid", "ineligible", "eligible", "eligible"])
        docs = [load(self.o3, f"attempt_{k:02d}.json") for k in range(len(ar.attempts))]
        self.assertEqual([d["attempt"] for d in docs], list(range(5)))
        self.assertEqual([d["stage_status"] for d in docs], ["generation_failed", "invalid", "valid", "valid", "valid"])  # eligibility is not an input
        self.assertEqual([d["validity_reason"] for d in docs], [None, "synthetic validity rejection", None, None, None])
        self.assertEqual(sorted(docs[0]), ["attempt", "stage_status", "validity_reason"])
        self.assertEqual(sorted(docs[1]), ["attempt", "stage_status", "validity_reason"])
        self.assertNotIn("attempt_05.json", {p.split("/", 1)[1] for p in self.o3})  # one file per attempt made, no more

    def test_run_json_takes_its_constants_from_the_run(self):
        run = load(self.o3, "RUN.json")
        self.assertEqual(sorted(run), ["alpha_e", "bootstrap_replicates", "f6_ok", "max_attempts", "n_folds", "n_required", "t_crit"])
        self.assertEqual(run, {"n_required": 2, "max_attempts": 64, "n_folds": 4, "alpha_e": "0.7", "t_crit": float.hex(CRIT_LOW), "bootstrap_replicates": 10000,
                               "f6_ok": True})
        self.assertEqual(load(self.o2, "RUN.json")["n_required"], 3)  # the run's own object, not a literal
        self.assertEqual(load(self.o2, "RUN.json")["max_attempts"], 5)
        off = F3.build_inputs(self.fx.res[("o3", False)], self.fx.seeds, 1.6991270265334948, False)
        self.assertEqual(load(off, "RUN.json")["f6_ok"], False)
        self.assertEqual(load(off, "RUN.json")["t_crit"], "0x1.b2f9fd22b609ap+0")

    def test_a_valid_attempt_file_holds_the_inputs_and_nothing_derived(self):
        for k in (2, 3, 4):
            d = load(self.o3, f"attempt_{k:02d}.json")
            self.assertEqual(sorted(d), sorted(["attempt", "stage_status", "validity_reason", "sources", "vocabulary", "rules", "reports", "class_units", "truth",
                                                "split_permutation"]))
            self.assertEqual(d["sources"], sorted(d["sources"]))
            self.assertEqual(len(d["sources"]), 8)
            self.assertEqual(sorted(d["truth"]), sorted(d["vocabulary"]))
            for r in d["reports"]:
                self.assertEqual(sorted(r), ["atom", "polarity", "row_id", "source"])
                self.assertIsInstance(r["row_id"], str)
            self.assertEqual([r["row_id"] for r in d["reports"]], sorted(r["row_id"] for r in d["reports"]))
            for u in d["class_units"]:
                self.assertEqual(sorted(u), ["atom", "mu_neg", "mu_pos", "status"])
                self.assertIn(u["status"], ("OBSERVED", "NOT_COMPUTED"))
                self.assertEqual(repr(float(u["mu_pos"])), u["mu_pos"])
            for rule in d["rules"]:
                self.assertEqual(sorted(rule), ["body", "head", "id"])
                self.assertEqual(sorted(rule["head"]), ["args", "channel", "pred"])
            prov = d["split_permutation"]["provenance"]
            self.assertEqual(sorted(prov), ["attempt", "role", "seed"])
            self.assertEqual((prov["role"], prov["attempt"], prov["seed"]), ("split", k, str(FixtureSeeds().split(k))))

    # ---------------------------------------------------------------------------------------------------------- cross test 2
    def test_cross_test_2_every_file_has_exactly_the_whitelisted_keys_and_no_result_or_decision(self):
        whitelist = {
            "MANIFEST.json": {"format", "files"},
            "RUN.json": {"n_required", "max_attempts", "n_folds", "alpha_e", "t_crit", "bootstrap_replicates", "f6_ok"},
            "BOOTSTRAP.json": {"provenance", "n_rows", "n_cols", "rows"},
        }
        nested = {"provenance_bootstrap": {"role", "index", "seed"}, "provenance_split": {"role", "attempt", "seed"}, "report": {"row_id", "source", "atom", "polarity"},
                  "class_unit": {"atom", "status", "mu_pos", "mu_neg"}, "rule": {"id", "head", "body"}, "literal": {"pred", "args", "channel"}}
        for files in (self.o3, self.o2):
            for path, data in files.items():
                name, doc = path.split("/", 1)[1], json.loads(data.decode("utf-8"))
                if name in whitelist:
                    self.assertEqual(set(doc), whitelist[name], name)
                if name == "BOOTSTRAP.json":
                    self.assertEqual(set(doc["provenance"]), nested["provenance_bootstrap"])
                    self.assertEqual((doc["n_rows"], doc["n_cols"], len(doc["rows"]), len(doc["rows"][0])), (10000, 2, 10000, 2))
                if name.startswith("attempt_") and doc["stage_status"] == "valid":
                    self.assertEqual(set(doc["split_permutation"]["provenance"]), nested["provenance_split"])
                    self.assertEqual(set(doc["split_permutation"]), {"provenance", "values"})
                    for r in doc["reports"]:
                        self.assertEqual(set(r), nested["report"])
                    for u in doc["class_units"]:
                        self.assertEqual(set(u), nested["class_unit"])
                    for rule in doc["rules"]:
                        self.assertEqual(set(rule), nested["rule"])
                        for lit in [rule["head"]] + rule["body"]:
                            self.assertEqual(set(lit), nested["literal"])
                # no key of any depth is a result or a decision; no value says eligible, ineligible or selected
                for key in all_keys(doc):
                    if not key.startswith(("r", "c")) or "(" not in key:  # an atom text is a key of the truth map
                        low = key.lower()
                        self.assertFalse(any(w in low for w in FORBIDDEN_WORDS), (name, key))
                text = data.decode("utf-8").lower()
                for word in ('"eligible"', '"ineligible"', "eligib", "selected", "outcome"):
                    self.assertNotIn(word, text, (name, word))

    def test_no_value_of_a_later_stage_is_in_the_inputs(self):
        """Neither a universe nor a group nor a score nor an AUC: no claim text ("POS ..." / "NEG ...") and no fraction appears in any input file."""
        for data in self.o3.values():
            text = data.decode("utf-8")
            self.assertIsNone(re.search(r'"(POS|NEG) [^"]*"\s*:', text))  # no claim text as a key
            self.assertIsNone(re.search(r'"-?[0-9]+/[0-9]+"', text))  # no exact rational anywhere

    def test_the_bytes_are_canonical_and_deterministic(self):
        again = F3.build_inputs(self.fx.res[("o3", True)], self.fx.seeds, CRIT_LOW, True)
        self.assertEqual(again, self.o3)
        for data in self.o3.values():
            doc = json.loads(data.decode("utf-8"))
            self.assertEqual(data, (json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8"))

    # ---------------------------------------------------------------------------------------------------------- the truth map
    def test_the_truth_map_is_complete_and_a_missing_atom_is_refused(self):
        res = self.fx.res[("o3", True)]
        for k in (2, 3, 4):
            a = res.attempts.attempts[k]
            d = load(self.o3, f"attempt_{k:02d}.json")
            self.assertEqual(set(d["truth"]), {str(x) for x in a.record.inputs.vocab})
            self.assertEqual(d["truth"], {str(x): v for x, v in a.truth_map.items()})
        # the map agrees with the fold labels where the claims coincide (same reader), and the ineligible attempt's reader said "correct" for every atom
        a2 = res.attempts.attempts[2]
        self.assertTrue(all(a2.truth_map.values()))
        a3 = res.attempts.attempts[3]
        for fr, labels in zip(a3.record.folds, a3.labels):
            for c in fr.universe:
                if c[0] is Channel.POS:
                    self.assertEqual(labels[c], a3.truth_map[c[1]])  # (the synthetic reader is a hash of the claim, so only the POS claims coincide)

        def refused(truth_map):
            attempts = list(res.attempts.attempts)
            attempts[3] = dataclasses.replace(attempts[3], truth_map=truth_map)
            broken = dataclasses.replace(res, attempts=dataclasses.replace(res.attempts, attempts=tuple(attempts)))
            with self.assertRaises(F3.InputsRefused):
                F3.build_inputs(broken, self.fx.seeds, CRIT_LOW, True)

        full = res.attempts.attempts[3].truth_map
        refused(None)
        refused({k: v for k, v in list(full.items())[1:]})  # one atom missing
        refused({**full, Atom("r0", ("zz", "zz")): True})  # an extra atom

    def test_an_invalid_run_has_no_inputs(self):
        invalid = P.invalid_result(self.fx.ar, Failure("F1", "attempt 2"))
        with self.assertRaises(F3.InputsRefused):
            F3.build_inputs(invalid, self.fx.seeds, CRIT_LOW, True)

    # ---------------------------------------------------------------------------------------------------------- the split permutation (B-K2)
    def test_the_array_is_the_one_drawn_inside_the_split_function(self):
        res = self.fx.res[("o3", True)]
        for k in (2, 3, 4):
            record = res.attempts.attempts[k].record
            captured = []
            real = np.random.Generator

            class Spy:
                def __init__(self, bit_generator):
                    self._generator = real(bit_generator)

                def permutation(self, n):
                    out = self._generator.permutation(n)
                    captured.append(([int(v) for v in out], n))
                    return out

            with mock.patch.object(FOLDS.np.random, "Generator", Spy):
                assignment = FOLDS.split_relation_atoms_balanced(record.inputs.vocab, record.split_seed, 4)
            self.assertEqual(len(captured), 1)
            drawn, n = captured[0]
            n_relation = sum(1 for a in record.inputs.vocab if not a.pred.startswith("c"))
            self.assertEqual(n, n_relation)
            written = load(self.o3, f"attempt_{k:02d}.json")["split_permutation"]["values"]
            self.assertEqual(written, drawn)  # the raw array of the call itself, not only the assignment it gives
            self.assertEqual(F3.split_permutation(record.inputs.vocab, record.split_seed)[0], drawn)
            self.assertEqual(assignment, record.assignment)
            self.assertEqual(F3.split_permutation(record.inputs.vocab, record.split_seed)[1], record.assignment)

    def test_the_redraw_is_deterministic_and_makes_the_same_call_on_a_generator_of_its_own(self):
        record = self.fx.res[("o3", True)].attempts.attempts[3].record
        first = F3.split_permutation(record.inputs.vocab, record.split_seed)
        self.assertEqual(F3.split_permutation(record.inputs.vocab, record.split_seed), first)
        np.random.seed(7)
        state = np.random.get_state()
        calls = []
        real_pcg, real_gen = np.random.PCG64, np.random.Generator

        def pcg(seed):
            calls.append(("PCG64", seed))
            return real_pcg(seed)

        def gen(bit_generator):
            calls.append(("Generator", type(bit_generator).__name__))
            return real_gen(bit_generator)

        with mock.patch.object(np.random, "PCG64", pcg), mock.patch.object(np.random, "Generator", gen), \
                mock.patch.object(np.random, "default_rng", side_effect=AssertionError("another generator")), mock.patch.object(np.random, "seed", side_effect=AssertionError("global seed")):
            again = F3.split_permutation(record.inputs.vocab, record.split_seed)
        self.assertEqual(again, first)
        self.assertEqual(calls, [("PCG64", record.split_seed), ("Generator", "PCG64")])  # one state rebuilt from the seed, one generator
        after = np.random.get_state()
        self.assertEqual(state[0], after[0])
        self.assertTrue(np.array_equal(state[1], after[1]) and state[2:] == after[2:])  # the legacy global state is untouched

    def test_building_the_inputs_makes_only_the_redraws_and_changes_the_order_of_no_generator_call(self):
        res = self.fx.res[("o3", True)]
        constructed = []
        real_pcg = np.random.PCG64

        def pcg(seed):
            constructed.append(seed)
            return real_pcg(seed)

        with mock.patch.object(np.random, "PCG64", pcg), mock.patch.object(BOOT, "resamples", side_effect=AssertionError("regenerated")):
            F3.build_inputs(res, self.fx.seeds, CRIT_LOW, True)
        valid = [a for a in res.attempts.attempts if a.record is not None]
        self.assertEqual(constructed, [a.record.split_seed for a in valid])  # exactly one per valid attempt, in attempt order, and no bootstrap draw

    def test_a_split_array_that_does_not_give_the_recorded_assignment_raises(self):
        res = self.fx.res[("o3", True)]
        attempts = list(res.attempts.attempts)
        rec = attempts[3].record
        wrong = dataclasses.replace(rec, assignment={a: (f + 1) % 4 for a, f in rec.assignment.items()})
        attempts[3] = dataclasses.replace(attempts[3], record=wrong)
        broken = dataclasses.replace(res, attempts=dataclasses.replace(res.attempts, attempts=tuple(attempts)))
        with self.assertRaises(F3.InputsRefused):
            F3.build_inputs(broken, self.fx.seeds, CRIT_LOW, True)

    def test_the_seed_of_the_record_must_be_the_seed_tables(self):
        class Other(FixtureSeeds):
            def split(self, i):
                return super().split(i) + 1

        with self.assertRaises(F3.InputsRefused):
            F3.build_inputs(self.fx.res[("o3", True)], Other(), CRIT_LOW, True)

    # ---------------------------------------------------------------------------------------------------------- the bootstrap array
    def test_the_bootstrap_file_is_the_array_the_analysis_used(self):
        res = self.fx.res[("o3", True)]
        doc = load(self.o3, "BOOTSTRAP.json")
        self.assertEqual(doc["rows"], res.bootstrap_index.tolist())
        self.assertEqual(doc["provenance"], {"role": "bootstrap", "index": 0, "seed": str(self.fx.seeds.bootstrap)})
        # the H2 intervals and the lower bound were computed from that very array
        self.assertEqual(res.lower_bound, BOOT.lower_bound(res.world_values, res.bootstrap_index))
        self.assertIsNone(self.fx.res[("o2", True)].bootstrap_index)

    def test_the_analysis_computes_the_array_once_and_keeps_that_object(self):
        base = make_attempts([[(Fraction(1), Fraction(3, 4), Fraction(3, 4))] * 4, [(Fraction(3, 4), Fraction(3, 4), Fraction(3, 4))] * 4], n_required=2)
        seen = []
        real = BOOT.resamples

        def spy(seed, n):
            out = real(seed, n)
            seen.append(out)
            return out

        with mock.patch.object(BOOT, "resamples", spy):
            res = P.analyze(base, 99, crit=1.0, descriptive=False)
        self.assertEqual(len(seen), 1)
        self.assertIs(res.bootstrap_index, seen[0])  # the very object, not an equal one
        self.assertEqual(res.bootstrap_index.shape, (10000, 2))

    def test_the_array_exists_only_with_the_required_number_of_worlds(self):
        world = [(Fraction(1), Fraction(3, 4), Fraction(3, 4))] * 4
        full = P.analyze(make_attempts([world] * 30, n_required=30), 3, descriptive=False)
        self.assertEqual(full.bootstrap_index.shape, (10000, 30))
        self.assertEqual(full.outcome, "supported")
        few = P.analyze(make_attempts([world] * 29, n_required=30), 3, descriptive=False)
        self.assertEqual(few.outcome, "not_enough_eligible_worlds")
        self.assertIsNone(few.bootstrap_index)
        invalid = P.invalid_result(None, Failure("F1", "x"))
        self.assertIsNone(invalid.bootstrap_index)

    def test_a_result_with_a_missing_or_misshapen_array_is_refused(self):
        res = self.fx.res[("o3", True)]
        with self.assertRaises(F3.InputsRefused):
            F3.build_inputs(dataclasses.replace(res, bootstrap_index=None), self.fx.seeds, CRIT_LOW, True)
        with self.assertRaises(F3.InputsRefused):
            F3.build_inputs(dataclasses.replace(res, bootstrap_index=res.bootstrap_index[:, :1]), self.fx.seeds, CRIT_LOW, True)
        part = self.fx.res[("o2", True)]
        with self.assertRaises(F3.InputsRefused):
            F3.build_inputs(dataclasses.replace(part, bootstrap_index=res.bootstrap_index), self.fx.seeds, CRIT_LOW, True)

    def test_full_size_inputs_hold_the_bootstrap_array_only_with_thirty_worlds(self):
        fx = full_size_fixtures()
        full = F3.build_inputs(fx.res[("o4", True)], fx.seeds, 1.6991270265334948, True)
        doc = load(full, "BOOTSTRAP.json")
        self.assertEqual((doc["n_rows"], doc["n_cols"], len(doc["rows"]), len(doc["rows"][0])), (10000, 30, 10000, 30))
        self.assertEqual(doc["rows"], fx.res[("o4", True)].bootstrap_index.tolist())
        self.assertEqual(sorted(p.split("/", 1)[1] for p in full), sorted(["BOOTSTRAP.json", "MANIFEST.json", "RUN.json"] + [f"attempt_{k:02d}.json" for k in range(30)]))
        self.assertEqual(load(full, "RUN.json")["t_crit"], "0x1.b2f9fd22b609ap+0")
        self.assertEqual(load(full, "RUN.json")["n_required"], 30)
        part = F3.build_inputs(fx.res[("o2", True)], fx.seeds, 1.6991270265334948, True)
        self.assertNotIn("F3_INPUTS/BOOTSTRAP.json", part)
        self.assertEqual(len([p for p in part if "attempt_" in p]), 64)  # one file per attempt made, 00 ... 63
        self.assertEqual(load(part, "attempt_63.json"), {"attempt": 63, "stage_status": "generation_failed", "validity_reason": None})

    # ---------------------------------------------------------------------------------------------------------- the import boundary
    def test_import_boundary_of_the_two_modules(self):
        forbidden = {"audit.v06.confirm.seal", "audit.v06.sealed_labels", "audit.v06.confirm.access", "audit.v06.confirm.runner", "audit.v06.sealed_eligibility"}
        for name in ("f3_inputs", "results"):
            tree = ast.parse((ROOT / "audit" / "v06" / "confirm" / f"{name}.py").read_text(encoding="utf-8"))
            imported = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imported |= {a.name for a in node.names}
                elif isinstance(node, ast.ImportFrom):
                    imported.add(node.module)
                    imported |= {f"{node.module}.{a.name}" for a in node.names}
            self.assertFalse(imported & forbidden, (name, imported & forbidden))


if __name__ == "__main__":
    unittest.main()
