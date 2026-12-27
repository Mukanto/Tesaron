"""The hand-made A/B example of the evaluation chain (design section 5): inputs and expected values.

Written from the definitions only (plan, design, S2 sections 2.6, 3.9 and 4); imports nothing of the project, so it is an
independent second implementation. A seeded search picks small worlds in which every quantity of interest is non-trivial;
everything else is exact arithmetic. Output: ORNEK_AB.json."""
import itertools, json, random, sys
from fractions import Fraction as F
from pathlib import Path
S = range(8); OPP = {"POS": "NEG", "NEG": "POS"}
R_TRUE = [F(x, 1000) for x in (905, 612, 760, 688, 951, 843, 799, 655)]          # by source 0..7
# rows of the feature in quarters; entities 0 and 1 are observed in class 0, entities 2 and 3 in class 1
FEAT = [[-8]*8, [-8]*7+[-9], [8]*8, [8]*7+[7]]

def fit(feat):
    rows = [q/4 for e in feat for q in e]; c = [-2.0, 2.0]; eta = 2*.25**2
    u = lambda x, k, c: 1/(1+(x-c[k])**2/eta)
    for _ in range(1000):
        new = [sum(u(x, k, c)**2*x for x in rows)/sum(u(x, k, c)**2 for x in rows) for k in (0, 1)]
        shift = max(abs(a-b) for a, b in zip(new, c)); c = new
        if shift < 1e-6: break
    means = [sum(e)/len(e)/4 for e in feat]
    return [[u(m, k, c) for k in (0, 1)] for m in means]

def rules():                                                                       # (head, premises) on one ordered pair (x, y)
    for x, y in itertools.permutations(range(4), 2):
        a = lambda p: ("r", p, x, y); c = lambda k: ("c", k, x)
        yield ("POS", a(1)), (("POS", c(0)), ("POS", a(0)))
        yield ("NEG", a(1)), (("POS", c(0)), ("NEG", a(0)))
        yield ("NEG", a(1)), (("POS", c(1)), ("POS", a(0)))
        yield ("POS", a(1)), (("POS", c(1)), ("NEG", a(0)))
        for s2, s3, h in (("NEG", "NEG", "NEG"), ("NEG", "POS", "POS"), ("POS", "NEG", "POS"), ("POS", "POS", "NEG")):
            yield (h, a(4)), ((s2, a(2)), (s3, a(3)))
RULES = list(rules())

def closure(facts, rl):
    f = set(facts); grew = True
    while grew:
        grew = False
        for h, body in rl:
            if h not in f and all(b in f for b in body): f.add(h); grew = True
    return f
conflicts = lambda f: {a for q, a in f if q == "POS" and ("NEG", a) in f}

def degrees(reports, typ, rl, use_class=True):
    cls = [("POS", ("c", k, e)) for e in range(4) for k in (0, 1) if typ[e][k] >= .7] if use_class else []
    supply = {}
    for r in reports: supply[r[1:]] = supply.get(r[1:], 0)+1
    facts = set(supply) | set(cls); base = conflicts(closure(facts, rl)); n = [0]*8; c = [0]*8
    for r in reports:
        n[r[0]] += 1
        if supply[r[1:]] == 1 and conflicts(closure(facts-{r[1:]}, rl)) != base: c[r[0]] += 1
    return n, c, [F(n[s]-c[s]+1, n[s]+2) for s in S]

def scores(reports, typ, d):
    f = {("POS", ("c", k, e)): typ[e][k] for e in range(4) for k in (0, 1)}
    for s, q, a in reports: f[q, a] = max(f.get((q, a), 0), float(d[s]))
    grew = True
    while grew:
        grew = False
        for h, body in RULES:
            if all(b in f for b in body):
                v = min(f[b] for b in body)
                if v > f.get(h, 0): f[h] = v; grew = True
    rep = {r[1:] for r in reports}
    return {k: (v, "OC" if k[1][0] == "c" else "OR" if k in rep else "D") for k, v in f.items()}

def auc(sc, true, comp):
    a = [v for k, (v, g) in sc.items() if g == comp and (k[1] in true) == (k[0] == "POS")]
    b = [v for k, (v, g) in sc.items() if g == comp and (k[1] in true) != (k[0] == "POS")]
    return F(sum(2*(x > y)+(x == y) for x in a for y in b), 2*len(a)*len(b)), len(a), len(b)

def G(d, a): return sum(((d[i] > d[j])-(d[i] < d[j]))*(a[i]-a[j]) for i, j in itertools.combinations(S, 2))/28

def permutation_means(reports, typ, true, d):
    """Mean AUC_OR and AUC_D over all 8! assignments of the eight values of d."""
    tot = {"OR": F(0), "D": F(0)}; memo = {}
    for p in itertools.permutations(S):
        dd = tuple(d[i] for i in p)
        if dd not in memo: sc = scores(reports, typ, dd); memo[dd] = [auc(sc, true, c)[0] for c in ("OR", "D")]
        for c, v in zip(("OR", "D"), memo[dd]): tot[c] += v
    return {c: v/40320 for c, v in tot.items()}

def world(rng, topics, err):
    """Reports (source, sign, atom) and the true atoms of a small world with the arrangements C, R and E."""
    tcls = [0, 0, 1, 0]                                                            # entity 3 is observed in the wrong class
    true = {("c", tcls[e], e) for e in range(4)}; reports = []; pairs = list(itertools.permutations(range(4), 2)); rng.shuffle(pairs)
    def say(s, atom, value):
        v = value ^ (rng.random() < err[s]); reports.append((s, "POS" if v else "NEG", atom))
        if value: true.add(atom)
    for kind, (x, y) in zip(topics, pairs):
        a = lambda p: ("r", p, x, y); b = rng.random() < .5; b2 = rng.random() < .5; i, j, k = rng.sample(S, 3)
        if kind == "C": say(i, a(0), b); say(j, a(1), b == (tcls[x] == 0))
        if kind == "R": say(i, a(2), b); say(j, a(3), b2); say(k, a(4), b != b2)
        if kind == "E": say(i, a(2), b); say(j, a(2), b)
        if kind == "e": say(i, a(2), b)
    return reports, true

def evaluate(A, B, trueB, r):
    typ = fit(FEAT); out = {}
    arms = {"rules": degrees(A, typ, RULES), "no_rules": degrees(A, typ, []), "no_class": degrees(A, typ, RULES, False)}
    acc = [F(sum((x[2] in trueB) == (x[1] == "POS") for x in B if x[0] == s), sum(x[0] == s for x in B)) for s in S]
    out["arms"] = {k: {"n": v[0], "c": v[1], "d": [str(x) for x in v[2]]} for k, v in arms.items()}; out["accuracy_B"] = [str(x) for x in acc]
    val = {}
    for name, d in (("learned", arms["rules"][2]), ("true", r)):
        sc = scores(B, typ, d); m = permutation_means(B, typ, trueB, d); u = {c: auc(sc, trueB, c) for c in ("OR", "D")}
        val[name] = {"G": G(d, acc), "Delta": sum(u[c][0]-m[c] for c in m)/2}
        out[name] = {"AUC_OR": str(u["OR"][0]), "AUC_D": str(u["D"][0]), "AUC_OC": str(auc(sc, trueB, "OC")[0]), "mean_AUC_OR": str(m["OR"]), "mean_AUC_D": str(m["D"]),
                     "M": str((u["OR"][0]+u["D"][0])/2), "Delta": str(val[name]["Delta"]), "G": str(val[name]["G"]), "counts": {c: u[c][1:] for c in u},
                     "statements": [[c, q, list(a), v, (a in trueB) == (q == "POS")] for (q, a), (v, c) in sorted(sc.items(), key=lambda t: (t[1][1], t[0][1], t[0][0]))]}
    g0 = G(arms["no_rules"][2], acc); out["G_no_rules"] = str(g0)
    out["C2"] = str(val["learned"]["G"]-val["true"]["G"]/2); out["C4"] = str(val["learned"]["Delta"]-val["true"]["Delta"]/2); out["K"] = str(val["learned"]["G"]-g0)
    return out

def search():
    for seed in range(200000):
        rng = random.Random(seed); err = [1-float(x) for x in R_TRUE]
        A, tA = world(rng, "CCCCRRRREEEe", [min(.5, 1.3*e) for e in err]); B, tB = world(rng, "CCCCRRReE", [min(.5, 1.5*e) for e in err])
        if {x[0] for x in A} != set(S) or {x[0] for x in B} != set(S): continue
        typ = fit(FEAT); L = degrees(A, typ, RULES); Z = degrees(A, typ, []); N = degrees(A, typ, RULES, False)
        if sum(Z[1]) == 0 or len(set(L[2])) < 8 or len({tuple(L[2]), tuple(Z[2]), tuple(N[2])}) < 3: continue
        sc = scores(B, typ, L[2]); lab = lambda c: [(v < .02, (k[1] in tB) == (k[0] == "POS")) for k, (v, g) in sc.items() if g == c]
        if len(set(l for _, l in lab("OR"))) < 2 or {(True, True), (True, False)} - set(lab("D")) or not {(False, True), (False, False)} <= set(lab("D")): continue
        acc = [F(sum((x[2] in tB) == (x[1] == "POS") for x in B if x[0] == s), sum(x[0] == s for x in B)) for s in S]
        if len(set(acc)) < 4: continue
        g = [G(d, acc) for d in (L[2], R_TRUE, Z[2])]
        if min(g) <= 0 or g[0]-g[1]/2 == 0 or g[0] == g[2]: continue
        return seed, A, tA, B, tB
if __name__ == "__main__":
    seed, A, tA, B, tB = search(); typ = fit(FEAT); print("seed", seed, "reports", len(A), len(B), "typicalities", [[round(v, 6) for v in t] for t in typ])
    res = evaluate(A, B, tB, R_TRUE); ren = [3, 0, 5, 1, 7, 2, 4, 6]                  # source s of A is called ren[s]
    A2 = [(ren[s], q, a) for s, q, a in A]; res2 = evaluate(A2, B, tB, R_TRUE)
    doc = {"features_quarters": FEAT, "prototypes_quarters": [[-8], [8]], "sigma_quarters": 1, "reliabilities_thousandths": [int(1000*x) for x in R_TRUE], "A_reports": A, "B_reports": B,
           "B_true_atoms": sorted(tB), "typicalities": typ, "expected": res, "rename_only_A": {"new_name_of_source": ren, "expected": {k: res2[k] for k in ("arms", "accuracy_B", "C2", "C4", "K")} | {"learned": {k: res2["learned"][k] for k in ("G", "Delta", "AUC_OR", "AUC_D")}}}}
    Path(sys.argv[1]).write_text(json.dumps(doc, indent=1), encoding="utf-8")
    for k in ("arms", "accuracy_B", "C2", "C4", "K", "G_no_rules"): print(k, res[k])
    for k in ("learned", "true"): print(k, {a: b for a, b in res[k].items() if a != "statements"})
    print("only A renamed:", res2["C2"], res2["C4"], res2["K"])
