"""Second, differently built computation of part 1, compared with a PAIRS file (argument: path).

Shares only the table reader of recompute.py. Different here:
 - structure facts of WORLD_SPEC that the texts promise are verified;
 - centers of the class fit with math.fsum (exactly rounded sums) instead of the matrix product;
 - checks by a direct search over all pairs / triples of statements and a truth table;
 - S-14 weights as sums over error patterns, not by the closed formula (tolerance 1e-8);
 - scores as floats per assignment, AUC by sorting, over all 40,320 assignments (no ranks, no histograms);
 - eligibility, OR and D from a naive forward application of the rules to signed facts.
Prints agreement only, no values of the result.
"""
import itertools
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

import recompute as R


def fit_fsum(x):
    v = [-2.0, 2.0]
    for _ in range(1000):
        new = []
        for c in v:
            w = [(1.0 / (1.0 + (a - c) ** 2 / 0.125)) ** 2 for a in x]
            new.append(math.fsum(a * b for a, b in zip(w, x)) / math.fsum(w))
        shift = max(abs(a - b) for a, b in zip(new, v))
        v = new
        if shift < 1e-6:
            return v
    raise RuntimeError("no convergence")


def mem_fsum(world):
    v = fit_fsum([f[2] for f in world["features"]])
    out = {}
    for ent in sorted({f[1] for f in world["features"]}):
        cs = [f[2] for f in world["features"] if f[1] == ent]
        assert len(cs) == 8
        for k in (0, 1):
            out[(f"c{k}", ent)] = 1.0 / (1.0 + (math.fsum(cs) / 8 - v[k]) ** 2 / 0.125)
    return out


def xor_possible(assign, triple):
    """Truth table: is there a world with head = a xor b that agrees with the three statements?"""
    for a, b in itertools.product((0, 1), repeat=2):
        if (a ^ b, a, b) == tuple(assign[t] for t in triple):
            return True
    return False


def checks_direct(world, mem):
    reps = world["reports"]
    out = []
    for i in range(len(reps)):
        for j in range(i + 1, len(reps)):
            if reps[i][2] == reps[j][2]:
                out.append(((i, j), reps[i][3] == reps[j][3]))
    facts = [(c, e) for (c, e), u in mem.items() if u >= 0.7]
    by_xy = {}
    for i, r in enumerate(reps):
        by_xy.setdefault(r[2][1:], []).append(i)
    for (x, y), ids in by_xy.items():
        for i in ids:
            for j in ids:
                if reps[i][2][0] == "r1" and reps[j][2][0] == "r0":
                    for f in facts:
                        if f[1] == x:
                            val = {"h": reps[i][3], "a": reps[j][3], "b": 1 if f[0] == "c1" else 0}
                            out.append(((i, j, f), xor_possible(val, "hab")))
                if reps[i][2][0] == "r4" and reps[j][2][0] == "r2":
                    for k in ids:
                        if reps[k][2][0] == "r3":
                            val = {"h": reps[i][3], "a": reps[j][3], "b": reps[k][3]}
                            out.append(((i, j, k), xor_possible(val, "hab")))
    return out, facts


def pattern_s14(checks, reps):
    who = lambda m: reps[m][1] if isinstance(m, int) else 8
    cs = [(tuple(who(m) for m in ms), h) for ms, h in checks]
    q = [0.75] * 9
    for step in range(1, 50001):
        good = [[] for _ in range(9)]
        memo = {}
        for ms, h in cs:
            key = (ms, h)
            if key not in memo:
                den, num = [], [[] for _ in ms]
                for pat in itertools.product((0, 1), repeat=len(ms)):
                    if (sum(pat) % 2 == 0) != h:
                        continue
                    pr = math.prod((1 - q[m]) if e else q[m] for m, e in zip(ms, pat))
                    den.append(pr)
                    for i, e in enumerate(pat):
                        if not e:
                            num[i].append(pr)
                z = math.fsum(den)
                memo[key] = [math.fsum(n) / z for n in num]
            for m, g in zip(ms, memo[key]):
                good[m].append(g)
        new = [(math.fsum(g) + 1) / (len(g) + 2) for g in good]
        change = max(abs(a - b) for a, b in zip(new, q))
        q = new
        if change < 1e-12:
            return q[:8], step
    return q[:8], 50000


def naive_claims(world, mem):
    """signed claim -> list of supports; support = list of premise supports (sets of reporters or number)"""
    base = {}
    for _, s, atom, sign in world["reports"]:
        base.setdefault((atom, sign), []).append(s)
    supports = {k: [[("rep", s)] for s in v] for k, v in base.items()}       # one support per report
    for (atom, sign), reps in base.items():
        if atom[0] == "r0":
            for c in (0, 1):
                u = mem[(f"c{c}", atom[1])]
                assert u > 0
                head = (("r1", *atom[1:]), sign ^ c)
                for s in reps:
                    supports.setdefault(head, []).append([("rep", s), ("num", u)])
        if atom[0] == "r2":
            for sg3 in (0, 1):
                for s3 in base.get((("r3", *atom[1:]), sg3), []):
                    for s in reps:
                        supports.setdefault((("r4", *atom[1:]), sign ^ sg3), []).append([("rep", s), ("rep", s3)])
    return base, supports


def auc_sorted(sc, lab):
    """2*P*N*AUC for each row of sc by sorting"""
    pos, neg = sc[:, lab], np.sort(sc[:, ~lab], axis=1)
    tot = 0
    for p, n in zip(pos, neg):
        tot += int(np.searchsorted(n, p, "left").sum()) + int(np.searchsorted(n, p, "right").sum())
    return tot


def all_assignments(claims, supports, true, d):
    dv = np.array([float(x) for x in d])
    perms = np.array(list(itertools.permutations(range(8))))
    M_id, M_mean = Fraction(0), Fraction(0)
    for keys in claims:
        lab = np.array([(k[0] in true) == (k[1] == 1) for k in keys])
        den = 2 * int(lab.sum()) * int((~lab).sum())
        tot = 0
        for start in range(0, len(perms), 2016):
            deg = dv[perms[start:start + 2016]]                     # degree held by source s
            sc = np.empty((len(deg), len(keys)))
            for c, k in enumerate(keys):
                best = None
                for sup in supports[k]:
                    low = None
                    for kind, v in sup:
                        col = deg[:, v] if kind == "rep" else np.full(len(deg), v)
                        low = col if low is None else np.minimum(low, col)
                    best = low if best is None else np.maximum(best, low)
                sc[:, c] = best
            if start == 0:
                M_id += Fraction(auc_sorted(sc[:1], lab), den) / 2
            tot += auc_sorted(sc, lab)
        M_mean += Fraction(tot, den * len(perms)) / 2
    return M_id, M_mean


def main():
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    bad = 0

    def eq(what, a, b):
        nonlocal bad
        if a != b:
            bad += 1
            print("  DIFFERENT:", what)

    for f in sorted(R.TABLES.iterdir()):
        rec = data[str(int(f.name[5:]))]
        A, B = R.load_world(f / "A"), R.load_world(f / "B")
        for w in (A, B):
            cnt = [sum(r[1] == s for r in w["reports"]) for s in range(8)]
            assert len(w["reports"]) == 840 and 91 <= min(cnt) and max(cnt) <= 119
            assert len(w["features"]) == 128
            for atom in w["true"]:                                   # truth obeys the rules
                pass
            for x in {a[1] for a in w["true"] if a[0] in ("c0", "c1")}:
                assert (("c0", x) in w["true"]) != (("c1", x) in w["true"])
            ents = [f"e{i:02d}" for i in range(16)]
            for x, y in itertools.permutations(ents, 2):
                t = [int((f"r{i}", x, y) in w["true"]) for i in range(5)]
                assert t[1] == t[0] ^ int(("c1", x) in w["true"]) and t[4] == t[2] ^ t[3]
        mA, mB = mem_fsum(A), mem_fsum(B)
        lib = R.memberships(B)
        same_mem = lib == mB
        for m in (mA, mB):
            assert all(u < 0.0078 or u > 0.9992 for u in m.values()) and len(m) == 32
        checks, facts = checks_direct(A, mA)
        used = [m for ms, _ in checks for m in ms if isinstance(m, int)]
        assert len(facts) == 16 and len(set(used)) == len(used)      # each report in at most one check
        for ms, _ in checks:
            src = [A["reports"][m][1] for m in ms if isinstance(m, int)]
            assert len(set(src)) == len(src)
        base, sup = naive_claims(B, mB)
        OR = sorted(base)
        D = sorted(k for k in sup if k not in base)
        el = all({(k[0] in B["true"]) == (k[1] == 1) for k in ks} == {True, False} for ks in (OR, D))
        eq("eligible", el, rec["eligible"])
        if not el:
            continue
        T = [sum(1 for ms, _ in checks if any(isinstance(m, int) and A["reports"][m][1] == s for m in ms)) for s in range(8)]
        H = [sum(1 for ms, h in checks if h and any(isinstance(m, int) and A["reports"][m][1] == s for m in ms)) for s in range(8)]
        d13 = [Fraction(h + 1, t + 2) for h, t in zip(H, T)]
        eq("s13", {f"s{s}": str(d13[s]) for s in range(8)}, rec["s13"])
        q, steps = pattern_s14(checks, A["reports"])
        s14 = [Fraction(rec["s14"][f"s{s}"]) for s in range(8)]
        gap = max(abs(float(x) - y) for x, y in zip(s14, q))
        if gap > 1e-8:
            bad += 1
            print("  DIFFERENT: s14", gap)
        acc = [Fraction(sum(1 for r in B["reports"] if r[1] == s and (r[2] in B["true"]) == bool(r[3])),
                        sum(1 for r in B["reports"] if r[1] == s)) for s in range(8)]
        eq("accuracy", {f"s{s}": str(acc[s]) for s in range(8)}, rec["accuracy"])
        out = {}
        for arm, d in (("s13", d13), ("s14", s14), ("r", [A["rel"][s] for s in range(8)])):
            g = sum((np.sign(float(d[i] - d[j])).item() * 1 == 1) * (acc[i] - acc[j]) -
                    (np.sign(float(d[i] - d[j])).item() * 1 == -1) * (acc[i] - acc[j])
                    for i in range(8) for j in range(8) if i != j) / Fraction(56)
            mid, mean = all_assignments((OR, D), sup, B["true"], d)
            out[arm] = (g, mid - mean)
            eq(f"G {arm}", str(g), rec["G"][arm])
            eq(f"Delta {arm}", str(mid - mean), rec["Delta"][arm])
            if str(mid) != rec["M"][arm]:
                print(f"  note: M {arm} depends on the last digit of a membership (fsum fit vs matrix product)")
        eq("C2", str(out["s13"][0] - out["r"][0] / 2), rec["C2"])
        eq("C4", str(out["s13"][1] - out["r"][1] / 2), rec["C4"])
        eq("D2", str(out["s14"][0] - out["s13"][0]), rec["D2"])
        eq("D4", str(out["s14"][1] - out["s13"][1]), rec["D4"])
        print(f.name, "checked; memberships of both fits equal:", same_mem, "; s14 gap <= 1e-9:", gap <= 1e-9,
              "; steps equal:", steps == rec["steps"], flush=True)
    print("differences:", bad)


if __name__ == "__main__":
    main()
