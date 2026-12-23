"""A3b (PREREG_v0.6 section 8.10, U1, U2, Q11, Q13, Q14): the freeze-record addendum and the ten fields of run/v06/SALT.json, on
hand-built git repositories. One valid repository and one failing case per condition (each fails with its own code and with nothing
else wrong)."""

import hashlib
import json
import os
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from audit.run_v02 import Refused
from audit.v06.confirm import chain as CH
from audit.v06.confirm import salt as S
from tests.test_v06_confirm_chain import SKIP_GIT, GitRepoCase, put, write_manifest

SALT_HEX = "ab" * 32
FREEZE_DATE = "2026-12-01T00:00:00Z"
SEEN, DRAWN = "2026-12-02T09:59:00Z", "2026-12-02T10:00:00Z"
RECORD_REL, FREEZE_RECORD = "run/v06/SALT_RECORD.json", "prereg/v06/FREEZE_RECORD.md"
DRAWN_BY = "Independent session (Claude Code session rooted at E:\\Independent; task tesaron_v06_salt)"


def addendum_text(digest_text: str, eol: str = "\n", commit: str | None = None, date: str | None = None) -> str:
    rows = f"{S.ADDENDUM_ROW_LABEL} `{digest_text}` |\n"
    if commit is not None:  # the two rows of 2026-12-23: the freeze commit's id and committer date
        rows += f"{S.ADDENDUM_COMMIT_LABEL} `{commit}` |\n{S.ADDENDUM_DATE_LABEL} `{date}` |\n"
    return (f"\n{S.ADDENDUM_HEADING}\n\n| Item | Value |\n|---|---|\n" + rows).replace("\n", eol)


class PrecheckCase(GitRepoCase):
    """Builds a repository in which every U1, U2, Q11, Q13 and Q14 condition holds, with one deviation per call."""

    def commit_at(self, msg, iso):
        self.git("add", "-A")
        env = {**os.environ, "GIT_COMMITTER_DATE": iso, "GIT_AUTHOR_DATE": iso}
        res = subprocess.run(["git", "commit", "-q", "-m", msg], cwd=self.root, capture_output=True, text=True, env=env)
        self.assertEqual(res.returncode, 0, res.stderr)
        return self.git("rev-parse", "HEAD")

    def build(self, salt_doc=None, drop=(), record_doc=None, record_drop=(), record_text=None, skip_record=False, record_late=False,
              addendum="default", addendum_pushed=True, freeze_date=FREEZE_DATE, rewrite_freeze_record=False, edit_addendum_after=False,
              second_record_commit=False, remote_seen="later", eol_mode="lf", main_moved=True):
        self.fresh_repo()
        raw = eol_mode != "lf"
        if raw:  # raw bytes: no line-ending normalization by git for these cases
            put(self.root, ".gitattributes", "* -text\n")
            put(self.root, FREEZE_RECORD, "prereg/v06/FREEZE_RECORD.md\r\n")
        self.commit_at("tree", FREEZE_DATE)
        manifest = write_manifest(self.root)
        self.freeze_commit = self.commit_at("freeze", freeze_date)
        self.core = manifest["core_sha256"]
        self.push()
        self.root_commit = self.git("rev-list", "--max-parents=0", "HEAD")
        if main_moved:  # the public main moved on after the freeze: the commit the Independent session saw
            self.git("commit", "-q", "--allow-empty", "-m", "main moved")
            self.moved_commit = self.git("rev-parse", "HEAD")
            self.push()
        seen_commit = {"later": getattr(self, "moved_commit", self.freeze_commit), "freeze": self.freeze_commit,
                       "root": self.root_commit}.get(remote_seen, remote_seen)
        # step 10.3: the digest addendum in its own commit, pushed to the public main
        self.freeze_date_text = self.git("show", "-s", "--format=%cI", self.freeze_commit)
        if addendum == "default":
            addendum = addendum_text(S.digest(SALT_HEX), "\r\n" if eol_mode == "crlf_both" else "\n", self.freeze_commit, self.freeze_date_text)
        elif callable(addendum):  # a test builds its addendum from the freeze commit's id and date
            addendum = addendum(self.freeze_commit, self.freeze_date_text)
        if addendum is not None:
            old = (self.root / FREEZE_RECORD).read_bytes().decode("utf-8") if (self.root / FREEZE_RECORD).exists() else ""
            if eol_mode == "crlf_then_lf":
                old = old.replace("\r\n", "\n")
            new = ("rewritten\n" if rewrite_freeze_record else old) + addendum
            (self.root / FREEZE_RECORD).parent.mkdir(parents=True, exist_ok=True)
            (self.root / FREEZE_RECORD).write_bytes(new.encode("utf-8"))
            self.addendum_commit = self.commit_at("addendum", "2026-12-03T00:00:00Z")
            if addendum_pushed:
                self.push()
            if second_record_commit:
                (self.root / FREEZE_RECORD).write_bytes((new + "a later note\n").encode("utf-8"))
                self.commit_at("a second change", "2026-12-04T00:00:00Z")
                self.push()
        # step 10.4: the salt and its record in one local commit, not pushed
        doc = {"salt": SALT_HEX, "freeze_commit": self.freeze_commit, "core_sha256": self.core, "freeze_commit_is_ancestor": True,
               "independent_record_sha256": None, "drawn_by": DRAWN_BY, "drawn_utc": DRAWN, "method": S.METHOD,
               "remote_main_seen_before_draw": seen_commit, "remote_main_seen_utc": SEEN}
        doc.update(salt_doc or {})
        record = {"salt": doc["salt"], "freeze_commit": doc["freeze_commit"], "core_sha256": doc["core_sha256"],
                  "drawn_by": doc["drawn_by"], "drawn_utc": doc["drawn_utc"], "method": doc["method"],
                  "remote_main_seen": doc["remote_main_seen_before_draw"], "remote_main_seen_utc": doc["remote_main_seen_utc"],
                  "freeze_commit_is_ancestor": doc["freeze_commit_is_ancestor"]}
        record.update(record_doc or {})
        for key in record_drop:
            record.pop(key, None)
        text = record_text if record_text is not None else json.dumps(record, sort_keys=True)
        if not skip_record and not record_late:
            put(self.root, RECORD_REL, text)
        doc["independent_record_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
        doc.update({k: v for k, v in (salt_doc or {}).items() if k == "independent_record_sha256"})
        for key in drop:
            doc.pop(key, None)
        put(self.root, "run/v06/SALT.json", json.dumps(doc))
        self.salt_commit = self.commit_at("salt", "2026-12-04T10:01:00Z")
        if record_late:
            put(self.root, RECORD_REL, text)
            self.commit_at("record later", "2026-12-04T10:02:00Z")
        if edit_addendum_after:
            (self.root / FREEZE_RECORD).write_bytes((self.root / FREEZE_RECORD).read_bytes() + b"extra\n")

    def refused(self, code, **kw):
        self.build(**kw)
        with self.assertRaises(S.PrecheckFailure) as cm:
            S.precheck(self.root)
        self.assertEqual(cm.exception.code, code, str(cm.exception))
        self.assertIn(code, S.PRECHECK_CODES)
        self.assertIsInstance(cm.exception, Refused)


@unittest.skipIf(SKIP_GIT, "TESARON_SKIP_GIT_TESTS=1")
class ValidTests(PrecheckCase):
    def test_a_repository_in_which_everything_holds_passes_and_reports_the_commits(self):
        self.build()
        res = S.precheck(self.root)
        self.assertEqual((res.salt, res.digest, res.freeze_commit, res.salt_commit, res.addendum_commit),
                         (SALT_HEX, S.digest(SALT_HEX), self.freeze_commit, self.salt_commit, self.addendum_commit))
        # the chain check reads the same addendum through its default reader
        self.assertEqual(CH.check(self.root).salt, SALT_HEX)

    def test_the_commit_seen_may_be_the_freeze_commit_itself_or_a_later_one(self):
        self.build(remote_seen="freeze")  # "the freeze commit is that commit or an ancestor"
        self.assertEqual(S.precheck(self.root).freeze_commit, self.freeze_commit)
        self.build(remote_seen="later")
        self.assertEqual(S.precheck(self.root).freeze_commit, self.freeze_commit)

    def test_the_default_reader_gives_the_digest_of_the_addendum(self):
        self.build()
        self.assertEqual(S.addendum_digest(self.root), S.digest(SALT_HEX))

    def test_raw_crlf_bytes_that_stay_unchanged_are_a_prefix(self):
        self.build(eol_mode="crlf_both")
        self.assertEqual(S.precheck(self.root).addendum_commit, self.addendum_commit)

    def test_the_comparison_is_by_the_explicit_list_not_by_names_that_happen_to_match(self):
        # an extra key in the record that shares the name of SALT.json's field but differs is not compared
        self.build(record_doc={"remote_main_seen_before_draw": "0" * 40})
        self.assertEqual(S.precheck(self.root).salt, SALT_HEX)


@unittest.skipIf(SKIP_GIT, "TESARON_SKIP_GIT_TESTS=1")
class SaltFileTests(PrecheckCase):
    def test_a_missing_field_and_an_extra_field(self):
        for field in S.FIELDS:
            self.refused("SALT_FIELDS", drop=(field,))
        self.refused("SALT_FIELDS", salt_doc={"extra": 1})

    def test_every_field_has_its_type(self):
        bad = {
            "salt": ("AB" * 32, "ab" * 31, "zz" * 32, 7),
            "freeze_commit": ("abc", "A" * 40, 5),
            "core_sha256": ("F" * 64, "f" * 63, 5),
            "drawn_by": (3, None),
            "drawn_utc": (5, None),
            "method": (5, None),
            "remote_main_seen_before_draw": (True, "true", "a" * 39, "A" * 40, None, 1),  # a commit id, not a boolean
            "remote_main_seen_utc": (5, None),
            "independent_record_sha256": ("0" * 63, 5, "G" * 64),
            "freeze_commit_is_ancestor": ("true", 1, None),
        }
        for field, values in bad.items():
            for v in values:
                self.refused("SALT_TYPES", salt_doc={field: v})

    def test_the_freeze_commit_and_the_core_hash(self):
        self.refused("SALT_FREEZE_COMMIT", salt_doc={"freeze_commit": "0" * 40}, record_doc={"freeze_commit": "0" * 40})
        self.refused("SALT_CORE", salt_doc={"core_sha256": "f" * 64}, record_doc={"core_sha256": "f" * 64})

    def test_the_object_format_must_be_sha1(self):
        self.build()
        real = S._git

        def sha256_repo(repo, *args):
            if args[:2] == ("rev-parse", "--show-object-format"):
                return subprocess.CompletedProcess(args, 0, "sha256\n", "")
            return real(repo, *args)

        with mock.patch.object(S, "_git", sha256_repo):
            with self.assertRaises(S.PrecheckFailure) as cm:
                S.precheck(self.root)
        self.assertEqual(cm.exception.code, "SALT_OBJECT_FORMAT")

    def test_the_ancestry_is_recomputed_against_the_public_main_seen_before_the_draw(self):
        self.refused("SALT_ANCESTRY", remote_seen="root")  # the freeze commit is not an ancestor of the commit seen; stored True
        self.refused("SALT_ANCESTRY", remote_seen="root", salt_doc={"freeze_commit_is_ancestor": False},
                     record_doc={"freeze_commit_is_ancestor": False})  # stored False agrees with git, but the freeze is not public there
        self.refused("SALT_ANCESTRY", salt_doc={"freeze_commit_is_ancestor": False}, record_doc={"freeze_commit_is_ancestor": False})
        # a commit id that is not in the repository cannot be an ancestor test
        self.refused("SALT_ANCESTRY", salt_doc={"remote_main_seen_before_draw": "1" * 40}, record_doc={"remote_main_seen": "1" * 40})

    def test_the_record_hash_file_and_commit(self):
        self.refused("SALT_RECORD_HASH", salt_doc={"independent_record_sha256": hashlib.sha256(SALT_HEX.encode()).hexdigest()})
        self.refused("SALT_RECORD_HASH", salt_doc={"independent_record_sha256": "0" * 64})
        self.refused("SALT_RECORD_FILE", skip_record=True)
        self.refused("SALT_RECORD_COMMIT", record_late=True)  # the record is committed after SALT.json (and the hash is fine)

    def test_the_record_holds_the_nine_fields_of_v05s_schema(self):
        for field in S.RECORD_FIELDS:
            self.refused("SALT_RECORD_FIELDS", record_drop=(field,))
        self.refused("SALT_RECORD_FIELDS", record_text="[1, 2]")

    def test_each_shared_field_must_be_identical_in_both_files(self):
        other = {"salt": "cd" * 32, "freeze_commit": "0" * 40, "core_sha256": "f" * 64, "drawn_by": DRAWN_BY + " ",
                 "drawn_utc": "2026-12-02T10:00:01Z", "method": "python secrets.token_hex(16)",
                 "remote_main_seen_utc": "2026-12-02T09:59:01Z", "freeze_commit_is_ancestor": False}
        self.assertEqual(set(other), set(S.SHARED_FIELDS))
        for field, value in other.items():
            self.refused("SALT_RECORD_FIELDS", record_doc={field: value})

    def test_the_records_remote_main_seen_must_equal_the_remote_main_seen_before_the_draw(self):
        self.refused("SALT_RECORD_FIELDS", record_doc={"remote_main_seen": "0" * 40})
        self.refused("SALT_RECORD_FIELDS", record_doc={"remote_main_seen": True})

    def test_a_boolean_stored_as_a_number_in_the_record_is_not_the_same_value(self):
        """N1: the record holds 1 where SALT.json holds true (Python's True == 1 would pass a plain comparison)."""
        self.refused("SALT_RECORD_FIELDS", record_doc={"freeze_commit_is_ancestor": 1})

    def test_a_second_commit_that_touches_the_record_or_the_salt_file_is_a_salt_record_file_failure(self):
        """Q16: merges and plain second commits both count; the precheck reports the record file's own commit count."""
        for rel in (RECORD_REL, "run/v06/SALT.json"):
            self.build()
            put(self.root, rel, (self.root / rel).read_text(encoding="utf-8") + " ")
            self.commit_at("a second change", "2026-12-05T00:00:00Z")
            with self.assertRaises(S.PrecheckFailure) as cm:
                S.precheck(self.root)
            self.assertEqual(cm.exception.code, "SALT_RECORD_FILE", rel)

    def test_an_uncoded_exception_of_a_frozen_helper_gives_that_steps_code(self):
        """Every call of a frozen run_v02 helper or of git inside the pre-check gives its own code, whatever it raises."""
        steps = (("unique_commit", "SALT_FREEZE_COMMIT", IndexError("empty")), ("check_committed_clean", "SALT_RECORD_FILE", KeyError("k")),
                 ("check_pushed", "ADDENDUM_COMMIT", RuntimeError("boom")), ("_git", "SALT_OBJECT_FORMAT", OSError("no git")))
        for name, code, exc in steps:
            self.build()
            with mock.patch.object(S, name, side_effect=exc):
                with self.assertRaises(S.PrecheckFailure) as cm:
                    S.precheck(self.root)
            self.assertEqual(cm.exception.code, code, name)
            self.assertIn(type(exc).__name__, str(cm.exception))
        # a failing `git status` with empty output in the clean-file check of the record is a coded refusal too
        self.build()
        real = subprocess.run

        def failing(cmd, *a, **kw):
            if list(cmd[:3]) == ["git", "status", "--porcelain"]:
                return subprocess.CompletedProcess(cmd, 128, "", "")
            return real(cmd, *a, **kw)

        with mock.patch.object(S.subprocess, "run", failing):
            with self.assertRaises(S.PrecheckFailure) as cm:
                S.precheck(self.root)
        self.assertEqual(cm.exception.code, "SALT_RECORD_FILE")

    def test_the_guard_passes_a_precheck_failure_and_does_not_catch_a_base_exception(self):
        own = S.PrecheckFailure("SALT_FILE", "x")

        def raises(exc):
            def fn():
                raise exc
            return fn

        with self.assertRaises(S.PrecheckFailure) as cm:
            S._guard("SALT_CORE", raises(own))
        self.assertIs(cm.exception, own)
        with self.assertRaises(KeyboardInterrupt):
            S._guard("SALT_CORE", raises(KeyboardInterrupt()))

    def test_the_time_stamps(self):
        for bad in ("2026-12-02 10:00:00", "2026-12-02T10:00:00+02:00", "yesterday", "2026-12-02"):
            self.refused("SALT_TIME_FORMAT", salt_doc={"drawn_utc": bad}, record_doc={"drawn_utc": bad})
        self.refused("SALT_TIME_FORMAT", salt_doc={"remote_main_seen_utc": "soon"}, record_doc={"remote_main_seen_utc": "soon"})
        for seen in (DRAWN, "2026-12-02T10:00:01Z"):  # equal to, or later than, the draw
            self.refused("SALT_TIME_ORDER", salt_doc={"remote_main_seen_utc": seen}, record_doc={"remote_main_seen_utc": seen})
        self.refused("SALT_TIME_ORDER", freeze_date="2026-12-05T00:00:00Z")  # drawn before the freeze commit's commit time
        self.refused("SALT_TIME_ORDER", freeze_date=DRAWN)  # equal to the draw time

    def test_a_fractional_second_or_an_explicit_utc_offset_is_an_iso_8601_utc_time(self):
        for ok in ("2026-12-02T10:00:00.250Z", "2026-12-02T10:00:00+00:00"):
            self.build(salt_doc={"drawn_utc": ok}, record_doc={"drawn_utc": ok})
            self.assertEqual(S.precheck(self.root).salt, SALT_HEX)

    def test_the_method_string_and_the_session(self):
        for bad in ("secrets.token_hex(32)", "python secrets.token_hex(32) ", "python secrets.token_hex(16)"):
            self.refused("SALT_METHOD", salt_doc={"method": bad}, record_doc={"method": bad})
        for bad in ("someone", "Independent session", "task tesaron_v06_salt"):
            self.refused("SALT_DRAWN_BY", salt_doc={"drawn_by": bad}, record_doc={"drawn_by": bad})


class StrictEqualTests(unittest.TestCase):
    def test_the_type_must_be_the_same(self):
        self.assertFalse(S.strict_equal(True, 1))
        self.assertFalse(S.strict_equal(1, True))
        self.assertFalse(S.strict_equal(False, 0))
        self.assertFalse(S.strict_equal(1, 1.0))
        self.assertFalse(S.strict_equal("1", 1))
        self.assertTrue(S.strict_equal(1, 1))
        self.assertTrue(S.strict_equal(True, True))
        self.assertTrue(S.strict_equal(None, None))
        self.assertTrue(S.strict_equal("a", "a"))

    def test_nested_values_differing_only_by_bool_or_int_are_different(self):
        self.assertFalse(S.strict_equal({"a": [True, {"b": 0}]}, {"a": [1, {"b": 0}]}))
        self.assertFalse(S.strict_equal({"a": [True, {"b": 0}]}, {"a": [True, {"b": False}]}))
        self.assertFalse(S.strict_equal([[1, 2], [3]], [[1, 2], [3.0]]))
        self.assertFalse(S.strict_equal({"a": 1}, {"a": 1, "b": 2}))
        self.assertFalse(S.strict_equal({"a": 1}, {"b": 1}))
        self.assertFalse(S.strict_equal([1, 2], [1, 2, 3]))
        self.assertFalse(S.strict_equal([1, 2], (1, 2)))

    def test_equal_nested_structures_pass(self):
        a = {"x": [1, True, None, {"y": "z", "w": [0.5, False]}], "k": {}}
        b = {"k": {}, "x": [1, True, None, {"w": [0.5, False], "y": "z"}]}
        self.assertTrue(S.strict_equal(a, b))
        self.assertTrue(S.strict_equal([], []))


@unittest.skipIf(SKIP_GIT, "TESARON_SKIP_GIT_TESTS=1")
class AddendumTests(PrecheckCase):
    GOOD = S.digest(SALT_HEX)

    def test_a_missing_freeze_record_is_refused(self):
        self.build(addendum=None)
        (self.root / FREEZE_RECORD).unlink()
        with self.assertRaises(S.PrecheckFailure) as cm:
            S.precheck(self.root)
        self.assertEqual(cm.exception.code, "ADDENDUM_FILE")

    def test_a_missing_or_repeated_section(self):
        self.refused("ADDENDUM_SECTION", addendum=None)  # the tree's record has no addendum
        self.refused("ADDENDUM_SECTION", addendum=addendum_text(self.GOOD) + addendum_text(self.GOOD))
        self.refused("ADDENDUM_SECTION", addendum=addendum_text(self.GOOD).replace(S.ADDENDUM_HEADING, "## Salt drawn"))
        self.refused("ADDENDUM_SECTION", addendum=addendum_text(self.GOOD).replace("(addendum)", "(Addendum)"))

    def test_a_missing_or_repeated_row(self):
        body = addendum_text(self.GOOD)
        self.refused("ADDENDUM_ROW", addendum=body.replace(f"{S.ADDENDUM_ROW_LABEL} `{self.GOOD}` |\n", ""))
        self.refused("ADDENDUM_ROW", addendum=body + f"{S.ADDENDUM_ROW_LABEL} `{self.GOOD}` |\n")

    def test_the_row_outside_the_section_is_refused(self):
        misplaced = f"\n{S.ADDENDUM_HEADING}\n\ntext\n\n## Later section\n\n{S.ADDENDUM_ROW_LABEL} `{self.GOOD}` |\n"
        self.refused("ADDENDUM_ROW", addendum=misplaced)

    def test_the_digest_must_be_64_lower_case_hex(self):
        for bad in (self.GOOD.upper(), self.GOOD[:-1], self.GOOD + "0", "zz" * 32, ""):
            self.refused("ADDENDUM_FORMAT", addendum=addendum_text(bad))
        self.refused("ADDENDUM_FORMAT", addendum=addendum_text(self.GOOD).replace(f"`{self.GOOD}`", self.GOOD))  # no backticks

    def test_the_rows_of_the_freeze_commit_occur_once_and_inside_the_section(self):
        good = lambda freeze, date: addendum_text(self.GOOD, "\n", freeze, date)
        for label in (S.ADDENDUM_COMMIT_LABEL, S.ADDENDUM_DATE_LABEL):
            line = lambda text, label=label: next(x + "\n" for x in text.split("\n") if x.startswith(label))
            self.refused("ADDENDUM_ROW", addendum=lambda f, d: good(f, d).replace(line(good(f, d)), ""))  # missing
            self.refused("ADDENDUM_ROW", addendum=lambda f, d: good(f, d) + line(good(f, d)))  # twice
            self.refused("ADDENDUM_ROW", addendum=lambda f, d: good(f, d).replace(line(good(f, d)), "") + "\n## Later\n\n" + line(good(f, d)))

    def test_the_freeze_commit_and_its_date_are_those_of_git(self):
        for wrong in (lambda f, d: ("f" * 40, d), lambda f, d: (self.root_commit, d), lambda f, d: (f, "2026-12-01T00:00:01+00:00"),
                      lambda f, d: (f, "2026-12-01T03:00:00+03:00"), lambda f, d: (f, "2026-12-01")):
            self.refused("ADDENDUM_FREEZE", addendum=lambda f, d: addendum_text(self.GOOD, "\n", *wrong(f, d)))
        for wrong in (lambda f: f.upper(), lambda f: f[:39], lambda f: f[:12]):
            self.refused("ADDENDUM_FORMAT", addendum=lambda f, d: addendum_text(self.GOOD, "\n", wrong(f), d))
        self.refused("ADDENDUM_FORMAT", addendum=lambda f, d: addendum_text(self.GOOD, "\n", f, d).replace(f"`{f}`", f))  # no backticks

    def test_the_digest_must_be_the_digest_of_the_decoded_bytes(self):
        self.refused("ADDENDUM_DIGEST", addendum=addendum_text(hashlib.sha256(SALT_HEX.encode()).hexdigest()))
        self.refused("ADDENDUM_DIGEST", addendum=addendum_text("0" * 64))

    def test_exactly_one_commit_changes_the_record_after_the_freeze_and_it_is_public_and_clean(self):
        self.refused("ADDENDUM_COMMIT", addendum_pushed=False)  # not on origin/main
        self.refused("ADDENDUM_COMMIT", second_record_commit=True)  # two commits changed the record after the freeze
        self.refused("ADDENDUM_COMMIT", edit_addendum_after=True)  # modified after its commit

    def test_the_freeze_time_bytes_must_be_a_byte_for_byte_prefix(self):
        self.refused("ADDENDUM_PREFIX", rewrite_freeze_record=True)  # the earlier text was changed, not appended to

    def test_crlf_against_lf_is_a_changed_byte(self):
        # the record is CRLF at the freeze; the addendum commit rewrote its old part with LF endings: not a prefix on the raw bytes
        self.refused("ADDENDUM_PREFIX", eol_mode="crlf_then_lf")

    def test_an_addendum_already_in_the_freeze_commit_is_not_a_later_commit(self):
        self.fresh_repo()
        put(self.root, FREEZE_RECORD, "record\n" + addendum_text(self.GOOD))
        self.commit_at("tree", FREEZE_DATE)
        manifest = write_manifest(self.root)
        freeze = self.commit_at("freeze", FREEZE_DATE)
        self.push()
        record = {"salt": SALT_HEX, "freeze_commit": freeze, "core_sha256": manifest["core_sha256"], "drawn_by": DRAWN_BY,
                  "drawn_utc": DRAWN, "method": S.METHOD, "remote_main_seen": freeze, "remote_main_seen_utc": SEEN,
                  "freeze_commit_is_ancestor": True}
        text = json.dumps(record, sort_keys=True)
        put(self.root, RECORD_REL, text)
        doc = {"salt": SALT_HEX, "freeze_commit": freeze, "core_sha256": manifest["core_sha256"], "freeze_commit_is_ancestor": True,
               "independent_record_sha256": hashlib.sha256(text.encode()).hexdigest(), "drawn_by": DRAWN_BY, "drawn_utc": DRAWN,
               "method": S.METHOD, "remote_main_seen_before_draw": freeze, "remote_main_seen_utc": SEEN}
        put(self.root, "run/v06/SALT.json", json.dumps(doc))
        self.commit_at("salt", "2026-12-02T10:01:00Z")
        self.push()
        with self.assertRaises(S.PrecheckFailure) as cm:
            S.precheck(self.root)
        self.assertEqual(cm.exception.code, "ADDENDUM_COMMIT")


class TextOnlyTests(unittest.TestCase):
    """The addendum parser and the constants, on plain text (no repository)."""

    def test_the_text_of_the_prereg(self):
        prereg = " ".join((Path(__file__).resolve().parent.parent / "prereg" / "PREREG_v0.6.md").read_text(encoding="utf-8").split())
        self.assertIn("exactly one row `| Salt digest (SHA-256 of the decoded 32 bytes) | `<64 hex>` |` inside that section", prereg)
        self.assertIn('headed exactly "## Salt drawn (addendum)"', prereg)
        self.assertEqual(S.ADDENDUM_HEADING, "## Salt drawn (addendum)")
        self.assertEqual(S.ADDENDUM_ROW_LABEL, "| Salt digest (SHA-256 of the decoded 32 bytes) |")
        self.assertIn("exactly one row each `| Freeze commit | `<40 hex>` |` and `| Freeze commit date | `<ISO 8601>` |`", prereg)
        self.assertEqual((S.ADDENDUM_COMMIT_LABEL, S.ADDENDUM_DATE_LABEL), ("| Freeze commit |", "| Freeze commit date |"))
        for name in S.FIELDS:
            self.assertIn(f"| `{name}` |", prereg)
        self.assertEqual(len(S.FIELDS), 10)
        self.assertEqual(S.METHOD, "python secrets.token_hex(32)")
        self.assertIn('`method` | exactly "python secrets.token_hex(32)"', prereg)
        for name in S.SHARED_FIELDS:
            self.assertIn(f"`{name}`", prereg)
        self.assertEqual(S.RECORD_FIELDS, S.SHARED_FIELDS[:6] + ("remote_main_seen",) + S.SHARED_FIELDS[6:])

    def test_the_parser(self):
        good = S._addendum_text("# record\n" + addendum_text("ab" * 32))
        self.assertEqual(good, "ab" * 32)
        self.assertEqual(S._addendum_text("# record\r\n" + addendum_text("ab" * 32, "\r\n")), "ab" * 32)
        with self.assertRaises(S.PrecheckFailure):
            S._addendum_text("# record\n")

    def test_codes_are_unique(self):
        self.assertEqual(len(set(S.PRECHECK_CODES)), len(S.PRECHECK_CODES))


if __name__ == "__main__":
    unittest.main()
