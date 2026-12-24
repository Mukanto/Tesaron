"""My own check of the audit's findings B1 to B4 on the published run (post hoc; no result of the study). Own closure and scoring from F3_INPUTS/; it must first
reproduce every published AUC of the arms L and E."""
import json, random, re, statistics as st, sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from pathlib import Path
D = Path("E:/Claude Projects/Tesaron/run/v06/run-5cfa967cd6d57d6c"); G3 = ("OC", "OR", "D")
atom = lambda t: (t[:t.index("(")], tuple(t[t.index("(") + 1:-1].split(",")))
def ground(facts, rules, vocab):
    known, inst = set(facts), {}
    while True:
        by = defaultdict(list); [by[(c, p)].append(a) for c, p, a in known]; new = set()
        for r in rules:
            def rec(i, sub, body):
                if i == len(r["body"]):
                    h = r["head"]; args = tuple(sub.get(x, x) for x in h["args"])
                    if (h["pred"], args) in vocab: f = (h["channel"], h["pred"], args); inst[(f, tuple(body))] = 1; new.add(f)
                    return
                b = r["body"][i]
                for a in by[(b["channel"], b["pred"])]:
                    s2 = dict(sub); ok = len(a) == len(b["args"])
                    for x, v in zip(b["args"], a):
                        if x[0].isupper(): ok = ok and s2.setdefault(x, v) == v
                        else: ok = ok and x == v
                    if ok: rec(i + 1, s2, body + [(b["channel"], b["pred"], a)])
            rec(0, {}, [])
        if new <= known: return known, list(inst)
        known |= new
def score(init, known, inst):
    s = {f: init.get(f, 0.0) for f in known}; go = True
    while go:
        go = False
        for h, b in inst:
            v = min(s[x] for x in b)
            if v > s[h]: s[h] = v; go = True
    return s
def auc(rows):
    c = [x for x, ok in rows if ok]; w = [x for x, ok in rows if not ok]
    return F(sum(2 * (a > b) + (a == b) for a in c for b in w), 2 * len(c) * len(w)) if c and w else None
def world(w):
    a = json.loads((D / "F3_INPUTS" / f"attempt_{w['attempt']:02d}.json").read_text(encoding="utf-8")); vocab = {atom(t) for t in a["vocabulary"]}; truth = {atom(t): v for t, v in a["truth"].items()}
    rel = sorted((x for x in vocab if not x[0].startswith("c"))); fold = {rel[v]: j % 4 for j, v in enumerate(a["split_permutation"]["values"])}; rng = random.Random(1000 + w["attempt"]); out = Counter(); m = defaultdict(list); pol = defaultdict(list)
    for f in w["folds"]:
        k = f["fold"]; R = [(r["polarity"], *atom(r["atom"]), r["source"]) for r in a["reports"] if fold[atom(r["atom"])] == k]; cls = {}
        for u in a["class_units"]:
            if u["status"] != "NOT_COMPUTED" and atom(u["atom"]) in vocab:
                for ch, mu in (("POS", float(u["mu_pos"] or 0)), ("NEG", float(u["mu_neg"] or 0))):
                    if mu > 0.0: cls[(ch, *atom(u["atom"]))] = mu
        obs = {("POS", *atom(u["atom"])) for u in a["class_units"] if u["status"] == "OBSERVED" and float(u["mu_pos"] or 0) > 0}; reported = {(p, q, x) for p, q, x, _ in R}
        init = lambda d: {**cls, **{t: max(d[s] for p, q, x, s in R if (p, q, x) == t) for t in reported}}
        known, inst = ground(set(cls) | reported, a["rules"], vocab); grp = {c: "OC" if c in obs else "OR" if c in reported else "D" for c in known}; ok = {c: truth[c[1:]] == (c[0] == "POS") for c in known}
        for c in known: out["class atoms" if c[1].startswith("c") else "held-out fold" if fold[c[1:]] == k else "other folds"] += 1; out["claims"] += 1
        def macro(d, name):
            s = score(init(d), known, inst); v = {g: auc([(s[c], ok[c]) for c in known if grp[c] == g]) for g in G3}; m[name].append(v); return s, v
        L = {s: float(x["degree"]) for s, x in f["s12"]["sources"].items()}; s, v = macro(L, "L"); assert all(v[g] == F(f["auc_L"][g]["auc"]) for g in G3), "L differs"
        for ch in ("POS", "NEG"): pol[ch].append(auc([(s[c], ok[c]) for c in known if grp[c] == "OR" and c[0] == ch])); out[f"OR {ch}"] += sum(grp[c] == "OR" and c[0] == ch for c in known)
        e = st.median(sorted(L.values())); _, v = macro(dict.fromkeys(L, e), "E"); assert all(v[g] == F(f["E"]["auc"][g]["auc"]) for g in G3), "E differs"
        lo, hi = min(L.values()), max(L.values()); macro({s: hi + lo - d for s, d in L.items()}, "L inverted")
        acc = []
        for _ in range(20): p = list(L.values()); rng.shuffle(p); t = score(init(dict(zip(L, p))), known, inst); acc.append({g: auc([(t[c], ok[c]) for c in known if grp[c] == g]) for g in G3})
        m["L permuted over all eight"].append({g: sum(x[g] for x in acc) / 20 for g in G3})
    mean = lambda x: sum(x) / len(x); d = [x for x in pol["POS"] if x is not None], [x for x in pol["NEG"] if x is not None]
    return out, {n: {**{g: float(mean([x[g] for x in v])) for g in G3}, "M": float(mean([mean(list(x.values())) for x in v]))} for n, v in m.items()}, [float(mean(x)) if x else None for x in d]
if __name__ == "__main__":
    W = json.loads((D / "RESULTS.json").read_text(encoding="utf-8"))["worlds"]
    with ProcessPoolExecutor(3) as ex: r = list(ex.map(world, W))
    print("every published AUC of L and E reproduced in", len(r), "worlds"); n = sum((x[0] for x in r), Counter()); print("B1", {k: (v, round(v / n["claims"], 3)) for k, v in n.items()})
    S = [float(F(w["M_S"])) for w in W]
    for a in r[0][1]:
        M = [x[1][a]["M"] for x in r]; print(f"B2/B3 {a}: mean {st.mean(M):.3f}, t {(st.mean(M) - .5) / (st.stdev(M) / 30 ** .5):.1f}, worlds > 0.5: {sum(m > .5 for m in M)}, " + ", ".join(f"{g} {st.mean(x[1][a][g] for x in r):.3f}" for g in G3))
    P = [x[1]["L permuted over all eight"]["M"] for x in r]; L = [x[1]["L"]["M"] for x in r]; print(f"B3 L - permuted {st.mean(a - b for a, b in zip(L, P)):.3f}, positive in {sum(a > b for a, b in zip(L, P))}; S - permuted {st.mean(a - b for a, b in zip(S, P)):.3f}; S {st.mean(S):.3f}")
    for i, ch in enumerate(("POS", "NEG")): v = [x[2][i] for x in r if x[2][i] is not None]; print(f"B4 OR {ch}: mean over worlds {st.mean(v):.3f} ({len(v)} worlds)")
