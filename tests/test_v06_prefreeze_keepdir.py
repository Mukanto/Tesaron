"""PREREG_v0.6 section 9, item 4 ("Keeping the evidence") and "The follow-up to part 3c-1: keeping the reproduction's evidence" (author, 2026-12-08, S6 decision 1 (a)):
`audit.v06.prefreeze_check --reproduce --keep-dir PATH`. Fixture repositories and stand-in starters only; the one real child process is a small fixture module in a fixture
repository. No real reproduction is started, and the real repository is only read.

The author's eight acceptance conditions and the tests that show them:
1. without `--keep-dir` the present behaviour is kept exactly: `NoKeepDirTests` (K1), `UnchangedCodeTests`;
2. with it the produced JSON, stdout and stderr are kept as separate files: `LayoutTests` (K2, K4), `RealChildTests`;
3. the evidence is kept also when the comparison fails or the rerun ends with an error code: `FailureEvidenceTests` (K3);
4. the files lie under `PATH/<file>/`: `LayoutTests` (K4);
5. a target folder is never overwritten, an existing target is an error: `NoOverwriteTests` (K5);
6. the path is checked with the safety properties of the development counts: `PathSafetyTests` (K6);
7. the tool writes into no file of the repository: `NoRepositoryWriteTests` (K7);
8. the comparison is unchanged: `ComparisonUnchangedTests` (K8)."""

from __future__ import annotations

import ast
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from audit.v06 import devcounts as DC
from audit.v06 import prefreeze_check as PF
from tests.test_v06_prefreeze_fixture import (PINNED_ROW, REPRODUCED, ROOT, VOID_NAME, VOID_SHA, FixtureCase, git_state, put, real_state, tree_state)

STUDY = "prereg/v06"
COMMITTED = {"a": 1, "runtime_seconds": 1.5}


def make_link(link: Path, target: Path) -> bool:
    """A junction (Windows, no privilege needed) or else a symbolic link from `link` to the folder `target`; False if neither can be made."""
    if os.name == "nt":
        res = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, text=True)
        if res.returncode == 0:
            return True
    try:
        os.symlink(target, link, target_is_directory=True)
        return True
    except (OSError, NotImplementedError):
        return False


def unlink_dir_link(link: Path) -> None:
    try:
        os.rmdir(link)
    except OSError:
        os.unlink(link)


class Starter:
    """A stand-in starter that records its calls. In keep mode it receives `stdout_path` and `stderr_path` and writes the three files the way the real one does."""

    def __init__(self, document=None, code=0, err="", stdout="out", stderr="err", raises=None, partial=None, produced_text=None):
        self.document, self.code, self.err, self.stdout, self.stderr = document, code, err, stdout, stderr
        self.raises, self.partial, self.produced_text = raises, partial, produced_text
        self.calls = []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        repo, module, a, out, cwd = args
        sp, ep = kwargs.get("stdout_path"), kwargs.get("stderr_path")
        if sp is not None:
            with open(sp, "xb") as fh:
                fh.write((self.partial if self.partial is not None else self.stdout).encode("utf-8"))
            with open(ep, "xb") as fh:
                fh.write(self.stderr.encode("utf-8"))
        if self.raises is not None:
            raise self.raises
        if self.produced_text is not None:
            out.write_text(self.produced_text, encoding="utf-8")
        elif self.code == 0:
            doc = self.document if self.document is not None else {"a": 1, "runtime_seconds": 77.25}
            out.write_text(json.dumps(doc), encoding="utf-8")
        return self.code, self.err

    def names(self):
        return [next(r[0] for r in PF.REPRODUCED if r[1] == c[0][1] and r[2] == tuple(c[0][2])) for c in self.calls]


# H-1: every REFERENCE to one of these names (an attribute or a name, called or not) in the scanned code is a finding
FORBIDDEN = {"rmtree", "unlink", "rmdir", "remove", "TemporaryDirectory", "mkdtemp", "removedirs", "chmod", "rename", "replace", "truncate", "move", "renames"}
# the functions of prefreeze_check that the scan reads whole; the methods of every module-level class (`_OnlyAction.__call__` among them) are added by the scan; and the
# three read with an exclusion: `check_reproduce` without its one `tempfile.TemporaryDirectory` outside the keep branches (the keep-less path), `main` without the
# provenance subcommand's branch (the one write of the tool); and, from the development counts, `output_problem` (that module is only read)
WHOLE = ("_rerun_and_keep", "keep_dir_problems", "_output_problem", "_judge", "run_in_fresh_interpreter", "classification_problems", "run_checks", "evidence_line",
         "compare_documents", "strip_paths")
WITH_EXCLUSION = ("check_reproduce", "main")
SCANNED = WHOLE + WITH_EXCLUSION + ("_OnlyAction.__call__", "output_problem")


def called(node) -> set:
    """The names of the functions that `node` calls (the attribute or the plain name)."""
    return {n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, (ast.Attribute, ast.Name))}


def references(node, exclude=()) -> set:
    """Every attribute name and plain name that `node` mentions, called or not, leaving out whatever lies inside the subtrees of `exclude`."""
    skip = {id(n) for root in exclude for n in ast.walk(root)}
    names = set()
    for n in ast.walk(node):
        if id(n) in skip:
            continue
        if isinstance(n, ast.Attribute):
            names.add(n.attr)
        elif isinstance(n, ast.Name):
            names.add(n.id)
    return names


def keep_branches(function) -> list:
    return [n for n in ast.walk(function) if isinstance(n, ast.If) and ast.unparse(n.test) == "keep_dir is not None"]


def temporary_directories(function) -> tuple:
    """(all the `TemporaryDirectory` attributes of `function`, those that lie outside every `if keep_dir is not None:` branch)."""
    inside = {id(n) for branch in keep_branches(function) for n in ast.walk(branch)}
    found = [n for n in ast.walk(function) if isinstance(n, ast.Attribute) and n.attr == "TemporaryDirectory"]
    return found, [n for n in found if id(n) not in inside]


def provenance_branch(main):
    return next(n for n in ast.walk(main) if isinstance(n, ast.If) and ast.unparse(n.test) == "args.command == 'provenance'")


def deletion_violations(tree, counts_tree) -> dict:
    """{scanned function: the forbidden names it references}, all by `references`. `check_reproduce` is read without its single keep-less `TemporaryDirectory` (by position:
    outside the keep branches, and only if there is exactly one in the function); `main` without the provenance subcommand's branch."""
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    methods = {f"{c.name}.{m.name}": m for c in tree.body if isinstance(c, ast.ClassDef) for m in c.body if isinstance(m, ast.FunctionDef)}
    out = {name: references(functions[name]) & FORBIDDEN for name in WHOLE}
    out.update({name: references(node) & FORBIDDEN for name, node in methods.items()})
    found, outside = temporary_directories(functions["check_reproduce"])
    out["check_reproduce"] = references(functions["check_reproduce"], outside if len(found) == 1 and len(outside) == 1 else ()) & FORBIDDEN
    out["main"] = references(functions["main"], [provenance_branch(functions["main"])]) & FORBIDDEN
    counts = next(n for n in counts_tree.body if isinstance(n, ast.FunctionDef) and n.name == "output_problem")
    out["output_problem"] = references(counts) & FORBIDDEN
    return out


class KeepCase(FixtureCase):
    def setUp(self):
        super().setUp()
        self.real_void = PF.VOID
        patch = mock.patch.object(PF, "VOID", ((VOID_NAME, VOID_SHA),))
        patch.start()
        self.addCleanup(patch.stop)
        patch = mock.patch.object(PF, "PINNED", PINNED_ROW)
        patch.start()
        self.addCleanup(patch.stop)
        self.root = self.repo()
        self.keep = self.tmp / "keep"
        self.keep.mkdir()

    def reproduce(self, starter, only=None, keep=True, tmp_root=None):
        return PF.check_reproduce(self.root, only, tmp_root or self.tmp, starter, keep_dir=self.keep if keep is True else keep)

    def folders(self):
        return sorted(p.name for p in self.keep.iterdir())


# ------------------------------------------------------------------------------------------------ K1
class NoKeepDirTests(KeepCase):
    def test_without_keep_dir_the_starter_gets_exactly_five_positional_arguments_and_no_keywords(self):
        starter = Starter()
        self.assertEqual(self.reproduce(starter, keep=None), [])
        self.assertEqual(len(starter.calls), 5)
        for args, kwargs in starter.calls:
            self.assertEqual(len(args), 5)
            self.assertEqual(kwargs, {})
            self.assertEqual(args[0], self.root)
            self.assertEqual(args[3].name, "out.json")  # the temporary file name of the present behaviour
            self.assertEqual(args[3].parent, args[4])

    def test_the_default_keep_dir_is_none_and_the_default_call_is_the_present_one(self):
        starter = Starter()
        self.assertEqual(PF.check_reproduce(self.root, None, self.tmp, starter), [])
        self.assertTrue(all(kw == {} for _, kw in starter.calls))

    def test_the_temporary_directories_are_made_in_tmp_root_with_the_old_prefix_and_removed_afterwards(self):
        seen = []

        def starter(repo, module, args, out, cwd):
            seen.append(Path(cwd))
            self.assertTrue(Path(cwd).name.startswith("prefreeze_repro_"))
            self.assertEqual(Path(cwd).parent, self.tmp)
            return 0, ""

        PF.check_reproduce(self.root, ["DEV_COUNTS_F4.json"], self.tmp, starter)
        self.assertEqual(len(seen), 1)
        self.assertFalse(seen[0].exists())
        self.assertEqual([p.name for p in self.tmp.iterdir() if p.name.startswith("prefreeze_repro_")], [])
        self.assertEqual(self.folders(), [])  # nothing in the keep folder: it was not given

    def test_the_messages_of_the_present_behaviour_are_unchanged(self):
        only = ["DIAGNOSIS_blame.json"]
        self.assertEqual(self.reproduce(Starter(document={"a": 2, "runtime_seconds": 1.5}), only, keep=None),
                         ["DIAGNOSIS_blame.json: the rerun differs from the committed file (first difference at /a)"])
        self.assertEqual(self.reproduce(Starter(code=3, err="boom"), only, keep=None), ["DIAGNOSIS_blame.json: the rerun failed (exit 3): boom"])
        self.assertEqual(self.reproduce(Starter(produced_text="not json"), only, keep=None), ["DIAGNOSIS_blame.json: cannot read the JSON (JSONDecodeError)"])

        def slow(*a):
            raise subprocess.TimeoutExpired("x", 1)

        self.assertEqual(self.reproduce(slow, only, keep=None), [f"DIAGNOSIS_blame.json: the rerun did not finish within {PF.TIMEOUT} s"])
        (self.root / STUDY / "DIAGNOSIS_blame.json").unlink()
        self.assertEqual(self.reproduce(Starter(), only, keep=None), ["the selected file is missing: prereg/v06/DIAGNOSIS_blame.json"])

    def test_an_unexpected_exception_still_propagates_without_keep_dir_and_leaves_no_directory(self):
        with self.assertRaises(RuntimeError):
            self.reproduce(Starter(raises=RuntimeError("odd")), ["DIAGNOSIS_blame.json"], keep=None)
        self.assertEqual([p.name for p in self.tmp.iterdir() if p.name.startswith("prefreeze_repro_")], [])

    def test_run_in_fresh_interpreter_without_paths_keeps_its_signature_and_return(self):
        put(self.root, "audit/fxnk.py", "import json, sys\nprint('to stdout')\nprint('to stderr', file=sys.stderr)\n"
                                        "json.dump({'a': 1}, open(sys.argv[sys.argv.index('--out') + 1], 'w'))\n")
        work = self.tmp / "work"
        work.mkdir()
        code, err = PF.run_in_fresh_interpreter(self.root, "audit.fxnk", (), work / "o.json", work)
        self.assertEqual((code, err), (0, "to stderr\n"))
        self.assertEqual(sorted(p.name for p in work.iterdir()), ["o.json"])  # no extra file without the paths

    def test_the_options_of_the_command_without_keep_dir_are_those_of_before(self):
        calls = []

        def fake(*a, **k):
            calls.append((a, k))
            return []

        with mock.patch.object(PF, "check_reproduce", fake), redirect_stdout(io.StringIO()):
            self.assertEqual(PF.main(["--reproduce", "--only", "DEV_COUNTS_F4.json", "--repo", str(self.root)]), 0)
        self.assertEqual(calls[0][0][1:], (["DEV_COUNTS_F4.json"], None, PF.run_in_fresh_interpreter, None))


class UnchangedCodeTests(unittest.TestCase):
    """The functions and constants that must not change are pinned by the SHA-256 of their `ast.dump` as they are at cbe707d (the commit of part 3c-1)."""

    PINNED = {"strip_paths": "4abaae30cb6dee336a23f3d560eff5355f564951d788f2d059900d1e843eca0d",
              "compare_documents": "8d7812cc04fd906f03a99fcf93ae25588dded09632b7a446ce1c94c87110ba00",
              # `classification_problems` is the one pinned function that changed after cbe707d, on purpose: the fourth list, PINNED (author, 2026-12-21, approach B; PREREG
              # section 9, check 4); the hash is that of the version with the four lists, and the other four are still those of cbe707d
              "classification_problems": "bd7f4ee8907465f83c166f5b9f1edb1e5fa1676b9006ec4d93d1c4371885999c",
              "check_earlier": "1e08c15d9fa1af93a8663f948c14683e8608b3b2ed893fcaf34457f209c5158d",
              "write_provenance": "e3c373297f8d1c4f6abcd99b64fdb0b38dd2d8b2a8cd32b1054eb2dc8c66e247"}

    def test_the_pinned_functions_are_those_of_cbe707d(self):
        tree = ast.parse(Path(PF.__file__).read_text(encoding="utf-8"))
        found = {n.name: hashlib.sha256(ast.dump(n).encode("utf-8")).hexdigest() for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in self.PINNED}
        self.assertEqual(found, self.PINNED)

    def test_the_comparison_functions_are_the_same_objects_the_module_exports_and_use_the_frozen_first_difference(self):
        from audit.v03.prefreeze_check import first_difference

        self.assertIs(PF.first_difference, first_difference)
        self.assertEqual(PF.compare_documents({"a": 1, "runtime_seconds": 1.0}, {"a": 1, "runtime_seconds": 2.0}, PF.IGNORED_RUNTIME), None)

    def test_the_lists_and_constants_are_unchanged(self):
        self.assertEqual(PF.REPRODUCED, (
            ("DENSITY_STUDY_omega_r2.json", "audit.v06.dev_runner", ("density", "--n", "100"), (("runtime_seconds",),)),
            ("DIAGNOSIS_blame.json", "audit.v06.dev_runner", ("diagnose", "--n", "100"), (("runtime_seconds",),)),
            ("FOLD_STUDY_train.json", "audit.v06.dev_runner", ("folds", "--n", "100"), (("runtime_seconds",),)),
            ("PAIRS_SUPPORT_AUDIT.json", "audit.v06.dev_runner", ("pairs", "--n", "100"), (("runtime_seconds",),)),
            ("DEV_COUNTS_F4.json", "audit.v06.devcounts", ("--n", "100"), (("runtime_seconds",),))))
        self.assertEqual(PF.SEALED, ("FOLD_STUDY_eval_sealed.json", "PLASMODE_sealed.json", "PLASMODE_sealed_run2.json", "PLASMODE_sealed_run3.json"))
        self.assertEqual(PF.VOID, (("DENSITY_STUDY_m_grid_void.json", "f831c5610c05620d557cdd5e978c68ae52365cb4c1f7320de58fdbd27e49dc60"),))
        self.assertEqual(PF.PINNED, (("DENSITY_STUDY_omega.json", "0639676eba68d1d733256041878486156007a2aa15b5edf6989ca9d5bbf37551", "DENSITY_STUDY_omega_r2.json"),))
        self.assertEqual(PF.UNLISTED_JSON, ("FREEZE_v0.6.json", "PROVENANCE_v0.6.json"))
        self.assertEqual(PF.TIMEOUT, 6 * 3600)
        self.assertEqual(PF.CHECKS, ("gate", "tracked", "status", "reproduce", "earlier", "provenance"))


# ------------------------------------------------------------------------------------------------ K2, K4
class LayoutTests(KeepCase):
    def test_the_selected_file_gets_a_folder_named_like_the_file_with_three_separate_files_of_full_content(self):
        starter = Starter(document={"a": 1, "runtime_seconds": 9.5}, stdout="the stdout\nline 2\n", stderr="the stderr\n")
        self.assertEqual(self.reproduce(starter, ["FOLD_STUDY_train.json"]), [])
        self.assertEqual(self.folders(), ["FOLD_STUDY_train.json"])
        folder = self.keep / "FOLD_STUDY_train.json"
        self.assertTrue(folder.is_dir())
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["produced.json", "stderr.txt", "stdout.txt"])
        self.assertEqual((folder / "stdout.txt").read_text(encoding="utf-8"), "the stdout\nline 2\n")
        self.assertEqual((folder / "stderr.txt").read_text(encoding="utf-8"), "the stderr\n")
        self.assertEqual(json.loads((folder / "produced.json").read_text(encoding="utf-8")), {"a": 1, "runtime_seconds": 9.5})

    def test_each_of_the_five_files_one_run_at_a_time_has_its_folder_as_the_working_directory(self):
        for name in REPRODUCED:
            keep = self.tmp / f"keep_{name}"
            keep.mkdir()
            starter = Starter()
            self.assertEqual(PF.check_reproduce(self.root, [name], self.tmp, starter, keep_dir=keep), [])
            self.assertEqual(sorted(p.name for p in keep.iterdir()), [name])
            resolved = keep.resolve()
            self.assertEqual(len(starter.calls), 1)
            args, kwargs = starter.calls[0]
            repo, module, a, out, cwd = args
            self.assertEqual(next(r[0] for r in PF.REPRODUCED if r[1] == module and r[2] == tuple(a)), name)
            self.assertEqual(cwd, resolved / name)
            self.assertEqual(out, resolved / name / "produced.json")
            self.assertEqual(kwargs, {"stdout_path": resolved / name / "stdout.txt", "stderr_path": resolved / name / "stderr.txt"})
            self.assertEqual(repo, self.root)

    def test_the_three_files_are_distinct_files_not_one(self):
        self.reproduce(Starter(stdout="A", stderr="B"), ["DEV_COUNTS_F4.json"])
        folder = self.keep / "DEV_COUNTS_F4.json"
        self.assertEqual({(folder / n).read_text(encoding="utf-8") for n in ("stdout.txt", "stderr.txt")}, {"A", "B"})
        self.assertNotEqual((folder / "produced.json").read_bytes(), b"A")

    def test_the_folder_is_made_in_the_resolved_keep_dir_even_given_a_dotted_path(self):
        starter = Starter()
        dotted = self.keep / ".." / "keep"
        self.assertEqual(PF.check_reproduce(self.root, ["DEV_COUNTS_F4.json"], self.tmp, starter, keep_dir=dotted), [])
        self.assertEqual(self.folders(), ["DEV_COUNTS_F4.json"])
        self.assertEqual(starter.calls[0][0][4], self.keep.resolve() / "DEV_COUNTS_F4.json")

    def test_a_selected_file_missing_from_the_repository_opens_no_folder(self):
        (self.root / STUDY / "DEV_COUNTS_F4.json").unlink()
        starter = Starter()
        self.assertEqual(self.reproduce(starter, ["DEV_COUNTS_F4.json"]), ["the selected file is missing: prereg/v06/DEV_COUNTS_F4.json"])
        self.assertEqual((self.folders(), starter.calls), ([], []))

    def test_the_whole_keep_path_has_no_deletion_code_at_all(self):
        tree = ast.parse(Path(PF.__file__).read_text(encoding="utf-8"))
        counts_tree = ast.parse(Path(DC.__file__).read_text(encoding="utf-8"))
        found = deletion_violations(tree, counts_tree)
        self.assertEqual(sorted(found), sorted(SCANNED))  # the methods of the module-level classes are in it
        self.assertEqual({name: names for name, names in found.items() if names}, {})

    def test_the_scan_sees_references_at_all_and_the_one_keep_less_temporary_directory_is_outside_the_keep_branches(self):
        tree = ast.parse(Path(PF.__file__).read_text(encoding="utf-8"))
        functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
        self.assertIn("mkdir", references(functions["_rerun_and_keep"]))
        found, outside = temporary_directories(functions["check_reproduce"])
        self.assertEqual((len(found), len(outside)), (1, 1))  # the only one, and not in a keep branch
        self.assertEqual(len(keep_branches(functions["check_reproduce"])), 2)  # the first check and the rerun branch
        self.assertIn("TemporaryDirectory", references(functions["check_reproduce"]))
        self.assertNotIn("TemporaryDirectory", references(functions["check_reproduce"], outside))
        self.assertIn("write_provenance", references(functions["main"]))
        self.assertNotIn("write_provenance", references(functions["main"], [provenance_branch(functions["main"])]))
        classes = [c.name for c in tree.body if isinstance(c, ast.ClassDef)]
        self.assertEqual(classes, ["_OnlyAction"])

    def test_the_same_scan_sees_any_forbidden_reference_added_to_any_scanned_function_called_or_not(self):
        source = Path(PF.__file__).read_text(encoding="utf-8")
        counts_source = Path(DC.__file__).read_text(encoding="utf-8")
        additions = {"a call": ("shutil.rmtree(x)", "rmtree"), "a bare reference": ("keep = shutil.rmtree", "rmtree"), "truncate": ("handle.truncate(0)", "truncate"),
                     "move": ("shutil.move(a, b)", "move"), "renames": ("os.renames(a, b)", "renames"), "unlink": ("folder.unlink()", "unlink"),
                     "replace": ("target.replace(other)", "replace")}
        for name in SCANNED:
            for label, (code, expected) in additions.items():
                tree, counts_tree = ast.parse(source), ast.parse(counts_source)
                if name == "output_problem":
                    node = next(n for n in counts_tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
                elif "." in name:
                    cls, method = name.split(".")
                    node = next(m for c in tree.body if isinstance(c, ast.ClassDef) and c.name == cls for m in c.body if isinstance(m, ast.FunctionDef) and m.name == method)
                else:
                    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
                node.body.append(ast.parse(code).body[0])
                found = deletion_violations(tree, counts_tree)
                self.assertEqual(found[name], {expected}, (name, label))
                self.assertEqual({k for k, v in found.items() if v}, {name}, (name, label))  # and nothing else

    def test_a_temporary_directory_added_to_the_keep_branch_or_beside_the_one_is_caught_by_position(self):
        source = Path(PF.__file__).read_text(encoding="utf-8")
        counts_tree = ast.parse(Path(DC.__file__).read_text(encoding="utf-8"))
        statement = ast.parse("with tempfile.TemporaryDirectory(prefix='x') as t:\n    pass").body[0]
        for where in ("the rerun branch of the keep path", "the first check of the keep path", "beside the keep-less one"):
            tree = ast.parse(source)
            function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "check_reproduce")
            branches = keep_branches(function)
            if where.startswith("the rerun"):
                next(b for b in branches if any(isinstance(n, ast.Continue) for n in ast.walk(b))).body.append(statement)
            elif where.startswith("the first"):
                next(b for b in branches if not any(isinstance(n, ast.Continue) for n in ast.walk(b))).body.append(statement)
            else:
                function.body.append(statement)
            self.assertEqual(deletion_violations(tree, counts_tree)["check_reproduce"], {"TemporaryDirectory"}, where)

    def test_a_deletion_inside_the_provenance_branch_is_not_counted_but_one_beside_it_is(self):
        counts_tree = ast.parse(Path(DC.__file__).read_text(encoding="utf-8"))
        tree = ast.parse(Path(PF.__file__).read_text(encoding="utf-8"))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        provenance_branch(main).body.append(ast.parse("shutil.rmtree(target)").body[0])
        self.assertEqual({k: v for k, v in deletion_violations(tree, counts_tree).items() if v}, {})  # the one write of the tool: outside this scan
        tree = ast.parse(Path(PF.__file__).read_text(encoding="utf-8"))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        main.body.insert(1, ast.parse("shutil.rmtree(repo)").body[0])
        self.assertEqual(deletion_violations(tree, counts_tree)["main"], {"rmtree"})


class RealChildTests(KeepCase):
    """The real `run_in_fresh_interpreter` with a small fixture module in a real child process."""

    MODULE = ("import json, os, sys\nprint('OUT-LINE-1')\nsys.stdout.flush()\nprint('OUT-LINE-2')\nprint('ERR-LINE', file=sys.stderr)\n"
              "out = sys.argv[sys.argv.index('--out') + 1]\njson.dump({'a': 1, 'runtime_seconds': 0.25, 'cwd': os.getcwd()}, open(out, 'w'))\n")

    def setUp(self):
        super().setUp()
        put(self.root, "audit/fxkeep.py", self.MODULE)

    def test_stdout_stderr_and_the_json_are_three_separate_files_written_by_the_child_itself(self):
        folder = self.tmp / "f"
        folder.mkdir()
        code, err = PF.run_in_fresh_interpreter(self.root, "audit.fxkeep", ("x",), folder / "produced.json", folder, stdout_path=folder / "stdout.txt",
                                                stderr_path=folder / "stderr.txt")
        self.assertEqual(code, 0)
        self.assertEqual(err, "ERR-LINE" + chr(10))  # line ends normalised
        self.assertEqual((folder / "stdout.txt").read_bytes().decode().split(), ["OUT-LINE-1", "OUT-LINE-2"])
        self.assertEqual((folder / "stderr.txt").read_bytes().decode().split(), ["ERR-LINE"])
        doc = json.loads((folder / "produced.json").read_text(encoding="utf-8"))
        self.assertEqual(Path(doc["cwd"]).resolve(), folder.resolve())
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["produced.json", "stderr.txt", "stdout.txt"])

    def test_the_files_are_created_exclusively_an_existing_one_is_not_opened_over(self):
        folder = self.tmp / "f2"
        folder.mkdir()
        (folder / "stdout.txt").write_text("old", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            PF.run_in_fresh_interpreter(self.root, "audit.fxkeep", (), folder / "produced.json", folder, stdout_path=folder / "stdout.txt", stderr_path=folder / "stderr.txt")
        self.assertEqual((folder / "stdout.txt").read_text(encoding="utf-8"), "old")
        self.assertFalse((folder / "produced.json").exists())  # the child never started

    def test_only_one_of_the_two_paths_is_a_value_error(self):
        folder = self.tmp / "f3"
        folder.mkdir()
        with self.assertRaises(ValueError):
            PF.run_in_fresh_interpreter(self.root, "audit.fxkeep", (), folder / "o.json", folder, stdout_path=folder / "stdout.txt")
        with self.assertRaises(ValueError):
            PF.run_in_fresh_interpreter(self.root, "audit.fxkeep", (), folder / "o.json", folder, stderr_path=folder / "stderr.txt")
        self.assertEqual(list(folder.iterdir()), [])

    def test_the_environment_the_import_path_and_no_byte_code_are_those_of_before_in_the_file_mode_too(self):
        put(self.root, "audit/fxenv.py", "import json, os, sys\nout = sys.argv[sys.argv.index('--out') + 1]\n"
                                         "json.dump({'path': sys.path, 'nobytecode': sys.dont_write_bytecode, 'env': os.environ.get('PYTHONDONTWRITEBYTECODE'), "
                                         "'pythonpath': os.environ.get('PYTHONPATH')}, open(out, 'w'))\n")
        folder = self.tmp / "f4"
        folder.mkdir()
        with mock.patch.dict(os.environ, {"PYTHONPATH": str(self.tmp / "extra-path")}):
            code, _ = PF.run_in_fresh_interpreter(self.root, "audit.fxenv", (), folder / "o.json", folder, stdout_path=folder / "so", stderr_path=folder / "se")
        seen = json.loads((folder / "o.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 0)
        self.assertTrue(seen["nobytecode"])
        self.assertEqual((seen["env"], Path(seen["pythonpath"]).resolve()), ("1", self.root.resolve()))
        self.assertFalse([p for p in seen["path"] if "extra-path" in p])
        self.assertEqual(list(self.root.rglob("__pycache__")), [])

    def test_the_whole_command_end_to_end_with_real_child_processes_on_the_fixture_repository(self):
        fixture = tuple((name, "audit.fxkeep", ("x",), (("runtime_seconds",),)) for name in REPRODUCED)
        put(self.root, "audit/fxkeep.py", self.MODULE.replace(", 'cwd': os.getcwd()", ""))
        for name in REPRODUCED:
            put(self.root, f"{STUDY}/{name}", '{"a": 1, "runtime_seconds": 1.5}\n')
        for name in REPRODUCED:  # one file per run
            keep = self.tmp / f"keep_{name}"
            keep.mkdir()
            out = io.StringIO()
            with mock.patch.object(PF, "REPRODUCED", fixture), redirect_stdout(out):
                code = PF.main(["--reproduce", "--only", name, "--keep-dir", str(keep), "--repo", str(self.root)])
            self.assertEqual(code, 0, out.getvalue())
            self.assertIn("reproduce: ok", out.getvalue())
            self.assertIn(f"kept in {keep.resolve() / name}", out.getvalue())
            self.assertEqual(sorted(p.name for p in keep.iterdir()), [name])
            self.assertEqual(sorted(p.name for p in (keep / name).iterdir()), ["produced.json", "stderr.txt", "stdout.txt"])
            self.assertIn("OUT-LINE-2", (keep / name / "stdout.txt").read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------------ K3
class FailureEvidenceTests(KeepCase):
    NAME = "FOLD_STUDY_train.json"

    def kept(self, starter, **kw):
        problems = self.reproduce(starter, [self.NAME])
        folder = (self.keep / self.NAME).resolve()
        self.assertTrue(folder.is_dir(), "the folder is gone")
        return problems, folder

    def test_an_error_exit_code_keeps_the_folder_and_all_it_holds(self):
        problems, folder = self.kept(Starter(code=3, err="trace", stdout="partial out", stderr="the full stderr"))
        self.assertEqual(problems, [f"{self.NAME}: the rerun failed (exit 3): trace (kept in {folder})"])
        self.assertEqual((folder / "stdout.txt").read_text(encoding="utf-8"), "partial out")
        self.assertEqual((folder / "stderr.txt").read_text(encoding="utf-8"), "the full stderr")

    def test_a_difference_in_the_comparison_keeps_the_produced_json(self):
        problems, folder = self.kept(Starter(document={"a": 2, "runtime_seconds": 1.0}))
        self.assertEqual(problems, [f"{self.NAME}: the rerun differs from the committed file (first difference at /a) (kept in {folder})"])
        self.assertEqual(json.loads((folder / "produced.json").read_text(encoding="utf-8")), {"a": 2, "runtime_seconds": 1.0})

    def test_unreadable_json_keeps_the_text_it_was(self):
        problems, folder = self.kept(Starter(produced_text="{broken"))
        self.assertEqual(problems, [f"{self.NAME}: cannot read the JSON (JSONDecodeError) (kept in {folder})"])
        self.assertEqual((folder / "produced.json").read_text(encoding="utf-8"), "{broken")

    def test_a_missing_produced_json_after_exit_0_keeps_what_there_is(self):
        def no_output(repo, module, args, out, cwd, stdout_path=None, stderr_path=None):
            Path(stdout_path).write_bytes(b"only stdout")
            Path(stderr_path).write_bytes(b"")
            return 0, ""

        problems = self.reproduce(no_output, [self.NAME])
        self.assertEqual(len(problems), 1)
        self.assertIn("cannot read the JSON (FileNotFoundError)", problems[0])
        self.assertEqual((self.keep / self.NAME / "stdout.txt").read_bytes(), b"only stdout")

    def test_a_timeout_keeps_the_folder_and_what_the_rerun_had_written(self):
        problems, folder = self.kept(Starter(raises=subprocess.TimeoutExpired("x", 1), partial="progress so far"))
        self.assertEqual(problems, [f"{self.NAME}: the rerun did not finish within {PF.TIMEOUT} s (kept in {folder})"])
        self.assertEqual((folder / "stdout.txt").read_text(encoding="utf-8"), "progress so far")

    def test_an_unexpected_exception_of_the_starter_propagates_and_the_folder_and_its_content_stay(self):
        calls = []

        def starter(repo, module, args, out, cwd, stdout_path=None, stderr_path=None):
            calls.append(Path(cwd).name)
            Path(stdout_path).write_bytes(b"x")
            Path(stderr_path).write_bytes(b"y")
            raise RuntimeError("odd failure")

        with self.assertRaises(RuntimeError):
            self.reproduce(starter, ["DIAGNOSIS_blame.json"])
        self.assertEqual(calls, ["DIAGNOSIS_blame.json"])
        self.assertEqual(self.folders(), ["DIAGNOSIS_blame.json"])
        folder = self.keep / "DIAGNOSIS_blame.json"
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["stderr.txt", "stdout.txt"])
        self.assertEqual((folder / "stdout.txt").read_bytes(), b"x")
        self.assertEqual((folder / "stderr.txt").read_bytes(), b"y")

    def test_the_command_with_a_starter_that_raises_an_os_error_exits_2_as_cannot_check_and_the_folder_stays(self):
        def failing(repo, module, args, out, cwd, stdout_path=None, stderr_path=None):
            Path(stdout_path).write_bytes(b"before the error")
            Path(stderr_path).write_bytes(b"")
            raise OSError("disk trouble")

        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(PF.run_checks, "__defaults__", (None, None, failing, print, None)):
            with redirect_stdout(out), redirect_stderr(err):
                code = PF.main(["--reproduce", "--only", "DEV_COUNTS_F4.json", "--keep-dir", str(self.keep), "--repo", str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("cannot check: OSError: disk trouble", err.getvalue())
        self.assertNotIn("PRE-FREEZE CHECK", out.getvalue())  # not reported as a difference
        self.assertEqual((self.keep / "DEV_COUNTS_F4.json" / "stdout.txt").read_bytes(), b"before the error")

    def test_the_same_exception_without_keep_dir_is_the_same_exit_code(self):
        def failing(repo, module, args, out, cwd):
            raise OSError("disk trouble")

        err = io.StringIO()
        with mock.patch.object(PF.run_checks, "__defaults__", (None, None, failing, print, None)), redirect_stdout(io.StringIO()), redirect_stderr(err):
            code = PF.main(["--reproduce", "--only", "DEV_COUNTS_F4.json", "--repo", str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("cannot check: OSError: disk trouble", err.getvalue())

    def test_a_timeout_is_still_a_problem_in_the_keep_mode_with_the_one_file_and_the_evidence_stays(self):
        starter = Starter(raises=subprocess.TimeoutExpired("x", 1), partial="so far")
        problems = self.reproduce(starter, ["DENSITY_STUDY_omega_r2.json"])
        folder = (self.keep / "DENSITY_STUDY_omega_r2.json").resolve()
        self.assertEqual(problems, [f"DENSITY_STUDY_omega_r2.json: the rerun did not finish within {PF.TIMEOUT} s (kept in {folder})"])
        self.assertEqual((folder / "stdout.txt").read_text(encoding="utf-8"), "so far")

    def test_without_keep_dir_a_timeout_is_a_problem_and_the_next_file_is_still_tried_as_before(self):
        calls = []

        def starter(repo, module, args, out, cwd):
            calls.append(args[0])
            if args[0] == "density":
                raise subprocess.TimeoutExpired("x", 1)
            out.write_text(json.dumps({"a": 1, "runtime_seconds": 2.0}), encoding="utf-8")
            return 0, ""

        problems = PF.check_reproduce(self.root, ["DENSITY_STUDY_omega_r2.json", "FOLD_STUDY_train.json"], self.tmp, starter)
        self.assertEqual(len(problems), 1)
        self.assertIn(f"DENSITY_STUDY_omega_r2.json: the rerun did not finish within {PF.TIMEOUT} s", problems[0])
        self.assertEqual(calls, ["density", "folds"])

    def test_a_keyboard_interrupt_is_not_swallowed_and_the_folder_stays(self):
        with self.assertRaises(KeyboardInterrupt):
            self.reproduce(Starter(raises=KeyboardInterrupt(), partial="so far"), [self.NAME])
        self.assertEqual((self.keep / self.NAME / "stdout.txt").read_text(encoding="utf-8"), "so far")

    def test_a_success_keeps_everything_as_well(self):
        self.assertEqual(self.reproduce(Starter(), [self.NAME]), [])
        self.assertEqual(sorted(p.name for p in (self.keep / self.NAME).iterdir()), ["produced.json", "stderr.txt", "stdout.txt"])

    def test_every_failure_message_ends_with_where_the_evidence_is(self):
        for starter in (Starter(code=1), Starter(document={"b": 1}), Starter(produced_text="x"), Starter(raises=subprocess.TimeoutExpired("x", 1))):
            keep = self.tmp / f"k{id(starter)}"
            keep.mkdir()
            problems = PF.check_reproduce(self.root, [self.NAME], self.tmp, starter, keep_dir=keep)
            self.assertEqual(len(problems), 1)
            self.assertTrue(problems[0].endswith(f"(kept in {(keep / self.NAME).resolve()})"), problems)

    def test_with_a_real_child_that_times_out_the_partial_stdout_is_in_the_file(self):
        put(self.root, "audit/fxslow.py", "import sys, time\nprint('first line', flush=True)\nprint('warning', file=sys.stderr, flush=True)\ntime.sleep(60)\n")
        fixture = tuple((name, "audit.fxslow", ("x",), (("runtime_seconds",),)) for name in REPRODUCED)
        with mock.patch.object(PF, "REPRODUCED", fixture), mock.patch.object(PF, "TIMEOUT", 3):
            problems = PF.check_reproduce(self.root, ["DEV_COUNTS_F4.json"], self.tmp, PF.run_in_fresh_interpreter, keep_dir=self.keep)
        folder = (self.keep / "DEV_COUNTS_F4.json").resolve()
        self.assertEqual(problems, [f"DEV_COUNTS_F4.json: the rerun did not finish within 3 s (kept in {folder})"])
        self.assertEqual((folder / "stdout.txt").read_bytes().decode().strip(), "first line")
        self.assertEqual((folder / "stderr.txt").read_bytes().decode().split(), ["warning"])
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["stderr.txt", "stdout.txt"])  # no produced.json: the child never finished

    def test_with_a_real_child_that_fails_the_stderr_tail_is_in_the_message(self):
        put(self.root, "audit/fxbad.py", "import sys\nprint('some output')\nraise SystemExit('the bad thing')\n")
        fixture = tuple((name, "audit.fxbad", ("x",), (("runtime_seconds",),)) for name in REPRODUCED)
        with mock.patch.object(PF, "REPRODUCED", fixture):
            problems = PF.check_reproduce(self.root, ["DEV_COUNTS_F4.json"], self.tmp, PF.run_in_fresh_interpreter, keep_dir=self.keep)
        self.assertEqual(len(problems), 1)
        self.assertIn("the rerun failed (exit 1): the bad thing", problems[0])
        folder = self.keep / "DEV_COUNTS_F4.json"
        self.assertEqual((folder / "stdout.txt").read_bytes().decode().split(), ["some", "output"])
        self.assertIn("the bad thing", (folder / "stderr.txt").read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------------ K5
class NoOverwriteTests(KeepCase):
    def existing_dir(self, name):
        target = self.keep / name
        target.mkdir()
        (target / "sentinel.txt").write_text("keep me", encoding="utf-8")
        return target

    def assert_untouched(self, target):
        self.assertEqual((target / "sentinel.txt").read_text(encoding="utf-8"), "keep me")
        self.assertEqual(sorted(p.name for p in target.iterdir()), ["sentinel.txt"])

    def test_an_existing_target_folder_is_refused_and_the_starter_is_never_called(self):
        target = self.existing_dir("DEV_COUNTS_F4.json")
        starter = Starter()
        with self.assertRaises(ValueError) as ctx:
            self.reproduce(starter, ["DEV_COUNTS_F4.json"])
        self.assertIn("DEV_COUNTS_F4.json: the output exists already", str(ctx.exception))
        self.assertEqual(starter.calls, [])
        self.assert_untouched(target)

    def test_an_existing_target_file_is_refused(self):
        (self.keep / "DEV_COUNTS_F4.json").write_text("a file", encoding="utf-8")
        starter = Starter()
        with self.assertRaises(ValueError):
            self.reproduce(starter, ["DEV_COUNTS_F4.json"])
        self.assertEqual(starter.calls, [])
        self.assertEqual((self.keep / "DEV_COUNTS_F4.json").read_text(encoding="utf-8"), "a file")

    def test_an_existing_target_that_is_a_link_is_refused(self):
        elsewhere = self.tmp / "elsewhere"
        elsewhere.mkdir()
        link = self.keep / "DEV_COUNTS_F4.json"
        if not make_link(link, elsewhere):
            self.skipTest("neither a junction nor a symbolic link can be made here")
        try:
            starter = Starter()
            with self.assertRaises(ValueError):
                self.reproduce(starter, ["DEV_COUNTS_F4.json"])
            self.assertEqual((starter.calls, list(elsewhere.iterdir())), ([], []))
        finally:
            unlink_dir_link(link)

    def test_an_existing_target_of_the_one_selected_file_stops_everything_and_nothing_else_is_made(self):
        target = self.existing_dir("PAIRS_SUPPORT_AUDIT.json")
        starter = Starter()
        with self.assertRaises(ValueError):
            self.reproduce(starter, ["PAIRS_SUPPORT_AUDIT.json"])
        self.assertEqual(starter.calls, [])
        self.assertEqual(self.folders(), ["PAIRS_SUPPORT_AUDIT.json"])
        self.assert_untouched(target)

    def test_no_selection_with_keep_dir_is_refused_whatever_exists_in_the_keep_folder(self):
        self.existing_dir("DENSITY_STUDY_omega_r2.json")
        starter = Starter()
        with self.assertRaises(ValueError) as ctx:
            self.reproduce(starter)
        self.assertIn("exactly one file", str(ctx.exception))
        self.assertEqual((starter.calls, self.folders()), ([], ["DENSITY_STUDY_omega_r2.json"]))

    def test_running_the_command_twice_with_the_same_folder_refuses_the_second_time(self):
        first = Starter()
        self.assertEqual(self.reproduce(first, ["DEV_COUNTS_F4.json"]), [])
        before = tree_state(self.keep)
        second = Starter()
        with self.assertRaises(ValueError):
            self.reproduce(second, ["DEV_COUNTS_F4.json"])
        self.assertEqual(second.calls, [])
        self.assertEqual(tree_state(self.keep), before)

    def test_a_target_that_appears_after_the_first_check_is_an_error_and_its_content_is_not_touched(self):
        target = self.existing_dir("DEV_COUNTS_F4.json")
        starter = Starter()
        with mock.patch.object(PF, "keep_dir_problems", return_value=[]):  # the first check passed: the target appeared afterwards
            with self.assertRaises(ValueError) as ctx:
                self.reproduce(starter, ["DEV_COUNTS_F4.json"])
        self.assertIn("DEV_COUNTS_F4.json: the output exists already", str(ctx.exception))
        self.assertEqual(starter.calls, [])
        self.assert_untouched(target)

    def test_a_target_that_appears_between_the_second_check_and_the_creation_is_refused_by_the_exclusive_mkdir(self):
        target = self.existing_dir("DEV_COUNTS_F4.json")
        starter = Starter()
        with mock.patch.object(DC, "output_problem", return_value=None):  # both checks pass; only the exclusive creation is left
            with self.assertRaises(OSError) as ctx:
                self.reproduce(starter, ["DEV_COUNTS_F4.json"])
        self.assertIsInstance(ctx.exception.__cause__, FileExistsError)
        self.assertIn("the target folder cannot be created (FileExistsError)", str(ctx.exception))
        self.assertIn(str(target.resolve()), str(ctx.exception))
        self.assertEqual(starter.calls, [])
        self.assert_untouched(target)

    def test_a_folder_that_appears_beside_the_target_while_it_runs_is_not_touched(self):
        late = self.keep / "FOLD_STUDY_train.json"

        def starter(repo, module, args, out, cwd, stdout_path=None, stderr_path=None):
            late.mkdir()
            (late / "sentinel.txt").write_text("keep me", encoding="utf-8")
            Path(stdout_path).write_bytes(b"")
            Path(stderr_path).write_bytes(b"")
            out.write_text(json.dumps({"a": 1, "runtime_seconds": 1.0}), encoding="utf-8")
            return 0, ""

        self.assertEqual(self.reproduce(starter, ["DENSITY_STUDY_omega_r2.json"]), [])
        self.assertEqual(self.folders(), ["DENSITY_STUDY_omega_r2.json", "FOLD_STUDY_train.json"])
        self.assert_untouched(late)

    def test_the_command_refuses_with_exit_2_and_no_check_starts_when_a_target_exists(self):
        self.existing_dir("DEV_COUNTS_F4.json")
        started = mock.Mock(return_value=[])
        err = io.StringIO()
        with mock.patch.object(PF, "run_checks", started), redirect_stderr(err), redirect_stdout(io.StringIO()):
            code = PF.main(["--reproduce", "--only", "DEV_COUNTS_F4.json", "--keep-dir", str(self.keep), "--repo", str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("cannot keep the evidence", err.getvalue())
        started.assert_not_called()


# ------------------------------------------------------------------------------------------------ K6
class PathSafetyTests(KeepCase):
    def refused(self, keep_dir, names=("DEV_COUNTS_F4.json",)):
        starter = Starter()
        with self.assertRaises(ValueError):
            PF.check_reproduce(self.root, list(names), self.tmp, starter, keep_dir=keep_dir)
        self.assertEqual(starter.calls, [])
        started = mock.Mock(return_value=[])
        err = io.StringIO()
        with mock.patch.object(PF, "run_checks", started), redirect_stderr(err), redirect_stdout(io.StringIO()):
            code = PF.main(["--reproduce", "--only", *names, "--keep-dir", str(keep_dir), "--repo", str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("cannot keep the evidence", err.getvalue())
        started.assert_not_called()

    def test_a_path_inside_the_repository_the_repository_itself_and_its_folders_are_refused(self):
        (self.root / "tests" / "k").mkdir()
        for inside in (self.root, self.root / "prereg", self.root / "prereg" / "v06", self.root / "tests" / "k", self.root / "audit" / "v06"):
            self.refused(inside)
        self.assertEqual(sorted(p.name for p in (self.root / "tests" / "k").iterdir()), [])  # nothing was made inside

    def test_a_path_that_climbs_back_into_the_repository_is_refused(self):
        self.refused(self.keep / ".." / "fx1" / "tests")

    def test_a_junction_or_link_into_the_repository_is_refused(self):
        link = self.tmp / "jn"
        if not make_link(link, self.root / "prereg"):
            self.skipTest("neither a junction nor a symbolic link can be made here")
        try:
            self.refused(link)
            self.assertFalse((self.root / "prereg" / "DEV_COUNTS_F4.json").is_dir())
        finally:
            unlink_dir_link(link)

    def test_a_path_that_does_not_exist_is_refused_and_not_created(self):
        missing = self.tmp / "no" / "such" / "folder"
        self.refused(missing)
        self.assertFalse(missing.exists())
        self.assertFalse((self.tmp / "no").exists())

    def test_a_path_that_is_a_file_is_refused(self):
        a_file = self.tmp / "a_file"
        a_file.write_text("x", encoding="utf-8")
        self.refused(a_file)
        self.assertEqual(a_file.read_text(encoding="utf-8"), "x")

    def test_the_real_repository_and_its_study_folder_are_refused_read_only(self):
        before = real_state()
        for folder in (ROOT, ROOT / "prereg" / "v06", ROOT / "tests"):
            problems = PF.keep_dir_problems(ROOT, folder, ["DENSITY_STUDY_omega_r2.json"])
            self.assertEqual(len(problems), 1, folder)
            self.assertIn("must be outside the repository", problems[0])
        self.assertEqual(real_state(), before)

    def test_the_path_check_is_the_one_implementation_of_the_development_counts(self):
        self.assertIs(PF._output_problem(), DC.output_problem)
        tree = ast.parse(Path(PF.__file__).read_text(encoding="utf-8"))
        defined = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        assigned = {t.id for n in ast.walk(tree) if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
        aliased = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
        self.assertNotIn("output_problem", defined | assigned | aliased)  # imported, not copied, not rebound
        calls = [ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "output_problem"]
        self.assertEqual(calls, [])  # the function is reached only through the helper, never named at a call site
        self.assertNotIn("samefile", Path(PF.__file__).read_text(encoding="utf-8").replace("`os.path.samefile`", "").replace("os.path.samefile", ""))

    def test_keep_dir_problems_asks_the_one_function_once_per_name_with_the_repository_and_the_target(self):
        names = ["DENSITY_STUDY_omega_r2.json", "DEV_COUNTS_F4.json"]
        with mock.patch.object(DC, "output_problem", wraps=DC.output_problem) as spy:
            self.assertEqual(PF.keep_dir_problems(self.root, self.keep, names), [])
        self.assertEqual([c.args for c in spy.call_args_list], [(self.root, self.keep / n) for n in names])

    def test_the_problems_name_the_file_and_all_refused_names_are_listed(self):
        for name in ("DENSITY_STUDY_omega_r2.json", "PAIRS_SUPPORT_AUDIT.json"):
            (self.keep / name).mkdir()
        problems = PF.keep_dir_problems(self.root, self.keep, list(REPRODUCED))
        self.assertEqual([p.split(":")[0] for p in problems], ["DENSITY_STUDY_omega_r2.json", "PAIRS_SUPPORT_AUDIT.json"])

    def test_the_target_folder_name_is_the_file_name_itself(self):
        self.assertIsNone(DC.output_problem(self.root, self.keep / "DENSITY_STUDY_omega_r2.json"))
        starter = Starter()
        self.reproduce(starter, ["DENSITY_STUDY_omega_r2.json"])
        self.assertEqual(self.folders(), ["DENSITY_STUDY_omega_r2.json"])

    def test_the_closure_of_the_tool_gained_the_development_counts_and_nothing_forbidden(self):
        from tests.test_v06_confirm_boundary import import_closure, project_modules
        from tests.test_v06_gate_boundary import forbidden_in

        closure = import_closure(project_modules(ROOT), ["audit.v06.prefreeze_check"])
        self.assertIn("audit.v06.devcounts", closure)
        self.assertEqual(forbidden_in(closure), [])
        for name in ("audit.v06.confirm.attempts", "audit.v06.confirm.t2", "audit.v06.confirm.run_v06", "audit.v06.gate.dryrun"):
            self.assertNotIn(name, closure)


# ------------------------------------------------------------------------------------------------ K7
class NoRepositoryWriteTests(KeepCase):
    def test_a_keep_run_leaves_the_fixture_repository_as_it_was_in_files_hashes_index_and_status(self):
        files, state, index = tree_state(self.root), git_state(self.root), (self.root / ".git" / "index").read_bytes()
        self.reproduce(Starter(), ["DEV_COUNTS_F4.json"])
        keep2 = self.tmp / "keep2"
        keep2.mkdir()
        PF.check_reproduce(self.root, ["DEV_COUNTS_F4.json"], self.tmp, Starter(code=2), keep_dir=keep2)
        self.assertEqual(tree_state(self.root), files)
        self.assertEqual(git_state(self.root), state)
        self.assertEqual((self.root / ".git" / "index").read_bytes(), index)

    def test_the_evidence_is_outside_the_repository(self):
        starter = Starter()
        self.reproduce(starter, ["DEV_COUNTS_F4.json"])
        for args, kwargs in starter.calls:
            for path in (args[3], args[4], kwargs["stdout_path"], kwargs["stderr_path"]):
                self.assertNotIn(self.root.resolve(), Path(path).resolve().parents)

    def test_the_command_with_keep_dir_without_reproduce_is_a_usage_error_and_runs_nothing(self):
        for argv in (["--status", "--keep-dir", str(self.keep)], ["--earlier", "--tracked", "--keep-dir", str(self.keep)], ["--provenance", "--keep-dir", str(self.keep)]):
            started = mock.Mock(return_value=[])
            err = io.StringIO()
            with mock.patch.object(PF, "run_checks", started), redirect_stderr(err), redirect_stdout(io.StringIO()):
                code = PF.main([*argv, "--repo", str(self.root)])
            self.assertEqual(code, 2, argv)
            self.assertIn("--keep-dir needs --reproduce", err.getvalue())
            started.assert_not_called()
        self.assertEqual(self.folders(), [])

    def test_the_command_in_all_checks_mode_passes_keep_dir_to_the_reproduction_only(self):
        calls = {}

        def make(name):
            def fake(*a, **kw):
                calls[name] = (a[1:], kw)
                return ([], []) if name == "tracked" else []

            return fake

        patches = {f"check_{n}": make(n) for n in PF.CHECKS}
        with mock.patch.multiple(PF, **patches), redirect_stdout(io.StringIO()):
            self.assertEqual(PF.main(["--only", "DEV_COUNTS_F4.json", "--keep-dir", str(self.keep), "--repo", str(self.root)]), 0)
        self.assertEqual(sorted(calls), sorted(PF.CHECKS))
        self.assertEqual(calls["reproduce"][0], (["DEV_COUNTS_F4.json"], None, PF.run_in_fresh_interpreter, str(self.keep)))
        self.assertNotIn(str(self.keep), repr([v for k, v in calls.items() if k != "reproduce"]))

    def test_a_bad_path_is_refused_before_any_check_even_in_all_checks_mode(self):
        started = mock.Mock(return_value=[])
        err = io.StringIO()
        with mock.patch.object(PF, "run_checks", started), redirect_stderr(err), redirect_stdout(io.StringIO()):
            code = PF.main(["--only", "DEV_COUNTS_F4.json", "--keep-dir", str(self.root / "tests"), "--repo", str(self.root)])
        self.assertEqual(code, 2)
        started.assert_not_called()
        self.assertIn("must be outside the repository", err.getvalue())

    def test_the_command_prints_the_absolute_resolved_path_of_the_folder_it_created_not_the_argument_as_given(self):
        relative = os.path.relpath(self.keep, Path.cwd()) if os.path.splitdrive(str(self.keep))[0] == os.path.splitdrive(str(Path.cwd()))[0] else str(self.keep / ".." / "keep")
        dotted = str(self.keep / ".." / "keep")
        for n, given in enumerate((dotted, relative)):
            keep = self.tmp / f"abs{n}"
            keep.mkdir()
            given = given.replace(self.keep.name, keep.name) if given != dotted else str(keep / ".." / keep.name)
            out = io.StringIO()
            with mock.patch.object(PF.run_checks, "__defaults__", (None, None, Starter(), print, None)), redirect_stdout(out):
                self.assertEqual(PF.main(["--reproduce", "--only", "DEV_COUNTS_F4.json", "--keep-dir", given, "--repo", str(self.root)]), 0)
            line = [l for l in out.getvalue().splitlines() if "is kept in" in l]
            self.assertEqual(line, [f"the evidence of the reproduction is kept in {keep.resolve() / 'DEV_COUNTS_F4.json'}"], given)
            self.assertTrue(Path(line[0].split("kept in ", 1)[1]).is_absolute())
            self.assertNotIn("..", line[0])

    def test_no_evidence_line_is_printed_without_keep_dir(self):
        out = io.StringIO()
        with mock.patch.object(PF, "check_reproduce", mock.Mock(return_value=[])), redirect_stdout(out):
            PF.main(["--reproduce", "--only", "DEV_COUNTS_F4.json", "--repo", str(self.root)])
        self.assertNotIn("evidence", out.getvalue())

    def test_the_only_list_decides_which_targets_are_checked_in_the_command(self):
        (self.keep / "PAIRS_SUPPORT_AUDIT.json").mkdir()  # exists, but is not selected
        started = mock.Mock(return_value=[])
        with mock.patch.object(PF, "run_checks", started), redirect_stdout(io.StringIO()):
            self.assertEqual(PF.main(["--reproduce", "--only", "DEV_COUNTS_F4.json", "--keep-dir", str(self.keep), "--repo", str(self.root)]), 0)
        started.assert_called_once()
        self.assertEqual(started.call_args.kwargs["keep_dir"], str(self.keep))

    def test_the_real_repository_is_not_changed_by_a_refused_command(self):
        before = real_state()
        with mock.patch.object(PF, "run_checks", mock.Mock(side_effect=AssertionError("started"))), redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(PF.main(["--reproduce", "--keep-dir", str(ROOT / "prereg" / "v06")]), 2)
            self.assertEqual(PF.main(["--status", "--keep-dir", str(self.keep)]), 2)
        self.assertEqual(real_state(), before)


# ------------------------------------------------------------------------------------------------ K8
class ComparisonUnchangedTests(KeepCase):
    CASES = [
        ("equal", {"a": 1, "b": [1, 2.5, "x", None, True]}, {"a": 1, "b": [1, 2.5, "x", None, True]}),
        ("int against float", {"a": 1}, {"a": 1.0}),
        ("float against int", {"a": 1.0}, {"a": 1}),
        ("bool against int", {"a": True}, {"a": 1}),
        ("int against bool", {"a": 0}, {"a": False}),
        ("missing key", {"a": 1}, {"a": 1, "b": 2}),
        ("extra key", {"a": 1, "b": 2}, {"a": 1}),
        ("list length", {"a": [1, 2]}, {"a": [1, 2, 3]}),
        ("only the runtime differs", {"a": 1, "runtime_seconds": 99.5}, {"a": 1, "runtime_seconds": 1.5}),
        ("the runtime has another type", {"a": 1, "runtime_seconds": "slow"}, {"a": 1, "runtime_seconds": 1.5}),
        ("runtime missing on one side", {"a": 1}, {"a": 1, "runtime_seconds": 1.5}),
        ("nested runtime_seconds", {"a": {"runtime_seconds": 2.0}, "runtime_seconds": 1.0}, {"a": {"runtime_seconds": 3.0}, "runtime_seconds": 1.0}),
        ("a similar name", {"runtime_seconds_total": 2.0}, {"runtime_seconds_total": 3.0}),
        ("a gap that is not a time", {"aggregate": {"pair_distance": {"second": 1.5}}}, {"aggregate": {"pair_distance": {"second": 2.5}}}),
        ("no tolerance", {"a": 0.1}, {"a": 0.1 + 1e-15}),
        ("nested value", {"a": {"b": {"c": 1}}}, {"a": {"b": {"c": 2}}}),
    ]

    def verdict(self, produced, committed, keep):
        put(self.root, f"{STUDY}/DEV_COUNTS_F4.json", json.dumps(committed) + "\n")
        folder = self.tmp / f"k{len(os.listdir(self.tmp))}"
        folder.mkdir()
        starter = Starter(document=produced)
        problems = PF.check_reproduce(self.root, ["DEV_COUNTS_F4.json"], self.tmp, starter, keep_dir=folder if keep else None)
        return [p.split(" (kept in ")[0] if keep else p for p in problems]

    def test_the_verdicts_with_and_without_keep_dir_are_the_same_in_every_case(self):
        for label, produced, committed in self.CASES:
            self.assertEqual(self.verdict(produced, committed, True), self.verdict(produced, committed, False), label)

    def test_the_verdicts_are_the_expected_ones(self):
        expected = {"equal": True, "int against float": False, "float against int": False, "bool against int": False, "int against bool": False, "missing key": False,
                    "extra key": False, "list length": False, "only the runtime differs": True, "the runtime has another type": True, "runtime missing on one side": True,
                    "nested runtime_seconds": False, "a similar name": False, "a gap that is not a time": False, "no tolerance": False, "nested value": False}
        for label, produced, committed in self.CASES:
            for keep in (False, True):
                self.assertEqual(self.verdict(produced, committed, keep) == [], expected[label], (label, keep))

    def test_the_first_difference_path_is_the_same_in_both_modes(self):
        for keep in (False, True):
            problems = self.verdict({"a": {"b": [1, 2]}}, {"a": {"b": [1, 3]}}, keep)
            self.assertEqual(problems, ["DEV_COUNTS_F4.json: the rerun differs from the committed file (first difference at /a/b[1])"])

    def test_the_two_modes_call_the_same_comparison_function(self):
        with mock.patch.object(PF, "compare_documents", wraps=PF.compare_documents) as spy:
            self.verdict({"a": 1}, {"a": 1}, False)
            self.verdict({"a": 1}, {"a": 1}, True)
        self.assertEqual(spy.call_count, 2)
        self.assertEqual(spy.call_args_list[0].args, spy.call_args_list[1].args)
        self.assertEqual(spy.call_args_list[0].args[2], (("runtime_seconds",),))


# ------------------------------------------------------------------------------------------------ R3: unbuffered stdout in the keep mode only
def old_env(repo) -> dict:
    """The environment of the child as `run_in_fresh_interpreter` built it before `--keep-dir`."""
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONSTARTUP", "PYTHONHOME")}
    env.update({"PYTHONPATH": str(Path(repo).resolve()), "PYTHONDONTWRITEBYTECODE": "1"})
    return env


class UnbufferedStdoutTests(KeepCase):
    HANG = "import time\nprint('line before hang')\ntime.sleep(60)\n"  # no flush: the line sits in the child's own buffer

    def setUp(self):
        super().setUp()
        put(self.root, "audit/fxhang.py", self.HANG)

    def fixture(self, module):
        return tuple((name, module, ("x",), (("runtime_seconds",),)) for name in REPRODUCED)

    def test_a_line_printed_without_flush_before_a_hang_is_in_stdout_txt_after_the_timeout(self):
        with mock.patch.object(PF, "REPRODUCED", self.fixture("audit.fxhang")), mock.patch.object(PF, "TIMEOUT", 3):
            problems = PF.check_reproduce(self.root, ["DEV_COUNTS_F4.json"], self.tmp, PF.run_in_fresh_interpreter, keep_dir=self.keep)
        self.assertEqual(len(problems), 1)
        self.assertIn("did not finish within 3 s", problems[0])
        self.assertEqual((self.keep / "DEV_COUNTS_F4.json" / "stdout.txt").read_bytes().decode().strip(), "line before hang")

    def test_control_the_same_child_without_unbuffered_loses_the_line_so_the_test_above_is_not_empty(self):
        env = {k: v for k, v in old_env(self.root).items() if k != "PYTHONUNBUFFERED"}
        target = self.tmp / "control_stdout.txt"
        with open(target, "xb") as handle:
            with self.assertRaises(subprocess.TimeoutExpired):
                subprocess.run([sys.executable, "-B", "-m", "audit.fxhang"], cwd=self.tmp, env=env, stdout=handle, stderr=subprocess.DEVNULL, timeout=3)
        self.assertEqual(target.read_bytes(), b"")  # killed with the line still in the child's buffer

    def test_the_environment_of_the_keep_call_has_unbuffered_and_that_of_the_other_call_is_the_old_one_exactly(self):
        seen = []

        def spy(argv, **kw):
            seen.append(kw["env"])
            return SimpleNamespace(returncode=0, stderr="")

        folder = self.tmp / "envfolder"
        folder.mkdir()
        for unbuffered in (None, "0"):
            with mock.patch.dict(os.environ, {}, clear=False):
                if unbuffered is None:
                    os.environ.pop("PYTHONUNBUFFERED", None)
                else:
                    os.environ["PYTHONUNBUFFERED"] = unbuffered
                expected = old_env(self.root)
                with mock.patch.object(PF.subprocess, "run", spy):
                    PF.run_in_fresh_interpreter(self.root, "audit.fxhang", (), folder / "o.json", folder)
                    PF.run_in_fresh_interpreter(self.root, "audit.fxhang", (), folder / "o.json", folder, stdout_path=folder / f"so{unbuffered}",
                                                stderr_path=folder / f"se{unbuffered}")
            plain, keep = seen[-2], seen[-1]
            self.assertEqual(plain, expected)  # no key added
            self.assertEqual(("PYTHONUNBUFFERED" in plain), unbuffered is not None)
            self.assertEqual(keep, {**expected, "PYTHONUNBUFFERED": "1"})

    def test_the_environment_of_this_process_is_the_same_before_and_after_in_both_modes(self):
        folder = self.tmp / "envfolder2"
        folder.mkdir()
        put(self.root, "audit/fxquick.py", "import json, sys\njson.dump({}, open(sys.argv[sys.argv.index('--out') + 1], 'w'))\n")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PYTHONUNBUFFERED", None)
            before = dict(os.environ)
            PF.run_in_fresh_interpreter(self.root, "audit.fxquick", (), folder / "a.json", folder)
            PF.run_in_fresh_interpreter(self.root, "audit.fxquick", (), folder / "b.json", folder, stdout_path=folder / "so", stderr_path=folder / "se")
            self.assertEqual(dict(os.environ), before)
            self.assertNotIn("PYTHONUNBUFFERED", os.environ)

    def test_the_child_in_the_keep_mode_really_runs_unbuffered(self):
        put(self.root, "audit/fxflag.py", "import sys\nprint(sys.stdout.write_through, file=sys.stderr)\n")
        folder = self.tmp / "flagfolder"
        folder.mkdir()
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PYTHONUNBUFFERED", None)
            _, err_keep = PF.run_in_fresh_interpreter(self.root, "audit.fxflag", (), folder / "o.json", folder, stdout_path=folder / "so", stderr_path=folder / "se")
            _, err_plain = PF.run_in_fresh_interpreter(self.root, "audit.fxflag", (), folder / "o2.json", folder)
        self.assertEqual((err_keep.strip(), err_plain.strip()), ("True", "False"))


# ------------------------------------------------------------------------------------------------ R4: errors, not problems, and stop
class StopOnErrorTests(KeepCase):
    def test_a_keep_folder_that_cannot_be_resolved_is_an_os_error_with_the_absolute_path_and_the_cause(self):
        missing = self.tmp / "gone" / "keep"
        starter = Starter()
        with mock.patch.object(PF, "keep_dir_problems", return_value=[]), self.assertRaises(OSError) as ctx:
            PF.check_reproduce(self.root, ["DEV_COUNTS_F4.json"], self.tmp, starter, keep_dir=missing)
        self.assertIn(str(missing.absolute()), str(ctx.exception))
        self.assertIn("cannot be resolved", str(ctx.exception))
        self.assertIsInstance(ctx.exception.__cause__, OSError)
        self.assertEqual(starter.calls, [])

    def test_the_second_check_refusing_is_a_value_error_with_the_name(self):
        (self.keep / "DEV_COUNTS_F4.json").mkdir()
        with mock.patch.object(PF, "keep_dir_problems", return_value=[]), self.assertRaises(ValueError) as ctx:
            self.reproduce(Starter(), ["DEV_COUNTS_F4.json"])
        self.assertTrue(str(ctx.exception).startswith("DEV_COUNTS_F4.json: "))

    def test_mkdir_failing_is_an_os_error_with_the_folder_path_whatever_the_cause(self):
        for cause in (FileExistsError("x"), PermissionError("denied"), OSError("odd")):
            with mock.patch.object(PF, "_output_problem", return_value=lambda repo, path: None), mock.patch.object(PF.os, "mkdir", side_effect=cause), \
                    self.assertRaises(OSError) as ctx:
                self.reproduce(Starter(), ["DEV_COUNTS_F4.json"])
            self.assertIs(ctx.exception.__cause__, cause)
            self.assertIn(f"the target folder cannot be created ({type(cause).__name__})", str(ctx.exception))
            self.assertIn(str((self.keep / "DEV_COUNTS_F4.json").resolve()), str(ctx.exception))
            self.assertEqual(self.folders(), [])

    def test_an_error_on_the_one_file_stops_the_command_and_nothing_is_opened_or_touched(self):
        target = self.keep / "DENSITY_STUDY_omega_r2.json"
        target.mkdir()
        (target / "sentinel.txt").write_text("keep me", encoding="utf-8")
        starter = Starter()
        with mock.patch.object(PF, "keep_dir_problems", return_value=[]), self.assertRaises(ValueError):
            self.reproduce(starter, ["DENSITY_STUDY_omega_r2.json"])
        self.assertEqual(starter.calls, [])
        self.assertEqual(self.folders(), ["DENSITY_STUDY_omega_r2.json"])
        self.assertEqual([p.name for p in target.iterdir()], ["sentinel.txt"])
        self.assertEqual((target / "sentinel.txt").read_text(encoding="utf-8"), "keep me")

    def test_the_command_catches_the_cases_exits_2_says_cannot_check_and_does_not_continue(self):
        existing = self.keep / "DENSITY_STUDY_omega_r2.json"
        existing.mkdir()
        (existing / "sentinel.txt").write_text("keep me", encoding="utf-8")
        starter = Starter()
        for expected, extra in (("ValueError", []), ("OSError", [("_output_problem", lambda: (lambda r, p: None))])):
            err = io.StringIO()
            with mock.patch.object(PF, "keep_dir_problems", return_value=[]), mock.patch.object(PF.run_checks, "__defaults__", (None, None, starter, print, None)), \
                    redirect_stderr(err), redirect_stdout(io.StringIO()):
                patches = [mock.patch.object(PF, name, value) for name, value in extra]
                for patch in patches:
                    patch.start()
                try:
                    code = PF.main(["--reproduce", "--only", "DENSITY_STUDY_omega_r2.json", "--keep-dir", str(self.keep), "--repo", str(self.root)])
                finally:
                    for patch in patches:
                        patch.stop()
            self.assertEqual(code, 2, expected)
            self.assertIn(f"cannot check: {expected}: ", err.getvalue())
            self.assertIn("no evidence folder was created by this run", err.getvalue())  # the existing folder is not this run's evidence
            self.assertNotIn("kept in", err.getvalue())
        self.assertEqual(starter.calls, [])
        self.assertEqual(self.folders(), ["DENSITY_STUDY_omega_r2.json"])
        self.assertEqual((existing / "sentinel.txt").read_text(encoding="utf-8"), "keep me")


# ------------------------------------------------------------------------------------------------ R5: the development counts are loaded when needed
DRIVER_IMPORT = r"""
import json, sys
sys.path.insert(0, {root!r})
import audit.v06.prefreeze_check as PF
names = ("audit.v06.devcounts", "audit.v06.gate.common", "audit.v06.confirm.structure")
before = [m for m in names if m in sys.modules]
import tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as folder:
    problems = PF.keep_dir_problems(Path({root!r}), Path(folder), ["DEV_COUNTS_F4.json"])
after = [m for m in names if m in sys.modules]
print(json.dumps({{"before": before, "after": after, "problems": problems}}))
"""


class LazyDevcountsTests(KeepCase):
    def driver(self):
        res = subprocess.run([sys.executable, "-B", "-c", DRIVER_IMPORT.format(root=str(ROOT))], capture_output=True, text=True, cwd=str(self.tmp))
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout.strip().splitlines()[-1])

    def test_importing_the_tool_does_not_load_the_development_counts_the_gate_common_or_the_structure_module(self):
        self.assertEqual(self.driver()["before"], [])

    def test_the_path_check_loads_them_and_uses_the_function_of_the_development_counts(self):
        out = self.driver()
        self.assertEqual(out["after"], ["audit.v06.devcounts", "audit.v06.gate.common", "audit.v06.confirm.structure"])
        self.assertEqual(out["problems"], [])
        with mock.patch.object(DC, "output_problem", wraps=DC.output_problem) as spy:
            PF.keep_dir_problems(self.root, self.keep, ["DEV_COUNTS_F4.json", "DENSITY_STUDY_omega_r2.json"])
            (self.keep / "FOLD_STUDY_train.json").mkdir()
            with mock.patch.object(PF, "keep_dir_problems", return_value=[]), self.assertRaises(ValueError):
                self.reproduce(Starter(), ["FOLD_STUDY_train.json"])  # the second check, in `_rerun_and_keep`
        self.assertEqual(spy.call_count, 3)

    def test_there_is_no_module_level_import_of_the_development_counts_and_the_one_import_is_in_the_helper(self):
        tree = ast.parse(Path(PF.__file__).read_text(encoding="utf-8"))
        top = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
        self.assertEqual([ast.unparse(n) for n in top if "devcounts" in ast.unparse(n)], [])
        inside = [fn.name for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef) for n in ast.walk(fn)
                  if isinstance(n, ast.ImportFrom) and n.module == "audit.v06" and any(a.name == "devcounts" for a in n.names)]
        self.assertEqual(inside, ["_output_problem"])


# ------------------------------------------------------------------------------------------------ R6: the stderr tail, one decoding in both modes
class StderrTailTests(KeepCase):
    CHILD = "import sys\nsys.stderr.buffer.write('caf\\u00e9\\r\\nsecond line\\r\\nthird\\rfourth\\r\\n'.encode(sys.stderr.encoding))\nsys.stderr.flush()\nraise SystemExit(3)\n"

    def setUp(self):
        super().setUp()
        put(self.root, "audit/fxerr.py", self.CHILD)

    def failing_messages(self):
        fixture = tuple((name, "audit.fxerr", ("x",), (("runtime_seconds",),)) for name in REPRODUCED)
        with mock.patch.object(PF, "REPRODUCED", fixture):
            plain = PF.check_reproduce(self.root, ["DEV_COUNTS_F4.json"], self.tmp, PF.run_in_fresh_interpreter)
            keep = PF.check_reproduce(self.root, ["DEV_COUNTS_F4.json"], self.tmp, PF.run_in_fresh_interpreter, keep_dir=self.keep)
        pick = lambda items: [m for m in items if m.startswith("DEV_COUNTS_F4.json: the rerun failed")]
        return pick(plain), pick(keep)

    def test_the_same_failing_real_child_gives_the_same_message_in_both_modes_apart_from_where_the_evidence_is(self):
        plain, keep = self.failing_messages()
        self.assertEqual(len(plain), 1)
        self.assertEqual(len(keep), 1)
        self.assertTrue(keep[0].endswith(f" (kept in {(self.keep / 'DEV_COUNTS_F4.json').resolve()})"))
        self.assertEqual(keep[0].rsplit(" (kept in ", 1)[0], plain[0])
        self.assertIn("café\nsecond line\nthird\nfourth", plain[0])  # the accent survived and the line ends are all LF
        self.assertNotIn("\r", plain[0])

    def test_the_returned_stderr_of_the_two_modes_is_identical_text(self):
        folder = self.tmp / "tailfolder"
        folder.mkdir()
        _, plain = PF.run_in_fresh_interpreter(self.root, "audit.fxerr", (), folder / "o.json", folder)
        _, keep = PF.run_in_fresh_interpreter(self.root, "audit.fxerr", (), folder / "o2.json", folder, stdout_path=folder / "so", stderr_path=folder / "se")
        self.assertEqual(keep, plain)
        self.assertEqual(keep, "café\nsecond line\nthird\nfourth\n")

    def test_the_encoding_is_the_default_text_encoding_of_the_interpreter_which_is_what_text_mode_uses(self):
        encoding = io.TextIOWrapper(io.BytesIO()).encoding
        res = subprocess.run([sys.executable, "-c", "import sys; sys.stderr.buffer.write('\\u00e9'.encode(sys.stderr.encoding))"], capture_output=True, text=True)
        self.assertEqual(res.stderr, "é")  # `text=True` decoded the child's bytes to the accent: with the same default encoding
        self.assertEqual(res.stderr.encode(encoding), "é".encode(encoding))

    def test_bytes_that_cannot_be_decoded_are_replaced_in_the_keep_mode(self):
        put(self.root, "audit/fxbytes.py", "import sys\nsys.stderr.buffer.write(b'bad \\x81\\xfe\\xff bytes\\n')\nsys.stderr.flush()\nraise SystemExit(4)\n")
        folder = self.tmp / "badfolder"
        folder.mkdir()
        code, err = PF.run_in_fresh_interpreter(self.root, "audit.fxbytes", (), folder / "o.json", folder, stdout_path=folder / "so", stderr_path=folder / "se")
        self.assertEqual(code, 4)
        self.assertTrue(err.startswith("bad ") and err.endswith(" bytes\n"))

    def test_in_utf8_mode_both_modes_decode_as_utf8_and_agree(self):
        driver = textwrap.dedent("""
            import io, json, sys
            sys.path.insert(0, {root!r})
            from pathlib import Path
            from unittest import mock
            from audit.v06 import prefreeze_check as PF
            fixture = tuple((n, "audit.fxerr", ("x",), (("runtime_seconds",),)) for n in {names!r})
            with mock.patch.object(PF, "REPRODUCED", fixture):
                plain = PF.check_reproduce(Path({repo!r}), ["DEV_COUNTS_F4.json"], None, PF.run_in_fresh_interpreter)
                keep = PF.check_reproduce(Path({repo!r}), ["DEV_COUNTS_F4.json"], None, PF.run_in_fresh_interpreter, keep_dir=Path({keep!r}))
            pick = lambda items: [m for m in items if m.startswith("DEV_COUNTS_F4.json: the rerun failed")]
            print(json.dumps({{"plain": pick(plain), "keep": pick(keep), "encoding": io.TextIOWrapper(io.BytesIO()).encoding}}))
        """).format(root=str(ROOT), names=tuple(REPRODUCED), repo=str(self.root), keep=str(self.keep))
        env = {**os.environ, "PYTHONUTF8": "1"}
        res = subprocess.run([sys.executable, "-B", "-c", driver], capture_output=True, text=True, env=env, cwd=str(self.tmp), encoding="utf-8")
        self.assertEqual(res.returncode, 0, res.stderr)
        out = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertEqual(out["encoding"].lower().replace("-", ""), "utf8")
        self.assertEqual(len(out["plain"]), 1)
        self.assertEqual(out["keep"][0].rsplit(" (kept in ", 1)[0], out["plain"][0])
        self.assertIn("café\nsecond line", out["plain"][0])


# ------------------------------------------------------------------------------------------------ R7 and F-3: the classes of outcome
class OutcomeCase(KeepCase):
    def run_main(self, starter, keep: bool, only=("DEV_COUNTS_F4.json",)):
        out, err = io.StringIO(), io.StringIO()
        argv = ["--reproduce", "--only", *only, "--repo", str(self.root)] + (["--keep-dir", str(self.keep)] if keep else [])
        with mock.patch.object(PF.run_checks, "__defaults__", (None, None, starter, print, None)), redirect_stdout(out), redirect_stderr(err):
            try:
                code = PF.main(argv)
            except BaseException as exc:
                return exc, out.getvalue(), err.getvalue()
        return code, out.getvalue(), err.getvalue()

    def kept_line(self, name="DEV_COUNTS_F4.json"):
        return f"the evidence of the reproduction is kept in {self.keep.resolve() / name}"

    NONE_LINE = "no evidence folder was created by this run"




class EvidenceLineTests(OutcomeCase):
    """R7 as corrected by G-2: the line names the folder THIS run created, or says that it created none."""

    def test_a_caught_os_or_value_error_after_the_folder_was_made_prints_cannot_check_and_the_folder_on_stderr_and_exits_2(self):
        for exc in (OSError("io trouble"), ValueError("bad value")):
            keep_dir = self.tmp / f"k{type(exc).__name__}"
            keep_dir.mkdir()
            self.keep = keep_dir
            code, out, err = self.run_main(Starter(raises=exc, partial="progress"), True)
            self.assertEqual(code, 2)
            self.assertIn(f"cannot check: {type(exc).__name__}: {exc}", err)
            self.assertIn(self.kept_line(), err.splitlines())
            self.assertNotIn("evidence", out)
            self.assertEqual((keep_dir / "DEV_COUNTS_F4.json" / "stdout.txt").read_text(encoding="utf-8"), "progress")

    def test_any_other_exception_after_the_folder_was_made_writes_the_folder_to_stderr_first_and_then_propagates_unchanged(self):
        for exc in (RuntimeError("odd"), KeyboardInterrupt(), SystemExit(7), MemoryError("full")):
            keep_dir = self.tmp / f"k{type(exc).__name__}"
            keep_dir.mkdir()
            self.keep = keep_dir
            raised, out, err = self.run_main(Starter(raises=exc, partial="so far"), True)
            self.assertIs(raised, exc)  # the very exception, not a wrapper
            self.assertIn(self.kept_line(), err.splitlines())
            self.assertNotIn("PRE-FREEZE CHECK", out)
            self.assertEqual((keep_dir / "DEV_COUNTS_F4.json" / "stdout.txt").read_text(encoding="utf-8"), "so far")

    def test_without_keep_dir_main_is_as_before_no_evidence_line_in_any_class(self):
        for exc in (OSError("io"), ValueError("v")):
            code, out, err = self.run_main(Starter(raises=exc), False)
            self.assertEqual(code, 2)
            self.assertIn(f"cannot check: {type(exc).__name__}: {exc}", err)
            self.assertNotIn("evidence", err + out)
        for exc in (RuntimeError("odd"), KeyboardInterrupt()):
            raised, out, err = self.run_main(Starter(raises=exc), False)
            self.assertIs(raised, exc)
            self.assertNotIn("evidence", err + out)
        code, out, err = self.run_main(Starter(), False)
        self.assertEqual(code, 0)
        self.assertNotIn("evidence", err + out)

    def test_the_folder_is_absolute_even_for_a_dotted_keep_dir(self):
        dotted = self.keep / ".." / "keep"
        err = io.StringIO()
        with mock.patch.object(PF.run_checks, "__defaults__", (None, None, Starter(raises=OSError("x")), print, None)), redirect_stdout(io.StringIO()), redirect_stderr(err):
            PF.main(["--reproduce", "--only", "DEV_COUNTS_F4.json", "--keep-dir", str(dotted), "--repo", str(self.root)])
        self.assertIn(self.kept_line(), err.getvalue().splitlines())

    def test_a_success_and_a_problem_print_the_folder_of_this_run_on_stdout(self):
        for label, starter, code in (("ok", Starter(), 0), ("diff", Starter(document={"a": 2, "runtime_seconds": 1.0}), 1), ("timeout", Starter(raises=subprocess.TimeoutExpired("x", 1)), 1)):
            self.keep = self.tmp / f"k_{label}"
            self.keep.mkdir()
            got, out, err = self.run_main(starter, True)
            self.assertEqual(got, code, label)
            self.assertIn(self.kept_line(), out.splitlines())
            self.assertNotIn("evidence", err)
            self.assertNotIn(self.NONE_LINE, out)

    def test_the_helper_names_only_what_was_created_and_the_line_is_absolute(self):
        self.assertEqual(PF.evidence_line([]), self.NONE_LINE)
        self.assertEqual(PF.evidence_line(None), self.NONE_LINE)
        folder = self.keep / ".." / "keep" / "DEV_COUNTS_F4.json"
        self.assertEqual(PF.evidence_line([folder]), f"the evidence of the reproduction is kept in {folder.resolve()}")


class NoFolderCreatedTests(OutcomeCase):
    """G-2: when this run created no folder the line says so, and a folder that was there before is never shown as this run's evidence."""

    def command(self, argv, patches=()):
        out, err = io.StringIO(), io.StringIO()
        started = []
        for patch in patches:
            started.append(patch)
            patch.start()
        try:
            with mock.patch.object(PF.run_checks, "__defaults__", (None, None, Starter(), print, None)), redirect_stdout(out), redirect_stderr(err):
                try:
                    code = PF.main(argv)
                except BaseException as exc:
                    code = exc
        finally:
            for patch in started:
                patch.stop()
        return code, out.getvalue(), err.getvalue()

    def assert_none(self, text):
        self.assertIn(self.NONE_LINE, text.splitlines())
        self.assertNotIn("is kept in", text)

    def argv(self, name="DEV_COUNTS_F4.json"):
        return ["--reproduce", "--only", name, "--keep-dir", str(self.keep), "--repo", str(self.root)]

    def test_an_unknown_name_is_refused_before_the_run_and_through_the_api_it_made_no_folder(self):
        code, out, err = self.command(self.argv("nothing.json"))
        self.assertEqual(code, 2)
        self.assertIn("--keep-dir: not a reproduced file: nothing.json", err)
        self.assertNotIn("evidence", err + out)  # refused before the run: there is no run to report on
        self.assertEqual(self.folders(), [])
        created = []
        with self.assertRaises(ValueError):
            PF.check_reproduce(self.root, ["nothing.json"], self.tmp, Starter(), keep_dir=self.keep, created=created)
        self.assertEqual((created, self.folders()), ([], []))

    def test_a_mkdir_permission_error_is_cannot_check_and_no_folder(self):
        code, out, err = self.command(self.argv(), [mock.patch.object(PF.os, "mkdir", side_effect=PermissionError("denied"))])
        self.assertEqual(code, 2)
        self.assertIn("cannot check: OSError: ", err)
        self.assert_none(err)
        self.assertEqual(self.folders(), [])

    def test_a_keyboard_interrupt_in_the_gate_in_all_checks_mode_says_no_folder_and_propagates(self):
        interrupt = KeyboardInterrupt()
        code, out, err = self.command(["--only", "DEV_COUNTS_F4.json", "--keep-dir", str(self.keep), "--repo", str(self.root)],
                                      [mock.patch.object(PF, "check_gate", side_effect=interrupt)])
        self.assertIs(code, interrupt)
        self.assert_none(err)
        self.assertEqual(self.folders(), [])

    def test_a_missing_committed_file_is_a_problem_exit_1_and_stdout_says_no_folder(self):
        (self.root / STUDY / "DEV_COUNTS_F4.json").unlink()
        code, out, err = self.command(self.argv())
        self.assertEqual(code, 1)
        self.assertIn("the selected file is missing", out)
        self.assert_none(out)
        self.assertEqual(self.folders(), [])

    def test_the_second_check_refusing_a_folder_of_an_earlier_run_does_not_show_it_as_this_runs(self):
        earlier = self.keep / "DEV_COUNTS_F4.json"
        earlier.mkdir()
        (earlier / "stdout.txt").write_text("evidence of an earlier run", encoding="utf-8")
        code, out, err = self.command(self.argv(), [mock.patch.object(PF, "keep_dir_problems", return_value=[])])  # the first check passed; the target appeared afterwards
        self.assertEqual(code, 2)
        self.assertIn("cannot check: ValueError: DEV_COUNTS_F4.json: ", err)
        self.assert_none(err)
        self.assertNotIn(str(earlier.resolve()), err + out)
        self.assertEqual((earlier / "stdout.txt").read_text(encoding="utf-8"), "evidence of an earlier run")

    def test_a_second_run_into_the_same_folder_is_refused_before_it_starts_and_reports_no_evidence_of_its_own(self):
        self.assertEqual(self.command(self.argv())[0], 0)
        before = tree_state(self.keep)
        code, out, err = self.command(self.argv())
        self.assertEqual(code, 2)
        self.assertIn("cannot keep the evidence", err)
        self.assertNotIn("is kept in", err + out)
        self.assertEqual(tree_state(self.keep), before)

    def test_the_created_list_is_filled_when_mkdir_has_succeeded_and_not_before(self):
        created = []
        with mock.patch.object(PF.os, "mkdir", side_effect=PermissionError("denied")), self.assertRaises(OSError):
            PF.check_reproduce(self.root, ["DEV_COUNTS_F4.json"], self.tmp, Starter(), keep_dir=self.keep, created=created)
        self.assertEqual(created, [])
        boom = Starter(raises=RuntimeError("after the folder"))
        with self.assertRaises(RuntimeError):
            PF.check_reproduce(self.root, ["DEV_COUNTS_F4.json"], self.tmp, boom, keep_dir=self.keep, created=created)
        self.assertEqual(created, [(self.keep / "DEV_COUNTS_F4.json").resolve()])

    def test_the_signatures_stay_backward_compatible_and_created_is_keyword_only(self):
        import inspect

        run_checks = inspect.signature(PF.run_checks).parameters
        self.assertEqual(list(run_checks)[:7], ["repo", "selected", "only", "tmp_root", "starter", "log", "keep_dir"])
        self.assertEqual(run_checks["created"].kind, inspect.Parameter.KEYWORD_ONLY)
        self.assertIsNone(run_checks["created"].default)
        reproduce = inspect.signature(PF.check_reproduce).parameters
        self.assertEqual(list(reproduce)[:5], ["repo", "only", "tmp_root", "starter", "keep_dir"])
        self.assertEqual(reproduce["created"].kind, inspect.Parameter.KEYWORD_ONLY)
        self.assertEqual(len(PF.run_checks.__defaults__), 5)  # the positional defaults are those of before


class OutcomeClassTests(OutcomeCase):
    """F-3: the present behaviour is kept, class by class and in both modes. Caught OSError and ValueError: a message and exit 2. Any other exception propagates: an
    `Exception` as a traceback and the interpreter's exit status 1; a `KeyboardInterrupt` as a traceback and the interpreter's interrupt status (0xC000013A on Windows);
    a `SystemExit(n)` without a traceback and with status n (for an integer n; `SystemExit(None)` gives 0). A rerun that differs: exit 1 and "PRE-FREEZE CHECK FAILED".
    A timeout: a problem, exit 1."""

    DRIVER = textwrap.dedent("""
        import sys
        sys.path.insert(0, {root!r})
        from unittest import mock
        from audit.v06 import prefreeze_check as PF
        def starter(repo, module, args, out, cwd, stdout_path=None, stderr_path=None):
            raise {exc}
        with mock.patch.object(PF.run_checks, "__defaults__", (None, None, starter, print, None)), mock.patch.object(PF, "VOID", ((PF.VOID[0][0], {sha!r}),)), mock.patch.object(PF, "PINNED", {pinned!r}):
            sys.exit(PF.main({argv!r}))
    """)

    def process(self, exc: str, keep: bool):
        argv = ["--reproduce", "--only", "DEV_COUNTS_F4.json", "--repo", str(self.root)] + (["--keep-dir", str(self.keep)] if keep else [])
        driver = self.DRIVER.format(root=str(ROOT), exc=exc, argv=argv, sha=VOID_SHA, pinned=PINNED_ROW)
        return subprocess.run([sys.executable, "-B", "-c", driver], capture_output=True, text=True, cwd=str(self.tmp))

    def fresh_keep(self, label):
        keep_dir = self.tmp / f"keep_{label}"
        keep_dir.mkdir()
        self.keep = keep_dir
        return keep_dir

    def test_caught_os_and_value_errors_are_cannot_check_exit_2_in_both_modes(self):
        for keep in (False, True):
            for exc in (OSError("io"), ValueError("val")):
                self.fresh_keep(f"{keep}{type(exc).__name__}")
                code, out, err = self.run_main(Starter(raises=exc), keep)
                self.assertEqual(code, 2, (keep, exc))
                self.assertIn("cannot check: " + type(exc).__name__, err)

    def test_other_unexpected_exceptions_are_a_traceback_and_exit_status_1_in_both_modes_at_process_level(self):
        for keep in (False, True):
            self.fresh_keep(f"rt{keep}")
            res = self.process("RuntimeError('odd failure')", keep)
            self.assertEqual(res.returncode, 1, (keep, res.stderr))
            self.assertIn("Traceback", res.stderr)
            self.assertIn("RuntimeError: odd failure", res.stderr)
            self.assertEqual("the evidence of the reproduction is kept in" in res.stderr, keep)
            if keep:
                self.assertLess(res.stderr.index("the evidence of the reproduction"), res.stderr.index("Traceback"))  # the line comes first, the traceback is intact
            self.assertNotIn("PRE-FREEZE CHECK", res.stdout)
            self.assertNotIn("cannot check", res.stderr)

    def test_a_keyboard_interrupt_ends_the_process_with_its_own_status_in_both_modes(self):
        for keep in (False, True):
            self.fresh_keep(f"ki{keep}")
            res = self.process("KeyboardInterrupt()", keep)
            self.assertNotIn(res.returncode, (0, 1, 2), (keep, res.returncode))  # the interpreter's own status for an interrupt (a signal or a console-control code)
            self.assertIn("KeyboardInterrupt", res.stderr)
            self.assertEqual("the evidence of the reproduction is kept in" in res.stderr, keep)

    def test_a_keyboard_interrupt_has_the_windows_console_status_there(self):
        if os.name != "nt":
            self.skipTest("the console-control status is Windows'")
        self.fresh_keep("ki_nt")
        res = self.process("KeyboardInterrupt()", True)
        self.assertEqual(res.returncode & 0xFFFFFFFF, 0xC000013A)
        self.assertIn("Traceback", res.stderr)

    def test_a_system_exit_n_ends_the_process_with_status_n_and_no_traceback_in_both_modes(self):
        for keep in (False, True):
            for expression, status in (("SystemExit(7)", 7), ("SystemExit(None)", 0), ("SystemExit(0)", 0)):
                self.fresh_keep(f"se{keep}{status}{expression[11:12]}")
                res = self.process(expression, keep)
                self.assertEqual(res.returncode, status, (keep, expression, res.stderr))
                self.assertNotIn("Traceback", res.stderr)
                self.assertEqual("the evidence of the reproduction is kept in" in res.stderr, keep)

    def test_a_different_result_is_exit_1_and_pre_freeze_check_failed_in_both_modes(self):
        for keep in (False, True):
            self.fresh_keep(f"diff{keep}")
            code, out, err = self.run_main(Starter(document={"a": 2, "runtime_seconds": 1.0}), keep)
            self.assertEqual(code, 1, keep)
            self.assertIn("PRE-FREEZE CHECK FAILED", out)
            self.assertIn("the rerun differs from the committed file", out)

    def test_an_equal_result_is_exit_0_and_ok_in_both_modes(self):
        for keep in (False, True):
            self.fresh_keep(f"ok{keep}")
            code, out, err = self.run_main(Starter(), keep)
            self.assertEqual(code, 0, keep)
            self.assertIn("PRE-FREEZE CHECK OK", out)

    def test_a_timeout_is_a_problem_exit_1_in_both_modes(self):
        for keep in (False, True):
            self.fresh_keep(f"to{keep}")
            code, out, err = self.run_main(Starter(raises=subprocess.TimeoutExpired("x", 1), partial="so far"), keep, only=("DENSITY_STUDY_omega_r2.json",))
            self.assertEqual(code, 1, keep)
            self.assertIn("did not finish within", out)
            self.assertIn("PRE-FREEZE CHECK FAILED", out)
            self.assertEqual("(kept in " in out, keep)

    def test_without_keep_dir_the_next_file_after_a_timeout_is_still_tried_through_the_command(self):
        calls = []

        def starter(repo, module, args, out, cwd, stdout_path=None, stderr_path=None):
            calls.append(args[0])
            if args[0] == "density":
                raise subprocess.TimeoutExpired("x", 1)
            out.write_text(json.dumps({"a": 1, "runtime_seconds": 2.0}), encoding="utf-8")
            return 0, ""

        code, out, err = self.run_main(starter, False, only=("DENSITY_STUDY_omega_r2.json", "FOLD_STUDY_train.json"))
        self.assertEqual(code, 1)
        self.assertIn("did not finish within", out)
        self.assertEqual(calls, ["density", "folds"])

    def test_with_keep_dir_every_exception_class_propagates_and_the_evidence_of_the_one_file_stays(self):
        for exc in (OSError("io"), ValueError("v"), RuntimeError("r"), KeyboardInterrupt()):
            keep_dir = self.fresh_keep(f"stop{type(exc).__name__}")
            starter = Starter(raises=exc, partial="so far")
            with self.assertRaises(type(exc)):
                PF.check_reproduce(self.root, ["DENSITY_STUDY_omega_r2.json"], self.tmp, starter, keep_dir=keep_dir)
            self.assertEqual(len(starter.calls), 1, type(exc).__name__)
            self.assertEqual(sorted(p.name for p in keep_dir.iterdir()), ["DENSITY_STUDY_omega_r2.json"])
            self.assertEqual((keep_dir / "DENSITY_STUDY_omega_r2.json" / "stdout.txt").read_text(encoding="utf-8"), "so far")

    def test_the_same_classes_through_the_command_in_the_keep_mode_keep_the_evidence_and_the_exit_class(self):
        for exc, caught in ((OSError("io"), True), (ValueError("v"), True), (RuntimeError("r"), False), (KeyboardInterrupt(), False)):
            keep_dir = self.fresh_keep(f"cmd{type(exc).__name__}")
            starter = Starter(raises=exc)
            code, out, err = self.run_main(starter, True, only=("DENSITY_STUDY_omega_r2.json",))
            self.assertEqual(len(starter.calls), 1, type(exc).__name__)
            self.assertEqual([p.name for p in keep_dir.iterdir()], ["DENSITY_STUDY_omega_r2.json"])
            if caught:
                self.assertEqual(code, 2)
            else:
                self.assertIs(code, exc)




# ------------------------------------------------------------------------------------------------ R9: --keep-dir only with exactly one file
class OneFileOnlyTests(OutcomeCase):
    """The author's table: `--keep-dir` with one `--only FILE` is accepted; with no `--only`, with several files and with the same file twice it is a usage error (exit
    code 2) before any check, any child process and any folder. Without `--keep-dir` a selection of several files is unchanged."""

    MESSAGE = "--keep-dir needs exactly one file with --only"

    def command(self, only, keep=True, extra=()):
        argv = ["--reproduce", *(["--only", *only] if only is not None else []), *extra, "--repo", str(self.root)] + (["--keep-dir", str(self.keep)] if keep else [])
        started = mock.Mock(return_value=[])
        err, out = io.StringIO(), io.StringIO()
        with mock.patch.object(PF, "run_checks", started), redirect_stderr(err), redirect_stdout(out):
            code = PF.main(argv)
        return code, started, err.getvalue(), out.getvalue()

    def test_one_file_is_accepted_by_the_command_and_by_check_reproduce(self):
        code, started, err, out = self.command(["DEV_COUNTS_F4.json"])
        self.assertEqual(code, 0, err)
        started.assert_called_once()
        starter = Starter()
        self.assertEqual(self.reproduce(starter, ["DEV_COUNTS_F4.json"]), [])
        self.assertEqual(len(starter.calls), 1)

    def test_one_file_without_other_options_runs_the_reproduction_among_all_the_checks(self):
        calls = []

        def make(name):
            def fake(*a, **kw):
                calls.append(name)
                return ([], []) if name == "tracked" else []

            return fake

        with mock.patch.multiple(PF, **{f"check_{n}": make(n) for n in PF.CHECKS}), redirect_stdout(io.StringIO()):
            self.assertEqual(PF.main(["--only", "DEV_COUNTS_F4.json", "--keep-dir", str(self.keep), "--repo", str(self.root)]), 0)
        self.assertEqual(calls, list(PF.CHECKS))

    def test_no_only_is_refused_with_exit_2_and_a_clear_message(self):
        code, started, err, out = self.command(None)
        self.assertEqual(code, 2)
        self.assertIn(self.MESSAGE, err)
        started.assert_not_called()
        self.assertEqual(self.folders(), [])

    def test_several_files_are_refused_with_exit_2_and_a_clear_message(self):
        for only in (["DENSITY_STUDY_omega_r2.json", "FOLD_STUDY_train.json"], list(REPRODUCED)):
            code, started, err, out = self.command(only)
            self.assertEqual(code, 2, only)
            self.assertIn(self.MESSAGE, err)
            started.assert_not_called()
            self.assertEqual(self.folders(), [])

    def test_the_same_file_twice_is_several_files_the_count_is_of_the_list_as_given(self):
        code, started, err, out = self.command(["DEV_COUNTS_F4.json", "DEV_COUNTS_F4.json"])
        self.assertEqual(code, 2)
        self.assertIn(self.MESSAGE, err)
        started.assert_not_called()
        self.assertEqual(self.folders(), [])

    def test_an_invalid_selection_starts_no_child_process_and_makes_no_folder_in_any_of_the_three_forms(self):
        starter = Starter()
        for only in (None, ["DENSITY_STUDY_omega_r2.json", "FOLD_STUDY_train.json"], ["DEV_COUNTS_F4.json", "DEV_COUNTS_F4.json"]):
            with self.assertRaises(ValueError) as ctx:
                PF.check_reproduce(self.root, only, self.tmp, starter, keep_dir=self.keep)
            self.assertIn("exactly one file", str(ctx.exception))
        self.assertEqual(starter.calls, [])
        self.assertEqual(self.folders(), [])
        self.assertEqual([p.name for p in self.tmp.iterdir() if p.name.startswith("prefreeze_repro_")], [])

    def test_the_refusal_comes_before_everything_in_check_reproduce_and_before_the_path_check_in_the_command(self):
        boom = mock.Mock(side_effect=AssertionError("reached"))
        with mock.patch.object(PF, "keep_dir_problems", boom), mock.patch.object(PF, "classification_problems", boom), mock.patch.object(PF, "_output_problem", boom):
            for only in (None, ["DENSITY_STUDY_omega_r2.json", "FOLD_STUDY_train.json"], ["nothing.json", "nothing2.json"]):
                with self.assertRaises(ValueError) as ctx:
                    PF.check_reproduce(self.root, only, self.tmp, Starter(), keep_dir=self.keep)
                self.assertIn("exactly one file", str(ctx.exception))  # even before the unknown names are looked at
            err = io.StringIO()
            with redirect_stderr(err):
                self.assertEqual(PF.main(["--reproduce", "--only", "DENSITY_STUDY_omega_r2.json", "FOLD_STUDY_train.json", "--keep-dir", str(self.keep), "--repo", str(self.root)]), 2)
            self.assertIn(self.MESSAGE, err.getvalue())
        boom.assert_not_called()

    def test_a_refused_selection_leaves_the_fixture_repository_and_the_keep_folder_as_they_were(self):
        files, state, keep_before = tree_state(self.root), git_state(self.root), tree_state(self.keep)
        (self.keep / "DENSITY_STUDY_omega_r2.json").mkdir()  # an existing target: refused by the count, not looked at, not touched
        (self.keep / "DENSITY_STUDY_omega_r2.json" / "sentinel.txt").write_text("keep me", encoding="utf-8")
        keep_before = tree_state(self.keep)
        for only in (None, ["DENSITY_STUDY_omega_r2.json", "FOLD_STUDY_train.json"], ["DENSITY_STUDY_omega_r2.json", "DENSITY_STUDY_omega_r2.json"]):
            self.command(only)
            with self.assertRaises(ValueError):
                PF.check_reproduce(self.root, only, self.tmp, Starter(), keep_dir=self.keep)
        self.assertEqual(tree_state(self.root), files)
        self.assertEqual(git_state(self.root), state)
        self.assertEqual(tree_state(self.keep), keep_before)

    def test_the_existing_target_among_several_files_is_refused_by_the_count_and_untouched(self):
        target = self.keep / "PAIRS_SUPPORT_AUDIT.json"
        target.mkdir()
        (target / "sentinel.txt").write_text("keep me", encoding="utf-8")
        starter = Starter()
        with self.assertRaises(ValueError) as ctx:
            self.reproduce(starter, ["DEV_COUNTS_F4.json", "PAIRS_SUPPORT_AUDIT.json"])
        self.assertIn("exactly one file", str(ctx.exception))
        self.assertEqual((starter.calls, self.folders()), ([], ["PAIRS_SUPPORT_AUDIT.json"]))  # not even the first folder was made
        self.assertEqual((target / "sentinel.txt").read_text(encoding="utf-8"), "keep me")

    def test_a_keep_dir_without_reproduce_is_still_refused_first_with_its_own_message(self):
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            self.assertEqual(PF.main(["--status", "--keep-dir", str(self.keep), "--repo", str(self.root)]), 2)
        self.assertIn("--keep-dir needs --reproduce", err.getvalue())
        self.assertNotIn(self.MESSAGE, err.getvalue())

    def test_a_one_shot_iterator_of_one_name_is_counted_once(self):
        starter = Starter()
        self.assertEqual(self.reproduce(starter, iter(["DEV_COUNTS_F4.json"])), [])
        self.assertEqual(len(starter.calls), 1)
        with self.assertRaises(ValueError):
            self.reproduce(Starter(), iter(["DEV_COUNTS_F4.json", "DEV_COUNTS_F4.json"]))

    def test_an_unknown_single_name_is_still_the_old_value_error(self):
        with self.assertRaises(ValueError) as ctx:
            self.reproduce(Starter(), ["nothing.json"])
        self.assertIn("not a reproduced file", str(ctx.exception))
        self.assertEqual(self.folders(), [])

    def test_a_repeated_only_option_counts_all_the_names_given_and_is_refused_with_keep_dir(self):
        a, b, c = "DEV_COUNTS_F4.json", "FOLD_STUDY_train.json", "PAIRS_SUPPORT_AUDIT.json"
        cases = [["--only", a, "--only", a], ["--only", a, "--only", b], ["--on", a, "--only", b], ["--only", a, "--on", a], ["--only", a, b, "--only", c], ["--only", a, "--only", b, c]]
        for tail in cases:
            started = mock.Mock(return_value=[])
            err = io.StringIO()
            with mock.patch.object(PF, "run_checks", started), mock.patch.object(PF, "keep_dir_problems", mock.Mock(side_effect=AssertionError("reached"))), \
                    redirect_stderr(err), redirect_stdout(io.StringIO()):
                code = PF.main(["--reproduce", *tail, "--keep-dir", str(self.keep), "--repo", str(self.root)])
            self.assertEqual(code, 2, tail)
            self.assertIn(self.MESSAGE, err.getvalue(), tail)
            started.assert_not_called()
            self.assertEqual(self.folders(), [], tail)

    def test_a_repeated_only_option_starts_no_child_process_and_leaves_no_folder_through_the_real_path(self):
        starter = Starter()
        err = io.StringIO()
        with mock.patch.object(PF.run_checks, "__defaults__", (None, None, starter, print, None)), redirect_stderr(err), redirect_stdout(io.StringIO()):
            for tail in (["--only", "DEV_COUNTS_F4.json", "--only", "DEV_COUNTS_F4.json"], ["--only", "DEV_COUNTS_F4.json", "--only", "FOLD_STUDY_train.json"]):
                self.assertEqual(PF.main(["--reproduce", *tail, "--keep-dir", str(self.keep), "--repo", str(self.root)]), 2)
        self.assertEqual((starter.calls, self.folders()), ([], []))

    def test_one_only_option_with_one_name_is_still_accepted_by_the_count_whatever_its_spelling(self):
        for spelling in ("--only", "--on"):
            keep = self.tmp / f"k{spelling}"
            keep.mkdir()
            started = mock.Mock(return_value=[])
            with mock.patch.object(PF, "run_checks", started), redirect_stdout(io.StringIO()):
                self.assertEqual(PF.main(["--reproduce", spelling, "DEV_COUNTS_F4.json", "--keep-dir", str(keep), "--repo", str(self.root)]), 0)
            self.assertEqual(started.call_args.args[2], ["DEV_COUNTS_F4.json"])

    def test_without_keep_dir_a_repeated_only_option_is_as_before_the_last_list_wins(self):
        for tail, expected in ((["--only", "DENSITY_STUDY_omega_r2.json", "--only", "FOLD_STUDY_train.json"], ["FOLD_STUDY_train.json"]),
                               (["--only", "DENSITY_STUDY_omega_r2.json", "FOLD_STUDY_train.json", "--only", "PAIRS_SUPPORT_AUDIT.json"], ["PAIRS_SUPPORT_AUDIT.json"]),
                               (["--on", "DENSITY_STUDY_omega_r2.json", "PAIRS_SUPPORT_AUDIT.json"], ["DENSITY_STUDY_omega_r2.json", "PAIRS_SUPPORT_AUDIT.json"])):
            started = mock.Mock(return_value=[])
            with mock.patch.object(PF, "run_checks", started), redirect_stdout(io.StringIO()):
                self.assertEqual(PF.main(["--reproduce", *tail, "--repo", str(self.root)]), 0)
            self.assertEqual(started.call_args.args[2], expected, tail)
            self.assertIsNone(started.call_args.kwargs["keep_dir"])

    def test_the_only_action_keeps_the_last_list_and_adds_up_the_names_given(self):
        import argparse

        ns = argparse.Namespace()
        action = PF._OnlyAction(option_strings=["--only"], dest="only", nargs="+")
        action(None, ns, ["A", "B"], "--only")
        action(None, ns, ["C"], "--only")
        self.assertEqual((ns.only, ns.only_given), (["C"], 3))
        parser = argparse.ArgumentParser()
        parser.add_argument("--only", nargs="+", action=PF._OnlyAction)
        parser.set_defaults(only_given=0)
        self.assertEqual((parser.parse_args([]).only, parser.parse_args([]).only_given), (None, 0))
        got = parser.parse_args(["--only", "A", "--only", "A"])
        self.assertEqual((got.only, got.only_given), (["A"], 2))

    def test_an_unrecognised_name_is_refused_with_keep_dir_before_any_check_any_git_process_and_any_folder(self):
        for name in ("nothing.json", "DEV_COUNTS_F4.json,FOLD_STUDY_train.json", "../DEV_COUNTS_F4.json", "dev_counts_f4.json", "FOLD_STUDY_eval_sealed.json", "DENSITY_STUDY_m_grid_void.json"):
            for with_reproduce in (True, False):
                argv = (["--reproduce"] if with_reproduce else []) + ["--only", name, "--keep-dir", str(self.keep), "--repo", str(self.root)]
                err = io.StringIO()
                guards = {"run_checks": mock.Mock(side_effect=AssertionError("run_checks")), "keep_dir_problems": mock.Mock(side_effect=AssertionError("keep_dir_problems")),
                          "check_gate": mock.Mock(side_effect=AssertionError("check_gate")), "check_tracked": mock.Mock(side_effect=AssertionError("check_tracked")),
                          "check_status": mock.Mock(side_effect=AssertionError("check_status")), "check_reproduce": mock.Mock(side_effect=AssertionError("check_reproduce")),
                          "check_earlier": mock.Mock(side_effect=AssertionError("check_earlier")), "check_provenance": mock.Mock(side_effect=AssertionError("check_provenance"))}
                git = mock.Mock(side_effect=AssertionError("a process was started"))
                with mock.patch.multiple(PF, **guards), mock.patch("subprocess.run", git), mock.patch("subprocess.Popen", git), redirect_stderr(err), redirect_stdout(io.StringIO()):
                    code = PF.main(argv)
                self.assertEqual(code, 2, (name, with_reproduce))
                self.assertIn(f"--keep-dir: not a reproduced file: {name}", err.getvalue())
                git.assert_not_called()
                self.assertEqual(self.folders(), [], (name, with_reproduce))

    def test_without_keep_dir_an_unrecognised_name_keeps_the_old_message_and_exit_2(self):
        for argv in (["--reproduce", "--only", "nothing.json"], ["--only", "nothing.json"]):
            err = io.StringIO()
            with mock.patch.multiple(PF, check_gate=mock.Mock(return_value=[]), check_tracked=mock.Mock(return_value=([], [])), check_status=mock.Mock(return_value=[]),
                                     check_earlier=mock.Mock(return_value=[]), check_provenance=mock.Mock(return_value=[])), redirect_stderr(err), redirect_stdout(io.StringIO()):
                code = PF.main([*argv, "--repo", str(self.root)])
            self.assertEqual(code, 2, argv)
            self.assertIn("cannot check: ValueError: not a reproduced file: nothing.json", err.getvalue())
            self.assertNotIn("--keep-dir", err.getvalue())

    def test_a_recognised_name_still_passes_the_new_check_and_the_order_is_count_then_name_then_path(self):
        order = []
        with mock.patch.object(PF, "keep_dir_problems", side_effect=lambda *a: order.append("path") or []), mock.patch.object(PF, "run_checks", side_effect=lambda *a, **k: order.append("run") or []), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(PF.main(["--reproduce", "--only", "DEV_COUNTS_F4.json", "--keep-dir", str(self.keep), "--repo", str(self.root)]), 0)
        self.assertEqual(order, ["path", "run"])

    def test_without_keep_dir_a_selection_of_several_files_or_none_is_unchanged(self):
        starter = Starter()
        self.assertEqual(PF.check_reproduce(self.root, ["DENSITY_STUDY_omega_r2.json", "FOLD_STUDY_train.json"], self.tmp, starter), [])
        self.assertEqual(len(starter.calls), 2)
        starter = Starter()
        self.assertEqual(PF.check_reproduce(self.root, ["DEV_COUNTS_F4.json", "DEV_COUNTS_F4.json"], self.tmp, starter), [])
        self.assertEqual(len(starter.calls), 1)  # the table is walked once per file: as before
        starter = Starter()
        self.assertEqual(PF.check_reproduce(self.root, None, self.tmp, starter), [])
        self.assertEqual(len(starter.calls), 5)
        code, started, err, out = self.command(["DENSITY_STUDY_omega_r2.json", "FOLD_STUDY_train.json"], keep=False)
        self.assertEqual(code, 0)
        started.assert_called_once()
        self.assertEqual(started.call_args.args[2], ["DENSITY_STUDY_omega_r2.json", "FOLD_STUDY_train.json"])
        self.assertIsNone(started.call_args.kwargs["keep_dir"])
        code, started, err, out = self.command(None, keep=False)
        self.assertEqual(code, 0)
        started.assert_called_once()


if __name__ == "__main__":
    unittest.main()
