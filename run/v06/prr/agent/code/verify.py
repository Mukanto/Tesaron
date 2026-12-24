"""Self-check of PRR_RESULT.json by a second set of algorithms (does not import prr.py).

Grounding over all entities + counting propagation in place of joins, an incremental threshold sweep in place of the
max-min fixed point, pair loops for the AUCs, a scan of all 8-permutations for the matching, other formulas for the
statistics and the closed form of the t tail. Usage: python -B verify.py <task folder> [result file]. Prints the names of the parts
that differ, never a value of the result.
"""
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as Q
from itertools import permutations, product

G = ("OC", "OR", "D")
LV = ("macro", "OC", "OR", "D")


def load(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def s(q):
    return None if q is None else "%d/%d" % (q.numerator, q.denominator)


class W:
    def __init__(self, d, res):
        self.d, self.err = d, []
        self.k = d["attempt"]
        self.res = res
        vocab = d["vocabulary"]
        self.ids = {}
        for a in vocab:
            for ch in ("POS", "NEG"):
                self.ids[ch + " " + a] = len(self.ids)
        self.names = list(self.ids)
        ents = sorted({x for a in vocab for x in a[a.index("(") + 1:-1].split(",")})
        clauses = set()
        self.r1 = set()
        for r in d["rules"]:
            lits = r["body"] + [r["head"]]
            vs = sorted({a for l in lits for a in l["args"] if "A" <= a[0] <= "Z"})
            for combo in product(ents, repeat=len(vs)):
                m = dict(zip(vs, combo))
                txt = ["%s %s(%s)" % (l["channel"], l["pred"], ",".join(m.get(a, a) for a in l["args"])) for l in lits]
                if all(t in self.ids for t in txt):
                    c = (self.ids[txt[-1]], frozenset(self.ids[t] for t in txt[:-1]))
                    clauses.add(c)
                    if r["id"] == "R1":
                        self.r1.add(c)
        self.heads = [c[0] for c in clauses]
        self.size = [len(c[1]) for c in clauses]
        self.watch = [[] for _ in self.names]
        for i, c in enumerate(clauses):
            for b in c[1]:
                self.watch[b].append(i)

    def need(self, name, a, b):
        if a != b:
            self.err.append("attempt %d: %s" % (self.k, name))

    def sweep(self, degree):
        """{fact id: score}: add the initial facts by falling degree, propagate after each level."""
        left = {}
        score = {}
        order = sorted(degree, key=lambda f: -degree[f])
        for f0 in order:
            lam = degree[f0]
            todo = [f0]
            while todo:
                f = todo.pop()
                if f in score:
                    continue
                score[f] = lam
                for c in self.watch[f]:
                    k = left.get(c, self.size[c]) - 1
                    left[c] = k
                    if k == 0:
                        todo.append(self.heads[c])
        return score

    def conflicts(self, facts):
        cl = self.sweep(dict.fromkeys(facts, 1.0))
        return {f >> 1 for f in cl if (f ^ 1) in cl}   # POS and NEG ids of an atom are 2k and 2k+1

    def run(self, run):
        d, ids = self.d, self.ids
        truth = d["truth"]
        att = self.res["att"]
        world = self.res["world"]
        rel = [a for a in d["vocabulary"] if a[0] != "c"]
        rel.sort(key=lambda a: (a[:a.index("(")], a[a.index("(") + 1:-1].split(",")))
        fold = {}
        for j, v in enumerate(d["split_permutation"]["values"]):
            fold[rel[v]] = j % 4
        self.need("assignment", att["assignment"], fold)
        src = d["sources"]
        units = [u for u in d["class_units"] if u["status"] != "NOT_COMPUTED" and u["atom"] in truth]
        cls = {}
        for u in units:
            for ch, key in (("POS", "mu_pos"), ("NEG", "mu_neg")):
                if float(u[key]) > 0:
                    cls[ids[ch + " " + u["atom"]]] = float(u[key])
        oc = {"POS " + u["atom"] for u in units if u["status"] == "OBSERVED" and float(u["mu_pos"]) > 0}
        cfacts = {ids["POS " + u["atom"]] for u in units if u["status"] == "OBSERVED" and float(u["mu_pos"]) >= 0.7}
        fails = []
        arms = {"L": [], "E": [], "S": []}
        for f in range(4):
            ev = [r for r in d["reports"] if fold[r["atom"]] == f]
            tr = [r for r in d["reports"] if fold[r["atom"]] != f]
            rep = {}
            for r in ev:
                rep.setdefault(ids[r["polarity"] + " " + r["atom"]], set()).add(r["source"])

            def init(deg, one=False):
                out = {k: (1.0 if one else v) for k, v in cls.items()}
                for k, ss in rep.items():
                    out[k] = max(deg[x] for x in ss)
                return out

            uni = self.sweep(init(dict.fromkeys(src, 1.0)))
            grp, lab = {}, {}
            for c in uni:
                n = self.names[c]
                a = n[4:]
                grp[c] = "OC" if n in oc else "OR" if (a[0] != "c" and c in rep) else "D"
                lab[c] = truth[a] if n[:3] == "POS" else not truth[a]
            self.need("claims f%d" % f, att["folds"][f], {"fold": f, "claims": {
                self.names[c]: {"group": grp[c], "correct": lab[c]} for c in uni}})
            for g in G:
                if len({lab[c] for c in uni if grp[c] == g}) < 2:
                    fails.append([f, g])
            if world is None:
                continue
            w = world["folds"][f]
            sets = {(g, l): [c for c in uni if grp[c] == g and lab[c] is l] for g in G for l in (True, False)}

            def aucs(sc, name, printed=None):
                if set(sc) != set(uni):
                    self.err.append("attempt %d fold %d: claim set %s" % (self.k, f, name))
                out = {}
                for g in G:
                    cor = [sc[c] for c in sets[g, True]]
                    wro = [sc[c] for c in sets[g, False]]
                    win = tie = 0
                    for x in cor:
                        for y in wro:
                            if x > y:
                                win += 1
                            elif x == y:
                                tie += 1
                    out[g] = (Q(win) + Q(tie, 2)) / (len(cor) * len(wro))
                    if printed is not None:
                        self.need("auc record %s f%d %s" % (name, f, g), printed[g],
                                  {"n_correct": len(cor), "n_wrong": len(wro), "wins": win, "ties": tie, "auc": s(out[g])})
                out["macro"] = (out["OC"] + out["OR"] + out["D"]) * Q(1, 3)
                return out

            # S-12
            giv = {}
            for r in tr:
                giv.setdefault(ids[r["polarity"] + " " + r["atom"]], []).append(r)
            ev_f = set(giv) | cfacts
            c0 = self.conflicts(ev_f)
            impl, mm = [], dict.fromkeys(src, 0)
            for fact, rs in giv.items():
                if len(rs) + (fact in cfacts) == 1:
                    mm[rs[0]["source"]] += 1
                    if self.conflicts(ev_f - {fact}) != c0:
                        impl.append(rs[0])
            deg, rec = {}, {}
            nn = {x: sum(r["source"] == x for r in tr) for x in src}
            for x in src:
                cc = sum(r["source"] == x for r in impl)
                dd = Q(nn[x] - cc + 1, nn[x] + 2)
                deg[x] = float(dd)
                rec[x] = {"n_s": nn[x], "c_s": cc, "d_s": s(dd), "degree": repr(deg[x])}
            self.need("s12 f%d" % f, w["s12"], {"sources": rec, "implicated": sorted(r["row_id"] for r in impl)})
            sl = self.sweep(init(deg))
            self.need("scores_L f%d" % f, w["scores_L"], {self.names[c]: repr(v) for c, v in sl.items()})
            al = aucs(sl, "L", w["auc_L"])
            self.need("macro_L f%d" % f, w["macro_L"], s(al["macro"]))
            rv = aucs({c: 1 - Q(v) for c, v in sl.items()}, "rev")
            self.need("mirror f%d" % f, w["mirror"], {k: s(rv[k]) for k in LV})
            self.need("mirror identity f%d" % f, {k: 1 - rv[k] for k in LV}, al)
            x = sorted(deg.values())
            c = (x[3] + x[4]) / 2
            ae = aucs(self.sweep(init(dict.fromkeys(src, c))), "E", w["E"]["auc"])
            self.need("E f%d" % f, [w["E"]["c"], w["E"]["macro"]], [repr(c), s(ae["macro"])])
            arms["L"].append(al)
            arms["E"].append(ae)
            # S arm
            one = self.sweep(init(dict.fromkeys(src, 1.0), True))
            feat = {"M": [mm[x] for x in src], "n": [nn[x] for x in src], "rOC": [], "kOR": [], "kD": []}
            for x in src:
                low = self.sweep(init({y: 0.5 if y == x else 1.0 for y in src}, True))
                for g, key in (("OR", "kOR"), ("D", "kD")):
                    feat[key].append(sum(low[c] != one[c] for c in uni if grp[c] == g))
                hs = 0
                for h in uni:
                    if grp[h] == "OC" and any(h == c[0] and all(b in uni for b in c[1]) and
                                              any(self.names[b][4] != "c" and rep.get(b) == {x} for b in c[1]) for c in self.r1):
                        hs += 1
                feat["rOC"].append(hs)
            self.need("features f%d" % f, w["S"]["features"], feat)
            z = {}
            for key, v in feat.items():
                sv = sorted(v)
                z[key] = [Q(2 * sv.index(y) + sv.count(y) + 1 - 2, 14) for y in v]
            D = [[(abs(z["M"][i] - z["M"][j]) + abs(z["n"][i] - z["n"][j])) / 4 +
                  sum(abs(z[q][i] - z[q][j]) for q in ("rOC", "kOR", "kD")) / 6 for j in range(8)] for i in range(8)]
            allm = {tuple(sorted(tuple(sorted(p[i:i + 2])) for i in (0, 2, 4, 6))) for p in permutations(range(8))}
            assert len(allm) == 105
            tot, best = min((sum(D[a][b] for a, b in m), m) for m in allm)
            self.need("matching f%d" % f, [w["S"]["matching"], w["S"]["pair_distances"], w["S"]["total_distance"]],
                      [[[src[a], src[b]] for a, b in best], [s(Q(D[a][b])) for a, b in best], s(Q(tot))])
            ps = []
            for ch in range(16):
                dg = dict(deg)
                for j in range(4):
                    if (ch // 2 ** j) % 2 == 1:
                        a, b = src[best[j][0]], src[best[j][1]]
                        dg[a], dg[b] = dg[b], dg[a]
                ps.append(aucs(self.sweep(init(dg)), "S%d" % ch))
            self.need("permutations f%d" % f, w["S"]["permutations"], [{k: s(p[k]) for k in LV} for p in ps])
            self.need("identity permutation f%d" % f, ps[0], al)
            mean = {k: sum(p[k] for p in ps) / 16 for k in LV}
            self.need("S mean f%d" % f, w["S"]["mean"], {k: s(mean[k]) for k in LV})
            arms["S"].append(mean)
        self.need("failures", att["failures"], fails)
        self.need("status", att["status"], "ineligible" if fails else "eligible")
        val = None
        if world is not None:
            val = {a: {k: sum(v[k] for v in arms[a]) / 4 for k in LV} for a in arms}
            for a in arms:
                self.need("world " + a, [world["M_" + a], world["components_" + a]],
                          [s(val[a]["macro"]), {g: s(val[a][g]) for g in G}])
            self.need("M_rev", world["mirror"], {"M_rev": s(1 - val["L"]["macro"])})
            h2 = {k: {"H2": val["L"][k] - val["E"][k], "H3": val["L"][k] - val["S"][k], "Het": val["S"][k] - val["E"][k]} for k in LV}
            self.need("h2", world["h2"], {k: {q: s(v) for q, v in h2[k].items()} for k in LV})
            self.need("delta_h3", world["delta_h3"], {k: s(h2[k]["H3"]) for k in LV})
            self.need("contested", world["contested"], None)
            val = {"L": val["L"], "h2": h2}
        return self.err, val, not fails


def work(a):
    path, res, run = a
    return W(load(path), res).run(run)


def summ(x):
    x = sorted(x)
    assert len(x) == 30
    var = (sum(v * v for v in x) - sum(x) ** 2 / 30) / 29
    return {"n": 30, "mean": s(sum(x) / 30), "variance": s(var), "sd": repr(math.sqrt(float(var))),
            "median": s((x[14] + x[15]) / 2), "q1": s(x[7]), "q3": s(x[22])}


def main(task):
    inp = os.path.join(task, "inputs")
    R = load(sys.argv[2] if len(sys.argv) > 2 else os.path.join(task, "output", "PRR_RESULT.json"))
    run = load(os.path.join(inp, "RUN.json"))
    by = {w["attempt"]: w for w in R["worlds"]}
    jobs = [(os.path.join(inp, "attempt_%02d.json" % a["attempt"]), {"att": a, "world": by.get(a["attempt"])}, run)
            for a in R["attempts"]]
    with ProcessPoolExecutor() as pool:
        got = list(pool.map(work, jobs))
    err = [e for g in got for e in g[0]]

    def need(name, a, b):
        if a != b:
            err.append(name)

    n_files = sum(n.startswith("attempt_") for n in os.listdir(inp))
    need("number of attempts", len(R["attempts"]), n_files)
    sel = [i for i, g in enumerate(got) if g[2]][:30]
    if len(sel) != 30:
        print("fewer than 30 selected: this script does not cover the partial branch")
        return
    ne = sum(g[2] for g in got)
    need("selection", R["selection"], {"selected": sel, "n_attempts": n_files, "n_eligible": 30, "n_required": 30,
                                       "max_attempts": 64, "counts": {"generation_failed": 0, "invalid": 0,
                                                                       "ineligible": n_files - ne, "eligible": ne},
                                       "stop_rule_holds": sel[-1] == n_files - 1})
    need("world order", [w["attempt"] for w in R["worlds"]], sel)
    V = [got[i][1] for i in sel]
    m = [v["L"]["macro"] for v in V]
    a = sum(m) / 30
    var = (sum(x * x for x in m) - 30 * a * a) / 29
    t2 = (a - Q(1, 2)) ** 2 * 30 / var
    t = math.copysign(math.sqrt(float(t2)), a - Q(1, 2))
    C = Q(3826093921775693, 2251799813685248)
    rej = a > Q(1, 2) and t2 >= C * C
    h = R["h1"]
    need("h1", {k: v for k, v in h.items() if k != "p"},
         {"n": 30, "df": 29, "mean": s(a), "variance": s(var), "degenerate": False, "t_squared": s(t2), "t": repr(t),
          "crit": "0x1.b2f9fd22b609ap+0", "reject": rej})
    # closed form for odd df: P(|T| <= t) = 2/pi (theta + sin * (cos + 2/3 cos^3 + ... ))
    th = math.atan(abs(t) / math.sqrt(29))
    term = math.cos(th)
    tot = [term]
    for k in range(3, 28, 2):
        term *= math.cos(th) ** 2 * (k - 1) / k
        tot.append(term)
    mid = 2 / math.pi * (th + math.sin(th) * math.fsum(tot))
    p = 0.5 - mid / 2 if t > 0 else 0.5 + mid / 2
    if not (abs(p - float(h["p"])) < 1e-14 and 0 <= float(h["p"]) <= 1 and repr(float(h["p"])) == h["p"]):
        err.append("p")
    need("outcome", R["outcome"], "supported" if rej else "not_supported")
    need("mirror", R["mirror"], {"status": "PASS", "t_rev": repr(-t)})
    rows = load(os.path.join(inp, "BOOTSTRAP.json"))["rows"]

    def reps(v):
        return sorted(sum((v[i] for i in r), Q(0)) / 30 for r in rows)

    b = reps(m)
    need("bootstrap", R["bootstrap"], {"lower_bound": s(b[499]), "discordant": (b[499] > Q(1, 2)) is not rej})
    b2 = reps([v["h2"]["macro"]["H2"] for v in V])
    b3 = reps([v["h2"]["macro"]["Het"] for v in V])
    need("components", R["components"], {g: summ([v["L"][g] for v in V]) for g in G})
    need("h3", R["h3"], {"n": 30, "summaries": {k: summ([v["h2"][k]["H3"] for v in V]) for k in LV}})
    need("h2", R["h2"], {"n": 30, "summaries": {k: {q: summ([v["h2"][k][q] for v in V]) for q in ("H2", "H3", "Het")} for k in LV},
                         "mean_identity": dict.fromkeys(LV, True),
                         "intervals": {"H2": [s(b2[249]), s(b2[9749])], "Het": [s(b3[249]), s(b3[9749])]}})
    need("partial", R["partial"], None)
    need("f6_ok", R["f6_ok"], run["f6_ok"])
    print("differences: %d" % len(err))
    for e in err[:60]:
        print(" -", e)


if __name__ == "__main__":
    main(sys.argv[1])
