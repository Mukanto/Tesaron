"""PREREG_v0.6 section 6.3 ("The driver") and Appendix A49, D6: the driver `audit.v06.gate.certify` and the content of GATE_TOOL.json, on a FIXTURE gate study in a
temporary folder. Nothing here runs the real study (no real development world is built) or writes under audit/: the certificate, GATE_TOOL.json and the study go to
temporary paths. The version lock is replaced by a fixed answer where the driver is run end to end (the lock itself is tested in test_v06_gate_lock)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

import audit.prefreeze_check as prefreeze
from audit.v06.gate import certify as CERT
from audit.v06.gate import common as G
from audit.v06.gate import lock as LOCK
from tests.test_v06_gate_common import fixture_structures, fixture_study_source
from tests.test_v06_gate_lock import Repo, rmtree
from truth_gate.sampling import stream_rng

ROOT = Path(__file__).resolve().parent.parent
HEAD = "1" * 40
IDENTITY = ("2" * 40, "tag", "3" * 40)
S = fixture_structures()


def quiet(fn, *args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fn(*args)
    return code, out.getvalue(), err.getvalue()


class ToolCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(rmtree, self.tmp)
        self.study = self.tmp / "fixture_study.py"
        self.study.write_bytes(fixture_study_source().encode("utf-8"))
        self.cert = self.tmp / "h1.cert.json"
        self.tool = self.tmp / "GATE_TOOL.json"


class HelperTests(ToolCase):
    def test_rewrite_lf_changes_only_crlf(self):
        path = self.tmp / "x.json"
        path.write_bytes(b'{"a": 1}\r\n{"b": 2}\r\n')
        self.assertTrue(CERT.rewrite_lf(path))
        self.assertEqual(path.read_bytes(), b'{"a": 1}\n{"b": 2}\n')
        self.assertFalse(CERT.rewrite_lf(path))
        self.assertFalse(CERT.rewrite_lf(self.tmp / "absent.json"))

    def test_the_paths_of_the_real_outputs_are_the_ones_the_prereg_names(self):
        self.assertEqual(CERT.cert_path("h1"), ROOT / "audit" / "v06" / "gate" / "h1.cert.json")
        self.assertEqual(CERT.HERE / "GATE_TOOL.json", ROOT / CERT.TOOL_REL)
        self.assertEqual(CERT.TOOL_REL, "audit/v06/gate/GATE_TOOL.json")
        self.assertEqual(CERT.study_path("h1"), ROOT / "audit" / "v06" / "gate" / "h1_study.py")
        self.assertEqual(CERT.IDS, ("h1",))

    def test_the_file_table_is_the_definition_of_the_frozen_prefreeze_check(self):
        table = CERT.file_hashes()
        self.assertEqual(table, prefreeze.gate_file_hashes(ROOT))
        self.assertIn("audit/v06/gate/common.py", table)
        self.assertTrue(all(k.startswith(("audit/", "tesaron/")) for k in table))
        self.assertFalse([k for k in table if "__pycache__" in k or k.endswith((".pyc", ".pyo", "GATE_TOOL.json", ".quick.cert.json"))])  # what it leaves out

    def test_outside_report_uses_the_study_budget_and_the_world_plus_generators(self):
        captured = {}

        def fake(structures, samples, make_rng):
            captured.update(structures=structures, samples=samples, first=make_rng(3).random(), second=make_rng(4).random())
            return {"h1_rejections": 0}

        with mock.patch.object(G, "outside_report", fake):
            CERT.outside_report(structures=S)
        self.assertEqual(captured["samples"], 100)
        self.assertIs(captured["structures"], S)
        self.assertEqual(captured["first"], stream_rng(20261105, "world:plus", 3).random())
        self.assertEqual(captured["second"], stream_rng(20261105, "world:plus", 4).random())
        direct = CERT.outside_report(structures=S, samples=5, base_seed=7)
        self.assertEqual(direct, G.outside_report(S, 5, lambda i: stream_rng(7, "world:plus", i)))
        self.assertEqual(direct["samples"], 5)

    def test_tool_payload_reads_the_certificate_and_records_the_identity_and_the_outside_report(self):
        cert = {"body": {"verdict": "FALSIFIABLE", "components": [{"flags": ["B", "A"]}, {"flags": ["A"]}, {"flags": []}]}, "body_sha256": "ab" * 32}
        (self.tmp / "h1.cert.json").write_text(json.dumps(cert), encoding="utf-8")
        outside = {"branch": "one_component_reversed", "samples": 100}
        payload = CERT.tool_payload(HEAD, IDENTITY, {"h1": 0}, outside, self.tmp)
        self.assertEqual(payload["certificates"], {"h1": {"verdict": "FALSIFIABLE", "body_sha256": "ab" * 32, "flags": ["A", "B"], "verify_exit": 0}})
        self.assertEqual((payload["kapi_oss_commit"], payload["tag"], payload["tag_object_sha"], payload["tag_object_type"], payload["tag_commit"]),
                         (HEAD, "v0.5.1", IDENTITY[0], "tag", IDENTITY[2]))
        self.assertEqual(payload["outside_report"], outside)
        self.assertEqual((payload["tool"], payload["tool_version"]), ("truth_gate", "0.5.1"))
        self.assertEqual(payload["files"], prefreeze.gate_file_hashes(ROOT))
        self.assertEqual(sorted(payload), ["certificates", "files", "kapi_oss_commit", "outside_report", "python", "tag", "tag_check", "tag_commit",
                                           "tag_object_sha", "tag_object_type", "tool", "tool_version"])

    def test_write_gate_tool_writes_sorted_json_with_lf_only(self):
        (self.tmp / "h1.cert.json").write_text(json.dumps({"body": {"verdict": "WEAK", "components": []}, "body_sha256": "cd" * 32}), encoding="utf-8")
        out = CERT.write_gate_tool(HEAD, IDENTITY, {"h1": 3}, {"h1_rejections": 1}, self.tool, self.tmp)
        raw = out.read_bytes()
        self.assertEqual(out, self.tool)
        self.assertNotIn(b"\r", raw)
        self.assertTrue(raw.endswith(b"\n"))
        doc = json.loads(raw)
        self.assertEqual(raw, (json.dumps(doc, indent=1, sort_keys=True) + "\n").encode("utf-8"))
        self.assertEqual(doc["certificates"]["h1"]["verify_exit"], 3)

    def test_the_lock_check_of_the_fields_accepts_a_tool_file_the_driver_wrote(self):
        cert = {"body": {"verdict": "FALSIFIABLE", "components": [{"flags": ["K2_B", "K2_A"]}, {"flags": ["K2_A"]}]}, "body_sha256": "ab" * 32}
        (self.tmp / "h1.cert.json").write_text(json.dumps(cert), encoding="utf-8")
        outside = G.outside_report(S, 100, lambda i: stream_rng(20261105, "world:plus", i))
        doc = CERT.tool_payload(HEAD, IDENTITY, {"h1": 0}, outside, self.tmp)
        self.assertEqual(doc["certificates"]["h1"]["flags"], LOCK.certificate_flags(cert))  # the one definition of the flags
        self.assertEqual(LOCK.check_gate_tool_fields(doc, IDENTITY, cert), [])
        self.assertEqual(doc["outside_report"], outside)

class RefusalTests(ToolCase):
    def test_no_study_or_an_unknown_study_or_option_is_a_usage_error_and_runs_nothing(self):
        with mock.patch.object(CERT.cli, "main", side_effect=AssertionError("must not run")), mock.patch.object(CERT, "check_checkout", side_effect=AssertionError):
            for argv in ([], ["--verify"], ["t2"], ["all"], ["h1", "--quick"], ["h1", "--tool-out"], ["h1", "--cert-out"], ["h1", "h2"]):
                code, _, _ = quiet(CERT.main, argv)
                self.assertEqual(code, 4, argv)

    def test_a_checkout_that_is_not_v0_5_1_stops_the_driver_before_anything_runs(self):
        repo = Repo(self.tmp, "kapi")  # clean trees and a tag of the right name, but not the identity of the real v0.5.1
        with mock.patch.object(CERT, "checkout_root", return_value=repo.root), mock.patch.object(CERT.cli, "main", side_effect=AssertionError("must not run")):
            code, out, err = quiet(CERT.main, ["h1", "--cert-out", str(self.cert)])
            self.assertEqual(code, 4)
            self.assertIn("refusing", err)
            self.assertIn("tag object", err)
            code, _, err = quiet(CERT.main, ["h1", "--verify", "--cert-out", str(self.cert), "--tool-out", str(self.tool)])
            self.assertEqual(code, 4)
        self.assertFalse(self.cert.exists() or self.tool.exists())

    def test_a_dirty_checkout_stops_the_driver_even_with_an_identity(self):
        repo = Repo(self.tmp, "kapi")
        repo.put("truth_gate/a.py", "dirty\n")
        with mock.patch.object(CERT, "checkout_root", return_value=repo.root), mock.patch.object(LOCK, "EXPECTED_TAG_IDENTITY", repo.identity()), \
                mock.patch.object(CERT.cli, "main", side_effect=AssertionError("must not run")):
            code, _, err = quiet(CERT.main, ["h1", "--cert-out", str(self.cert)])
        self.assertEqual(code, 4)
        self.assertIn("differ from tag", err)


class DriverEndToEndTests(ToolCase):
    """The driver on the fixture study: check, then verify with GATE_TOOL.json. The fixture certificate need not be FALSIFIABLE; only the plumbing is tested."""

    def test_check_then_verify_write_the_certificate_and_the_tool_file_to_the_given_paths_only(self):
        gate_dir = ROOT / "audit" / "v06" / "gate"
        listing = sorted(os.listdir(gate_dir))
        patches = [mock.patch.object(CERT, "STUDIES", {"h1": self.study}), mock.patch.object(CERT, "check_checkout", return_value=(HEAD, IDENTITY)),
                   mock.patch.object(CERT, "cert_path", lambda gid: self.cert),
                   mock.patch.object(CERT, "outside_report", lambda: G.outside_report(S, 100, lambda i: stream_rng(20261105, "world:plus", i)))]
        with contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            code1, out1, _ = quiet(CERT.main, ["h1"])
            self.assertTrue(self.cert.is_file())
            raw = self.cert.read_bytes()
            self.assertNotIn(b"\r", raw)  # LF on every machine
            body = json.loads(raw)
            self.assertEqual(body["body"]["m_comparisons"], 5)
            self.assertEqual(LOCK.check_certificate_fields(body, self.study), [])  # the fields the pre-freeze check pins hold for what the driver wrote
            code2, out2, _ = quiet(CERT.main, ["h1", "--verify", "--tool-out", str(self.tool)])
        self.assertEqual(code2, 0)  # the certificate verifies: the run is reproducible
        self.assertIn("identical to tag v0.5.1", out1)
        self.assertIn("one_component_reversed", out2)
        self.assertIn("outside the certificate", out2)
        doc = json.loads(self.tool.read_bytes())
        self.assertNotIn(b"\r", self.tool.read_bytes())
        entry = doc["certificates"]["h1"]
        self.assertEqual((entry["verdict"], entry["body_sha256"], entry["verify_exit"]), (body["body"]["verdict"], body["body_sha256"], code2))
        self.assertEqual((doc["kapi_oss_commit"], doc["tag_object_sha"], doc["tag_object_type"], doc["tag_commit"]), (HEAD, *IDENTITY))
        self.assertEqual(doc["outside_report"]["reversed_component"], "OC")
        self.assertEqual((doc["outside_report"]["samples"], doc["outside_report"]["branch"]), (100, "one_component_reversed"))
        self.assertEqual(doc["files"], prefreeze.gate_file_hashes(ROOT))
        self.assertEqual(LOCK.check_gate_tool_fields({**doc, "certificates": {"h1": {**entry, "verdict": "FALSIFIABLE", "verify_exit": 0}}}, IDENTITY), [])
        self.assertEqual(sorted(os.listdir(gate_dir)), listing)  # nothing was written under audit/v06/gate (no cert, no GATE_TOOL.json)
        self.assertIsInstance(code1, int)

    def test_verify_with_a_certificate_path_given_writes_no_tool_file(self):
        with mock.patch.object(CERT, "STUDIES", {"h1": self.study}), mock.patch.object(CERT, "check_checkout", return_value=(HEAD, IDENTITY)), \
                mock.patch.object(CERT, "outside_report", side_effect=AssertionError("must not run")):
            quiet(CERT.main, ["h1", "--cert-out", str(self.cert)])
            code, out, _ = quiet(CERT.main, ["h1", "--verify", "--cert-out", str(self.cert), "--tool-out", str(self.tool)])
        self.assertEqual(code, 0)
        self.assertFalse(self.tool.exists())

    def test_a_changed_certificate_fails_verification(self):
        with mock.patch.object(CERT, "STUDIES", {"h1": self.study}), mock.patch.object(CERT, "check_checkout", return_value=(HEAD, IDENTITY)):
            quiet(CERT.main, ["h1", "--cert-out", str(self.cert)])
            doc = json.loads(self.cert.read_bytes())
            doc["body"]["m_comparisons"] = 6
            self.cert.write_text(json.dumps(doc), encoding="utf-8")
            code, _, _ = quiet(CERT.main, ["h1", "--verify", "--cert-out", str(self.cert)])
        self.assertNotEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
