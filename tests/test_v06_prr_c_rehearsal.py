"""Part 3c-2 C (PREREG_v0.6 section 9, "the synthetic end-to-end rehearsal"): the driver `audit.v06.prr_rehearsal`.

Every production here uses a SMALL plan of this module (at most five attempts, at most two selected worlds) on development worlds; the plans A and B
of the rehearsal are read as data only and never produced. Nothing here is a result of Tesaron, and no AUC, statistic or decision is printed. The git
answer is injected (the working tree of the repository is not clean while the rehearsal is written).

The draws differ much in cost (attempt i uses development draw i; draws 2 and 3 are the expensive ones), so the small plans construct those. Two
processes started at the same time make the same production (MAIN); the others are made in this process.
"""

import ast
import contextlib
import dataclasses
import functools
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from audit.v06 import prr_rehearsal as R
from audit.v06.confirm import package as PKG
from audit.v06.confirm import seeds as SEEDS
from tesaron.atoms import Atom
from tesaron.enums import Channel
from tests.test_v06_prr_b_results import relaxed_schema, schema_errors

ROOT = Path(__file__).resolve().parents[1]
DRIVER = ROOT / "audit" / "v06" / "prr_rehearsal.py"
CRIT_DF1 = 6.313751514675043  # the one-sided 0.95 critical value for one degree of freedom
MAIN = R.Plan("smallplan", 2, 5, frozenset({2}), ((3, "H_lt_10"),), frozenset({1}), True, CRIT_DF1)  # eligible: attempts 0 and 4
PARTIAL = R.Plan("partialplan", 2, 5, frozenset({0, 2, 3}), ((1, "pcm_degenerate"),), frozenset(), False, CRIT_DF1)  # eligible: attempt 4
NOTHING = R.Plan("nothingplan", 2, 2, frozenset({0, 1}), (), frozenset(), True, CRIT_DF1)  # no world is made at all
CLEAN = ("0" * 40, "")
FORBIDDEN = ("audit.v06.confirm.seal", "audit.v06.confirm.runner", "audit.v06.sealed_labels", "audit.v06.sealed_eligibility", "audit.v06.plasmode",
             "tests")
MARKER_KEYS = {"statement", "plan", "code_commit", "driver_sha256", "started_utc"}
RECORD_KEYS = {"ended_utc", "seconds", "exit_status", "manifest_sha256", "attempts_by_status", "planned_statuses_occurred", "selected_worlds", "success"}
STATUS_LINE = r"attempts by status: generation_failed \d+, invalid \d+, ineligible \d+, eligible \d+, run_invalid \d+"

# the helper of a separate process: the same `produce` as the command's, with the git answer injected; it reports what it loaded and who read the truth
HELPER = r"""
import contextlib, functools, io, json, sys
from pathlib import Path
from audit.v06 import prr_rehearsal as R

args = json.loads(sys.argv[1])
bad = lambda: sorted(m for m in sys.modules if any(m == f or m.startswith(f + ".") for f in args["forbidden"]))
after_import = bad()
calls = []
if args["count"]:
    from tesaron.worlds import World
    real = World.truth

    def truth(self, atom):
        frame, names = sys._getframe(1), []
        while frame is not None:
            names.append(frame.f_code.co_name)
            frame = frame.f_back
        calls.append((self.seed, "check_valid_v05" in names))
        return real(self, atom)

    World.truth = truth
R.RUN.python_path_problem = functools.partial(R.RUN.python_path_problem, {}, [], None)  # the module path of the machine is not asked
p = args["plan"]
plan = R.Plan(p[0], p[1], p[2], frozenset(p[3]), tuple(map(tuple, p[4])), frozenset(p[5]), p[6], p[7])
captured = io.StringIO()
with contextlib.redirect_stdout(captured):
    out = R.produce(plan, Path(args["out"]), git_state=lambda repo: tuple(args["git"]))
Path(args["report"]).write_text(json.dumps({"exit": out.exit_status, "lines": out.lines, "messages": out.messages, "stdout": captured.getvalue(),
                                            "after_import": after_import, "after_production": bad(), "calls": sorted(set(calls)),
                                            "n_calls": len(calls)}), encoding="utf-8")
"""


def rmtree_force(path):
    def onexc(function, p, exc):
        os.chmod(p, stat.S_IWRITE)
        function(p)

    if Path(path).exists():
        shutil.rmtree(path, onexc=onexc)


def load_script(name: str):
    spec = importlib.util.spec_from_file_location(f"prr_c_{name}", ROOT / "audit" / "v06" / "f3" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plan_fields(plan) -> list:
    return [plan.name, plan.n_required, plan.max_attempts, sorted(plan.generation_failures), plan.rejections, sorted(plan.ineligible), plan.full,
            plan.crit]


@contextlib.contextmanager
def no_bytecode():
    """`run_test` requires bytecode writing to be disabled; this module's own process may have been started without -B."""
    with mock.patch.object(sys, "dont_write_bytecode", True):
        yield


def clean_module_path():
    """`run_test` also asks for a module path without PYTHONPATH, PYTHONHOME and a user site folder; the machine of the tests is not asked."""
    return mock.patch.object(R.RUN, "python_path_problem", functools.partial(R.RUN.python_path_problem, {}, [], None))


def produce(plan, out, git=CLEAN, **kw):
    with no_bytecode(), clean_module_path():
        return R.produce(plan, out, git_state=lambda repo: git, **kw)


def task(production, out, git=CLEAN):
    return R.task(production, out, git_state=lambda repo: git)


def read_json(path) -> dict:
    return json.loads(Path(path).read_bytes().decode("utf-8"))


def run_dir_of(production) -> Path:
    (found,) = (Path(production) / "run" / "v06").glob("run-*")
    return found


def files_of(folder) -> list:
    return sorted(p.relative_to(folder).as_posix() for p in Path(folder).rglob("*") if p.is_file())


def own_truth(seed: int, atom: str, all_classes: bool) -> bool:
    """The truth function of the specification, written here a second time."""
    if all_classes and atom.startswith("c"):
        return True
    return hashlib.sha256(("prr-rehearsal|%d|%s" % (seed, atom)).encode()).digest()[0] in range(0, 256, 2)


FX = SimpleNamespace()


def setUpModule():
    FX.tmp = Path(tempfile.mkdtemp(prefix="prr_c_"))
    FX.dirs = [FX.tmp / "main1", FX.tmp / "main2"]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    processes = []
    for k, out in enumerate(FX.dirs):  # started at the same time
        args = {"plan": plan_fields(MAIN), "out": str(out), "report": str(FX.tmp / f"report{k}.json"), "git": CLEAN, "count": k == 0,
                "forbidden": FORBIDDEN}
        processes.append(subprocess.Popen([sys.executable, "-B", "-c", HELPER, json.dumps(args)], cwd=ROOT, env=env, stderr=subprocess.PIPE))
    FX.partial = FX.tmp / "partial"
    FX.partial_out = produce(PARTIAL, FX.partial)
    FX.nothing = FX.tmp / "nothing"  # a production that is no success: no world at all
    FX.nothing_out = produce(NOTHING, FX.nothing)
    for p in processes:
        _, err = p.communicate(timeout=900)
        if p.returncode != 0:
            raise RuntimeError(err.decode("utf-8", errors="replace")[-2000:])
    FX.reports = [read_json(FX.tmp / f"report{k}.json") for k in range(2)]
    FX.main = FX.dirs[0]


def tearDownModule():
    rmtree_force(FX.tmp)


class ImportRuleTests(unittest.TestCase):
    def test_the_syntax_tree_imports_nothing_forbidden_and_never_grants(self):
        tree = ast.parse(DRIVER.read_text(encoding="utf-8"))
        names = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                self.assertEqual(node.level, 0)
                names += [node.module] + [f"{node.module}.{a.name}" for a in node.names]
            elif isinstance(node, (ast.Name, ast.Attribute)):
                self.assertNotEqual(getattr(node, "id", getattr(node, "attr", "")), "grant")
        for name in names:
            self.assertFalse(any(name == f or name.startswith(f + ".") for f in FORBIDDEN), name)

    def test_a_fresh_process_loads_no_forbidden_module_after_the_import_and_after_a_production(self):
        for report in FX.reports:
            self.assertEqual(report["after_import"], [])
            self.assertEqual(report["after_production"], [])

    def test_no_module_under_audit_or_tesaron_imports_the_driver(self):
        for base in ("audit", "tesaron"):
            for path in sorted((ROOT / base).rglob("*.py")):
                for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                    if isinstance(node, ast.Import):
                        mods = [a.name for a in node.names]
                    elif isinstance(node, ast.ImportFrom):
                        mods = [node.module or ""] + [f"{node.module or ''}.{a.name}" for a in node.names]
                    else:
                        continue
                    self.assertFalse([m for m in mods if m.split(".")[-1] == "prr_rehearsal"], path.name)


class ProductionTests(unittest.TestCase):
    def test_the_small_production_succeeds_with_the_planned_statuses(self):
        report = FX.reports[0]
        self.assertEqual((report["exit"], report["messages"]), (0, []))
        worlds = read_json(run_dir_of(FX.main) / "WORLDS.json")
        self.assertEqual([w["status"] for w in worlds], ["eligible", "ineligible", "generation_failed", "invalid", "eligible"])
        self.assertEqual([w["world_seed"] for w in worlds], [700000 + i for i in range(5)])
        record = read_json(FX.main / R.RECORD_NAME)
        self.assertEqual(record["attempts_by_status"], {"generation_failed": 1, "invalid": 1, "ineligible": 1, "eligible": 2, "run_invalid": 0})
        self.assertEqual((record["exit_status"], record["success"], record["planned_statuses_occurred"], record["selected_worlds"]), (0, True, True, 2))
        self.assertIsNone(worlds[2]["world_sha256"])  # no world was made for the constructed generation failure
        self.assertEqual(record["manifest_sha256"], PKG.verify_package(run_dir_of(FX.main))[1])

    def test_the_identity_fields_and_the_seeds_are_those_of_the_rehearsal(self):
        manifest = read_json(run_dir_of(FX.main) / "RUN_MANIFEST.json")
        ids = R.identity("smallplan")
        self.assertEqual((manifest["core_sha256"], manifest["salt_digest"], manifest["code_commit"], manifest["salt_commit"]),
                         (ids.core, ids.salt_digest, ids.freeze_commit, ids.salt_commit))
        table = R.seed_table()
        self.assertEqual(manifest["seed_table"], [{"index": r.index, "k": r.k, "role": r.role, "seed": r.seed} for r in table.records])
        self.assertEqual(manifest["configuration"]["n_required"], 2)

    def test_the_inputs_pass_the_checker_and_the_results_validate(self):
        run_dir = run_dir_of(FX.main)
        report = load_script("check_inputs").check_folder(run_dir / "F3_INPUTS", n_required=2, max_attempts=5, replicates=10000, t_crit=float.hex(CRIT_DF1))
        self.assertEqual([c for c in report["checks"] if not c["passed"]], [])
        self.assertEqual([f for f in report["fields"] if not f["passed"]], [])
        document = read_json(run_dir / "RESULTS.json")
        self.assertEqual(schema_errors(document, relaxed_schema(2, 5, float.hex(CRIT_DF1))), [])
        self.assertEqual(document["selection"]["selected"], [0, 4])

    def test_the_truth_map_of_an_attempt_file_is_the_function_of_the_specification(self):
        inputs = run_dir_of(FX.main) / "F3_INPUTS"
        for k, all_classes in ((0, False), (1, True), (4, False)):
            doc = read_json(inputs / f"attempt_{k:02d}.json")
            self.assertEqual(doc["truth"], {atom: own_truth(700000 + k, atom, all_classes) for atom in doc["vocabulary"]}, k)
            self.assertTrue(any(a.startswith("c") for a in doc["truth"]))
        self.assertTrue(all(v for a, v in read_json(inputs / "attempt_01.json")["truth"].items() if a.startswith("c")))
        self.assertFalse(all(v for a, v in read_json(inputs / "attempt_00.json")["truth"].items() if a.startswith("c")))

    def test_the_world_truth_is_read_by_the_validity_check_only(self):
        report = FX.reports[0]
        self.assertGreater(report["n_calls"], 0)
        self.assertEqual(report["calls"], [[700000 + i, True] for i in (0, 1, 4)])  # the constructed attempts (2, 3) never reach the check


class TwoProductionsTests(unittest.TestCase):
    def test_two_processes_give_identical_packages(self):
        self.assertEqual([r["exit"] for r in FX.reports], [0, 0])
        out = R.verify(*FX.dirs)
        self.assertEqual((out.exit_status, out.messages, out.lines[-1]), (0, [], "identical"))
        self.assertEqual(out.lines[0], f"files: {len(files_of(run_dir_of(FX.main)))}")
        self.assertEqual(out.lines[1], f"manifest sha256: {PKG.verify_package(run_dir_of(FX.main))[1]}")

    def test_one_changed_byte_is_named(self):
        copy = FX.tmp / "main_changed"
        shutil.copytree(FX.dirs[1], copy)
        self.addCleanup(rmtree_force, copy)
        target = run_dir_of(copy) / "F3_INPUTS" / "attempt_00.json"
        os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
        data = bytearray(target.read_bytes())
        data[-2] ^= 1
        target.write_bytes(bytes(data))
        out = R.verify(FX.main, copy)
        self.assertEqual(out.exit_status, 1)
        self.assertIn("first difference: F3_INPUTS/attempt_00.json", out.lines)
        self.assertNotIn("identical", out.lines)

    def test_a_missing_file_another_plan_and_an_unsuccessful_record_fail(self):
        copy = FX.tmp / "main_short"
        shutil.copytree(FX.dirs[1], copy)
        self.addCleanup(rmtree_force, copy)
        target = run_dir_of(copy) / "WORLDS.json"
        os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
        target.unlink()
        out = R.verify(FX.main, copy)
        self.assertEqual(out.exit_status, 1)
        self.assertIn("first difference: WORLDS.json", out.lines)
        self.assertEqual(R.verify(FX.main, FX.partial).exit_status, 1)
        failed = self.copy_of(FX.nothing, "nothing_copy")
        self.assertEqual(R.verify(FX.nothing, failed).exit_status, 1)  # identical bytes, but no success
        self.assertEqual(R.verify(FX.main, FX.tmp / "not_there").exit_status, 1)

    def copy_of(self, production, name: str) -> Path:
        copy = FX.tmp / name
        shutil.copytree(production, copy)
        self.addCleanup(rmtree_force, copy)
        return copy

    def test_the_same_folder_twice_is_refused_however_it_is_written(self):
        spellings = [FX.main, f"{FX.main}{os.sep}.", f"{FX.dirs[1]}{os.sep}..{os.sep}{FX.main.name}", str(FX.main).replace("\\", "/") + "/"]
        if sys.platform == "win32":
            spellings.append(str(FX.main).swapcase())
        for second in spellings:
            out = R.verify(FX.main, second)
            self.assertEqual((out.exit_status, out.lines, len(out.messages)), (2, [], 1), second)
            self.assertIn("the same folder", out.messages[0])

    def test_another_commit_another_driver_and_another_record_hash_fail(self):
        for name, file, key, value, words in (
                ("other_commit", R.MARKER_NAME, "code_commit", "1" * 40, "not of the same code commit"),
                ("other_driver", R.MARKER_NAME, "driver_sha256", "1" * 64, "not of the same driver file"),
                ("other_hash", R.RECORD_NAME, "manifest_sha256", "1" * 64, "not the one of the production record")):
            with self.subTest(name):
                copy = self.copy_of(FX.dirs[1], name)
                (copy / file).write_bytes(PKG.canonical_bytes({**read_json(copy / file), key: value}))
                out = R.verify(FX.main, copy)
                self.assertEqual((out.exit_status, len(out.messages)), (1, 1), out.messages)
                self.assertIn(words, out.messages[0])
                self.assertNotIn("identical", out.lines)


class TruthTests(unittest.TestCase):
    def test_a_label_reader_that_reads_the_truth_after_the_check_stops_the_production(self):
        plan = R.Plan("leakplan", 2, 5, frozenset({0, 1, 2, 3}), (), frozenset(), False, CRIT_DF1)
        out_dir = FX.tmp / "leak"

        def leaking_access(p):
            def labels(world):
                world.truth(sorted(world.vocabulary)[0])
                raise AssertionError("the truth was readable")

            return dataclasses.replace(real(p), labels=labels)

        real = R.synthetic_access
        with mock.patch.object(R, "synthetic_access", leaking_access):
            out = produce(plan, out_dir)
        self.assertEqual(out.exit_status, 1)
        status = read_json(run_dir_of(out_dir) / "RUN_STATUS.json")
        self.assertEqual((status["package"], status["failure"]["code"]), ("failure", "CRASH_TruthRemoved"))
        self.assertFalse((run_dir_of(out_dir) / "RESULTS.json").exists())
        self.assertFalse((run_dir_of(out_dir) / "F3_INPUTS").exists())
        self.assertIs(read_json(out_dir / R.RECORD_NAME)["success"], False)

    def test_each_removed_field_raises_on_use(self):
        world = R.driver_hooks(PARTIAL).generate(700004)
        atom = sorted(world.vocabulary)[0]
        R.remove_truth(world)
        self.assertEqual(R.TRUTH_FIELDS, ("true_atoms", "base_facts", "source_reliabilities"))
        uses = (len, iter, bool, list, sorted, repr, str, lambda x: atom in x, lambda x: x["s0"], lambda x: x.items(), lambda x: x == 1,
                lambda x: x & frozenset(), lambda x: hash(x))
        for name in R.TRUTH_FIELDS:
            value = getattr(world, name)
            for k, use in enumerate(uses):
                with self.subTest(field=name, use=k), self.assertRaises(R.TruthRemoved):
                    use(value)
        with self.assertRaises(R.TruthRemoved):
            world.truth(atom)
        self.assertEqual(world.seed, 700004)


class LabelTests(unittest.TestCase):
    def test_the_two_claims_of_an_atom_always_disagree(self):
        atoms = [Atom(f"c{i}", (f"e{j:02d}",)) for i in range(3) for j in range(20)] + [Atom("r1", ("e00", f"e{j:02d}")) for j in range(20)]
        for atom in atoms:
            for all_classes in (False, True):
                pos = R.synthetic_label(700003, (Channel.POS, atom), all_classes)
                self.assertNotEqual(pos, R.synthetic_label(700003, (Channel.NEG, atom), all_classes))
                self.assertEqual(pos, own_truth(700003, str(atom), all_classes))

    def test_a_hand_computed_example(self):
        # SHA-256("prr-rehearsal|700000|c0(e00)") starts with 0xce (even); "...|r1(e00,e01)" with 0x8d (odd); "...|c1(e00)" with 0x1f (odd);
        # "...|source|s0" with 175
        self.assertTrue(R.synthetic_truth(700000, Atom("c0", ("e00",))))
        self.assertFalse(R.synthetic_truth(700000, Atom("r1", ("e00", "e01"))))
        self.assertFalse(R.synthetic_truth(700000, Atom("c1", ("e00",))))
        self.assertEqual(R.synthetic_reliability(700000, "s0"), 0.55 + 0.40 * 175 / 255)

    def test_all_class_atoms_are_true_in_an_ineligible_attempt_and_the_others_keep_the_function(self):
        self.assertTrue(R.synthetic_truth(700000, Atom("c1", ("e00",)), True))
        self.assertFalse(R.synthetic_truth(700000, Atom("r1", ("e00", "e01")), True))

    def test_the_access_reads_the_seed_of_the_world_only(self):
        access = R.synthetic_access(MAIN)

        class SeedOnly:
            __slots__ = ("seed",)

            def __init__(self, seed):
                self.seed = seed

        claim = (Channel.POS, Atom("c1", ("e00",)))  # false by the ordinary function in the world 700000
        for seed in (700000, 700001, 700004):
            got = access.labels(SeedOnly(seed)).claim_labels([claim])
            self.assertEqual(got, {claim: own_truth(seed, "c1(e00)", seed == 700001)})
        support = access.true_support(SimpleNamespace(seed=700000, params=SimpleNamespace(n_sources=3)))  # any other attribute would raise
        self.assertEqual(support, {f"s{k}": 0.55 + 0.40 * hashlib.sha256(f"prr-rehearsal|700000|source|s{k}".encode()).digest()[0] / 255
                                   for k in range(3)})


class PlanTests(unittest.TestCase):
    def statuses(self, name):
        return [R.PLANS[name].planned(i) for i in range(64)]

    def test_plan_a(self):
        expected = [None] * 64
        expected[2], expected[5], expected[9] = ("generation_failed", ""), ("invalid", "H_lt_10"), ("ineligible", "")
        self.assertEqual(self.statuses("A"), expected)
        plan = R.PLANS["A"]
        self.assertEqual((plan.name, plan.n_required, plan.max_attempts, plan.full, plan.crit), ("A", 30, 64, True, None))
        self.assertEqual(plan.constructed(), [2, 5, 9])

    def test_plan_b(self):
        g, h, p, x = ("generation_failed", ""), ("invalid", "H_lt_10"), ("invalid", "pcm_degenerate"), ("ineligible", "")
        expected = [None, h, g, p] * 16
        expected[8] = expected[24] = x
        self.assertEqual(self.statuses("B"), expected)
        plan = R.PLANS["B"]
        self.assertEqual((plan.name, plan.n_required, plan.max_attempts, plan.full, plan.crit), ("B", 30, 64, False, None))
        self.assertEqual(sorted(R.PLANS), ["A", "B"])

    def test_the_seeds(self):
        t = R.seed_table()
        self.assertIsInstance(t, SEEDS.SeedTable)
        self.assertEqual((t.world(0), t.encoding(0), t.split(0), t.world(63), t.encoding(63), t.split(63)),
                         (700000, 710000, 720000, 700063, 710063, 720063))
        self.assertEqual((t.bootstrap, t.seed("perm", 0), t.seed("perm", 1279)), (739999, 730000, 731279))
        values = [r.seed for r in t.records]
        self.assertEqual((len(values), len(set(values))), (1473, 1473))
        self.assertTrue(all(700000 <= v <= 759999 for v in values))
        self.assertTrue(all(r.k == 0 for r in t.records))

    def test_the_identity_fields(self):
        a, b = R.identity("A"), R.identity("B")
        self.assertEqual((a.core, a.freeze_commit, a.salt_commit), (b.core, b.freeze_commit, b.salt_commit))
        self.assertNotEqual(a.salt_digest, b.salt_digest)
        self.assertEqual([len(v) for v in (a.core, a.salt_digest, a.freeze_commit, a.salt_commit)], [64, 64, 40, 40])
        self.assertEqual(a.core, hashlib.sha256(b"prr-rehearsal|identity|core").hexdigest())


class RefusalTests(unittest.TestCase):
    def refused(self, path, words: str, git=CLEAN):
        existed = os.path.lexists(path)
        if not existed:
            self.addCleanup(rmtree_force, path)  # if a refusal ever fails, nothing stays in the repository
        out = produce(NOTHING, path, git=git)
        self.assertEqual((out.exit_status, out.lines, len(out.messages)), (2, [], 1), path)
        self.assertNotIn("\n", out.messages[0])
        self.assertIn(words, out.messages[0], path)
        self.assertEqual(os.path.lexists(path), existed, path)

    def test_an_existing_folder_or_file(self):
        existing = FX.tmp / "existing"
        existing.mkdir(exist_ok=True)
        (existing / "f").write_bytes(b"x")
        self.refused(existing, "exists already")
        self.refused(existing / "f", "exists already")
        self.assertEqual(files_of(existing), ["f"])

    def test_a_folder_inside_the_repository_however_it_is_written(self):
        name = "zz_prr_c_refusal_probe"
        paths = [ROOT / name, f"{ROOT / 'audit'}{os.sep}..{os.sep}{name}", str(ROOT).replace("\\", "/") + "/audit/" + name,
                 f"{ROOT}{os.sep}tests{os.sep}{name}"]
        if sys.platform == "win32":
            paths += [str(ROOT).swapcase() + "\\" + name, str(ROOT).replace("/", "\\").upper() + "\\AUDIT\\" + name]
        for path in paths:
            with self.subTest(path=str(path)):
                self.refused(path, "inside the repository")
        self.refused(ROOT, "inside the repository")

    def test_a_folder_that_contains_the_repository(self):
        self.refused(ROOT.parent, "contains the repository")
        self.refused(str(ROOT / "audit" / ".." / ".."), "contains the repository")

    def test_a_changed_or_untracked_file_and_an_unreadable_git(self):
        for k, status in enumerate((" M audit/x.py\n", "?? new.txt\n M y\n")):
            self.refused(FX.tmp / f"dirty{k}", "changed or untracked", git=("0" * 40, status))

        def broken(repo):
            raise OSError("no git")

        with no_bytecode():
            out = R.produce(NOTHING, FX.tmp / "nogit", git_state=broken)
        self.assertEqual(out.exit_status, 2)
        self.assertFalse((FX.tmp / "nogit").exists())

    def test_the_default_git_answer_is_used_and_is_read_only(self):
        with mock.patch.object(R, "read_git_state", lambda repo: ("0" * 40, " M x\n")), no_bytecode():
            out = R.produce(NOTHING, FX.tmp / "default_git")
        self.assertEqual(out.exit_status, 2)
        self.assertFalse((FX.tmp / "default_git").exists())
        calls = []

        def fake(args, **kw):
            calls.append((args, kw["env"].get("GIT_OPTIONAL_LOCKS")))
            return SimpleNamespace(stdout=b"")

        before = dict(os.environ)
        with mock.patch.object(R.subprocess, "run", fake):
            R.read_git_state(ROOT)
        self.assertEqual(calls, [(["git", "rev-parse", "HEAD"], "0"), (["git", "status", "--porcelain", "--untracked-files=all"], "0")])
        self.assertEqual(dict(os.environ), before)

    def test_the_marker_is_written_before_the_production(self):
        out_dir = FX.tmp / "marker_first"

        def stop(repo, **kw):
            self.assertEqual(files_of(out_dir), [R.MARKER_NAME])
            raise KeyboardInterrupt

        with mock.patch.object(R.RUN, "run_test", stop), self.assertRaises(KeyboardInterrupt):
            produce(NOTHING, out_dir)
        marker = read_json(out_dir / R.MARKER_NAME)
        self.assertEqual((marker["plan"], marker["code_commit"], marker["driver_sha256"]),
                         ("nothingplan", "0" * 40, hashlib.sha256(DRIVER.read_bytes()).hexdigest()))


class JudgeTests(unittest.TestCase):
    def statuses(self, plan, eligible: int) -> dict:
        out, n = {}, 0
        for i in range(plan.max_attempts):
            want = plan.planned(i)
            out[i] = want if want is not None else ("eligible" if n < eligible else "ineligible", "")
            n += want is None
        return out

    def test_the_rules_of_success(self):
        a, b = R.PLANS["A"], R.PLANS["B"]
        self.assertEqual(R.judge(a, 0, self.statuses(a, 30)), (True, []))
        self.assertEqual(R.judge(b, 0, self.statuses(b, 14)), (True, []))
        for count in (29, 31):
            self.assertEqual(R.judge(a, 0, self.statuses(a, count))[1], [f"{count} worlds selected, the plan needs exactly 30"])
        many = {**self.statuses(b, 14), **{100 + k: ("eligible", "") for k in range(16)}}
        self.assertEqual(R.judge(b, 0, many)[1], ["30 worlds selected, the plan needs fewer than 30"])
        self.assertEqual(R.judge(a, 8, self.statuses(a, 30))[1], ["the production ended with exit status 8"])
        for index, got, words in ((5, ("invalid", "h_too_small"), "attempt 5: planned invalid H_lt_10, got invalid h_too_small"),
                                  (2, ("invalid", "H_lt_10"), "attempt 2: planned generation_failed, got invalid H_lt_10"),
                                  (9, ("eligible", ""), "attempt 9: planned ineligible, got eligible")):
            planned_ok, problems = R.judge(a, 0, {**self.statuses(a, 30), index: got})
            self.assertFalse(planned_ok)
            self.assertIn(words, problems)

    def not_a_success(self, plan, out_dir, words):
        out = produce(plan, out_dir)
        self.assertEqual(out.exit_status, 1)
        self.assertEqual(len(out.messages), 1)
        for word in words:
            self.assertIn(word, out.messages[0])
        record = read_json(out_dir / R.RECORD_NAME)
        self.assertEqual((record["exit_status"], record["success"]), (0, False))  # the production ran; it is no success
        self.assertTrue((out_dir / R.MARKER_NAME).is_file())
        self.assertIsNotNone(PKG.verify_package(run_dir_of(out_dir)))  # nothing is deleted
        return record

    def test_a_constructed_attempt_that_was_not_made_and_too_few_worlds(self):
        plan = dataclasses.replace(NOTHING, rejections=((3, "H_lt_10"),))
        record = self.not_a_success(plan, FX.tmp / "not_made", ("attempt 3: planned invalid H_lt_10, not made", "0 worlds selected"))
        self.assertEqual((record["planned_statuses_occurred"], record["selected_worlds"]), (False, 0))

    def test_a_constructed_status_that_did_not_occur(self):
        plan = R.Plan("noocc", 2, 5, frozenset({0, 1, 2, 3}), (), frozenset({4}), False, CRIT_DF1)
        real = R.synthetic_truth
        with mock.patch.object(R, "synthetic_truth", lambda seed, atom, all_classes=False: real(seed, atom)):
            record = self.not_a_success(plan, FX.tmp / "no_occurrence", ("attempt 4: planned ineligible, got eligible",))
        self.assertIs(record["planned_statuses_occurred"], False)


class TaskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = FX.tmp / "task"
        cls.outcome = task(FX.main, cls.out)
        cls.listing = FX.tmp / "task.sha256.json"

    def test_the_folder_holds_exactly_the_named_files_read_only(self):
        self.assertEqual(self.outcome.exit_status, 0)
        package = run_dir_of(FX.main) / "F3_INPUTS"
        sources = {"INSTRUCTIONS_F3.md": ROOT / "audit/v06/f3/INSTRUCTIONS_F3.md", "OUTPUT_SCHEMA.json": ROOT / "audit/v06/f3/OUTPUT_SCHEMA.json",
                   "PREREG_v0.6.md": ROOT / "prereg/PREREG_v0.6.md", **{f"inputs/{p.name}": p for p in package.iterdir()}}
        self.assertEqual(files_of(self.out), sorted(sources))
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["INSTRUCTIONS_F3.md", "OUTPUT_SCHEMA.json", "PREREG_v0.6.md", "inputs"])
        listing = read_json(self.listing)
        self.assertEqual(sorted(listing), ["code_commit", "files"])
        self.assertEqual(listing["code_commit"], read_json(FX.main / R.MARKER_NAME)["code_commit"])
        hashes = listing["files"]
        self.assertEqual(sorted(hashes), sorted(sources))
        for rel, source in sources.items():
            data = (self.out / rel).read_bytes()
            self.assertEqual(data, source.read_bytes(), rel)
            self.assertEqual(hashes[rel], hashlib.sha256(data).hexdigest(), rel)
            self.assertFalse(os.stat(self.out / rel).st_mode & stat.S_IWRITE, rel)
        self.assertEqual(self.outcome.lines, [f"{hashes[rel]}  {rel}" for rel in sorted(hashes)])

    def test_the_inputs_name_neither_the_driver_nor_the_plan(self):
        for path in sorted((self.out / "inputs").iterdir()):
            text = path.read_bytes().decode("utf-8").lower()
            for word in ("rehearsal", "synthetic", "driver", MAIN.name):
                self.assertNotIn(word, text, path.name)

    def test_the_refusals(self):
        probe = "zz_prr_c_task_probe"
        self.addCleanup(rmtree_force, ROOT / probe)
        self.addCleanup(rmtree_force, ROOT / f"{probe}.sha256.json")
        for production, out, words in ((FX.main, self.out, "exists already"), (FX.main, ROOT / probe, "inside the repository"),
                                       (FX.nothing, FX.tmp / "task_of_failure", "not a success"),
                                       (FX.tmp / "not_there", FX.tmp / "task_of_nothing", "")):
            outcome = task(production, out)
            self.assertEqual((outcome.exit_status, outcome.lines), (2, []), out)
            self.assertIn(words, outcome.messages[0])
        self.assertFalse((ROOT / probe).exists())
        self.assertFalse((FX.tmp / "task_of_failure").exists())
        self.assertFalse((FX.tmp / "task_of_failure.sha256.json").exists())
        taken = FX.tmp / "taken.sha256.json"
        taken.write_bytes(b"x")
        self.assertEqual(task(FX.main, FX.tmp / "taken").exit_status, 2)
        self.assertFalse((FX.tmp / "taken").exists())
        self.assertEqual(taken.read_bytes(), b"x")

    def test_a_changed_tree_and_another_head_are_refused(self):
        for name, git, words in (("task_dirty", (CLEAN[0], " M audit/x.py\n"), "changed or untracked"),
                                 ("task_untracked", (CLEAN[0], "?? new.txt\n"), "changed or untracked"),
                                 ("task_other_head", ("1" * 40, ""), "not the code commit")):
            outcome = task(FX.main, FX.tmp / name, git=git)
            self.assertEqual((outcome.exit_status, outcome.lines, len(outcome.messages)), (2, [], 1), name)
            self.assertIn(words, outcome.messages[0])
            self.assertFalse((FX.tmp / name).exists())
            self.assertFalse((FX.tmp / f"{name}.sha256.json").exists())

        def broken(repo):
            raise OSError("no git")

        self.assertEqual(R.task(FX.main, FX.tmp / "task_nogit", git_state=broken).exit_status, 2)
        with mock.patch.object(R, "read_git_state", lambda repo: (CLEAN[0], " M x\n")):  # the default answer, as the command uses it
            self.assertEqual(R.task(FX.main, FX.tmp / "task_default").exit_status, 2)
        self.assertFalse((FX.tmp / "task_nogit").exists())
        self.assertFalse((FX.tmp / "task_default").exists())


class TamperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.compare = load_script("compare")
        cls.schema = read_json(ROOT / "audit/v06/f3/OUTPUT_SCHEMA.json")

    def check(self, production, plan_name, out_name):
        original_path = run_dir_of(production) / "RESULTS.json"
        before = original_path.read_bytes()
        out = FX.tmp / out_name
        outcome = R.tamper(production, out, paths=R.TAMPER_PATHS[plan_name])
        self.assertEqual(outcome.exit_status, 0, outcome.messages)
        self.assertEqual(files_of(out), ["RESULTS.json", "TAMPERED.json"])
        original, changed = read_json(original_path), read_json(out / "RESULTS.json")
        changes = read_json(out / "TAMPERED.json")["changes"]
        self.assertEqual([c["class"] for c in changes], ["H1", "descriptive"])
        outcome_of_run = original["outcome"]
        classes = [("H1" if "V" in self.compare.schema_blocks(self.schema, path, outcome_of_run) else "descriptive") for path, _ in R.TAMPER_PATHS[plan_name]]
        self.assertEqual(classes, ["H1", "descriptive"])
        found = self.compare.classify(self.schema, self.compare.compare_docs(changed, original), outcome_of_run)
        self.assertEqual(sorted((d["path"], d["class"]) for d in found), sorted((c["path"], c["class"]) for c in changes))
        self.assertEqual(len(found), 2)
        self.assertEqual(schema_errors(changed, relaxed_schema(2, 5, float.hex(CRIT_DF1))), [])
        self.assertEqual(original_path.read_bytes(), before)
        self.assertEqual((out / "RESULTS.json").read_bytes(), PKG.canonical_bytes(changed))
        self.compare_the_copy(production, out, changed, changes, {"A": "h1_mean", "B": "attempt_numbers"}[plan_name])
        return changes

    def compare_the_copy(self, production, out, changed, changes, identity):
        """PREREG section 9, part C, condition 5: the script is given the copy's own SHA-256 and the input check report, lists exactly the two changed paths
        with the declared classes,
        and ends pending (exit status 5) because the changed value contradicts the rest of the copy."""
        original = (run_dir_of(production) / "RESULTS.json").read_bytes()
        data = (out / "RESULTS.json").read_bytes()
        checker = load_script("check_inputs")
        report = checker.check_folder(run_dir_of(production) / "F3_INPUTS", n_required=2, max_attempts=5, replicates=10000, t_crit=float.hex(CRIT_DF1))
        report = self.compare.run_comparison(relaxed_schema(2, 5, float.hex(CRIT_DF1)), data, [(original, None)], checker_bytes=checker.report_bytes(report),
                                             run_sha256=PKG.sha256_hex(data))
        self.assertEqual(sorted((d["path"], d["class"]) for d in report["computation"]["disagreements"]), sorted((c["path"], c["class"]) for c in changes))
        self.assertEqual((report["status"], report["withdrawn_blocks"]), ("pending", []))  # no resolution agent is given: exit status 5
        self.assertEqual((report["pending"], [f["name"] for f in report["run_consistency"]["failed"]]), (["resolution_agent", "run_consistency"], [identity]))
        with self.assertRaises(self.compare.RunRefused):  # the copy is not the file the run manifest names
            self.compare.run_comparison(relaxed_schema(2, 5, float.hex(CRIT_DF1)), data, [(original, None)], run_sha256=PKG.sha256_hex(original))
        self.assertNotEqual(changed, json.loads(original))

    def test_a_changed_fraction_stays_in_lowest_terms(self):
        cases = {"5/8": "3/4", "1/2": "1/1", "0/1": "1/1", "1/1": "0/1", "3/2": "1/1", "32894887771/56386579200": "8223721943/14096644800"}
        self.assertEqual({value: R._smallest_change(value) for value in cases}, cases)
        self.assertEqual(R._smallest_change(64), 65)
        form = self.compare._fraction_form
        for q in range(1, 40):
            for p in range(0, q + 1):
                value = f"{Fraction(p, q).numerator}/{Fraction(p, q).denominator}"
                changed = R._smallest_change(value)
                self.assertTrue(form(changed) and Fraction(changed) != Fraction(value) and 0 <= Fraction(changed) <= 1, (value, changed))

    def test_the_paths_of_both_plans(self):
        self.assertEqual([c["path"] for c in self.check(FX.main, "A", "tamper_a")], ["$.worlds[0].M_L", "$.worlds[0].M_E"])
        self.assertEqual(FX.partial_out.exit_status, 0, FX.partial_out.messages)
        self.assertEqual(read_json(run_dir_of(FX.partial) / "RESULTS.json")["outcome"], "not_enough_eligible_worlds")
        self.assertEqual([c["path"] for c in self.check(FX.partial, "B", "tamper_b")],
                         ["$.selection.n_attempts", "$.partial.ineligible_components.OC"])

    def test_the_refusals(self):
        probe = ROOT / "zz_prr_c_tamper_probe"
        self.addCleanup(rmtree_force, probe)
        existing = FX.tmp / "tamper_existing"
        existing.mkdir(exist_ok=True)
        for production, out in ((FX.main, existing), (FX.main, probe), (FX.nothing, FX.tmp / "tamper_of_failure")):
            self.assertEqual(R.tamper(production, out, paths=R.TAMPER_PATHS["A"]).exit_status, 2)
        self.assertEqual(files_of(existing), [])
        self.assertFalse(probe.exists())
        self.assertFalse((FX.tmp / "tamper_of_failure").exists())


class OutputFormTests(unittest.TestCase):
    def test_the_two_records_hold_the_fixed_keys_only(self):
        for folder in (FX.main, FX.partial, FX.nothing):
            marker, record = read_json(folder / R.MARKER_NAME), read_json(folder / R.RECORD_NAME)
            self.assertEqual(set(marker), MARKER_KEYS)
            self.assertEqual(set(record), RECORD_KEYS)
            self.assertEqual(set(record["attempts_by_status"]), {"generation_failed", "invalid", "ineligible", "eligible", "run_invalid"})
            self.assertEqual(marker["statement"], "Everything in this folder is synthetic and no result of Tesaron.")
            self.assertRegex(marker["code_commit"], "^[0-9a-f]{40}$")
            self.assertRegex(marker["driver_sha256"], "^[0-9a-f]{64}$")
            self.assertRegex(record["manifest_sha256"], "^[0-9a-f]{64}$")
            self.assertTrue(all(type(record[k]) in (int, float, bool) for k in ("seconds", "exit_status", "selected_worlds", "success")))

    def test_the_printed_lines_of_produce_have_the_fixed_form(self):
        report = FX.reports[0]
        self.assertEqual(report["stdout"], "")  # nothing of the analysis is printed while producing
        *paths, last = report["lines"]
        self.assertRegex(last, "^" + STATUS_LINE + "$")
        run_dir = run_dir_of(FX.main)
        for line in paths[:-1]:
            self.assertTrue(line.startswith(str(run_dir) + os.sep) and Path(line).is_file(), line)
        self.assertEqual(paths[-1], f"{run_dir / 'RUN_MANIFEST.json'}  sha256 {PKG.verify_package(run_dir)[1]}")
        self.assertEqual(len(paths), len(files_of(run_dir)))
        self.assertRegex(FX.nothing_out.messages[0], r"^not a success: 0 worlds selected, the plan needs exactly 2$")

    def test_the_command_prints_only_the_lines_of_verify_and_task(self):
        for argv, forms in ((["verify", str(FX.dirs[0]), str(FX.dirs[1])], (r"files: \d+", r"manifest sha256: [0-9a-f]{64}", r"identical")),
                            (["task", "--production", str(FX.main), "--out", str(FX.tmp / "task_cli")], (r"[0-9a-f]{64}  [A-Za-z0-9_./]+",))):
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr), mock.patch.object(R, "read_git_state", lambda repo: CLEAN):
                status = R.main(argv)
            self.assertEqual((status, stderr.getvalue()), (0, ""))
            lines = stdout.getvalue().splitlines()
            self.assertGreaterEqual(len(lines), len(forms))
            for line in lines:
                self.assertTrue(any(re.fullmatch(form, line) for form in forms), line)

    def test_the_command_hands_the_named_plan_to_the_functions(self):
        seen = []
        with mock.patch.object(R, "produce", lambda plan, out: seen.append((plan, out)) or R.RUN.Outcome(2, [], [])):
            self.assertEqual(R.main(["produce", "--plan", "B", "--out", "somewhere"]), 2)
        self.assertEqual(seen, [(R.PLANS["B"], Path("somewhere"))])
        with mock.patch.object(R, "tamper", lambda production, out: seen.append((production, out)) or R.RUN.Outcome(0, [], [])):
            self.assertEqual(R.main(["tamper", "--production", "p", "--out", "f"]), 0)
        self.assertEqual(seen[-1], (Path("p"), Path("f")))


if __name__ == "__main__":
    unittest.main()
