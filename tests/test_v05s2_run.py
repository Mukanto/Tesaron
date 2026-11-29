"""v0.5 stage 2: the runner. Development mode has no path to the truth; the test step runs end to end on development worlds with a
SYNTHETIC truth function and a SYNTHETIC given support (no real correctness is computed, no true reliability is paired with a learned
degree); nothing is written before the end; a control disagreement writes nothing; the test function has no default truth (R1-10)."""

import contextlib
import hashlib
import inspect
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_v05s2_common as common
from audit.run_v02 import ControlDisagreement, Refused
from audit.v03.seeds import seeder
from audit.v04.diagnosis import to_jsonable
from audit.v05.density import FORBIDDEN_KEY_PARTS, forbidden_keys
from audit.v05.runner import arms as A
from audit.v05.runner import pipeline, run_v05, variants
from audit.v05.worlds import build_v05, check_valid_v05
from audit.worldset import WorldSetError
from tesaron.worlds import World, WorldGenerationError

ROOT = Path(__file__).resolve().parent.parent
BLOCKED = ("truth", "true_atoms", "source_reliabilities", "base_facts", "base_classes", "params")


class Armed:
    """Makes every truth-bearing attribute of a World raise while `on` is True: patch `World.__getattribute__` with `.guard`."""

    def __init__(self):
        self.on = False
        orig = World.__getattribute__
        state = self

        def guard(world, name):
            if state.on and name in BLOCKED:
                raise AssertionError(f"truth-bearing attribute {name!r} of the World was read after validity")
            return orig(world, name)

        self.guard = guard


class DevelopmentModeTests(unittest.TestCase):
    def test_the_dev_path_reads_no_truth_after_validity(self):
        armed = Armed()
        real_valid = run_v05.check_valid_v05

        def build(ws, es, m):
            armed.on = False  # building reads the reliabilities (the given support) and generates the truth
            return build_v05(ws, es, m)

        def valid(world, ctx, enc):
            res = real_valid(world, ctx, enc)  # validity (D5) uses the truth for |H| and returns only valid, reason
            armed.on = True
            return res

        with mock.patch.object(World, "__getattribute__", armed.guard), mock.patch.object(run_v05, "check_valid_v05", valid):
            doc, lines = run_v05.dev_document(2, build=build)
            self.assertTrue(armed.on)
        self.assertEqual(doc["n_valid"], 2)
        self.assertEqual(doc["controls_passed"], {"n_worlds": 2, "F1": 2, "F2": 2, "F4": 2, "F5": 2})

    def test_the_guard_itself_works(self):
        armed = Armed()
        world, _, _ = build_v05(930000, 940000, 4)
        with mock.patch.object(World, "__getattribute__", armed.guard):
            armed.on = True
            for name in BLOCKED:
                with self.assertRaises(AssertionError):
                    getattr(world, name)
            self.assertTrue(world.report_rows)  # feature and report rows stay readable
            armed.on = False
            self.assertTrue(world.true_atoms)

    def test_the_dev_document_has_no_forbidden_key_and_no_correctness_field(self):
        doc, _ = run_v05.dev_document(1)
        self.assertEqual(forbidden_keys(to_jsonable(doc)), [])
        self.assertEqual(doc["forbidden_key_scan"], {"parts": list(FORBIDDEN_KEY_PARTS), "found": []})
        w = doc["worlds"][0]
        self.assertEqual(set(w), {"draw", "world_seed", "enc_seed", "controls", "sizes", "n_distinct_d_s", "d_s_not_all_equal", "seconds"})
        self.assertEqual(set(w["sizes"]), {"learned", "given", "learned_c", "nt2", "arm_s", "arm_o", "contested", "m1"})
        self.assertEqual(set(w["sizes"]["arm_s"]), {"n_permutations", "n_defined"})
        self.assertEqual(w["sizes"]["arm_s"]["n_permutations"], 20)
        self.assertEqual(set(w["sizes"]["arm_o"]), {"n", "n_bands", "band_sizes", "defined"})
        self.assertEqual(set(w["sizes"]["m1"]), {"valid", "reason", "learned", "given"})
        self.assertEqual(set(w["sizes"]["contested"]["learned"]), {"n_contested", "n_lost_to_ties"})
        self.assertEqual(set(doc["definedness"]["defined"]) >= {"arm_o_T2", "arm_s_all_20_defined", "m1_valid",
                                                                "m1_learned_T2", "m1_given_T2"}, True)
        self.assertEqual(set(doc["contested_totals"]), {"learned", "given"})
        self.assertEqual(set(w["sizes"]["learned"]["arms"]), {"T2", "D", "L", "B2", "B5", "Z"})
        self.assertEqual(set(w["sizes"]["learned"]["arms"]["T2"]), {"n", "n_bands", "band_sizes", "defined"})
        self.assertEqual((w["draw"], w["world_seed"], w["enc_seed"]), (0, 930000, 940000))
        self.assertTrue(doc["implementer_interpretations"])

    def test_the_forbidden_key_scan_catches_a_planted_key(self):
        for part in FORBIDDEN_KEY_PARTS:
            self.assertEqual(len(forbidden_keys({"a": {f"x_{part}_y": 1}})), 1, part)

    def test_the_dev_functions_name_no_truth_function(self):
        tokens = (".truth", "true_atoms", "source_reliabilities", "world_result", "correctness_of", "truth_fn", "truth_of",
                  "S.correct", "spearman_of", "band_outcome", "band_errors", "twin_outcome", "outcome_of", "flat_profile_of")
        for fn in (run_v05.dev_document, run_v05.run_dev, run_v05.generate_valid_v05, run_v05.check_controls,
                   pipeline.build_work, pipeline.build_m1, pipeline.size_document, variants.permutations_of,
                   variants.permuted_support, variants.own_blame_degrees, variants.relation_units,
                   variants.system_units, variants.statement_counts):
            src = inspect.getsource(fn)
            for token in tokens:
                self.assertNotIn(token, src, (fn.__name__, token))

    def test_run_dev_writes_only_outside_prereg_and_run_and_never_overwrites(self):
        for bad in (ROOT / "prereg" / "x.json", ROOT / "run" / "v05" / "x.json", ROOT / "run"):
            with self.assertRaises(Refused):
                run_v05.run_dev(bad, 1)
            self.assertFalse((ROOT / "prereg" / "x.json").exists() or (ROOT / "run" / "v05" / "x.json").exists())
        tmp = Path(tempfile.mkdtemp(prefix="v05s2_dev_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "exists.json").write_text("{}", encoding="utf-8")
        with self.assertRaises(Refused):
            run_v05.run_dev(tmp / "exists.json", 1)

    def test_the_command_line_usage_errors(self):
        self.assertEqual(run_v05.main(["dev"]), run_v05.EXIT_USAGE)
        self.assertEqual(run_v05.main(["test", "--n", "3"]), run_v05.EXIT_USAGE)
        self.assertEqual(run_v05.main(["reproduce", "--out", "x"]), run_v05.EXIT_USAGE)
        self.assertEqual(run_v05.main(["dev", "--out", "x.json", "--n", "0"]), run_v05.EXIT_USAGE)


class WorldSetTests(unittest.TestCase):
    def test_an_invalid_draw_is_replaced_by_the_next_index_and_the_reasons_are_recorded(self):
        calls = {"n": 0}
        real = run_v05.check_valid_v05

        def valid(world, ctx, enc):
            calls["n"] += 1
            return (False, "pcm_unusable", 0) if calls["n"] <= 2 else real(world, ctx, enc)

        def build(ws, es, m):
            if ws == 930003:
                raise WorldGenerationError("no")
            return build_v05(ws, es, m)

        with mock.patch.object(run_v05, "check_valid_v05", valid):
            recs, rejected = run_v05.generate_valid_v05(3, seeder("dev"), 4, build=build)
        self.assertEqual([r.draw for r in recs], [2, 4, 5])
        self.assertEqual([(r["draw"], r["reason"]) for r in rejected], [(0, "pcm_unusable"), (1, "pcm_unusable"), (3, "generator_failed")])
        self.assertEqual([(r.world_seed, r.enc_seed) for r in recs], [(930002, 940002), (930004, 940004), (930005, 940005)])

    def test_the_draw_cap_stops_the_run(self):
        with mock.patch.object(run_v05, "check_valid_v05", lambda *a: (False, "h_too_small", 0)):
            with self.assertRaises(WorldSetError):
                run_v05.generate_valid_v05(2, seeder("dev"), 4, max_draws=3)

    def test_a_repeated_world_seed_is_rejected_as_a_duplicate(self):
        def sd(role, i):
            if role == "world-test":
                return 930000 + (0 if i == 1 else i)
            return 940000 + i

        recs, rejected = run_v05.generate_valid_v05(2, sd, 4)
        self.assertEqual([r["reason"] for r in rejected], ["duplicate_seed"])
        self.assertEqual([r.draw for r in recs], [0, 2])

    def test_the_test_seeds_are_the_salted_formula_of_v03(self):
        from audit.v03.seeds import seed

        sd = seeder("c" * 64, "s" * 64)
        self.assertEqual(sd("world-test", 5), seed("c" * 64, "s" * 64, "world-test", 5))
        self.assertGreaterEqual(sd("enc-test", 0), 1_000_000)


class TestStepTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = common.make_run("a", 2)

    def test_the_files_written(self):
        names = sorted(p.name for p in self.out.iterdir())
        self.assertEqual(names, ["F3_INPUTS", "PER_WORLD.json", "RUN_META.json", "VERDICTS.json", "WORLDS.json"])
        self.assertEqual(sorted(p.name for p in (self.out / "F3_INPUTS").iterdir()), ["930000.json", "930001.json"])
        for p in self.out.rglob("*.json"):
            self.assertNotIn(b"\r", p.read_bytes(), p.name)  # LF only

    def test_verdicts_are_byte_reproducible_and_carry_no_timing(self):
        again = common.make_run("b", 2)
        self.assertEqual((self.out / "VERDICTS.json").read_bytes(), (again / "VERDICTS.json").read_bytes())
        self.assertEqual((self.out / "PER_WORLD.json").read_bytes(), (again / "PER_WORLD.json").read_bytes())
        self.assertEqual((self.out / "WORLDS.json").read_bytes(), (again / "WORLDS.json").read_bytes())
        doc = json.loads((self.out / "VERDICTS.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(doc), ["contested", "core_sha256", "m1", "n_rejected_draws", "n_test_worlds", "report", "verdict_table",
                                       "world_hashes"])
        self.assertEqual(sorted(doc["world_hashes"]), ["930000", "930001"])
        self.assertEqual(doc["core_sha256"], "dev")
        meta = json.loads((self.out / "RUN_META.json").read_text(encoding="utf-8"))
        self.assertIn("python", meta["environment"])
        self.assertEqual(len(meta["seconds_per_world"]), 2)
        self.assertEqual(meta["implementer_interpretations"], run_v05.IMPLEMENTER_INTERPRETATIONS)

    def test_the_verdict_with_two_worlds_is_insufficient(self):
        doc = json.loads((self.out / "VERDICTS.json").read_text(encoding="utf-8"))
        t = doc["verdict_table"]["t2"]
        self.assertEqual(t["verdict"], "INSUFFICIENT")
        self.assertEqual(t["n_defined"] + t["n_undefined"], 2)
        self.assertIn("insufficient worlds", doc["report"]["verdict_sentence"])

    def test_per_world_documents_follow_the_schema_fields(self):
        per = json.loads((self.out / "PER_WORLD.json").read_text(encoding="utf-8"))["worlds"]
        w = per["930000"]
        for key in ("world_seed", "sources", "sources_c", "learned", "given", "learned_c", "nt2", "spearman", "controls", "draw",
                    "arm_s", "arm_o", "flat_profile", "flat_exact", "m1", "contested", "counts"):
            self.assertIn(key, w)
        self.assertEqual(sorted(w["arm_s"]), ["h", "outcomes"])
        self.assertEqual(len(w["arm_s"]["outcomes"]), 20)
        self.assertEqual(sorted(w["arm_o"]), ["band_sizes", "defined", "errors", "n", "n_bands", "outcome"])
        self.assertNotIn("arm_e", w)  # the equal-degree arm is dropped (PREREG 3.4)
        self.assertEqual(sorted(w["flat_profile"]), ["given", "learned"])
        self.assertEqual(sorted(w["m1"]), ["given", "learned", "reason", "valid"])
        self.assertEqual(sorted(w["contested"]["given"]), ["n_contested", "n_lost_to_ties"])
        self.assertEqual(sorted(w["learned"]), ["arms", "statements", "t2"])
        self.assertEqual(sorted(w["learned"]["arms"]), ["B2", "B5", "D", "L", "Z"])
        stm = next(iter(w["learned"]["statements"].values()))
        self.assertEqual(sorted(stm), ["band", "correct", "degree", "derived", "value"])
        self.assertIsInstance(stm["degree"], str)
        self.assertEqual({k: v["ok"] for k, v in w["controls"].items()}, {"F1": True, "F2": True, "F4": True, "F5": True})
        first = next(iter(w["sources"].values()))
        self.assertEqual(sorted(first), ["c_s", "d_s", "n_s"])
        self.assertRegex(first["d_s"], r"^\d+/\d+$")
        # the statements' bands are those of the 3-band population and the counts add up
        bands = [s["band"] for s in w["learned"]["statements"].values()]
        self.assertEqual(sorted(set(bands)), [0, 1, 2])
        self.assertEqual(sum(w["learned"]["t2"]["band_sizes"]), len(bands))

    def test_the_f3_input_holds_the_truth_the_support_and_no_run_result(self):
        doc = json.loads((self.out / "F3_INPUTS" / "930000.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(doc), sorted(["world_seed", "enc_seed", "draw_index", "entities", "sources", "vocabulary", "rules",
                                              "reports_derive", "class_units", "given_support", "permutations", "truth", "floor",
                                              "alpha_e"]))
        self.assertEqual(len(doc["permutations"]), 20)
        self.assertTrue(all(sorted(p) == list(range(8)) for p in doc["permutations"]))
        self.assertEqual(doc["permutations"], [list(p) for p in variants.permutations_of(seeder("dev"), doc["draw_index"])])
        self.assertEqual(sorted(doc["truth"]), doc["vocabulary"])
        self.assertEqual(len(doc["sources"]), 8)
        self.assertEqual(set(doc["given_support"]), set(doc["sources"]))
        self.assertEqual((doc["floor"], doc["alpha_e"]), ("0.5", "0.7"))
        self.assertTrue(all(set(c) == {"atom", "mu_pos", "status"} for c in doc["class_units"]))
        keys = set()

        def collect(obj):
            if isinstance(obj, dict):
                keys.update(obj)
                for v in obj.values():
                    collect(v)
            elif isinstance(obj, list):
                for v in obj:
                    collect(v)

        collect(doc)
        for word in ("d_s", "n_s", "c_s", "band", "outcome", "outcomes", "statements", "implicated", "errors", "derived", "degree",
                     "h", "flat_profile"):
            self.assertNotIn(word, keys)

    def test_nothing_is_written_when_a_control_disagrees(self):
        tmp = Path(tempfile.mkdtemp(prefix="v05s2_stop_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        out = tmp / "out"
        with mock.patch.object(run_v05, "run_controls", lambda work, names: {"F1": (False, "planted"), "F2": (True, "")}):
            with self.assertRaises(ControlDisagreement):
                run_v05.run_test("dev", None, out, n_test=1, sd=seeder("dev"), truth_of=common.fake_truth_of,
                                 build=common.synthetic_build)
        self.assertFalse(out.exists())

    def test_nothing_is_written_when_the_correctness_phase_crashes(self):
        tmp = Path(tempfile.mkdtemp(prefix="v05s2_crash_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        out = tmp / "out"
        calls = {"n": 0}
        real = run_v05.world_result

        def crashing(work, truth_fn, m1_truth_fn=None):
            calls["n"] += 1
            if calls["n"] == 2:
                raise RuntimeError("boom")
            return real(work, truth_fn, m1_truth_fn)

        with mock.patch.object(run_v05, "world_result", crashing):
            with self.assertRaises(RuntimeError):
                run_v05.run_test("dev", None, out, n_test=2, sd=seeder("dev"), truth_of=common.fake_truth_of,
                                 build=common.synthetic_build)
        self.assertFalse(out.exists())

    def test_the_controls_run_on_all_worlds_before_any_truth_is_asked_for(self):
        tmp = Path(tempfile.mkdtemp(prefix="v05s2_order_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        events = []
        real_controls = run_v05.run_controls

        def controls(work, names):
            events.append("controls")
            return real_controls(work, names)

        def truth_of(world):
            events.append("truth")
            return common.fake_truth_of(world)

        with mock.patch.object(run_v05, "run_controls", controls):
            run_v05.run_test("dev", None, tmp / "out", n_test=2, sd=seeder("dev"), truth_of=truth_of, build=common.synthetic_build)
        self.assertEqual(events[:2], ["controls", "controls"])  # the controls of every world come before the first truth function
        self.assertEqual(set(events[2:]), {"truth"})
        self.assertGreaterEqual(len(events), 4)  # a truth function per world, and one for each world valid at m = 1

    def test_a_real_run_never_overwrites(self):
        with self.assertRaises(Refused):
            run_v05.run_test("dev", None, self.out, n_test=1, sd=seeder("dev"), truth_of=common.fake_truth_of,
                             build=common.synthetic_build)

    def test_reproduce_compares_the_sha256_of_the_two_verdict_files(self):
        tmp = Path(tempfile.mkdtemp(prefix="v05s2_repro_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        run_dir = tmp / "run" / "v05"
        shutil.copytree(self.out, run_dir)

        def fake_test(core, salt, out):
            shutil.copytree(self.out, out)

        with mock.patch.object(run_v05, "check_committed_clean", lambda root, rel: None):
            info = run_v05.reproduce(tmp, "dev", "dev", truth_of=common.fake_truth_of, test_fn=fake_test)
            self.assertTrue(info["equal"])
            shutil.rmtree(tmp / "run" / "v05_repro")
            (run_dir / "VERDICTS.json").write_bytes((run_dir / "VERDICTS.json").read_bytes() + b" ")
            self.assertFalse(run_v05.reproduce(tmp, "dev", "dev", truth_of=common.fake_truth_of, test_fn=fake_test)["equal"])
            with self.assertRaises(Refused):  # run/v05_repro exists
                run_v05.reproduce(tmp, "dev", "dev", truth_of=common.fake_truth_of, test_fn=fake_test)


class NoDefaultTruthTests(unittest.TestCase):
    """R1-10: no path reaches the world's truth by omission. Only `main`'s real test and reproduce paths pass it."""

    def test_the_test_functions_have_a_required_truth_of(self):
        for fn in (run_v05.run_test, run_v05.evaluate_test, run_v05.reproduce):
            param = inspect.signature(fn).parameters["truth_of"]
            self.assertIs(param.default, inspect.Parameter.empty, fn.__name__)
            self.assertEqual(param.kind, inspect.Parameter.KEYWORD_ONLY, fn.__name__)
        self.assertFalse(hasattr(run_v05, "default_truth_of"))

    def test_calling_run_test_without_a_truth_function_is_a_type_error(self):
        tmp = Path(tempfile.mkdtemp(prefix="v05s2_notruth_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        with self.assertRaises(TypeError):
            run_v05.run_test("dev", None, tmp / "out", n_test=1, sd=seeder("dev"))
        self.assertFalse((tmp / "out").exists())

    def test_the_worlds_truth_appears_in_the_source_of_main_only(self):
        source = inspect.getsource(run_v05)
        carriers = []
        for name, obj in inspect.getmembers(run_v05, inspect.isfunction):
            if obj.__module__ == run_v05.__name__ and ".truth" in inspect.getsource(obj):
                carriers.append(name)
        self.assertEqual(carriers, ["main"])
        self.assertEqual(source.count("world.truth"), 1)
        self.assertIn("real_truth_of", inspect.getsource(run_v05.main))
        main_source = inspect.getsource(run_v05.main)
        self.assertLess(main_source.index("chain.real_preconditions"), main_source.index("real_truth_of"))  # after the chain checks


class SentinelTests(unittest.TestCase):
    """R1-4: a test path never pairs a learned d_s with a world's true reliabilities. The runs use a synthetic given support; the
    world's `source_reliabilities` (like its truth) raises after validity."""

    def guarded_run(self, tmp, spearman=None):
        armed = Armed()
        real_valid = run_v05.check_valid_v05
        real_documents = run_v05.documents

        def build(ws, es, m):
            armed.on = False  # building reads the true reliabilities (and generates the truth), as in a real run
            return common.synthetic_build(ws, es, m)

        def valid(world, ctx, enc):
            res = real_valid(world, ctx, enc)
            armed.on = True  # from here on the world's truth and reliabilities are off limits
            return res

        def documents(core, bundle):
            armed.on = False  # the canonical hash of the world serialises every attribute: it is not a pairing
            return real_documents(core, bundle)

        patches = [mock.patch.object(World, "__getattribute__", armed.guard), mock.patch.object(run_v05, "check_valid_v05", valid),
                   mock.patch.object(run_v05, "documents", documents)]
        if spearman is not None:
            patches.append(mock.patch.object(pipeline, "spearman_of", spearman))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        return run_v05.run_test("dev", None, tmp / "out", n_test=1, sd=seeder("dev"), truth_of=common.fake_truth_of, build=build)

    def test_a_run_with_the_guard_armed_reads_no_reliability_and_pairs_with_the_synthetic_support(self):
        tmp = Path(tempfile.mkdtemp(prefix="v05s2_sentinel_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        self.guarded_run(tmp)
        per = json.loads((tmp / "out" / "PER_WORLD.json").read_text(encoding="utf-8"))["worlds"]["930000"]
        from audit.exact import str_frac

        d_s = [str_frac(per["sources"][s]["d_s"]) for s in sorted(per["sources"])]
        self.assertEqual(per["spearman"], A.spearman(d_s, list(common.SENTINEL_VALUES)))  # paired with the sentinel values
        inp = json.loads((tmp / "out" / "F3_INPUTS" / "930000.json").read_text(encoding="utf-8"))
        self.assertEqual([inp["given_support"][s] for s in sorted(inp["given_support"])], [repr(v) for v in common.SENTINEL_VALUES])

    def test_a_spearman_that_reads_the_true_reliabilities_is_caught(self):
        tmp = Path(tempfile.mkdtemp(prefix="v05s2_sentinel_bad_"))
        self.addCleanup(shutil.rmtree, tmp, True)

        def bad(work):
            ys = [work.world.source_reliabilities[s] for s in sorted(work.context.support)]  # the true reliabilities
            return A.spearman([work.record["sources"][s]["d_s"] for s in sorted(work.context.support)], ys)

        with self.assertRaises(AssertionError):
            self.guarded_run(tmp, spearman=bad)
        self.assertFalse((tmp / "out").exists())

    def test_params_hold_the_true_reliabilities_and_the_guard_blocks_them_too(self):
        # R2-6: World.params carries the same reliabilities as World.source_reliabilities
        self.assertIn("params", BLOCKED)
        world, _, _ = build_v05(930000, 940000, 4)
        self.assertEqual(sorted(p.value for p in world.params.source_reliabilities),
                         sorted(v.value for v in world.source_reliabilities.values()))
        tmp = Path(tempfile.mkdtemp(prefix="v05s2_sentinel_params_"))
        self.addCleanup(shutil.rmtree, tmp, True)

        def bad(work):
            ys = [p.value for p in work.world.params.source_reliabilities]  # the true reliabilities, through params
            return A.spearman([work.record["sources"][s]["d_s"] for s in sorted(work.context.support)], ys)

        with self.assertRaises(AssertionError):
            self.guarded_run(tmp, spearman=bad)
        self.assertFalse((tmp / "out").exists())

    def test_the_given_support_of_the_shared_fixtures_is_the_sentinel_not_the_truth(self):
        world, ctx, enc = common.built(0)
        self.assertEqual([ctx.support[s].value for s in sorted(ctx.support)], list(common.SENTINEL_VALUES))
        true = [world.source_reliabilities[s] for s in sorted(ctx.support)]
        self.assertNotEqual(true, list(common.SENTINEL_VALUES))


class TestOutputAndReportTests(unittest.TestCase):
    """R2-5: `test` prints only the output paths and the SHA-256 of VERDICTS.json; `report` prints the report lines afterwards."""

    VERDICT_WORDS = ("T-2", "HOLDS", "FAILS", "hold", "defined", "Wilson", "Expected verdict", "flat error profile", "twin")

    def test_the_test_output_is_paths_and_the_hash_only(self):
        out = common.make_run("a", 2)
        lines = run_v05.output_lines(out)
        digest = hashlib.sha256((out / "VERDICTS.json").read_bytes()).hexdigest()
        self.assertEqual(lines[:-1], [f"wrote {out / name}" for name in run_v05.OUTPUT_NAMES])
        self.assertEqual(lines[-1], f"{out / 'VERDICTS.json'}  sha256 {digest}")
        for line in lines:
            for word in self.VERDICT_WORDS:
                self.assertNotIn(word, line)

    def test_main_test_mode_prints_nothing_but_those_lines(self):
        out = common.make_run("a", 2)
        tmp = Path(tempfile.mkdtemp(prefix="v05s2_maintest_"))
        self.addCleanup(shutil.rmtree, tmp, True)

        def fake_run_test(core, salt, target, **kw):
            shutil.copytree(out, target)
            return {"verdicts": json.loads((out / "VERDICTS.json").read_text(encoding="utf-8")), "seconds": [1.0, 2.0], "n_worlds": 2}

        buf, err = io.StringIO(), io.StringIO()
        with mock.patch.object(run_v05, "ROOT", tmp), mock.patch.object(run_v05, "run_test", fake_run_test),                 mock.patch.object(run_v05.chain, "real_preconditions", lambda entry, root: ("dev", "salt")),                 mock.patch.object(run_v05.chain, "verify_freeze", lambda *a, **k: None),                 contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            code = run_v05.main(["test"])
        self.assertEqual(code, 0)
        self.assertEqual(buf.getvalue().splitlines(), run_v05.output_lines(tmp / run_v05.OUT_REL))
        for word in self.VERDICT_WORDS:
            self.assertNotIn(word, buf.getvalue())
            self.assertNotIn(word, err.getvalue())

    def test_the_test_branch_of_main_does_not_print_the_report(self):
        source = inspect.getsource(run_v05.main)
        self.assertNotIn("print_lines", source)
        self.assertIn("output_lines", source)

    def test_report_prints_the_report_lines_of_the_run_folder(self):
        out = common.make_run("a", 2)
        doc = json.loads((out / "VERDICTS.json").read_text(encoding="utf-8"))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = run_v05.main(["report", "--run-dir", str(out)])
        self.assertEqual(code, 0)
        lines = buf.getvalue().splitlines()
        self.assertEqual(lines, run_v05.report.print_lines(doc))
        self.assertEqual(lines[0], doc["report"]["verdict_sentence"])
        self.assertIn(doc["report"]["limitation"], lines)
        self.assertEqual(run_v05.report_lines(out), lines)

    def test_report_defaults_to_run_v05_and_refuses_a_missing_file(self):
        tmp = Path(tempfile.mkdtemp(prefix="v05s2_report_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        err = io.StringIO()
        with mock.patch.object(run_v05, "ROOT", tmp), contextlib.redirect_stderr(err):
            self.assertEqual(run_v05.main(["report"]), run_v05.EXIT_REFUSED)
        self.assertIn("VERDICTS.json", err.getvalue())
        with self.assertRaises(Refused):
            run_v05.report_lines(tmp / "nowhere")
        out = common.make_run("a", 2)
        (tmp / "run").mkdir()
        shutil.copytree(out, tmp / "run" / "v05")
        buf = io.StringIO()
        with mock.patch.object(run_v05, "ROOT", tmp), contextlib.redirect_stdout(buf):
            self.assertEqual(run_v05.main(["report"]), 0)  # the default folder is run/v05
        self.assertEqual(buf.getvalue().splitlines(), run_v05.report_lines(tmp / "run" / "v05"))

    def test_report_needs_no_chain_check_and_run_dir_is_for_report_only(self):
        self.assertNotIn("real_preconditions", inspect.getsource(run_v05.report_lines))
        for argv in (["dev", "--out", "x.json", "--run-dir", "y"], ["test", "--run-dir", "y"], ["reproduce", "--run-dir", "y"]):
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(run_v05.main(argv), run_v05.EXIT_USAGE, argv)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(run_v05.main(["report", "--n", "3"]), run_v05.EXIT_USAGE)


class M1Tests(unittest.TestCase):
    def test_arm_m1_builds_the_same_seeds_at_density_one(self):
        calls = []

        def build(ws, es, m):
            calls.append((ws, es, m))
            return common.synthetic_build(ws, es, m)

        m1 = pipeline.build_m1(930000, 940000, build, check_valid_v05)
        self.assertEqual(calls, [(930000, 940000, 1)])
        self.assertTrue(m1.valid)
        self.assertEqual(m1.reason, "")
        self.assertIsNotNone(m1.learned)
        res = pipeline.m1_result(m1, common.fake_truth_of(m1.world))
        self.assertEqual(sorted(res), ["given", "learned", "reason", "valid"])
        for name in ("learned", "given"):
            self.assertIn(res[name]["outcome"], (A.HOLDS, A.FAILS, A.UNDEFINED))
            self.assertEqual(res[name]["n_bands"], 3)
            self.assertEqual(sum(res[name]["band_sizes"]), res[name]["n"])

    def test_an_invalid_world_at_m1_is_undefined_with_its_reason(self):
        m1 = pipeline.build_m1(930000, 940000, common.synthetic_build, lambda w, c, e: (False, "h_too_small", 3))
        self.assertFalse(m1.valid)
        res = pipeline.m1_result(m1, None)
        self.assertEqual(res, {"valid": False, "reason": "h_too_small", "learned": {"outcome": A.UNDEFINED},
                               "given": {"outcome": A.UNDEFINED}})

    def test_a_generator_failure_at_m1_is_undefined(self):
        def build(ws, es, m):
            raise WorldGenerationError("no")

        m1 = pipeline.build_m1(930000, 940000, build, check_valid_v05)
        self.assertEqual((m1.valid, m1.reason), (False, "generator_failed"))

    def test_m1_has_no_fidelity_controls_and_is_not_in_the_verdict_table(self):
        out = common.make_run("a", 2)
        doc = json.loads((out / "VERDICTS.json").read_text(encoding="utf-8"))
        self.assertNotIn("m1", doc["verdict_table"])
        self.assertEqual(sorted(doc["m1"]), ["given", "invalid_reasons", "learned", "n_invalid", "n_valid"])
        self.assertEqual(doc["m1"]["n_valid"] + doc["m1"]["n_invalid"], 2)
        per = json.loads((out / "PER_WORLD.json").read_text(encoding="utf-8"))["worlds"]["930000"]
        self.assertEqual(sorted(per["controls"]), ["F1", "F2", "F4", "F5"])  # the controls of the m = 4 world only


if __name__ == "__main__":
    unittest.main()
