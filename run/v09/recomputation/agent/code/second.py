"""A second way for every stage, written apart from core.py (imports nothing of it).

Checks: search over the reports with a truth table.  Estimators: sums over the
patterns of errors, evidence of a fact in logarithms.  Weights: from the
estimated copied share.  Closure: a small forward chainer over the signed rules
as text.  AUC: comparison of every correct with every wrong claim or ranks.
"""
import itertools
import math
from bisect import bisect_left, bisect_right
from fractions import Fraction as Fr

RULE_TEXT = """POS r1 <- POS c0, POS r0
NEG r1 <- POS c0, NEG r0
NEG r1 <- POS c1, POS r0
POS r1 <- POS c1, NEG r0
NEG r4 <- NEG r2, NEG r3
POS r4 <- NEG r2, POS r3
POS r4 <- POS r2, NEG r3
NEG r4 <- POS r2, POS r3"""


def table(path):
    return [ln.rstrip("\n").split("\t") for ln in open(path, encoding="utf-8")]


def fit(rows):
    """scalar PCM with plain python sums"""
    ents = {}
    for _i, e, c in rows:
        ents.setdefault(e, []).append(float(c))
    xs = [float(r[2]) for r in rows]
    v = [-2.0, 2.0]
    for _ in range(1000):
        nv = []
        for c in v:
            ws = [(1 / (1 + (x - c) ** 2 / 0.125)) ** 2 for x in xs]
            nv.append(math.fsum(w * x for w, x in zip(ws, xs)) / math.fsum(ws))
        d = max(abs(a - b) for a, b in zip(v, nv))
        v = nv
        if d < 1e-6:
            break
    else:
        raise RuntimeError
    return {e: [1 / (1 + (sum(z) / len(z) - c) ** 2 / 0.125) for c in v] for e, z in ents.items()}


def find_checks(reports, u):
    """returns pair checks [(s,t,holds)], fact checks {entity: [(s,t,holds)]}, triples"""
    fact = {e: (1 if m[1] >= 0.7 else 0) for e, m in u.items() if max(m) >= 0.7}
    pairs = []
    for a, b in itertools.combinations(reports, 2):
        if a[2] == b[2]:
            pairs.append((a[1], b[1], a[3] == b[3]))
    per = {}
    for r in reports:
        p, args = r[2].split("(")
        per.setdefault((p, args), []).append(r)
    allowed = {(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1) if (a + b + c) % 2 == 0}
    facts, triples = {}, []
    for (p, args), rs in per.items():
        if p == "r1":
            e = args.split(",")[0]
            if e in fact:
                for h in rs:
                    for b in per.get(("r0", args), []):
                        ok = (int(h[3] == "POS"), int(b[3] == "POS"), fact[e]) in allowed
                        facts.setdefault(e, []).append((h[1], b[1], ok))
        if p == "r4":
            for h in rs:
                for b in per.get(("r2", args), []):
                    for c in per.get(("r3", args), []):
                        ok = tuple(int(z[3] == "POS") for z in (h, b, c)) in allowed
                        triples.append((h[1], b[1], c[1], ok))
    return pairs, facts, triples


def pattern_w(qs, holds):
    """posterior probability of being wrong for every member, by enumeration"""
    tot = 0.0
    bad = [0.0] * len(qs)
    for pat in itertools.product((0, 1), repeat=len(qs)):
        if (sum(pat) % 2 == 0) != holds:
            continue
        pr = 1.0
        for e, q in zip(pat, qs):
            pr *= (1 - q) if e else q
        tot += pr
        for n, e in enumerate(pat):
            if e:
                bad[n] += pr
    return [b / tot for b in bad]


def learn2(pairs, facts, triples, weight=None, limit=50000):
    names = ["s%d" % i for i in range(8)]
    q = {s: 0.75 for s in names}
    qc = 0.75
    # identical checks give identical terms: count them
    def count(items):
        c = {}
        for it in items:
            c[it] = c.get(it, 0) + 1
        return c
    cp, ct = count(pairs), count(triples)
    for step in range(1, limit + 1):
        num = {s: 1.0 for s in names}
        den = {s: 2.0 for s in names}
        for (s, t, ok), n in cp.items():
            v = weight[frozenset((s, t))] if ok and weight is not None else 1.0
            for who, w in zip((s, t), pattern_w([q[s], q[t]], ok)):
                num[who] += n * v * (1 - w)
                den[who] += n * v
        for (a, b, c, ok), n in ct.items():
            for who, w in zip((a, b, c), pattern_w([q[a], q[b], q[c]], ok)):
                num[who] += n * (1 - w)
                den[who] += n
        right = 0.0
        for ks in facts.values():
            lr = 0.0                          # log odds wrong : right
            for s, t, ok in ks:
                agree = q[s] * q[t] + (1 - q[s]) * (1 - q[t])
                like_right = agree if ok else 1 - agree
                lr += math.log(1 - like_right) - math.log(like_right)
            lr += math.log(1 - qc) - math.log(qc)
            pi = 1 / (1 + math.exp(-lr))
            right += 1 - pi
            for s, t, ok in ks:
                r_ = pattern_w([q[s], q[t]], ok)       # fact right
                w_ = pattern_w([q[s], q[t]], not ok)   # fact wrong
                for n, who in enumerate((s, t)):
                    num[who] += 1 - ((1 - pi) * r_[n] + pi * w_[n])
                    den[who] += 1
        nq = {s: num[s] / den[s] for s in names}
        nqc = (right + 1) / (len(facts) + 2) if facts else 0.5
        ch = max([abs(nq[s] - q[s]) for s in names] + [abs(nqc - qc)])
        q, qc = nq, nqc
        if ch < 1e-12:
            break
    return q, qc, step


def weights2(pairs, anchor):
    out = {}
    for key in {frozenset(p[:2]) for p in pairs}:
        mine = [p[2] for p in pairs if frozenset(p[:2]) == key]
        h, m = sum(mine), len(mine)
        if not h:
            continue
        s, t = key
        a = anchor[s] * anchor[t] + (1 - anchor[s]) * (1 - anchor[t])
        k = Fr(h, m + 2)
        c = max(Fr(0), (k - a) / (1 - a))
        out[key] = (1 - c) * a / (c + (1 - c) * a)
    return out


def chain(reports, u):
    """supports of every signed claim; a support is a list of atoms of evidence groups"""
    base = {}
    for r in reports:
        base.setdefault((r[3], r[2]), []).append(r[1])
    ents = sorted(u)
    der = {}
    for line in RULE_TEXT.split("\n"):
        head, body = line.split(" <- ")
        hs, hp = head.split()
        prem = [b.split() for b in body.split(", ")]
        for x, y in itertools.permutations(ents, 2):
            use = []
            for sg, p in prem:
                if p[0] == "c":
                    use.append(("member", u[x][int(p[1])]))
                elif (sg, "%s(%s,%s)" % (p, x, y)) in base:
                    use.append(("claim", (sg, "%s(%s,%s)" % (p, x, y))))
                else:
                    use = None
                    break
            if use:
                der.setdefault((hs, "%s(%s,%s)" % (hp, x, y)), []).append(use)
    return base, der


def split_or_d(base, der, true):
    lab = lambda c: (c[0] == "POS") == (c[1] in true)
    d = [c for c in der if c not in base]
    return {"OR": ([c for c in base if lab(c)], [c for c in base if not lab(c)]),
            "D": ([c for c in d if lab(c)], [c for c in d if not lab(c)])}


def score_all(base, der, deg):
    val = {c: max(deg[s] for s in ss) for c, ss in base.items()}
    out = dict(val)
    for c, sup in der.items():
        best = out.get(c, -1.0)
        for use in sup:
            best = max(best, min(x if k == "member" else val[x] for k, x in use))
        out[c] = best
    return out


def auc2(pos, neg):
    neg = sorted(neg)
    w = sum(bisect_left(neg, p) + bisect_right(neg, p) for p in pos)
    return Fr(w, 2 * len(pos) * len(neg))


def m_value(base, der, groups, deg):
    sc = score_all(base, der, deg)
    return sum(auc2([sc[c] for c in p], [sc[c] for c in n]) for p, n in groups.values()) / 2
