"""What a study run of v0.9 is made of, as it lies on disk, and its freeze manifest (after
`v08\\studyrun\\manifest.py`).

The manifest lists, with their SHA-256: every file of `v09\\` (the temporary folders of the tests and byte code left
out); of v07 every file of the packages `worldgen` and `evaluation` and the two drivers `araclar/kosu.py` and
`araclar/kapi.py`, of v08 the files of `V08_FILES`, all of them with the hashes of the manifests of v0.7 and v0.8 where
those list them (`araclar/kapi.py`, which the gate loads, is in neither); every `*.py` of `audit` and `tesaron`; the
core hash over all of these; the seven documents and the pinned versions. It holds no date, no absolute path and no
name. A manifest is made only for a gate that passed with the code that lies there now.

`V09` is the folder that is listed and `REPOSITORY` the frozen repository; a manifest is written, verified and used for
a study run only when the one lies in the other.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import locate

from evaluation import study  # noqa: E402

_first = sys.path[0]
from araclar import kosu  # noqa: E402  (the frozen driver of v0.7)

if sys.path[0] != _first:  # it puts v07 in front, where its `second` would hide that of v09
    del sys.path[0]

from course import gatefile  # noqa: E402

__all__ = ["DOCUMENTS", "GATE", "NAME", "REPOSITORY", "V07_FILES", "V07_PACKAGES", "V08_FILES", "V09", "byte_code",
           "check_inside_repository", "code_hashes", "differences", "earlier_differences", "frozen_hashes",
           "gate_differences", "kosu", "manifest_of", "path", "sha256"]

V09 = Path(__file__).resolve().parents[1]
REPOSITORY = locate.REPOSITORY
NAME = "prereg/v09/FREEZE_v0.9.json"
V07_MANIFEST = "prereg/v07/FREEZE_v0.7.json"
V08_MANIFEST = "prereg/v08/FREEZE_v0.8.json"
V07_PACKAGES = ("worldgen", "evaluation")
V07_FILES = ("araclar/kosu.py", "araclar/kapi.py")
V08_FILES = ("paths.py", "find_copies.py", "claims/__init__.py", "claims/values.py", "counting/__init__.py",
             "counting/checks.py", "counting/learn.py", "counting/plain.py", "counting/weighted.py",
             "studyrun/__init__.py", "studyrun/schedule.py")
NOT_IN_EARLIER = ("v07/araclar/kapi.py",)  # listed by neither of the two earlier manifests
GATE = "prereg/v09/evidence/GATE.json"
DOCUMENTS = ("prereg/PREREG_v0.9.md", "prereg/v09/ESTIMATOR_S16F.md", "prereg/v09/ESTIMATORS.md",
             "prereg/v09/WORLD_SUPPLEMENT.md", "prereg/v08/ESTIMATORS.md", "prereg/v07/WORLD_SPEC.md", GATE)
PURPOSE = "TESARON v0.9 study run"
TEMPORARY_PREFIX = "_tmp_"  # the folders the tests make
UNFILLED = ("⟨", "⟩")  # the brackets of a place that is still to be filled

Refused = study.Refused


def path() -> Path:
    return REPOSITORY / NAME


def check_inside_repository() -> None:
    """The listed code is the folder `v09` of the repository, and `audit` and `tesaron` are those of that repository."""
    if V09.resolve() != (REPOSITORY / "v09").resolve():
        raise Refused("v09 does not lie inside the repository")
    if Path(kosu.adapter.FROZEN_REPOSITORY).resolve() != REPOSITORY.resolve():
        raise Refused("the packages audit and tesaron are those of another place")


# ------------------------------------------------------------------------------------------------ what is on disk
def _files(folder: Path) -> list:
    """Every file under `folder`, without byte code and without temporary folders."""
    return sorted(p for p in folder.rglob("*")
                  if p.is_file() and not any(part == "__pycache__" or part.startswith(TEMPORARY_PREFIX)
                                             for part in p.relative_to(folder).parts))


def v07_hashes() -> dict:
    """{"v07/...": SHA-256} of the two packages of v07 and of the two drivers."""
    root = REPOSITORY / "v07"
    files = []
    for package in V07_PACKAGES:
        found = _files(root / package)
        if not found:
            raise Refused(f"the package of v07 is not there: {package}")
        files += found
    files += [root / name for name in V07_FILES if (root / name).is_file()]
    return {f"v07/{p.relative_to(root).as_posix()}": kosu._sha256(p) for p in files}


def v08_hashes() -> dict:
    """{"v08/...": SHA-256} of the files of v08 that v0.9 loads."""
    root = REPOSITORY / "v08"
    return {f"v08/{name}": kosu._sha256(root / name) for name in V08_FILES if (root / name).is_file()}


def v09_hashes() -> dict:
    return {f"v09/{p.relative_to(V09).as_posix()}": kosu._sha256(p) for p in _files(V09)}


def code_hashes() -> dict:
    """{"v07/...", "v08/..." and "v09/...": SHA-256} of the code."""
    return {**v07_hashes(), **v08_hashes(), **v09_hashes()}


def frozen_hashes() -> dict:
    """{"audit/..." and "tesaron/...": SHA-256}."""
    return kosu.frozen_hashes()


def byte_code() -> list:
    """The byte code that lies in the code folders."""
    found = []
    for folder in (V09, REPOSITORY / "v07", REPOSITORY / "v08",
                   *(REPOSITORY / package for package in kosu.FROZEN_PACKAGES)):
        found += [p for p in folder.rglob("*")
                  if (p.name == "__pycache__" or p.suffix == ".pyc")
                  and not any(part.startswith(TEMPORARY_PREFIX) for part in p.relative_to(folder).parts)]
    return sorted(found)


# ------------------------------------------------------------------------------------------------ the earlier freezes
def _earlier(version: str, name: str, prefix: str) -> dict | str:
    """{"v07/...": SHA-256} of what the earlier manifest `name` lists of v07 and v08; a message if it cannot be read.
    The manifest of v0.7 names the files of v07 without a folder (`prefix`)."""
    try:
        listed = json.loads((REPOSITORY / name).read_bytes())["files"]
        return {prefix + key: digest for key, digest in listed.items() if (prefix + key).startswith(("v07/", "v08/"))}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return f"{version} freeze: cannot be read: {name}"


def earlier_differences() -> list:
    """In what the code of v07 and of v08 is not that of the manifests of v0.7 and v0.8."""
    now = {**v07_hashes(), **v08_hashes()}
    out = []
    for version, manifest_name, prefix, roots in (
            ("v07", V07_MANIFEST, "v07/", [f"v07/{p}/" for p in V07_PACKAGES] + ["v07/araclar/kosu.py"]),
            ("v08", V08_MANIFEST, "", [f"v07/{p}/" for p in V07_PACKAGES] + ["v07/araclar/kosu.py"]
             + [f"v08/{name}" for name in V08_FILES])):
        then = _earlier(version, manifest_name, prefix)
        if isinstance(then, str):
            out.append(then)
            continue
        wanted = {name for name in {*now, *then} if name.startswith(tuple(roots)) and name not in NOT_IN_EARLIER
                  and (version == "v08" or name.startswith("v07/"))}
        for name in sorted(wanted):
            if name not in then:
                out.append(f"{version} freeze: extra, not listed: {name}")
            elif name not in now:
                out.append(f"{version} freeze: listed, not there: {name}")
            elif now[name] != then[name]:
                out.append(f"{version} freeze: changed: {name}")
    for name in (*(f"v07/{n}" for n in V07_FILES), *(f"v08/{n}" for n in V08_FILES)):
        if name not in now:
            out.append(f"the file is not there: {name}")
    return out


def gate_differences() -> list:
    """In what the result of the gate does not let a study run with what lies there now."""
    if not (REPOSITORY / GATE).is_file():
        return [f"gate: no result: {GATE}"]
    return gatefile.problems((REPOSITORY / GATE).read_bytes(), {**code_hashes(), **frozen_hashes()})


# ------------------------------------------------------------------------------------------------ the manifest
def manifest_of() -> dict:
    """The manifest of what is on disk now; a document that is not there is not listed."""
    files, frozen = code_hashes(), frozen_hashes()
    documents = {name: kosu._sha256(REPOSITORY / name) for name in DOCUMENTS if (REPOSITORY / name).is_file()}
    return {"purpose": PURPOSE, "files": files, "frozen": frozen, "core_sha256": kosu.core_hash(files, frozen),
            "documents": documents, "versions": {"python": kosu.PYTHON_VERSION, "numpy": kosu.NUMPY_VERSION}}


def differences(data: bytes) -> list:
    """Everything in which the manifest `data` is not that of what is on disk. Names only, never a content."""
    now = manifest_of()
    found = [f"documents: missing: {name}" for name in DOCUMENTS if name not in now["documents"]]
    try:
        then = json.loads(data)
    except ValueError:
        then = None
    if not isinstance(then, dict):
        return [*found, "the manifest is not a JSON object"]
    for key in sorted(set(now) | set(then)):
        if key not in then:
            found.append(f"{key}: not in the manifest")
        elif key not in now:
            found.append(f"{key}: not a field of a manifest")
        elif isinstance(now[key], dict) and isinstance(then[key], dict):
            for name in sorted(set(now[key]) | set(then[key])):
                if name not in then[key]:
                    found.append(f"{key}: extra, not listed: {name}")
                elif name not in now[key]:
                    found.append(f"{key}: listed, not there: {name}")
                elif now[key][name] != then[key][name]:
                    found.append(f"{key}: changed: {name}")
        elif now[key] != then[key]:
            found.append(f"{key}: differs")
    found += earlier_differences()
    found += gate_differences()
    if kosu.versions() != now["versions"]:
        found.append("versions: this interpreter is not the pinned one")
    if not found and data != study.to_bytes(now):
        found.append("the manifest is not in its written form")
    return found


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
