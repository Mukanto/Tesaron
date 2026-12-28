"""Finds the files that hold a secret, without showing it.

    python -B find_copies.py --secret FILE --in PATH [PATH ...]

The secret is read from the file (at most one line end after it). It is looked for in every file under the paths as
ASCII and in UTF-16 (little and big endian), in upper, lower or mixed case. Printed are the names of the files that hold
it, the names of what could not be read and the number of files read; never the secret, a part of it or a line that
holds it. A name that holds the secret is not shown either. The secret file itself is not reported. Packed contents
(archives, compressed objects of a version control) are not unpacked.

Exit codes: 0 no copy found and everything read, 1 copies found, 2 refused, 3 no copy found but something not read.
"""

from __future__ import annotations

import argparse
import os
import stat
import sys
from pathlib import Path

NONE, FOUND, REFUSED, UNREAD = 0, 1, 2, 3
MIN_LENGTH = 16  # a shorter text would be found by chance
CHUNK = 1 << 20
HIDDEN = "(a name that holds the secret is not shown)"


class Refused(RuntimeError):
    """The message holds nothing of the secret."""


def read_secret(path: Path) -> str:
    if not path.is_file():
        raise Refused("there is no secret file at the path given")
    text = path.read_bytes().decode("ascii", errors="replace")
    for end in ("\r\n", "\n"):
        if text.endswith(end):
            text = text[:-len(end)]
            break
    if len(text) < MIN_LENGTH or not all("!" <= c <= "~" for c in text):
        raise Refused(f"a secret is at least {MIN_LENGTH} printable ASCII characters without a space")
    return text


def needles(secret: str) -> tuple:
    """What is looked for in the lower-cased bytes of a file."""
    lower = secret.lower()
    return lower.encode("ascii"), lower.encode("utf-16-le"), lower.encode("utf-16-be")


def holds(path, wanted: tuple) -> bool:
    keep = max(len(n) for n in wanted) - 1  # so that a copy across two chunks is found
    tail = b""
    with open(path, "rb") as handle:
        while chunk := handle.read(CHUNK):
            data = tail + chunk.lower()  # only the ASCII letters change
            if any(n in data for n in wanted):
                return True
            tail = data[-keep:]
    return False


def scan(paths, wanted: tuple, own: Path) -> tuple:
    """(files that hold the secret, names that could not be read, number of files read)."""
    found, unread, count = [], [], 0

    def one(name: str):
        nonlocal count
        try:
            if os.path.samefile(name, own):
                return
            if not stat.S_ISREG(os.stat(name).st_mode):
                unread.append(name)
                return
            if holds(name, wanted):
                found.append(name)
        except OSError:
            unread.append(name)
            return
        count += 1

    def failed(error: OSError):
        unread.append(str(error.filename))

    for path in paths:
        if os.path.isdir(path):
            for folder, folders, files in os.walk(path, onerror=failed):
                folders.sort()
                unread.extend(os.path.join(folder, d) for d in folders if os.path.islink(os.path.join(folder, d)))
                for name in sorted(files):
                    one(os.path.join(folder, name))
        else:
            one(os.fspath(path))
    return found, unread, count


class _Parser(argparse.ArgumentParser):
    def error(self, message):  # the message of argparse repeats arguments, and the secret must never be printed
        print("refused: the command line is not understood (see --help)", file=sys.stderr)
        sys.exit(REFUSED)


def main(argv=None) -> int:
    parser = _Parser(description="find copies of a secret", allow_abbrev=False)
    parser.add_argument("--secret", type=Path, required=True, metavar="FILE")
    parser.add_argument("--in", dest="paths", nargs="+", required=True, metavar="PATH")
    args = parser.parse_args(argv)
    try:
        secret = read_secret(args.secret)
        found, unread, count = scan(args.paths, needles(secret), args.secret)
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return REFUSED
    except Exception as error:  # no message and no traceback: they could hold the secret
        print(f"error: {type(error).__name__}", file=sys.stderr)
        return REFUSED

    def shown(name: str) -> str:
        if secret.lower() in name.lower():
            return HIDDEN
        return name.encode("utf-8", "backslashreplace").decode("utf-8")

    for name in found:
        print(f"holds the secret: {shown(name)}")
    for name in unread:
        print(f"not read: {shown(name)}")
    print(f"files read: {count}; with the secret: {len(found)}; not read: {len(unread)}")
    return FOUND if found else UNREAD if unread else NONE


if __name__ == "__main__":
    sys.exit(main())
