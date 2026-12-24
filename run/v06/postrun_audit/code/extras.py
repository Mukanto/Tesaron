"""On the run's 30 worlds, own code: structure counts, highest-scored sets, and audit-only arms (inverted degrees, permutations over all eight sources)."""
import sys, os, json, random
from fractions import Fraction as F
from multiprocessing import Pool
S = "E:/Independent/tasks/tesaron_v06_postrun/out/scratch/"; sys.path.insert(0, S + "code"); import mycore as C
R = S + "clone/run/v06/run-5cfa967cd6d57d6c/F3_INPUTS/"; EX = json.load(open(S + "extra.json")); GR = C.GR
def one(a):
    w = C.World(json.load(open(R + f"attempt_{a:02d}.json", encoding="utf-8"))); tr = EX[str(a)]["true_rel"]; rnd = random.Random(1000 + a); out = dict(a=a, st=[], hs=[]); A = {}
    add = lambda n, x: A.setdefault(n, []).append(x)
    for k, f in enumerate(w.f):
        gr, lab = f["gr"], f["lab"]; est, _, M, cl = C.s12(f["tr"], w.cfacts, w.rules, w.vocab, w.src); L = {s: float(est[s][2]) for s in w.src}; sc = w.score(k, L)
        add("L", C.comp_auc(sc, gr, lab)); hi, lo = max(L.values()), min(L.values())
        add("ANTI_L", C.comp_auc(w.score(k, {s: hi + lo - v for s, v in L.items()}), gr, lab)); add("ANTI_TRUE", C.comp_auc(w.score(k, {s: 1.52 - v for s, v in tr.items()}), gr, lab))
        P = []
        for _ in range(20): p = w.src[:]; rnd.shuffle(p); P.append(C.comp_auc(w.score(k, {s: L[t] for s, t in zip(w.src, p)}), gr, lab))
        add("FULL", {g: C.mean(x[g] for x in P) for g in GR})
        pol = {}
        for ch in ("POS", "NEG"):
            for nm, s_ in (("L", sc), ("TRUE", w.score(k, tr))): pol[f"{nm}|{ch}"] = C.auc([s_[c] for c in gr if gr[c] == "OR" and c[0] == ch and lab[c]], [s_[c] for c in gr if gr[c] == "OR" and c[0] == ch and not lab[c]])
            pol["n|" + ch] = sum(1 for c in gr if gr[c] == "OR" and c[0] == ch)
        rp = []
        for _ in range(20): d = {s: rnd.uniform(.6, .95) for s in w.src}; s_ = w.score(k, d); rp.append({ch: C.auc([s_[c] for c in gr if gr[c] == "OR" and c[0] == ch and lab[c]], [s_[c] for c in gr if gr[c] == "OR" and c[0] == ch and not lab[c]]) for ch in ("POS", "NEG")})
        for ch in ("POS", "NEG"): v = [x[ch] for x in rp]; pol["RAND|" + ch] = None if v[0] is None else C.mean(v)
        out.setdefault("pol", []).append({q: float(v) if v is not None else None for q, v in pol.items()})
        all1 = w.score(k, {s: 1.0 for s in w.src}); _, ci = C.closure_with_instances(set(w.cinit), w.rules, w.vocab); cls = C.Graph(ci).widest(w.cinit); ex = {(c[1], c[2]) for c in cl}; heads = {}
        for rid, h, b in f["inst"]: heads.setdefault(h, set()).add(rid)
        g = lambda t: {x: sum(1 for c in gr if gr[c] == x and t(c)) for x in GR}
        rules = {r: 0 for r in ("R1", "R2", "R3", "R4", "R5", "R6")}
        for c in gr:
            if gr[c] == "D":
                for r in heads.get(c, ()): rules[r] += 1
        atoms = {(c[1], c[2]) for c in gr}; con = {"D|OC": 0, "D|OR": 0}
        for x in atoms:
            p, n = ("POS", *x), ("NEG", *x)
            if p in gr and n in gr:
                t = {gr[p], gr[n]}
                if t == {"D", "OC"}: con["D|OC"] += 1
                if t == {"D", "OR"}: con["D|OR"] += 1
        out["st"].append(dict(U=len(gr), n=g(lambda c: True), ind=g(lambda c: all1[c] == cls.get(c, 0.0)), ov=g(lambda c: (c[1], c[2]) in ex), rule=rules, pol={q: sum(1 for c in gr if gr[c] == "D" and c[0] == q) for q in ("NEG", "POS")}, con=con,
                              r4=len([1 for r, h, b in w_all_r4(w, f)]), cor=g(lambda c: lab[c]), wr=g(lambda c: not lab[c])))
        top = max(L.values()); hs = {}
        for x in GR:
            cs = [c for c in gr if gr[c] == x]; n = len(cs); kk = -(-n // 10); cut = sorted((sc[c] for c in cs), reverse=True)[kk - 1]; se = [c for c in cs if sc[c] >= cut]
            hs[x] = [str(F(sum(not lab[c] for c in se), len(se))), str(F(sum(not lab[c] for c in cs), n)), str(F(len(se), n)), len(se), sum(1 for c in se if sc[c] == top), sum(1 for c in cs if sc[c] in set(L.values())), n]
        out["hs"].append(hs)
    out["W"] = {n: {"macro": str(C.mean(C.macro(x) for x in v)), **{g: str(C.mean(x[g] for x in v)) for g in GR}} for n, v in A.items()}
    return out
def w_all_r4(w, f):
    """every substitution of R4 over the universe, a head outside the vocabulary included (the report's count)"""
    r = next(r for r in w.rules if r[0] == "R4"); b1, b2 = r[2]; by = {}
    for c in f["U"]:
        if (c[0], c[1]) == (b2[0], b2[1]): by.setdefault(c[2][0], []).append(c)
    return [(1, c, d) for c in f["U"] if (c[0], c[1]) == (b1[0], b1[1]) for d in by.get(c[2][1], [])]
if __name__ == "__main__":
    with Pool(2) as p: json.dump(p.map(one, range(30)), open(S + "extras.json", "w"))
    print("done")
