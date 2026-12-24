"""PREREG_v0.6 section 9 ("The checks of A58") and A58: the six checks of `audit/v06/prefreeze_check.py` on fixture repositories. The real repository is only read. The real
reruns (hours) are not made here: the reproduction is tried with stand-in starters and, for the interpreter mechanics, with a fixture module."""

from __future__ import annotations

import builtins
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from audit import freeze as base
from audit.prefreeze_check import gate_file_hashes
from audit.v06 import freeze as F
from audit.v06 import prefreeze_check as PF
from tests.test_v06_gate_lock import H1_NAME, Repo as KapiRepo, seal
from tests.test_v06_prefreeze_fixture import (FROZEN_STATUS, PINNED_NAME, PINNED_ROW, REPRODUCED, ROOT, SEALED, VOID_NAME, VOID_SHA, FixtureCase, commit_all, git, git_state, put,
                                              real_state, tree_state)

HEX = "ab" * 20
STUDY = "prereg/v06"


# ------------------------------------------------------------------------------------------------ 1. the gate
class GateCase(FixtureCase):
    def gate_repo(self):
        repo = self.repo()
        kapi = KapiRepo(self.tmp, f"kapi{self._n}")
        self.expected = kapi.identity()
        self.kapi = kapi
        cert = {"body": {"m_comparisons": 5, "alpha_per_bound": 0.005, "tool_version": "0.5.1", "verdict": "FALSIFIABLE",
                         "components": [{"flags": ["B", "A"]}, {"flags": ["A"]}], "mode": "full",
                         "study": {"name": H1_NAME, "module_sha256": hashlib.sha256((ROOT / "audit/v06/gate/h1_study.py").read_bytes()).hexdigest(),
                                   "budget": {"samples": 100, "base_seed": 20261105}, "targets": {"power": 0.80, "size": 0.05}}}}
        seal(cert)  # `check_gate` compares with the study of the repository the lock lies in (PREREG 6.3)
        self.cert = cert
        put(repo, PF.CERT_REL, json.dumps(cert, indent=2) + "\n")
        self.write_tool(repo)
        return repo

    def tool(self, repo) -> dict:
        obj, kind, peeled = self.expected
        return {"tool": "truth_gate", "tool_version": "0.5.1", "tag": "v0.5.1", "tag_object_sha": obj, "tag_object_type": kind, "tag_commit": peeled,
                "tag_check": "identical to the tag and clean", "python": "3.14.2", "kapi_oss_commit": HEX,
                "certificates": {"h1": {"verdict": "FALSIFIABLE", "body_sha256": self.cert["body_sha256"], "flags": ["A", "B"], "verify_exit": 0}},
                "outside_report": {"branch": "one_component_reversed", "reversed_component": "OC", "samples": 100, "h1_rejections": 57,
                                   "statement": PF.lock.OUTSIDE_STATEMENT},
                "files": gate_file_hashes(repo)}

    def write_tool(self, repo, doc=None):
        put(repo, PF.GATE_TOOL_REL, json.dumps(doc or self.tool(repo), indent=2) + "\n")

    def check(self, repo):
        return PF.check_gate(repo, checkout=self.kapi.root, expected=self.expected)


class GateTests(GateCase):
    def test_a_good_gate_has_no_problem(self):
        repo = self.gate_repo()
        self.assertEqual(self.check(repo), [])

    def test_the_file_table_is_the_frozen_definition_of_the_files_of_audit_and_tesaron(self):
        repo = self.gate_repo()
        table = json.loads((repo / PF.GATE_TOOL_REL).read_text(encoding="utf-8"))["files"]
        self.assertEqual(table, gate_file_hashes(repo))
        self.assertIn("audit/v06/gate/h1.cert.json", table)  # the certificate is a file of audit/: covered like any other
        self.assertNotIn(PF.GATE_TOOL_REL, table)
        self.assertNotIn("tests/test_x.py", table)  # only audit/ and tesaron/

    def test_a_file_added_changed_or_removed_after_the_certificate_is_a_problem(self):
        repo = self.gate_repo()
        put(repo, "audit/v06/added.py", "x = 1\n")
        put(repo, "tesaron/mod.py", "def z():\n    return 5\n")
        (repo / "audit" / "newmod.py").unlink()
        problems = self.check(repo)
        self.assertEqual(sorted(problems), sorted(["file not in GATE_TOOL: audit/v06/added.py", "changed since the gate ran: tesaron/mod.py",
                                                   "GATE_TOOL lists a file that is gone: audit/newmod.py"]))

    def test_a_quick_certificate_byte_code_and_the_tool_file_itself_do_not_enter_the_table(self):
        repo = self.gate_repo()
        put(repo, "audit/v06/gate/h1.quick.cert.json", "{}\n")
        put(repo, "audit/__pycache__/x.cpython-314.pyc", "x")
        self.assertEqual(self.check(repo), [])

    def test_a_missing_tool_file_and_a_missing_certificate_are_problems(self):
        repo = self.gate_repo()
        (repo / PF.GATE_TOOL_REL).unlink()
        self.assertEqual(len([p for p in self.check(repo) if "cannot read audit/v06/gate/GATE_TOOL.json" in p]), 1)
        repo2 = self.gate_repo()
        (repo2 / PF.CERT_REL).unlink()
        problems = self.check(repo2)
        self.assertTrue(any("cannot read audit/v06/gate/h1.cert.json" in p for p in problems), problems)
        self.assertTrue(any("gone" in p or "changed" in p or "not in GATE_TOOL" in p for p in problems))  # the table no longer matches either

    def test_a_certificate_field_and_a_tool_field_wrong_alone_are_problems_of_part_3b(self):
        repo = self.gate_repo()
        doc = self.tool(repo)
        wrong = seal({"body": {**self.cert["body"], "alpha_per_bound": 0.05}})  # sealed again: the one field is the one thing wrong
        put(repo, PF.CERT_REL, json.dumps(wrong) + "\n")
        doc["certificates"]["h1"]["body_sha256"] = wrong["body_sha256"]
        doc["files"] = gate_file_hashes(repo)
        self.write_tool(repo, doc)
        problems = self.check(repo)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith(PF.CERT_REL))
        self.assertIn("alpha_per_bound", problems[0])
        repo2 = self.gate_repo()
        doc = self.tool(repo2)
        doc["tool_version"] = "0.5.0"
        self.write_tool(repo2, doc)
        problems = self.check(repo2)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith(PF.GATE_TOOL_REL))

    def test_the_tool_record_must_agree_with_the_certificate(self):
        repo = self.gate_repo()
        doc = self.tool(repo)
        doc["certificates"]["h1"]["body_sha256"] = "ee" * 32
        self.write_tool(repo, doc)
        self.assertEqual(len(self.check(repo)), 1)

    def test_a_checkout_that_is_not_the_tag_or_a_wrong_identity_is_a_problem_and_the_rest_still_runs(self):
        repo = self.gate_repo()
        self.kapi.put("truth_gate/a.py", "changed\n")
        problems = self.check(repo)
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("the version lock of the gate"))
        self.kapi.git("checkout", "--", "truth_gate/a.py")
        self.assertEqual(self.check(repo), [])
        wrong = PF.check_gate(repo, checkout=self.kapi.root, expected=("0" * 40, "tag", "1" * 40))
        self.assertTrue(wrong[0].startswith("the version lock of the gate"), wrong)
        self.assertGreater(len(wrong), 1)  # the tool record carries the identity of the fixture tag: against another identity its fields are wrong too

    def test_part_3bs_functions_are_called_with_the_right_arguments(self):
        repo = self.gate_repo()
        with mock.patch.object(PF.lock, "check_checkout", wraps=PF.lock.check_checkout) as a, \
                mock.patch.object(PF.lock, "check_certificate_fields", wraps=PF.lock.check_certificate_fields) as b, \
                mock.patch.object(PF.lock, "check_gate_tool_fields", wraps=PF.lock.check_gate_tool_fields) as c:
            self.assertEqual(self.check(repo), [])
        a.assert_called_once_with(self.kapi.root, PF.lock.TAG, self.expected)
        b.assert_called_once()
        self.assertEqual(b.call_args.args[0], self.cert)
        c.assert_called_once()
        self.assertEqual(c.call_args.args[1], self.expected)
        self.assertEqual(c.call_args.kwargs["cert"], self.cert)

    def test_the_default_checkout_and_identity_are_the_production_ones(self):
        from audit.v06.gate import certify

        repo = self.gate_repo()
        with mock.patch.object(certify, "checkout_root", return_value=self.kapi.root) as root:
            problems = PF.check_gate(repo)  # production identity against a fixture checkout: the lock refuses it
        root.assert_called_once_with()
        self.assertTrue(any(p.startswith("the version lock of the gate") for p in problems), problems)
        self.assertEqual(PF.lock.EXPECTED_TAG_IDENTITY, ("f45d5c6078e93f895f2488497ede110f5b506709", "tag", "0aed4249f9023a449ee7efc86d17c090777f5eac"))

    def test_the_real_checkout_passes_the_lock_and_the_real_repository_reports_only_the_missing_gate_files(self):
        before = real_state()
        problems = PF.check_gate(ROOT)
        self.assertEqual([p for p in problems if p.startswith("the version lock")], [])
        self.assertEqual(real_state(), before)
        if not (ROOT / PF.GATE_TOOL_REL).exists():
            self.assertEqual(len(problems), 1)
            self.assertIn("cannot read audit/v06/gate/GATE_TOOL.json", problems[0])


# ------------------------------------------------------------------------------------------------ 2. one file set and one version
class TrackedTests(FixtureCase):
    def test_a_clean_fixture_has_no_problem_and_no_note(self):
        repo = self.repo()
        self.assertEqual(PF.check_tracked(repo), ([], []))

    def test_an_untracked_file_in_the_paths_is_a_problem_in_two_ways(self):
        repo = self.repo()
        put(repo, "audit/extra.py", "x = 1\n")
        problems, notes = PF.check_tracked(repo)
        self.assertIn("would enter the manifest but is not tracked by git: audit/extra.py", problems)
        self.assertIn("untracked file under the frozen paths: audit/extra.py", problems)
        self.assertEqual(notes, [])

    def test_an_ignored_file_in_the_paths_is_a_problem_too(self):
        repo = self.repo()
        put(repo, "tests/quick.log", "x\n")  # `*.log` is in the fixture's .gitignore
        problems, _ = PF.check_tracked(repo)
        self.assertIn("ignored file under the frozen paths: tests/quick.log", problems)
        self.assertIn("would enter the manifest but is not tracked by git: tests/quick.log", problems)

    def test_an_ignored_or_untracked_file_outside_the_paths_is_not_a_problem(self):
        repo = self.repo()
        put(repo, "notes.log", "x\n")
        put(repo, "run_dev/out.json", "{}\n")
        put(repo, "prereg/v06/reviews/R1.md", "r\n")
        put(repo, "prereg/v06/FREEZE_RECORD.md", "r\n")
        put(repo, "LIMITATIONS.md", "r\n")
        self.assertEqual(PF.check_tracked(repo), ([], []))

    def test_byte_code_is_listed_separately_and_is_not_a_problem(self):
        repo = self.repo()
        put(repo, "audit/__pycache__/newmod.cpython-314.pyc", "x")
        put(repo, "tests/stray.pyc", "x")
        put(repo, "tests/stray.pyo", "x")
        problems, notes = PF.check_tracked(repo)
        self.assertEqual(problems, [])
        self.assertEqual(len(notes), 3)
        self.assertTrue(all("byte code" in n for n in notes))
        self.assertTrue(any("audit/__pycache__/newmod.cpython-314.pyc" in n for n in notes))

    def test_ignored_byte_code_is_listed_as_a_note_too(self):
        repo = self.repo()
        put(repo, ".gitignore", "*.log\n__pycache__/\n")
        git(repo, "add", ".gitignore")
        git(repo, "commit", "-q", "-m", "ignore")
        put(repo, "tesaron/__pycache__/mod.cpython-314.pyc", "x")
        problems, notes = PF.check_tracked(repo)
        self.assertEqual(problems, [])
        self.assertEqual(len(notes), 1)

    def test_a_non_byte_code_file_inside_a_cache_folder_is_still_a_problem_only_if_it_is_not_cache(self):
        repo = self.repo()
        put(repo, "audit/__pycache__/readme.txt", "x")  # a file in a __pycache__ folder is part of the exception: the frozen walk skips the folder
        problems, notes = PF.check_tracked(repo)
        self.assertEqual(problems, [])
        self.assertEqual(len(notes), 1)
        put(repo, "audit/cache/readme.txt", "x")  # but a folder merely named differently is not
        self.assertIn("untracked file under the frozen paths: audit/cache/readme.txt", PF.check_tracked(repo)[0])

    def test_a_tracked_file_the_walk_would_not_hash_is_a_problem(self):
        repo = self.repo()
        put(repo, "tests/cached.pyc", "x")
        git(repo, "add", "-f", "tests/cached.pyc")
        self.assertIn("tracked by git but not hashed by the freeze walk: tests/cached.pyc", PF.check_tracked(repo)[0])

    def test_a_working_file_that_differs_from_its_index_blob_is_a_problem(self):
        repo = self.repo()
        put(repo, "tests/test_x.py", "def test():\n    return 1\n")
        self.assertTrue(any("WORKING FILE DIFFERS FROM THE INDEX BLOB" in p and "tests/test_x.py" in p for p in PF.check_tracked(repo)[0]))
        git(repo, "add", "tests/test_x.py")  # staged: the working file and the index agree, even though the commit does not
        self.assertEqual(PF.check_tracked(repo)[0], [])

    def test_line_endings_hide_from_git_status_but_not_from_this_check(self):
        repo = self.repo()
        path = repo / "SPEC.md"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        problems = PF.check_tracked(repo)[0]
        self.assertTrue(any("WORKING FILE DIFFERS FROM THE INDEX BLOB" in p and "SPEC.md" in p for p in problems), problems)

    def test_every_mode_but_100644_is_a_problem(self):
        repo = self.repo()
        git(repo, "update-index", "--chmod=+x", "audit/newmod.py")
        blob = git(repo, "hash-object", "-w", "SPEC.md")
        git(repo, "update-index", "--cacheinfo", f"120000,{blob},SPEC_v0.3.md")
        git(repo, "update-index", "--cacheinfo", f"160000,{git(repo, 'rev-parse', 'HEAD')},pyproject.toml")
        problems = PF.check_tracked(repo)[0]
        for mode, rel in (("100755", "audit/newmod.py"), ("120000", "SPEC_v0.3.md"), ("160000", "pyproject.toml")):
            self.assertTrue(any(f"MODE {mode}" in p and rel in p for p in problems), (mode, problems))

    def test_a_link_or_a_reparse_point_in_the_working_path_is_a_problem(self):
        repo = self.repo()
        target = repo / "elsewhere"
        target.mkdir()
        put(repo, "elsewhere/x.py", "x = 1\n")
        junction = repo / "tests" / "jn"
        res = subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(target)], capture_output=True, text=True) if os.name == "nt" else None
        if res is None or res.returncode != 0:
            try:
                os.symlink(target, junction, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("neither a junction nor a symbolic link can be made here")
        problems = PF._link_problems(repo, ["tests/jn/x.py", "tests/test_x.py"])
        self.assertEqual(problems, ["WORKING PATH IS A LINK OR A REPARSE POINT: tests/jn"])
        if junction.is_symlink() or os.path.isjunction(junction):
            (os.unlink if os.path.islink(junction) else os.rmdir)(junction)  # a symbolic link is unlinked, a junction is removed as a directory

    def test_a_file_symlink_is_a_problem_when_one_can_be_made(self):
        repo = self.repo()
        link = repo / "tests" / "ln.py"
        try:
            os.symlink(repo / "tests" / "test_x.py", link)
        except (OSError, NotImplementedError):
            self.skipTest("symbolic links cannot be made here")
        self.assertEqual(PF._link_problems(repo, ["tests/ln.py"]), ["WORKING PATH IS A LINK OR A REPARSE POINT: tests/ln.py"])

    def test_the_reparse_attribute_alone_is_enough(self):
        repo = self.repo()
        real = os.lstat

        class Info:
            def __init__(self, info):
                self.st_mode, self.st_file_attributes = info.st_mode, PF.REPARSE_POINT

        with mock.patch.object(PF.os, "lstat", lambda p: Info(real(p)) if str(p).endswith("test_x.py") else real(p)):
            self.assertEqual(PF._link_problems(repo, ["tests/test_x.py"]), ["WORKING PATH IS A LINK OR A REPARSE POINT: tests/test_x.py"])

    def test_a_missing_listed_path_is_reported_not_raised(self):
        repo = self.repo()
        (repo / "pyproject.toml").unlink()
        problems = PF.check_tracked(repo)[0]
        self.assertTrue(any("a listed path does not exist" in p for p in problems), problems)

    def test_the_check_has_the_caches_off_and_writes_nothing(self):
        repo = self.repo()
        put(repo, "tests/quick.log", "x\n")
        files, state, index = tree_state(repo), git_state(repo), (repo / ".git" / "index").read_bytes()
        calls = []
        real = F.git_bytes

        def spy(r, *args):
            calls.append(args)
            return real(r, *args)

        with mock.patch.object(F, "git_bytes", spy):
            PF.check_tracked(repo)
        self.assertIn(("status", "--porcelain=v1", "-z", "--ignored=traditional", "--untracked-files=all"), calls)
        self.assertEqual(tree_state(repo), files)
        self.assertEqual(git_state(repo), state)
        self.assertEqual((repo / ".git" / "index").read_bytes(), index)  # not even the index is refreshed

    def test_a_status_entry_for_a_rename_does_not_shift_the_parse(self):
        repo = self.repo()
        git(repo, "mv", "audit/newmod.py", "audit/moved.py")
        put(repo, "tests/untracked.py", "x\n")
        entries = PF.status_entries(repo)
        self.assertIn(("R ", "audit/moved.py"), entries)
        self.assertIn(("??", "tests/untracked.py"), entries)


# ------------------------------------------------------------------------------------------------ 3. the status line
class StatusTests(FixtureCase):
    def edit(self, repo, fn):
        path = repo / PF.PREREG_REL
        lines = path.read_bytes().decode("utf-8").split("\n")
        fn(lines)
        path.write_bytes("\n".join(lines).encode("utf-8"))

    def test_the_constant_is_the_status_line_quoted_in_section_9_of_the_real_prereg(self):
        text = (ROOT / "prereg" / "PREREG_v0.6.md").read_bytes().decode("utf-8")
        start = text.index("Line 3 of this file must be exactly the frozen status line:")
        quoted = []
        for line in text[start:].split("\n")[1:]:
            if line.strip() == "" and not quoted:
                continue
            if not line.lstrip().startswith(">"):
                break
            quoted.append(line.lstrip()[1:].strip())
        self.assertEqual(" ".join(quoted), PF.STATUS_LINE)
        self.assertEqual(PF.STATUS_LINE, FROZEN_STATUS)

    def test_the_other_status_rules_are_the_ones_of_section_9(self):
        text = (ROOT / "prereg" / "PREREG_v0.6.md").read_bytes().decode("utf-8")
        self.assertIn("Line 4 must be empty.", text)
        self.assertIn('The first 12 lines must contain neither "not frozen"', text)
        self.assertEqual(PF.STATUS_HEAD_LINES, 12)

    def test_a_frozen_fixture_passes_and_a_draft_fails_three_ways(self):
        self.assertEqual(PF.check_status(self.repo(FROZEN_STATUS)), [])
        problems = PF.check_status(self.repo())
        self.assertEqual(len(problems), 3)
        self.assertTrue(any("not the frozen status line" in p for p in problems))

    def test_the_line_must_be_exact_to_the_character(self):
        for change in (lambda s: s + " ", lambda s: s.replace("FROZEN", "frozen"), lambda s: " " + s, lambda s: s.replace(".", ",", 1), lambda s: s[:-1]):
            repo = self.repo(FROZEN_STATUS)
            self.edit(repo, lambda lines, change=change: lines.__setitem__(2, change(lines[2])))
            self.assertTrue(any("not the frozen status line" in p for p in PF.check_status(repo)), change)

    def test_the_line_must_be_line_3_and_line_4_must_be_empty(self):
        repo = self.repo(FROZEN_STATUS)
        self.edit(repo, lambda lines: lines.insert(0, "extra"))
        self.assertTrue(any("line 3" in p for p in PF.check_status(repo)))
        repo2 = self.repo(FROZEN_STATUS)
        self.edit(repo2, lambda lines: lines.__setitem__(3, "text"))
        self.assertEqual(PF.check_status(repo2), ["line 4 of prereg/PREREG_v0.6.md is not empty"])
        repo3 = self.repo(FROZEN_STATUS)
        self.edit(repo3, lambda lines: lines.__setitem__(3, " "))
        self.assertEqual(len(PF.check_status(repo3)), 1)

    def test_carriage_returns_fail_the_exact_line(self):
        repo = self.repo(FROZEN_STATUS)
        path = repo / PF.PREREG_REL
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertTrue(PF.check_status(repo))

    def test_not_frozen_in_any_case_and_draft_in_capitals_are_refused_in_the_first_12_lines_only(self):
        for line, expected in (("this is Not Frozen yet", 1), ("NOT FROZEN", 1), ("a DRAFT", 1), ("a draft", 0), ("Drafts", 0), ("frozen", 0)):
            repo = self.repo(FROZEN_STATUS)
            self.edit(repo, lambda lines, line=line: lines.__setitem__(7, line))
            self.assertEqual(len(PF.check_status(repo)), expected, line)
        repo = self.repo(FROZEN_STATUS)
        self.edit(repo, lambda lines: lines.__setitem__(11, "DRAFT not frozen"))  # line 12
        self.assertEqual(len(PF.check_status(repo)), 2)
        repo2 = self.repo(FROZEN_STATUS)
        self.edit(repo2, lambda lines: lines.__setitem__(12, "DRAFT not frozen"))  # line 13
        self.assertEqual(PF.check_status(repo2), [])

    def test_a_missing_or_short_file_is_a_problem(self):
        repo = self.repo()
        (repo / PF.PREREG_REL).unlink()
        self.assertEqual(len(PF.check_status(repo)), 1)
        repo2 = self.repo()
        put(repo2, PF.PREREG_REL, "# t\n")
        self.assertTrue(PF.check_status(repo2))

    def test_the_check_reads_only_the_prereg_file(self):
        repo = self.repo()
        files = tree_state(repo)
        PF.check_status(repo)
        self.assertEqual(tree_state(repo), files)


# ------------------------------------------------------------------------------------------------ 4. the reproduction
def stub_starter(documents=None, calls=None, code=0, err=""):
    """A starter that writes the JSON of `documents[file name]` (default: the committed fixture content with another runtime) to `--out`."""
    documents = documents or {}

    def starter(repo, module, args, out, cwd):
        name = next(r[0] for r in PF.REPRODUCED if r[1] == module and r[2] == tuple(args))
        if calls is not None:
            calls.append((name, module, tuple(args), out, cwd))
        if code == 0:
            out.write_text(json.dumps(documents.get(name, {"a": 1, "runtime_seconds": 77.25})), encoding="utf-8")
        return code, err

    return starter


class CompareTests(unittest.TestCase):
    IGN = PF.IGNORED_RUNTIME

    def diff(self, a, b, ign=None):
        return PF.compare_documents(a, b, self.IGN if ign is None else ign)

    def test_equal_documents_and_the_ignored_runtime_pass(self):
        doc = {"a": 1, "b": [1, 2.5, "x", None, True], "c": {"d": []}, "runtime_seconds": 1.0}
        self.assertIsNone(self.diff(doc, {**doc, "runtime_seconds": 9.75}))
        self.assertIsNone(self.diff(doc, {k: v for k, v in doc.items() if k != "runtime_seconds"}))

    def test_types_are_exact_bool_int_and_float_differ(self):
        self.assertEqual(self.diff({"a": 1}, {"a": 1.0}), "/a")
        self.assertEqual(self.diff({"a": 1}, {"a": True}), "/a")
        self.assertEqual(self.diff({"a": 0}, {"a": False}), "/a")
        self.assertEqual(self.diff({"a": 1.0}, {"a": True}), "/a")
        self.assertEqual(self.diff({"a": [1, 2]}, {"a": [1, 2.0]}), "/a[1]")
        self.assertEqual(self.diff({"a": None}, {"a": 0}), "/a")
        self.assertEqual(self.diff({"a": "1"}, {"a": 1}), "/a")

    def test_there_is_no_tolerance(self):
        self.assertEqual(self.diff({"a": 0.1}, {"a": 0.1 + 1e-15}), "/a")
        self.assertEqual(self.diff({"a": 1.0}, {"a": 1.0000000000000002}), "/a")
        self.assertIsNone(self.diff({"a": 0.1}, {"a": 0.1}))

    def test_a_missing_or_extra_key_and_a_different_length_are_differences(self):
        self.assertEqual(self.diff({"a": 1, "b": 2}, {"a": 1}), "/b")
        self.assertEqual(self.diff({"a": 1}, {"a": 1, "b": 2}), "/b")
        self.assertEqual(self.diff({"a": [1, 2]}, {"a": [1, 2, 3]}), "/a (length 2 against 3)")
        self.assertEqual(self.diff({"a": {"b": {"c": 1}}}, {"a": {"b": {"c": 2}}}), "/a/b/c")
        self.assertEqual(self.diff({"a": 1}, [1]), "/")

    def test_only_the_exact_full_path_is_ignored_never_a_name(self):
        doc = {"aggregate": {"pair_distance": {"second": 1.5, "runtime_seconds": 3.0}}, "runtime_seconds": 1.0}
        other = {"aggregate": {"pair_distance": {"second": 1.5, "runtime_seconds": 4.0}}, "runtime_seconds": 2.0}
        self.assertEqual(self.diff(doc, other), "/aggregate/pair_distance/runtime_seconds")  # the same key name deeper down is compared
        self.assertEqual(self.diff({"seconds": 1}, {"seconds": 2}), "/seconds")
        self.assertEqual(self.diff({"runtime_seconds_total": 1}, {"runtime_seconds_total": 2}), "/runtime_seconds_total")
        self.assertEqual(self.diff({"median_seconds_per_world": 1.0}, {"median_seconds_per_world": 2.0}), "/median_seconds_per_world")
        second = {"aggregate": {"pair_distance": {"second": 1.5}}}
        self.assertEqual(self.diff(second, {"aggregate": {"pair_distance": {"second": 2.5}}}), "/aggregate/pair_distance/second")  # a gap, not a time

    def test_a_runtime_inside_a_list_of_dicts_is_not_the_ignored_path(self):
        self.assertEqual(self.diff({"rows": [{"runtime_seconds": 1.0}]}, {"rows": [{"runtime_seconds": 2.0}]}), "/rows[0]/runtime_seconds")

    def test_ignoring_a_path_leaves_the_type_unchecked_there_only(self):
        self.assertIsNone(self.diff({"runtime_seconds": 1}, {"runtime_seconds": "slow"}))
        self.assertEqual(self.diff({"x": 1}, {"x": "1"}, ()), "/x")

    def test_strip_paths_copies_and_does_not_change_its_input(self):
        doc = {"a": {"b": 1, "c": 2}, "runtime_seconds": 1.0, "l": [{"b": 1}]}
        snapshot = json.loads(json.dumps(doc))
        out = PF.strip_paths(doc, {("a", "b"), ("runtime_seconds",)})
        self.assertEqual(out, {"a": {"c": 2}, "l": [{"b": 1}]})
        self.assertEqual(doc, snapshot)

    def test_the_comparison_reuses_the_frozen_first_difference(self):
        from audit.v03.prefreeze_check import first_difference

        self.assertIs(PF.first_difference, first_difference)


class ReproduceTests(FixtureCase):
    def run_repro(self, repo, only=None, starter=None, calls=None):
        return PF.check_reproduce(repo, only, self.tmp, starter or stub_starter(calls=calls))

    def setUp(self):
        super().setUp()
        self.real_void = PF.VOID
        patch = mock.patch.object(PF, "VOID", ((VOID_NAME, VOID_SHA),))
        patch.start()
        self.addCleanup(patch.stop)
        self.real_pinned = PF.PINNED
        patch = mock.patch.object(PF, "PINNED", PINNED_ROW)  # the fixture's pinned file has its own bytes, as the fixture's void file does
        patch.start()
        self.addCleanup(patch.stop)

    def test_a_fixture_that_reproduces_apart_from_the_runtime_passes(self):
        repo = self.repo()
        calls = []
        self.assertEqual(self.run_repro(repo, calls=calls), [])
        self.assertEqual([c[0] for c in calls], list(REPRODUCED))

    def test_the_commands_are_the_ones_of_the_table_in_section_9(self):
        text = (ROOT / "prereg" / "PREREG_v0.6.md").read_bytes().decode("utf-8")
        rows = {}
        for line in text.split("\n"):
            m = re.match(r"^\s*\| `([A-Za-z_0-9.]+\.json)`[^|]*\| `([^`|]+)` \| `runtime_seconds` \|\s*$", line)
            if m:
                rows[m.group(1)] = m.group(2)
        self.assertEqual(list(rows), [r[0] for r in PF.REPRODUCED])
        for name, module, args, ignored in PF.REPRODUCED:
            self.assertEqual(rows[name], " ".join((module, *args)))
            self.assertEqual(ignored, (("runtime_seconds",),))

    def test_the_sealed_and_void_files_are_the_ones_of_section_9(self):
        text = (ROOT / "prereg" / "PREREG_v0.6.md").read_bytes().decode("utf-8")
        self.assertEqual(len(PF.SEALED), 4)
        for name in PF.SEALED:
            self.assertIn(f"`{name}`", text)
        self.assertEqual(self.real_void, (("DENSITY_STUDY_m_grid_void.json", "f831c5610c05620d557cdd5e978c68ae52365cb4c1f7320de58fdbd27e49dc60"),))
        self.assertIn(f"`prereg/v06/{self.real_void[0][0]}`", text)
        self.assertIn(self.real_void[0][1], text)
        self.assertEqual(base.sha256_file(str(ROOT / STUDY / self.real_void[0][0])), self.real_void[0][1])  # the real file has the pinned hash

    def test_each_rerun_gets_a_temporary_working_directory_and_output_outside_the_repository(self):
        repo = self.repo()
        calls = []
        self.run_repro(repo, calls=calls)
        for name, module, args, out, cwd in calls:
            self.assertFalse(str(out).startswith(str(repo)))
            self.assertFalse(str(cwd).startswith(str(repo)))
            self.assertEqual(out.parent, cwd)
            self.assertTrue(str(cwd).startswith(str(self.tmp)))
        self.assertEqual(len({c[4] for c in calls}), 5)  # no two reruns share a directory

    def test_the_temporary_directories_are_removed(self):
        repo = self.repo()
        self.run_repro(repo)
        self.assertEqual([p.name for p in self.tmp.iterdir() if p.name.startswith("prefreeze_repro_")], [])

    def test_a_real_difference_is_a_problem_with_the_first_path(self):
        repo = self.repo()
        docs = {"DIAGNOSIS_blame.json": {"a": 2, "runtime_seconds": 1.5}}
        problems = self.run_repro(repo, starter=stub_starter(docs))
        self.assertEqual(problems, ["DIAGNOSIS_blame.json: the rerun differs from the committed file (first difference at /a)"])

    def test_a_type_difference_is_a_problem(self):
        repo = self.repo()
        problems = self.run_repro(repo, starter=stub_starter({"PAIRS_SUPPORT_AUDIT.json": {"a": 1.0, "runtime_seconds": 1.5}}))
        self.assertEqual(len(problems), 1)
        self.assertIn("first difference at /a", problems[0])

    def test_a_failing_rerun_a_timeout_and_unreadable_json_are_problems(self):
        repo = self.repo()
        problems = self.run_repro(repo, only=["DEV_COUNTS_F4.json"], starter=stub_starter(code=3, err="boom"))
        self.assertEqual(problems, ["DEV_COUNTS_F4.json: the rerun failed (exit 3): boom"])

        def slow(*a):
            raise subprocess.TimeoutExpired("x", 1)

        self.assertIn("did not finish", self.run_repro(repo, only=["DEV_COUNTS_F4.json"], starter=slow)[0])

        def garbage(repo_, module, args, out, cwd):
            out.write_text("not json", encoding="utf-8")
            return 0, ""

        self.assertIn("cannot read the JSON", self.run_repro(repo, only=["DEV_COUNTS_F4.json"], starter=garbage)[0])

    def test_only_selects_files_and_never_runs_the_others(self):
        repo = self.repo()
        calls = []
        self.assertEqual(self.run_repro(repo, only=["FOLD_STUDY_train.json", "DENSITY_STUDY_omega_r2.json"], calls=calls), [])
        self.assertEqual(sorted(c[0] for c in calls), ["DENSITY_STUDY_omega_r2.json", "FOLD_STUDY_train.json"])

    def test_a_name_that_is_not_a_reproduced_file_is_refused_and_nothing_runs(self):
        repo = self.repo()
        calls = []
        for bad in ("FOLD_STUDY_eval_sealed.json", VOID_NAME, PINNED_NAME, "nothing.json", "../x.json"):
            with self.assertRaises(ValueError):
                self.run_repro(repo, only=[bad], calls=calls)
        self.assertEqual(calls, [])

    def test_a_selected_file_that_is_missing_is_a_problem_and_an_unselected_one_is_not(self):
        repo = self.repo()
        (repo / STUDY / "DEV_COUNTS_F4.json").unlink()
        calls = []
        problems = self.run_repro(repo, only=["DENSITY_STUDY_omega_r2.json"], calls=calls)
        self.assertEqual(problems, [])
        problems = self.run_repro(repo, only=["DEV_COUNTS_F4.json"], calls=calls)
        self.assertEqual(problems, ["the selected file is missing: prereg/v06/DEV_COUNTS_F4.json"])
        self.assertEqual(self.run_repro(repo), ["the selected file is missing: prereg/v06/DEV_COUNTS_F4.json"])  # all five are selected by default

    def test_a_json_file_in_none_of_the_lists_or_in_two_is_a_problem(self):
        repo = self.repo()
        put(repo, f"{STUDY}/NEW_STUDY.json", "{}\n")
        self.assertEqual(self.run_repro(repo), ["prereg/v06/NEW_STUDY.json is in none of the lists of the reproduction check"])
        repo2 = self.repo()
        with mock.patch.object(PF, "SEALED", PF.SEALED + ("DENSITY_STUDY_omega_r2.json",)):
            self.assertEqual(self.run_repro(repo2), ["DENSITY_STUDY_omega_r2.json is in more than one list"])

    def test_the_manifest_and_the_provenance_file_are_outside_the_three_lists(self):
        repo = self.repo()
        put(repo, f"{STUDY}/FREEZE_v0.6.json", "{}\n")
        put(repo, f"{STUDY}/PROVENANCE_v0.6.json", "{}\n")
        self.assertEqual(self.run_repro(repo), [])
        put(repo, f"{STUDY}/reviews/R.json", "{}\n")  # not directly in the folder
        self.assertEqual(self.run_repro(repo), [])

    def test_a_missing_sealed_file_is_a_problem_and_a_sealed_file_is_never_opened(self):
        repo = self.repo()
        (repo / STUDY / SEALED[1]).unlink()
        self.assertEqual(self.run_repro(repo), [f"the sealed file is missing: prereg/v06/{SEALED[1]}"])
        repo2 = self.repo()
        opened = []
        real_open, real_hash = builtins.open, base.sha256_file

        def spy_open(file, *a, **kw):
            opened.append(str(file))
            return real_open(file, *a, **kw)

        def spy_hash(path):
            opened.append(str(path))
            return real_hash(path)

        with mock.patch.object(builtins, "open", spy_open), mock.patch.object(PF.base, "sha256_file", spy_hash), \
                mock.patch.object(Path, "read_text", lambda self, *a, **k: opened.append(str(self)) or "{}"), \
                mock.patch.object(Path, "read_bytes", lambda self, *a, **k: opened.append(str(self)) or b"{}"):
            try:
                self.run_repro(repo2)
            except Exception:
                pass
        self.assertTrue(opened)
        for name in SEALED:
            self.assertFalse([p for p in opened if name in p], name)

    def test_the_void_file_must_exist_with_the_pinned_hash_and_is_never_rerun(self):
        repo = self.repo()
        calls = []
        self.assertEqual(self.run_repro(repo, calls=calls), [])
        self.assertNotIn(VOID_NAME, [c[0] for c in calls])
        put(repo, f"{STUDY}/{VOID_NAME}", '{"void": 2}\n')
        self.assertEqual(self.run_repro(repo), [f"the void file's SHA-256 is not the pinned one: prereg/v06/{VOID_NAME}"])
        (repo / STUDY / VOID_NAME).unlink()
        self.assertEqual(self.run_repro(repo), [f"the void file is missing: prereg/v06/{VOID_NAME}"])

    def test_a_fresh_interpreter_with_the_repository_as_the_only_import_path_and_no_byte_code(self):
        repo = self.repo()
        put(repo, "audit/fxmod.py", "import json, os, sys\nout = sys.argv[sys.argv.index('--out') + 1]\n"
                                    "json.dump({'cwd': os.getcwd(), 'path': sys.path, 'nobytecode': sys.dont_write_bytecode, 'env': os.environ.get('PYTHONDONTWRITEBYTECODE'), "
                                    "'pythonpath': os.environ.get('PYTHONPATH'), 'args': sys.argv[1:]}, open(out, 'w'))\n")
        cwd = self.tmp / "work"
        cwd.mkdir()
        out = cwd / "o.json"
        with mock.patch.dict(os.environ, {"PYTHONPATH": str(self.tmp / "extra-path")}):
            code, err = PF.run_in_fresh_interpreter(repo, "audit.fxmod", ("density", "--n", "100"), out, cwd)
        self.assertEqual((code, err), (0, ""))
        seen = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(Path(seen["cwd"]).resolve(), cwd.resolve())
        self.assertTrue(seen["nobytecode"])
        self.assertEqual(seen["env"], "1")
        self.assertEqual(Path(seen["pythonpath"]).resolve(), repo.resolve())
        self.assertFalse([p for p in seen["path"] if "extra-path" in p])
        self.assertTrue([p for p in seen["path"] if Path(p).resolve() == repo.resolve()])
        self.assertEqual(seen["args"], ["density", "--n", "100", "--out", str(out)])
        self.assertEqual(list(repo.rglob("__pycache__")), [])
        self.assertEqual(list(cwd.rglob("__pycache__")), [])

    def test_a_failing_interpreter_reports_its_exit_code_and_error(self):
        repo = self.repo()
        put(repo, "audit/fxbad.py", "raise SystemExit('bad thing')\n")
        code, err = PF.run_in_fresh_interpreter(repo, "audit.fxbad", (), self.tmp / "o.json", self.tmp)
        self.assertEqual(code, 1)
        self.assertIn("bad thing", err)

    def test_the_timeout_is_as_wide_as_v05s(self):
        self.assertEqual(PF.TIMEOUT, 6 * 3600)

    def test_the_real_repository_is_only_read(self):
        before = real_state()
        self.assertEqual(PF.classification_problems(ROOT), [])
        self.assertEqual(real_state(), before)

    def test_the_real_classification_covers_the_real_files_exactly(self):
        names = sorted(p.name for p in (ROOT / STUDY).glob("*.json"))
        listed = sorted([r[0] for r in PF.REPRODUCED] + list(PF.SEALED) + [v[0] for v in self.real_void] + [p[0] for p in self.real_pinned] + list(PF.UNLISTED_JSON))
        self.assertEqual([n for n in names if n not in listed], [])
        for name in PF.SEALED + tuple(v[0] for v in self.real_void) + tuple(p[0] for p in self.real_pinned):
            self.assertIn(name, names)


# ------------------------------------------------------------------------------------------------ 5. the earlier manifests
class EarlierTests(FixtureCase):
    def test_the_three_fixture_manifests_verify(self):
        self.assertEqual(PF.check_earlier(self.repo()), [])

    def test_a_changed_file_is_found_in_each_manifest_that_lists_it(self):
        repo = self.repo()
        put(repo, "tesaron/mod.py", "def z():\n    return 7\n")
        problems = PF.check_earlier(repo)
        self.assertEqual(sorted(p.split(":")[0] for p in problems), ["prereg/FREEZE_v0.2.json", "prereg/v03/FREEZE_v0.3.json"])
        put(repo, "audit/old.py", "x\n")
        self.assertTrue(any(p.startswith("prereg/v05/FREEZE_v0.5.json") for p in PF.check_earlier(repo)))

    def test_a_missing_or_edited_manifest_is_a_problem(self):
        repo = self.repo()
        (repo / "prereg/v05/FREEZE_v0.5.json").unlink()
        self.assertEqual(PF.check_earlier(repo), ["cannot verify prereg/v05/FREEZE_v0.5.json: FileNotFoundError"])
        repo2 = self.repo()
        path = repo2 / "prereg/FREEZE_v0.2.json"
        path.write_bytes(path.read_bytes().replace(b'"core_sha256": "', b'"core_sha256": "0'))
        self.assertTrue(any("MANIFEST EDITED" in p for p in PF.check_earlier(repo2)))

    def test_the_real_earlier_manifests_verify_and_nothing_is_written(self):
        before = real_state()
        self.assertEqual(PF.check_earlier(ROOT), [])
        self.assertEqual(real_state(), before)

    def test_the_plain_verification_of_the_frozen_tool_is_used(self):
        with mock.patch.object(PF.base, "verify_manifest", wraps=PF.base.verify_manifest) as spy:
            PF.check_earlier(ROOT)
        self.assertEqual(len(spy.call_args_list), 3)
        for call in spy.call_args_list:
            self.assertEqual(len(call.args), 1)  # no --require-readonly: the plain verification


# ------------------------------------------------------------------------------------------------ the command
class MainTests(FixtureCase):
    def run_main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = PF.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_with_no_option_every_check_runs_and_reproduce_is_not_restricted(self):
        calls = []

        def make(name):
            def fake(*a, **kw):
                calls.append((name, a[1:], kw))
                return ([], []) if name == "tracked" else []

            return fake

        with mock.patch.multiple(PF, check_gate=make("gate"), check_tracked=make("tracked"), check_status=make("status"), check_reproduce=make("reproduce"),
                                 check_earlier=make("earlier"), check_provenance=make("provenance")):
            code, out, _ = self.run_main([])
        self.assertEqual(code, 0)
        self.assertEqual([c[0] for c in calls], list(PF.CHECKS))
        self.assertEqual(dict((c[0], c[1]) for c in calls)["reproduce"], (None, None, PF.run_in_fresh_interpreter, None))  # only, tmp_root, starter, keep_dir
        self.assertIn("PRE-FREEZE CHECK OK", out)

    def test_each_option_runs_its_check_alone_and_several_combine(self):
        for flag, name in (("--gate", "gate"), ("--tracked", "tracked"), ("--status", "status"), ("--reproduce", "reproduce"), ("--earlier", "earlier"),
                           ("--provenance", "provenance")):
            calls = []
            patches = {f"check_{n}": (lambda n=n: (lambda *a, **k: calls.append(n) or (([], []) if n == "tracked" else [])))() for n in PF.CHECKS}
            with mock.patch.multiple(PF, **patches):
                self.assertEqual(self.run_main([flag])[0], 0)
            self.assertEqual(calls, [name], flag)
        calls = []
        patches = {f"check_{n}": (lambda n=n: (lambda *a, **k: calls.append(n) or (([], []) if n == "tracked" else [])))() for n in PF.CHECKS}
        with mock.patch.multiple(PF, **patches):
            self.run_main(["--earlier", "--status"])
        self.assertEqual(calls, ["status", "earlier"])

    def test_only_goes_with_reproduce_and_unknown_names_are_a_usage_error(self):
        repo = self.repo()
        code, _, err = self.run_main(["--status", "--only", "DEV_COUNTS_F4.json", "--repo", str(repo)])
        self.assertEqual(code, 2)
        self.assertIn("--only needs --reproduce", err)
        code, _, err = self.run_main(["--reproduce", "--only", "nothing.json", "--repo", str(repo)])
        self.assertEqual(code, 2)
        self.assertIn("not a reproduced file", err)

    def test_exit_codes_0_1_2(self):
        repo = self.repo(FROZEN_STATUS)
        self.assertEqual(self.run_main(["--status", "--repo", str(repo)])[0], 0)
        self.assertEqual(self.run_main(["--status", "--repo", str(self.repo())])[0], 1)
        code, out, _ = self.run_main(["--status", "--repo", str(self.repo())])
        self.assertIn("PRE-FREEZE CHECK FAILED", out)
        self.assertEqual(self.run_main(["--tracked", "--repo", str(self.tmp / "no-such-repo")])[0], 2)

    def test_problems_are_printed_with_their_check_name(self):
        _, out, _ = self.run_main(["--status", "--repo", str(self.repo())])
        self.assertIn("[status] ", out)

    def test_the_commit_fetch_and_network_commands_are_never_used(self):
        source = (ROOT / "audit" / "v06" / "prefreeze_check.py").read_text(encoding="utf-8") + (ROOT / "audit" / "v06" / "freeze.py").read_text(encoding="utf-8")
        for banned in ('"commit"', '"fetch"', '"pull"', '"push"', '"clone"', '"remote"', '"add"', '"checkout"', '"reset"', '"tag"', '"stash"', "urllib", "socket", "http"):
            self.assertNotIn(banned, source)

    def test_a_tracked_check_on_a_fixture_leaves_the_repository_as_it_was(self):
        repo = self.repo()
        files, state = tree_state(repo), git_state(repo)
        self.run_main(["--tracked", "--status", "--earlier", "--repo", str(repo)])
        self.assertEqual(tree_state(repo), files)
        self.assertEqual(git_state(repo), state)


if __name__ == "__main__":
    unittest.main()
