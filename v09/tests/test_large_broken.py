"""Large tests, item 11: every broken generator is caught by its named test."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import large_broken  # noqa: E402


class BrokenGenerators(unittest.TestCase):
    def test_every_broken_variant_is_caught(self):
        self.assertGreaterEqual(len(large_broken.VARIANTS), 15)
        self.assertEqual([v[0] for v in large_broken.VARIANTS], list(range(1, len(large_broken.VARIANTS) + 1)))
        passed: set = set()
        for number in range(1, len(large_broken.VARIANTS) + 1):
            row = large_broken.run_variant(number, passed)
            with self.subTest(variant=number, name=row["name"]):
                self.assertTrue(row["caught"], row["tests"])


if __name__ == "__main__":
    unittest.main()
