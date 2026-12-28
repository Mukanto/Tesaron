"""What a study run of v0.8 is made of, as it lies on disk, and its freeze manifest (after `v07\\araclar\\dondur.py`).

The manifest lists, with their SHA-256: every file of `v08\\` (the temporary folders of the tests and byte code left
out); every file of the packages `worldgen`, `evaluation` and `second` of v07 and the driver of v0.7, of which this
package imports helpers, all with the hashes of the manifest of v0.7; every `*.py` of `audit` and `tesaron`; the core
hash over all of these; the three documents and the pinned versions. It holds no date, no absolute path and no name.

`V08` is the folder that is listed and `REPOSITORY` the frozen repository; a manifest is written, verified and used for
a study run only when the one lies in the other.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import paths

from evaluation import study  # noqa: E402

_first = sys.path[0]
from araclar import kosu  # noqa: E402  (the frozen driver of v0.7)

if sys.path[0] != _first:  # it puts v07 in front, where its `tests` would hide those of v08
    del sys.path[0]

__all__ = ["DOCUMENTS", "NAME", "REPOSITORY", "V08", "byte_code", "check_inside_repository", "code_hashes",
           "differences", "frozen_hashes", "kosu", "manifest_of", "path", "v07_differences"]

V08 = Path(__file__).resolve().parents[1]
REPOSITORY = paths.REPOSITORY
NAME = "prereg/v08/FREEZE_v0.8.json"
V07_MANIFEST = "prereg/v07/FREEZE_v0.7.json"
V07_PACKAGES = ("worldgen", "evaluation", "second")
V07_DRIVER = "araclar/kosu.py"
DOCUMENTS = ("prereg/PREREG_v0.8.md", "prereg/v08/ESTIMATORS.md", "prereg/v07/WORLD_SPEC.md")
PURPOSE = "TESARON v0.8 study run"
TEMPORARY_PREFIX = "_tmp_"  # the folders the tests make inside v08
UNFILLED = ("⟨", "⟩")  # the brackets of a place that is still to be filled

Refused = study.Refused


def path() -> Path:
    return REPOSITORY / NAME


def check_inside_repository() -> None:
    """The listed code is the folder `v08` of the repository, and `audit` and `tesaron` are those of that repository."""
    if V08.resolve() != (REPOSITORY / "v08").resolve():
        raise Refused("v08 does not lie inside the repository")
    if Path(kosu.adapter.FROZEN_REPOSITORY).resolve() != REPOSITORY.resolve():
        raise Refused("the packages audit and tesaron are those of another place")


# ------------------------------------------------------------------------------------------------ what is on disk
def _files(folder: Path) -> list:
    """Every file under `folder`, without byte code and without temporary folders."""
    return sorted(p for p in folder.rglob("*")
                  if p.is_file() and not any(part == "__pycache__" or part.startswith(TEMPORARY_PREFIX)
                                             for part in p.relative_to(folder).parts))


def v07_hashes() -> dict:
    """{"v07/...": SHA-256} of the three packages of v07 and of its driver."""
    root = REPOSITORY / "v07"
    files = []
    for package in V07_PACKAGES:
        found = _files(root / package)
        if not found:
            raise Refused(f"the package of v07 is not there: {package}")
        files += found
    if (root / V07_DRIVER).is_file():
        files.append(root / V07_DRIVER)
    return {f"v07/{p.relative_to(root).as_posix()}": kosu._sha256(p) for p in files}


def code_hashes() -> dict:
    """{"v07/..." and "v08/...": SHA-256} of the code."""
    return {**v07_hashes(), **{f"v08/{p.relative_to(V08).as_posix()}": kosu._sha256(p) for p in _files(V08)}}


def frozen_hashes() -> dict:
    """{"audit/..." and "tesaron/...": SHA-256}."""
    return kosu.frozen_hashes()


def byte_code() -> list:
    """The byte code that lies in the code folders."""
    found = []
    for folder in (V08, REPOSITORY / "v07", *(REPOSITORY / package for package in kosu.FROZEN_PACKAGES)):
        found += [p for p in folder.rglob("*")
                  if (p.name == "__pycache__" or p.suffix == ".pyc")
                  and not any(part.startswith(TEMPORARY_PREFIX) for part in p.relative_to(folder).parts)]
    return sorted(found)


def v07_differences() -> list:
    """In what the code of v07 is not that of the manifest of v0.7."""
    try:
        listed = json.loads((REPOSITORY / V07_MANIFEST).read_bytes())["files"]
        then = {name: digest for name, digest in listed.items()
                if name.partition("/")[0] in V07_PACKAGES or name == V07_DRIVER}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return [f"v07 freeze: cannot be read: {V07_MANIFEST}"]
    now = {name.removeprefix("v07/"): digest for name, digest in v07_hashes().items()}
    found = []
    for name in sorted(set(now) | set(then)):
        if name not in then:
            found.append(f"v07 freeze: extra, not listed: v07/{name}")
        elif name not in now:
            found.append(f"v07 freeze: listed, not there: v07/{name}")
        elif now[name] != then[name]:
            found.append(f"v07 freeze: changed: v07/{name}")
    return found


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
    found += v07_differences()
    if kosu.versions() != now["versions"]:
        found.append("versions: this interpreter is not the pinned one")
    if not found and data != study.to_bytes(now):
        found.append("the manifest is not in its written form")
    return found


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
