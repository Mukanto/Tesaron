"""How far the binary64 details of the class fit matter: order of the two far memberships in B."""
import os
import core

base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "inputs", "part1_tables")
for i in range(0, 1000, 50):
    line = []
    for w in "AB":
        ft = core.load_world(os.path.join(base, "pair_%04d" % i, w))["features"]
        for mode in ("sequential", "numpy", "fsum"):
            fit = core.fit_classes(ft, mode)
            for cen in (fit["centers"], fit["history"][-2]):
                u = core.memberships(ft, cen, fit["bw"])
                far = sorted({(k[0], v) for k, v in u.items() if v < 0.5})
                assert len(far) == 2 and all(v > 0.99 or v < 0.01 for v in u.values()) and fit["usable"]
                d = far[0][1] - far[1][1]
                line.append("%+d" % ((d > 0) - (d < 0)))
        line.append("it%d |" % fit["iterations"])
    print(i, " ".join(line))
print("far values, last world:", far, "sum of centers", sum(fit["centers"]))
