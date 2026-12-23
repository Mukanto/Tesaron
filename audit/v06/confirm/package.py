"""A56 (PREREG_v0.6 section 8.10 step 7 and step 12): the run package, the canonical run manifest, the failure package and the receipt.

The run manifest (`build_manifest`) lists every output file of the package with its SHA-256 and size, and holds the code commit run (the freeze
commit: the frozen files are verified identical to it, and HEAD would differ in a clone of the result commit), the salt commit, the core hash, the
salt digest, the seed table (role, index, k, seed) of all 1,473 seeds, the run configuration and the check records. It is serialized by
`canonical_bytes`: UTF-8 JSON, sorted keys, LF line ends, a fixed indentation of two spaces, one final line feed; the file entries are sorted by
path. The manifest is not listed in itself, and nothing in it is time-dependent, so a recomputation of the same run gives the same bytes.

`write_package` is the ONLY function that writes anything of a package (PREREG 8 step 12, "Writing the run package"): it creates the run directory
(refusing an existing one: an attempt is never overwritten), writes the manifest first and syncs it to the disk, calls `after_manifest` (the caller
records there that the writing started), writes the other files in path order except those of `RESULT_NAMES`, and last those of `RESULT_NAMES`, in
that order; every file is created once with exclusive creation and made read-only. The writing is NOT atomic. An interrupted writing leaves an
incomplete package: what was written stays (nothing is removed, renamed or rewritten) and is made read-only as far as possible, and a result file
that was written in full before the interruption stays readable. `recompute_manifest` (PREREG
8.12, "The run log, the receipt and the platform", 3a-2) rebuilds the file entries from every file present in the run directory except the manifest
and the receipt, serializes the manifest again in the canonical form with its recorded non-file fields, and requires these bytes to equal
RUN_MANIFEST.json; a missing, modified or unlisted file, a manifest that lists the receipt, and a manifest that is not in canonical form all fail;
the SHA-256 of the rebuilt bytes is the recomputed hash. `verify_package` is built on it. The receipt (`RECEIPT.json`: the manifest's SHA-256 as
the Independent session received it, the receiver and the time of receipt) stays outside the manifest and is written afterwards by `write_receipt`;
`check_receipt` requires its bytes to be the canonical form of exactly its three fields and its digest to equal the recomputed hash.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from pathlib import Path
from typing import Callable

from audit.v06.confirm import runlog as RUNLOG

__all__ = ["MANIFEST_NAME", "PackageProblem", "RECEIPT_NAME", "RECORD_FIELDS", "RECORD_NAME", "RUN_ROOT", "SCHEMA", "build_manifest", "canonical_bytes", "check_receipt", "check_record",
           "RESULT_NAMES", "file_entries","recompute_manifest", "run_dir_name", "sha256_hex", "verify_package", "write_package", "write_receipt", "write_receipt_files"]

SCHEMA = "tesaron-v06-run-manifest/1"
MANIFEST_NAME = "RUN_MANIFEST.json"
RECEIPT_NAME = "RECEIPT.json"
RUN_ROOT = "run/v06"
RESULT_NAMES = ("RUN_STATUS.json", "RESULTS.json", "REPORT.txt")  # they state the result: written last, in this order (those the package has)
_HEX64 = re.compile(r"[0-9a-f]{64}")
_UTC = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|\+00:00)")
RECEIPT_FIELDS = ("manifest_sha256", "received_by", "received_utc")
RECORD_NAME = "RECEIPT_RECORD.json"  # the Independent session's five-field record, beside the run directories (run/v06/), copied byte for byte
RECORD_FIELDS = ("manifest_sha256", "run_log_sha256", "run_log_byte_length", "received_by", "received_utc")


class PackageProblem(Exception):
    """A package that cannot be verified (a missing, modified or unlisted file, a non-canonical manifest, a missing or wrong receipt)."""


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_bytes(doc) -> bytes:
    """UTF-8 JSON, sorted keys, two-space indent, LF, one final line feed; no NaN."""
    text = json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)
    return (text + "\n").encode("utf-8")


def run_dir_name(salt_digest: str) -> str:
    if not _HEX64.fullmatch(salt_digest):
        raise ValueError("the salt digest must be 64 lower-case hexadecimal characters")
    return "run-" + salt_digest[:16]


def file_entries(files: dict) -> list:
    """The manifest's file entries, sorted by path: {"bytes", "path", "sha256"}."""
    for path, data in files.items():
        if not isinstance(path, str) or not path or path.startswith("/") or ".." in path.split("/") or "\\" in path or path in (MANIFEST_NAME, RECEIPT_NAME):
            raise ValueError(f"not a valid package path: {path!r}")
        if not isinstance(data, bytes):
            raise TypeError("a package file is bytes")
    return [{"bytes": len(files[p]), "path": p, "sha256": sha256_hex(files[p])} for p in sorted(files)]


def build_manifest(kind: str, files: dict, *, code_commit: str, salt_commit: str, core: str, salt_digest: str, seed_table,
                   configuration: dict, checks: list) -> bytes:
    """The canonical run manifest. `kind`: "run" or "failure". `seed_table`: the SeedRecords (role, index, k, seed), or None if the seeds
    were not derived (a failure before that point)."""
    if kind not in ("run", "failure"):
        raise ValueError("kind must be 'run' or 'failure'")
    seeds = None if seed_table is None else [{"index": r.index, "k": r.k, "role": r.role, "seed": r.seed} for r in seed_table]
    doc = {"schema": SCHEMA, "package": kind, "code_commit": code_commit, "salt_commit": salt_commit, "core_sha256": core,
           "salt_digest": salt_digest, "seed_table": seeds, "configuration": configuration, "checks": checks, "files": file_entries(files)}
    return canonical_bytes(doc)


def _read_only(path: Path) -> None:
    os.chmod(path, stat.S_IREAD)


def _create(target: Path, data: bytes, sync: bool = False) -> None:
    """One file of a package: exclusive creation, the bytes (synced to the disk if `sync`), read-only."""
    with open(target, "xb") as fh:
        fh.write(data)
        if sync:
            fh.flush()
            os.fsync(fh.fileno())
    _read_only(target)


def _seal_incomplete(run_dir: Path) -> None:
    """After an interrupted writing: every file present in the run directory, a half-written one included, is made read-only. Best effort: an error
    here never hides the error that interrupted the writing."""
    try:
        present = [p for p in run_dir.rglob("*") if p.is_file()]
    except BaseException:  # noqa: BLE001  the caller raises the first error
        return
    for path in present:
        try:
            _read_only(path)
        except BaseException:  # noqa: BLE001  the other files are still tried
            pass


def write_package(run_dir: Path, files: dict, manifest: bytes, after_manifest: Callable[[], None] | None = None) -> list:
    """Write the package once and return the paths written (the files in path order, then the manifest; this is not the order of writing). Refuses an
    existing run directory, in which nothing is touched, and a manifest that does not list exactly `files`. The order of writing: the manifest, synced;
    `after_manifest()`; the other files in path order; those of `RESULT_NAMES`, in that order. Whatever stops the writing (any BaseException, one of
    `after_manifest` included) is raised again after the files present have been made read-only; nothing is removed."""
    listed = json.loads(manifest.decode("utf-8"))["files"]
    if [e["path"] for e in listed] != sorted(files) or any(e["sha256"] != sha256_hex(files[e["path"]]) for e in listed):
        raise PackageProblem("the manifest does not list exactly the files to write")
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=False)  # an attempt is never overwritten
    try:
        _create(run_dir / MANIFEST_NAME, manifest, sync=True)
        if after_manifest is not None:
            after_manifest()
        order = [rel for rel in sorted(files) if rel not in RESULT_NAMES] + [rel for rel in RESULT_NAMES if rel in files]
        for rel in order:
            target = run_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            _create(target, files[rel])
    except BaseException:  # noqa: BLE001  KeyboardInterrupt included; raised again
        _seal_incomplete(run_dir)
        raise
    return [run_dir / rel for rel in sorted(files)] + [run_dir / MANIFEST_NAME]


def recompute_manifest(run_dir: Path) -> tuple:
    """(manifest dict, the manifest rebuilt from the files present, its SHA-256). The file entries are rebuilt from EVERY file present in the run
    directory except RUN_MANIFEST.json and RECEIPT.json (so an unlisted file fails too), the manifest is serialized again in the canonical form with
    its recorded non-file fields, and these bytes must equal RUN_MANIFEST.json; their SHA-256 is the recomputed hash (PREREG 8.12, 3a-2). Raises
    PackageProblem for a missing manifest, a manifest that is not JSON or lists the receipt or itself, a listed file that is missing or differs, a
    file that is not listed, or a manifest that is not in the canonical form."""
    run_dir = Path(run_dir)
    path = run_dir / MANIFEST_NAME
    if not path.is_file():
        raise PackageProblem("the run manifest is missing")
    raw = path.read_bytes()
    try:
        doc = json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        raise PackageProblem("the run manifest is not readable JSON") from exc
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA or not isinstance(doc.get("files"), list):
        raise PackageProblem("the run manifest is not a run manifest")
    listed = [e.get("path") if isinstance(e, dict) else None for e in doc["files"]]
    if not all(isinstance(p, str) for p in listed):
        raise PackageProblem("the manifest's file entries are not file entries")
    if any(p in (MANIFEST_NAME, RECEIPT_NAME) for p in listed):
        raise PackageProblem("the manifest lists the receipt or itself")
    if listed != sorted(listed) or len(set(listed)) != len(listed):
        raise PackageProblem("the manifest's file entries are not sorted by path")
    present = {p.relative_to(run_dir).as_posix(): p for p in run_dir.rglob("*") if p.is_file()}
    present.pop(MANIFEST_NAME, None)
    present.pop(RECEIPT_NAME, None)
    entries = []
    for rel in sorted(present):
        data = present[rel].read_bytes()
        entries.append({"bytes": len(data), "path": rel, "sha256": sha256_hex(data)})
    by_path = {e["path"]: e for e in entries}
    for e in doc["files"]:
        if e["path"] not in by_path:
            raise PackageProblem(f"a listed file is missing: {e['path']}")
        if by_path[e["path"]] != e:
            raise PackageProblem(f"a listed file differs from the manifest: {e['path']}")
    extra = sorted(set(by_path) - set(listed))
    if extra:
        raise PackageProblem(f"a file of the package is not listed in the manifest: {extra[0]}")
    rebuilt = canonical_bytes({**doc, "files": entries})
    if rebuilt != raw:
        raise PackageProblem("the run manifest is not in canonical form")
    return doc, rebuilt, sha256_hex(rebuilt)


def verify_package(run_dir: Path) -> tuple:
    """(manifest dict, SHA-256 of the manifest): `recompute_manifest` and nothing else."""
    doc, _, digest = recompute_manifest(run_dir)
    return doc, digest


def write_receipt(run_dir: Path, manifest_sha256: str, received_by: str, received_utc: str) -> Path:
    """The receipt of the Independent session (written from its reply): exactly the three fields of RECEIPT_FIELDS; never overwritten."""
    receipt = {"manifest_sha256": manifest_sha256, "received_by": received_by, "received_utc": received_utc}
    _check_receipt_doc(receipt)
    target = Path(run_dir) / RECEIPT_NAME
    with open(target, "xb") as fh:
        fh.write(canonical_bytes(receipt))
    _read_only(target)
    return target


def _check_receipt_doc(doc) -> None:
    if not isinstance(doc, dict) or tuple(sorted(doc)) != tuple(sorted(RECEIPT_FIELDS)):
        raise PackageProblem("the receipt must hold exactly manifest_sha256, received_by and received_utc")
    if not isinstance(doc["manifest_sha256"], str) or not _HEX64.fullmatch(doc["manifest_sha256"]):
        raise PackageProblem("the receipt's digest is not 64 lower-case hexadecimal characters")
    if not isinstance(doc["received_by"], str) or not doc["received_by"].strip() or not isinstance(doc["received_utc"], str) \
            or not _UTC.fullmatch(doc["received_utc"]):
        raise PackageProblem("the receipt names no receiver or has no ISO 8601 UTC time of receipt")


def check_receipt(run_dir: Path, manifest_sha256: str) -> dict:
    """The receipt of `run_dir`: it exists, its bytes equal the canonical form of its content (which refuses a duplicated key and any other
    formatting), it holds exactly the three fields with the types of `_check_receipt_doc`, and its digest equals `manifest_sha256` (the recomputed
    hash of the manifest, which equals the SHA-256 of RUN_MANIFEST.json). PackageProblem otherwise."""
    path = Path(run_dir) / RECEIPT_NAME
    if not path.is_file():
        raise PackageProblem("no receipt of the manifest's digest is recorded")
    raw = path.read_bytes()
    try:
        doc = json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        raise PackageProblem("the receipt is not readable JSON") from exc
    _check_receipt_doc(doc)
    if canonical_bytes(doc) != raw:
        raise PackageProblem("the receipt is not in canonical form (a duplicated key or other formatting)")
    if doc["manifest_sha256"] != manifest_sha256:
        raise PackageProblem("the receipt's digest differs from the recomputed hash of the manifest")
    return doc


def _check_record_doc(doc) -> None:
    """The five-field record (PREREG 8.12, "The run log at receipt", "The mechanics" and the designer's completions): exactly its five fields;
    `manifest_sha256` and `run_log_sha256` 64 lower-case hexadecimal characters; `run_log_byte_length` an int (not a bool) greater than zero;
    `received_by` non-empty text; `received_utc` an ISO 8601 UTC time stamp."""
    if not isinstance(doc, dict) or sorted(doc) != sorted(RECORD_FIELDS):
        raise PackageProblem("the receipt record must hold exactly manifest_sha256, run_log_sha256, run_log_byte_length, received_by and received_utc")
    for key in ("manifest_sha256", "run_log_sha256"):
        if not isinstance(doc[key], str) or not _HEX64.fullmatch(doc[key]):
            raise PackageProblem(f"the receipt record's {key} is not 64 lower-case hexadecimal characters")
    if type(doc["run_log_byte_length"]) is not int or doc["run_log_byte_length"] <= 0:
        raise PackageProblem("the receipt record's run_log_byte_length is not an integer greater than zero")
    if not isinstance(doc["received_by"], str) or not doc["received_by"].strip() or not isinstance(doc["received_utc"], str) \
            or not _UTC.fullmatch(doc["received_utc"]):
        raise PackageProblem("the receipt record names no receiver or has no ISO 8601 UTC time of receipt")


def check_record(record_path: Path, receipt: dict) -> dict:
    """The receipt record at `record_path`: it exists, its bytes equal the canonical form of its content, it is valid (`_check_record_doc`), and its
    three fields shared with RECEIPT.json (`manifest_sha256`, `received_by`, `received_utc`) are `salt.strict_equal` to the receipt's (type-exact, N1).
    PackageProblem otherwise. Returns the record."""
    from audit.v06.confirm.salt import strict_equal

    path = Path(record_path)
    if not path.is_file():
        raise PackageProblem("the receipt record is missing")
    raw = path.read_bytes()
    try:
        doc = json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        raise PackageProblem("the receipt record is not readable JSON") from exc
    _check_record_doc(doc)
    if canonical_bytes(doc) != raw:
        raise PackageProblem("the receipt record is not in canonical form")
    if not all(strict_equal(doc[k], receipt.get(k)) for k in RECEIPT_FIELDS):
        raise PackageProblem("the receipt record and RECEIPT.json differ in a shared field")
    return doc


def write_receipt_files(run_dir: Path, record_bytes: bytes) -> tuple:
    """The helper of the receiving process (a library function, not a command; PREREG 8.12, "The run log at receipt"). It validates the five-field record
    (canonical form, types), requires its `manifest_sha256` to equal the recomputed hash of the package at `run_dir`, makes the checks of `report` on
    the run log beside the run directory (2026-12-23: `runlog.check_receipt_prefix` for the recorded prefix and the lines after it,
    `runlog.check_written` for `written` with the package's hash after the start), since both files are created once, then creates, with exclusive
    creation and read-only, `RECEIPT.json` (the three shared fields, canonical) in the run directory and the record, byte for byte, in the folder above it
    (`RECEIPT_RECORD.json`). Either file existing already is a refusal and nothing is written, as is any failed check. It calls `write_receipt` for RECEIPT.json. Returns the two paths."""
    run_dir = Path(run_dir)
    try:
        doc = json.loads(record_bytes.decode("utf-8"))
    except ValueError as exc:
        raise PackageProblem("the receipt record is not readable JSON") from exc
    _check_record_doc(doc)
    if canonical_bytes(doc) != record_bytes:
        raise PackageProblem("the receipt record is not in canonical form")
    manifest, _, digest = recompute_manifest(run_dir)
    if doc["manifest_sha256"] != digest:
        raise PackageProblem("the receipt record's manifest hash differs from the recomputed hash of the package")
    log_path = run_dir.parent / RUNLOG.LOG_NAME
    try:
        RUNLOG.check_receipt_prefix(log_path, doc["run_log_sha256"], doc["run_log_byte_length"])
        RUNLOG.check_written(RUNLOG.RunLog(log_path), manifest.get("salt_digest"), digest)
    except RUNLOG.RunLogError as exc:
        raise PackageProblem(f"the run log does not pass the checks of `report`: {exc}") from exc
    record_path = run_dir.parent / RECORD_NAME
    if (run_dir / RECEIPT_NAME).exists() or record_path.exists():
        raise PackageProblem("the receipt or its record exists already")
    receipt = write_receipt(run_dir, doc["manifest_sha256"], doc["received_by"], doc["received_utc"])
    with open(record_path, "xb") as fh:
        fh.write(record_bytes)
    _read_only(record_path)
    return receipt, record_path
