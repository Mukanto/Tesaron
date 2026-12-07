"""Run the Truth_Gate (0.5.1) on the v0.6 gate study h1, or verify its certificate (PREREG_v0.6 section 6.3; Appendix A49).

    py -m audit.v06.gate.certify h1 [--cert-out PATH]                        # writes audit/v06/gate/h1.cert.json (100 samples per stream)
    py -m audit.v06.gate.certify h1 --verify [--tool-out PATH] [--cert-out PATH]   # re-runs the study and compares the certificate hash

NOT to be run before the author approves the certification (PREREG 6.3: the gate is certified on the code tree after the blind review's repairs, never
earlier). Part 3b writes and tests this driver on fixture studies only.

The driver is v0.5's (`audit.v05.gate.certify`) for the one v0.6 study, without the v0.2 base driver (which would pull 58 v0.2 modules into the validation
path): it loads `truth_gate` from the installed package if there is one, else from the checkout named by the environment variable TRUTH_GATE_DIR (default
E:/Claude Projects/kapi-oss), refuses to run unless the version lock of `audit.v06.gate.lock` passes (truth_gate/, kapi/ and protocol/ identical to tag
v0.5.1 and clean, and the tag's three identity checks equal to `lock.EXPECTED_TAG_IDENTITY`: object type `tag`, the tag object and the commit it peels to) and
records the checkout's commit and the tag's identity. Every module the study uses is imported before the gate's leak guard is armed (a module imported for
the first time under the guard would open its source file). No function of the gate modules imports anything.

`--cert-out PATH` writes the certificate (or, with --verify, reads it) at PATH instead of audit/v06/gate/h1.cert.json, so that a trial run touches nothing
under audit/. `h1 --verify` without --cert-out writes GATE_TOOL.json (or the path of --tool-out): the checkout commit and the tag identity, the
certificate's verdict, body hash and flags with the exit code of its verification, the SHA-256 of every file in audit/ and tesaron/
(`audit.prefreeze_check.gate_file_hashes`, which leaves out GATE_TOOL.json, quick certificates and caches), and the outside report
`one_component_reversed` (the OC scores of each plus sample replaced by 1 - s; 100 samples; the number of H1 rejections; outside the certificate, it
never changes the verdict).
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy  # noqa: F401

import audit.prefreeze_check as prefreeze  # noqa: F401
from audit.v06.gate import common as gate_common
from audit.v06.gate import lock

try:  # truth_gate 0.5.1 is the declared optional dependency
    from truth_gate import cli  # noqa: E402
except ModuleNotFoundError:  # not installed in this interpreter: use a checkout (nothing is installed or copied)
    sys.path.insert(0, os.environ.get("TRUTH_GATE_DIR", r"E:\Claude Projects\kapi-oss"))
    from truth_gate import cli  # noqa: E402

import truth_gate.checks  # noqa: E402,F401
import truth_gate.guard  # noqa: E402,F401
import truth_gate.sampling  # noqa: E402,F401
import truth_gate.study  # noqa: E402,F401
from truth_gate.sampling import stream_rng  # noqa: E402
from audit.v06.gate import h1_study  # noqa: E402  (after truth_gate: the study file imports it)

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
IDS = ("h1",)
STUDIES = {"h1": HERE / "h1_study.py"}
TAG = lock.TAG
TOOL_REL = "audit/v06/gate/GATE_TOOL.json"


def study_path(gid: str) -> Path:
    return STUDIES[gid]


def cert_path(gid: str) -> Path:
    return HERE / f"{gid}.cert.json"


def checkout_root() -> Path:
    return Path(cli.__file__).resolve().parent.parent


def check_checkout() -> tuple:
    """(checkout commit, (tag object, tag object type, peeled commit)) after the version lock of `audit.v06.gate.lock` (ValueError otherwise).
    These git calls run here, outside the guarded study run."""
    return lock.check_checkout(checkout_root(), TAG, lock.EXPECTED_TAG_IDENTITY)


def file_hashes() -> dict:
    """SHA-256 of every file in audit/ and tesaron/ (the definition of `audit.prefreeze_check.gate_file_hashes`: not caches, quick certificates or any
    GATE_TOOL.json)."""
    return prefreeze.gate_file_hashes(REPO)


def rewrite_lf(path: Path) -> bool:
    """Rewrite a file with LF line endings (bytes only; True if anything changed): truth_gate writes in text mode (CRLF on Windows); the body hash is over
    the canonical body, not over these bytes."""
    if not path.is_file():
        return False
    data = path.read_bytes()
    fixed = data.replace(b"\r\n", b"\n")
    if fixed != data:
        path.write_bytes(fixed)
    return fixed != data


def outside_report(structures=None, samples: int | None = None, base_seed: int | None = None) -> dict:
    """The outside report of PREREG 6.3 (D6): `one_component_reversed` over the plus samples regenerated with `stream_rng(base_seed, "world:plus", i)`."""
    budget = h1_study.STUDY.budget
    samples = budget.samples if samples is None else samples
    seed = budget.base_seed if base_seed is None else base_seed
    structures = gate_common.real_structures() if structures is None else structures
    return gate_common.outside_report(structures, samples, lambda i: stream_rng(seed, "world:plus", i))


def tool_payload(commit: str, identity: tuple, results: dict, outside: dict, cert_dir: Path | None = None) -> dict:
    """The content of GATE_TOOL.json: the checkout commit and the tag identity, the certificate's verdict, hash, flags and verify exit status, the outside
    report and the file table."""
    certs = {}
    for gid in IDS:
        doc = json.loads((cert_dir / f"{gid}.cert.json" if cert_dir else cert_path(gid)).read_text(encoding="utf-8"))
        certs[gid] = {
            "verdict": doc["body"]["verdict"],
            "body_sha256": doc["body_sha256"],
            "flags": lock.certificate_flags(doc),
            "verify_exit": results.get(gid),
        }
    return {
        "tool": "truth_gate",
        "tool_version": cli.TOOL_VERSION,
        "kapi_oss_commit": commit,
        "tag": TAG,
        "tag_object_sha": identity[0],
        "tag_object_type": identity[1],
        "tag_commit": identity[2],
        "tag_check": "truth_gate/, kapi/ and protocol/ identical to the tag and clean (no modified, staged or untracked file); "
                     "the tag object, its type and the commit it peels to equal the recorded identity",
        "python": sys.version,
        "certificates": certs,
        "outside_report": outside,
        "files": file_hashes(),
    }


def write_gate_tool(commit: str, identity: tuple, results: dict, outside: dict, out: Path | None = None, cert_dir: Path | None = None) -> Path:
    """Write GATE_TOOL.json (LF line endings on every machine) to `out`, default audit/v06/gate/GATE_TOOL.json."""
    out = Path(out) if out else HERE / "GATE_TOOL.json"
    payload = tool_payload(commit, identity, results, outside, cert_dir)
    with open(out, "w", encoding="utf-8", newline=chr(10)) as fh:
        fh.write(json.dumps(payload, indent=1, sort_keys=True) + chr(10))
    return out


def _take_option(argv: list, name: str):
    """Remove `name PATH` from argv and return PATH (None if absent); ValueError if PATH is missing."""
    if name not in argv:
        return None
    i = argv.index(name)
    if i + 1 >= len(argv):
        raise ValueError(f"{name} needs a path")
    path = Path(argv[i + 1])
    del argv[i:i + 2]
    return path


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    verify = "--verify" in argv
    try:
        tool_out = _take_option(argv, "--tool-out")
        cert_out = _take_option(argv, "--cert-out")
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 4
    ids = [a for a in argv if not a.startswith("--")]
    unknown_options = [a for a in argv if a.startswith("--") and a != "--verify"]
    if not ids or unknown_options:
        print(__doc__)
        return 4
    for gid in ids:  # the study ids are validated before anything starts git (the checkout check)
        if gid not in STUDIES:
            print(f"unknown study {gid!r}; known: {', '.join(STUDIES)}")
            return 4
    try:
        commit, identity = check_checkout()
    except ValueError as exc:
        print(f"refusing: {exc}", file=sys.stderr)
        return 4
    print(f"kapi-oss checkout commit {commit}; truth_gate/, kapi/ and protocol/ identical to tag {TAG} ({identity[0]}, a {identity[1]}, peeling to {identity[2]})")
    worst = 0
    exit_codes: dict = {}
    for gid in ids:
        t0 = time.perf_counter()
        target = cert_out or cert_path(gid)
        if verify:
            code = cli.main(["verify", str(target), str(study_path(gid))])
        else:
            code = cli.main(["check", str(study_path(gid)), "--out", str(target)])
            rewrite_lf(target)  # truth_gate writes in text mode (CRLF on Windows); the body hash is over the canonical body
        print(f"[{gid}] exit {code}, {time.perf_counter() - t0:.1f} s")
        exit_codes[gid] = code
        worst = max(worst, code)
    if verify and set(ids) == set(IDS) and cert_out is None:
        outside = outside_report()
        print(f"[h1] outside the certificate, one_component_reversed (OC reversed): H1 rejected in {outside['h1_rejections']} of {outside['samples']} samples")
        print(f"wrote {write_gate_tool(commit, identity, exit_codes, outside, tool_out)}")
    return worst


if __name__ == "__main__":
    sys.exit(main())
