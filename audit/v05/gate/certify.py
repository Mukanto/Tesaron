"""Run the Truth_Gate (0.5.1) on the v0.5 gate study t2, or verify its certificate (PREREG_v0.5 section 6.3).

    py -m audit.v05.gate.certify t2 [--quick] [--cert-out PATH]      # writes audit/v05/gate/t2.cert.json (full: 100 samples per stream)
    py -m audit.v05.gate.certify t2 --verify [--tool-out PATH] [--cert-out PATH]   # re-runs the study and compares the certificate hash

The driver is v0.2's and v0.3's (`audit.gate.certify`) with the one v0.5 study: it loads `truth_gate` from the local kapi-oss checkout
(the environment variable TRUTH_GATE_DIR, default E:/Claude Projects/kapi-oss), refuses to run unless truth_gate/, kapi/ and
protocol/ are identical to tag v0.5.1 and clean (no modified, staged or untracked file), and records the checkout's commit. Every
module the study uses is imported before the gate's leak guard is armed.

`--cert-out PATH` writes the certificate (or, with --verify, reads it) at PATH instead of audit/v05/gate/t2.cert.json, so that a
trial run touches nothing under audit/. `t2 --verify` without --quick and without --cert-out (just before the freeze, PREREG section 8
step 6) writes GATE_TOOL.json: the kapi-oss commit, the certificate's verdict and body hash with the exit code of its verification,
and the SHA-256 of every file in audit/ and tesaron/. Only the default location, audit/v05/gate/GATE_TOOL.json, is read by the
pre-freeze check; --tool-out is for trial runs.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

# Everything the study uses, imported before the guard is armed (v0.2's list, and the v0.5 modules).
import audit.gate.certify as base  # noqa: F401  (imports the v0.2 modules, truth_gate and the checkout path)
import audit.checks  # noqa: F401
import audit.aggregate  # noqa: F401
import audit.v03.seeds  # noqa: F401
import audit.v03.worlds  # noqa: F401
import audit.v03.worldset  # noqa: F401
import audit.v04.diagnosis  # noqa: F401
import audit.v04.prestudy  # noqa: F401
import audit.v05.estimator  # noqa: F401
import audit.v05.statements  # noqa: F401
import audit.v05.t2  # noqa: F401
import audit.v05.worlds  # noqa: F401
import audit.v05.runner.arms  # noqa: F401
import audit.v05.runner.pipeline  # noqa: F401
import audit.v05.runner.twin  # noqa: F401
import audit.v05.runner.variants  # noqa: F401
import audit.v05.gate.common  # noqa: F401
import fractions  # noqa: F401
import tesaron.belnap  # noqa: F401
import tesaron.enums  # noqa: F401
import tesaron.worlds  # noqa: F401
from audit.v05.gate import common as gate_common  # noqa: E402
from audit.v05.gate import t2_study  # noqa: F401,E402

cli = base.cli
HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
IDS = ("t2",)
TAG = base.TAG
TOOL_REL = "audit/v05/gate/GATE_TOOL.json"


def study_path(gid: str) -> Path:
    return HERE / f"{gid}_study.py"


def cert_path(gid: str) -> Path:
    return HERE / f"{gid}.cert.json"


def check_checkout() -> str:
    """The kapi-oss commit, after refusing (ValueError) a checkout whose truth_gate/, kapi/ or protocol/ differ from tag
    v0.5.1 or hold a modified, staged or untracked file (the check of v0.2's driver)."""
    return base.check_checkout()


def file_hashes() -> dict:
    """SHA-256 of every file in audit/ and tesaron/ (not caches, quick certificates or any GATE_TOOL.json): the definition of
    audit.prefreeze_check.gate_file_hashes, which the pre-freeze check uses to compare."""
    from audit.prefreeze_check import gate_file_hashes

    return gate_file_hashes(REPO)


def tool_payload(commit: str, results: dict, counts: dict | None = None, cert_dir: Path | None = None) -> dict:
    """The content of GATE_TOOL.json: the certificate's verdict and hash, the checkout commit and the file table."""
    certs = {}
    for gid in IDS:
        doc = json.loads((cert_dir / f"{gid}.cert.json" if cert_dir else cert_path(gid)).read_text(encoding="utf-8"))
        certs[gid] = {
            "verdict": doc["body"]["verdict"],
            "body_sha256": doc["body_sha256"],
            "flags": sorted({f for c in doc["body"]["components"] for f in c["flags"]}),
            "verify_exit": results.get(gid),
        }
    return {
        "tool": "truth_gate",
        "tool_version": cli.TOOL_VERSION,
        "kapi_oss_commit": commit,
        "tag": TAG,
        "tag_check": "truth_gate/, kapi/ and protocol/ identical to the tag and clean (no modified, staged or untracked file)",
        "python": sys.version,
        "t2_plus_world_draws": counts,
        "certificates": certs,
        "files": file_hashes(),
    }


def write_gate_tool(commit: str, results: dict, out: Path | None = None, counts: dict | None = None,
                    cert_dir: Path | None = None) -> Path:
    """Write GATE_TOOL.json (LF line endings on every machine) to `out`, default audit/v05/gate/GATE_TOOL.json."""
    out = Path(out) if out else HERE / "GATE_TOOL.json"
    payload = tool_payload(commit, results, counts, cert_dir)
    with open(out, "w", encoding="utf-8", newline=chr(10)) as fh:
        fh.write(json.dumps(payload, indent=1, sort_keys=True) + chr(10))
    return out


def _take_option(argv: list, name: str):
    """Remove `name PATH` from argv and return PATH (None if absent); raises ValueError if PATH is missing."""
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
    quick = "--quick" in argv
    verify = "--verify" in argv
    try:
        tool_out = _take_option(argv, "--tool-out")
        cert_out = _take_option(argv, "--cert-out")
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 4
    ids = [a for a in argv if not a.startswith("--")]
    if not ids:
        print(__doc__)
        return 4
    for gid in ids:  # the study ids are validated before anything starts git (the checkout check)
        if gid != "all" and gid not in IDS:
            print(f"unknown study {gid!r}; known: {', '.join(IDS)}")
            return 4
    if "all" in ids and ids != ["all"]:
        print("'all' stands alone")
        return 4
    try:
        commit = check_checkout()
    except ValueError as exc:
        print(f"refusing: {exc}", file=sys.stderr)
        return 4
    print(f"kapi-oss checkout commit {commit}; truth_gate/, kapi/ and protocol/ identical to tag {TAG}")
    if ids == ["all"]:
        ids = list(IDS)
    worst = 0
    exit_codes: dict = {}
    counts = None
    for gid in ids:
        t0 = time.perf_counter()
        gate_common.reset_counts()
        target = cert_out or cert_path(gid)
        if verify:
            code = cli.main(["verify", str(target), str(study_path(gid))])
        else:
            out = target if (cert_out or not quick) else HERE / f"{gid}.quick.cert.json"
            code = cli.main(["check", str(study_path(gid)), "--out", str(out)] + (["--quick"] if quick else []))
            base.rewrite_lf(out)  # truth_gate writes in text mode (CRLF on Windows); the body hash is over the canonical body
        print(f"[{gid}] exit {code}, {time.perf_counter() - t0:.1f} s")
        counts = dict(gate_common.COUNTS)  # definedness only: how many draws the plus world skipped as undefined
        print(f"[{gid}] plus-world draws over all streams: {counts['accepted']} worlds taken, "
              f"{counts['skipped_undefined']} skipped as undefined")
        exit_codes[gid] = code
        worst = max(worst, code)
    if verify and set(ids) == set(IDS) and not quick and cert_out is None:
        print(f"wrote {write_gate_tool(commit, exit_codes, tool_out, counts)}")
    return worst


if __name__ == "__main__":
    sys.exit(main())
