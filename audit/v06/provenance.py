"""The machine-readable provenance table of Tesaron v0.6 (PREREG_v0.6 section 9, "The provenance (S4 (a), technical condition 8.4)", and Appendix A, A58).

This module holds two things and nothing else: `TABLE`, one record per function of every *reuse* and *frozen* row of Appendix A, and `generate(repo)`, which
turns the table into the bytes of `prereg/v06/PROVENANCE_v0.6.json`, deterministically. The four checks of the table (agreement with the (row, status)
markers of Appendix A, presence of every function by the AST, byte-equal regeneration, the hashes of the frozen files) are made by
`audit.v06.prefreeze_check`; only its subcommand `provenance --write` writes the file. The table is implementation data, shown mechanically to agree with
Appendix A: it is never a second normative source (the text governs the code, not the reverse).

A record has the fields `row_id` (the Appendix A row), `status` (`reuse` or `frozen`), `file` (repository-relative POSIX path) and `function` (qualified
name, `Class.method` for a method). A row that names three functions gives three records. The generated file is canonical JSON (UTF-8, sorted keys, LF,
two-space indent, a closing LF); its records are sorted by `row_id` and `function` as strings. Each record also holds `sha256`, the SHA-256 of the file as
it stands in the tree to be frozen; a frozen record also holds `earlier_manifest` (the path of the latest earlier manifest, v0.5, then v0.3, then v0.2,
that lists the file) and `earlier_sha256` (that manifest's hash of the file; the pre-freeze check requires it to be identical to `sha256`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import NamedTuple

from audit import freeze as base

REPO = Path(__file__).resolve().parent.parent.parent
OUTPUT_REL = "prereg/v06/PROVENANCE_v0.6.json"
EARLIER_MANIFESTS = ("prereg/v05/FREEZE_v0.5.json", "prereg/v03/FREEZE_v0.3.json", "prereg/FREEZE_v0.2.json")  # the latest first
FORMAT = 1


class Record(NamedTuple):
    row_id: str
    status: str
    file: str
    function: str


def _r(row_id: str, status: str, file: str, *functions: str) -> tuple:
    return tuple(Record(row_id, status, file, function) for function in functions)


TABLE: tuple = (
    *_r("A4", "frozen", "audit/v05/worlds.py", "generate_world_v05"),
    *_r("A5", "frozen", "tesaron/encoder/context.py", "Context.from_world"),
    *_r("A5", "reuse", "audit/v06/drawing.py", "encode_at"),
    *_r("A6", "frozen", "audit/v05/worlds.py", "check_valid_v05"),
    *_r("A7", "reuse", "audit/v06/outer.py", "inputs_of"),
    *_r("A8", "reuse", "audit/v06/folds.py", "split_relation_atoms_balanced", "fold_reports_balanced"),
    *_r("A10", "reuse", "audit/v06/sealed_labels.py", "SealedLabels.claim_labels"),
    *_r("A12", "reuse", "audit/v06/estimate.py", "learn_support"),
    *_r("A13", "reuse", "audit/v06/estimate.py", "equal_c"),
    *_r("A14", "reuse", "audit/v06/estimate.py", "learn_support"),
    *_r("A15", "frozen", "tesaron/degrees.py", "support_degrees_from_world"),
    *_r("A16", "reuse", "audit/v06/units.py", "relation_units"),
    *_r("A17", "reuse", "audit/v06/scores.py", "initial_facts", "claim_scores"),
    *_r("A18", "reuse", "audit/v06/universe.py", "evaluate_pass"),
    *_r("A19", "reuse", "audit/v06/groups.py", "assign_groups"),
    *_r("A20", "reuse", "audit/v06/auc.py", "tie_aware_auc", "macro_auc"),
    *_r("A27", "reuse", "audit/v06/pairs.py", "opportunity_reports", "source_counts", "access_profile", "r1_accessibility", "coverage_counts"),
    *_r("A28", "reuse", "audit/v06/pairs.py", "pair_sources", "within_pair_permutations"),
    *_r("A38", "reuse", "audit/v06/estimate.py", "s12_closure"),
    *_r("A39", "frozen", "audit/v05/runner/arms.py", "band_outcome", "wilson_row", "undefined_as_fails_row", "flat_profile_probability", "poisson_binomial",
        "tail_at_least"),
    # A58 and A59 (the row-exact rule of PREREG section 9, author 2026-12-08): the records of a row are exactly the frozen functions that the row's tools use directly.
    # A58: prefreeze_check.py and provenance.py; A59: freeze.py and clone_verify.py. Frozen modules are those of `audit.*` (outside audit/v06) and `tesaron.*`.
    *_r("A58", "frozen", "audit/prefreeze_check.py", "gate_file_hashes"),
    *_r("A58", "frozen", "audit/v03/prefreeze_check.py", "first_difference"),
    *_r("A58", "frozen", "audit/freeze.py", "load_manifest", "sha256_file", "verify_manifest"),
    *_r("A59", "frozen", "audit/freeze.py", "_expand", "core_hash", "load_manifest", "sha256_file", "verify_manifest", "write_manifest"),
    *_r("A59", "frozen", "audit/prefreeze_check.py", "staged_blobs"),
)


def generate(repo: Path = REPO) -> bytes:
    """The bytes of `PROVENANCE_v0.6.json` for the tree at `repo`: canonical JSON, deterministic. Reads the files of the table and the earlier manifests; a
    frozen record whose file no earlier manifest lists is a ValueError (nothing is guessed). Writes nothing."""
    root = Path(repo).resolve()
    manifests = []
    for rel in EARLIER_MANIFESTS:
        path = root / rel
        listed = base.load_manifest(str(path))["files"]
        manifests.append((rel, {(path.parent / key).resolve().relative_to(root).as_posix(): value for key, value in listed.items()}))
    records = []
    for rec in sorted(TABLE, key=lambda r: (r.row_id, r.function)):
        doc = {"row_id": rec.row_id, "status": rec.status, "file": rec.file, "function": rec.function, "sha256": base.sha256_file(str(root / rec.file))}
        if rec.status == "frozen":
            found = next(((rel, table[rec.file]) for rel, table in manifests if rec.file in table), None)
            if found is None:
                raise ValueError(f"no earlier manifest lists the frozen file {rec.file}")
            doc["earlier_manifest"], doc["earlier_sha256"] = found
        records.append(doc)
    text = json.dumps({"provenance_format": FORMAT, "records": records}, sort_keys=True, indent=2, ensure_ascii=False)
    return (text + "\n").encode("utf-8")
