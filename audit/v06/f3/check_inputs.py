#!/usr/bin/env python
"""The independent input checker of the post-run recomputation (PREREG_v0.6 section 6.1 and section 9, part 3c-2 B, B-K5).

    py -B audit/v06/f3/check_inputs.py INPUT_DIR [--out REPORT.json]

It is derived from `INSTRUCTIONS_F3.md` section 3.6 (the checks) and sections 3.1 to 3.3 (the allowed fields), uses the standard library only and imports
nothing of the repository (neither `tesaron` nor `audit`). It takes the folder `F3_INPUTS/` and nothing else: no result of the run, no `RESULTS.json`, no
`REPORT.txt`. The Independent session runs it to repeat the agent's input checks itself, and `compare.py` reads its report.

The report is one deterministic JSON file (sorted keys, two-space indent, one final line feed):

    {"format": "tesaron-v0.6-prr-input-checker-1", "manifest_sha256": ..., "checks": [...], "fields": [...]}

`checks` follows the form of `input_checks_file` in OUTPUT_SCHEMA.json: one entry {"check", "file", "attempt", "passed", "reason"} for `attempt_files` and
`bootstrap`, one for `manifest` when it passes (one per failing file when it fails), and for every valid attempt one for each of `split_permutation`,
`reports`, `truth`, `rules` and `sources`; a failed check names the input file, the attempt and a short reason. `fields` is the allowed-and-forbidden-fields
check: one entry {"file", "passed", "problems"} per file, which holds when the file's key set is exactly the whitelist of sections 3.1 to 3.3 at every depth
(an extra key is forbidden: a result of any stage the recomputation derives, an eligibility status, a universe, a group, a score, an AUC, a macro, M_w, a statistic, a
decision or a selection, or anything else), the values have the types of the format, and `stage_status` is one of generation_failed, invalid and valid.

The presence of `BOOTSTRAP.json` must agree with the recomputation's selection (present iff `n_required` worlds are selected); that needs the recomputed
eligibility and is not checked here (it is the agent's check), as no computed result of the run is an input of this tool.

Exit status: 0 every check and the field check pass; 1 something failed (the report holds what); 2 usage or an unreadable folder.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

__all__ = ["CHECKER_FORMAT", "EXIT_FAILED", "EXIT_OK", "EXIT_USAGE", "FORBIDDEN_WORDS", "check_folder", "main", "report_bytes"]

CHECKER_FORMAT = "tesaron-v0.6-prr-input-checker-1"
INPUTS_FORMAT = "tesaron-v0.6-prr-inputs-1"
EXIT_OK, EXIT_FAILED, EXIT_USAGE = 0, 1, 2
N_REQUIRED, MAX_ATTEMPTS, N_FOLDS, ALPHA_E, REPLICATES, N_SOURCES = 30, 64, 4, "0.7", 10000, 8
FORBIDDEN_WORDS = ("eligib", "universe", "group", "score", "auc", "macro", "m_w", "statistic", "decision", "selected", "selection", "reject", "outcome", "t_squared")

_ATOM = re.compile(r"^([^\s(),]+)\(([^\s(),]+(?:,[^\s(),]+)*)\)$")
_ATTEMPT_NAME = re.compile(r"^attempt_([0-9]{2,})\.json$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_DECIMAL = re.compile(r"^(0|[1-9][0-9]*)$")
RUN_KEYS = ("n_required", "max_attempts", "n_folds", "alpha_e", "t_crit", "bootstrap_replicates", "f6_ok")
PLAIN_KEYS = ("attempt", "stage_status", "validity_reason")
VALID_KEYS = PLAIN_KEYS + ("sources", "vocabulary", "rules", "reports", "class_units", "truth", "split_permutation")


def _is_int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _no_constant(name):
    raise ValueError(f"the JSON constant {name} is not allowed")


def _no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate key {key!r}")
        out[key] = value
    return out


def _load(data: bytes):
    """(document, None) or (None, reason): strict JSON."""
    try:
        return json.loads(data.decode("utf-8"), parse_constant=_no_constant, object_pairs_hook=_no_duplicates), None
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        return None, f"{type(exc).__name__}: {str(exc)[:100]}"


def _check(check: str, file, attempt, reason=None) -> dict:
    return {"check": check, "file": file, "attempt": attempt, "passed": reason is None, "reason": reason}


def _parse_atom(text):
    if not isinstance(text, str):
        return None
    m = _ATOM.match(text)
    return None if m is None else (m.group(1), tuple(m.group(2).split(",")))


# ------------------------------------------------------------------------------------------------------------------ the field whitelists
def _keys(obj, expected, path, problems) -> bool:
    if not isinstance(obj, dict):
        problems.append(f"{path}: not an object")
        return False
    extra = sorted(set(obj) - set(expected))
    missing = sorted(set(expected) - set(obj))
    for key in extra:
        word = next((w for w in FORBIDDEN_WORDS if w in str(key).lower()), None)
        problems.append(f"{path}.{key}: " + ("forbidden field (a result or a decision of a later stage)" if word else "field outside the format"))
    for key in missing:
        problems.append(f"{path}.{key}: missing field")
    return not extra and not missing


def _literal_fields(lit, path, problems) -> None:
    if _keys(lit, ("pred", "args", "channel"), path, problems):
        if not isinstance(lit["pred"], str) or not isinstance(lit["args"], list) or not all(isinstance(a, str) and a for a in lit["args"]):
            problems.append(f"{path}: pred or args have the wrong type")
        if lit["channel"] not in ("POS", "NEG"):
            problems.append(f"{path}.channel: not POS or NEG")


def _attempt_fields(doc, index) -> list:
    problems: list = []
    if not isinstance(doc, dict):
        return ["not an object"]
    status = doc.get("stage_status")
    if status not in ("generation_failed", "invalid", "valid"):
        problems.append(f"stage_status {status!r} is not generation_failed, invalid or valid")
        _keys(doc, PLAIN_KEYS, "$", problems)
        return problems
    if not _keys(doc, VALID_KEYS if status == "valid" else PLAIN_KEYS, "$", problems):
        return problems
    if not _is_int(doc["attempt"]) or doc["attempt"] < 0:
        problems.append("$.attempt: not a non-negative integer")
    if status == "invalid" and not isinstance(doc["validity_reason"], str):
        problems.append("$.validity_reason: an invalid attempt names its reason as a string")
    if status != "invalid" and doc["validity_reason"] is not None:
        problems.append("$.validity_reason: not null")
    if status != "valid":
        return problems
    if not isinstance(doc["sources"], list) or not all(isinstance(s, str) for s in doc["sources"]):
        problems.append("$.sources: not a list of strings")
    if not isinstance(doc["vocabulary"], list) or not all(_parse_atom(a) is not None for a in doc["vocabulary"]):
        problems.append("$.vocabulary: not a list of atom texts")
    if not isinstance(doc["rules"], list):
        problems.append("$.rules: not a list")
    else:
        for k, rule in enumerate(doc["rules"]):
            if _keys(rule, ("id", "head", "body"), f"$.rules[{k}]", problems):
                _literal_fields(rule["head"], f"$.rules[{k}].head", problems)
                if not isinstance(rule["body"], list):
                    problems.append(f"$.rules[{k}].body: not a list")
                else:
                    for j, lit in enumerate(rule["body"]):
                        _literal_fields(lit, f"$.rules[{k}].body[{j}]", problems)
    if not isinstance(doc["reports"], list):
        problems.append("$.reports: not a list")
    else:
        for k, row in enumerate(doc["reports"]):
            if _keys(row, ("row_id", "source", "atom", "polarity"), f"$.reports[{k}]", problems):
                if not isinstance(row["row_id"], str) or not isinstance(row["source"], str) or _parse_atom(row["atom"]) is None or row["polarity"] not in ("POS", "NEG"):
                    problems.append(f"$.reports[{k}]: a field has the wrong type")
    if not isinstance(doc["class_units"], list):
        problems.append("$.class_units: not a list")
    else:
        for k, unit in enumerate(doc["class_units"]):
            if _keys(unit, ("atom", "status", "mu_pos", "mu_neg"), f"$.class_units[{k}]", problems):
                if _parse_atom(unit["atom"]) is None or unit["status"] not in ("OBSERVED", "NOT_COMPUTED") \
                        or not all(isinstance(unit[m], str) and _is_float_text(unit[m]) for m in ("mu_pos", "mu_neg")):
                    problems.append(f"$.class_units[{k}]: a field has the wrong type")
    if not isinstance(doc["truth"], dict) or not all(isinstance(v, bool) for v in doc["truth"].values()):
        problems.append("$.truth: not an object of booleans")
    perm = doc["split_permutation"]
    if _keys(perm, ("provenance", "values"), "$.split_permutation", problems):
        prov = perm["provenance"]
        if _keys(prov, ("role", "attempt", "seed"), "$.split_permutation.provenance", problems):
            if prov["role"] != "split" or not _is_int(prov["attempt"]) or not isinstance(prov["seed"], str) or not _DECIMAL.match(prov["seed"]):
                problems.append("$.split_permutation.provenance: a field has the wrong type")
        if not isinstance(perm["values"], list) or not all(_is_int(v) for v in perm["values"]):
            problems.append("$.split_permutation.values: not a list of integers")
    return problems


def _is_float_text(text: str) -> bool:
    try:
        x = float(text)
    except ValueError:
        return False
    return x == x and x not in (float("inf"), float("-inf")) and text == repr(x)


def _run_fields(doc, expected) -> list:
    problems: list = []
    if not _keys(doc, RUN_KEYS, "$", problems):
        return problems
    for key, value in expected.items():
        if doc[key] != value or type(doc[key]) is not type(value):
            problems.append(f"$.{key}: {doc[key]!r}, expected {value!r}")
    if not isinstance(doc["t_crit"], str) or not _float_hex(doc["t_crit"]):
        problems.append("$.t_crit: not a hexadecimal binary64 string")
    if not isinstance(doc["f6_ok"], bool):
        problems.append("$.f6_ok: not a boolean")
    return problems


def _float_hex(text: str) -> bool:
    try:
        return float.hex(float.fromhex(text)) == text
    except (ValueError, OverflowError):
        return False


def _bootstrap_fields(doc, n_required, replicates) -> list:
    problems: list = []
    if not _keys(doc, ("provenance", "n_rows", "n_cols", "rows"), "$", problems):
        return problems
    if _keys(doc["provenance"], ("role", "index", "seed"), "$.provenance", problems):
        prov = doc["provenance"]
        if prov["role"] != "bootstrap" or not _is_int(prov["index"]) or not isinstance(prov["seed"], str) or not _DECIMAL.match(prov["seed"]):
            problems.append("$.provenance: a field has the wrong type")
    if doc["n_rows"] != replicates or doc["n_cols"] != n_required or not _is_int(doc["n_rows"]) or not _is_int(doc["n_cols"]):
        problems.append("$.n_rows, $.n_cols: not the number of replicates and of required worlds")
    if not isinstance(doc["rows"], list):
        problems.append("$.rows: not a list")
    return problems


def _manifest_fields(doc) -> list:
    problems: list = []
    if _keys(doc, ("format", "files"), "$", problems):
        if doc["format"] != INPUTS_FORMAT:
            problems.append(f"$.format: not {INPUTS_FORMAT}")
        if not isinstance(doc["files"], dict) or not all(isinstance(v, str) and _SHA256.match(v) for v in doc["files"].values()):
            problems.append("$.files: not an object of SHA-256 digests")
    return problems


# ------------------------------------------------------------------------------------------------------------------ the checks of section 3.6
def _attempt_checks(doc, index: int, name: str) -> list:
    """The five checks of a valid attempt (split_permutation, reports, truth, rules, sources)."""
    out = []
    sources, vocab = doc.get("sources"), doc.get("vocabulary")
    atoms = [_parse_atom(a) for a in vocab] if isinstance(vocab, list) else []
    atoms_ok = isinstance(vocab, list) and all(a is not None for a in atoms)
    vocab_set = set(vocab) if atoms_ok else set()
    relation = {a for a in vocab_set if not _parse_atom(a)[0].startswith("c")} if atoms_ok else set()

    def result(check, problem):
        out.append(_check(check, None if problem is None else name, index, problem))

    # split_permutation
    perm = doc.get("split_permutation")
    problem = None
    if not atoms_ok:
        problem = "the vocabulary is not a list of atom texts"
    elif not isinstance(perm, dict) or not isinstance(perm.get("values"), list) or not isinstance(perm.get("provenance"), dict):
        problem = "split_permutation is not {provenance, values}"
    else:
        values, n = perm["values"], len(relation)
        prov = perm["provenance"]
        if not all(_is_int(v) for v in values) or len(values) != n or sorted(values) != list(range(n)):
            problem = f"values is not a permutation of 0 ... {n - 1} (n = {n} relation atoms)"
        elif prov.get("role") != "split" or prov.get("attempt") != index or not _is_int(prov.get("attempt")):
            problem = "the provenance role is not split with this attempt's index"
    result("split_permutation", problem)
    # reports
    problem = None
    reports = doc.get("reports")
    if not isinstance(reports, list) or not isinstance(sources, list):
        problem = "reports or sources is not a list"
    else:
        ids = []
        for row in reports:
            if not isinstance(row, dict):
                problem = "a report is not an object"
                break
            ids.append(row.get("row_id"))
            if row.get("atom") not in relation:
                problem = f"report {row.get('row_id')!r}: its atom is not a relation atom of the vocabulary"
                break
            if row.get("source") not in sources:
                problem = f"report {row.get('row_id')!r}: its source is not one of the sources"
                break
        if problem is None and len(set(map(repr, ids))) != len(ids):
            problem = "the row ids are not distinct"
    result("reports", problem)
    # truth
    truth = doc.get("truth")
    problem = None if isinstance(truth, dict) and atoms_ok and set(truth) == vocab_set and len(vocab) == len(vocab_set) else "truth does not have exactly the vocabulary atoms as keys"
    result("truth", problem)
    # rules
    problem = None
    rules = doc.get("rules")
    if not isinstance(rules, list):
        problem = "rules is not a list"
    else:
        for rule in rules:
            try:
                head_vars = {a for a in rule["head"]["args"] if a[:1].isupper()}
                body_vars = {a for lit in rule["body"] for a in lit["args"] if a[:1].isupper()}
            except (KeyError, TypeError, IndexError):
                problem = "a rule is not {id, head, body} of literals"
                break
            if not head_vars <= body_vars:
                problem = f"rule {rule.get('id')!r}: a head variable does not occur in the body"
                break
    result("rules", problem)
    # sources
    problem = None
    if not (isinstance(sources, list) and len(sources) == N_SOURCES and len(set(sources)) == N_SOURCES and sources == sorted(sources)):
        problem = f"sources are not exactly {N_SOURCES} distinct names in sorted order"
    result("sources", problem)
    return out


def check_folder(folder, *, n_required: int = N_REQUIRED, max_attempts: int = MAX_ATTEMPTS, replicates: int = REPLICATES) -> dict:
    """The report of the checks on the folder `F3_INPUTS/` (see the module docstring). The three constants default to the protocol's values; a rehearsal on
    a smaller sample names its own."""
    folder = Path(folder)
    files = {p.name: p.read_bytes() for p in sorted(folder.iterdir()) if p.is_file()}
    checks, fields = [], []
    manifest_bytes = files.get("MANIFEST.json")
    manifest_sha = None if manifest_bytes is None else hashlib.sha256(manifest_bytes).hexdigest()
    manifest, error = (None, "missing") if manifest_bytes is None else _load(manifest_bytes)
    # the manifest check
    listed = manifest.get("files") if isinstance(manifest, dict) and isinstance(manifest.get("files"), dict) else None
    failures = []
    if manifest is None:
        failures.append(("MANIFEST.json", f"MANIFEST.json is {error}"))
    elif listed is None:
        failures.append(("MANIFEST.json", "MANIFEST.json does not hold a `files` object"))
    else:
        for name in sorted(listed):
            if name not in files:
                failures.append((name, "listed in the manifest but not in the folder"))
            elif hashlib.sha256(files[name]).hexdigest() != listed[name]:
                failures.append((name, "its SHA-256 differs from the manifest's"))
        for name in sorted(set(files) - set(listed) - {"MANIFEST.json"}):
            failures.append((name, "in the folder but not listed in the manifest"))
    checks += [_check("manifest", name, None, reason) for name, reason in failures] or [_check("manifest", None, None)]
    # run constants
    run_doc = _load(files["RUN.json"])[0] if "RUN.json" in files else None
    expected = {"n_required": n_required, "max_attempts": max_attempts, "n_folds": N_FOLDS, "alpha_e": ALPHA_E, "bootstrap_replicates": replicates}
    if "RUN.json" in files:
        problems = _run_fields(run_doc, expected) if run_doc is not None else ["not JSON"]
        fields.append({"file": "RUN.json", "passed": not problems, "problems": problems})
    if manifest is not None:
        problems = _manifest_fields(manifest)
        fields.append({"file": "MANIFEST.json", "passed": not problems, "problems": problems})
    # attempt files
    names = sorted(n for n in files if _ATTEMPT_NAME.match(n))
    problem = None
    if len(names) > max_attempts:
        problem = f"{len(names)} attempt files, more than max_attempts = {max_attempts}"
    elif [n for n in names] != [f"attempt_{k:02d}.json" for k in range(len(names))]:
        problem = "the attempt files are not attempt_00.json ... attempt_{M-1}.json contiguously"
    docs = {}
    for name in names:
        doc, error = _load(files[name])
        docs[name] = doc
        if error is not None and problem is None:
            problem = f"{name} is not JSON"
        elif doc is not None and problem is None and isinstance(doc, dict) and doc.get("attempt") != int(_ATTEMPT_NAME.match(name).group(1)):
            problem = f"{name}: the attempt field is not the file index"
    checks.append(_check("attempt_files", None if problem is None else "attempt_NN.json", None, problem))
    for name in names:
        doc = docs[name]
        index = int(_ATTEMPT_NAME.match(name).group(1))
        problems = ["not JSON"] if doc is None else _attempt_fields(doc, index)
        fields.append({"file": name, "passed": not problems, "problems": problems})
        if isinstance(doc, dict) and doc.get("stage_status") == "valid":
            checks += _attempt_checks(doc, index, name)
    # bootstrap
    problem = None
    if "BOOTSTRAP.json" in files:
        doc, error = _load(files["BOOTSTRAP.json"])
        problems = ["not JSON"] if doc is None else _bootstrap_fields(doc, n_required, replicates)
        fields.append({"file": "BOOTSTRAP.json", "passed": not problems, "problems": problems})
        rows = doc.get("rows") if isinstance(doc, dict) else None
        prov = doc.get("provenance") if isinstance(doc, dict) else None
        if not isinstance(rows, list) or len(rows) != replicates or not all(isinstance(r, list) and len(r) == n_required and all(_is_int(v) and 0 <= v < n_required for v in r) for r in rows):
            problem = f"BOOTSTRAP.json does not hold exactly {replicates} rows of {n_required} integers between 0 and {n_required - 1}"
        elif not isinstance(prov, dict) or prov.get("role") != "bootstrap" or prov.get("index") != 0:
            problem = "the provenance role is not bootstrap with index 0"
    checks.append(_check("bootstrap", None if problem is None else "BOOTSTRAP.json", None, problem))
    known = {"MANIFEST.json", "RUN.json", "BOOTSTRAP.json"} | set(names)
    for name in sorted(set(files) - known):
        fields.append({"file": name, "passed": False, "problems": ["a file outside the format"]})
    return {"format": CHECKER_FORMAT, "manifest_sha256": manifest_sha, "checks": checks, "fields": fields}


def report_bytes(report: dict) -> bytes:
    return (json.dumps(report, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="check_inputs.py", description="Check the F3_INPUTS folder (INSTRUCTIONS_F3.md section 3.6) and its allowed fields.")
    ap.add_argument("folder", type=Path)
    ap.add_argument("--out", type=Path, default=None, help="write the report here (never overwritten); default: standard output")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return EXIT_USAGE if exc.code else EXIT_OK
    if not args.folder.is_dir() or (args.out is not None and args.out.exists()):
        print("usage: an existing folder and a new --out path", file=sys.stderr)
        return EXIT_USAGE
    try:
        report = check_folder(args.folder)
    except OSError as exc:
        print(f"the folder cannot be read: {type(exc).__name__}", file=sys.stderr)
        return EXIT_USAGE
    data = report_bytes(report)
    if args.out is None:
        sys.stdout.write(data.decode("utf-8"))
    else:
        with open(args.out, "xb") as fh:
            fh.write(data)
        print(args.out)
    failed = any(not c["passed"] for c in report["checks"]) or any(not f["passed"] for f in report["fields"])
    return EXIT_FAILED if failed else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
