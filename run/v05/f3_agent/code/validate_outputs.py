"""Structural validation of the F3 output folder against OUTPUT_SCHEMA.json (hand-written checks, stdlib only),
plus consistency cross-checks recomputed a second way from the written files and the inputs.

Usage: python -I validate_outputs.py <out_dir> <inputs_dir> <schema_path>
"""
import glob
import json
import math
import os
import re
import sys
from fractions import Fraction

FRAC = re.compile(r"^[0-9]+/[1-9][0-9]*$")
WIL = re.compile(r"^[0-9]\.[0-9]{3}$")
errors = []


def err(msg):
    errors.append(msg)


def is_frac(x, where):
    if not isinstance(x, str) or not FRAC.match(x):
        err(f"{where}: not a fraction string: {x!r}")
        return None
    p, q = map(int, x.split("/"))
    if math.gcd(p, q) != 1 and not (p == 0 and q == 1):
        err(f"{where}: not lowest terms {x}")
    if p == 0 and q != 1:
        err(f"{where}: zero not 0/1")
    return Fraction(p, q)


def is_degree(x, where):
    if not isinstance(x, str):
        err(f"{where}: degree not str")
        return None
    v = float(x)
    if repr(v) != x:
        err(f"{where}: degree not repr form {x}")
    if not (0.5 <= v <= 1.0):
        err(f"{where}: degree outside [0.5,1] {x}")
    return v


def keys_exact(obj, keys, where):
    if not isinstance(obj, dict):
        err(f"{where}: not object")
        return False
    if set(obj.keys()) != set(keys):
        err(f"{where}: keys {sorted(obj.keys())} != {sorted(keys)}")
        return False
    return True


def check_outcome(o, where, nb=None):
    if not keys_exact(o, ["n", "n_bands", "band_sizes", "defined", "errors", "outcome"], where):
        return
    if nb is not None and o["n_bands"] != nb:
        err(f"{where}: n_bands")
    if o["n_bands"] not in (2, 3, 5):
        err(f"{where}: n_bands enum")
    if not (isinstance(o["band_sizes"], list) and len(o["band_sizes"]) == o["n_bands"]
            and all(isinstance(x, int) and x >= 0 for x in o["band_sizes"])):
        err(f"{where}: band_sizes")
    if sum(o["band_sizes"]) != o["n"]:
        err(f"{where}: sizes do not sum to n")
    d = all(x >= 20 for x in o["band_sizes"])
    if o["defined"] is not d:
        err(f"{where}: defined flag")
    if not d:
        if o["errors"] is not None or o["outcome"] != "UNDEFINED":
            err(f"{where}: undefined but errors/outcome")
    else:
        if not (isinstance(o["errors"], list) and len(o["errors"]) == o["n_bands"]):
            err(f"{where}: errors list")
            return
        for i, e in enumerate(o["errors"]):
            is_frac(e, f"{where}.errors[{i}]")
        if o["outcome"] not in ("HOLDS", "FAILS"):
            err(f"{where}: outcome")


def recompute_outcome(pop, B, tol):
    """Second implementation: O(n^2) counting of L and E."""
    n = len(pop)
    sizes = [0] * B
    wrong = [0] * B
    for x, c in pop:
        L = sum(1 for y, _ in pop if y < x)
        E = sum(1 for y, _ in pop if y == x)
        u = Fraction(2 * L + E, 2 * n)
        b = 0
        while b + 1 < B and Fraction(b + 1, B) <= u:
            b += 1
        sizes[b] += 1
        wrong[b] += (not c)
    if any(s < 20 for s in sizes):
        return sizes, None, "UNDEFINED"
    errs = [Fraction(wrong[b], sizes[b]) for b in range(B)]
    ok = all(errs[b + 1] <= errs[b] + tol for b in range(B - 1))
    return sizes, errs, ("HOLDS" if ok else "FAILS")


def check_world_file(path, w, deep):
    o = json.load(open(path, encoding="utf-8"))
    ws = w["world_seed"]
    keys_exact(o, ["world_seed", "sources", "sources_c", "learned", "given", "learned_c", "nt2", "spearman", "arm_s",
                   "arm_o", "flat_profile"], f"{ws}")
    if o["world_seed"] != ws:
        err(f"{ws}: world_seed")
    for key in ("sources", "sources_c"):
        if set(o[key]) != set(w["sources"]):
            err(f"{ws}.{key}: source names")
        for s, v in o[key].items():
            keys_exact(v, ["n_s", "c_s", "d_s"], f"{ws}.{key}.{s}")
            d = is_frac(v["d_s"], f"{ws}.{key}.{s}.d_s")
            if d is not None and d != Fraction(v["n_s"] - v["c_s"] + 1, v["n_s"] + 2):
                err(f"{ws}.{key}.{s}: d_s formula")
            nrep = sum(1 for r in w["reports_derive"] if r["source"] == s)
            if v["n_s"] != nrep:
                err(f"{ws}.{key}.{s}: n_s")
    TOL = Fraction(1, 20)
    for sysn in ("learned", "given"):
        S = o[sysn]
        keys_exact(S, ["statements", "t2", "arms"], f"{ws}.{sysn}")
        keys_exact(S["arms"], ["D", "L", "B2", "B5", "Z"], f"{ws}.{sysn}.arms")
        pop, popD, popL = [], [], []
        vocab = set(w["vocabulary"])
        for a, st in S["statements"].items():
            if a not in vocab:
                err(f"{ws}.{sysn}: atom not in vocab {a}")
            keys_exact(st, ["value", "degree", "derived", "band", "correct"], f"{ws}.{sysn}.{a}")
            v = is_degree(st["degree"], f"{ws}.{sysn}.{a}")
            if st["value"] not in ("T", "F") or st["band"] not in (0, 1, 2) or not isinstance(st["derived"], bool) \
                    or not isinstance(st["correct"], bool):
                err(f"{ws}.{sysn}.{a}: field types")
            if st["correct"] != ((st["value"] == "T") == w["truth"][a]):
                err(f"{ws}.{sysn}.{a}: correct flag")
            pop.append((v, st["correct"], st["band"]))
            if st["derived"]:
                popD.append((v, st["correct"]))
            if not a.startswith("c"):
                popL.append((v, st["correct"]))
        check_outcome(S["t2"], f"{ws}.{sysn}.t2", 3)
        for arm, nb in (("D", 3), ("L", 3), ("B2", 2), ("B5", 5), ("Z", 3)):
            check_outcome(S["arms"][arm], f"{ws}.{sysn}.arms.{arm}", nb)
        if deep:
            p2 = [(x, c) for x, c, _ in pop]
            for name, popx, B, tol, out in (("t2", p2, 3, TOL, S["t2"]), ("D", popD, 3, TOL, S["arms"]["D"]),
                                            ("L", popL, 3, TOL, S["arms"]["L"]), ("B2", p2, 2, TOL, S["arms"]["B2"]),
                                            ("B5", p2, 5, TOL, S["arms"]["B5"]), ("Z", p2, 3, Fraction(0), S["arms"]["Z"])):
                sizes, errs, oc = recompute_outcome(popx, B, tol)
                if sizes != out["band_sizes"] or oc != out["outcome"] or \
                        (errs is not None and [f"{e.numerator}/{e.denominator}" for e in errs] != out["errors"]):
                    err(f"{ws}.{sysn}.{name}: recomputed outcome differs")
            # statement band vs t2 band recomputation
            for x, c, b in pop:
                n = len(pop)
                L = sum(1 for y, _, _ in pop if y < x)
                E = sum(1 for y, _, _ in pop if y == x)
                if (3 * (2 * L + E)) // (2 * n) != b:
                    err(f"{ws}.{sysn}: statement band")
                    break
            if sysn == "learned":
                sizes, errs, oc = recompute_outcome([(1.0 - x, c) for x, c, _ in pop], 3, TOL)
                if sizes != o["nt2"]["band_sizes"] or oc != o["nt2"]["outcome"]:
                    err(f"{ws}.nt2: recomputed differs")
            # flat profile second way: complement count, plus Vandermonde check
            t2 = S["t2"]
            if t2["defined"]:
                n0, n1, n2 = t2["band_sizes"]
                W = sum(1 for _, c, _ in pop if not c)
                good = 0
                allsum = 0
                for w2 in range(0, min(n2, W) + 1):
                    for w1 in range(0, min(n1, W - w2) + 1):
                        w0 = W - w1 - w2
                        if w0 > n0:
                            continue
                        t = math.comb(n0, w0) * math.comb(n1, w1) * math.comb(n2, w2)
                        allsum += t
                        # cross-multiplied exact comparisons: e1 <= e0 + 1/20, e2 <= e1 + 1/20
                        if 20 * w1 * n0 <= 20 * w0 * n1 + n0 * n1 and 20 * w2 * n1 <= 20 * w1 * n2 + n1 * n2:
                            good += t
                if allsum != math.comb(n0 + n1 + n2, W):
                    err(f"{ws}.{sysn}: Vandermonde")
                P = Fraction(good, math.comb(n0 + n1 + n2, W))
                if o["flat_profile"][sysn] != repr(P.numerator / P.denominator):
                    err(f"{ws}.{sysn}: flat profile second way differs")
            elif o["flat_profile"][sysn] is not None:
                err(f"{ws}.{sysn}: flat profile not null")
    check_outcome(o["learned_c"]["t2"], f"{ws}.learned_c.t2", 3)
    keys_exact(o["learned_c"], ["t2"], f"{ws}.learned_c")
    check_outcome(o["nt2"], f"{ws}.nt2", 3)
    check_outcome(o["arm_o"], f"{ws}.arm_o", 3)
    keys_exact(o["arm_s"], ["outcomes", "h"], f"{ws}.arm_s")
    if len(o["arm_s"]["outcomes"]) != 20 or any(x not in ("HOLDS", "FAILS", "UNDEFINED") for x in o["arm_s"]["outcomes"]):
        err(f"{ws}.arm_s outcomes")
    h = is_frac(o["arm_s"]["h"], f"{ws}.arm_s.h")
    if h != Fraction(o["arm_s"]["outcomes"].count("HOLDS"), 20):
        err(f"{ws}.arm_s.h value")
    keys_exact(o["flat_profile"], ["learned", "given"], f"{ws}.flat_profile")
    sp = o["spearman"]
    if sp is not None and not isinstance(sp, (int, float)):
        err(f"{ws}.spearman type")
    # Spearman second way (floats)
    d = [float(Fraction(o["sources"][s]["d_s"])) for s in sorted(w["sources"])]
    g = [float(w["given_support"][s]) for s in sorted(w["sources"])]

    def rk(v):
        return [sum(1 for y in v if y < x) + (sum(1 for y in v if y == x) + 1) / 2 for x in v]

    rx, ry = rk(d), rk(g)
    mx, my = sum(rx) / 8, sum(ry) / 8
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    if sxx == 0 or syy == 0:
        if sp is not None:
            err(f"{ws}: spearman should be null")
    else:
        v = sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / math.sqrt(sxx * syy)
        if sp is None or abs(v - sp) > 1e-12:
            err(f"{ws}: spearman second way {v} vs {sp}")
    return o


def poisson_binomial_frac(ps):
    dist = [Fraction(1)]
    for p in ps:
        new = [Fraction(0)] * (len(dist) + 1)
        for k, x in enumerate(dist):
            new[k] += x * (1 - p)
            new[k + 1] += x * p
        dist = new
    return dist


def main():
    outd, inp, schema_path = sys.argv[1], sys.argv[2], sys.argv[3]
    deep = True
    json.load(open(schema_path, encoding="utf-8"))
    top = sorted(os.listdir(outd))
    inputs = sorted(os.path.basename(f) for f in glob.glob(os.path.join(inp, "*.json")))
    allowed = set(inputs) | {"verdict_table.json", "NOTES.md", "code", "scratch"}
    for t in top:
        if t not in allowed:
            err(f"unexpected entry in out: {t}")
    for f in inputs:
        if f not in top:
            err(f"missing per-world file {f}")
    worlds = []
    for f in inputs:
        w = json.load(open(os.path.join(inp, f), encoding="utf-8"))
        p = os.path.join(outd, f)
        if os.path.exists(p):
            worlds.append((w, check_world_file(p, w, deep)))
    vt = json.load(open(os.path.join(outd, "verdict_table.json"), encoding="utf-8"))
    keys_exact(vt, ["t2", "arms", "nt2", "pooled", "flat", "s", "spearman"], "vt")
    keys_exact(vt["t2"], ["verdict", "n_holds", "n_fails", "n_undefined", "n_defined", "wilson_lower",
                          "first_failing_world"], "vt.t2")
    arm_keys = ["R", "D_learned", "D_given", "L_learned", "L_given", "B2_learned", "B2_given", "B5_learned", "B5_given",
                "Z_learned", "Z_given", "C", "U", "O"]
    keys_exact(vt["arms"], arm_keys, "vt.arms")
    for k in arm_keys:
        r = vt["arms"][k]
        keys_exact(r, ["n_holds", "n_fails", "n_undefined", "n_defined", "wilson_lower", "holds"], f"vt.arms.{k}")
        if r["wilson_lower"] is not None and not WIL.match(r["wilson_lower"]):
            err(f"vt.arms.{k}: wilson format")
    if vt["t2"]["wilson_lower"] is not None and not WIL.match(vt["t2"]["wilson_lower"]):
        err("vt.t2 wilson format")
    keys_exact(vt["nt2"], ["n_defined_t2", "n_nt2_holds_on_t2_defined", "n_both_hold"], "vt.nt2")
    keys_exact(vt["pooled"], ["learned", "given"], "vt.pooled")
    for s in ("learned", "given"):
        if len(vt["pooled"][s]) != 3:
            err("pooled len")
        for i, b in enumerate(vt["pooled"][s]):
            keys_exact(b, ["n", "wrong", "error"], f"vt.pooled.{s}[{i}]")
    keys_exact(vt["flat"], ["learned", "given"], "vt.flat")
    for s in ("learned", "given"):
        keys_exact(vt["flat"][s], ["n_defined", "n_holds", "sum_p", "q95", "n_statements", "n_wrong", "pooled_error"],
                   f"vt.flat.{s}")
    keys_exact(vt["s"], ["n_defined_t2", "n_holds", "sum_h", "sum_u", "p_at_least"], "vt.s")
    keys_exact(vt["spearman"], ["median", "n_defined", "n_positive", "n_undefined"], "vt.spearman")

    # second-way aggregate checks (Fraction DP for q95 and p_at_least; pooled from statement bands)
    by_draw = sorted(worlds, key=lambda x: x[0]["draw_index"])
    T = [o["learned"]["t2"]["outcome"] for _, o in by_draw]
    if vt["t2"]["n_holds"] != T.count("HOLDS") or vt["t2"]["n_fails"] != T.count("FAILS"):
        err("vt.t2 counts")
    ff = next((o["world_seed"] for _, o in by_draw if o["learned"]["t2"]["outcome"] == "FAILS"), None)
    if ff != vt["t2"]["first_failing_world"]:
        err("first failing world")
    for s in ("learned", "given"):
        pooled = [[0, 0] for _ in range(3)]
        for _, o in by_draw:
            for st in o[s]["statements"].values():
                pooled[st["band"]][0] += 1
                pooled[st["band"]][1] += (not st["correct"])
        for b in range(3):
            if vt["pooled"][s][b]["n"] != pooled[b][0] or vt["pooled"][s][b]["wrong"] != pooled[b][1]:
                err(f"pooled {s} {b}")
        Ps = []
        for _, o in by_draw:
            if o[s]["t2"]["defined"]:
                Ps.append(o["flat_profile"][s])
        # the per-world strings are rounded doubles; recompute exact P per world for the q95 check
    # exact q95 recomputation needs exact P_w: recompute from statements
    for s in ("learned", "given"):
        Pex = []
        for _, o in by_draw:
            t2 = o[s]["t2"]
            if not t2["defined"]:
                continue
            n0, n1, n2 = t2["band_sizes"]
            W = sum(1 for st in o[s]["statements"].values() if not st["correct"])
            good = 0
            for w0 in range(min(n0, W) + 1):
                for w1 in range(min(n1, W - w0) + 1):
                    w2 = W - w0 - w1
                    if w2 > n2:
                        continue
                    e0, e1, e2 = Fraction(w0, n0), Fraction(w1, n1), Fraction(w2, n2)
                    if e1 <= e0 + Fraction(1, 20) and e2 <= e1 + Fraction(1, 20):
                        good += math.comb(n0, w0) * math.comb(n1, w1) * math.comb(n2, w2)
            Pex.append(Fraction(good, math.comb(n0 + n1 + n2, W)))
        sp = sum(Pex, Fraction(0))
        if repr(float(sp)) != vt["flat"][s]["sum_p"]:
            err(f"flat {s} sum_p")
        dist = poisson_binomial_frac(Pex)
        cum = Fraction(0)
        q95 = None
        for q, x in enumerate(dist):
            cum += x
            if cum >= Fraction(95, 100):
                q95 = q
                break
        if q95 != vt["flat"][s]["q95"]:
            err(f"flat {s} q95 {q95} vs {vt['flat'][s]['q95']}")
    defined = [o for _, o in by_draw if o["learned"]["t2"]["outcome"] != "UNDEFINED"]
    nh = sum(1 for o in defined if o["learned"]["t2"]["outcome"] == "HOLDS")
    dist = poisson_binomial_frac([Fraction(o["arm_s"]["outcomes"].count("HOLDS") + 1, 21) for o in defined])
    pal = sum(dist[nh:], Fraction(0))
    if repr(float(pal)) != vt["s"]["p_at_least"]:
        err("s p_at_least")
    print("files checked:", len(worlds), "errors:", len(errors))
    for e in errors[:50]:
        print(" ", e)


if __name__ == "__main__":
    main()
