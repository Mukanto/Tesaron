"""A56 (PREREG_v0.6 section 8 steps 11 and 12; "The run log, the receipt and the platform", author's decision 3a-1 (a)): the run log of the `test`
command, and the started marker.

The log is `run/v06/RUN_LOG.jsonl`: an append-only file of one JSON object per line, written only through `RunLog.append` (a file opened with the
mode "ab", flushed and synced; nothing in this package unlinks, truncates, rewrites or opens the log for writing in any other way: a test scans
the sources for it). It records STRUCTURAL events only: the pre-run checks and their outcomes, the start of confirmatory execution, the seed
derivation, one line per attempt with its structural status, the failure location, the start of the writing of the package (`package_started`: the
manifest is on disk, no other file yet) and the written package (`written`: after the last file). A package whose writing is not closed by `written`
is incomplete (PREREG 8 step 12, "Writing the run package"). Every event is validated against
`audit.v06.allowlist` with the key list `LOG_KEYS` before it is written, so no AUC, t, p, correctness count or label can enter it, and an injected
key outside the list is refused. The time stamp and the sequence number are added by the log, not by the caller.

Where it lives: in the working tree, git-ignored. The path is listed in `.gitignore` and that entry is in the freeze commit (the pre-run check
GITIGNORE of `run_v06` confirms it mechanically), so a recorded failure never makes the working tree unclean (PREREG 8.10.5 counts every untracked file)
and the checks may be repeated (8.12); the log stays outside the run manifest, so its time stamps never change the manifest hash; the final
publication of a run, successful or failed, adds the log by name. `reproduce` only reads the published log and writes its own events to a run log
OUTSIDE the repository, at the path of its mandatory `--repro-log` (PREREG 8.10.5, "Ignored paths"; the clean-tree check counts ignored paths too, so
only the run log itself may be ignored). Development mode never writes a run log.

A write that fails (PREREG 8 step 12, 2026-12-23) is tried again, three times in about ten seconds (`RETRY_PAUSES`), since a virus scanner or a
backup can hold the file for a moment. If the line already stands in the log, only the sync is repeated; a line written in part is never repaired
(the write has then failed). The chain check's event also records HEAD, the public main and the number of public refs that the check saw.
`holds_start` answers the question of "the edge of the start": whether the `started` line stands in the log in full.

`started(salt_digest)`: whether a `started` event with that salt digest exists. PREREG 8.12: once the start is recorded for a given freeze and salt no
later `test` is allowed; `run_v06.run_test` refuses on it. `check_published` is the reading check of `reproduce` on the published log,
`check_written` the one of `report` on the log beside the run directory.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from audit.v06.allowlist import validate

__all__ = ["EVENTS", "LOG_KEYS", "LOG_NAME", "LOG_REL", "RETRY_PAUSES", "RunLog", "RunLogError", "check_published", "check_receipt_prefix", "check_written",
           "default_log_path"]

LOG_NAME = "RUN_LOG.jsonl"
LOG_REL = "run/v06/RUN_LOG.jsonl"  # tracked only by the explicit publication; listed in .gitignore
EVENTS = ("check", "pre_run_failure", "refused", "started", "seeds", "attempt", "failure", "package_started", "written", "interrupted_before_start",
          "reproduce")
LOG_KEYS = frozenset({"event", "seq", "utc", "check", "passed", "code", "stage", "mode", "salt_digest", "attempt", "status", "fold",
                      "exit_status", "n_seeds", "manifest_sha256", "outcome_kind", "location", "exception_type", "n_files",
                      "head", "public_main", "n_public_refs"})
RETRY_PAUSES = (2.0, 3.0, 5.0)  # seconds before each of the three further tries of a failed write


class RunLogError(RuntimeError):
    """The log cannot be read or written (a corrupt line, a missing directory, a refused event)."""


def default_log_path(repo: Path) -> Path:
    return Path(repo) / LOG_REL


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


class RunLog:
    def __init__(self, path: Path, clock: Callable[[], str] = _utc_now, pause: Callable[[float], None] | None = None):
        self.path = Path(path)
        self._clock = clock
        self._pause = pause  # waits between the tries of a failed write (None: `time.sleep`; tests give one that does not wait)

    def _wait(self, seconds: float) -> None:
        (self._pause or time.sleep)(seconds)

    def events(self) -> list:
        """Every event, in order. A line that is not a JSON object is a RunLogError (never skipped)."""
        if not self.path.exists():
            return []
        out = []
        for n, raw in enumerate(self.path.read_bytes().split(b"\n"), 1):
            if not raw:
                continue
            try:
                ev = json.loads(raw.decode("utf-8"))
            except ValueError as exc:
                raise RunLogError(f"line {n} of the run log is not readable") from exc
            if not isinstance(ev, dict) or "event" not in ev:
                raise RunLogError(f"line {n} of the run log is not an event")
            out.append(ev)
        return out

    def append(self, event: dict) -> dict:
        """Validate and append one event; returns the written dict (with `seq` and `utc`)."""
        if event.get("event") not in EVENTS:
            raise RunLogError("an unknown event name")
        if "seq" in event or "utc" in event:
            raise RunLogError("the sequence number and the time stamp belong to the log")
        validate(event, LOG_KEYS)  # raises OutputRefused for a key outside the list or a string that may carry an identity
        record = line = before = failure = None
        for pause in (None, *RETRY_PAUSES):
            if pause is not None:
                self._wait(pause)
            try:
                if line is None:  # the sequence number, the line and the length of the log before the first write
                    seq = len(self.events()) + 1
                    record = {**event, "seq": seq, "utc": self._clock()}
                    self.path.parent.mkdir(parents=True, exist_ok=True)
                    before = self.path.stat().st_size if self.path.exists() else 0
                    line = (json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
                standing = self.path.read_bytes()[before:] if self.path.exists() else b""
                if standing not in (b"", line):
                    raise RunLogError("a line of the run log was written in part: it is never repaired")
                with open(self.path, "ab", buffering=0) as fh:  # append only: nothing is ever rewritten
                    if not standing and fh.write(line) != len(line):
                        raise RunLogError("a line of the run log was written in part: it is never repaired")
                    os.fsync(fh.fileno())  # if the line stands already, only the sync is repeated
                return record
            except OSError as exc:
                failure = exc
        raise RunLogError("the run log cannot be written") from failure

    def holds_start(self, salt_digest: str) -> bool:
        """Whether a `started` event of the salt digest stands in the log in full (PREREG 8 step 12, "The edge of the start"): a line that is
        terminated and readable. Unlike `events` it does not fail on a line written in part. A log that cannot be read, after the same further
        tries, holds none."""
        for pause in (None, *RETRY_PAUSES):
            if pause is not None:
                self._wait(pause)
            try:
                data = self.path.read_bytes()
                break
            except FileNotFoundError:
                return False
            except OSError:
                continue
        else:
            return False
        for raw in data.split(b"\n")[:-1]:
            try:
                ev = json.loads(raw.decode("utf-8"))
            except ValueError:
                continue
            if isinstance(ev, dict) and ev.get("event") == "started" and ev.get("salt_digest") == salt_digest:
                return True
        return False

    def started(self, salt_digest: str) -> bool:
        return any(ev.get("event") == "started" and ev.get("salt_digest") == salt_digest for ev in self.events())


def check_published(log: RunLog, salt_digest: str, manifest_sha256: str) -> None:
    """`reproduce`'s reading check of the published log (3a-1): it reads without error, its sequence numbers are 1 to n in order, it holds exactly
    one `started` event for the salt digest and, later, a `written` event of a run package (`outcome_kind` "run") naming the recorded manifest's
    hash. RunLogError otherwise. Nothing is written."""
    events = log.events()
    if [e.get("seq") for e in events] != list(range(1, len(events) + 1)):
        raise RunLogError("the sequence numbers of the published log are not 1 to n in order")
    starts = [e["seq"] for e in events if e["event"] == "started" and e.get("salt_digest") == salt_digest]
    if len(starts) != 1:
        raise RunLogError("the published log must hold exactly one started event for the salt digest")
    if not any(e["event"] == "written" and e["seq"] > starts[0] and e.get("outcome_kind") == "run" and e.get("manifest_sha256") == manifest_sha256
               for e in events):
        raise RunLogError("the published log has no later written event of a run package with the recorded manifest hash")


def check_written(log: RunLog, salt_digest: str, manifest_sha256: str) -> None:
    """`report`'s reading check (PREREG 8 step 12, "Writing the run package"): the log holds a `started` event with the salt digest and, later, a
    `written` event naming the recomputed manifest hash, of a run package or a failure package. RunLogError otherwise. Nothing is written."""
    events = log.events()
    first = next((i for i, e in enumerate(events) if e["event"] == "started" and e.get("salt_digest") == salt_digest), None)
    if first is None or not any(e["event"] == "written" and e.get("manifest_sha256") == manifest_sha256 for e in events[first + 1:]):
        raise RunLogError("the run log has no written event with the recomputed manifest hash after the start of the attempt")


def check_receipt_prefix(path, sha256_hex: str, length: int) -> list:
    """The run log at receipt (PREREG 8.12, "The run log at receipt", 3a follow-up, "The mechanics" steps 5 to 7). The first `length` bytes of the file
    at `path` hash to `sha256_hex`; the prefix ends at the end of a complete JSONL line (its last byte is a line feed) and its lines are JSON objects of
    the event list with the sequence numbers 1 to n. Everything after the prefix is a list of additional records: each is a complete line (ends with a
    line feed; a half last line fails), a JSON object whose `event` is in `EVENTS`, whose keys are a subset of `LOG_KEYS`, and whose `seq` continues the
    previous one without a gap. Returns the sequence numbers of the additional records. RunLogError otherwise. Nothing is written."""
    try:
        data = Path(path).read_bytes()
    except OSError as exc:
        raise RunLogError("the run log cannot be read") from exc
    if type(length) is not int or length <= 0 or len(data) < length:
        raise RunLogError("the run log is shorter than the recorded prefix")
    if hashlib.sha256(data[:length]).hexdigest() != sha256_hex:
        raise RunLogError("the prefix of the run log differs from the recorded hash")
    if data[length - 1:length] != b"\n":
        raise RunLogError("the recorded prefix does not end at the end of a complete line")

    def lines_of(chunk: bytes, what: str) -> list:
        if chunk and not chunk.endswith(b"\n"):
            raise RunLogError(f"the {what} ends with a half line")
        out = []
        for raw in chunk.split(b"\n")[:-1]:
            try:
                event = json.loads(raw.decode("utf-8"))
            except ValueError as exc:
                raise RunLogError(f"a line of the {what} is not JSON") from exc
            if not isinstance(event, dict) or event.get("event") not in EVENTS or not set(event) <= LOG_KEYS or type(event.get("seq")) is not int:
                raise RunLogError(f"a line of the {what} is not an event of the run log")
            out.append(event["seq"])
        return out

    prefix = lines_of(data[:length], "recorded prefix")
    if prefix != list(range(1, len(prefix) + 1)):
        raise RunLogError("the sequence numbers of the recorded prefix are not 1 to n in order")
    added = lines_of(data[length:], "part after the recorded prefix")
    if added != list(range(len(prefix) + 1, len(prefix) + 1 + len(added))):
        raise RunLogError("the records after the prefix do not continue its sequence numbers without a gap")
    return added
