"""A2 and A3b (PREREG_v0.6 section 8 step 10): the integrity digest of the salt, the freeze-record addendum and the SALT.json
pre-check.

`digest`: SHA-256 of the 32 bytes the 64 lower-case hexadecimal characters decode to (not of the text); the seed derivation uses
the hexadecimal text itself (`confirm.seeds`).

`addendum_digest(repo)` reads the digest of the freeze-record addendum (U1): `prereg/v06/FREEZE_RECORD.md`, a section headed
exactly "## Salt drawn (addendum)" and, inside it, exactly one row
`| Salt digest (SHA-256 of the decoded 32 bytes) | `<64 hex>` |`; each occurs exactly once; the digest is 64 lower-case hex.
The addendum also holds (2026-12-23) exactly one row each `| Freeze commit | `<40 hex>` |` and `| Freeze commit date | `<ISO 8601>` |`, with
the id and the committer date (`git show -s --format=%cI`) of the commit that touches the manifest; `precheck` compares both.

`precheck(repo)` (U2, Q11, Q13, Q14), run before the test, checks the ten fields of `run/v06/SALT.json` with the types of the table of
section 8.10, the repository's object format, the ancestry recomputed from git (`git merge-base --is-ancestor <freeze commit>
<remote_main_seen_before_draw>`, never the stored boolean), the record against SALT.json by an explicit field list, and the
addendum: exactly one later commit, the freeze-time bytes of the record a byte-for-byte prefix of the current file. Every failure
raises `PrecheckFailure` (a `Refused`) with a code of its own; there is never a new salt.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from audit.run_v02 import Refused, _git, check_committed_clean, check_pushed, is_ancestor, unique_commit

__all__ = ["ADDENDUM_COMMIT_LABEL", "ADDENDUM_DATE_LABEL", "ADDENDUM_HEADING", "ADDENDUM_ROW_LABEL", "FIELDS", "FREEZE_RECORD_REL", "METHOD", "PRECHECK_CODES",
           "PrecheckFailure", "PrecheckResult", "RECORD_FIELDS", "RECORD_REL", "SHARED_FIELDS", "addendum_commit_of", "addendum_digest", "digest", "precheck", "strict_equal"]

_HEX64 = re.compile(r"[0-9a-f]{64}")
_HEX40 = re.compile(r"[0-9a-f]{40}")
_UTC = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|\+00:00)")

MANIFEST_REL = "prereg/v06/FREEZE_v0.6.json"
SALT_REL = "run/v06/SALT.json"
RECORD_REL = "run/v06/SALT_RECORD.json"
FREEZE_RECORD_REL = "prereg/v06/FREEZE_RECORD.md"
ADDENDUM_HEADING = "## Salt drawn (addendum)"
ADDENDUM_ROW_LABEL = "| Salt digest (SHA-256 of the decoded 32 bytes) |"
ADDENDUM_COMMIT_LABEL = "| Freeze commit |"
ADDENDUM_DATE_LABEL = "| Freeze commit date |"
METHOD = "python secrets.token_hex(32)"
FIELDS = ("salt", "freeze_commit", "core_sha256", "freeze_commit_is_ancestor", "independent_record_sha256", "drawn_by",
          "drawn_utc", "method", "remote_main_seen_before_draw", "remote_main_seen_utc")
# the Independent session's record (v0.5's schema) and its explicit comparison with SALT.json (Q13)
RECORD_FIELDS = ("salt", "freeze_commit", "core_sha256", "drawn_by", "drawn_utc", "method", "remote_main_seen", "remote_main_seen_utc",
                 "freeze_commit_is_ancestor")
SHARED_FIELDS = ("salt", "freeze_commit", "core_sha256", "drawn_by", "drawn_utc", "method", "remote_main_seen_utc",
                 "freeze_commit_is_ancestor")
REMOTE_REF = "origin/main"

PRECHECK_CODES = (
    "SALT_FILE", "SALT_FIELDS", "SALT_HEX", "SALT_FREEZE_COMMIT", "SALT_CORE", "SALT_ANCESTRY", "SALT_RECORD_FILE",
    "SALT_RECORD_HASH", "SALT_RECORD_COMMIT", "SALT_RECORD_FIELDS", "SALT_REMOTE_SEEN", "SALT_TIME_FORMAT", "SALT_TIME_ORDER",
    "SALT_METHOD", "SALT_DRAWN_BY", "SALT_OBJECT_FORMAT", "SALT_TYPES", "ADDENDUM_FILE", "ADDENDUM_SECTION", "ADDENDUM_ROW",
    "ADDENDUM_FORMAT", "ADDENDUM_DIGEST", "ADDENDUM_COMMIT", "ADDENDUM_PREFIX", "ADDENDUM_FREEZE",
)


def _guard(code: str, fn, *args, **kwargs):
    """Call `fn` (a frozen run_v02 helper or a git call); a PrecheckFailure passes unchanged, a `Refused` keeps its message and any
    other `Exception` (not BaseException) becomes a PrecheckFailure with this step's code."""
    try:
        return fn(*args, **kwargs)
    except PrecheckFailure:
        raise
    except Refused as exc:
        raise PrecheckFailure(code, str(exc)) from exc
    except Exception as exc:
        raise PrecheckFailure(code, f"{type(exc).__name__} in {getattr(fn, '__name__', 'step')}: {exc}") from exc


class PrecheckFailure(Refused):
    """A pre-check of the salt or of its addendum failed. `code` is one of PRECHECK_CODES; the message carries no result."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code


def digest(salt_hex: str) -> str:
    """hashlib.sha256(bytes.fromhex(salt_hex)).hexdigest(); refuses anything but 64 lower-case hexadecimal characters."""
    if not isinstance(salt_hex, str) or not _HEX64.fullmatch(salt_hex):
        raise ValueError("the salt must be 64 lower-case hexadecimal characters")
    return hashlib.sha256(bytes.fromhex(salt_hex)).hexdigest()


# ------------------------------------------------------------------------------------------------------- the addendum
def _row_value(text: str, label: str, what: str) -> str:
    """The value in backticks of the one row with `label` in the addendum section of `text` (section and row each exactly once, the row inside
    the section)."""
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.rstrip() == ADDENDUM_HEADING]
    if len(heads) != 1:
        raise PrecheckFailure("ADDENDUM_SECTION", f"the section {ADDENDUM_HEADING!r} must occur exactly once")
    rows = [i for i, line in enumerate(lines) if line.startswith(label)]
    if len(rows) != 1:
        raise PrecheckFailure("ADDENDUM_ROW", f"the {what} row must occur exactly once")
    end = next((i for i in range(heads[0] + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    if not heads[0] < rows[0] < end:
        raise PrecheckFailure("ADDENDUM_ROW", f"the {what} row is not inside the addendum section")
    m = re.fullmatch(re.escape(label) + r" `([^`]*)` \|\s*", lines[rows[0]])
    if not m:
        raise PrecheckFailure("ADDENDUM_FORMAT", f"the {what} row must hold its value in backticks")
    return m.group(1)


def _addendum_text(text: str) -> str:
    """The digest of the addendum in `text` (64 lower-case hex)."""
    value = _row_value(text, ADDENDUM_ROW_LABEL, "salt digest")
    if not _HEX64.fullmatch(value):
        raise PrecheckFailure("ADDENDUM_FORMAT", "the digest must be 64 lower-case hexadecimal characters in backticks")
    return value


def _check_freeze_rows(repo: Path, text: str, freeze_commit: str) -> None:
    """The rows of the freeze commit (PREREG 8.10, "The freeze-record addendum", 2026-12-23): its id and its committer date."""
    commit = _row_value(text, ADDENDUM_COMMIT_LABEL, "freeze commit")
    date = _row_value(text, ADDENDUM_DATE_LABEL, "freeze commit date")
    if not _HEX40.fullmatch(commit):
        raise PrecheckFailure("ADDENDUM_FORMAT", "the freeze commit must be 40 lower-case hexadecimal characters in backticks")
    if commit != freeze_commit:
        raise PrecheckFailure("ADDENDUM_FREEZE", "the addendum's freeze commit is not the commit that touches the manifest")
    res = _guard("ADDENDUM_FREEZE", _git, repo, "show", "-s", "--format=%cI", freeze_commit)
    if res.returncode != 0 or date != res.stdout.strip():
        raise PrecheckFailure("ADDENDUM_FREEZE", "the addendum's date is not the committer date of the freeze commit")


def addendum_digest(repo: Path, freeze_record_rel: str = FREEZE_RECORD_REL) -> str:
    """The digest recorded in the freeze record's addendum of `repo`."""
    try:
        text = (Path(repo) / freeze_record_rel).read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        raise PrecheckFailure("ADDENDUM_FILE", f"{freeze_record_rel} is not readable") from exc
    return _addendum_text(text)


# ------------------------------------------------------------------------------------------------------- the pre-check
@dataclass(frozen=True)
class PrecheckResult:
    salt: str
    digest: str
    freeze_commit: str
    salt_commit: str
    addendum_commit: str


def _utc(value, name: str) -> datetime:
    if not isinstance(value, str) or not _UTC.fullmatch(value):
        raise PrecheckFailure("SALT_TIME_FORMAT", f"{name} is not an ISO 8601 UTC time stamp")
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def _commit_time(repo: Path, commit: str) -> datetime:
    res = _git(repo, "show", "-s", "--format=%cI", commit)
    if res.returncode != 0:
        raise PrecheckFailure("SALT_TIME_ORDER", "the freeze commit's time cannot be read")
    return datetime.fromisoformat(res.stdout.strip()).astimezone(timezone.utc)


def _git_bytes(repo: Path, *args: str):
    res = subprocess.run(["git", *args], cwd=repo, capture_output=True)
    return res.stdout if res.returncode == 0 else None


def _load_object(path: Path, code: str, what: str) -> dict:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PrecheckFailure(code, f"{what} is not readable JSON") from exc
    if not isinstance(doc, dict):
        raise PrecheckFailure(code, f"{what} is not a JSON object")
    return doc


def _check_types(doc: dict) -> None:
    """The type of each of the ten fields (the table of section 8.10)."""
    def hexn(v, n):
        return isinstance(v, str) and re.fullmatch(f"[0-9a-f]{{{n}}}", v) is not None

    ok = (hexn(doc["salt"], 64) and hexn(doc["freeze_commit"], 40) and hexn(doc["core_sha256"], 64)
          and isinstance(doc["drawn_by"], str) and isinstance(doc["drawn_utc"], str) and isinstance(doc["method"], str)
          and hexn(doc["remote_main_seen_before_draw"], 40) and isinstance(doc["remote_main_seen_utc"], str)
          and hexn(doc["independent_record_sha256"], 64) and isinstance(doc["freeze_commit_is_ancestor"], bool))
    if not ok:
        raise PrecheckFailure("SALT_TYPES", "a field of SALT.json has the wrong type (a commit id is 40 lower-case hex characters "
                                            "and is not a boolean)")


def strict_equal(a, b) -> bool:
    """Recursive, type-exact equality of JSON values: the same type (so True is not 1 and 1 is not 1.0), the same keys and
    equal values in dicts, the same length and equal elements in lists, == for everything else."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return set(a) == set(b) and all(strict_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(strict_equal(x, y) for x, y in zip(a, b))
    return a == b


def addendum_commit_of(repo: Path, freeze_commit: str, freeze_record_rel: str = FREEZE_RECORD_REL) -> str:
    """The one commit that changes the freeze record after the freeze commit (the addendum commit); PrecheckFailure otherwise."""
    res = _git(repo, "log", "--full-history", "--format=%H", f"{freeze_commit}..HEAD", "--", freeze_record_rel)
    later = [c for c in res.stdout.split() if c]
    if res.returncode != 0 or len(later) != 1:
        raise PrecheckFailure("ADDENDUM_COMMIT", "exactly one commit must change the freeze record after the freeze commit")
    return later[0]


def precheck(repo: Path, *, manifest_rel: str = MANIFEST_REL, salt_rel: str = SALT_REL, record_rel: str = RECORD_REL,
             freeze_record_rel: str = FREEZE_RECORD_REL) -> PrecheckResult:
    """All checks of U1, U2, Q11, Q13 and Q14; see the module docstring. Returns a `PrecheckResult` or raises `PrecheckFailure`."""
    repo = Path(repo)
    doc = _load_object(repo / salt_rel, "SALT_FILE", salt_rel)
    if set(doc) != set(FIELDS):
        raise PrecheckFailure("SALT_FIELDS", f"{salt_rel} must hold exactly the ten fields of PREREG section 8.10")
    _check_types(doc)
    salt = doc["salt"]
    fmt = _guard("SALT_OBJECT_FORMAT", _git, repo, "rev-parse", "--show-object-format")
    if fmt.returncode != 0 or fmt.stdout.strip() != "sha1":
        raise PrecheckFailure("SALT_OBJECT_FORMAT", "the repository's object format is not sha1")
    freeze_commit = _guard("SALT_FREEZE_COMMIT", unique_commit, repo, manifest_rel)
    if doc["freeze_commit"] != freeze_commit:
        raise PrecheckFailure("SALT_FREEZE_COMMIT", "freeze_commit is not the single commit that touches the manifest")
    manifest = _load_object(repo / manifest_rel, "SALT_CORE", manifest_rel)
    if doc["core_sha256"] != manifest.get("core_sha256"):
        raise PrecheckFailure("SALT_CORE", "core_sha256 differs from the manifest's")
    # the ancestry is recomputed from git against the public main seen before the draw; the stored boolean must equal it
    real = _guard("SALT_ANCESTRY", _git, repo, "merge-base", "--is-ancestor", freeze_commit,
                  doc["remote_main_seen_before_draw"]).returncode == 0
    if doc["freeze_commit_is_ancestor"] != real or not real:
        raise PrecheckFailure("SALT_ANCESTRY", "the freeze commit is not the public main commit seen before the draw or one of its "
                                               "ancestors, or freeze_commit_is_ancestor disagrees with git")
    _guard("SALT_RECORD_FILE", check_committed_clean, repo, salt_rel)
    salt_commit = _guard("SALT_RECORD_FILE", unique_commit, repo, salt_rel)
    _guard("SALT_RECORD_FILE", check_committed_clean, repo, record_rel)
    record_commit = _guard("SALT_RECORD_FILE", unique_commit, repo, record_rel)
    if record_commit != salt_commit:
        raise PrecheckFailure("SALT_RECORD_COMMIT", "the record and SALT.json were not committed together")
    try:
        record_bytes = (repo / record_rel).read_bytes()
    except OSError as exc:
        raise PrecheckFailure("SALT_RECORD_FILE", f"{record_rel} is not readable") from exc
    if doc["independent_record_sha256"] != hashlib.sha256(record_bytes).hexdigest():
        raise PrecheckFailure("SALT_RECORD_HASH", "independent_record_sha256 differs from the SHA-256 of the record")
    record = _load_object(repo / record_rel, "SALT_RECORD_FIELDS", record_rel)
    if any(name not in record for name in RECORD_FIELDS):
        raise PrecheckFailure("SALT_RECORD_FIELDS", "the record lacks a field of v0.5's schema")
    if (not all(strict_equal(record[name], doc[name]) for name in SHARED_FIELDS)
            or not strict_equal(record["remote_main_seen"], doc["remote_main_seen_before_draw"])):
        raise PrecheckFailure("SALT_RECORD_FIELDS", "a field of the record differs from SALT.json")
    seen = _utc(doc["remote_main_seen_utc"], "remote_main_seen_utc")
    drawn = _utc(doc["drawn_utc"], "drawn_utc")
    if not seen < drawn:
        raise PrecheckFailure("SALT_TIME_ORDER", "remote_main_seen_utc is not earlier than drawn_utc")
    if not _guard("SALT_TIME_ORDER", _commit_time, repo, freeze_commit) < drawn:
        raise PrecheckFailure("SALT_TIME_ORDER", "drawn_utc is not later than the freeze commit's commit time")
    if doc["method"] != METHOD:
        raise PrecheckFailure("SALT_METHOD", f"method must be exactly {METHOD!r}")
    drawn_by = doc["drawn_by"]
    if "Independent" not in drawn_by or not re.search(r"\btask\s+[A-Za-z0-9_.-]+", drawn_by):
        raise PrecheckFailure("SALT_DRAWN_BY", "drawn_by must name the Independent session and its task")
    # the addendum: the digest of the decoded salt, in exactly one later commit, appended to the record's freeze-time bytes
    recorded = addendum_digest(repo, freeze_record_rel)
    if recorded != digest(salt):
        raise PrecheckFailure("ADDENDUM_DIGEST", "the addendum's digest differs from the SHA-256 of the decoded salt")
    _guard("ADDENDUM_COMMIT", check_committed_clean, repo, freeze_record_rel)
    addendum_commit = _guard("ADDENDUM_COMMIT", addendum_commit_of, repo, freeze_commit, freeze_record_rel)
    _guard("ADDENDUM_COMMIT", check_pushed, repo, addendum_commit, "the addendum commit")
    before = _guard("ADDENDUM_PREFIX", _git_bytes, repo, "show", f"{freeze_commit}:{freeze_record_rel}")
    if before is None or not (repo / freeze_record_rel).read_bytes().startswith(before):
        raise PrecheckFailure("ADDENDUM_PREFIX", "the freeze record's freeze-time bytes are not a byte-for-byte prefix of the file")
    if ADDENDUM_HEADING.encode("utf-8") in before:
        raise PrecheckFailure("ADDENDUM_COMMIT", "the addendum already stands in the freeze commit's record")
    _check_freeze_rows(repo, (repo / freeze_record_rel).read_text(encoding="utf-8"), freeze_commit)
    return PrecheckResult(salt, recorded, freeze_commit, salt_commit, addendum_commit)
