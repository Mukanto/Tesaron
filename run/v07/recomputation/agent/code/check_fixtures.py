"""The hand-made examples of WORLD_SPEC 8.1-8.3, put through the functions of core.py."""
from fractions import Fraction as F

import core
from core import GROUND, Scorer, auc_parts, G, M_and_delta, accuracy, learn

T, U, V, W, P, Q = (0, 1), (2, 3), (4, 5), (6, 7), (8, 9), (10, 11)


def rep(*rows):
    return [(s, (sg, "r%d" % k, t)) for s, sg, k, t in rows]


a, b, c, d = 0, 1, 2, 3

# 8.1
A = rep((a, 1, 0, T), (b, 1, 1, T), (c, 1, 2, U))
r = learn(A, [("c1", (0,))], GROUND, 3)
assert r["degrees"] == [F(1, 3), F(1, 3), F(2, 3)] and r["conflicts"] == {("r1", T)}
B = rep((a, 1, 0, V), (b, -1, 1, V), (c, -1, 0, W), (a, 1, 1, W))
truth = {("r0", V), ("r1", V), ("r0", W), ("r1", W), ("c0", (4,)), ("c0", (6,))}
acc = accuracy(B, truth, 3)
assert acc == [1, 0, 0] and G(r["degrees"], acc) == F(-1, 3)
assert sum(learn(B, [("c0", (4,)), ("c0", (6,))], GROUND, 3)["c"]) == 4
sc = Scorer(B, {("c0", (4,)): 0.99, ("c0", (6,)): 0.99}, truth, GROUND)
assert sc.eligible and len(sc.D) == 2 and len(sc.OR) == 4

# 8.2
A = rep((a, 1, 0, T), (b, 1, 1, T), (c, 1, 2, U), (d, 1, 2, V))
r = learn(A, [("c1", (0,))], GROUND, 4)
assert r["degrees"] == [F(1, 3), F(1, 3), F(2, 3), F(2, 3)]
B = rep((a, 1, 2, P), (b, -1, 3, P), (c, -1, 4, P), (c, 1, 2, Q), (d, -1, 3, Q), (a, -1, 4, Q))
truth = {("r2", P), ("r4", P)}
sc = Scorer(B, {}, truth, GROUND)
p = auc_parts(sc, r["degrees"])
assert p == {"OR": F(1, 8), "D": F(0)}, p
M, dl = M_and_delta(sc, r["degrees"])
assert M == F(1, 16) and dl == F(-7, 16)
assert sum(learn(B, [], GROUND, 4)["c"]) == 6

# 8.3
A = rep((a, 1, 0, T), (b, 1, 1, T), (c, 1, 2, U), (d, -1, 2, U))
L = learn(A, [("c1", (0,))], GROUND, 4)["degrees"]
Z = learn(A, [("c1", (0,))], [], 4)["degrees"]
assert L == [F(1, 3)] * 4 and Z == [F(2, 3), F(2, 3), F(1, 3), F(1, 3)]
B = rep((a, 1, 0, V), (c, -1, 1, V), (d, -1, 0, W), (b, 1, 1, W))
truth = {("r0", V), ("r1", V), ("r0", W), ("r1", W)}
acc = accuracy(B, truth, 4)
assert G(Z, acc) == F(4, 6) and G(L, acc) == 0

# an own case for S-12: two suppliers, a surviving conflict, one report behind two conflicts
g = [((1, "x", ()), ((1, "p", ()),)), ((1, "x", ()), ((1, "q", ()),)), ((-1, "y", ()), ((1, "p", ()),))]
R = [(0, (1, "p", ())), (1, (1, "q", ())), (2, (-1, "x", ())), (3, (1, "y", ())), (4, (-1, "x", ()))]
r = learn(R, [], g, 5)
assert r["c"] == [1, 0, 0, 1, 0]
print("all fixtures agree")
