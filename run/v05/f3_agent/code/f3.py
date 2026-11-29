"""F3 recomputation for Tesaron v0.5 (written from INSTRUCTIONS_F3.md; standard library only).

Usage: python -I f3.py <inputs_dir> <out_dir>
"""
import glob
import json
import math
import os
import sys
from collections import defaultdict
from fractions import Fraction

POS, NEG = "POS", "NEG"
TOL = Fraction(1, 20)


# ----------------------------------------------------------------------------- atoms and rules

def parse_atom(text):
    pred, rest = text.split("(", 1)
    assert rest.endswith(")")
    return pred, tuple(rest[:-1].split(","))


def atom_text(pred, args):
    return pred + "(" + ",".join(args) + ")"


def is_var(arg):
    return arg[:1].isupper()


def is_class_atom(text):
    return text.startswith("c")


class Rule:
    def __init__(self, d):
        self.id = d["id"]
        h = d["head"]
        self.head = (h["channel"], h["pred"], tuple(h["args"]))
        self.body = [(b["channel"], b["pred"], tuple(b["args"])) for b in d["body"]]
        vs = []
        for _, _, args in self.body + [self.head]:
            for a in args:
                if is_var(a) and a not in vs:
                    vs.append(a)
        self.vars = vs
        body_vars = {a for _, _, args in self.body for a in args if is_var(a)}
        assert all((not is_var(a)) or a in body_vars for a in self.head[2]), "unsafe rule"


class FactIndex:
    """Index of a fact set by (channel, pred) and by (channel, pred, position, value)."""

    def __init__(self, facts, parsed):
        self.by_cp = defaultdict(list)
        self.by_pos = defaultdict(list)
        for ch, a in facts:
            pred, args = parsed[a]
            self.by_cp[(ch, pred)].append(args)
            for i, v in enumerate(args):
                self.by_pos[(ch, pred, i, v)].append(args)


def enumerate_instances(facts, rules, vocab, parsed):
    """All ground rule instances (head fact, tuple of distinct body facts) whose body facts all lie in `facts`
    and whose head atom is in the vocabulary. Equivalent to brute force over all entity assignments, restricted
    to the assignments that satisfy the body (every variable occurs in the body)."""
    idx = FactIndex(facts, parsed)
    out = []
    for rule in rules:
        body = rule.body
        hch, hpred, hargs = rule.head

        def rec(i, binding, bfacts):
            if i == len(body):
                ha = atom_text(hpred, tuple(binding[a] if is_var(a) else a for a in hargs))
                if ha in vocab:
                    out.append(((hch, ha), tuple(sorted(set(bfacts)))))
                return
            ch, pred, largs = body[i]
            cand = None
            for pos, la in enumerate(largs):
                if is_var(la):
                    if la in binding:
                        cand = idx.by_pos.get((ch, pred, pos, binding[la]), ())
                        break
                else:
                    cand = idx.by_pos.get((ch, pred, pos, la), ())
                    break
            if cand is None:
                cand = idx.by_cp.get((ch, pred), ())
            for fargs in cand:
                if len(fargs) != len(largs):
                    continue
                nb = binding
                ok = True
                copied = False
                for la, fa in zip(largs, fargs):
                    if is_var(la):
                        v = nb.get(la)
                        if v is None:
                            if not copied:
                                nb = dict(nb)
                                copied = True
                            nb[la] = fa
                        elif v != fa:
                            ok = False
                            break
                    elif la != fa:
                        ok = False
                        break
                if ok:
                    rec(i + 1, nb, bfacts + [(ch, atom_text(pred, fargs))])

        rec(0, {}, [])
    return out


def closure(facts, rules, vocab, parsed):
    """Least fixpoint (naive iteration with indexed joins). Returns (K, instances over K)."""
    K = set(facts)
    while True:
        insts = enumerate_instances(K, rules, vocab, parsed)
        new = {h for h, _ in insts if h not in K}
        if not new:
            return K, insts
        K |= new


class InstanceGraph:
    """Ground instances over a closed set K, for closures of subsets of K by counter propagation."""

    def __init__(self, insts):
        self.heads = [h for h, _ in insts]
        self.need = [len(b) for _, b in insts]
        self.occ = defaultdict(list)
        for i, (_, b) in enumerate(insts):
            for f in b:
                self.occ[f].append(i)
        self.zero_body = [i for i, n in enumerate(self.need) if n == 0]

    def closure_of(self, X):
        need = list(self.need)
        S = set(X)
        stack = list(S)
        for i in self.zero_body:
            h = self.heads[i]
            if h not in S:
                S.add(h)
                stack.append(h)
        while stack:
            f = stack.pop()
            for i in self.occ.get(f, ()):
                need[i] -= 1
                if need[i] == 0:
                    h = self.heads[i]
                    if h not in S:
                        S.add(h)
                        stack.append(h)
        return S


def conflicts(S):
    pos = {a for ch, a in S if ch == POS}
    neg = {a for ch, a in S if ch == NEG}
    return frozenset(pos & neg)


# ----------------------------------------------------------------------------- Step 1: estimator

def estimator(w, ctx, with_class):
    vocab, parsed, rules = ctx["vocab"], ctx["parsed"], ctx["rules"]
    alpha_e = float(w["alpha_e"])
    reports = w["reports_derive"]
    supply = defaultdict(int)
    for r in reports:
        supply[(r["polarity"], r["atom"])] += 1
    if with_class:
        for u in w["class_units"]:
            if u["status"] == "OBSERVED" and float(u["mu_pos"]) >= alpha_e:
                supply[(POS, u["atom"])] += 1
    F = {f for f in supply if f[1] in vocab}
    assert len(F) == len(supply)
    K, insts = closure(F, rules, vocab, parsed)
    CF = conflicts(K)
    graph = InstanceGraph(insts)
    implicated = {}
    for r in reports:
        f = (r["polarity"], r["atom"])
        imp = False
        if supply[f] == 1:
            Cm = conflicts(graph.closure_of(F - {f}))
            imp = Cm != CF
        implicated[r["row_id"]] = imp
    n = defaultdict(int)
    c = defaultdict(int)
    for r in reports:
        n[r["source"]] += 1
        if implicated[r["row_id"]]:
            c[r["source"]] += 1
    res = {}
    for s in w["sources"]:
        res[s] = {"n_s": n[s], "c_s": c[s], "d_s": Fraction(n[s] - c[s] + 1, n[s] + 2)}
    return res, implicated, {"F": F, "K": K, "CF": CF}


# ----------------------------------------------------------------------------- Steps 2-4: a system

def system(w, ctx, report_degree):
    """report_degree: row_id -> double. Returns (statements dict atom -> (value, degree, derived, correct), info)."""
    vocab, parsed, rules = ctx["vocab"], ctx["parsed"], ctx["rules"]
    floor = float(w["floor"])
    units = {}  # atom -> (mu_pos, mu_neg, computed)
    rel_pos = defaultdict(lambda: 0.0)
    rel_neg = defaultdict(lambda: 0.0)
    rel_atoms = set()
    for r in w["reports_derive"]:
        a = r["atom"]
        rel_atoms.add(a)
        d = report_degree[r["row_id"]]
        if r["polarity"] == POS:
            rel_pos[a] = max(rel_pos[a], d)
        else:
            rel_neg[a] = max(rel_neg[a], d)
    for a in rel_atoms:
        units[a] = (rel_pos[a], rel_neg[a], True)
    for u in w["class_units"]:
        assert u["atom"] not in units
        units[u["atom"]] = (float(u["mu_pos"]), 0.0, u["status"] != "NOT_COMPUTED")
    init = {}
    for a, (mp, mn, comp) in units.items():
        if not comp or a not in vocab:
            continue
        if mp >= floor:
            init[(POS, a)] = mp
        if mn >= floor:
            init[(NEG, a)] = mn
    K, insts = closure(set(init), rules, vocab, parsed)
    s = {f: init.get(f, 0.0) for f in K}
    changed = True
    while changed:
        changed = False
        for h, b in insts:
            v = min(s[x] for x in b) if b else math.inf
            if v > s[h]:
                s[h] = v
                changed = True
    truth = w["truth"]
    stmts = {}
    for a in w["vocabulary"]:
        sp = s.get((POS, a), 0.0)
        sn = s.get((NEG, a), 0.0)
        if sp > sn:
            val, deg = "T", sp
        elif sn > sp:
            val, deg = "F", sn
        else:
            continue
        if a in units and units[a][2]:
            mp, mn = units[a][0], units[a][1]
        else:
            mp, mn = 0.0, 0.0
        derived = (mp < deg) and (mn < deg)
        correct = ((val == "T") == bool(truth[a]))
        stmts[a] = (val, deg, derived, correct)
    return stmts, {"init": init, "K": K, "s": s, "insts": insts}


# ----------------------------------------------------------------------------- Steps 5-6: bands and outcome

def bands_of(degrees, B):
    n = len(degrees)
    srt = sorted(degrees)
    # L = number < x, E = number == x
    first = {}
    count = defaultdict(int)
    for i, x in enumerate(srt):
        if x not in first:
            first[x] = i
        count[x] += 1
    out = []
    for x in degrees:
        L, E = first[x], count[x]
        b = (B * (2 * L + E)) // (2 * n)
        assert 0 <= b < B
        out.append(b)
    return out


def outcome(pop, B, tol):
    """pop: list of (degree, correct)."""
    n = len(pop)
    sizes = [0] * B
    wrong = [0] * B
    if n:
        bands = bands_of([d for d, _ in pop], B)
        for b, (_, c) in zip(bands, pop):
            sizes[b] += 1
            if not c:
                wrong[b] += 1
    defined = all(x >= 20 for x in sizes)
    if not defined:
        return {"n": n, "n_bands": B, "band_sizes": sizes, "defined": False, "errors": None, "outcome": "UNDEFINED"}
    errs = [Fraction(wrong[b], sizes[b]) for b in range(B)]
    holds = all(errs[b + 1] <= errs[b] + tol for b in range(B - 1))
    return {"n": n, "n_bands": B, "band_sizes": sizes, "defined": True, "errors": [frac(e) for e in errs],
            "outcome": "HOLDS" if holds else "FAILS"}


def frac(x):
    x = Fraction(x)
    return f"{x.numerator}/{x.denominator}"


# ----------------------------------------------------------------------------- Step 7c: flat profile

def flat_profile_P(sizes, W):
    n0, n1, n2 = sizes
    n = n0 + n1 + n2
    total = 0
    for w0 in range(0, min(n0, W) + 1):
        e0 = Fraction(w0, n0)
        for w1 in range(0, min(n1, W - w0) + 1):
            w2 = W - w0 - w1
            if w2 < 0 or w2 > n2:
                continue
            e1 = Fraction(w1, n1)
            e2 = Fraction(w2, n2)
            if e1 <= e0 + TOL and e2 <= e1 + TOL:
                total += math.comb(n0, w0) * math.comb(n1, w1) * math.comb(n2, w2)
    return Fraction(total, math.comb(n, W))


# ----------------------------------------------------------------------------- Step 9: Spearman

def avg_ranks(vals):
    n = len(vals)
    order = sorted(range(n), key=lambda i: vals[i])
    ranks = [None] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        r = Fraction((i + 1) + (j + 1), 2)
        for k in range(i, j + 1):
            ranks[order[k]] = r
        i = j + 1
    return ranks


def spearman(x, y):
    rx, ry = avg_ranks(x), avg_ranks(y)
    n = len(x)
    mx, my = sum(rx) / n, sum(ry) / n
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    if sxx == 0 or syy == 0:
        return None, None
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    if sxy == 0:
        return 0.0, sxy
    val = float(sxy) / math.sqrt(float(sxx * syy))
    return val, sxy


# ----------------------------------------------------------------------------- per world

def process_world(w):
    vocab = set(w["vocabulary"])
    parsed = {a: parse_atom(a) for a in w["vocabulary"]}
    rules = [Rule(r) for r in w["rules"]]
    ctx = {"vocab": vocab, "parsed": parsed, "rules": rules}
    sources = w["sources"]
    assert sources == sorted(sources) and len(sources) == 8

    est, implicated, est_info = estimator(w, ctx, True)
    est_c, implicated_c, _ = estimator(w, ctx, False)

    sup_learned = {s: float(est[s]["d_s"]) for s in sources}
    sup_given = {s: float(w["given_support"][s]) for s in sources}
    sup_c = {s: float(est_c[s]["d_s"]) for s in sources}

    def by_source(sup):
        return {r["row_id"]: sup[r["source"]] for r in w["reports_derive"]}

    out = {"world_seed": w["world_seed"]}
    out["sources"] = {s: {"n_s": est[s]["n_s"], "c_s": est[s]["c_s"], "d_s": frac(est[s]["d_s"])} for s in sources}
    out["sources_c"] = {s: {"n_s": est_c[s]["n_s"], "c_s": est_c[s]["c_s"], "d_s": frac(est_c[s]["d_s"])}
                        for s in sources}

    extra = {}
    for name, sup in (("learned", sup_learned), ("given", sup_given)):
        stmts, _ = system(w, ctx, by_source(sup))
        atoms = [a for a in w["vocabulary"] if a in stmts]
        pop = [(stmts[a][1], stmts[a][3]) for a in atoms]
        bands = bands_of([d for d, _ in pop], 3) if pop else []
        st_out = {}
        for a, b in zip(atoms, bands):
            val, deg, der, cor = stmts[a]
            st_out[a] = {"value": val, "degree": repr(deg), "derived": der, "band": b, "correct": cor}
        t2 = outcome(pop, 3, TOL)
        popD = [(stmts[a][1], stmts[a][3]) for a in atoms if stmts[a][2]]
        popL = [(stmts[a][1], stmts[a][3]) for a in atoms if not is_class_atom(a)]
        arms = {"D": outcome(popD, 3, TOL), "L": outcome(popL, 3, TOL), "B2": outcome(pop, 2, TOL),
                "B5": outcome(pop, 5, TOL), "Z": outcome(pop, 3, Fraction(0))}
        out[name] = {"statements": st_out, "t2": t2, "arms": arms}
        extra[name] = {"pop": pop, "bands": bands}

    stmts_c, _ = system(w, ctx, by_source(sup_c))
    pop_c = [(stmts_c[a][1], stmts_c[a][3]) for a in w["vocabulary"] if a in stmts_c]
    out["learned_c"] = {"t2": outcome(pop_c, 3, TOL)}

    # Step 8: NT2
    pop_l = extra["learned"]["pop"]
    out["nt2"] = outcome([(1.0 - d, c) for d, c in pop_l], 3, TOL)

    # Step 9: Spearman
    sp, sxy = spearman([est[s]["d_s"] for s in sources], [sup_given[s] for s in sources])
    out["spearman"] = sp

    # Step 7b: arm S
    s_outcomes = []
    for k in range(20):
        perm = w["permutations"][k]
        assert sorted(perm) == list(range(8))
        sup_k = {sources[i]: float(est[sources[perm[i]]]["d_s"]) for i in range(8)}
        st_k, _ = system(w, ctx, by_source(sup_k))
        pop_k = [(st_k[a][1], st_k[a][3]) for a in w["vocabulary"] if a in st_k]
        s_outcomes.append(outcome(pop_k, 3, TOL)["outcome"])
    out["arm_s"] = {"outcomes": s_outcomes, "h": frac(Fraction(s_outcomes.count("HOLDS"), 20))}

    # Step 7b: arm O
    deg_o = {}
    for r in w["reports_derive"]:
        s = r["source"]
        ns, cs = est[s]["n_s"], est[s]["c_s"]
        b = 1 if implicated[r["row_id"]] else 0
        deg_o[r["row_id"]] = float(Fraction(ns - cs + b, ns + 1))
    st_o, _ = system(w, ctx, deg_o)
    pop_o = [(st_o[a][1], st_o[a][3]) for a in w["vocabulary"] if a in st_o]
    out["arm_o"] = outcome(pop_o, 3, TOL)

    # Step 7c: flat profile
    fp = {}
    fpx = {}
    for name in ("learned", "given"):
        t2 = out[name]["t2"]
        if t2["defined"]:
            W = sum(1 for _, c in extra[name]["pop"] if not c)
            P = flat_profile_P(t2["band_sizes"], W)
            fp[name] = repr(P.numerator / P.denominator)
            fpx[name] = P
        else:
            fp[name] = None
            fpx[name] = None
    out["flat_profile"] = fp

    meta = {"draw_index": w["draw_index"], "flat_exact": fpx, "pops": {k: extra[k] for k in extra},
            "spearman_sxy": sxy, "implicated": implicated, "implicated_c": implicated_c}
    return out, meta


# ----------------------------------------------------------------------------- verdict table

Z = 1.6448536269514722


def wilson(n_holds, n):
    p = n_holds / n
    z2 = Z * Z
    centre = p + z2 / (2 * n)
    spread = Z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n))
    return (centre - spread) / (1 + z2 / n)


def count_row(outs, with_holds=True):
    h = outs.count("HOLDS")
    f = outs.count("FAILS")
    u = outs.count("UNDEFINED")
    assert h + f + u == len(outs)
    nd = h + f
    if nd == 0:
        wl, bound = None, None
    else:
        bound = wilson(h, nd)
        wl = format(bound, ".3f")
    row = {"n_holds": h, "n_fails": f, "n_undefined": u, "n_defined": nd, "wilson_lower": wl}
    if with_holds:
        row["holds"] = bool(nd >= 16 and bound is not None and bound >= 0.80)
    return row, bound


def poisson_binomial_int(probs):
    """probs: list of Fractions. Returns (coefficient list of integers, common denominator)."""
    coef = [1]
    den = 1
    for p in probs:
        a, d = p.numerator, p.denominator
        new = [0] * (len(coef) + 1)
        for k, c in enumerate(coef):
            new[k] += c * (d - a)
            new[k + 1] += c * a
        coef = new
        den *= d
    assert sum(coef) == den
    return coef, den


def verdict_table(results):
    results = sorted(results, key=lambda x: x[1]["draw_index"])
    worlds = [o for o, _ in results]
    metas = [m for _, m in results]
    T = [o["learned"]["t2"]["outcome"] for o in worlds]
    vt = {}
    row, bound = count_row(T, with_holds=False)
    if row["n_defined"] < 16:
        verdict = "INSUFFICIENT"
    else:
        verdict = "HOLDS" if bound >= 0.80 else "FAILS"
    ffw = None
    for o in worlds:
        if o["learned"]["t2"]["outcome"] == "FAILS":
            ffw = o["world_seed"]
            break
    vt["t2"] = {"verdict": verdict, **row, "first_failing_world": ffw}

    arms = {}
    arms["R"] = count_row([o["given"]["t2"]["outcome"] for o in worlds])[0]
    for a in ("D", "L", "B2", "B5", "Z"):
        arms[f"{a}_learned"] = count_row([o["learned"]["arms"][a]["outcome"] for o in worlds])[0]
        arms[f"{a}_given"] = count_row([o["given"]["arms"][a]["outcome"] for o in worlds])[0]
    arms["C"] = count_row([o["learned_c"]["t2"]["outcome"] for o in worlds])[0]
    arms["U"] = count_row([("FAILS" if x == "UNDEFINED" else x) for x in T])[0]
    arms["O"] = count_row([o["arm_o"]["outcome"] for o in worlds])[0]
    order = ["R", "D_learned", "D_given", "L_learned", "L_given", "B2_learned", "B2_given", "B5_learned", "B5_given",
             "Z_learned", "Z_given", "C", "U", "O"]
    vt["arms"] = {k: arms[k] for k in order}

    defined_idx = [i for i, x in enumerate(T) if x != "UNDEFINED"]
    vt["nt2"] = {
        "n_defined_t2": len(defined_idx),
        "n_nt2_holds_on_t2_defined": sum(1 for i in defined_idx if worlds[i]["nt2"]["outcome"] == "HOLDS"),
        "n_both_hold": sum(1 for i in range(len(worlds)) if T[i] == "HOLDS" and worlds[i]["nt2"]["outcome"] == "HOLDS"),
    }

    pooled = {}
    for name in ("learned", "given"):
        n = [0, 0, 0]
        wr = [0, 0, 0]
        for m in metas:
            for b, (_, c) in zip(m["pops"][name]["bands"], m["pops"][name]["pop"]):
                n[b] += 1
                if not c:
                    wr[b] += 1
        pooled[name] = [{"n": n[b], "wrong": wr[b], "error": (frac(Fraction(wr[b], n[b])) if n[b] else None)}
                        for b in range(3)]
    vt["pooled"] = pooled

    flat = {}
    for name in ("learned", "given"):
        idx = [i for i, o in enumerate(worlds) if o[name]["t2"]["outcome"] != "UNDEFINED"]
        Ps = [metas[i]["flat_exact"][name] for i in idx]
        assert all(p is not None for p in Ps)
        sp = sum(Ps, Fraction(0))
        coef, den = poisson_binomial_int(Ps)
        cum = 0
        q95 = None
        for q, c in enumerate(coef):
            cum += c
            if 100 * cum >= 95 * den:
                q95 = q
                break
        nst = sum(len(metas[i]["pops"][name]["pop"]) for i in idx)
        nw = sum(sum(1 for _, c in metas[i]["pops"][name]["pop"] if not c) for i in idx)
        flat[name] = {"n_defined": len(idx),
                      "n_holds": sum(1 for i in idx if worlds[i][name]["t2"]["outcome"] == "HOLDS"),
                      "sum_p": repr(sp.numerator / sp.denominator),
                      "q95": q95,
                      "n_statements": nst,
                      "n_wrong": nw,
                      "pooled_error": frac(Fraction(nw, nst)) if nst else None}
    vt["flat"] = flat

    idx = defined_idx
    n_holds = sum(1 for i in idx if T[i] == "HOLDS")
    sum_h = sum((Fraction(worlds[i]["arm_s"]["h"]) for i in idx), Fraction(0))
    sum_u = sum(worlds[i]["arm_s"]["outcomes"].count("UNDEFINED") for i in idx)
    shares = [Fraction(worlds[i]["arm_s"]["outcomes"].count("HOLDS") + 1, 21) for i in idx]
    coef, den = poisson_binomial_int(shares)
    p_at = Fraction(sum(coef[n_holds:]), den)
    vt["s"] = {"n_defined_t2": len(idx), "n_holds": n_holds, "sum_h": frac(sum_h), "sum_u": sum_u,
               "p_at_least": repr(p_at.numerator / p_at.denominator)}

    vals = [o["spearman"] for o in worlds]
    defined = sorted(v for v in vals if v is not None)
    sxys = [m["spearman_sxy"] for m in metas if m["spearman_sxy"] is not None]
    if defined:
        k = len(defined)
        med = defined[k // 2] if k % 2 == 1 else (defined[k // 2 - 1] + defined[k // 2]) / 2
    else:
        med = None
    vt["spearman"] = {"median": med, "n_defined": len(defined),
                      "n_positive": sum(1 for v in defined if v > 0), "n_undefined": sum(1 for v in vals if v is None)}
    # exact-sign cross-check of n_positive
    assert vt["spearman"]["n_positive"] == sum(1 for x in sxys if x > 0)
    return vt


def main():
    inp, outd = sys.argv[1], sys.argv[2]
    files = sorted(glob.glob(os.path.join(inp, "*.json")))
    results = []
    for f in files:
        with open(f, "r", encoding="utf-8") as fh:
            w = json.load(fh)
        o, m = process_world(w)
        results.append((o, m))
        with open(os.path.join(outd, f"{w['world_seed']}.json"), "w", encoding="utf-8") as fh:
            json.dump(o, fh, indent=1)
        print(w["world_seed"], w["draw_index"], o["learned"]["t2"]["outcome"], flush=True)
    vt = verdict_table(results)
    with open(os.path.join(outd, "verdict_table.json"), "w", encoding="utf-8") as fh:
        json.dump(vt, fh, indent=1)
    print("done", len(results))


if __name__ == "__main__":
    main()
