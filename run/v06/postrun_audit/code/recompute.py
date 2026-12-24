"""Auditor's recomputation of RESULTS.json and of the further descriptive analyses from F3_INPUTS (own code, stdlib only).
usage: recompute.py RUN_DIR OUT.json [TRUE_REL.json]"""
import sys, json, math, time, os
from fractions import Fraction as F
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mycore as C
GR = C.GR
fr = lambda x: None if x is None else f"{x.numerator}/{x.denominator}"
def stmts(w, deg, reports, only=None):
    """v0.5 S-14 at the 0.50 floor: [(claim, degree)]"""
    init = {f: v for f, v in w.init(deg, reports).items() if v >= 0.5}
    cl, inst = C.closure_with_instances(set(init), w.rules, w.vocab); s = C.Graph(inst).widest(init); out = []
    for a in sorted({(f[1], f[2]) for f in s}):
        p, n = s.get(("POS", *a), 0.0), s.get(("NEG", *a), 0.0)
        if p == n or (only is not None and w.fold.get(a) != only): continue
        out.append((("POS", *a), p) if p > n else (("NEG", *a), n))
    return out
def bands(st, w):
    d = [x for _, x in st]; n = len(d); srt = sorted(d); import bisect
    b = []
    for x in d:
        lo = bisect.bisect_left(srt, x); e = bisect.bisect_right(srt, x) - lo
        b.append(3 * (2 * lo + e) // (2 * n))
    sz = [b.count(k) for k in range(3)]; wr = [sum(1 for (c, _), y in zip(st, b) if y == k and not w.label(c)) for k in range(3)]
    if min(sz, default=0) < 20: return "UNDEFINED", sz, wr
    e = [F(a, m) for a, m in zip(wr, sz)]
    return ("HOLDS" if all(e[k + 1] <= e[k] + F(1, 20) for k in (0, 1)) else "FAILS"), sz, wr
def flat(sz, wrong):
    n0, n1, n2 = sz; tot = 0
    for a in range(min(n0, wrong) + 1):
        for b in range(min(n1, wrong - a) + 1):
            c = wrong - a - b
            if c > n2: continue
            if F(b, n1) <= F(a, n0) + F(1, 20) and F(c, n2) <= F(b, n1) + F(1, 20): tot += math.comb(n0, a) * math.comb(n1, b) * math.comb(n2, c)
    return F(tot, math.comb(sum(sz), wrong))
def attempt(args):
    path, true_rel, perms = args
    doc = json.load(open(path, encoding="utf-8"))
    if doc["stage_status"] != "valid": return dict(attempt=doc["attempt"], status=doc["stage_status"], reason=doc["validity_reason"])
    w = C.World(doc); fails = w.failures()
    out = dict(attempt=w.i, status="ineligible" if fails else "eligible", failures=fails, assignment={C.atom_text(a): k for a, k in w.fold.items()},
               claims=[{C.claim_text(c): [f["gr"][c], f["lab"][c]] for c in f["U"]} for f in w.f])
    if fails: return out
    res = {a: [] for a in ("L", "E", "S", "IN", "EMIN", "EMAX", "TRUE")}; folds = []; pooled = []; subs = {m: {a: [] for a in ("L", "E", "S", "IN", "TRUE")} for m in ("path", "assign", "wall")}
    kept = {m: {g: 0 for g in GR} for m in subs}; removed = {m: 0 for m in subs}; cont = {"D|OC": [], "D|OR": []}; cells = []
    ftd = []; struct = []
    for k, f in enumerate(w.f):
        est, imp, M, cl = C.s12(f["tr"], w.cfacts, w.rules, w.vocab, w.src); degL = {s: float(est[s][2]) for s in w.src}
        sc = {"L": w.score(k, degL)}; assert set(sc["L"]) == f["U"]
        x = sorted(degL.values()); c = (x[3] + x[4]) / 2
        for name, v in (("E", c), ("EMIN", x[0]), ("EMAX", x[-1])): sc[name] = w.score(k, {s: v for s in w.src})
        ein, _, _, _ = C.s12(f["ev"], w.cfacts, w.rules, w.vocab, w.src); sc["IN"] = w.score(k, {s: float(ein[s][2]) for s in w.src})
        if true_rel: sc["TRUE"] = w.score(k, true_rel)
        gr, lab = f["gr"], f["lab"]; A = {a: C.comp_auc(sc[a], gr, lab) for a in sc}
        cnt = {g: C.auc_counts([sc["L"][q] for q in gr if gr[q] == g and lab[q]], [sc["L"][q] for q in gr if gr[q] == g and not lab[q]]) for g in GR}
        rev = {q: 1 - F(v) for q, v in sc["L"].items()}; R = C.comp_auc(rev, gr, lab); mirror_ok = all(R[g] == 1 - A["L"][g] for g in GR)
        feats, mt, pd, td, perm = C.s_arm(w, k, degL, M, [est[s][0] for s in w.src]); PA = [C.comp_auc(p, gr, lab) for p in perm]
        for a in A: res[a].append(A[a])
        res["S"].append({"perm": PA})
        cells.append({g: [cnt[g][0], cnt[g][1]] for g in GR})
        pooled.append(C.auc([sc["L"][q] for q in gr if lab[q]], [sc["L"][q] for q in gr if not lab[q]]))
        # masks
        all1 = w.score(k, {s: 1.0 for s in w.src}); _, ci = C.closure_with_instances(set(w.cinit), w.rules, w.vocab); cls = C.Graph(ci).widest(w.cinit)
        exposed = {(q[1], q[2]) for q in cl}
        keep = {"path": {q: all1[q] != cls.get(q, 0.0) for q in gr}, "assign": {q: max(p[q] for p in perm) > min(p[q] for p in perm) for q in gr},
                "wall": {q: (q[1], q[2]) not in exposed for q in gr}}
        for m, kp in keep.items():
            for a in ("L", "E", "IN") + (("TRUE",) if true_rel else ()): subs[m][a].append(C.comp_auc(sc[a], gr, lab, kp))
            pp = [C.comp_auc(p, gr, lab, kp) for p in perm]; subs[m]["S"].append({g: C.mean(p[g] for p in pp) for g in GR})
            for q in gr:
                if kp[q]: kept[m][gr[q]] += 1
                else: removed[m] += 1
        for a in {(q[1], q[2]) for q in gr}:
            p, n = ("POS", *a), ("NEG", *a)
            if p in gr and n in gr and {gr[p], gr[n]} in ({"D", "OC"}, {"D", "OR"}):
                t = "D|OC" if "OC" in (gr[p], gr[n]) else "D|OR"; good, bad = (p, n) if lab[p] else (n, p)
                cont[t].append(F(1) if sc["L"][good] > sc["L"][bad] else F(1, 2) if sc["L"][good] == sc["L"][bad] else F(0))
        ftd.append(bands(stmts(w, degL, f["ev"], only=k), w)[0])
        struct.append(dict(nU=len(gr), n={g: sum(1 for v in gr.values() if v == g) for g in GR}))
        folds.append(dict(s12={s: [est[s][0], est[s][1], fr(est[s][2]), repr(degL[s])] for s in w.src}, implicated=imp, scores={C.claim_text(q): repr(v) for q, v in sc["L"].items()},
                          counts=cnt, c=repr(c), feats=feats, matching=[[w.src[a], w.src[b]] for a, b in mt], pd=[fr(d) for d in pd], td=fr(td),
                          perms=[{**{g: fr(p[g]) for g in GR}, "macro": fr(C.macro(p))} for p in PA], mirror_ok=mirror_ok, aucE={g: fr(A["E"][g]) for g in GR}))
    W = {}
    for a in res:
        if a == "S":
            fm = [C.mean(C.macro(p) for p in x["perm"]) for x in res[a]]; fc = [{g: C.mean(p[g] for p in x["perm"]) for g in GR} for x in res[a]]
        elif res[a]: fm = [C.macro(x) for x in res[a]]; fc = res[a]
        else: continue
        W[a] = {"macro": C.mean(fm), **{g: C.mean(x[g] for x in fc) for g in GR}}
    SUB = {m: {a: {"macro": C.mean(C.macro(x) for x in v), **{g: C.mean(x[g] for x in v) for g in GR}} for a, v in d.items() if v} for m, d in subs.items()}
    ein, _, _, _ = C.s12(w.rep, w.cfacts, w.rules, w.vocab, w.src); dg = {s: float(ein[s][2]) for s in w.src}
    st = stmts(w, dg, w.rep); o, sz, wr = bands(st, w); t2 = dict(outcome=o, sizes=sz, wrong=wr, flat=fr(flat(sz, sum(wr))) if o != "UNDEFINED" else None, folds=ftd, degrees=dg)
    if perms: t2["s"] = [bands(stmts(w, {s: dg[w.src[p[i]]] for i, s in enumerate(w.src)}, w.rep), w)[0] for p in perms]
    J = lambda d: {k: fr(v) for k, v in d.items()}
    out.update(folds=folds, W={a: J(v) for a, v in W.items()}, SUB={m: {a: J(v) for a, v in d.items()} for m, d in SUB.items()}, kept=kept, removed=removed, pooled=fr(C.mean(pooled)),
               cont={t: [len(v), fr(sum(v, F(0)) / len(v)) if v else None] for t, v in cont.items()}, cells=cells, t2=t2, struct=struct)
    return out
if __name__ == "__main__":
    run, outp = sys.argv[1], sys.argv[2]; extra = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
    d = os.path.join(run, "F3_INPUTS"); files = sorted(x for x in os.listdir(d) if x.startswith("attempt_"))
    jobs = [(os.path.join(d, x), extra.get(str(int(x[8:10])), {}).get("true_rel"), extra.get(str(int(x[8:10])), {}).get("perms")) for x in files]
    t = time.time()
    with Pool(2) as p: res = p.map(attempt, jobs, chunksize=1)
    json.dump(res, open(outp, "w")); print("done", len(res), round(time.time() - t, 1))
