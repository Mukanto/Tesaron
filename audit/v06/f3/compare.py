#!/usr/bin/env python
"""The frozen comparison of the post-run recomputation (PREREG_v0.6 section 6.1, "The post-run recomputation", section 4, "Post-run recomputation notices", and
section 9, "Part 3c-2, B" with its correction round and "Part 3c-2, the repair round after the independent review K4"; B-K4 and B-K6).

    py -B audit/v06/f3/compare.py --run RESULTS.json --run-sha256 HEX --prr-attempt DIR [--prr-attempt DIR] [--prr-attempt DIR] [--resolution-agent DIR]
                                  [--input-check-report REPORT.json] [--input-check-repeat REPORT.json] --out REPORT.json

`--run` is the run's `RESULTS.json` and `--run-sha256` its entry in the run manifest (64 lower-case hexadecimal digits). Each folder holds one agent's output
(`PRR_RESULT.json`, `INPUT_CHECKS.json`). `--input-check-report` is the output of `audit/v06/f3/check_inputs.py` on the run's `F3_INPUTS/`, made by the
Independent session; `--input-check-repeat` is a second report of the same form, made by the Independent session on the same inputs. `--lock` and `--schema`
default to `requirements.lock` and `OUTPUT_SCHEMA.json` beside this file. The report is one deterministic JSON file (sorted keys, two-space indent, one final
line feed), every non-ASCII character as its JSON escape, so that a character that UTF-8 cannot carry in an agent's text does not stop it; its bytes are made
before the output file is opened. A rerun on the same files gives the same bytes. It records the SHA-256 of the lock file (`lock_sha256`) and of the schema
(`schema_sha256`). Nothing is printed but the path of the report and one status line. Values are shown in full up to 2,000 characters; a longer one (the compact
JSON text of an object or a list) is cut, ends with "..." and names its length. This script imports the standard library and the locked `jsonschema` (with its
`referencing`) and nothing of the repository.

Start. The installed versions of the five locked distributions are checked against `requirements.lock`, the installed files of each against the hashes of its
dist-info `RECORD`, and the SHA-256 of the schema file against the pinned value `SCHEMA_SHA256`. Any difference refuses (exit status 3) before anything is read.

The run's file. It is compared only if it exists, its SHA-256 is the one given, it is JSON and it validates (schema, then forms). Otherwise `RunRefused`: one
line, exit status 3, no report.

Validation and comparison are two steps. Validation, for the run's file and every agent's output: `Draft7Validator` on the local schema with a `referencing`
registry that holds only the schema and has no retrieval (a non-local `$ref` fails and never fetches). After the schema, the forms of section 6.1 for a
`prr_result_file` (`form_errors`, one function for the run's file and the agents'): every value that the schema declares a fraction is "p/q" in lowest terms
(zero "0/1"), every value it declares a binary64 value is the `repr` of its double ("inf" and "-inf" only where the schema allows them), and no JSON number is a
float at any depth. An error of form has the shape of a schema error and makes the document not valid. A p outside [0, 1] is no error of form. An agent is
complete iff its `PRR_RESULT.json` is present, is JSON and validates; otherwise it is INCOMPLETE (Q-A2): never a disagreement. The same definition holds for
both roles, with the one exception of the next paragraph. `INPUT_CHECKS.json` is a separate audit record (see "Input failures").

Forms of the second agent. In the `PRR_RESULT.json` of the resolution agent alone, a document that is not valid as it is given has its forms put right: a string
where the schema declares a fraction or a binary64 value, that reads as a number (`Fraction` for a fraction, `float` for a binary64 value) and is not in the
right form, is written in the right form (a fraction in lowest terms, so also a zero such as "0/5" or "0"; a binary64 value as the `repr` of its double), and a
whole JSON number that was read as a float, such as 30.0, as an integer (only below 2^53 in size, where the number read is exact). The document is then
validated again in the same way, and if it is valid it counts as the agent's result. Nothing else is changed: a JSON number where a string is declared, a
missing or an extra field and every other error of the schema remain, and the document then gives no result. A number is never changed (for a binary64 value the
number is its double); a text that reads as another number than the one meant is simply another value. A text for a fraction with a decimal exponent above 10000
in size is not read. The record keeps the SHA-256 of the file as it was given and gets `forms_put_right` (`path`, `given`, `written`; the first 50 by path) and
`forms_put_right_count` (all of them). No document stops this step, whatever it holds. An error of form of a PRR attempt leaves it incomplete, and one of the
run's file refuses it.

The two roles (section 6.1). The PRR attempts (`--prr-attempt`, one to three, in the order they were started) are the PRR agent and the new agents tried only
because an earlier one could not complete; the first complete attempt is the PRR, the independent computation the comparison rests on. An attempt listed after a
complete one is refused, complete or not. The resolution agent (`--resolution-agent`, at most one, fixed in advance) is the single second fresh agent of section
6.1. It is accepted only when a complete PRR has a disagreement, it is not a retry of the PRR and it is never started again; if it gives no result the
disagreement is confirmed. One output folder never serves in two roles. A third complete agent can never become the resolution agent afterwards. A `RoleError`
(no or more than three attempts, an attempt after a complete one, a resolution agent without a complete PRR or without a disagreement) refuses: exit status 3,
no report.

Comparison (P1): every field exactly, at every depth: the same keys, the same list lengths, the same JSON types (a boolean is not an integer), the same strings
and integers. The one exception is `h1.p`: both values must be finite binary64 strings in [0, 1] in the form of the schema's `probability` (never NaN, never an
infinity), and |p_run - p_PRR| <= 10^-12 as an absolute difference, evaluated exactly on the two doubles against the exact number 10^-12 (never relative). A
missing, an extra or a wrong-typed field is a disagreement.

Classes and blocks. Each path takes the `x-prr-blocks` of the nearest annotated schema node; in a run whose outcome is "not_enough_eligible_worlds" a node's
`x-prr-blocks-outcome-2` replaces it. The outcome is the one of the run's file. The field is of class H1 iff "V" is in that list, descriptive otherwise.

Resolution (`resolve`, the one place of the rule). For every disagreement of the PRR: with no resolution agent it is `pending` (neither resolved nor confirmed;
nothing is withdrawn for it, and the blocks it would withdraw are listed as `pending_blocks`); with a resolution agent that is not complete it is `confirmed`;
with a complete one that agrees with the run on the disagreement it is `first_agent_erred` (nothing withdrawn); otherwise `confirmed`. Only `confirmed`
withdraws. Every disagreement stays in the report whatever the resolution. Each disagreement is judged in its own respect only (`_agrees`). For a list of
another length only the length: the resolution agent has a list there, of the run's length, whatever its elements are. For another type the type: it has the
run's JSON type there, and, if the run has a single value there (no object and no list), also that value. For a field that only one side has, its presence, the
same as in the run; a field that the run has is agreed only with the run's JSON type, and, if it is a single value, also with that value. For another value the
run's type and value (`h1.p` within its tolerance). A path that the run has and the resolution agent's document does not (below a shorter list, for example) is
not agreed. So a disagreement withdraws a block only if the resolution agent, too, differs from the run at that path, or gives no value there. A descriptive
field never withdraws the verdict (asserted). `first_confirmed_paths` names, for every block that a confirmed disagreement withdraws, the first confirmed field
that has the block in its list: H1 fields before descriptive ones, then the root properties in the order of the schema's `required` list, then list positions as
numbers and names by code point.

Objections (only with a complete resolution agent). The run is compared with its document in the same way. Every difference at a path that is not a CONFIRMED
disagreement of the PRR (the same path) is listed in `objections`; a disagreement above or below it does not matter. So a path where the PRR differs too, but
where the resolution is `first_agent_erred`, is listed if the resolution agent differs there in another respect, and so is every difference of the resolution
agent inside a list or an object whose length or type only was disputed. Each entry has the path, the class, the blocks, the kind
("missing_in_resolution_agent" and "extra_in_resolution_agent" for a field that only one side has) and the three values (of the run, the PRR and the resolution
agent; for the kind "length" the three lengths); a value is null where that side does not have the field, and the PRR's length is null where the PRR has no list
there. `objection_blocks` lists the blocks concerned. An objection withdraws nothing and starts no agent; it makes the status `pending` ("objection"). Every
difference between the run and a complete resolution agent is therefore in the report, as a confirmed disagreement at its path or as an objection.

Which reports count (`report_problem`, the one place of the rule). A report counts only if its `manifest_sha256` is the `inputs_manifest_sha256` of the run's
file and it is complete for the `attempts` of the run's file: `fields` has exactly one entry for `MANIFEST.json`, for `RUN.json` and for every attempt file
(others may follow); the report states in `bootstrap_present` whether the folder holds `BOOTSTRAP.json`, and `fields` has exactly one entry for that file if
true and none if false; `checks` has `manifest`, `attempt_files` and `bootstrap` and, for every attempt that the run's file lists as eligible or ineligible,
`split_permutation`, `reports`, `truth`, `rules` and `sources`; every required (check, attempt) pair has at least one entry, and a pair with a passed entry has
exactly one. What an agent lists as its attempts does not change this measure, with no complete PRR or one about other inputs either. A first report that does
not count gives no failure of any kind, neither it nor the repeat; the presence of `BOOTSTRAP.json` is `undetermined`, the input check is not complete, and the
reason stands in `completeness.reasons` and `checker_reports`. A repeat that does not count is no valid repeat. An agent's `INPUT_CHECKS.json` counts only if it
is valid, its `manifest_sha256` is both that of the agent's own result and that of the run's file ("foreign" otherwise) and it is complete in the same sense,
for the `attempts` of the run's file ("incomplete" otherwise). A record that is missing, invalid, foreign or incomplete is noted
(`input_failures.agent_check_records`), never makes the agent incomplete, never opens another attempt, never removes a disagreement and is no input failure by
itself; that agent has then reported no input failure.

Input failures (a section apart from the computation). (1) The section 3.6 checks that a complete agent (PRR or resolution agent) reported as failed in a record
that counts and that failed again in the first report are confirmed (`confirmed_by` "input_check_report"); the others are unconfirmed. "Again" is the same
violation in the same file: the same check, the same attempt and the same file by base name, exactly (for `attempt_files` the report's `attempt_NN.json` names
the whole set of attempt files; an agent's entry without a file matches nothing; the reason is free text and is not compared). The blocks come from the file
that the first report names. Failed checks of the first report that no complete agent reported as failed (by the same match; an agent's "passed" does not undo
them) are `tool_only` and follow the rule of (2): with no valid repeat `pending`; the repeat report fails the same check with the same file, attempt and reason
`confirmed` (the blocks of the file in the map are withdrawn); otherwise `unconfirmed` (nothing withdrawn, both findings kept; one that only the repeat has is
unconfirmed too). They also apply when no attempt is complete.
(2) The allowed-and-forbidden-fields check: for every file with `passed: false` in the `fields` of either report (matched by file name): with no valid repeat
the failure is `pending`; with a valid repeat the problems are judged per (file, problem text): a problem that both reports list for the file is confirmed, one
that only one lists is unconfirmed, and a file with at least one confirmed problem is `confirmed` (the blocks of `x-prr-input-blocks` are withdrawn; a file
outside the format has no entry in the map and withdraws nothing, but counts as a confirmed input failure); a file whose problems differ completely between the
two reports is `unconfirmed`, with both lists kept.
(3) The presence of `BOOTSTRAP.json` (`bootstrap_presence`, which is not given the run's document): present iff the first report says so (`bootstrap_present`);
needed iff the PRR's own `selection` selected `n_required` worlds. Status in this order: `undetermined` (no report that counts, no complete PRR, a PRR about
other inputs that no complete resolution agent ties to the report, a resolution agent whose own selection gives the other answer), `agrees`, `pending` (they
differ while the PRR has a pending disagreement), `failure` (they differ, in either direction): only a failure is an input failure of `BOOTSTRAP.json` (blocks
B5 and B7) and it confirms an agent's failed `bootstrap` check that names `BOOTSTRAP.json` and that the first report does not repeat (`confirmed_by`
"bootstrap_presence"). Nothing pending or unconfirmed is ever shown as confirmed.

Contradictions in the run's own results (`run_consistency`, checked in the run's file in exact arithmetic; the names are those of `CONSISTENCY_CHECKS`; an
identity whose terms the outcome does not have holds): `attempt_numbers` (n_attempts is the number of attempts), `selected_numbers` (n_eligible, the list of
selected worlds and the list of worlds have one length), `status_counts` (each count is the number of attempts with that status), `stop_rule_holds` (true),
`outcome` ("not enough eligible worlds" iff fewer than n_required worlds are selected, otherwise "supported" iff h1.reject), `h1_n` (n_required), `h1_df` (n -
1), `h1_mean` (the mean of the worlds' M_L), `h1_degenerate` (iff the variance is 0), `h1_t_squared` (null iff degenerate), `mirror_status` ("PASS", or
"NOT_EVALUABLE" with no selected world), `bootstrap_and_intervals` (both exist with n_required selected worlds), `discordance` (discordant iff (lower_bound >
1/2) differs from h1.reject), `mean_identity` (every identity of the means that is not null is true). A failed one is listed with its detail, withdraws nothing
and makes the status `pending` ("run_consistency"). The list is short on purpose: an error that the run and the agent share passes if it breaks none of these.

Completeness and status. `completeness` holds `prr_complete` (some attempt is complete), `input_check_complete` (the first report counts), `complete` (both),
`attempts_used`, `restart_permitted` (a further PRR attempt: only if no attempt is complete and fewer than three were used; never because of a disagreement or
of the input check) and the `reasons`. An input check that could not be made follows the rule of the incomplete PRR (section 4): nothing is withdrawn on that
ground, and only the input check is made again with the frozen tool; the `reasons` name that cause ("the input check could not be completed: ...") apart from
the reason of the PRR attempts, and never describe it as agents that failed. `status` is `incomplete` if not complete, else `pending` if `pending` is not empty,
else `complete`. `pending` lists, in this order, "resolution_agent" (a disagreement has no resolution), "input_check_repeat" (a field failure or a `tool_only`
failure has no valid repetition), "objection" and "run_consistency". An incompleteness or a pending never withdraws anything by itself and never hides a
confirmed finding: confirmed disagreements and confirmed input failures stay in `withdrawn_blocks` (`verdict_withdrawn` iff V is in it).

Exit status: 0 complete, no confirmed disagreement and no confirmed input failure; 1 complete, with a confirmed disagreement or a confirmed input failure (also
one whose map entry is empty); 2 usage (0 or more than 3 `--prr-attempt`, more than one `--resolution-agent`, no or a malformed `--run-sha256`, a folder that
does not exist, the same folder twice, the two check-input reports the same file, a repeat without a first report, an existing `--out`); 3 refused (lock,
installed files, schema pin, the run's file, a RoleError, a file that exists but cannot be read); 4 incomplete; 5 pending. An agent's missing file is "no
result"; a file that cannot be read is never taken for an agent that gave no result.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import math
import os
import re
import sys
from fractions import Fraction
from importlib import metadata
from pathlib import Path

__all__ = ["CONSISTENCY_CHECKS", "EXIT_INCOMPLETE", "EXIT_OK", "EXIT_PENDING", "EXIT_REFUSED", "EXIT_USAGE", "EXIT_WITHDRAWN", "MAX_PRR_ATTEMPTS", "P_PATH",
           "P_TOLERANCE", "RoleError", "RunRefused", "SCHEMA_SHA256", "bootstrap_presence", "check_environment", "classify", "compare_docs", "field_failures",
           "find_objections", "first_confirmed_paths", "form_errors", "load_json", "main", "report_problem", "resolve", "run_comparison", "run_consistency",
           "schema_blocks", "validate_document"]

SCHEMA_SHA256 = "0902a4d0892b52dafca1304fc946347a2032dc3fae7294358a73999f99a1f9fb"
LOCKED = ("jsonschema", "attrs", "jsonschema-specifications", "referencing", "rpds-py")
HERE = Path(__file__).resolve().parent
EXIT_OK, EXIT_WITHDRAWN, EXIT_USAGE, EXIT_REFUSED, EXIT_INCOMPLETE, EXIT_PENDING = 0, 1, 2, 3, 4, 5
MAX_PRR_ATTEMPTS = 3
P_PATH = ("h1", "p")
P_TOLERANCE = Fraction(1, 10**12)  # the exact number 10^-12
PROBABILITY = re.compile(r"^((0|[1-9][0-9]*)\.[0-9]+|[1-9](\.[0-9]+)?e-[0-9]+)$")  # the schema's `probability`
REPORT_FORMAT = "tesaron-v0.6-prr-compare-4"
CHECKER_FORMAT = "tesaron-v0.6-prr-input-checker-2"
MAX_ERRORS = 50
VALUE_LIMIT = 2000  # a value of the report is cut only above this many characters
NOT_ENOUGH = "not_enough_eligible_worlds"
GLOBAL_CHECKS = ("manifest", "attempt_files", "bootstrap")
ATTEMPT_CHECKS = ("split_permutation", "reports", "truth", "rules", "sources")
CONSISTENCY_CHECKS = ("attempt_numbers", "selected_numbers", "status_counts", "stop_rule_holds", "outcome", "h1_n", "h1_df", "h1_mean", "h1_degenerate",
                      "h1_t_squared", "mirror_status", "bootstrap_and_intervals", "discordance", "mean_identity")
_FRACTION_DEFINITIONS = ("fraction", "fractionNonNeg")  # the ...OrNull definitions are branches that refer to these
_DOUBLE_DEFINITIONS = ("doublePositive", "tDouble", "probability")
_FRACTION = re.compile(r"0/1|-?[1-9][0-9]*/[1-9][0-9]*")
_SHA256_HEX = re.compile(r"[0-9a-f]{64}")
_ATTEMPT_FILE = re.compile(r"^attempt_[0-9]{2,}\.json$")
_EXPONENT = re.compile(r"[eE][-+]?(\d+(?:_\d+)*)")
_MAX_EXPONENT = 10000  # a text of a fraction with a larger decimal exponent is not read: its integers would have that many digits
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


def _schema_errors(schema: dict, definition: str, instance) -> list:
    """The errors [(path, message)], sorted, of `instance` against `definitions/<definition>` of the local schema alone (no forms), with a registry that holds
    nothing else and fetches nothing. A reference that cannot be resolved is one error, never a retrieval."""
    from jsonschema import Draft7Validator
    from referencing import Registry

    wrapper = {"$schema": schema.get("$schema"), "definitions": schema["definitions"], "$ref": f"#/definitions/{definition}"}
    try:
        validator = Draft7Validator(wrapper, registry=Registry())
        return sorted(((_path_text(list(e.absolute_path)), e.message[:160]) for e in validator.iter_errors(instance)))
    except Exception as exc:  # noqa: BLE001  an unresolvable reference or any validator failure: the document is not shown valid
        return [("$", f"validation failed: {type(exc).__name__}")]


def validate_document(schema: dict, definition: str, instance) -> dict:
    """{"valid": bool, "count": n, "errors": [{"path", "message"}, ...first MAX_ERRORS]}: `instance` against the schema (`_schema_errors`) and, for a
    `prr_result_file` that the schema accepts, against the forms (`form_errors`)."""
    errors = _schema_errors(schema, definition, instance)
    if not errors and definition == "prr_result_file":
        errors = [(e["path"], e["message"]) for e in form_errors(schema, definition, instance)]
    return {"valid": not errors, "count": len(errors), "errors": [{"path": p, "message": m} for p, m in errors[:MAX_ERRORS]]}


def _fraction_form(text: str) -> bool:
    """"p/q" in lowest terms, the zero "0/1", nothing before or after."""
    if _FRACTION.fullmatch(text) is None:
        return False
    try:
        p, q = (int(x) for x in text.split("/"))
    except ValueError:  # more digits than an integer may be read from
        return False
    return math.gcd(p, q) == 1


def _double_form(text: str) -> bool:
    """The string is the `repr` of the double it reads as, nothing before or after."""
    try:
        return repr(float(text)) == text
    except ValueError:
        return False


def _fraction_written(text: str) -> str | None:
    """The fraction that `text` stands for, as "p/q" in lowest terms, or None if it cannot be read as one."""
    try:
        if any(int(exponent) > _MAX_EXPONENT for exponent in _EXPONENT.findall(text)):
            return None
        value = Fraction(text)
        return f"{value.numerator}/{value.denominator}"
    except (ValueError, ZeroDivisionError):  # more digits than an integer may be read from
        return None


def _double_written(text: str) -> str | None:
    """The `repr` of the double that `text` reads as, or None."""
    try:
        return repr(float(text))
    except ValueError:
        return None


def _form_faults(schema: dict, definition: str, instance) -> list:
    """[(tokens, message, written)] of the errors of form in a parsed JSON document, whatever it holds (see `form_errors`): a string where the schema declares
    a fraction or a binary64 value and that is not in its form, and a JSON number that is a float. `written` is the same number in the right form, or None if
    there is none (a string that does not read as a number, a JSON number that is not whole or too large to have been read exactly). The floats are searched
    without recursion, as the document may be nested as deeply as the reader of JSON allows; the second walk goes only as deep as the schema does."""
    found: dict = {}

    def floats() -> None:
        stack = [(instance, None)]  # (value, (the link of the parent, its token) or None at the root)
        while stack:
            value, link = stack.pop()
            if isinstance(value, float):
                tokens: list = []
                while link is not None:
                    link, token = link
                    tokens.append(token)
                exact = value.is_integer() and abs(value) < 2**53
                found[tuple(reversed(tokens)), "a JSON number with a decimal point or an exponent; a count is a JSON integer"] = int(value) if exact else None
            elif isinstance(value, dict):
                stack.extend((child, (link, key)) for key, child in value.items())
            elif isinstance(value, list):
                stack.extend((child, (link, k)) for k, child in enumerate(value))

    def walk(node, value, tokens: tuple) -> None:
        for c in _concretes(node, schema):
            name = c.get("$ref", "").rsplit("/", 1)[-1]
            if isinstance(value, str):
                if name in _FRACTION_DEFINITIONS and not _fraction_form(value):
                    found[tokens, f"not a fraction in lowest terms (zero is 0/1): {_short(value)!r}"] = _fraction_written(value)
                elif name in _DOUBLE_DEFINITIONS and not _double_form(value):
                    found[tokens, f"not the shortest round-trip decimal of its binary64 value: {_short(value)!r}"] = _double_written(value)
            elif isinstance(value, dict):
                for key, child in value.items():
                    sub = c.get("properties", {}).get(key, c.get("additionalProperties"))
                    if isinstance(sub, dict):
                        walk(sub, child, tokens + (key,))
            elif isinstance(value, list) and isinstance(c.get("items"), dict):
                for k, child in enumerate(value):
                    walk(c["items"], child, tokens + (k,))

    floats()
    walk({"$ref": f"#/definitions/{definition}"}, instance, ())
    return [(tokens, message, written) for (tokens, message), written in found.items()]


def form_errors(schema: dict, definition: str, instance) -> list:
    """[{"path", "message"}] of the forms of PREREG section 6.1 ("Numbers", "Forms") in a document that the schema accepts. What a value must look like is taken
    from the schema's definition that declares it, never from the look of the string (a validity reason or a name may look like a number): a fraction in lowest
    terms with the zero "0/1"; a binary64 value equal to the `repr` of its double. No JSON number of the document is a float, at any depth (a count is a JSON
    integer). A p outside [0, 1] is no error of form: it is a disagreement."""
    found = {(_path_text(tokens), message) for tokens, message, _ in _form_faults(schema, definition, instance)}
    return [{"path": p, "message": m} for p, m in sorted(found)]


def _put_forms_right(schema: dict, definition: str, document) -> list:
    """Puts right, in `document` itself, every error of form that has a right form, and returns [{"path", "given", "written"}] of these, sorted by path. Any
    parsed JSON document; only the resolution agent's result is treated so (PREREG section 6.1, "Forms")."""
    done = []
    for tokens, _, written in _form_faults(schema, definition, document):
        if written is None or not tokens:  # no right form, or the whole document is a number, which is no result in any form
            continue
        holder = document
        for token in tokens[:-1]:
            holder = holder[token]
        done.append({"path": _path_text(tokens), "given": _short(holder[tokens[-1]]), "written": written})
        holder[tokens[-1]] = written
    return sorted(done, key=lambda d: d["path"])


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
    """The value as the report shows it: in full up to `VALUE_LIMIT` characters (a string itself, an object or a list by its compact JSON text); a longer one is
    cut, names its length and ends with "..."."""
    if isinstance(v, str):
        text = v
    elif isinstance(v, (dict, list)):
        text = json.dumps(v, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    else:
        return v
    if len(text) <= VALUE_LIMIT:
        return v
    return f"{text[:VALUE_LIMIT]} [cut; {len(text)} characters]..."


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


def schema_blocks(schema: dict, tokens, outcome: str, definition: str = "prr_result_file") -> list:
    """The `x-prr-blocks` of the nearest annotated schema node on the way to the JSON path `tokens` (the annotation is read from the raw node, also beside a
    `$ref`). `outcome` is the run's: for "not_enough_eligible_worlds" a node's `x-prr-blocks-outcome-2` replaces its `x-prr-blocks`. A path the schema does not
    describe (an extra field) takes the blocks of its nearest described ancestor."""
    node = {"$ref": f"#/definitions/{definition}"}
    blocks: list = []
    for token in tokens:
        node = _descend(node, token, schema)
        if node is None:
            break
        own = node.get("x-prr-blocks-outcome-2") if outcome == NOT_ENOUGH else None
        own = node.get("x-prr-blocks") if own is None else own
        if own is not None:
            blocks = list(own)
    return blocks


def classify(schema: dict, disagreements: list, outcome: str) -> list:
    """The disagreements with `path`, `blocks` and `class` ("H1" iff "V" is among the blocks, else "descriptive"); `outcome` is the run's (see
    `schema_blocks`)."""
    out = []
    for d in disagreements:
        blocks = schema_blocks(schema, d["tokens"], outcome)
        out.append({"path": _path_text(d["tokens"]), "tokens": list(d["tokens"]), "kind": d["kind"], "run": d["run"], "prr": d["prr"],
                    "blocks": blocks, "class": "H1" if "V" in blocks else "descriptive"})
    return out


# ------------------------------------------------------------------------------------------------------------------ the resolution (section 6.1)
_MISSING = object()


def _get(doc, tokens):
    """The value of `doc` at the path, or `_MISSING`: a name is looked up in an object only and a position in a list only."""
    for tok in tokens:
        if isinstance(tok, int):
            if not (isinstance(doc, list) and 0 <= tok < len(doc)):
                return _MISSING
        elif not (isinstance(doc, dict) and tok in doc):
            return _MISSING
        doc = doc[tok]
    return doc


def _agrees(run, other, tokens, kind: str) -> bool:
    """Whether `other`, the resolution agent's document, agrees with the run on a disagreement of this kind at this path, judged in its own respect only
    (section 6.1; see "Resolution" in the module docstring)."""
    mine, theirs = _get(run, tokens), _get(other, tokens)
    if mine is _MISSING or theirs is _MISSING:
        return mine is theirs  # agreed only if neither has it (a field that only the PRR has)
    if kind == "length":
        return isinstance(theirs, list) and len(theirs) == len(mine)
    if _jtype(theirs) != _jtype(mine):
        return False
    if isinstance(mine, (dict, list)):
        return True
    return _p_agree(mine, theirs) if tuple(tokens) == P_PATH else mine == theirs


def resolve(disagreements: list, run, *, given: bool, doc) -> list:
    """Section 6.1, the ONE place of the rule. `given`: a resolution agent was started; `doc`: its complete result (a document) or None if it gave none. Per
    disagreement of the PRR: not given: `pending` (neither resolved nor confirmed); given without a complete result: `confirmed`; given with one that agrees with the
    run on the disagreement (`_agrees`): `first_agent_erred`; otherwise (it agrees with the PRR, with neither, or gives no value): `confirmed`. Only
    `confirmed` withdraws.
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
            item["resolution_agrees_with_run"] = _agrees(run, doc, d["tokens"], d["kind"])
            item["resolution"] = "first_agent_erred" if item["resolution_agrees_with_run"] else "confirmed"
        out.append(item)
    return out


_OBJECTION_KINDS = {"missing_in_prr": "missing_in_resolution_agent", "extra_in_prr": "extra_in_resolution_agent"}


def find_objections(schema: dict, run, prr, resolution, resolved: list, outcome: str) -> list:
    """Section 6.1, an objection of the second agent: every difference of the complete resolution agent's document from the run at a path that is not that of a
    CONFIRMED disagreement among `resolved` (the disagreements of the PRR after `resolve`, with their `tokens`). Each with the path, the class, the blocks, the
    kind and the three values (for the kind "length" the three lengths; None where a side does not have the field, and for the PRR's length also where it has
    no list there)."""
    confirmed = {tuple(d["tokens"]) for d in resolved if d["resolution"] == "confirmed"}

    def prr_value(d):
        value = _get(prr, d["tokens"])
        if d["kind"] == "length":
            return len(value) if isinstance(value, list) else None
        return None if value is _MISSING else _short(value)

    out = []
    for d in classify(schema, [d for d in compare_docs(run, resolution) if tuple(d["tokens"]) not in confirmed], outcome):
        out.append({"path": d["path"], "class": d["class"], "blocks": d["blocks"], "kind": _OBJECTION_KINDS.get(d["kind"], d["kind"]),
                    "run": d["run"], "prr": prr_value(d), "resolution_agent": d["prr"]})
    return out


def first_confirmed_paths(schema: dict, confirmed: list) -> dict:
    """{block: path} for every block of the confirmed disagreements: the first field that has the block in its list, H1 fields before descriptive ones, in the
    order of the schema (PREREG section 4): the root properties in the order of the schema's `required` list, then list positions as numbers and names by code
    point."""
    root = schema["definitions"]["prr_result_file"]["required"]

    def order(d):
        tokens = d["tokens"]
        head = tokens[0]
        first = (root.index(head), "") if head in root else (len(root), head)
        return (0 if d["class"] == "H1" else 1, first, tuple((0, t, "") if isinstance(t, int) else (1, 0, t) for t in tokens[1:]))

    out: dict = {}
    for d in sorted(confirmed, key=order):
        for block in d["blocks"]:
            out.setdefault(block, d["path"])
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
    if not isinstance(doc.get("bootstrap_present"), bool):
        return None
    for c in doc["checks"]:
        if not isinstance(c, dict) or not {"check", "file", "attempt", "passed", "reason"} <= set(c) or not isinstance(c["passed"], bool):
            return None
        if not isinstance(c["check"], str) or not all(c[k] is None or isinstance(c[k], str) for k in ("file", "reason")):
            return None
        if not (c["attempt"] is None or type(c["attempt"]) is int):
            return None
    for e in doc["fields"]:
        if not isinstance(e, dict) or not {"file", "passed", "problems"} <= set(e) or not isinstance(e["passed"], bool) or not isinstance(e["file"], str):
            return None
        if not isinstance(e["problems"], list) or not all(isinstance(x, str) for x in e["problems"]):
            return None
    return doc


def _missing_checks(checks: list, attempts: list) -> str | None:
    """Why `checks` is not complete for `attempts` (of a `prr_result_file`), or None: `manifest`, `attempt_files` and `bootstrap`, and the five checks of every
    eligible or ineligible attempt, have at least one entry each, and a pair with a passed entry has exactly one."""
    required = [(check, None) for check in GLOBAL_CHECKS]
    required += [(check, a["attempt"]) for a in attempts if a["status"] in ("eligible", "ineligible") for check in ATTEMPT_CHECKS]
    entries: dict = {}
    for c in checks:
        entries.setdefault((c["check"], c["attempt"]), []).append(c["passed"])
    for check, attempt in required:
        passed = entries.get((check, attempt))
        where = check if attempt is None else f"{check} of attempt {attempt}"
        if passed is None:
            return f"the check {where} has no entry"
        if any(passed) and len(passed) != 1:
            return f"the check {where} has a passed entry and is listed more than once"
    return None


def report_problem(report: dict, run_manifest: str, attempts: list) -> str | None:
    """Why the check-inputs report does not count, or None (section 6.1, "What the comparison rests on"). It counts only if its `manifest_sha256` is
    `run_manifest` (the `inputs_manifest_sha256` of the run's file) and it is complete for `attempts`, those of the run's file: `fields` has exactly one entry
    for MANIFEST.json, RUN.json and every attempt file (others may follow) and `checks` is complete (`_missing_checks`)."""
    if report["manifest_sha256"] is None:
        return "it has no manifest_sha256 (no MANIFEST.json), so it cannot be tied to the inputs of the run"
    if report["manifest_sha256"] != run_manifest:
        return "it is about other inputs (its manifest_sha256 is not the inputs_manifest_sha256 of the run's file)"
    listed = [e["file"] for e in report["fields"]]
    for name in ["MANIFEST.json", "RUN.json"] + [f"attempt_{a['attempt']:02d}.json" for a in attempts]:
        if listed.count(name) != 1:
            return f"it is not complete: `fields` has {listed.count(name)} entries for {name}, not one"
    expected = 1 if report["bootstrap_present"] else 0
    if listed.count("BOOTSTRAP.json") != expected:
        return (f"it is not complete: `bootstrap_present` is {str(report['bootstrap_present']).lower()} and `fields` has {listed.count('BOOTSTRAP.json')} "
                "entries for BOOTSTRAP.json")
    missing = _missing_checks(report["checks"], attempts)
    return None if missing is None else f"it is not complete: {missing}"


def _report_record(data, report, problem) -> dict:
    return {"given": data is not None, "valid": report is not None, "sha256": None if data is None else hashlib.sha256(data).hexdigest(),
            "manifest_sha256": None if report is None else report["manifest_sha256"], "counts": report is not None and problem is None, "reason": problem}


def _given_report(data, run_manifest: str, attempts: list) -> tuple:
    """(the report if it has the form this script reads else None, why it does not count or None, the report if it counts else None) of one report's bytes."""
    if data is None:
        return None, None, None
    report = _checker_report(load_json(data)[0])
    if report is None:
        return None, "it is not JSON or not of the form of the report", None
    problem = report_problem(report, run_manifest, attempts)
    return report, problem, report if problem is None else None


def field_failures(mapping: dict, first, repeat, repeat_reason: str | None) -> list:
    """The field failures. `first`, `repeat`: the reports that count (or None); `repeat_reason`: why there is no valid repeat (None if `repeat` is one). A
    failure is listed for every file that has `passed: false` in the `fields` of either report; matched by file name, and judged per (file, problem text). No
    valid repeat: the failures of the first report are `pending` (the repetition was not made). A valid repeat: a problem that both reports list for the file is
    confirmed (`confirmed_problems`), one that only one lists is unconfirmed (`unconfirmed_problems`); a file with at least one confirmed problem is `confirmed`
    (an input failure of the file), else `unconfirmed` (both lists kept). Only `confirmed` withdraws (`withdrawn`); a file with no entry in the map has no
    blocks."""
    if first is None:
        return []
    reason = repeat_reason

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
    return out


def bootstrap_presence(checker, prr_doc, resolution_state: str, resolution_doc, blocks: list, reported_by_agent: bool = False) -> dict:
    """Question 3: the presence of `BOOTSTRAP.json` in the checked folder against the selection the PRR recomputed itself. The run's document is not an input.
    `checker`: the first check-inputs report if it counts (`report_problem`), else None; `prr_doc`: the complete PRR's document (or None); `resolution_state`:
    "no_disagreement", "pending" (a disagreement without a resolution agent), "no_result" or "complete"; `resolution_doc`: the complete resolution agent's
    document (or None); `blocks`: the blocks of BOOTSTRAP.json in the map. present: the report's `bootstrap_present` (the report that counts has a `fields`
    entry for BOOTSTRAP.json iff it is true); needed: the PRR's `selected` has `n_required` worlds. Status, in this order: `undetermined` (no report that
    counts, no complete PRR, a PRR about other inputs, or a complete resolution agent whose own selection gives the other answer on `needed`), `agrees` (present
    == needed), `pending` (they differ while the PRR has a pending disagreement), `failure`. Only `failure` is an input failure of BOOTSTRAP.json."""
    out = {"present": None, "needed": None, "status": "undetermined", "reason": None, "blocks": [], "withdrawn": False, "reported_by_agent": reported_by_agent}
    if checker is None:
        out["reason"] = "no valid check-inputs report"
        return out
    present = checker["bootstrap_present"]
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


def _agent_checks(mapping: dict, complete: list, checker, presence: dict, repeat, reason: str | None) -> tuple:
    """(confirmed, unconfirmed, tool_only): the §3.6 checks that failed in a complete agent's INPUT_CHECKS.json that counts (`complete`: [(role, document)]) and
    failed again in the first report (`_same_violation`) are confirmed (`confirmed_by` "input_check_report"; `files` and `blocks` are those of the files that
    the first report names for the matched entries); a failed `bootstrap` check that names BOOTSTRAP.json is also confirmed when the presence check shows a
    failure (`confirmed_by` "bootstrap_presence"); the others are unconfirmed. `tool_only`: failed checks of the first report that no complete agent reported as
    failed (no failed entry of one matches by `_same_violation`; an agent's "passed" does not undo them), and the failed checks only the repeat report has,
    under the same match. They follow the rule of the field check: no valid repeat (`reason` says why) -> `pending`; the repeat fails the same check with the
    same file, attempt and reason -> `confirmed` (the blocks of the file in the map are withdrawn); otherwise `unconfirmed` (nothing withdrawn, both findings
    kept). They also apply when no attempt is complete. `checker` and `repeat` are the reports that count (or None)."""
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


class RunRefused(ValueError):
    """The run's file is not the one the run manifest names, or it is no result document (section 6.1, "What the comparison rests on"): a refusal, never a
    report."""


def _agent_output(schema: dict, definition: str, data, put_right: bool = False):
    """(record, parsed document or None, document if it validates or None) of one output file (`data`: bytes or None). `put_right` (the resolution agent's
    result): a document that is not valid as given has its forms put right and is validated again; if it is valid then, it is the document, and the record names
    what was put right (its `sha256` stays that of the file as given)."""
    if data is None:
        return {"present": False, "sha256": None, "valid": False, "json_error": None, "schema_errors": {"count": 0, "errors": []}}, None, None
    doc, error = load_json(data)
    record = {"present": True, "sha256": hashlib.sha256(data).hexdigest(), "valid": False, "json_error": error, "schema_errors": {"count": 0, "errors": []}}
    if error is not None:
        return record, None, None
    result = validate_document(schema, definition, doc)
    if put_right and not result["valid"]:
        written = load_json(data)[0]  # a second reading of the same bytes, to be changed
        done = _put_forms_right(schema, definition, written)
        again = validate_document(schema, definition, written) if done else result
        if again["valid"]:
            doc, result = written, again
            record["forms_put_right"], record["forms_put_right_count"] = done[:MAX_ERRORS], len(done)
    record["valid"], record["schema_errors"] = result["valid"], {"count": result["count"], "errors": result["errors"]}
    return record, doc, (doc if result["valid"] else None)


def _checks_word(record: dict, checks, prr, run_manifest: str, attempts: list) -> str:
    """What the INPUT_CHECKS.json of a complete agent is: "missing", "invalid", "foreign" (its `manifest_sha256` is not both that of the agent's own result and
    `run_manifest`, that of the run's file), "incomplete" (not complete for `attempts`, those of the run's file) or "valid". Only a "valid" one is read."""
    if checks is None:
        return "invalid" if record["present"] else "missing"
    if not checks["manifest_sha256"] == prr["inputs_manifest_sha256"] == run_manifest:
        return "foreign"
    return "incomplete" if _missing_checks(checks["checks"], attempts) else "valid"


def _agent(schema: dict, pair, run: dict, index=None, put_right: bool = False) -> tuple:
    """(the record of one agent's two outputs, its two documents, the word of `_checks_word`). `run` is the run's document; `put_right` as in `_agent_output`,
    for the result only. The documents are not in the report: the result is None where it is missing or does not validate, the checks are None unless the word
    is "valid". `complete` iff PRR_RESULT.json validates: INPUT_CHECKS.json is an audit record that never decides it; the word is None for an agent that is not
    complete."""
    prr_bytes, checks_bytes = pair
    prr_rec, _, prr_doc = _agent_output(schema, "prr_result_file", prr_bytes, put_right)
    chk_rec, _, chk_doc = _agent_output(schema, "input_checks_file", checks_bytes)
    rec = {"prr_result": prr_rec, "input_checks": chk_rec, "complete": prr_doc is not None}
    if index is not None:
        rec = {"index": index, **rec}
    word = None if prr_doc is None else _checks_word(chk_rec, chk_doc, prr_doc, run["inputs_manifest_sha256"], run["attempts"])
    return rec, (prr_doc, chk_doc if word == "valid" else None), word


def _run_document(schema: dict, run_bytes, run_sha256: str) -> tuple:
    """(record, document) of the run's file. RunRefused if the file is missing, has another SHA-256 than `run_sha256`, is not JSON or does not validate."""
    if run_bytes is None:
        raise RunRefused("the run's file is missing")
    if hashlib.sha256(run_bytes).hexdigest() != run_sha256:
        raise RunRefused("the SHA-256 of the run's file is not the one given for it (--run-sha256)")
    record, _, doc = _agent_output(schema, "prr_result_file", run_bytes)
    if doc is None:
        if record["json_error"] is not None:
            raise RunRefused(f"the run's file is not JSON ({record['json_error']})")
        first = record["schema_errors"]["errors"][0]
        raise RunRefused(f"the run's file does not validate ({record['schema_errors']['count']} errors; the first: {first['path']}: {first['message']})")
    record["expected_sha256"] = run_sha256
    return record, doc


def run_consistency(run: dict) -> dict:
    """{"checked": [names], "failed": [{"name", "detail"}]}: the identities of `CONSISTENCY_CHECKS` in the run's own (valid) document, in exact arithmetic. An
    identity whose terms the outcome does not have holds. A failed one withdraws nothing."""
    selection, h1, boot = run["selection"], run["h1"], run["bootstrap"]
    attempts, selected, worlds = run["attempts"], selection["selected"], run["worlds"]
    enough = len(selected) >= selection["n_required"]
    failed: list = []

    def need(name: str, holds: bool, detail: str) -> None:
        if not holds:
            failed.append({"name": name, "detail": detail})

    need("attempt_numbers", selection["n_attempts"] == len(attempts), f"n_attempts is {selection['n_attempts']}, the list holds {len(attempts)} attempts")
    need("selected_numbers", selection["n_eligible"] == len(selected) == len(worlds),
         f"n_eligible {selection['n_eligible']}, selected {len(selected)}, worlds {len(worlds)}")
    listed = {status: sum(1 for a in attempts if a["status"] == status) for status in selection["counts"]}
    need("status_counts", selection["counts"] == listed, f"the counts are {selection['counts']}, the attempts give {listed}")
    need("stop_rule_holds", selection["stop_rule_holds"] is True, "stop_rule_holds is not true")
    expected = NOT_ENOUGH if not enough else (None if h1 is None else ("supported" if h1["reject"] else "not_supported"))
    need("outcome", run["outcome"] == expected, f"the outcome is {run['outcome']}; {len(selected)} of {selection['n_required']} worlds are selected"
         + ("" if h1 is None else f" and reject is {h1['reject']}"))
    if h1 is not None:
        need("h1_n", h1["n"] == selection["n_required"], f"h1.n is {h1['n']}, n_required is {selection['n_required']}")
        need("h1_df", h1["df"] == h1["n"] - 1, f"df is {h1['df']}, n is {h1['n']}")
        values = [w["M_L"] for w in worlds]
        mean = None if not values or None in values else sum((Fraction(v) for v in values), Fraction(0)) / len(values)
        need("h1_mean", Fraction(h1["mean"]) == mean, "h1.mean is not the mean of the worlds' M_L")
        zero = Fraction(h1["variance"]) == 0
        need("h1_degenerate", h1["degenerate"] == zero, f"degenerate is {h1['degenerate']}, the variance is {_short(h1['variance'])}")
        need("h1_t_squared", (h1["t_squared"] is None) == h1["degenerate"], f"degenerate is {h1['degenerate']}, t_squared is {_short(h1['t_squared'])}")
    status = "NOT_EVALUABLE" if not selected else "PASS"
    need("mirror_status", run["mirror"]["status"] == status, f"the mirror status is {run['mirror']['status']}, expected {status}")
    if enough:
        need("bootstrap_and_intervals", boot is not None and run["h2"]["intervals"] is not None, "the bootstrap or the intervals are null")
    if h1 is not None and boot is not None:
        follows = (Fraction(boot["lower_bound"]) > Fraction(1, 2)) != h1["reject"]
        need("discordance", boot["discordant"] == follows, f"discordant is {boot['discordant']}; the bound and reject give {follows}")
    identity = run["h2"]["mean_identity"]
    false = [] if identity is None else sorted(level for level, holds in identity.items() if holds is False)
    need("mean_identity", not false, f"the identity of the means is false for {', '.join(false)}")
    return {"checked": list(CONSISTENCY_CHECKS), "failed": failed}


def run_comparison(schema: dict, run_bytes, prr_attempts: list, resolution=None, checker_bytes=None, repeat_bytes=None, *, run_sha256: str,
                   lock_sha256: str | None = None) -> dict:
    """The comparison report (a dict). `run_bytes`: the run's RESULTS.json and `run_sha256` its entry in the run manifest; `prr_attempts`: the PRR agents'
    `(PRR_RESULT bytes or None, INPUT_CHECKS bytes or None)` pairs in the order they were started (one to three); `resolution`: the resolution agent's pair, or
    None if no resolution agent was started (`(None, None)`: it was started and gave nothing); `checker_bytes`, `repeat_bytes`: the first and the repeat
    check-inputs report; `lock_sha256`: the SHA-256 of the lock file, recorded. RunRefused if the run's file is missing, has another hash or does not validate.
    RoleError if there is no attempt or more than `MAX_PRR_ATTEMPTS`, an attempt is listed after a complete one, a resolution agent is given without a complete
    PRR or without a disagreement."""
    n = len(prr_attempts)
    if not 1 <= n <= MAX_PRR_ATTEMPTS:
        raise RoleError("one to three PRR attempts are needed")
    run_record, run = _run_document(schema, run_bytes, run_sha256)
    outcome, run_manifest = run["outcome"], run["inputs_manifest_sha256"]
    attempts, docs, words = [], [], []
    for k, pair in enumerate(prr_attempts):
        if any(a["complete"] for a in attempts):
            raise RoleError("an attempt is listed after a complete one: once a PRR is complete no further attempt is accepted")
        rec, d, word = _agent(schema, pair, run, k)
        attempts.append(rec)
        docs.append(d)
        words.append(word)
    first = next((k for k, a in enumerate(attempts) if a["complete"]), None)
    prr_doc, prr_checks = docs[first] if first is not None else (None, None)
    given = resolution is not None
    if given and first is None:
        raise RoleError("a resolution agent is given but no PRR attempt is complete")
    res_rec = res_doc = res_checks = res_word = None
    if given:
        res_rec, (res_doc, res_checks), res_word = _agent(schema, resolution, run, put_right=True)
        res_rec = {"given": True, **res_rec}
    found = compare_docs(run, prr_doc) if first is not None else []
    if given and not found:
        raise RoleError("a resolution agent is given but the PRR has no disagreement")
    mapping = schema["definitions"]["input_checks_file"]["x-prr-input-blocks"]
    resolved = resolve(classify(schema, found, outcome), run, given=given, doc=res_doc)
    confirmed = [d for d in resolved if d["resolution"] == "confirmed"]
    pending_items = [d for d in resolved if d["resolution"] == "pending"]
    blocks = sorted({b for d in confirmed for b in d["blocks"]})
    verdict = "V" in blocks
    assert verdict == any(d["class"] == "H1" for d in confirmed), "a descriptive field must never withdraw the verdict"
    paths = first_confirmed_paths(schema, confirmed)
    objections = [] if res_doc is None else find_objections(schema, run, prr_doc, res_doc, resolved, outcome)
    for d in resolved:
        del d["tokens"]
    # the input check: which reports count
    first_report, first_problem, checker = _given_report(checker_bytes, run_manifest, run["attempts"])
    second_report, second_problem, repeat = _given_report(repeat_bytes, run_manifest, run["attempts"])
    if repeat is not None:
        repeat_reason = None
    elif repeat_bytes is None:
        repeat_reason = "no repeat report was given"
    else:
        repeat_reason = f"the repeat report does not count: {second_problem}"
    fields = field_failures(mapping, checker, repeat, repeat_reason)
    state = "no_disagreement" if not found else ("pending" if not given else ("complete" if res_doc is not None else "no_result"))
    reported_boot = prr_checks is not None and any(c["check"] == "bootstrap" and not c["passed"] for c in prr_checks["checks"])
    presence = bootstrap_presence(checker, prr_doc, state, res_doc, list(mapping.get("BOOTSTRAP.json", [])), reported_boot)
    if checker is None and first_report is not None:
        presence["reason"] = f"the check-inputs report does not count: {first_problem}"
    agents = ([("prr", prr_checks)] if prr_checks is not None else []) + ([("resolution", res_checks)] if res_checks is not None else [])
    confirmed_checks, unconfirmed_checks, tool_only = _agent_checks(mapping, agents, checker, presence, repeat, repeat_reason)
    confirmed_fields = [f for f in fields if f["withdrawn"]]
    confirmed_tool = [t for t in tool_only if t["withdrawn"]]
    input_blocks = sorted({b for c in confirmed_checks for b in c["blocks"]} | {b for f in confirmed_fields for b in f["blocks"]}
                          | {b for t in confirmed_tool for b in t["blocks"]} | set(presence["blocks"]))
    n_input_confirmed = len(confirmed_checks) + len(confirmed_fields) + len(confirmed_tool) + (1 if presence["withdrawn"] else 0)
    # completeness (section 4)
    checked = checker is not None
    reasons = []
    if first is None:
        reasons.append("no PRR attempt is complete (a PRR_RESULT.json that validates against the schema)")
    if first_report is None:
        reasons.append("the input check could not be completed: no valid check-inputs report was given (the tool could not be run, stopped with an error or left no valid report)")
    elif not checked:
        reasons.append(f"the input check could not be completed: the check-inputs report does not count: {first_problem}")
    completeness = {"complete": first is not None and checked, "prr_complete": first is not None, "input_check_complete": checked,
                    "attempts_used": n, "restart_permitted": first is None and n < MAX_PRR_ATTEMPTS, "reasons": reasons}
    consistency = run_consistency(run)
    pending = []
    if pending_items:
        pending.append("resolution_agent")
    if any(f["state"] == "pending" for f in fields) or any(t["state"] == "pending" for t in tool_only):
        pending.append("input_check_repeat")
    if objections:
        pending.append("objection")
    if consistency["failed"]:
        pending.append("run_consistency")
    status = "incomplete" if not completeness["complete"] else ("pending" if pending else "complete")
    withdrawn = sorted(set(blocks) | set(input_blocks))
    records = {"prr": None if first is None else words[first], "resolution": res_word}
    reports = {"first": _report_record(checker_bytes, first_report, first_problem), "repeat": _report_record(repeat_bytes, second_report, second_problem)}
    repeat_pending = any(f["state"] == "pending" for f in fields) or any(t["state"] == "pending" for t in tool_only)
    return {
        "format": REPORT_FORMAT, "schema_sha256": SCHEMA_SHA256, "lock_sha256": lock_sha256, "run_results": run_record, "prr_attempts": attempts,
        "prr_attempt": first, "resolution_agent": res_rec, "checker_reports": reports,
        "status": status, "completeness": completeness, "pending": pending, "run_consistency": consistency,
        "computation": {"disagreements": resolved, "withdrawn_blocks": blocks, "pending_blocks": sorted({b for d in pending_items for b in d["blocks"]}),
                        "verdict_withdrawn": verdict, "first_confirmed_paths": paths, "objections": objections,
                        "objection_blocks": sorted({b for d in objections for b in d["blocks"]})},
        "input_failures": {"checker_report_valid": first_report is not None, "confirmed": confirmed_checks, "unconfirmed": unconfirmed_checks,
                           "field_failures": fields, "field_repeat_reason": repeat_reason if repeat_pending else None, "bootstrap_presence": presence,
                           "tool_only": tool_only, "n_confirmed": n_input_confirmed, "withdrawn_blocks": input_blocks, "agent_check_records": records},
        "withdrawn_blocks": withdrawn, "verdict_withdrawn": "V" in withdrawn, "n_confirmed": len(confirmed) + n_input_confirmed,
    }


def report_bytes(report: dict) -> bytes:
    """The report's file: JSON with an escape for every non-ASCII character, so that no text of an agent (a lone surrogate included) can stop the writing."""
    return (json.dumps(report, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + "\n").encode("ascii")


def _say(line: str, stream) -> None:
    """Print a line; a character that the stream cannot show is printed as its escape."""
    try:
        print(line, file=stream)
    except UnicodeEncodeError:
        print(line.encode("ascii", "backslashreplace").decode("ascii"), file=stream)


def _read(path: Path):
    """The bytes of a file, None if it does not exist; any other failure to read (it exists but cannot be read) raises OSError."""
    try:
        return Path(path).read_bytes()
    except FileNotFoundError:
        return None


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="compare.py", description="Compare the run's RESULTS.json with the PRR agents' results (PREREG v0.6 section 6.1).")
    ap.add_argument("--run", required=True, type=Path, help="the run's RESULTS.json")
    ap.add_argument("--run-sha256", required=True, help="the SHA-256 of RESULTS.json from the run manifest, 64 lower-case hexadecimal digits")
    ap.add_argument("--prr-attempt", action="append", default=[], type=Path, help="a PRR attempt's output folder, in the order started; one to three")
    ap.add_argument("--resolution-agent", action="append", default=[], type=Path, help="the resolution agent's output folder; at most one")
    ap.add_argument("--input-check-report", type=Path, default=None, help="the output of check_inputs.py")
    ap.add_argument("--input-check-repeat", type=Path, default=None, help="the Independent session's second report of the same form on the same inputs")
    ap.add_argument("--out", required=True, type=Path, help="the comparison report to write (never overwritten)")
    ap.add_argument("--lock", type=Path, default=HERE / "requirements.lock")
    ap.add_argument("--schema", type=Path, default=HERE / "OUTPUT_SCHEMA.json")
    return ap


def _usage_problem(args) -> str | None:
    if _SHA256_HEX.fullmatch(args.run_sha256) is None:
        return "--run-sha256 takes 64 lower-case hexadecimal digits"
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
        _say(f"usage: {problem}", sys.stderr)
        return EXIT_USAGE
    try:
        lock_bytes, schema_bytes = _read(args.lock), _read(args.schema)
    except OSError as exc:
        _say(f"refused: a file cannot be read ({type(exc).__name__})", sys.stderr)
        return EXIT_REFUSED
    if lock_bytes is None or schema_bytes is None:
        _say("refused: requirements.lock or the schema cannot be read", sys.stderr)
        return EXIT_REFUSED
    problems = check_environment(lock_bytes.decode("utf-8", "replace"), schema_bytes, dist_lookup)
    if problems:
        for p in problems[:20]:
            _say(f"refused: {p}", sys.stderr)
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
        _say(f"refused: a file exists but cannot be read ({type(exc).__name__}); it is not read as an agent that gave no result", sys.stderr)
        return EXIT_REFUSED
    try:
        report = run_comparison(schema, run_bytes, pairs, resolution, checker, repeat, run_sha256=args.run_sha256,
                                lock_sha256=hashlib.sha256(lock_bytes).hexdigest())
    except (RoleError, RunRefused) as exc:
        _say(f"refused: {' '.join(str(exc).split())}", sys.stderr)
        return EXIT_REFUSED
    data = report_bytes(report)  # made before the file is opened: no empty report can remain
    with open(args.out, "xb") as fh:
        fh.write(data)
    withdrawn = report["withdrawn_blocks"]
    if report["status"] == "incomplete":
        code = EXIT_INCOMPLETE
    elif report["status"] == "pending":
        code = EXIT_PENDING
    else:
        code = EXIT_WITHDRAWN if report["n_confirmed"] else EXIT_OK
    _say(f"{args.out}", sys.stdout)
    _say(f"status {report['status']}; withdrawn blocks: {', '.join(withdrawn) if withdrawn else 'none'}", sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())
