"""PREREG_v0.6 section 8, "The rehearsal of the freeze path" (2026-12-23; Appendix A, A62): steps 9 and 10 with real git in a temporary copy of the
tree, with a local bare repository as the public one and a test salt: the manifest, the freeze record, the freeze commit, the clone check, the
addendum, the salt commit and every pre-run check up to the start, where it stops. It also shows the refusals: a record with a second commit, a
file added after the freeze, another URL, a wrong id or date in the addendum.

It generates no world and reads no label. It works before and after the certificate and the freeze: what is missing in the tree is made in the
copy, and what a freeze or a run would have left in it is left out. The four sealed development files are not opened: the copy holds stand-ins
(the chain and the clone check compare the copy's files with the copy's manifest only). Of the real repository only its list of files is read."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from audit.v06 import clone_verify as CV
from audit.v06 import freeze as F
from audit.v06 import provenance as P
from audit.v06.confirm import attempts as AT
from audit.v06.confirm import chain as CH
from audit.v06.confirm import run_v06 as RUN
from audit.v06.confirm import runlog as RUNLOG
from audit.v06.confirm import salt as SALT
from audit.v06.confirm import seal as SEAL

ROOT = Path(__file__).resolve().parent.parent
SKIP_GIT = os.environ.get("TESARON_SKIP_GIT_TESTS") == "1"
SALT_HEX = "5a" * 32  # a test salt
RECORD_REL = "prereg/v06/FREEZE_RECORD.md"
ENTRY_REL = "audit/v06/confirm/run_v06.py"
LEFT_OUT = ("prereg/v06/FREEZE_v0.6.json", RECORD_REL)  # and all of run/v06/
SEALED_NAMES = ("FOLD_STUDY_eval_sealed.json", "PLASMODE_sealed.json", "PLASMODE_sealed_run2.json", "PLASMODE_sealed_run3.json")
FREEZE_DATE, SEEN, DRAWN = "2026-12-02T12:00:00Z", "2026-12-04T09:59:00+00:00", "2026-12-04T10:00:00+00:00"


class StopAtStart(RuntimeError):
    """Raised in place of the write of the start event: every pre-run check has passed, and nothing is started."""


class StoppingLog(RUNLOG.RunLog):
    def append(self, event: dict) -> dict:
        if event.get("event") == "started":
            raise StopAtStart()
        return super().append(event)


def rmtree(path) -> None:
    def onexc(function, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        function(p)

    shutil.rmtree(path, onexc=onexc)


def git(repo: Path, *args: str, date: str | None = None) -> str:
    env = None if date is None else {**os.environ, "GIT_COMMITTER_DATE": date, "GIT_AUTHOR_DATE": date}
    res = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, env=env)
    if res.returncode != 0:
        raise AssertionError((args, res.stderr))
    return res.stdout.strip()


def commit(repo: Path, message: str, date: str | None = None) -> str:
    git(repo, "add", "-A", "-f")
    git(repo, "commit", "-q", "-m", message, date=date)
    return git(repo, "rev-parse", "HEAD")


def push(repo: Path) -> None:
    git(repo, "push", "-q", "origin", "HEAD:refs/heads/main")


def copy_tree(target: Path) -> None:
    """The files of the working tree that git tracks or would add (read-only git in the real repository), without what a freeze or a run leaves."""
    res = subprocess.run(["git", "--no-optional-locks", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                         capture_output=True, check=True)
    for rel in sorted({name.decode("utf-8") for name in res.stdout.split(b"\0") if name}):
        if rel in LEFT_OUT or rel.startswith("run/v06/"):
            continue
        out = target / rel
        if rel.startswith("prereg/v06/") and rel.rsplit("/", 1)[1] in SEALED_NAMES:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(b'{"stand-in": true}\n')  # the sealed file is not opened
        elif (ROOT / rel).is_file():
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, out)  # the bytes, never the read-only attribute


def record_text(core: str) -> str:
    return ("# Freeze record (rehearsal in a temporary copy)\n\n"
            f"- Core hash: `{core}`\n- Author's approval: a test text.\n- Checks of step 8: command, exit status, last line: a test text.\n")


def addendum(digest: str, commit_id: str, date: str) -> str:
    return ("\n## Salt drawn (addendum)\n\n| Item | Value |\n|---|---|\n"
            f"| Salt digest (SHA-256 of the decoded 32 bytes) | `{digest}` |\n| Freeze commit | `{commit_id}` |\n| Freeze commit date | `{date}` |\n")


class Frozen:
    """The state after the freeze commit: the copy, the bare public repository and what the checks need."""

    def __init__(self, folder: Path):
        self.repo, self.remote = folder / "repo", folder / "public.git"
        self.repo.mkdir(parents=True)
        copy_tree(self.repo)
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.remote)], check=True, capture_output=True)
        git(self.repo, "init", "-q", "-b", "main")
        for key, value in (("user.email", "t@example.invalid"), ("user.name", "t"), ("commit.gpgsign", "false"), ("core.autocrlf", "false")):
            git(self.repo, "config", key, value)
        git(self.repo, "remote", "add", "origin", self.remote.as_posix())
        self.tree_commit = commit(self.repo, "the tree before the freeze", "2026-12-01T12:00:00Z")
        # step 9: the manifest, the freeze record outside it, one commit; a clone check; the push
        if not (self.repo / P.OUTPUT_REL).exists():
            (self.repo / P.OUTPUT_REL).write_bytes(P.generate(self.repo))
        self.core = F.write(self.repo, authorized_freeze=True, readonly=False)["core_sha256"]
        (self.repo / RECORD_REL).write_bytes(record_text(self.core).encode("utf-8"))
        self.freeze_commit = commit(self.repo, "freeze", FREEZE_DATE)
        self.freeze_date = git(self.repo, "show", "-s", "--format=%cI", self.freeze_commit)


@unittest.skipIf(SKIP_GIT, "TESARON_SKIP_GIT_TESTS=1")
class FreezePathTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="freeze_path_"))
        cls.addClassCleanup(rmtree, cls.tmp)
        cls.frozen = Frozen(cls.tmp / "frozen")
        cls.problems, cls.clone_core = CV.verify_clone(cls.frozen.repo, cls.frozen.freeze_commit, cls.frozen.core, log=lambda line: None)
        push(cls.frozen.repo)

    def setUp(self):
        self._n = 0

    def state(self):
        """A fresh copy of the pushed freeze commit and of the public repository."""
        folder = Path(tempfile.mkdtemp(prefix="case_", dir=self.tmp))
        shutil.copytree(self.frozen.repo, folder / "repo")
        shutil.copytree(self.frozen.remote, folder / "public.git")
        git(folder / "repo", "remote", "set-url", "origin", (folder / "public.git").as_posix())
        return folder / "repo", folder / "public.git"

    def add_addendum(self, repo, commit_id=None, date=None):
        """Step 10.3: the digest, the freeze commit's id and date, in their own commit, pushed."""
        path = repo / RECORD_REL
        path.write_bytes(path.read_bytes() + addendum(SALT.digest(SALT_HEX), commit_id or self.frozen.freeze_commit,
                                                      date or self.frozen.freeze_date).encode("utf-8"))
        added = commit(repo, "addendum", "2026-12-03T00:00:00Z")
        push(repo)
        return added

    def add_salt(self, repo, seen: str) -> str:
        """Step 10.4: SALT.json and the Independent session's record in one local commit, not pushed."""
        doc = {"salt": SALT_HEX, "freeze_commit": self.frozen.freeze_commit, "core_sha256": self.frozen.core, "freeze_commit_is_ancestor": True,
               "drawn_by": "Independent session, task rehearsal", "drawn_utc": DRAWN, "method": SALT.METHOD,
               "remote_main_seen_before_draw": seen, "remote_main_seen_utc": SEEN}
        record = {k: v for k, v in doc.items() if k != "remote_main_seen_before_draw"}
        record["remote_main_seen"] = seen
        raw = json.dumps(record, sort_keys=True).encode("utf-8")
        doc["independent_record_sha256"] = hashlib.sha256(raw).hexdigest()
        (repo / "run" / "v06").mkdir(parents=True, exist_ok=True)
        (repo / "run" / "v06" / "SALT_RECORD.json").write_bytes(raw)
        (repo / "run" / "v06" / "SALT.json").write_bytes(json.dumps(doc).encode("utf-8"))
        return commit(repo, "salt", "2026-12-04T10:01:00Z")

    def checks(self, repo, public: Path | None):
        """`test` up to the start: every pre-run check by the production code; no world and no label (each would raise). `public`: the address
        that stands for the public repository (None: the constant of the code is left as it is)."""
        never = AssertionError("the rehearsal generates no world and reads no label")
        patches = [mock.patch.object(SEAL, "SealedLabels", side_effect=never), mock.patch.object(SEAL, "support_degrees_from_world", side_effect=never),
                   mock.patch.object(AT, "run_attempts", side_effect=never)]
        if public is not None:
            patches.append(mock.patch.object(CH, "PUBLIC_URL", public.as_posix()))
        log = StoppingLog(RUNLOG.default_log_path(repo), pause=lambda seconds: None)
        for patch in patches:
            patch.start()
        try:
            out = RUN.run_test(repo, log=log, entry=repo / ENTRY_REL, bytecode=(True, None), python_path=({}, [], None))
        finally:
            for patch in reversed(patches):
                patch.stop()
        self.assertEqual(list((repo / "run" / "v06").glob("run-*")), [])  # nothing was started and no package written
        self.assertFalse(any(e["event"] == "started" for e in log.events()))
        return out, log.events()

    def assert_refused(self, repo, public, code, stage):
        out, events = self.checks(repo, public)
        self.assertEqual(out.exit_status, 3)
        self.assertEqual(out.lines[0], f"No verdict: the prespecified validity check {code} failed at {stage}.")
        self.assertEqual(events[-1]["code"], code)

    def test_the_clone_check_of_the_freeze_commit_holds(self):
        self.assertEqual((self.problems, self.clone_core), ([], self.frozen.core))

    def test_the_clean_path_passes_every_pre_run_check_and_stops_at_the_start(self):
        repo, public = self.state()
        added = self.add_addendum(repo)
        salted = self.add_salt(repo, added)
        out, events = self.checks(repo, public)
        self.assertEqual(out.lines[0], "No verdict: the prespecified validity check PRERUN_StopAtStart failed at pre-run checks.")
        checks = [e for e in events if e["event"] == "check"]
        self.assertEqual([(e["check"], e["passed"]) for e in checks],
                         [(name, True) for name in ("python_path", "versions", "bytecode", "environment", "chain", "salt_precheck")])
        chain = checks[4]
        self.assertEqual((chain["head"], chain["public_main"], chain["n_public_refs"]), (salted, added, 1))

    def test_a_record_with_a_second_commit_is_refused(self):
        repo, public = self.state()
        added = self.add_addendum(repo)
        (repo / RECORD_REL).write_bytes((repo / RECORD_REL).read_bytes() + b"a later note\n")
        commit(repo, "a second commit on the record", "2026-12-03T01:00:00Z")
        push(repo)
        self.add_salt(repo, added)
        self.assert_refused(repo, public, "CHAIN_ADDENDUM_COMMIT", "chain")

    def test_a_file_added_after_the_freeze_is_refused(self):
        for rel in ("audit/v06/auc/__init__.py", "bisect.py"):
            repo, public = self.state()
            added = self.add_addendum(repo)
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_bytes(b"# added after the freeze\n")
            commit(repo, "a file added after the freeze", "2026-12-03T01:00:00Z")
            push(repo)
            self.add_salt(repo, added)
            self.assert_refused(repo, public, "CHAIN_AFTER_FREEZE", "chain")

    def test_another_url_is_refused(self):
        repo, public = self.state()
        self.add_salt(repo, self.add_addendum(repo))
        self.assert_refused(repo, None, "CHAIN_REMOTE_URL", "chain")  # the constant of the code: a local folder is not the public repository

    def test_a_wrong_id_or_date_in_the_addendum_is_refused(self):
        for wrong in ({"commit_id": self.frozen.tree_commit}, {"date": "2026-12-02T12:00:01+00:00"}):
            repo, public = self.state()
            self.add_salt(repo, self.add_addendum(repo, **wrong))
            self.assert_refused(repo, public, "ADDENDUM_FREEZE", "salt pre-check")


if __name__ == "__main__":
    unittest.main()
