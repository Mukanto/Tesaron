#!/usr/bin/env python
"""The frozen comparison of the post-run recomputation (PREREG_v0.6 section 6.1, "The post-run recomputation", section 4, "Post-run recomputation notices", and
section 9, "Part 3c-2, B", "The correction round"; B-K4 and B-K6).

    py -B audit/v06/f3/compare.py --run RESULTS.json --prr-attempt DIR [--prr-attempt DIR] [--prr-attempt DIR] [--resolution-agent DIR]
                                  [--input-check-report REPORT.json] [--input-check-repeat REPORT.json] --out REPORT.json

`--run` is the run's `RESULTS.json`. Each folder holds one agent's output (`PRR_RESULT.json`, `INPUT_CHECKS.json`). `--input-check-report` is the output of
`audit/v06/f3/check_inputs.py` on the run's `F3_INPUTS/`, made by the Independent session; `--input-check-repeat` is a second report of the same form, made by
the Independent session on the same inputs. `--lock` and `--schema` default to `requirements.lock` and `OUTPUT_SCHEMA.json` beside this file. The report is one
deterministic JSON file (sorted keys, two-space indent, one final line feed); a rerun on the same files gives the same bytes. Nothing is printed but the path of the
report and one status line. This script imports the standard library and the locked `jsonschema` (with its `referencing`) and nothing of the repository.

Start. The installed versions of the five locked distributions are checked against `requirements.lock`, the installed files of each against the hashes of its
dist-info `RECORD`, and the SHA-256 of the schema file against the pinned value `SCHEMA_SHA256`. Any difference refuses (exit status 3) before anything is read.

Validation and comparison are two steps. Validation: `Draft7Validator` on the local schema with a `referencing` registry that holds only the schema and has no
retrieval (a non-local `$ref` fails and never fetches). An agent is complete iff its `PRR_RESULT.json` is present, is JSON and validates; otherwise it is INCOMPLETE
(Q-A2): never a disagreement. The same definition holds for both roles. `INPUT_CHECKS.json` is a separate audit record: one that is missing or invalid is recorded
(`input_failures.agent_check_records`), never makes the agent incomplete, never opens another attempt, never removes a disagreement and is no input failure by itself;
that agent has then reported no input failure. `RESULTS.json` is validated too and its errors are reported; the comparison runs anyway.

The two roles (section 6.1). The PRR attempts (`--prr-attempt`, one to three, in the order they were started) are the PRR agent and the new agents tried only because
an earlier one could not complete; the first complete attempt is the PRR, the independent computation the comparison rests on. An attempt listed after a complete one is
refused, complete or not. The resolution agent (`--resolution-agent`, at most one, fixed in advance) is the single second fresh agent of section 6.1. It is accepted only
when a complete PRR has a disagreement, it is not a retry of the PRR and it is never started again; if it gives no result the disagreement is confirmed. One output
folder never serves in two roles. A third complete agent can never become the resolution agent afterwards. A `RoleError` (no or more than three attempts, an attempt after
a complete one, a resolution agent without a complete PRR or without a disagreement) refuses: exit status 3, no report.

Comparison (P1): every field exactly, at every depth: the same keys, the same list lengths, the same JSON types (a boolean is not an integer), the same strings and
integers. The one exception is `h1.p`: both values must be finite binary64 strings in [0, 1] in the form of the schema's `probability` (never NaN, never an infinity),
and |p_run - p_PRR| <= 1e-12 as an absolute difference, evaluated exactly on the two doubles against the double 1e-12 (never relative). A missing, an extra or a
wrong-typed field is a disagreement. Each disagreeing JSON path takes the `x-prr-blocks` of the nearest annotated schema node; the field is of class H1 iff "V" is in
that list, descriptive otherwise.

Resolution (`resolve`, the one place of the rule). For every disagreement of the PRR: with no resolution agent it is `pending` (neither resolved nor confirmed; nothing is
withdrawn for it, and the blocks it would withdraw are listed as `pending_blocks`); with a resolution agent that is not complete it is `confirmed`; with a complete
one that agrees with the run on the field it is `first_agent_erred` (nothing withdrawn); otherwise `confirmed`. Only `confirmed` withdraws. Every disagreement stays in the
report whatever the resolution. A descriptive field never withdraws the verdict (asserted).

Input failures (a section apart from the computation). (1) The section 3.6 checks that a complete agent (PRR or resolution agent) reported as failed in a valid
`INPUT_CHECKS.json` and that failed again in the first report are confirmed (`confirmed_by` "input_check_report"); the others are unconfirmed. "Again" is the same
violation in the same file: the same check, the same attempt and the same file by base name, exactly (for `attempt_files` the report's `attempt_NN.json` names the whole
set of attempt files; an agent's entry without a file matches nothing; the reason is free text and is not compared). The blocks come from the file that the first report
names. Failed checks of the first report that no complete agent reported as failed (by the same match; an agent's "passed" does not undo them) are `tool_only` and follow
the rule of (2): with no valid repeat on the same inputs `pending`; the repeat report fails the same check with the same file, attempt and reason `confirmed` (the blocks
of the file in the map are withdrawn); otherwise `unconfirmed` (nothing withdrawn, both findings kept; one that only the repeat has is unconfirmed too). They also apply
when no attempt is complete.
(2) The allowed-and-forbidden-fields check:
for every file with `passed: false` in the `fields` of either report (matched by file name): with no repeat report, or one that is not valid or is about other inputs (a
different or a null `manifest_sha256`), the failure is `pending` and the repeat report is not used; with a valid repeat on the same inputs the problems are judged per
(file, problem text): a problem that both reports list for the file is confirmed, one that only one lists is unconfirmed, and a file with at least one confirmed problem is
`confirmed` (the blocks of `x-prr-input-blocks` are withdrawn; a file outside the format has no entry in the map and withdraws nothing, but counts as a confirmed input
failure); a file whose problems differ completely between the two reports is `unconfirmed`, with both lists kept.
(3) The presence of `BOOTSTRAP.json` (`bootstrap_presence`, which is not given the run's document): present iff the
first report has a `fields` entry for it; needed iff the PRR's own `selection` selected `n_required` worlds. Status in this order: `undetermined` (no valid report, no
complete PRR, a null or foreign manifest hash, a resolution agent whose own selection gives the other answer), `agrees`, `pending` (they differ while the PRR has a
pending disagreement), `failure` (they differ, in either direction): only a failure is an input failure of `BOOTSTRAP.json` (blocks B5 and B7) and it confirms an agent's
failed `bootstrap` check that names `BOOTSTRAP.json` and that the first report does not repeat (`confirmed_by` "bootstrap_presence"). Nothing pending or unconfirmed is
ever shown as confirmed.

Completeness and status. `completeness` holds `prr_complete` (some attempt is complete), `input_check_complete` (a valid first report exists and, once a PRR is complete,
it is about the agents' inputs: its `manifest_sha256` is not null and is that of the PRR or of a complete resolution agent), `complete` (both), `attempts_used`,
`restart_permitted` (a further PRR attempt: only if no attempt is complete and fewer than three were used; never because of a disagreement or of the input check) and the
`reasons`. An input check that could not be made follows the rule of the incomplete PRR (section 4): nothing is withdrawn on that ground, and only the input check is made
again with the frozen tool; the `reasons` name that cause ("the input check could not be completed: ...") apart from the reason of the PRR attempts, and never describe it
as agents that failed. `status` is `incomplete` if not complete, else `pending` if `pending` is not empty, else `complete`. `pending` lists, in this order,
"resolution_agent" (a disagreement has no resolution) and "input_check_repeat" (a field failure or a `tool_only` failure has no valid repetition). An incompleteness or a pending never withdraws
anything by itself and never hides a confirmed finding: confirmed disagreements and confirmed input failures stay in `withdrawn_blocks` (`verdict_withdrawn` iff V is in it).

Exit status: 0 complete, no confirmed disagreement and no confirmed input failure; 1 complete, with a confirmed disagreement or a confirmed input failure (also one
whose map entry is empty); 2 usage (0 or more than 3 `--prr-attempt`, more than one `--resolution-agent`, a folder that does not exist, the same folder twice, the two
check-input reports the same file, a repeat without a first report, an existing `--out`); 3 refused (lock, installed files, schema pin, a RoleError, a file that exists but
cannot be read); 4 incomplete; 5 pending. A missing file is "no result"; a file that cannot be read is never taken for an agent that gave no result.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import os
import re
import sys
from fractions import Fraction
from importlib import metadata
from pathlib import Path

__all__ = ["EXIT_INCOMPLETE", "EXIT_OK", "EXIT_PENDING", "EXIT_REFUSED", "EXIT_USAGE", "EXIT_WITHDRAWN", "MAX_PRR_ATTEMPTS", "P_PATH", "P_TOLERANCE", "RoleError",
           "SCHEMA_SHA256", "bootstrap_presence", "check_environment", "classify", "compare_docs", "field_failures", "load_json", "main", "resolve", "run_comparison",
           "schema_blocks", "validate_document"]

SCHEMA_SHA256 = "93c610836a93809d647c2554049b7688208ae3c9ec8a77d2ed9603e4604dc419"
LOCKED = ("jsonschema", "attrs", "jsonschema-specifications", "referencing", "rpds-py")
HERE = Path(__file__).resolve().parent
EXIT_OK, EXIT_WITHDRAWN, EXIT_USAGE, EXIT_REFUSED, EXIT_INCOMPLETE, EXIT_PENDING = 0, 1, 2, 3, 4, 5
MAX_PRR_ATTEMPTS = 3
P_PATH = ("h1", "p")
P_TOLERANCE = Fraction(1e-12)  # the double 1e-12, taken exactly
PROBABILITY = re.compile(r"^((0|[1-9][0-9]*)\.[0-9]+|[1-9](\.[0-9]+)?e-[0-9]+)$")  # the schema's `probability`
REPORT_FORMAT = "tesaron-v0.6-prr-compare-2"
CHECKER_FORMAT = "tesaron-v0.6-prr-input-checker-1"
MAX_ERRORS = 50
_ATTEMPT_FILE = re.compile(r"^attempt_[0-9]{2,}\.json$")
_LOCK_LINE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s]+)((?:\s+--hash=sha256:[0-9a-f]{64})+)$")


# ------------------------------------------------------------------------------------------------------------------ start: lock, files, schema
def _normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def parse_lock(text: str) -> dict:
    """{distribution: (version, [sha256 digests])} of a pip hash-checking requirements text (one line per distribution; comments and blank lines are
    ignored). ValueError for any other line."""
    out = {}
    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = _LOCK_LINE.match(line)
        if match is None:
            raise ValueError(f"requirements.lock line {number} is not `name==version --hash=sha256:...`")
        name = _normalize(match.group(1))
        if name in out:
            raise ValueError(f"requirements.lock names {name} twice")
        out[name] = (match.group(2), re.findall(r"--hash=sha256:([0-9a-f]{64})", match.group(3)))
    return out


def _record_problems(dist, name: str) -> list:
    """The installed files of `dist` against the hashes of its RECORD."""
    problems = []
    text = dist.read_text("RECORD")
    if text is None:
        return [f"{name}: no RECORD file"]
    for row in csv.reader(io.StringIO(text)):
        if len(row) < 2 or not row[1]:
            continue  # an entry without a hash (the RECORD itself, bytecode)
        path, spec = row[0], row[1]
        algorithm, _, expected = spec.partition("=")
        try:
            digest = hashlib.new(algorithm, Path(str(dist.locate_file(path))).read_bytes()).digest()
        except (OSError, ValueError):
            problems.append(f"{name}: installed file {path} cannot be read")
            continue
        if base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii") != expected:
            problems.append(f"{name}: installed file {path} differs from its RECORD hash")
    return problems


def check_environment(lock_text: str, schema_bytes: bytes, dist_lookup=metadata.distribution) -> list:
    """The problems found at the start (an empty list: the lock, the installed distributions and the schema are the ones this script is frozen with):
    the lock names exactly the five locked distributions with a version and at least one hash, each installed version equals the locked one, each installed
    file equals its RECORD hash, and the SHA-256 of the schema file is the pinned one."""
    problems = []
    try:
        lock = parse_lock(lock_text)
    except ValueError as exc:
        return [str(exc)]
    if sorted(lock) != sorted(LOCKED):
        problems.append(f"requirements.lock names {sorted(lock)}, expected {sorted(LOCKED)}")
    for name in LOCKED:
        if name not in lock:
            continue
        version = lock[name][0]
        try:
            dist = dist_lookup(name)
        except metadata.PackageNotFoundError:
            problems.append(f"{name} is not installed")
            continue
        if dist.version != version:
            problems.append(f"{name}: installed {dist.version}, locked {version}")
            continue
        problems += _record_problems(dist, name)
    if hashlib.sha256(schema_bytes).hexdigest() != SCHEMA_SHA256:
        problems.append("the schema file is not the pinned OUTPUT_SCHEMA.json (SHA-256 differs)")
    return problems


# ------------------------------------------------------------------------------------------------------------------ JSON and validation
def _no_constant(name):
    raise ValueError(f"the JSON constant {name} is not allowed")


def _no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate key {key!r}")
        out[key] = value
    return out


def load_json(data: bytes):
    """(document, None) or (None, reason): strict JSON (no NaN or infinity constant, no duplicate key)."""
    try:
        return json.loads(data.decode("utf-8"), parse_constant=_no_constant, object_pairs_hook=_no_duplicates), None
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        return None, f"{type(exc).__name__}: {str(exc)[:120]}"


def _path_text(tokens) -> str:
    out = "$"
    for tok in tokens:
        if isinstance(tok, int):
            out += f"[{tok}]"
        elif re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", tok):
            out += f".{tok}"
        else:
            out += f"[{json.dumps(tok, ensure_ascii=False)}]"
    return out


def validate_document(schema: dict, definition: str, instance) -> dict:
    """{"valid": bool, "count": n, "errors": [{"path", "message"}, ...first MAX_ERRORS]}: `instance` against `definitions/<definition>` of the local schema, with
    a registry that holds nothing else and fetches nothing. A reference that cannot be resolved is one error, never a retrieval."""
    from jsonschema import Draft7Validator
    from referencing import Registry

    wrapper = {"$schema": schema.get("$schema"), "definitions": schema["definitions"], "$ref": f"#/definitions/{definition}"}
    try:
        validator = Draft7Validator(wrapper, registry=Registry())
        errors = sorted(((_path_text(list(e.absolute_path)), e.message[:160]) for e in validator.iter_errors(instance)))
    except Exception as exc:  # noqa: BLE001  an unresolvable reference or any validator failure: the document is not shown valid
        return {"valid": False, "count": 1, "errors": [{"path": "$", "message": f"validation failed: {type(exc).__name__}"}]}
    return {"valid": not errors, "count": len(errors), "errors": [{"path": p, "message": m} for p, m in errors[:MAX_ERRORS]]}


# ------------------------------------------------------------------------------------------------------------------ the comparison rule
def _jtype(v) -> str:
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "boolean"
    if isinstance(v, int):
        return "integer"
    if isinstance(v, float):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, list):
        return "array"
    if isinstance(v, dict):
        return "object"
    return type(v).__name__


def _short(v):
    if isinstance(v, (dict, list)):
        return f"<{_jtype(v)} of {len(v)}>"
    if isinstance(v, str) and len(v) > 120:
        return v[:117] + "..."
    return v


def _probability(text):
    """The Fraction of a finite binary64 probability string of the schema's form in [0, 1], or None."""
    if not isinstance(text, str) or PROBABILITY.match(text) is None:
        return None
    x = float(text)
    return Fraction(x) if 0.0 <= x <= 1.0 else None


def _p_agree(a, b) -> bool:
    pa, pb = _probability(a), _probability(b)
    return pa is not None and pb is not None and abs(pa - pb) <= P_TOLERANCE


def _walk(a, b, tokens: tuple, out: list) -> None:
    ta, tb = _jtype(a), _jtype(b)
    if ta != tb:
        out.append({"tokens": tokens, "kind": "type", "run": _short(a), "prr": _short(b)})
        return
    if isinstance(a, dict):
        for key in sorted(set(a) | set(b)):
            here = tokens + (key,)
            if key not in b:
                out.append({"tokens": here, "kind": "missing_in_prr", "run": _short(a[key]), "prr": None})
            elif key not in a:
                out.append({"tokens": here, "kind": "extra_in_prr", "run": None, "prr": _short(b[key])})
            else:
                _walk(a[key], b[key], here, out)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append({"tokens": tokens, "kind": "length", "run": len(a), "prr": len(b)})
        for k in range(min(len(a), len(b))):
            _walk(a[k], b[k], tokens + (k,), out)
    elif tokens == P_PATH:
        if not _p_agree(a, b):
            out.append({"tokens": tokens, "kind": "p_tolerance", "run": _short(a), "prr": _short(b)})
    elif a != b:
        out.append({"tokens": tokens, "kind": "value", "run": _short(a), "prr": _short(b)})


def compare_docs(run, prr) -> list:
    """The disagreements of two prr_result_file documents, field by field at every depth (see the module docstring), sorted by path text. Each is
    {"tokens", "kind", "run", "prr"}; this step knows nothing of the schema."""
    out: list = []
    _walk(run, prr, (), out)
    return sorted(out, key=lambda d: _path_text(d["tokens"]))


# ------------------------------------------------------------------------------------------------------------------ classes and blocks
def _deref(node: dict, schema: dict) -> dict:
    ref = node.get("$ref")
    if ref is None:
        return node
    if not ref.startswith("#/definitions/") or ref[len("#/definitions/"):] not in schema["definitions"]:
        raise ValueError(f"a non-local or unknown reference: {ref}")
    return schema["definitions"][ref[len("#/definitions/"):]]


def _concretes(node: dict, schema: dict) -> list:
    """The concrete schema dicts a node stands for: itself, the target of its `$ref`, and the branches of `oneOf`, `anyOf` and `allOf` (followed)."""
    out, stack = [], [node]
    while stack:
        n = stack.pop(0)
        if not isinstance(n, dict):
            continue
        out.append(n)
        if "$ref" in n:
            stack.append(_deref(n, schema))
        for key in ("oneOf", "anyOf", "allOf"):
            stack.extend(n.get(key, []))
    return out


def _descend(node: dict, token, schema: dict):
    for c in _concretes(node, schema):
        if isinstance(token, str):
            if token in c.get("properties", {}):
                return c["properties"][token]
            if isinstance(c.get("additionalProperties"), dict):
                return c["additionalProperties"]
        else:
            items = c.get("items")
            if isinstance(items, dict):
                return items
            if isinstance(items, list) and token < len(items):
                return items[token]
    return None


def schema_blocks(schema: dict, tokens, definition: str = "prr_result_file") -> list:
    """The `x-prr-blocks` of the nearest annotated schema node on the way to the JSON path `tokens` (the annotation is read from the raw node, also beside a
    `$ref`). A path the schema does not describe (an extra field) takes the blocks of its nearest described ancestor."""
    node = {"$ref": f"#/definitions/{definition}"}
    blocks: list = []
    for token in tokens:
        node = _descend(node, token, schema)
        if node is None:
            break
        if node.get("x-prr-blocks") is not None:
            blocks = list(node["x-prr-blocks"])
    return blocks


def classify(schema: dict, disagreements: list) -> list:
    """The disagreements with `path`, `blocks` and `class` ("H1" iff "V" is among the blocks, else "descriptive")."""
    out = []
    for d in disagreements:
        blocks = schema_blocks(schema, d["tokens"])
        out.append({"path": _path_text(d["tokens"]), "tokens": list(d["tokens"]), "kind": d["kind"], "run": d["run"], "prr": d["prr"],
                    "blocks": blocks, "class": "H1" if "V" in blocks else "descriptive"})
    return out


# ------------------------------------------------------------------------------------------------------------------ the resolution (section 6.1)
_MISSING = object()


def _get(doc, tokens):
    for tok in tokens:
        try:
            doc = doc[tok]
        except (KeyError, IndexError, TypeError):
            return _MISSING
    return doc


def _agrees(run, other, tokens) -> bool:
    theirs = _get(other, tokens)
    mine = _get(run, tokens)
    if theirs is _MISSING or mine is _MISSING:
        return mine is _MISSING and theirs is _MISSING
    found: list = []
    _walk(mine, theirs, tuple(tokens), found)
    return not found


def resolve(disagreements: list, run, *, given: bool, doc) -> list:
    """Section 6.1, the ONE place of the rule. `given`: a resolution agent was started; `doc`: its complete result (a document) or None if it gave none. Per
    disagreement of the PRR: not given: `pending` (neither resolved nor confirmed); given without a complete result: `confirmed`; given with one that agrees with the
    run on the field: `first_agent_erred`; otherwise (it agrees with the PRR, with neither, or the field is missing): `confirmed`. Only `confirmed` withdraws.
    Adds `resolution` and `resolution_agrees_with_run` (None unless the resolution agent gave a complete result)."""
    out = []
    for d in disagreements:
        item = dict(d)
        item["resolution_agrees_with_run"] = None
        if not given:
            item["resolution"] = "pending"
        elif doc is None:
            item["resolution"] = "confirmed"
        else:
            item["resolution_agrees_with_run"] = _agrees(run, doc, d["tokens"])
            item["resolution"] = "first_agent_erred" if item["resolution_agrees_with_run"] else "confirmed"
        out.append(item)
    return out


# ------------------------------------------------------------------------------------------------------------------ input failures
def _base_name(file) -> str:
    return str(file).replace("\\", "/").rsplit("/", 1)[-1]


def _input_key(file) -> str | None:
    if file is None:
        return None
    name = _base_name(file)
    return "attempt_NN.json" if _ATTEMPT_FILE.match(name) else name


def _blocks_of_file(mapping: dict, file) -> list:
    return list(mapping.get(_input_key(file), []))


def _checker_report(doc):
    """The check-inputs report if it has the form this script reads, else None."""
    if not isinstance(doc, dict) or doc.get("format") != CHECKER_FORMAT or not isinstance(doc.get("checks"), list) or not isinstance(doc.get("fields"), list):
        return None
    if not (doc.get("manifest_sha256") is None or isinstance(doc.get("manifest_sha256"), str)) or "manifest_sha256" not in doc:
        return None
    for c in doc["checks"]:
        if not isinstance(c, dict) or not {"check", "file", "attempt", "passed", "reason"} <= set(c) or not isinstance(c["passed"], bool):
            return None
    for e in doc["fields"]:
        if not isinstance(e, dict) or not {"file", "passed", "problems"} <= set(e) or not isinstance(e["passed"], bool):
            return None
        if not isinstance(e["problems"], list) or not all(isinstance(x, str) for x in e["problems"]):
            return None
    return doc


def _report_record(data, report) -> dict:
    return {"given": data is not None, "valid": report is not None, "sha256": None if data is None else hashlib.sha256(data).hexdigest(),
            "manifest_sha256": None if report is None else report["manifest_sha256"]}


def _repeat_reason(first, repeat, repeat_given: bool):
    """Why the repeat report is no repetition of the first (None if it is one): none given, not valid, or not about the same inputs (the same non-null `manifest_sha256`)."""
    if repeat is None:
        return "no repeat report was given" if not repeat_given else "the repeat report is missing, unreadable or not of the form of the report"
    if first["manifest_sha256"] is None or repeat["manifest_sha256"] is None:
        return "a report has no manifest_sha256 (no MANIFEST.json): the two reports cannot be tied to the same inputs"
    if first["manifest_sha256"] != repeat["manifest_sha256"]:
        return "the repeat report is about other inputs (another manifest_sha256)"
    return None


def field_failures(mapping: dict, first, repeat, repeat_given: bool) -> tuple:
    """(the field failures, the reason the repetition could not be made or None). A failure is listed for every file that has `passed: false` in the `fields` of
    either report; matched by file name, and judged per (file, problem text). No repeat report given, or one that is not valid or not about the same inputs (the same
    non-null `manifest_sha256`): the failures of the first report are `pending` (the repetition was not made) and the repeat report is not used. A valid repeat on the
    same inputs: a problem that both reports list for the file is confirmed (`confirmed_problems`), one that only one lists is unconfirmed (`unconfirmed_problems`); a
    file with at least one confirmed problem is `confirmed` (an input failure of the file), else `unconfirmed` (both lists kept). Only `confirmed` withdraws
    (`withdrawn`); a file with no entry in the map has no blocks."""
    if first is None:
        return [], None
    reason = _repeat_reason(first, repeat, repeat_given)

    def failing(report):
        return {} if report is None else {e["file"]: e["problems"] for e in report["fields"] if not e["passed"]}

    one, two = failing(first), failing(repeat if reason is None else None)
    out = []
    for file in sorted(set(one) | set(two)):
        both = set(one.get(file, [])) & set(two.get(file, []))
        either = set(one.get(file, [])) ^ set(two.get(file, []))
        if reason is not None:
            state, found_in = "pending", ["first"]
        else:
            state = "confirmed" if both else "unconfirmed"
            found_in = (["first"] if file in one else []) + (["repeat"] if file in two else [])
        out.append({"file": file, "state": state, "found_in": found_in, "problems_first": one.get(file), "problems_repeat": two.get(file),
                    "confirmed_problems": sorted(both) if reason is None else [], "unconfirmed_problems": sorted(either) if reason is None else [],
                    "blocks": _blocks_of_file(mapping, file), "withdrawn": state == "confirmed", "reason": reason if state == "pending" else None})
    return out, reason


def bootstrap_presence(checker, prr_doc, resolution_state: str, resolution_doc, blocks: list, reported_by_agent: bool = False) -> dict:
    """Question 3: the presence of `BOOTSTRAP.json` in the checked folder against the selection the PRR recomputed itself. The run's document is not an input.
    `checker`: the first check-inputs report (or None); `prr_doc`: the complete PRR's document (or None); `resolution_state`: "no_disagreement", "pending"
    (a disagreement without a resolution agent), "no_result" or "complete"; `resolution_doc`: the complete resolution agent's document (or None); `blocks`: the
    blocks of BOOTSTRAP.json in the map. present: the report's `fields` has an entry for BOOTSTRAP.json; needed: the PRR's `selected` has `n_required` worlds.
    Status, in this order: `undetermined` (no valid report, no complete PRR, a null or foreign `manifest_sha256`, or a complete resolution agent whose own
    selection gives the other answer on `needed`), `agrees` (present == needed), `pending` (they differ while the PRR has a pending disagreement), `failure`.
    Only `failure` is an input failure of BOOTSTRAP.json."""
    out = {"present": None, "needed": None, "status": "undetermined", "reason": None, "blocks": [], "withdrawn": False, "reported_by_agent": reported_by_agent}
    if checker is None:
        out["reason"] = "no valid check-inputs report"
        return out
    present = any(e["file"] == "BOOTSTRAP.json" for e in checker["fields"])
    out["present"] = present
    if prr_doc is None:
        out["reason"] = "no complete PRR"
        return out

    def needed_of(doc):
        return len(doc["selection"]["selected"]) == doc["selection"]["n_required"]

    out["needed"] = needed = needed_of(prr_doc)
    tied = {prr_doc["inputs_manifest_sha256"]} | ({resolution_doc["inputs_manifest_sha256"]} if resolution_doc is not None else set())
    if checker["manifest_sha256"] is None:
        out["reason"] = "the report has no manifest_sha256 (no MANIFEST.json): it cannot be tied to the inputs of the agents"
        return out
    if checker["manifest_sha256"] not in tied:
        out["reason"] = "the report is about other inputs than the agents' (another manifest_sha256)"
        return out
    if resolution_doc is not None and needed_of(resolution_doc) != needed:
        out["reason"] = "the resolution agent's own selection gives the other answer on the need for BOOTSTRAP.json"
        return out
    if present == needed:
        out["status"] = "agrees"
    elif resolution_state == "pending":
        out["status"], out["reason"] = "pending", "the PRR has a disagreement that is still pending"
    else:
        out["status"], out["blocks"], out["withdrawn"] = "failure", list(blocks), True
        out["reason"] = "BOOTSTRAP.json is missing though n_required worlds were selected" if needed else "BOOTSTRAP.json is present though fewer than n_required worlds were selected"
    return out


def _same_violation(agent: dict, tool: dict) -> bool:
    """Whether an agent's failed check and a failed check of a check-inputs report are about the same violation: the same check, the same attempt and the same file by
    base name, exactly (`attempt_03.json` and `attempt_04.json` are two files; an entry without a file names none). For `attempt_files` only, the report's
    `attempt_NN.json` names the whole set of attempt files. The reason is free text and is not compared."""
    if (agent["check"], agent["attempt"]) != (tool["check"], tool["attempt"]) or agent["file"] is None or tool["file"] is None:
        return False
    mine, theirs = _base_name(agent["file"]), _base_name(tool["file"])
    if agent["check"] == "attempt_files" and theirs == "attempt_NN.json":
        mine = _input_key(mine)
    return mine == theirs


def _agent_checks(mapping: dict, complete: list, checker, presence: dict, repeat=None, repeat_given: bool = False) -> tuple:
    """(confirmed, unconfirmed, tool_only): the §3.6 checks that failed in a complete agent's valid INPUT_CHECKS.json (`complete`: [(role, document)]) and failed again in
    the first report (`_same_violation`) are confirmed (`confirmed_by` "input_check_report"; `files` and `blocks` are those of the files that the first report names for the
    matched entries); a failed `bootstrap` check that names BOOTSTRAP.json is also confirmed when the presence check shows a failure
    (`confirmed_by` "bootstrap_presence"); the others are unconfirmed. `tool_only`: failed checks of the first report that no complete agent reported as failed (no
    failed entry of one matches by `_same_violation`; an agent's "passed" does not undo them), and the failed checks only the repeat report has, under the same match. They
    follow the rule of the field check: no valid repeat on the same inputs -> `pending`; the repeat fails the same check with the same file, attempt and reason ->
    `confirmed` (the blocks of the file in the map are withdrawn); otherwise `unconfirmed` (nothing withdrawn, both findings kept). They also apply when no attempt is complete."""
    repeated = [] if checker is None else [c for c in checker["checks"] if not c["passed"]]
    confirmed, unconfirmed, seen, reported = [], [], set(), []
    for role, doc in complete:
        for c in doc["checks"]:
            if c["passed"]:
                continue
            reported.append(c)
            key = (role, c["check"], c["attempt"], c["file"])
            if key in seen:
                continue
            seen.add(key)
            item = {"role": role, "check": c["check"], "file": c["file"], "attempt": c["attempt"], "reason": c["reason"]}
            matched = [r for r in repeated if _same_violation(c, r)]
            if matched:
                files = sorted({_input_key(r["file"]) for r in matched})
                confirmed.append({**item, "confirmed_by": "input_check_report", "files": files, "blocks": sorted({b for f in files for b in mapping.get(f, [])})})
            elif c["check"] == "bootstrap" and _input_key(c["file"]) == "BOOTSTRAP.json" and presence["status"] == "failure":
                confirmed.append({**item, "confirmed_by": "bootstrap_presence", "files": ["BOOTSTRAP.json"], "blocks": list(presence["blocks"])})
            else:
                unconfirmed.append(item)
    tool_only = []

    def failed(report):
        return {} if report is None else {(c["check"], c["file"], c["attempt"], c["reason"]): c for c in report["checks"]
                                          if not c["passed"] and not any(_same_violation(a, c) for a in reported)}

    if checker is not None:
        reason = _repeat_reason(checker, repeat, repeat_given)
        one, two = failed(checker), failed(repeat if reason is None else None)
        for key in sorted(set(one) | set(two), key=lambda k: (k[0], str(k[1]), str(k[2]), str(k[3]))):
            check, file, attempt, why = key
            if reason is not None:
                state, found_in = "pending", ["first"]
            elif key in one and key in two:
                state, found_in = "confirmed", ["first", "repeat"]
            else:
                state, found_in = "unconfirmed", ["first"] if key in one else ["repeat"]
            tool_only.append({"check": check, "file": file, "attempt": attempt, "reason": why, "state": state, "found_in": found_in, "blocks": _blocks_of_file(mapping, file),
                              "withdrawn": state == "confirmed", "pending_reason": reason if state == "pending" else None})
    return confirmed, unconfirmed, tool_only


# ------------------------------------------------------------------------------------------------------------------ the whole comparison
class RoleError(ValueError):
    """The roles of the agent outputs are not those of section 6.1 (see `run_comparison`): a refusal, never a report."""


def _agent_output(schema: dict, definition: str, data):
    """(record, parsed document or None, document if it validates or None) of one output file (`data`: bytes or None)."""
    if data is None:
        return {"present": False, "sha256": None, "valid": False, "json_error": None, "schema_errors": {"count": 0, "errors": []}}, None, None
    doc, error = load_json(data)
    record = {"present": True, "sha256": hashlib.sha256(data).hexdigest(), "valid": False, "json_error": error, "schema_errors": {"count": 0, "errors": []}}
    if error is not None:
        return record, None, None
    result = validate_document(schema, definition, doc)
    record["valid"], record["schema_errors"] = result["valid"], {"count": result["count"], "errors": result["errors"]}
    return record, doc, (doc if result["valid"] else None)


def _agent(schema: dict, pair, index=None) -> dict:
    """The record of one agent's two outputs and its two documents (not in the report; None where a file is missing or does not validate). `complete` iff
    PRR_RESULT.json validates: INPUT_CHECKS.json is an audit record that never decides it."""
    prr_bytes, checks_bytes = pair
    prr_rec, _, prr_doc = _agent_output(schema, "prr_result_file", prr_bytes)
    chk_rec, _, chk_doc = _agent_output(schema, "input_checks_file", checks_bytes)
    rec = {"prr_result": prr_rec, "input_checks": chk_rec, "complete": prr_doc is not None}
    if index is not None:
        rec = {"index": index, **rec}
    return rec, (prr_doc, chk_doc)


def _checks_record(agent) -> str | None:
    """What the INPUT_CHECKS.json of a complete agent is: "valid", "missing" or "invalid"; None if there is no complete agent in the role."""
    if agent is None or not agent["complete"]:
        return None
    record = agent["input_checks"]
    return "valid" if record["valid"] else ("invalid" if record["present"] else "missing")


def run_comparison(schema: dict, run_bytes, prr_attempts: list, resolution=None, checker_bytes=None, repeat_bytes=None) -> dict:
    """The comparison report (a dict). `prr_attempts`: the PRR agents' `(PRR_RESULT bytes or None, INPUT_CHECKS bytes or None)` pairs in the order they were started
    (one to three); `resolution`: the resolution agent's pair, or None if no resolution agent was started (`(None, None)`: it was started and gave nothing);
    `checker_bytes`, `repeat_bytes`: the first and the repeat check-inputs report. RoleError if there is no attempt or more than `MAX_PRR_ATTEMPTS`, an attempt is listed
    after a complete one, a resolution agent is given without a complete PRR or without a disagreement."""
    n = len(prr_attempts)
    if not 1 <= n <= MAX_PRR_ATTEMPTS:
        raise RoleError("one to three PRR attempts are needed")
    run_record, run_doc, _ = _agent_output(schema, "prr_result_file", run_bytes)
    attempts, docs = [], []
    for k, pair in enumerate(prr_attempts):
        if any(a["complete"] for a in attempts):
            raise RoleError("an attempt is listed after a complete one: once a PRR is complete no further attempt is accepted")
        rec, d = _agent(schema, pair, k)
        attempts.append(rec)
        docs.append(d)
    first = next((k for k, a in enumerate(attempts) if a["complete"]), None)
    prr_doc, prr_checks = docs[first] if first is not None else (None, None)
    given = resolution is not None
    if given and first is None:
        raise RoleError("a resolution agent is given but no PRR attempt is complete")
    res_rec = res_doc = res_checks = None
    if given:
        res_rec, (res_doc, res_checks) = _agent(schema, resolution)
        res_rec = {"given": True, **res_rec}
        if not res_rec["complete"]:
            res_doc = res_checks = None
    run = run_doc if run_doc is not None else {}  # a RESULTS.json that is missing or unreadable: every field of the PRR is then a disagreement
    found = compare_docs(run, prr_doc) if first is not None else []
    if given and not found:
        raise RoleError("a resolution agent is given but the PRR has no disagreement")
    mapping = schema["definitions"]["input_checks_file"]["x-prr-input-blocks"]
    resolved = resolve(classify(schema, found), run, given=given, doc=res_doc)
    confirmed = [d for d in resolved if d["resolution"] == "confirmed"]
    pending_items = [d for d in resolved if d["resolution"] == "pending"]
    blocks = sorted({b for d in confirmed for b in d["blocks"]})
    verdict = "V" in blocks
    assert verdict == any(d["class"] == "H1" for d in confirmed), "a descriptive field must never withdraw the verdict"
    for d in resolved:
        del d["tokens"]
    # the input check
    checker = _checker_report(load_json(checker_bytes)[0]) if checker_bytes is not None else None
    repeat = _checker_report(load_json(repeat_bytes)[0]) if repeat_bytes is not None else None
    fields, repeat_reason = field_failures(mapping, checker, repeat, repeat_bytes is not None)
    state = "no_disagreement" if not found else ("pending" if not given else ("complete" if res_doc is not None else "no_result"))
    reported_boot = prr_checks is not None and any(c["check"] == "bootstrap" and not c["passed"] for c in prr_checks["checks"])
    presence = bootstrap_presence(checker, prr_doc, state, res_doc, list(mapping.get("BOOTSTRAP.json", [])), reported_boot)
    agents = ([("prr", prr_checks)] if prr_checks is not None else []) + ([("resolution", res_checks)] if res_checks is not None else [])
    confirmed_checks, unconfirmed_checks, tool_only = _agent_checks(mapping, agents, checker, presence, repeat, repeat_bytes is not None)
    confirmed_fields = [f for f in fields if f["withdrawn"]]
    confirmed_tool = [t for t in tool_only if t["withdrawn"]]
    input_blocks = sorted({b for c in confirmed_checks for b in c["blocks"]} | {b for f in confirmed_fields for b in f["blocks"]}
                          | {b for t in confirmed_tool for b in t["blocks"]} | set(presence["blocks"]))
    n_input_confirmed = len(confirmed_checks) + len(confirmed_fields) + len(confirmed_tool) + (1 if presence["withdrawn"] else 0)
    # completeness (section 4)
    tied = None if prr_doc is None else {prr_doc["inputs_manifest_sha256"]} | ({res_doc["inputs_manifest_sha256"]} if res_doc is not None else set())
    on_agents_inputs = checker is not None and (tied is None or (checker["manifest_sha256"] is not None and checker["manifest_sha256"] in tied))
    reasons = []
    if first is None:
        reasons.append("no PRR attempt is complete (a PRR_RESULT.json that validates against the schema)")
    if checker is None:
        reasons.append("the input check could not be completed: no valid check-inputs report was given (the tool could not be run, stopped with an error or left no valid report)")
    elif not on_agents_inputs:
        reasons.append("the input check could not be completed: the report is not about the inputs the PRR worked on (it has no manifest_sha256, or another one than the PRR's or the resolution's)")
    completeness = {"complete": first is not None and on_agents_inputs, "prr_complete": first is not None, "input_check_complete": on_agents_inputs,
                    "attempts_used": n, "restart_permitted": first is None and n < MAX_PRR_ATTEMPTS, "reasons": reasons}
    pending = []
    if pending_items:
        pending.append("resolution_agent")
    if any(f["state"] == "pending" for f in fields) or any(t["state"] == "pending" for t in tool_only):
        pending.append("input_check_repeat")
    status = "incomplete" if not completeness["complete"] else ("pending" if pending else "complete")
    withdrawn = sorted(set(blocks) | set(input_blocks))
    records = {"prr": _checks_record(None if first is None else attempts[first]), "resolution": _checks_record(res_rec)}
    return {
        "format": REPORT_FORMAT, "schema_sha256": SCHEMA_SHA256, "run_results": run_record, "prr_attempts": attempts, "prr_attempt": first,
        "resolution_agent": res_rec, "checker_reports": {"first": _report_record(checker_bytes, checker), "repeat": _report_record(repeat_bytes, repeat)},
        "status": status, "completeness": completeness, "pending": pending,
        "computation": {"disagreements": resolved, "withdrawn_blocks": blocks, "pending_blocks": sorted({b for d in pending_items for b in d["blocks"]}),
                        "verdict_withdrawn": verdict, "first_confirmed_path": confirmed[0]["path"] if confirmed else None},
        "input_failures": {"checker_report_valid": checker is not None, "confirmed": confirmed_checks, "unconfirmed": unconfirmed_checks, "field_failures": fields,
                           "field_repeat_reason": repeat_reason if any(f["state"] == "pending" for f in fields) or any(t["state"] == "pending" for t in tool_only) else None, "bootstrap_presence": presence,
                           "tool_only": tool_only, "n_confirmed": n_input_confirmed, "withdrawn_blocks": input_blocks, "agent_check_records": records},
        "withdrawn_blocks": withdrawn, "verdict_withdrawn": "V" in withdrawn, "n_confirmed": len(confirmed) + n_input_confirmed,
    }


def report_bytes(report: dict) -> bytes:
    return (json.dumps(report, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def _read(path: Path):
    """The bytes of a file, None if it does not exist; any other failure to read (it exists but cannot be read) raises OSError."""
    try:
        return Path(path).read_bytes()
    except FileNotFoundError:
        return None


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="compare.py", description="Compare the run's RESULTS.json with the PRR agents' results (PREREG v0.6 section 6.1).")
    ap.add_argument("--run", required=True, type=Path, help="the run's RESULTS.json")
    ap.add_argument("--prr-attempt", action="append", default=[], type=Path, help="a PRR attempt's output folder, in the order started; one to three")
    ap.add_argument("--resolution-agent", action="append", default=[], type=Path, help="the resolution agent's output folder; at most one")
    ap.add_argument("--input-check-report", type=Path, default=None, help="the output of check_inputs.py")
    ap.add_argument("--input-check-repeat", type=Path, default=None, help="the Independent session's second report of the same form on the same inputs")
    ap.add_argument("--out", required=True, type=Path, help="the comparison report to write (never overwritten)")
    ap.add_argument("--lock", type=Path, default=HERE / "requirements.lock")
    ap.add_argument("--schema", type=Path, default=HERE / "OUTPUT_SCHEMA.json")
    return ap


def _usage_problem(args) -> str | None:
    if not 1 <= len(args.prr_attempt) <= MAX_PRR_ATTEMPTS:
        return "one to three --prr-attempt folders are needed"
    if len(args.resolution_agent) > 1:
        return "at most one --resolution-agent"
    folders = [*args.prr_attempt, *args.resolution_agent]
    for folder in folders:
        if not folder.is_dir():
            return f"not an existing folder: {folder}"
    keys = [os.path.normcase(str(Path(f).resolve())) for f in folders]
    if len(set(keys)) != len(keys):
        return "the same folder is given twice: one output folder never serves in two roles"
    if args.input_check_repeat is not None and args.input_check_report is None:
        return "--input-check-repeat needs --input-check-report"
    if args.input_check_repeat is not None and os.path.normcase(str(args.input_check_report.resolve())) == os.path.normcase(str(args.input_check_repeat.resolve())):
        return "--input-check-report and --input-check-repeat name the same file"
    if args.out.exists():
        return "--out exists: a report is never overwritten"
    return None


def main(argv=None, *, dist_lookup=metadata.distribution) -> int:
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:
        return EXIT_USAGE if exc.code else EXIT_OK
    problem = _usage_problem(args)
    if problem is not None:
        print(f"usage: {problem}", file=sys.stderr)
        return EXIT_USAGE
    try:
        lock_bytes, schema_bytes = _read(args.lock), _read(args.schema)
    except OSError as exc:
        print(f"refused: a file cannot be read ({type(exc).__name__})", file=sys.stderr)
        return EXIT_REFUSED
    if lock_bytes is None or schema_bytes is None:
        print("refused: requirements.lock or the schema cannot be read", file=sys.stderr)
        return EXIT_REFUSED
    problems = check_environment(lock_bytes.decode("utf-8", "replace"), schema_bytes, dist_lookup)
    if problems:
        for p in problems[:20]:
            print(f"refused: {p}", file=sys.stderr)
        return EXIT_REFUSED
    schema = json.loads(schema_bytes.decode("utf-8"))
    try:
        pairs = [(_read(d / "PRR_RESULT.json"), _read(d / "INPUT_CHECKS.json")) for d in args.prr_attempt]
        resolution = None
        if args.resolution_agent:
            d = args.resolution_agent[0]
            resolution = (_read(d / "PRR_RESULT.json"), _read(d / "INPUT_CHECKS.json"))
        checker = None if args.input_check_report is None else _read(args.input_check_report)
        repeat = None if args.input_check_repeat is None else _read(args.input_check_repeat)
        run_bytes = _read(args.run)
    except OSError as exc:
        print(f"refused: a file exists but cannot be read ({type(exc).__name__}); it is not read as an agent that gave no result", file=sys.stderr)
        return EXIT_REFUSED
    try:
        report = run_comparison(schema, run_bytes, pairs, resolution, checker, repeat)
    except RoleError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return EXIT_REFUSED
    with open(args.out, "xb") as fh:
        fh.write(report_bytes(report))
    withdrawn = report["withdrawn_blocks"]
    if report["status"] == "incomplete":
        code = EXIT_INCOMPLETE
    elif report["status"] == "pending":
        code = EXIT_PENDING
    else:
        code = EXIT_WITHDRAWN if report["n_confirmed"] else EXIT_OK
    print(f"{args.out}")
    print(f"status {report['status']}; withdrawn blocks: {', '.join(withdrawn) if withdrawn else 'none'}")
    return code


if __name__ == "__main__":
    sys.exit(main())
