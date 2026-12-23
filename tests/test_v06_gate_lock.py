"""PREREG_v0.6 section 6.3 (D7, "A54's place") and Appendix A54: the version lock and the certificate and GATE_TOOL.json field checks of `audit.v06.gate.lock`, on
temporary git repositories. The expected tag identity is a PARAMETER of the checks (default: the production constants of D7 as corrected on 2026-12-07); the temporary repositories use their own."""

from __future__ import annotations

import ast
import copy
import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from audit.v06.gate import certify
from audit.v06.gate import lock as LOCK
from tests.test_v06_gate_common import fixture_structures

ROOT = Path(__file__).resolve().parent.parent
V05_CERT = ROOT / "audit" / "v05" / "gate" / "t2.cert.json"
HEX = "ab" * 20


def rmtree(path):
    def onerror(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)

    shutil.rmtree(path, onerror=onerror)


class Repo:
    """A temporary kapi-oss-like repository with truth_gate/, kapi/ and protocol/ and a tag."""

    def __init__(self, base: Path, name="kapi", annotated=True, tag=LOCK.TAG):
        self.root = base / name
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        for key, value in (("user.email", "t@example.invalid"), ("user.name", "t"), ("commit.gpgsign", "false"), ("tag.gpgsign", "false"),
                           ("core.autocrlf", "false")):
            self.git("config", key, value)
        for rel in ("truth_gate/a.py", "kapi/b.py", "protocol/c.md", "README.md", "docs/d.md"):
            self.put(rel, f"{rel}\n")
        self.commit("first")
        self.tag(tag, annotated)

    def git(self, *args):
        res = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True)
        assert res.returncode == 0, (args, res.stderr)
        return res.stdout.strip()

    def put(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def tag(self, name, annotated=True, force=False):
        args = ["tag"] + (["-f"] if force else []) + (["-a", name, "-m", "release"] if annotated else [name])
        self.git(*args)

    def identity(self):
        return LOCK.resolve_tag(self.root, LOCK.TAG)


class LockCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(rmtree, self.tmp)
        self.repo = Repo(self.tmp)
        self.expected = self.repo.identity()


class ResolveTagTests(LockCase):
    def test_an_annotated_tag_has_its_own_object_and_peels_to_the_commit(self):
        obj, kind, peeled = self.repo.identity()
        self.assertEqual(kind, "tag")
        self.assertEqual(peeled, self.repo.git("rev-parse", "HEAD"))
        self.assertNotEqual(obj, peeled)  # the tag object is not the commit
        self.assertEqual(self.repo.git("cat-file", "-t", obj), "tag")

    def test_a_lightweight_tag_is_the_commit_itself(self):
        other = Repo(self.tmp, "light", annotated=False)
        obj, kind, peeled = other.identity()
        self.assertEqual(kind, "commit")
        self.assertEqual(obj, peeled)
        self.assertEqual(peeled, other.git("rev-parse", "HEAD"))

    def test_a_missing_tag_or_checkout_is_a_lock_error(self):
        with self.assertRaises(LOCK.LockError):
            LOCK.resolve_tag(self.repo.root, "v9.9.9")
        with self.assertRaises(LOCK.LockError):
            LOCK.resolve_tag(self.tmp / "nowhere", LOCK.TAG)
        plain = self.tmp / "plain"
        plain.mkdir()
        with self.assertRaises(LOCK.LockError):
            LOCK.resolve_tag(plain, LOCK.TAG)

    def test_a_branch_of_the_same_name_does_not_stand_for_the_tag(self):
        self.repo.put("README.md", "moved\n")
        self.repo.commit("second")
        self.repo.git("branch", LOCK.TAG)  # a branch v0.5.1 at the new commit
        self.assertEqual(self.repo.identity(), self.expected)  # `refs/tags/` is explicit

    def test_resolve_tag_runs_only_read_only_commands(self):
        before = self.repo.git("for-each-ref")
        self.repo.identity()
        self.assertEqual(self.repo.git("for-each-ref"), before)


class TagIdentityTests(LockCase):
    def test_the_expected_identity_passes_and_the_resolved_triple_is_returned(self):
        self.assertEqual(LOCK.check_tag_identity(self.repo.root, LOCK.TAG, self.expected), self.expected)

    def test_each_of_the_three_values_alone_wrong_is_refused(self):
        for k in range(3):
            wrong = list(self.expected)
            wrong[k] = HEX if k != 1 else "commit"
            with self.assertRaises(LOCK.LockError, msg=k):
                LOCK.check_tag_identity(self.repo.root, LOCK.TAG, tuple(wrong))

    def test_an_expected_identity_that_is_none_or_malformed_always_refuses(self):
        for bad in (None, [], list(self.expected), self.expected[:2], (1, 2, 3), "abc", self.expected + ("x",)):
            with self.assertRaises(LOCK.LockError, msg=repr(bad)):
                LOCK.check_tag_identity(self.repo.root, LOCK.TAG, bad)

    def test_a_moved_tag_is_refused(self):
        self.repo.put("README.md", "moved\n")
        self.repo.commit("second")
        self.repo.tag(LOCK.TAG, annotated=True, force=True)  # the same name on the new commit: a new tag object, another peeled commit
        with self.assertRaises(LOCK.LockError):
            LOCK.check_tag_identity(self.repo.root, LOCK.TAG, self.expected)
        self.assertNotEqual(self.repo.identity(), self.expected)

    def test_a_tag_turned_lightweight_is_refused_even_on_the_same_commit(self):
        self.repo.git("tag", "-d", LOCK.TAG)
        self.repo.tag(LOCK.TAG, annotated=False)
        self.assertEqual(self.repo.identity()[2], self.expected[2])  # the same commit
        with self.assertRaises(LOCK.LockError):
            LOCK.check_tag_identity(self.repo.root, LOCK.TAG, self.expected)

    def test_a_tag_created_again_on_the_same_commit_is_refused_by_the_tag_object_check_alone(self):
        self.repo.git("tag", "-d", LOCK.TAG)
        self.repo.git("tag", "-a", LOCK.TAG, "-m", "a different message")  # the same commit, a new tag object
        obj, kind, peeled = self.repo.identity()
        self.assertEqual((kind, peeled), (self.expected[1], self.expected[2]))  # the type and the commit are as before
        self.assertNotEqual(obj, self.expected[0])  # only the object differs
        with self.assertRaises(LOCK.LockError) as cm:
            LOCK.check_tag_identity(self.repo.root, LOCK.TAG, self.expected)
        self.assertIn("tag object", str(cm.exception))

    def test_a_lightweight_tag_is_refused_by_the_type_check_alone(self):
        commit = self.expected[2]
        self.repo.git("tag", "-d", LOCK.TAG)
        self.repo.tag(LOCK.TAG, annotated=False)
        self.assertEqual(self.repo.identity(), (commit, "commit", commit))
        with self.assertRaises(LOCK.LockError) as cm:
            LOCK.check_tag_identity(self.repo.root, LOCK.TAG, (commit, "tag", commit))  # the sha equal, the object type is the only difference
        self.assertIn("type", str(cm.exception))
        LOCK.check_tag_identity(self.repo.root, LOCK.TAG, (commit, "commit", commit))  # (the same value would pass only as a lightweight identity)

    def test_a_tag_moved_to_another_commit_matches_neither_sha(self):
        self.repo.put("README.md", "moved" + chr(10))
        self.repo.commit("second")
        self.repo.tag(LOCK.TAG, annotated=True, force=True)
        obj, kind, peeled = self.repo.identity()
        self.assertEqual(kind, "tag")
        self.assertNotEqual((obj, peeled), (self.expected[0], self.expected[2]))
        self.assertNotEqual(obj, self.expected[0])
        self.assertNotEqual(peeled, self.expected[2])

    def test_the_tag_object_taken_for_the_commit_refuses_the_right_checkout(self):
        """PREREG D7 names f45d5c60... as the "tag commit"; that is a tag OBJECT. Applied literally (the object as the peeled commit), the lock rejects the
        correct checkout: the error that the author's option (a) of 2026-12-07 corrected."""
        obj, kind, peeled = self.expected
        with self.assertRaises(LOCK.LockError):
            LOCK.check_tag_identity(self.repo.root, LOCK.TAG, (obj, kind, obj))
        LOCK.check_tag_identity(self.repo.root, LOCK.TAG, (obj, kind, peeled))


class TreeTests(LockCase):
    def test_a_clean_checkout_passes_and_returns_the_head_commit(self):
        self.assertEqual(LOCK.check_trees(self.repo.root), self.repo.git("rev-parse", "HEAD"))

    def test_a_change_outside_the_three_trees_does_not_matter(self):
        self.repo.put("README.md", "edited\n")
        self.repo.put("docs/new.md", "new\n")
        self.repo.git("add", "docs/new.md")
        self.repo.commit("outside")
        LOCK.check_trees(self.repo.root)
        self.repo.put("README.md", "edited again\n")  # an uncommitted change outside
        self.repo.put("scratch.txt", "x\n")  # untracked outside
        LOCK.check_trees(self.repo.root)

    def test_a_modified_staged_or_untracked_file_in_each_tree_is_refused(self):
        for tree in LOCK.TREES:
            rel = {"truth_gate": "truth_gate/a.py", "kapi": "kapi/b.py", "protocol": "protocol/c.md"}[tree]
            # modified in the working tree
            self.repo.put(rel, "changed\n")
            with self.assertRaises(LOCK.LockError, msg=f"modified {tree}"):
                LOCK.check_trees(self.repo.root)
            # staged
            self.repo.git("add", rel)
            with self.assertRaises(LOCK.LockError, msg=f"staged {tree}"):
                LOCK.check_trees(self.repo.root)
            self.repo.git("reset", "-q", "--hard")
            LOCK.check_trees(self.repo.root)
            # untracked
            self.repo.put(f"{tree}/untracked.txt", "x\n")
            with self.assertRaises(LOCK.LockError, msg=f"untracked {tree}"):
                LOCK.check_trees(self.repo.root)
            (self.repo.root / tree / "untracked.txt").unlink()
            LOCK.check_trees(self.repo.root)

    def test_a_committed_change_that_differs_from_the_tag_is_refused(self):
        for tree, rel in (("truth_gate", "truth_gate/a.py"), ("kapi", "kapi/b.py"), ("protocol", "protocol/c.md")):
            repo = Repo(self.tmp, f"c_{tree}")
            repo.put(rel, "later\n")
            repo.commit("after the tag")  # clean but different from the tag
            with self.assertRaises(LOCK.LockError, msg=tree):
                LOCK.check_trees(repo.root)

    def test_a_deleted_tracked_file_and_a_missing_tag_and_a_non_checkout_are_refused(self):
        (self.repo.root / "kapi" / "b.py").unlink()
        with self.assertRaises(LOCK.LockError):
            LOCK.check_trees(self.repo.root)
        with self.assertRaises(LOCK.LockError):
            LOCK.check_trees(Repo(self.tmp, "other").root, "v9.9.9")
        with self.assertRaises(LOCK.LockError):
            LOCK.check_trees(self.tmp / "nowhere")

    def test_the_whole_lock_returns_the_commit_and_the_identity(self):
        head, identity = LOCK.check_checkout(self.repo.root, LOCK.TAG, self.expected)
        self.assertEqual((head, identity), (self.repo.git("rev-parse", "HEAD"), self.expected))
        self.repo.put("kapi/b.py", "dirty\n")
        with self.assertRaises(LOCK.LockError):
            LOCK.check_checkout(self.repo.root, LOCK.TAG, self.expected)


class ProductionConstantTests(LockCase):
    OBJECT, COMMIT = "f45d5c6078e93f895f2488497ede110f5b506709", "0aed4249f9023a449ee7efc86d17c090777f5eac"

    def test_the_production_identity_is_the_one_of_the_corrected_d7(self):
        self.assertEqual(LOCK.TAG, "v0.5.1")
        self.assertEqual((LOCK.TAG_OBJECT_SHA, LOCK.TAG_OBJECT_TYPE, LOCK.TAG_COMMIT_SHA), (self.OBJECT, "tag", self.COMMIT))
        self.assertEqual(LOCK.EXPECTED_TAG_IDENTITY, (self.OBJECT, "tag", self.COMMIT))  # the order of resolve_tag: object, type, peeled commit
        self.assertNotEqual(LOCK.TAG_OBJECT_SHA, LOCK.TAG_COMMIT_SHA)  # two different values: the object and the commit it peels to

    def test_the_default_expected_identity_is_the_production_one_and_no_other_checkout_passes_it(self):
        self.assertIs(LOCK.check_tag_identity.__defaults__[1], LOCK.EXPECTED_TAG_IDENTITY)
        self.assertIs(LOCK.check_checkout.__defaults__[1], LOCK.EXPECTED_TAG_IDENTITY)
        with self.assertRaises(LOCK.LockError):
            LOCK.check_checkout(self.repo.root)  # a perfect temporary checkout, but not v0.5.1 itself
        with self.assertRaises(LOCK.LockError):
            LOCK.check_tag_identity(self.repo.root)
        with self.assertRaises(LOCK.LockError):
            LOCK.check_checkout(self.repo.root, LOCK.TAG, None)  # an expected identity of None never passes

    def test_the_driver_takes_the_production_identity(self):
        with mock.patch.object(certify, "checkout_root", return_value=self.repo.root):
            with self.assertRaises(ValueError):
                certify.check_checkout()
        with mock.patch.object(certify, "checkout_root", return_value=self.repo.root), mock.patch.object(LOCK, "check_checkout") as lock_check:
            certify.check_checkout()
        lock_check.assert_called_once_with(self.repo.root, "v0.5.1", LOCK.EXPECTED_TAG_IDENTITY)

    def test_the_three_commands_on_the_real_checkout_give_the_production_values(self):
        root = certify.checkout_root()
        def git(*args):
            return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True).stdout.strip()

        self.assertEqual(git("cat-file", "-t", "refs/tags/v0.5.1"), "tag")
        self.assertEqual(git("rev-parse", "--verify", "refs/tags/v0.5.1"), self.OBJECT)
        self.assertEqual(git("rev-parse", "--verify", "refs/tags/v0.5.1^{commit}"), self.COMMIT)
        self.assertEqual(LOCK.resolve_tag(root, LOCK.TAG), LOCK.EXPECTED_TAG_IDENTITY)

    def test_the_real_checkout_passes_the_whole_lock_with_read_only_commands(self):
        head, identity = LOCK.check_checkout(certify.checkout_root())
        self.assertEqual(identity, LOCK.EXPECTED_TAG_IDENTITY)
        self.assertEqual(len(head), 40)


def seal(cert: dict) -> dict:
    """The certificate with `body_sha256` of its body (Truth_Gate's own function), as the tool writes it."""
    cert["body_sha256"] = LOCK.truth_gate_body_sha256(cert["body"])
    return cert


H1_STUDY = ROOT / "audit" / "v06" / "gate" / "h1_study.py"
H1_NAME = "H1: the equal-weight mean of the component AUCs of the L arm exceeds 0.50 over the 30 development worlds"  # the name in that file


class CertificateFieldTests(unittest.TestCase):
    def good(self) -> dict:
        return seal({"body": {"m_comparisons": 5, "alpha_per_bound": 0.005, "tool_version": "0.5.1", "mode": "full",
                              "study": {"name": H1_NAME, "module_sha256": hashlib.sha256(H1_STUDY.read_bytes()).hexdigest(),
                                        "budget": {"samples": 100, "base_seed": 20261105}, "targets": {"power": 0.80, "size": 0.05}}}})

    def test_a_good_certificate_has_no_problem(self):
        self.assertEqual(LOCK.check_certificate_fields(self.good()), [])

    def test_the_certificate_of_v05_has_the_checked_fields_in_the_checked_places(self):
        cert = json.loads(V05_CERT.read_text(encoding="utf-8"))  # a real Truth_Gate 0.5.1 certificate: the paths and values are the same
        problems = LOCK.check_certificate_fields(cert)  # 2026-12-23: it is the certificate of another study: the two study fields, and only they
        self.assertEqual([p.split(" is ")[0] for p in problems], ["study.name", "study.module_sha256"], problems)

    def test_the_study_name_and_the_hash_of_the_study_file_are_checked(self):
        for key, value in (("name", H1_NAME + " "), ("module_sha256", "0" * 64)):
            cert = self.good()
            cert["body"]["study"][key] = value
            problems = LOCK.check_certificate_fields(seal(cert))
            self.assertEqual(len(problems), 1, problems)
            self.assertIn(f"study.{key}", problems[0])
            del cert["body"]["study"][key]
            self.assertEqual(LOCK.check_certificate_fields(seal(cert)), [f"study.{key} is missing"])
        with tempfile.TemporaryDirectory() as tmp:  # another study file: its name and its bytes are asked for
            other = Path(tmp) / "study.py"
            other.write_bytes(b'S = Study(name="another")\n')
            cert = self.good()
            self.assertEqual(len(LOCK.check_certificate_fields(cert, other)), 2)
            cert["body"]["study"].update(name="another", module_sha256=hashlib.sha256(other.read_bytes()).hexdigest())
            self.assertEqual(LOCK.check_certificate_fields(seal(cert), other), [])
            self.assertEqual(len(LOCK.check_certificate_fields(cert, Path(tmp) / "none.py")), 1)

    def test_a_body_edited_after_the_tool_wrote_it_is_refused(self):
        cert = self.good()
        cert["body"]["verdict"] = "FALSIFIABLE"  # any change of the body, also of a field that is not itself checked
        self.assertEqual(LOCK.check_certificate_fields(cert), ["body_sha256 differs from the hash of the body"])
        del cert["body_sha256"]
        self.assertEqual(LOCK.check_certificate_fields(cert), ["body_sha256 is missing"])
        cert = self.good()
        with mock.patch.object(LOCK, "truth_gate_body_sha256", None):  # fail closed
            self.assertEqual(len(LOCK.check_certificate_fields(cert)), 1)

    def test_each_field_alone_wrong_is_a_problem_of_its_own(self):
        wrong = {("body", "m_comparisons"): 4, ("body", "alpha_per_bound"): 0.025, ("body", "study", "budget", "samples"): 99,
                 ("body", "study", "budget", "base_seed"): 20261104, ("body", "study", "targets", "power"): 0.79, ("body", "study", "targets", "size"): 0.06,
                 ("body", "tool_version"): "0.5.2", ("body", "mode"): "quick"}
        self.assertEqual(set(wrong), {path for path, _ in LOCK.CERT_EXPECTED})
        for path, value in wrong.items():
            cert = self.good()
            node = cert
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] = value
            problems = LOCK.check_certificate_fields(seal(cert))
            self.assertEqual(len(problems), 1, (path, problems))
            self.assertIn(path[-1], problems[0])

    def test_each_field_missing_or_of_another_type_is_a_problem(self):
        for path, want in LOCK.CERT_EXPECTED:
            cert = self.good()
            node = cert
            for key in path[:-1]:
                node = node[key]
            del node[path[-1]]
            self.assertEqual(len(LOCK.check_certificate_fields(seal(cert))), 1, path)
            for other in (str(want), True, None, [want]):
                if type(other) is type(want) and other == want:
                    continue  # the string field's own value
                cert = self.good()
                node = cert
                for key in path[:-1]:
                    node = node[key]
                node[path[-1]] = other
                self.assertEqual(len(LOCK.check_certificate_fields(seal(cert))), 1, (path, other))
        self.assertTrue(LOCK.check_certificate_fields({}))
        self.assertTrue(LOCK.check_certificate_fields({"body": []}))

    def test_a_float_for_an_integer_field_and_an_integer_for_a_float_field_are_refused(self):
        cert = self.good()
        cert["body"]["m_comparisons"] = 5.0
        self.assertEqual(len(LOCK.check_certificate_fields(seal(cert))), 1)
        cert = self.good()
        cert["body"]["study"]["targets"]["power"] = 1
        self.assertEqual(len(LOCK.check_certificate_fields(seal(cert))), 1)


class GateToolFieldTests(LockCase):
    """PREREG D6 and A54: every field of GATE_TOOL.json is checked, each wrong field alone gives exactly one problem."""

    CERT = {"body": {"verdict": "FALSIFIABLE", "components": [{"flags": ["B", "A"]}, {"flags": ["A"]}, {"flags": []}]}, "body_sha256": "cd" * 32}

    def good(self) -> dict:
        obj, kind, peeled = self.expected
        return {"tool": "truth_gate", "tool_version": "0.5.1", "tag": "v0.5.1", "tag_object_sha": obj, "tag_object_type": kind, "tag_commit": peeled,
                "tag_check": "truth_gate/, kapi/ and protocol/ identical to the tag and clean", "python": "3.14.2 (tags/v3.14.2)", "kapi_oss_commit": HEX,
                "certificates": {"h1": {"verdict": "FALSIFIABLE", "body_sha256": "cd" * 32, "flags": ["A", "B"], "verify_exit": 0}},
                "outside_report": {"branch": "one_component_reversed", "reversed_component": "OC", "samples": 100, "h1_rejections": 57,
                                   "statement": LOCK.OUTSIDE_STATEMENT},
                "files": {"audit/v06/gate/common.py": "ab" * 32, "tesaron/worlds/generator.py": "cd" * 32}}

    def problems(self, doc, cert="none"):
        return LOCK.check_gate_tool_fields(doc, self.expected, copy.deepcopy(self.CERT) if cert == "default" else None)

    def only_one(self, doc, label, cert="none"):
        found = self.problems(doc, cert)
        self.assertEqual(len(found), 1, (label, found))
        return found[0]

    def test_a_good_record_has_no_problem_with_and_without_the_certificate(self):
        self.assertEqual(self.problems(self.good()), [])
        self.assertEqual(self.problems(self.good(), "default"), [])
        self.assertEqual(LOCK.certificate_flags(self.CERT), ["A", "B"])  # the sorted union of the components' flags

    def test_a_missing_expected_identity_is_always_a_problem(self):
        self.assertTrue(LOCK.check_gate_tool_fields(self.good(), None))

    def test_a_record_that_is_not_an_object_is_one_problem(self):
        self.assertEqual(LOCK.check_gate_tool_fields([], self.expected), ["GATE_TOOL.json is not an object"])

    def test_each_identity_field_alone_wrong_or_missing_is_one_problem(self):
        changes = {"tool": "other", "tool_version": "0.5.0", "tag": "v0.5.0", "tag_object_sha": HEX, "tag_object_type": "commit", "tag_commit": HEX,
                   "kapi_oss_commit": "xyz"}
        for key, value in changes.items():
            doc = self.good()
            doc[key] = value
            self.only_one(doc, key)
            doc = self.good()
            del doc[key]
            self.only_one(doc, f"missing {key}")
        for bad in ("A" * 40, "a" * 39, "a" * 41, 5, None):
            doc = self.good()
            doc["kapi_oss_commit"] = bad
            self.only_one(doc, repr(bad))

    def test_tag_check_and_python_must_be_non_empty_text(self):
        for key in ("tag_check", "python"):
            for bad in ("", "   ", 5, None, ["x"]):
                doc = self.good()
                doc[key] = bad
                self.assertIn(key, self.only_one(doc, (key, bad)))
            doc = self.good()
            del doc[key]
            self.assertIn(key, self.only_one(doc, f"missing {key}"))

    def test_the_certificate_entry_alone_wrong_is_one_problem(self):
        for key, value in (("verdict", "WEAK"), ("verdict", "NOT_FALSIFIABLE"), ("verdict", "UNDEFINED"), ("verify_exit", 1), ("verify_exit", False),
                           ("verify_exit", None), ("verify_exit", "0"), ("body_sha256", "zz"), ("body_sha256", "CD" * 32), ("body_sha256", 5)):
            doc = self.good()
            doc["certificates"]["h1"][key] = value
            self.only_one(doc, (key, value))
        doc = self.good()
        del doc["certificates"]["h1"]
        self.only_one(doc, "no entry")
        doc = self.good()
        doc["certificates"] = []
        self.only_one(doc, "certificates not an object")
        doc = self.good()
        del doc["certificates"]
        self.only_one(doc, "no certificates")

    def test_flags_must_be_a_sorted_list_of_distinct_strings(self):
        for bad in (["B", "A"], ["A", "A", "B"], ["A", 1], [1, 2], "A", None, ("A", "B"), {"A": 1}):
            doc = self.good()
            doc["certificates"]["h1"]["flags"] = bad
            self.assertIn("flags", self.only_one(doc, repr(bad)))
        doc = self.good()
        del doc["certificates"]["h1"]["flags"]
        self.assertIn("flags", self.only_one(doc, "missing flags"))
        for good_flags in ([], ["A"], ["A", "B", "K2_X"]):
            doc = self.good()
            doc["certificates"]["h1"]["flags"] = good_flags
            self.assertEqual(self.problems(doc), [], good_flags)  # without the certificate only the form is checked

    def test_with_the_certificate_the_flags_must_be_the_union_of_its_component_flags(self):
        for flags in ([], ["A"], ["A", "B", "C"], ["B"]):
            doc = self.good()
            doc["certificates"]["h1"]["flags"] = flags
            self.assertIn("flags", self.only_one(doc, flags, "default"))
        doc = self.good()
        doc["certificates"]["h1"]["flags"] = ["B", "A"]  # a form problem, and no comparison on top of it
        self.assertIn("sorted", self.only_one(doc, "unsorted", "default"))

    def test_with_the_certificate_the_verdict_must_equal_the_certificates(self):
        cert = copy.deepcopy(self.CERT)
        cert["body"]["verdict"] = "WEAK"
        found = LOCK.check_gate_tool_fields(self.good(), self.expected, cert)  # the record says FALSIFIABLE, the certificate WEAK
        self.assertEqual(len(found), 1)
        self.assertIn("differs from the certificate's", found[0])
        doc = self.good()
        doc["certificates"]["h1"]["verdict"] = "WEAK"  # equal to the certificate's, but the pass condition is FALSIFIABLE: one problem
        found = LOCK.check_gate_tool_fields(doc, self.expected, cert)
        self.assertEqual(len(found), 1)
        self.assertIn("FALSIFIABLE", found[0])

    def test_with_the_certificate_the_hash_must_equal_the_certificates(self):
        cert = copy.deepcopy(self.CERT)
        cert["body_sha256"] = "ef" * 32
        found = LOCK.check_gate_tool_fields(self.good(), self.expected, cert)
        self.assertEqual(len(found), 1)
        self.assertIn("body_sha256", found[0])

    def test_a_certificate_without_a_usable_body_is_one_problem(self):
        for cert in ({"body_sha256": "cd" * 32}, {"body": {}, "body_sha256": "cd" * 32}, {"body": {"verdict": "FALSIFIABLE"}, "body_sha256": "cd" * 32},
                     {"body": [], "body_sha256": "cd" * 32}):
            found = LOCK.check_gate_tool_fields(self.good(), self.expected, cert)
            self.assertEqual(len(found), 1, cert)
            self.assertIn("certificate given for the comparison", found[0])

    def test_the_outside_report_alone_wrong_is_one_problem_per_field(self):
        wrong = {"branch": ("one_component", "", None, 5), "reversed_component": ("OR", "D", "oc", None), "samples": (99, 101, 100.0, "100", True, None, 0),
                 "h1_rejections": (-1, 101, 1.5, "57", None, True, False), "statement": ("outside the certificate", "", None, LOCK.OUTSIDE_STATEMENT + " ")}
        for key, values in wrong.items():
            for value in values:
                doc = self.good()
                doc["outside_report"][key] = value
                if key == "samples" and value == 0:
                    doc["outside_report"]["h1_rejections"] = 0  # 57 rejections of 0 samples would be a second, true problem
                found = self.problems(doc)
                self.assertEqual(len(found), 1, (key, value, found))
                self.assertIn(key, found[0])
            doc = self.good()
            del doc["outside_report"][key]
            self.assertEqual(len(self.problems(doc)), 1, f"missing {key}")

    def test_the_rejections_may_be_zero_or_all_of_the_samples_but_not_more(self):
        for value in (0, 57, 100):
            doc = self.good()
            doc["outside_report"]["h1_rejections"] = value
            self.assertEqual(self.problems(doc), [], value)
        doc = self.good()
        doc["outside_report"]["h1_rejections"] = 101
        self.only_one(doc, 101)

    def test_the_outside_report_missing_or_not_an_object_is_one_problem(self):
        for bad in (None, [], "x", 5):
            doc = self.good()
            doc["outside_report"] = bad
            self.only_one(doc, repr(bad))
        doc = self.good()
        del doc["outside_report"]
        self.only_one(doc, "missing")

    def test_the_statement_is_one_constant_used_by_the_report_and_by_the_check(self):
        from audit.v06.gate import common as G

        report = G.outside_report(fixture_structures(), 1, lambda i: __import__("numpy").random.default_rng(i))
        self.assertIs(report["statement"], LOCK.OUTSIDE_STATEMENT)
        self.assertEqual((report["branch"], report["reversed_component"]), (LOCK.OUTSIDE_BRANCH, LOCK.OUTSIDE_COMPONENT))
        count = 0
        for path in (ROOT / "audit" / "v06" / "gate").glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Constant) and node.value == LOCK.OUTSIDE_STATEMENT:
                    count += 1
        self.assertEqual(count, 1)  # written once (in lock.py), never a second time

    def test_the_file_table_alone_wrong_is_one_problem_per_rule(self):
        bad_tables = {
            "empty": {}, "not an object": ["audit/a.py"], "missing": None,
            "a key outside audit and tesaron": {"docs/a.md": "ab" * 32}, "a key with a leading slash": {"/audit/a.py": "ab" * 32},
            "a key with a backslash": {"audit\\a.py": "ab" * 32}, "a key that climbs": {"audit/../x.py": "ab" * 32}, "a key that is not text": {5: "ab" * 32},
            "a GATE_TOOL.json": {"audit/v06/gate/GATE_TOOL.json": "ab" * 32}, "another GATE_TOOL.json": {"audit/v05/gate/GATE_TOOL.json": "ab" * 32},
            "a value in capitals": {"audit/a.py": "AB" * 32}, "a short value": {"audit/a.py": "ab" * 31}, "a value that is not text": {"audit/a.py": 5},
            "a value that is None": {"audit/a.py": None},
        }
        for label, table in bad_tables.items():
            doc = self.good()
            if table is None:
                del doc["files"]
            else:
                doc["files"] = table
            found = self.problems(doc)
            self.assertEqual(len(found), 1, (label, found))
            self.assertIn("files", found[0])

    def test_the_file_table_is_not_compared_with_the_tree(self):
        doc = self.good()
        doc["files"] = {"audit/never_existed.py": "00" * 32, "tesaron/neither.py": "ff" * 32}  # well formed, but not the current tree: that is the pre-freeze check's job
        self.assertEqual(self.problems(doc), [])

    def test_the_input_is_not_modified(self):
        doc = self.good()
        before = copy.deepcopy(doc)
        LOCK.check_gate_tool_fields(doc, self.expected, copy.deepcopy(self.CERT))
        self.assertEqual(doc, before)


if __name__ == "__main__":
    unittest.main()
