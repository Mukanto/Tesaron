"""The freeze manifest of v0.8 (`studyrun.manifest` says what it holds).

    python -B freeze.py write     # writes prereg/v08/FREEZE_v0.8.json in the repository; refuses if it exists
    python -B freeze.py verify    # verifies it; prints one line, or names every difference

Both work only when `v08\\` lies inside the repository. `write` also refuses if byte code lies in the code folders, if
the code of v07 is not that of its manifest, or if a document is missing or holds a place to be filled.

Exit codes: 0 done, 1 `verify` found a difference, 2 refused.
"""

from __future__ import annotations

import argparse
import json
import sys

sys.dont_write_bytecode = True

from studyrun import manifest  # noqa: E402

from evaluation import study  # noqa: E402

OK, DIFFERS, REFUSED = 0, 1, 2
Refused = study.Refused


def write() -> int:
    manifest.check_inside_repository()
    if manifest.path().exists():
        raise Refused(f"the manifest exists already: {manifest.NAME}")
    caches = manifest.byte_code()
    if caches:
        raise Refused(f"byte code lies in the code folders: {caches[0]}")
    for name in manifest.DOCUMENTS:
        path = manifest.REPOSITORY / name
        if not path.is_file():
            raise Refused(f"a document is missing: {name}")
        text = path.read_bytes()
        if any(mark.encode("utf-8") in text for mark in manifest.UNFILLED):
            raise Refused(f"a document holds a place to be filled: {name}")
    differing = manifest.v07_differences()
    if differing:
        raise Refused(f"the code of v07 is not that of its manifest: {differing[0]}")
    data = study.to_bytes(manifest.manifest_of())
    manifest.path().parent.mkdir(parents=True, exist_ok=True)
    if not study.write_new(manifest.path(), data):
        raise Refused(f"the manifest exists already: {manifest.NAME}")
    print(f"{manifest.NAME} {manifest.sha256(data)}")
    return OK


def verify() -> int:
    manifest.check_inside_repository()
    if not manifest.path().is_file():
        raise Refused(f"no manifest: {manifest.NAME}")
    data = manifest.path().read_bytes()
    found = manifest.differences(data)
    if found:
        print("differs:\n" + "\n".join(found))
        return DIFFERS
    print(f"verified: {manifest.NAME} core {json.loads(data)['core_sha256']}")
    return OK


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="the freeze manifest")
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args(argv)
    try:
        return write() if args.command == "write" else verify()
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return REFUSED


if __name__ == "__main__":
    sys.exit(main())
