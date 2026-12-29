"""The world generator of v0.9 (WORLD-SPEC-3): copying sources.

`spec3` is the generator and the public interface, `private` writes the private audit tables of a pair and `check` holds
the invariants of a generated pair. The frozen package `worldgen` is imported and never changed.
"""

import locate  # noqa: F401  (the path of the frozen repository; keeps byte code off)
