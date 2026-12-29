"""`find_copies.py` (the tool of v0.8, loaded by its path): planted copies are all found, nothing of the secret is
shown."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

from study_common import V09, call, patch, temporary

import find_copies

import locate

SECRET = "0f1e2d3c4b5a6978" * 4  # invented
MIXED = "".join(c.upper() if i % 3 == 0 else c for i, c in enumerate(SECRET))
TOOL = find_copies.tool


class Find(unittest.TestCase):
    def setUp(self):
        self.folder = temporary(self.addCleanup)
        self.secret = self.folder / "secret.txt"
        self.secret.write_bytes((SECRET + "\n").encode())
        self.tree = self.folder / "tree"
        (self.tree / "deep" / "er").mkdir(parents=True)

    def plant(self, name: str, data: bytes) -> Path:
        path = self.tree / name
        path.write_bytes(data)
        return path

    def command(self, expected: int, *argv) -> str:
        code, out, err = call(find_copies.main, *argv)
        self.assertEqual(code, expected, out + err)
        text = (out + err).lower()
        for start in range(len(SECRET) - 7):
            self.assertNotIn(SECRET[start:start + 8], text)
        return out + err

    def held(self, printed: str) -> list:
        return sorted(line.partition(": ")[2] for line in printed.splitlines() if line.startswith("holds the secret"))

    def test_it_is_the_tool_of_v08(self):
        self.assertEqual(Path(TOOL.__file__).resolve(), (locate.REPOSITORY / "v08" / "find_copies.py").resolve())
        self.assertIs(find_copies.main, TOOL.main)

    def test_every_form(self):
        planted = [
            self.plant("lower.txt", b"the salt is " + SECRET.encode() + b" indeed\n"),
            self.plant("upper.txt", SECRET.upper().encode()),
            self.plant("mixed.json", b'{"salt": "' + MIXED.encode() + b'"}'),
            self.plant("deep/little.bin", b"\xff\xfe" + SECRET.encode("utf-16-le")),
            self.plant("deep/big.bin", SECRET.upper().encode("utf-16-be")),
            self.plant("deep/er/odd.bin", b"x" + SECRET.encode("utf-16-le") + b"y"),
        ]
        self.plant("part.txt", SECRET[:-1].encode())
        self.plant("broken.txt", (SECRET[:20] + "\n" + SECRET[20:]).encode())
        self.plant("empty", b"")
        printed = self.command(1, "--secret", self.secret, "--in", self.tree)
        self.assertEqual(self.held(printed), sorted(map(str, planted)))
        self.assertIn(f"files read: 9; with the secret: {len(planted)}; not read: 0", printed)

    def test_across_two_chunks(self):
        patch(self, TOOL, "CHUNK", 50)
        wanted = TOOL.needles(SECRET)
        for offset in range(0, 120, 7):
            path = self.plant("one", b"." * offset + SECRET.encode("utf-16-le"))
            self.assertTrue(TOOL.holds(path, wanted), offset)
        self.assertFalse(TOOL.holds(self.plant("one", b"." * 500), wanted))

    def test_its_own_input_is_not_reported_and_files_may_be_named(self):
        own = self.tree / "salt.txt"
        own.write_bytes((SECRET + "\r\n").encode())
        other = self.plant("other", SECRET.encode())
        printed = self.command(1, "--secret", own, "--in", self.tree)
        self.assertEqual(self.held(printed), [str(other)])
        self.assertIn("files read: 1;", printed)
        printed = self.command(1, "--secret", self.secret, "--in", other, own)
        self.assertIn("files read: 2; with the secret: 2", printed)

    def test_none(self):
        self.plant("clean", b"nothing here")
        self.assertIn("files read: 1; with the secret: 0; not read: 0",
                      self.command(0, "--secret", self.secret, "--in", self.tree))

    def test_a_name_that_holds_the_secret_is_not_shown(self):
        self.plant(f"copy_{SECRET.upper()}.txt", SECRET.encode())
        printed = self.command(1, "--secret", self.secret, "--in", self.tree)
        self.assertEqual(self.held(printed), [TOOL.HIDDEN])

    def test_what_cannot_be_read_is_named(self):
        locked = self.plant("locked", SECRET.encode())
        real = TOOL.holds

        def holds(path, wanted):
            if Path(path).name == "locked":
                raise PermissionError(13, "denied " + SECRET)
            return real(path, wanted)

        patch(self, TOOL, "holds", holds)
        missing = self.folder / "nothing_there"
        printed = self.command(3, "--secret", self.secret, "--in", self.tree, missing)
        self.assertIn(f"not read: {locked}", printed)
        self.assertIn(f"not read: {missing}", printed)
        self.assertIn("files read: 0; with the secret: 0; not read: 2", printed)
        self.plant("found", SECRET.encode())
        self.command(1, "--secret", self.secret, "--in", self.tree)

    def test_refusals_show_nothing(self):
        short = self.folder / "short"
        short.write_bytes(SECRET[:15].encode())
        spaced = self.folder / "spaced"
        spaced.write_bytes((SECRET[:30] + " " + SECRET[30:]).encode())
        for path in (short, spaced, self.folder / "none", Path(SECRET)):
            self.assertIn("refused:", self.command(2, "--secret", path, "--in", self.tree))
        for argv in (("--secret", self.secret, "--in", self.tree, "--x", SECRET), (SECRET,), ("--secret", SECRET)):
            self.assertIn("not understood", self.command(2, *argv))

    def test_the_program(self):
        self.plant("copy", SECRET.encode())
        done = subprocess.run([sys.executable, "-B", str(V09 / "find_copies.py"), "--secret", str(self.secret), "--in",
                               str(self.tree)], capture_output=True, text=True, timeout=60,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertNotIn(SECRET, done.stdout + done.stderr)
        self.assertIn("with the secret: 1", done.stdout)


if __name__ == "__main__":
    unittest.main()
