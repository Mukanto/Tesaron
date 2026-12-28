"""The last module of the run."""

from __future__ import annotations

import unittest

from tests import BEFORE, snapshot


class Repository(unittest.TestCase):
    def test_no_file_of_the_repository_changed(self):
        after = snapshot()
        self.assertEqual(sorted(k for k in set(BEFORE) | set(after) if BEFORE.get(k) != after.get(k)), [])
