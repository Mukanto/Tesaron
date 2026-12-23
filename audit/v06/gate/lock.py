"""A54 (PREREG_v0.6 section 6.3, D7 as corrected on 2026-12-07 (author's option (a)), "A54's place"; Appendix A.6): the version lock of the gate and the checks of
the certificate and GATE_TOOL.json fields. Written and tested in part 3b; `audit/v06/prefreeze_check.py` calls it in part 3c, never the reverse (this module does
not import it).

The lock reads the kapi-oss checkout with read-only git commands only (rev-parse, cat-file, diff --quiet, status): no fetch, no checkout, no tag, no reset, no
file written.

  1. The frozen check: `truth_gate/`, `kapi/` and `protocol/` of the checkout are identical to the tag (`git diff --quiet refs/tags/v0.5.1 -- ...`) and clean: no
     modified, staged or untracked file there (the `tag_check` of v0.5's GATE_TOOL.json).
  2. The tag's identity, by three normative checks, each compared exactly (`resolve_tag`, `check_tag_identity`); any failure keeps the lock closed:
       `git cat-file -t refs/tags/v0.5.1`                      -> `tag`                                       (a lightweight tag is refused)
       `git rev-parse --verify refs/tags/v0.5.1`               -> f45d5c6078e93f895f2488497ede110f5b506709    (the tag OBJECT)
       `git rev-parse --verify "refs/tags/v0.5.1^{commit}"`    -> 0aed4249f9023a449ee7efc86d17c090777f5eac    (the peeled commit)
     The tag object's SHA identifies the tag's content and target; the peeled commit pins the source version. A tag created again on the same commit matches only
     the commit and is refused; a tag moved to another commit matches neither. These values are the production constants below; the check functions take the expected
     identity as a parameter (default: the production constants) so that the tests can use temporary repositories. An expected identity of None never passes.
  3. The certificate fields (`check_certificate_fields`): m_comparisons 5, alpha_per_bound 0.005, study.budget.samples 100, study.budget.base_seed 20261105,
     study.targets.power 0.80, study.targets.size 0.05, tool_version 0.5.1, and (2026-12-23) study.name that of `h1_study.py` (read from its source),
     study.module_sha256 the SHA-256 of that file, mode "full" and `body_sha256` equal to the hash of the body recomputed with Truth_Gate's own function;
     each wrong value, each missing field and each wrong type is a problem of its own.
  4. The GATE_TOOL.json fields (`check_gate_tool_fields`, D6; each wrong field a problem of its own): tool, tool_version, tag, the three recorded tag values
     (`tag_object_sha`, `tag_object_type`, `tag_commit`) equal to the expected identity, the checkout commit (40 hexadecimal characters), `tag_check` and `python`
     (non-empty text), the certificate entry (verdict FALSIFIABLE, verify_exit 0, the flags a sorted list of distinct strings, the body hash; with the certificate given:
     verdict, flags (`certificate_flags`) and hash equal to its own), the outside report (branch, reversed component OC, samples the integer 100, rejections an integer
     from 0 to samples, the fixed statement) and the file table (a non-empty object of 64-character hashes under `audit/` and `tesaron/` paths, none a GATE_TOOL.json;
     its equality with the current tree is the pre-freeze check's, A58, not this module's).

Pure functions plus the git calls; nothing here arms or runs Truth_Gate (only its `body_sha256`, the hash of a certificate body, is imported).
"""

from __future__ import annotations

import ast
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

try:  # truth_gate 0.5.1 is the declared optional dependency
    from truth_gate.certificate import body_sha256 as truth_gate_body_sha256
except ModuleNotFoundError:  # not installed in this interpreter: the checkout that `certify` uses (nothing is installed or copied)
    sys.path.append(os.environ.get("TRUTH_GATE_DIR", r"E:\Claude Projects\kapi-oss"))
    try:
        from truth_gate.certificate import body_sha256 as truth_gate_body_sha256
    except ModuleNotFoundError:
        truth_gate_body_sha256 = None  # `check_certificate_fields` then reports that the body hash cannot be recomputed

__all__ = ["CERT_EXPECTED", "EXPECTED_TAG_IDENTITY", "FILE_PREFIXES", "GATE_TOOL_FIELDS", "LockError", "OUTSIDE_BRANCH", "OUTSIDE_COMPONENT", "OUTSIDE_SAMPLES",
           "OUTSIDE_STATEMENT", "STUDY_FILE", "TAG", "TAG_COMMIT_SHA", "TAG_OBJECT_SHA", "TAG_OBJECT_TYPE", "TOOL_VERSION", "TREES", "certificate_flags", "check_certificate_fields",
           "check_checkout", "check_gate_tool_fields", "check_tag_identity", "check_trees", "resolve_tag"]

TAG = "v0.5.1"
TOOL_VERSION = "0.5.1"
TREES = ("truth_gate", "kapi", "protocol")
# The production tag identity (PREREG D7, corrected 2026-12-07): the object type, the tag object's SHA and the commit it peels to.
TAG_OBJECT_TYPE = "tag"
TAG_OBJECT_SHA = "f45d5c6078e93f895f2488497ede110f5b506709"
TAG_COMMIT_SHA = "0aed4249f9023a449ee7efc86d17c090777f5eac"
EXPECTED_TAG_IDENTITY = (TAG_OBJECT_SHA, TAG_OBJECT_TYPE, TAG_COMMIT_SHA)  # the order of `resolve_tag`: (object_sha, object_type, peeled_commit)
_HEX40 = re.compile(r"[0-9a-f]{40}")
_HEX64 = re.compile(r"[0-9a-f]{64}")

# The certificate fields of PREREG 6.3 ("Automatic checks of the certificate"): (path in the certificate document, expected value).
CERT_EXPECTED = (
    (("body", "m_comparisons"), 5),
    (("body", "alpha_per_bound"), 0.005),
    (("body", "study", "budget", "samples"), 100),
    (("body", "study", "budget", "base_seed"), 20261105),
    (("body", "study", "targets", "power"), 0.80),
    (("body", "study", "targets", "size"), 0.05),
    (("body", "tool_version"), TOOL_VERSION),
    (("body", "mode"), "full"),
)
STUDY_FILE = Path(__file__).resolve().parent / "h1_study.py"  # the study of the certificate (PREREG 6.3)
GATE_TOOL_FIELDS = ("tool", "tool_version", "tag", "tag_object_sha", "tag_object_type", "tag_commit", "tag_check", "kapi_oss_commit", "python", "certificates",
                    "outside_report", "files")
FILE_PREFIXES = ("audit/", "tesaron/")
# The outside report of D6 (the one place of these constants; `common.outside_report` writes them, the check above compares with them).
OUTSIDE_BRANCH = "one_component_reversed"
OUTSIDE_COMPONENT = "OC"
OUTSIDE_SAMPLES = 100
OUTSIDE_STATEMENT = "outside the certificate: reported only, it does not change the certificate's verdict"


class LockError(ValueError):
    """The version lock or a field check refuses."""


def _git(checkout, *args):
    return subprocess.run(["git", "-C", str(checkout), *args], capture_output=True, text=True)


def resolve_tag(checkout, tag: str = TAG) -> tuple:
    """(object_sha, object_type, peeled_commit) of `tag` in `checkout`, by `git rev-parse TAG`, `git cat-file -t TAG` and `git rev-parse TAG^{commit}`.
    LockError if the checkout is not a git repository or the tag does not exist. For a lightweight tag object_type is "commit" and the two shas are
    equal."""
    values = []
    for args in (("rev-parse", "--verify", "--quiet", f"refs/tags/{tag}"), ("cat-file", "-t", f"refs/tags/{tag}"),
                 ("rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}")):
        res = _git(checkout, *args)
        if res.returncode != 0 or not res.stdout.strip():
            raise LockError(f"the tag {tag} cannot be resolved in {checkout}")
        values.append(res.stdout.strip())
    return values[0], values[1], values[2]


def check_tag_identity(checkout, tag: str = TAG, expected=EXPECTED_TAG_IDENTITY) -> tuple:
    """The tag identity (D7, the three normative checks): `resolve_tag` equals `expected`, a (object_sha, object_type, peeled_commit) tuple of three strings
    (default: the production constants), each compared exactly. `expected` None always refuses. Returns the resolved triple."""
    if expected is None:
        raise LockError("no expected tag identity is given: the version lock does not pass")
    if not (isinstance(expected, tuple) and len(expected) == 3 and all(isinstance(x, str) for x in expected)):
        raise LockError("the expected tag identity is not a tuple of three strings")
    found = resolve_tag(checkout, tag)
    names = ("tag object", "tag object type", "commit the tag peels to")
    for name, want, got in zip(names, expected, found):
        if want != got:
            raise LockError(f"the {name} of {tag} is {got}, expected {want}")
    return found


def check_trees(checkout, tag: str = TAG) -> str:
    """The frozen check: `truth_gate/`, `kapi/` and `protocol/` identical to the tag and clean (no modified, staged or untracked file). Returns the
    checkout's HEAD commit. LockError otherwise."""
    head = _git(checkout, "rev-parse", "HEAD")
    if head.returncode != 0 or not head.stdout.strip():
        raise LockError(f"{checkout} is not a git checkout")
    diff = _git(checkout, "diff", "--quiet", f"refs/tags/{tag}", "--", *TREES)
    if diff.returncode != 0:
        raise LockError(f"{', '.join(TREES)} in {checkout} differ from tag {tag} (or the tag is missing)")
    status = _git(checkout, "status", "--porcelain", "--untracked-files=all", "--", *TREES)
    if status.returncode != 0 or status.stdout.strip():
        raise LockError(f"{', '.join(TREES)} in {checkout} have modified, staged or untracked files")
    return head.stdout.strip()


def check_checkout(checkout, tag: str = TAG, expected=EXPECTED_TAG_IDENTITY) -> tuple:
    """The whole version lock: the frozen check and the tag identity. Returns (checkout HEAD commit, (object_sha, object_type, peeled_commit))."""
    head = check_trees(checkout, tag)
    return head, check_tag_identity(checkout, tag, expected)


def _get(doc, path):
    for key in path:
        if not isinstance(doc, dict) or key not in doc:
            return False, None
        doc = doc[key]
    return True, doc


def _study_name(source: bytes):
    """The `name` of the `Study(...)` call in the study's source (read, never imported), or None."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Study":
            for keyword in node.keywords:
                if keyword.arg == "name" and isinstance(keyword.value, ast.Constant):
                    return keyword.value.value
    return None


def _study_problems(cert: dict, study_file) -> list:
    """Problems of `study.name` and `study.module_sha256` against the study file."""
    try:
        source = Path(study_file).read_bytes()
        expected = (("name", _study_name(source)), ("module_sha256", hashlib.sha256(source).hexdigest()))
    except (OSError, SyntaxError, ValueError):
        return ["study.name and study.module_sha256 cannot be compared: the study file is not readable"]
    problems = []
    for key, want in expected:
        found, got = _get(cert, ("body", "study", key))
        if not found:
            problems.append(f"study.{key} is missing")
        elif want is None or not isinstance(got, str) or got != want:
            problems.append(f"study.{key} is {got!r}, expected {want!r}")
    return problems


def _body_hash_problems(cert: dict) -> list:
    """Problems of `body_sha256` against the hash of the body recomputed with Truth_Gate's own function."""
    found, recorded = _get(cert, ("body_sha256",))
    if not found or not isinstance(recorded, str):
        return ["body_sha256 is missing"]
    if truth_gate_body_sha256 is None:
        return ["body_sha256 cannot be recomputed: truth_gate is not available"]
    body = cert.get("body")
    try:
        again = truth_gate_body_sha256(body) if isinstance(body, dict) else None
    except (TypeError, ValueError):
        again = None
    return [] if recorded == again else ["body_sha256 differs from the hash of the body"]


def check_certificate_fields(cert: dict, study_file=STUDY_FILE) -> list:
    """Problems (strings; empty if the certificate holds) of the fields of PREREG 6.3: `m_comparisons` 5, `alpha_per_bound` 0.005,
    `study.budget.samples` 100, `study.budget.base_seed` 20261105, `study.targets.power` 0.80, `study.targets.size` 0.05, `tool_version` 0.5.1,
    `mode` "full", `study.name` and `study.module_sha256` of `study_file` (tests give another study) and the recomputed `body_sha256`.
    A value of another type (a bool or a string for a number) is a problem, as is a missing field."""
    problems = []
    for path, want in CERT_EXPECTED:
        found, got = _get(cert, path)
        name = ".".join(path[1:])
        if not found:
            problems.append(f"{name} is missing")
        elif type(got) is not type(want) or got != want:
            problems.append(f"{name} is {got!r}, expected {want!r}")
    return problems + _study_problems(cert, study_file) + _body_hash_problems(cert)


def certificate_flags(cert: dict) -> list:
    """The flags of a certificate as GATE_TOOL.json records them: the sorted union of the flags of its components (`cert["body"]["components"]`). The one
    definition: `audit.v06.gate.certify.tool_payload` writes it and `check_gate_tool_fields` compares with it."""
    return sorted({flag for component in cert["body"]["components"] for flag in component["flags"]})


def _is_int(value) -> bool:
    return type(value) is int


def _outside_problems(report) -> list:
    if not isinstance(report, dict):
        return ["outside_report is missing or not an object"]
    problems = []
    if report.get("branch") != OUTSIDE_BRANCH or not isinstance(report.get("branch"), str):
        problems.append(f"outside_report.branch is {report.get('branch')!r}, expected {OUTSIDE_BRANCH!r}")
    if report.get("reversed_component") != OUTSIDE_COMPONENT or not isinstance(report.get("reversed_component"), str):
        problems.append(f"outside_report.reversed_component is {report.get('reversed_component')!r}, expected {OUTSIDE_COMPONENT!r}")
    samples = report.get("samples")
    if not _is_int(samples) or samples != OUTSIDE_SAMPLES:
        problems.append(f"outside_report.samples is {samples!r}, expected the integer {OUTSIDE_SAMPLES}")
    rejections = report.get("h1_rejections")
    bound = samples if _is_int(samples) else OUTSIDE_SAMPLES  # a wrong `samples` is its own problem; it does not make the rejections wrong as well
    if not _is_int(rejections) or not 0 <= rejections <= bound:
        problems.append(f"outside_report.h1_rejections is {rejections!r}, expected an integer from 0 to samples")
    if report.get("statement") != OUTSIDE_STATEMENT or not isinstance(report.get("statement"), str):
        problems.append("outside_report.statement is not the fixed text")
    return problems


def _files_problems(files) -> list:
    if not isinstance(files, dict) or not files:
        return ["files is missing, not an object or empty"]
    problems = []
    keys = list(files)
    bad_keys = [k for k in keys if not (isinstance(k, str) and k.startswith(FILE_PREFIXES) and "\\" not in k and ".." not in k.split("/") and "//" not in k)]
    if bad_keys:
        problems.append(f"files has a key that is not a relative path of audit/ or tesaron/ with / separators: {bad_keys[0]!r}")
    if any(isinstance(k, str) and k.split("/")[-1] == "GATE_TOOL.json" for k in keys):
        problems.append("files lists a GATE_TOOL.json (the table is never self-referential)")
    bad_values = [k for k, v in files.items() if not (isinstance(v, str) and _HEX64.fullmatch(v))]
    if bad_values:
        problems.append(f"files has a value that is not 64 lower-case hexadecimal characters: {bad_values[0]!r}")
    return problems


def check_gate_tool_fields(doc: dict, expected=EXPECTED_TAG_IDENTITY, cert: dict | None = None, certificate_id: str = "h1") -> list:
    """Problems of GATE_TOOL.json (PREREG D6 and A54), each wrong field a problem of its own:
    `tool` "truth_gate", `tool_version` 0.5.1, `tag` v0.5.1, `tag_object_sha`, `tag_object_type` and `tag_commit` equal to `expected` (None: always a problem),
    `kapi_oss_commit` 40 lower-case hexadecimal characters, `tag_check` and `python` non-empty text;
    the certificate entry `certificates[certificate_id]`: verdict FALSIFIABLE, verify_exit 0 (an int, not a bool), `body_sha256` 64 lower-case hexadecimal
    characters, `flags` a sorted list of distinct strings; with `cert` given also its verdict equal to `cert["body"]["verdict"]`, its flags equal to
    `certificate_flags(cert)` and its `body_sha256` equal to the certificate's;
    `outside_report`: branch one_component_reversed, reversed_component OC, samples the integer 100, h1_rejections an integer from 0 to samples, statement the
    fixed text (`OUTSIDE_STATEMENT`);
    `files`: a non-empty object whose keys are relative `/` paths under audit/ or tesaron/ (none a GATE_TOOL.json) and whose values are 64 lower-case
    hexadecimal characters. The table is NOT compared with the current tree (that is the pre-freeze check, A58)."""
    if not isinstance(doc, dict):
        return ["GATE_TOOL.json is not an object"]
    problems = []
    for key, want in (("tool", "truth_gate"), ("tool_version", TOOL_VERSION), ("tag", TAG)):
        if doc.get(key) != want or not isinstance(doc.get(key), str):
            problems.append(f"{key} is {doc.get(key)!r}, expected {want!r}")
    if expected is None:
        problems.append("no expected tag identity is given")
    else:
        for key, want in zip(("tag_object_sha", "tag_object_type", "tag_commit"), expected):
            if doc.get(key) != want:
                problems.append(f"{key} is {doc.get(key)!r}, expected {want!r}")
    commit = doc.get("kapi_oss_commit")
    if not isinstance(commit, str) or not _HEX40.fullmatch(commit):
        problems.append("kapi_oss_commit is not 40 lower-case hexadecimal characters")
    for key in ("tag_check", "python"):
        if not isinstance(doc.get(key), str) or not doc.get(key).strip():
            problems.append(f"{key} is missing or not a non-empty string")
    cert_body = cert.get("body") if isinstance(cert, dict) else None
    if cert is not None and not (isinstance(cert_body, dict) and isinstance(cert_body.get("components"), list) and "verdict" in cert_body):
        problems.append("the certificate given for the comparison has no body with a verdict and components")
        cert_body = None
    entry = (doc.get("certificates") or {}).get(certificate_id) if isinstance(doc.get("certificates"), dict) else None
    if not isinstance(entry, dict):
        problems.append(f"certificates.{certificate_id} is missing")
    else:
        if entry.get("verdict") != "FALSIFIABLE":
            problems.append(f"the verdict is {entry.get('verdict')!r}, expected 'FALSIFIABLE'")
        if cert_body is not None and entry.get("verdict") != cert_body["verdict"]:
            problems.append(f"the verdict {entry.get('verdict')!r} differs from the certificate's {cert_body['verdict']!r}")
        if type(entry.get("verify_exit")) is not int or entry.get("verify_exit") != 0:
            problems.append(f"verify_exit is {entry.get('verify_exit')!r}, expected 0")
        recorded = entry.get("body_sha256")
        if not isinstance(recorded, str) or not _HEX64.fullmatch(recorded):
            problems.append("body_sha256 is not 64 lower-case hexadecimal characters")
        elif cert is not None and recorded != cert.get("body_sha256"):
            problems.append("body_sha256 differs from the certificate's")
        flags = entry.get("flags")
        if not (isinstance(flags, list) and all(isinstance(f, str) for f in flags) and flags == sorted(set(flags))):
            problems.append("flags is not a sorted list of distinct strings")
        elif cert_body is not None and flags != certificate_flags(cert):
            problems.append(f"flags {flags!r} differ from the union of the certificate's component flags {certificate_flags(cert)!r}")
    problems += _outside_problems(doc.get("outside_report"))
    problems += _files_problems(doc.get("files"))
    return problems
