"""Auditor's own implementation (standard library only; imports nothing of the project)."""
import heapq, math
from collections import defaultdict
from fractions import Fraction as F
GR = ("OC", "OR", "D")
isvar = lambda a: a[:1].isupper()
def parse_atom(t):
    p, rest = t.split("(", 1); return (p, tuple(rest[:-1].split(",")))
def atom_text(a): return f"{a[0]}({','.join(a[1])})"
def claim_text(f): return f"{f[0]} {f[1]}({','.join(f[2])})"
def parse_rules(rs):
    lit = lambda l: (l["channel"], l["pred"], tuple(l["args"]))
    return [(r["id"], lit(r["head"]), [lit(b) for b in r["body"]]) for r in rs]
def bind(lit, args, th):
    if len(lit[2]) != len(args): return None
    n = dict(th)
    for a, v in zip(lit[2], args):
        if isvar(a):
            if n.setdefault(a, v) != v: return None
        elif a != v: return None
    return n
def ground(lit, th): return (lit[0], lit[1], tuple(th[a] if isvar(a) else a for a in lit[2]))
def closure_with_instances(facts, rules, vocab):
    """(closure, set of (rule id, head, body)) by a worklist: every new fact is joined with the facts known so far."""
    known = set(); by = defaultdict(list); inst = set(); todo = [f for f in facts if (f[1], f[2]) in vocab]
    seen = set(todo)
    while todo:
        f = todo.pop(); known.add(f); by[(f[0], f[1])].append(f)
        for rid, head, body in rules:
            for i, lit in enumerate(body):
                if (lit[0], lit[1]) != (f[0], f[1]): continue
                th0 = bind(lit, f[2], {})
                if th0 is None: continue
                thetas = [th0]
                for j, l2 in enumerate(body):
                    if j == i: continue
                    thetas = [t2 for t in thetas for g in by[(l2[0], l2[1])] if (t2 := bind(l2, g[2], t)) is not None]
                for th in thetas:
                    h = ground(head, th)
                    if (h[1], h[2]) not in vocab: continue
                    inst.add((rid, h, tuple(ground(b, th) for b in body)))
                    if h not in seen: seen.add(h); todo.append(h)
    return known, inst
class Graph:
    """Ground instances as a hypergraph: reachability and widest derivations."""
    def __init__(self, inst):
        self.ins = [(h, tuple(set(b))) for _, h, b in inst]; self.use = defaultdict(list)
        for k, (_, b) in enumerate(self.ins):
            for f in b: self.use[f].append(k)
    def reach(self, start):
        need = {}; got = set(start); st = list(start)
        while st:
            f = st.pop()
            for k in self.use.get(f, ()):
                h, b = self.ins[k]; need[k] = need.get(k, len(b)) - 1
                if need[k] == 0 and h not in got: got.add(h); st.append(h)
        return got
    def widest(self, init):
        """{fact: score}: facts are settled in descending order of score (a head's score is the least of its body's)."""
        done = {}; need = {}; heap = [(-v, f) for f, v in init.items()]; heapq.heapify(heap)
        while heap:
            nv, f = heapq.heappop(heap)
            if f in done: continue
            done[f] = -nv
            for k in self.use.get(f, ()):
                h, b = self.ins[k]; need[k] = need.get(k, len(b)) - 1
                if need[k] == 0 and h not in done: heapq.heappush(heap, (nv, h))
        return done
def conflicts(cl): return frozenset((p, a) for c, p, a in cl if c == "POS" and ("NEG", p, a) in cl)
def s12(reports, classfacts, rules, vocab, sources):
    """reports: [(row_id, source, fact)]"""
    sup = defaultdict(int)
    for _, _, f in reports: sup[f] += 1
    for f in classfacts: sup[f] += 1
    cl, inst = closure_with_instances(set(sup), rules, vocab); g = Graph(inst); base = conflicts(cl)
    imp = sorted(rid for rid, _, f in reports if sup[f] == 1 and conflicts(g.reach([x for x in sup if x != f])) != base)
    I = set(imp); out = {}
    for s in sources:
        n = sum(1 for r in reports if r[1] == s); c = sum(1 for r in reports if r[1] == s and r[0] in I)
        out[s] = (n, c, F(n - c + 1, n + 2))
    M = [sum(1 for r in reports if r[1] == s and sup[r[2]] == 1) for s in sources]
    return out, imp, M, cl
def auc_counts(good, bad):
    cnt = defaultdict(lambda: [0, 0])
    for x in good: cnt[x][0] += 1
    for x in bad: cnt[x][1] += 1
    below = wins = ties = 0
    for x in sorted(cnt):
        g, b = cnt[x]; wins += g * below; ties += g * b; below += b
    return len(good), len(bad), wins, ties
def auc(good, bad):
    a, b, w, t = auc_counts(good, bad)
    return None if not a or not b else F(2 * w + t, 2 * a * b)
def comp_auc(sc, gr, lab, keep=None):
    out = {}
    for g in GR:
        cs = [c for c in gr if gr[c] == g and (keep is None or keep[c])]
        out[g] = auc([sc[c] for c in cs if lab[c]], [sc[c] for c in cs if not lab[c]])
    return out
def macro(c): return None if any(c[g] is None for g in GR) else sum(c[g] for g in GR) / 3
def mean(v):
    v = list(v); return None if any(x is None for x in v) else sum(v, F(0)) / len(v)
def u4(vals):
    x = sorted(vals); n = len(x)
    med = lambda y: y[len(y) // 2] if len(y) % 2 else (y[len(y) // 2 - 1] + y[len(y) // 2]) / 2
    if not n: return dict(n=0, mean=None, variance=None, sd=None, median=None, q1=None, q3=None)
    m = sum(x, F(0)) / n; v = sum((a - m) ** 2 for a in x) / (n - 1) if n > 1 else None; h = (n + 1) // 2
    return dict(n=n, mean=m, variance=v, sd=None if v is None else math.sqrt(float(v)), median=med(x), q1=med(x[:h]), q3=med(x[-h:]))
def t_upper(t, df):
    """P(T_df >= t) by Simpson integration of the density in theta (t = sqrt(df) tan theta): p = c * int cos^(df-1)."""
    if math.isinf(t): return 0.0 if t > 0 else 1.0
    th = math.atan(t / math.sqrt(df)); c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(math.pi)
    a, b, n = th, math.pi / 2, 20000; h = (b - a) / n
    s = math.fsum((4 if k % 2 else 2) * math.cos(a + k * h) ** (df - 1) for k in range(1, n)) + math.cos(a) ** (df - 1) + max(0.0, math.cos(b)) ** (df - 1)
    return c * s * h / 3
class World:
    """Everything of one valid attempt from its F3_INPUTS file."""
    def __init__(self, doc):
        self.i = doc["attempt"]; self.src = doc["sources"]; self.vocab = {parse_atom(t) for t in doc["vocabulary"]}
        self.rules = parse_rules(doc["rules"]); self.truth = {parse_atom(k): v for k, v in doc["truth"].items()}
        self.rep = [(r["row_id"], r["source"], (r["polarity"], *parse_atom(r["atom"]))) for r in doc["reports"]]
        self.cu = {parse_atom(u["atom"]): (u["status"], float(u["mu_pos"]), float(u["mu_neg"])) for u in doc["class_units"]}
        rel = sorted(a for a in self.vocab if not a[0].startswith("c")); self.rel = rel
        self.perm = doc["split_permutation"]["values"]; self.seed = doc["split_permutation"]["provenance"]["seed"]
        self.fold = {rel[v]: j % 4 for j, v in enumerate(self.perm)}
        self.cfacts = [("POS", *a) for a, (st, p, n) in self.cu.items() if st == "OBSERVED" and p >= 0.7]
        self.cinit = {}
        for a, (st, p, n) in self.cu.items():
            if st == "NOT_COMPUTED" or a not in self.vocab: continue
            if p > 0: self.cinit[("POS", *a)] = p
            if n > 0: self.cinit[("NEG", *a)] = n
        self.f = [self._fold(k) for k in range(4)]
    def label(self, f): return self.truth[(f[1], f[2])] is (f[0] == "POS")
    def init(self, deg, ev, cls=None):
        out = dict(self.cinit if cls is None else cls)
        for _, s, f in ev: out[f] = max(out.get(f, 0.0), deg[s])
        return out
    def _fold(self, k):
        ev = [r for r in self.rep if self.fold[(r[2][1], r[2][2])] == k]; tr = [r for r in self.rep if self.fold[(r[2][1], r[2][2])] != k]
        start = set(self.cinit) | {f for _, _, f in ev}
        U, inst = closure_with_instances(start, self.rules, self.vocab); reported = {f for _, _, f in ev}
        gr = {}
        for c in U:
            a = (c[1], c[2])
            if a[0].startswith("c"):
                u = self.cu.get(a); gr[c] = "OC" if c[0] == "POS" and u and u[0] == "OBSERVED" and u[1] > 0 else "D"
            else: gr[c] = "OR" if c in reported else "D"
        return dict(ev=ev, tr=tr, U=U, inst=inst, g=Graph(inst), gr=gr, lab={c: self.label(c) for c in U})
    def failures(self):
        return [[k, g] for k, f in enumerate(self.f) for g in GR if {f["lab"][c] for c in f["U"] if f["gr"][c] == g} != {True, False}]
    def score(self, k, deg): return self.f[k]["g"].widest(self.init(deg, self.f[k]["ev"]))
def matchings(items):
    if not items: yield []; return
    a = items[0]
    for i in range(1, len(items)):
        for m in matchings(items[1:i] + items[i + 1:]): yield [(a, items[i])] + m
def zrank(v): return [(F(sum(1 for y in v if y < x)) + F(sum(1 for y in v if y == x) + 1, 2) - 1) / 7 for x in v]
def s_arm(w, k, degL, trM, trn):
    f = w.f[k]; src = w.src
    one = {c: 1.0 for c in w.cinit}
    base = f["g"].widest(w.init({s: 1.0 for s in src}, f["ev"], one)); kOR, kD = [], []
    for s in src:
        low = f["g"].widest(w.init({t: 0.5 if t == s else 1.0 for t in src}, f["ev"], one))
        kOR.append(sum(1 for c in f["U"] if f["gr"][c] == "OR" and low[c] < base[c])); kD.append(sum(1 for c in f["U"] if f["gr"][c] == "D" and low[c] < base[c]))
    rs = defaultdict(set)
    for _, s, x in f["ev"]: rs[x].add(s)
    heads = {s: set() for s in src}
    for rid, h, b in f["inst"]:
        if rid == "R1" and f["gr"][h] == "OC":
            prem = [x for x in b if not x[1].startswith("c")]; q = rs.get(prem[0], set())
            if len(q) == 1: heads[next(iter(q))].add(h)
    feats = dict(M=trM, n=trn, rOC=[len(heads[s]) for s in src], kOR=kOR, kD=kD)
    z = {q: zrank(v) for q, v in feats.items()}; wt = dict(M=F(1, 4), n=F(1, 4), rOC=F(1, 6), kOR=F(1, 6), kD=F(1, 6))
    d = lambda a, b: sum(wt[q] * abs(z[q][a] - z[q][b]) for q in z)
    best = None
    for m in matchings(list(range(8))):
        t = sum(d(a, b) for a, b in m)
        if best is None or t < best[0]: best = (t, m)
    perms = []
    for c in range(16):
        dg = dict(degL)
        for j, (a, b) in enumerate(best[1]):
            if c >> j & 1: dg[src[a]], dg[src[b]] = degL[src[b]], degL[src[a]]
        perms.append(w.score(k, dg))
    return feats, best[1], [d(a, b) for a, b in best[1]], best[0], perms
