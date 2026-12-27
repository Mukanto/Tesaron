"""The freeze manifest of v0.7 (pre-registration section 8, step 1): what the study run is made of, as it lies here.

    python -B araclar/dondur.py yaz       # writes ../prereg/v07/FREEZE_v0.7.json; refuses if it exists
    python -B araclar/dondur.py dogrula   # verifies it; prints one line, or names every difference

The manifest is that of the permit (`evaluation.seal`, `kosu.permit_and_core`): every file of the code and every module
of the packages `audit` and `tesaron` with its SHA-256, the core hash of both, the two documents and the pinned
versions. It holds no date, no absolute path and no name. `audit` and `tesaron` are those of the repository this file
stands in, whatever the default of `worldgen.adapter` is: TESARON_FROZEN is set before the import, and another place
named there is refused.

Exit codes: 0 done, 1 `dogrula` found a difference, 2 refused.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = Path(__file__).resolve().parents[2]
MANIFEST = REPOSITORY / "prereg" / "v07" / "FREEZE_v0.7.json"
DOCUMENTS = ("prereg/PREREG_v0.7.md", "prereg/v07/WORLD_SPEC.md")
UNFILLED = ("⟨", "⟩")  # the brackets of a place that is still to be filled
OK, DIFFERS, REFUSED = 0, 1, 2


class Elsewhere(RuntimeError):
    """The packages `audit` and `tesaron` would not be those of this repository."""


def _driver():
    """`araclar.kosu`, with the packages `audit` and `tesaron` of this repository."""
    named = os.environ.setdefault("TESARON_FROZEN", str(REPOSITORY))
    if not named or Path(named).resolve() != REPOSITORY:
        raise Elsewhere("TESARON_FROZEN names another place than the repository of this file")
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from araclar import kosu

    if Path(kosu.adapter.FROZEN_REPOSITORY).resolve() != REPOSITORY:  # the adapter was imported before
        raise Elsewhere("the packages are already those of another place")
    kosu.check_loaded_modules()
    return kosu


def manifest_of(kosu) -> dict:
    """The manifest of what is on disk now; a document that is not there is not listed."""
    files, frozen = kosu.code_hashes(), kosu.frozen_hashes()
    documents = {name: kosu._sha256(REPOSITORY / name) for name in DOCUMENTS if (REPOSITORY / name).is_file()}
    return {"purpose": kosu.seal.PURPOSE, "namespace": kosu.seal.NAMESPACE, "files": files, "frozen": frozen,
            "core_sha256": kosu.core_hash(files, frozen), "documents": documents,
            "versions": {"python": kosu.PYTHON_VERSION, "numpy": kosu.NUMPY_VERSION}}


def yaz(kosu) -> int:
    if MANIFEST.exists():
        raise kosu.Refused(f"the manifest exists already: {MANIFEST}")
    caches = sorted(ROOT.rglob("__pycache__"))
    if caches:
        raise kosu.Refused(f"byte code lies in the code folder: {caches[0]}")
    for name in DOCUMENTS:
        path = REPOSITORY / name
        if not path.is_file():
            raise kosu.Refused(f"a document is missing: {name}")
        text = path.read_bytes()
        if any(mark.encode("utf-8") in text for mark in UNFILLED):
            raise kosu.Refused(f"a document holds a place to be filled: {name}")
    data = kosu.study.to_bytes(manifest_of(kosu))
    if not kosu.study.write_new(MANIFEST, data):
        raise kosu.Refused(f"the manifest exists already: {MANIFEST}")
    print(f"{MANIFEST} {kosu._sha256(MANIFEST)}")
    return OK


def differences(kosu, data: bytes) -> list:
    """Everything in which the manifest `data` is not that of what is on disk."""
    now = manifest_of(kosu)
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
    try:
        _, core = kosu.permit_and_core(MANIFEST)
    except kosu.Refused as error:
        found.append(f"the driver refuses the manifest: {error}")
    else:
        if core != now["core_sha256"]:
            found.append("the driver gives another core hash")
    if not found and data != kosu.study.to_bytes(now):
        found.append("the manifest is not in its written form")
    return found


def dogrula(kosu) -> int:
    if not MANIFEST.is_file():
        raise kosu.Refused(f"no manifest: {MANIFEST}")
    data = MANIFEST.read_bytes()
    found = differences(kosu, data)
    if found:
        print("differs:\n" + "\n".join(found))
        return DIFFERS
    print(f"verified: {MANIFEST.relative_to(REPOSITORY).as_posix()} core {json.loads(data)['core_sha256']}")
    return OK


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="the freeze manifest")
    parser.add_argument("command", choices=("yaz", "dogrula"))
    args = parser.parse_args(argv)
    try:
        kosu = _driver()
    except RuntimeError as error:  # Elsewhere, or kosu.Refused
        print(f"refused: {error}", file=sys.stderr)
        return REFUSED
    try:
        return yaz(kosu) if args.command == "yaz" else dogrula(kosu)
    except kosu.Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return REFUSED


if __name__ == "__main__":
    sys.exit(main())
