"""The hand example of ESTIMATORS.md against recompute.py."""
from fractions import Fraction as F
import recompute as R

e = ("e00", "e01")
f = ("e01", "e00")
reports = [
    ("R0", 0, ("r2", *e), 1), ("R1", 1, ("r3", *e), 1), ("R2", 2, ("r4", *e), 1),
    ("R3", 0, ("r0", *e), 1), ("R4", 1, ("r1", *e), 0),
    ("R5", 0, ("r2", *f), 1), ("R6", 2, ("r2", *f), 1),
    ("R7", 1, ("r3", "e01", "e02"), 1),
]
checks = R.build_checks(reports, [("c1", "e00")])
assert len(checks) == 3 and sorted(h for _, h in checks) == [False, True, True]
assert R.s13(checks) == [F(3, 5), F(1, 2), F(1, 2)] + [F(1, 2)] * 5
idx = [(tuple(8 if m == "class" else m for m in ms), h) for ms, h in checks]
q1 = R.s14_step([0.75] * 9, idx)
want = [F(709, 1050), F(13, 21), F(89, 140)] + [F(1, 2)] * 5 + [F(11, 18)]
assert all(abs(a - float(b)) < 1e-15 for a, b in zip(q1, want)), q1
d, steps, at_limit, q = R.s14(checks)
assert d == [F(1, 2)] * 8 and steps == 99 and not at_limit, (d, steps)
print("example of ESTIMATORS.md: all values and the 99 steps agree")
