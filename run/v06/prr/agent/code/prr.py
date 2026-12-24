"""Post-run recomputation (PRR), Tesaron v0.6. Written from INSTRUCTIONS_F3.md only.

Standard library only. Usage: python -B prr.py <task folder>
Writes output/PRR_RESULT.json and output/INPUT_CHECKS.json.
Section numbers in the comments refer to INSTRUCTIONS_F3.md.
"""
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction

GROUPS = ("OC", "OR", "D")
LEVELS = ("macro", "OC", "OR", "D")
HALF = Fraction(1, 2)
CRIT_HEX = "0x1.b2f9fd22b609ap+0"


# ---------------------------------------------------------------- formats (section 4)

def fr(x):
    """Exact fraction as 'p/q', None as None."""
    if x is None:
        return None
    x = Fraction(x)
    return "%d/%d" % (x.numerator, x.denominator)


def db(x):
    """Double as repr; a zero is '0.0'."""
    if x is None:
        return None
    if x != x:
        raise ValueError("NaN")
    if x == 0.0:
        return "0.0"
    return repr(float(x))


def to_float(q):
    """The double nearest to an exact rational (one rounding)."""
    return q.numerator / q.denominator


ATOM_RE = re.compile(r"^([^\s(),]+)\(([^\s(),]+(?:,[^\s(),]+)*)\)$")


def parse_atom(text):
    m = ATOM_RE.match(text)
    if not m:
        raise ValueError("atom text %r" % text)
    return (m.group(1), tuple(m.group(2).split(",")))


def atom_text(atom):
    return "%s(%s)" % (atom[0], ",".join(atom[1]))


def claim_text(f):
    return "%s %s(%s)" % (f[0], f[1], ",".join(f[2]))


def is_class(pred):
    return pred.startswith("c")


def is_var(arg):
    return arg[0].isupper()


# ---------------------------------------------------------------- rules and closure (section 5)

class Rule:
    def __init__(self, d):
        self.id = d["id"]
        self.head = (d["head"]["channel"], d["head"]["pred"], tuple(d["head"]["args"]))
        self.body = [(b["channel"], b["pred"], tuple(b["args"])) for b in d["body"]]
        if not self.body:
            raise ValueError("rule %s without a body" % self.id)


def unify(pattern, args, sub):
    """Extend the substitution so that pattern becomes args, or None."""
    if len(pattern) != len(args):
        return None
    out = dict(sub)
    for p, a in zip(pattern, args):
        if is_var(p):
            v = out.get(p)
            if v is None:
                out[p] = a
            elif v != a:
                return None
        elif p != a:
            return None
    return out


class Index:
    """Facts by (channel, pred) and by (channel, pred, position, value)."""

    def __init__(self):
        self.facts = set()
        self.by_pred = defaultdict(list)
        self.by_arg = defaultdict(list)

    def add(self, f):
        self.facts.add(f)
        ch, pred, args = f
        self.by_pred[(ch, pred)].append(f)
        for i, a in enumerate(args):
            self.by_arg[(ch, pred, i, a)].append(f)

    def candidates(self, lit, sub):
        ch, pred, pat = lit
        for i, p in enumerate(pat):
            v = sub.get(p) if is_var(p) else p
            if v is not None:
                return self.by_arg.get((ch, pred, i, v), ())
        return self.by_pred.get((ch, pred), ())


def join(index, literals, sub):
    """All (substitution, body facts) that satisfy the literals in the given order."""
    if not literals:
        yield sub, ()
        return
    lit, rest = literals[0], literals[1:]
    for f in list(index.candidates(lit, sub)):
        s = unify(lit[2], f[2], sub)
        if s is None:
            continue
        for s2, facts in join(index, rest, s):
            yield s2, (f,) + facts


def apply_head(head, sub):
    return (head[0], head[1], tuple(sub[a] if is_var(a) else a for a in head[2]))


class Theory:
    def __init__(self, rules, vocab):
        self.rules = rules
        self.vocab = vocab  # set of (pred, args)
        self.by_body = defaultdict(list)
        for r in rules:
            for i, b in enumerate(r.body):
                self.by_body[(b[0], b[1])].append((r.head, b, r.body[:i] + r.body[i + 1:]))

    def closure(self, facts):
        """Least set containing the vocabulary facts of `facts`, closed under the rules (worklist)."""
        vocab = self.vocab
        idx = Index()
        stack = [f for f in facts if (f[1], f[2]) in vocab]
        while stack:
            f = stack.pop()
            if f in idx.facts:
                continue
            idx.add(f)
            for head, lit, rest in self.by_body.get((f[0], f[1]), ()):
                s = unify(lit[2], f[2], {})
                if s is None:
                    continue
                for s2, _ in join(idx, rest, s):
                    h = apply_head(head, s2)
                    if h not in idx.facts and (h[1], h[2]) in vocab:
                        stack.append(h)
        return idx

    def instances(self, idx):
        """All ground instances over the set: list of (rule id, head, body facts)."""
        out = []
        for r in self.rules:
            for s, facts in join(idx, r.body, {}):
                h = apply_head(r.head, s)
                if (h[1], h[2]) in self.vocab:
                    out.append((r.id, h, facts))
        return out


def conflict_atoms(facts):
    return {(f[1], f[2]) for f in facts if f[0] == "POS" and ("NEG", f[1], f[2]) in facts}


# ---------------------------------------------------------------- one evaluation fold

class Fold:
    """The evaluation reports of a fold, its universe, its ground instances, groups and labels."""

    def __init__(self, world, f):
        self.world = world
        self.f = f
        self.eval = [r for r in world.reports if world.fold_of[r[2]] == f]
        self.train = [r for r in world.reports if world.fold_of[r[2]] != f]
        # reporters of each relation fact in R_f
        self.reporters = defaultdict(set)
        for _, src, atom, pol in self.eval:
            self.reporters[(pol, atom[0], atom[1])].add(src)
        init = self.initial({s: 1.0 for s in world.sources})
        self.idx = world.theory.closure(init)
        self.claims = sorted(self.idx.facts, key=lambda x: (x[1], x[2], 0 if x[0] == "POS" else 1))
        self.num = {c: i for i, c in enumerate(self.claims)}
        self.group = {}
        self.correct = {}
        for c in self.claims:
            ch, pred, args = c
            if ch == "POS" and is_class(pred) and (pred, args) in world.oc_atoms:
                g = "OC"
            elif not is_class(pred) and c in self.reporters:
                g = "OR"
            else:
                g = "D"
            self.group[c] = g
            t = world.truth[(pred, args)]
            self.correct[c] = t if ch == "POS" else (not t)
        self.inst = None

    def initial(self, degree, class_at_one=False):
        """Initial degrees I(delta, R_f) (section 5.1); class_at_one: the at-one degrees of 10.1."""
        w = self.world
        out = {}
        for atom, mp, mn in w.class_channels:
            if mp > 0.0:
                out[("POS", atom[0], atom[1])] = 1.0 if class_at_one else mp
            if mn > 0.0:
                out[("NEG", atom[0], atom[1])] = 1.0 if class_at_one else mn
        for fact, srcs in self.reporters.items():
            out[fact] = max(degree[s] for s in srcs)
        return {k: v for k, v in out.items() if (k[1], k[2]) in w.vocab}

    def prepare(self):
        if self.inst is None:
            self.raw_inst = self.world.theory.instances(self.idx)
            num = self.num
            seen = {(num[h], tuple(num[b] for b in body)) for _, h, body in self.raw_inst}
            self.inst = sorted(seen)

    def scores(self, degree, class_at_one=False):
        """Max-min fixed point (section 5); a list aligned with self.claims."""
        self.prepare()
        init = self.initial(degree, class_at_one)
        s = [0.0] * len(self.claims)
        for fact, d in init.items():
            s[self.num[fact]] = d
        changed = True
        while changed:
            changed = False
            for h, body in self.inst:
                m = min([s[b] for b in body])
                if m > s[h]:
                    s[h] = m
                    changed = True
        # the claim set equals U_f iff the initial facts generate it: every score > 0
        bad = [claim_text(self.claims[i]) for i, v in enumerate(s) if not v > 0.0]
        if bad:
            self.world.notes.append("attempt %d fold %d: %d claims with score 0" % (self.world.attempt, self.f, len(bad)))
        return s

    def aucs(self, s):
        """Component AUC records from scores that can be compared (section 7.2)."""
        out = {}
        for g in GROUPS:
            corr = Counter()
            wrong = Counter()
            for c, v in zip(self.claims, s):
                if self.group[c] == g:
                    (corr if self.correct[c] else wrong)[v] += 1
            nc, nw = sum(corr.values()), sum(wrong.values())
            wins = ties = 0
            below = 0
            for v in sorted(set(corr) | set(wrong)):
                wins += corr[v] * below
                ties += corr[v] * wrong[v]
                below += wrong[v]
            auc = Fraction(2 * wins + ties, 2 * nc * nw) if nc and nw else None
            out[g] = {"n_correct": nc, "n_wrong": nw, "wins": wins, "ties": ties, "auc": auc}
        return out


def macro(a):
    v = [a[g]["auc"] for g in GROUPS]
    return None if None in v else sum(v, Fraction(0)) / 3


def mean_or_none(v):
    return None if any(x is None for x in v) else sum(v, Fraction(0)) / len(v)


def minus(a, b):
    return None if a is None or b is None else a - b


def auc_json(a):
    return {g: dict(a[g], auc=fr(a[g]["auc"])) for g in GROUPS}


# ---------------------------------------------------------------- a world

class World:
    def __init__(self, d, run):
        self.attempt = d["attempt"]
        self.notes = []
        self.sources = list(d["sources"])
        self.atoms = [parse_atom(a) for a in d["vocabulary"]]
        self.vocab = set(self.atoms)
        self.truth = {parse_atom(a): v for a, v in d["truth"].items()}
        self.theory = Theory([Rule(r) for r in d["rules"]], self.vocab)
        self.reports = [(r["row_id"], r["source"], parse_atom(r["atom"]), r["polarity"]) for r in d["reports"]]
        self.alpha = float(run["alpha_e"])
        self.class_channels = []     # (atom, mu+, mu-) of units that produce facts
        self.oc_atoms = set()        # OBSERVED and mu+ > 0
        self.class_facts = set()     # S-12 class facts: OBSERVED and mu+ >= alpha_e
        for u in d["class_units"]:
            atom = parse_atom(u["atom"])
            if u["status"] == "NOT_COMPUTED" or atom not in self.vocab:
                continue
            mp, mn = float(u["mu_pos"]), float(u["mu_neg"])
            self.class_channels.append((atom, mp, mn))
            if u["status"] == "OBSERVED":
                if mp > 0.0:
                    self.oc_atoms.add(atom)
                if mp >= self.alpha:
                    self.class_facts.add(("POS", atom[0], atom[1]))
        # section 6.1
        rel = sorted(a for a in self.vocab if not is_class(a[0]))
        values = d["split_permutation"]["values"]
        self.fold_of = {rel[values[j]]: j % run["n_folds"] for j in range(len(rel))}
        self.rel = rel
        self.folds = [Fold(self, f) for f in range(run["n_folds"])]

    def attempt_record(self):
        folds, failures = [], []
        for fo in self.folds:
            folds.append({"fold": fo.f, "claims": {claim_text(c): {"group": fo.group[c], "correct": fo.correct[c]}
                                                  for c in fo.claims}})
            for g in GROUPS:
                labels = {fo.correct[c] for c in fo.claims if fo.group[c] == g}
                if labels != {True, False}:
                    failures.append([fo.f, g])
        return {"attempt": self.attempt, "status": "ineligible" if failures else "eligible", "validity_reason": None,
                "assignment": {atom_text(a): self.fold_of[a] for a in self.rel}, "folds": folds, "failures": failures}

    # ------------------------------------------------------------ section 7.1
    def s12(self, fo):
        train = fo.train
        supply = Counter((pol, a[0], a[1]) for _, _, a, pol in train)
        for cf in self.class_facts:
            supply[cf] += 1
        evidence = set(supply)
        base = conflict_atoms(self.theory.closure(evidence).facts)
        n = Counter()
        c = Counter()
        m = Counter()
        implicated = []
        for rid, src, a, pol in train:
            n[src] += 1
            fact = (pol, a[0], a[1])
            if supply[fact] != 1:
                continue
            m[src] += 1
            if conflict_atoms(self.theory.closure(evidence - {fact}).facts) != base:
                c[src] += 1
                implicated.append(rid)
        out, degree = {}, {}
        for s in self.sources:
            d = Fraction(n[s] - c[s] + 1, n[s] + 2)
            degree[s] = to_float(d)
            out[s] = {"n_s": n[s], "c_s": c[s], "d_s": fr(d), "degree": db(degree[s])}
        return {"sources": out, "implicated": sorted(implicated)}, degree, [n[s] for s in self.sources], \
            [m[s] for s in self.sources]

    # ------------------------------------------------------------ section 10
    def s_arm(self, fo, degree, n_feat, m_feat):
        src = self.sources
        fo.prepare()
        ones = {s: 1.0 for s in src}
        base = fo.scores(ones, True)
        k_or, k_d = [], []
        for s in src:
            low = fo.scores(dict(ones, **{s: 0.5}), True)
            drop = Counter(fo.group[c] for c, b, l in zip(fo.claims, base, low) if l < b)
            k_or.append(drop["OR"])
            k_d.append(drop["D"])
        if sum(r.id == "R1" for r in self.theory.rules) != 1:
            self.notes.append("attempt %d: not exactly one rule R1" % self.attempt)
        heads = defaultdict(set)
        for rid, h, body in fo.raw_inst:
            if rid != "R1" or fo.group[h] != "OC":
                continue
            prem = [b for b in body if not is_class(b[1])]
            if len(prem) != 1:
                self.notes.append("attempt %d fold %d: R1 instance with %d relation premises" % (self.attempt, fo.f, len(prem)))
                continue
            rep = fo.reporters.get(prem[0], set())
            if len(rep) == 1:
                heads[next(iter(rep))].add(h)
        r_oc = [len(heads[s]) for s in src]
        feats = {"M": m_feat, "n": n_feat, "rOC": r_oc, "kOR": k_or, "kD": k_d}

        z = {}
        for k, v in feats.items():
            z[k] = [(Fraction(sum(y < x for y in v)) + Fraction(sum(y == x for y in v) + 1, 2) - 1) / 7 for x in v]
        wt = {"M": Fraction(1, 4), "n": Fraction(1, 4), "rOC": Fraction(1, 6), "kOR": Fraction(1, 6), "kD": Fraction(1, 6)}

        def dist(i, j):
            return sum((wt[k] * abs(z[k][i] - z[k][j]) for k in wt), Fraction(0))

        best = None
        count = 0
        for m in matchings(tuple(range(8))):
            count += 1
            tot = sum((dist(i, j) for i, j in m), Fraction(0))
            if best is None or tot < best[0]:
                best = (tot, m)
        assert count == 105
        total, match = best

        perms = []
        for ch in range(16):
            deg = dict(degree)
            for j, (a, b) in enumerate(match):
                if ch >> j & 1:
                    deg[src[a]], deg[src[b]] = degree[src[b]], degree[src[a]]
            au = fo.aucs(fo.scores(deg))
            perms.append(dict({g: au[g]["auc"] for g in GROUPS}, macro=macro(au)))
        mean = {k: mean_or_none([p[k] for p in perms]) for k in LEVELS}
        rec = {"features": feats, "matching": [[src[a], src[b]] for a, b in match],
               "pair_distances": [fr(dist(a, b)) for a, b in match], "total_distance": fr(total),
               "permutations": [{k: fr(p[k]) for k in LEVELS} for p in perms], "mean": {k: fr(mean[k]) for k in LEVELS}}
        return rec, mean

    # ------------------------------------------------------------ sections 7 to 11 and 13 for one selected world
    def full(self, f6_ok, contested):
        folds = []
        v = {"L": [], "E": [], "S": [], "rev": []}
        mirror_ok = True
        pool = {"D|OC": [], "D|OR": []}
        n_incons = 0
        for fo in self.folds:
            s12, degree, n_feat, m_feat = self.s12(fo)
            sc = fo.scores(degree)
            au = fo.aucs(sc)
            mac = macro(au)
            # section 8.4
            rv = fo.aucs([1 - Fraction(x) for x in sc])
            rmac = macro(rv)
            for g in GROUPS:
                a, r = au[g]["auc"], rv[g]["auc"]
                if (a is None) != (r is None) or (a is not None and r != 1 - a):
                    mirror_ok = False
            if (mac is None) != (rmac is None) or (mac is not None and rmac != 1 - mac):
                mirror_ok = False
            # section 9
            x = sorted(degree[s] for s in self.sources)
            c = (x[3] + x[4]) / 2
            ae = fo.aucs(fo.scores({s: c for s in self.sources}))
            rec = {"fold": fo.f, "s12": s12, "scores_L": {claim_text(cl): db(q) for cl, q in zip(fo.claims, sc)},
                   "auc_L": auc_json(au), "macro_L": fr(mac),
                   "mirror": dict({g: fr(rv[g]["auc"]) for g in GROUPS}, macro=fr(rmac)),
                   "E": {"c": db(c), "auc": auc_json(ae), "macro": fr(macro(ae))}, "S": None}
            v["L"].append(dict({g: au[g]["auc"] for g in GROUPS}, macro=mac))
            v["rev"].append({"macro": rmac})
            v["E"].append(dict({g: ae[g]["auc"] for g in GROUPS}, macro=macro(ae)))
            if f6_ok:
                rec["S"], mean = self.s_arm(fo, degree, n_feat, m_feat)
                v["S"].append(mean)
            if contested:
                val = dict(zip(fo.claims, sc))
                for cl in fo.claims:
                    if cl[0] != "POS":
                        continue
                    ne = ("NEG", cl[1], cl[2])
                    if ne not in val:
                        continue
                    pair = {fo.group[cl], fo.group[ne]}
                    typ = "D|OC" if pair == {"D", "OC"} else "D|OR" if pair == {"D", "OR"} else None
                    if typ is None:
                        continue
                    if fo.correct[cl] == fo.correct[ne]:
                        n_incons += 1
                        continue
                    good, bad = (cl, ne) if fo.correct[cl] else (ne, cl)
                    pool[typ].append(Fraction(1) if val[good] > val[bad] else HALF if val[good] == val[bad] else Fraction(0))
            folds.append(rec)
        w = {arm: {k: mean_or_none([q[k] for q in v[arm]]) for k in LEVELS} for arm in (("L", "E", "S") if f6_ok else ("L", "E"))}
        m_rev = mean_or_none([q["macro"] for q in v["rev"]])
        if m_rev != minus(Fraction(1), w["L"]["macro"]):
            mirror_ok = False
        h2 = {}
        for k in LEVELS:
            h2[k] = {"H2": minus(w["L"][k], w["E"][k]),
                     "H3": minus(w["L"][k], w["S"][k]) if f6_ok else None,
                     "Het": minus(w["S"][k], w["E"][k]) if f6_ok else None}
        cont = None
        if contested:
            cont = {t: {"n_atoms": len(p), "proportion": sum(p, Fraction(0)) / len(p) if p else None} for t, p in pool.items()}
        rec = {"attempt": self.attempt, "folds": folds, "M_L": fr(w["L"]["macro"]),
               "components_L": {g: fr(w["L"][g]) for g in GROUPS}, "mirror": {"M_rev": fr(m_rev)},
               "M_E": fr(w["E"]["macro"]), "components_E": {g: fr(w["E"][g]) for g in GROUPS},
               "M_S": fr(w["S"]["macro"]) if f6_ok else None,
               "components_S": {g: fr(w["S"][g]) for g in GROUPS} if f6_ok else None,
               "delta_h3": {k: fr(h2[k]["H3"]) for k in LEVELS} if f6_ok else None,
               "h2": {k: {q: fr(x) for q, x in h2[k].items()} for k in LEVELS},
               "contested": None if cont is None else dict({t: {"n_atoms": c["n_atoms"], "proportion": fr(c["proportion"])}
                                                            for t, c in cont.items()}, n_inconsistent=n_incons)}
        values = {"w": w, "m_rev": m_rev, "h2": h2, "mirror_ok": mirror_ok, "contested": cont}
        return rec, values, self.notes


def matchings(items):
    """Canonical order of the perfect matchings (section 10.2)."""
    if not items:
        yield ()
        return
    a = items[0]
    for i in range(1, len(items)):
        for rest in matchings(items[1:i] + items[i + 1:]):
            yield ((a, items[i]),) + rest


# ---------------------------------------------------------------- statistics

def summary(values):
    """Section 12."""
    x = sorted(values)
    n = len(x)
    out = {"n": n, "mean": None, "variance": None, "sd": None, "median": None, "q1": None, "q3": None}
    if n == 0:
        return out

    def med(y):
        k = len(y)
        return y[k // 2] if k % 2 else (y[k // 2 - 1] + y[k // 2]) / 2

    mean = sum(x, Fraction(0)) / n
    h = (n + 1) // 2
    out.update(mean=fr(mean), median=fr(med(x)), q1=fr(med(x[:h])), q3=fr(med(x[-h:])))
    if n >= 2:
        var = sum(((v - mean) ** 2 for v in x), Fraction(0)) / (n - 1)
        out.update(variance=fr(var), sd=db(math.sqrt(to_float(var))))
    return out


def t_stat(v):
    """Section 8.1: (mean, variance, t_squared or None, t)."""
    n = len(v)
    mean = sum(v, Fraction(0)) / n
    var = sum(((x - mean) ** 2 for x in v), Fraction(0)) / (n - 1)
    if var == 0:
        t = math.inf if mean > HALF else -math.inf if mean < HALF else 0.0
        return mean, var, None, t
    t2 = n * (mean - HALF) ** 2 / var
    t = math.sqrt(to_float(t2))
    if mean < HALF:
        t = -t
    return mean, var, t2, t


def beta_inc(a, b, x):
    """Regularized incomplete beta I_x(a, b): Lentz's continued fraction on the convergent side."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    if x > (a + 1.0) / (a + b + 2.0):
        return 1.0 - beta_inc(b, a, 1.0 - x)
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)) / a
    tiny = 1e-300
    c, d = 1.0, 1.0 - (a + b) * x / (a + 1.0)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 10000):
        num = m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m))
        d = 1.0 + num * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + num / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        num = -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))
        d = 1.0 + num * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + num / c
        c = c if abs(c) > tiny else tiny
        step = d * c
        h *= step
        if abs(step - 1.0) < 1e-16:
            break
    return front * h


def upper_tail(t, df):
    """Section 8.2: P(T_df >= t)."""
    if t == math.inf:
        return 0.0
    if t == -math.inf:
        return 1.0
    if t == 0.0:
        return 0.5
    t2 = t * t
    if abs(t) <= 1.0:
        half = 0.5 * beta_inc(0.5, df / 2, t2 / (df + t2))
        p = 0.5 - half if t > 0 else 0.5 + half
    else:
        half = 0.5 * beta_inc(df / 2, 0.5, df / (df + t2))
        p = half if t > 0 else 1.0 - half
    return min(1.0, max(0.0, p))


def replicates(rows, v):
    """Section 8.5: sorted exact replicates; a common denominator keeps the sums integral."""
    den = 1
    for x in v:
        den = den * x.denominator // math.gcd(den, x.denominator)
    num = [x.numerator * (den // x.denominator) for x in v]
    sums = sorted(sum([num[i] for i in row]) for row in rows)
    return [Fraction(s, den * len(rows[0])) for s in sums]


# ---------------------------------------------------------------- input checks (section 3.6)

def is_int(x):
    return type(x) is int


def load(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def input_checks(inp, run, files, attempts):
    """Every check but the presence rule of the bootstrap file; returns a list of entries."""
    checks = []

    def rec(name, ok, file=None, attempt=None, reason=None):
        checks.append({"check": name, "file": None if ok else file, "attempt": attempt, "passed": bool(ok),
                       "reason": None if ok else reason})

    man = load(os.path.join(inp, "MANIFEST.json"))
    bad = []
    if man.get("format") != "tesaron-v0.6-prr-inputs-1":
        bad.append(("MANIFEST.json", "wrong format string"))
    for name, digest in sorted(man["files"].items()):
        p = os.path.join(inp, name)
        if not os.path.isfile(p):
            bad.append((name, "listed file does not exist"))
            continue
        with open(p, "rb") as fh:
            if hashlib.sha256(fh.read()).hexdigest() != digest:
                bad.append((name, "SHA-256 differs from the manifest"))
    for name in sorted(os.listdir(inp)):
        if name != "MANIFEST.json" and name not in man["files"]:
            bad.append((name, "file is not listed in the manifest"))
    if bad:
        for name, why in bad:
            rec("manifest", False, name, None, why)
    else:
        rec("manifest", True)

    bad = []
    want = ["attempt_%02d.json" % i for i in range(len(files))]
    if files != want:
        for name in sorted(set(files) ^ set(want)):
            bad.append((name, "attempt files are not contiguous from 00"))
    if len(files) > run["max_attempts"]:
        bad.append((files[-1], "more attempt files than max_attempts"))
    for name, d in attempts:
        if not is_int(d.get("attempt")) or name != "attempt_%02d.json" % d["attempt"]:
            bad.append((name, "attempt field differs from the file index"))
    if bad:
        for name, why in bad:
            rec("attempt_files", False, name, None, why)
    else:
        rec("attempt_files", True)

    for name, d in attempts:
        if d["stage_status"] != "valid":
            continue
        k = d["attempt"]
        vocab = d["vocabulary"]
        rel = {a for a in vocab if not is_class(parse_atom(a)[0])}
        sp = d["split_permutation"]
        vals = sp["values"]
        ok = isinstance(vals, list) and all(is_int(x) for x in vals) and sorted(vals) == list(range(len(rel)))
        prov = sp["provenance"].get("role") == "split" and is_int(sp["provenance"].get("attempt")) and sp["provenance"]["attempt"] == k
        rec("split_permutation", ok and prov, name, k,
            "values are not a permutation of 0..n-1" if not ok else "wrong provenance role or attempt")
        why = None
        ids = [r["row_id"] for r in d["reports"]]
        if any(r["atom"] not in rel for r in d["reports"]):
            why = "a report on an atom that is no relation atom of the vocabulary"
        elif any(r["source"] not in d["sources"] for r in d["reports"]):
            why = "a report of an unknown source"
        elif len(set(ids)) != len(ids):
            why = "row ids are not distinct"
        rec("reports", why is None, name, k, why)
        rec("truth", set(d["truth"]) == set(vocab), name, k, "keys differ from the vocabulary")
        why = None
        for r in d["rules"]:
            body_vars = {a for b in r["body"] for a in b["args"] if is_var(a)}
            if any(is_var(a) and a not in body_vars for a in r["head"]["args"]):
                why = "rule %s has a head variable that is not in its body" % r["id"]
        rec("rules", why is None, name, k, why)
        s = d["sources"]
        rec("sources", len(s) == 8 and len(set(s)) == 8 and s == sorted(s), name, k, "not 8 distinct sorted names")
    return checks


def bootstrap_check(boot, n_selected, n_required):
    """(entry, usable rows or None)."""
    ok = lambda why=None: {"check": "bootstrap", "file": None if why is None else "BOOTSTRAP.json", "attempt": None,
                           "passed": why is None, "reason": why}
    need = n_selected == n_required
    if boot is None:
        return ok("absent although n_required worlds were selected" if need else None), None
    rows = boot.get("rows")
    good = isinstance(rows, list) and len(rows) == 10000 and all(
        isinstance(r, list) and len(r) == 30 and all(is_int(x) and 0 <= x <= 29 for x in r) for r in rows)
    prov = boot.get("provenance", {})
    if not good:
        return ok("not 10000 rows of 30 integers between 0 and 29"), None
    if prov.get("role") != "bootstrap" or not is_int(prov.get("index")) or prov["index"] != 0:
        return ok("wrong provenance role or index"), rows
    if not need:
        return ok("present although fewer than n_required worlds were selected"), None
    return ok(), rows


# ---------------------------------------------------------------- driver

def job_attempt(args):
    path, run = args
    return World(load(path), run).attempt_record()


def job_world(args):
    path, run, f6_ok, contested = args
    return World(load(path), run).full(f6_ok, contested)


def main(task):
    inp = os.path.join(task, "inputs")
    out = os.path.join(task, "output")
    run = load(os.path.join(inp, "RUN.json"))
    n_req, max_att, f6_ok = run["n_required"], run["max_attempts"], run["f6_ok"]
    if float.fromhex(run["t_crit"]) != float.fromhex(CRIT_HEX):
        raise SystemExit("t_crit of RUN.json differs from the instructions")
    files = sorted(n for n in os.listdir(inp) if re.match(r"^attempt_.*\.json$", n))
    attempts = [(n, load(os.path.join(inp, n))) for n in files]
    checks = input_checks(inp, run, files, attempts)
    with open(os.path.join(inp, "MANIFEST.json"), "rb") as fh:
        man_sha = hashlib.sha256(fh.read()).hexdigest()

    with ProcessPoolExecutor() as pool:
        # section 6
        valid = [n for n, d in attempts if d["stage_status"] == "valid"]
        recs = dict(zip(valid, pool.map(job_attempt, [(os.path.join(inp, n), run) for n in valid])))
        att = []
        for n, d in attempts:
            att.append(recs[n] if n in recs else {"attempt": d["attempt"], "status": d["stage_status"],
                                                  "validity_reason": d.get("validity_reason"), "assignment": None,
                                                  "folds": None, "failures": None})
        elig = [i for i, a in enumerate(att) if a["status"] == "eligible"]
        sel = elig[:n_req]
        complete = len(sel) == n_req
        counts = {k: sum(a["status"] == k for a in att) for k in ("generation_failed", "invalid", "ineligible", "eligible")}
        stop = (complete and sel[-1] == len(att) - 1) or (len(elig) < n_req and len(att) == max_att)
        selection = {"selected": [att[i]["attempt"] for i in sel], "n_attempts": len(att), "n_eligible": len(sel),
                     "n_required": n_req, "max_attempts": max_att, "counts": counts, "stop_rule_holds": stop}

        bp = os.path.join(inp, "BOOTSTRAP.json")
        entry, rows = bootstrap_check(load(bp) if os.path.isfile(bp) else None, len(sel), n_req)
        checks.insert(2 if checks[1]["check"] == "attempt_files" else len(checks), entry)

        # sections 7, 9, 10, 11, 13 per world
        done = list(pool.map(job_world, [(os.path.join(inp, files[i]), run, f6_ok, not complete) for i in sel]))

    worlds = [r for r, _, _ in done]
    vals = [v for _, v, _ in done]
    notes = [x for _, _, ns in done for x in ns]

    # section 8
    h1 = boot = None
    t_rev = None
    mirror_ok = all(v["mirror_ok"] for v in vals)
    outcome = "not_enough_eligible_worlds"
    if complete:
        m_l = [v["w"]["L"]["macro"] for v in vals]
        mean, var, t2, t = t_stat(m_l)
        c2 = Fraction(float.fromhex(CRIT_HEX)) ** 2
        reject = mean > HALF and (var == 0 or t2 >= c2)
        h1 = {"n": n_req, "df": n_req - 1, "mean": fr(mean), "variance": fr(var), "degenerate": var == 0,
              "t_squared": fr(t2), "t": db(t), "p": db(upper_tail(t, n_req - 1)), "crit": CRIT_HEX, "reject": reject}
        outcome = "supported" if reject else "not_supported"
        t_rev = t_stat([v["m_rev"] for v in vals])[3]
        if t_rev != -t:
            mirror_ok = False
        if rows is not None:
            lb = replicates(rows, m_l)[500 - 1]
            boot = {"lower_bound": fr(lb), "discordant": (lb > HALF) != reject}
    mirror = {"status": "NOT_EVALUABLE" if not vals else "PASS" if mirror_ok else "FAIL", "t_rev": db(t_rev)}

    # section 12
    components = {g: summary([v["w"]["L"][g] for v in vals]) for g in GROUPS}
    h3 = {"n": len(vals), "summaries": {k: summary([v["h2"][k]["H3"] for v in vals]) for k in LEVELS}} if f6_ok else None

    # section 11
    summ = {k: {q: summary([v["h2"][k][q] for v in vals]) if q == "H2" or f6_ok else None for q in ("H2", "H3", "Het")}
            for k in LEVELS}
    ident = None
    if f6_ok and vals:
        ident = {}
        for k in LEVELS:
            m = {q: sum((v["h2"][k][q] for v in vals), Fraction(0)) / len(vals) for q in ("H2", "H3", "Het")}
            ident[k] = m["H2"] == m["H3"] + m["Het"]
    inter = None
    if complete and rows is not None:
        def pair(q):
            b = replicates(rows, [v["h2"]["macro"][q] for v in vals])
            return [fr(b[250 - 1]), fr(b[9750 - 1])]
        inter = {"H2": pair("H2"), "Het": pair("Het") if f6_ok else None}
    h2 = {"n": len(vals), "summaries": summ, "mean_identity": ident, "intervals": inter}

    # section 13
    partial = None
    if not complete:
        inel = [a for a in att if a["status"] == "ineligible"]
        con = {}
        for typ in ("D|OC", "D|OR"):
            pr = [v["contested"][typ]["proportion"] for v in vals if v["contested"][typ]["proportion"] is not None]
            con[typ] = {"n_evaluable": len(pr), "summary": summary(pr)}
        partial = {"eligibility_rate": fr(Fraction(len(sel), len(att))) if att else None,
                   "validity_reasons": dict(Counter(a["validity_reason"] for a in att if a["status"] == "invalid")),
                   "ineligible_components": {g: sum(any(x[1] == g for x in a["failures"]) for a in inel) for g in GROUPS},
                   "contested": con}

    result = {"format": "tesaron-v0.6-prr-result-1", "inputs_manifest_sha256": man_sha, "f6_ok": f6_ok, "attempts": att,
              "selection": selection, "outcome": outcome, "worlds": worlds, "h1": h1, "mirror": mirror, "bootstrap": boot,
              "components": components, "h3": h3, "h2": h2, "partial": partial}
    with open(os.path.join(out, "PRR_RESULT.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False, allow_nan=False)
        fh.write("\n")
    with open(os.path.join(out, "INPUT_CHECKS.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"format": "tesaron-v0.6-prr-input-checks-1", "manifest_sha256": man_sha, "checks": checks}, fh, indent=1)
        fh.write("\n")
    print("written; failed input checks: %d; score notes: %d" % (sum(not c["passed"] for c in checks), len(notes)))
    for x in notes:
        print("NOTE", x)
    for c in checks:
        if not c["passed"]:
            print("FAILED", c)


if __name__ == "__main__":
    main(sys.argv[1])
