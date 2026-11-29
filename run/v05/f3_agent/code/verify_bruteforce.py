"""Cross-check of f3.py against the literal definitions of INSTRUCTIONS_F3.md:
- closure by brute force over all assignments of entities to rule variables, repeated until nothing changes;
- implicated reports: one brute-force closure of F minus the fact per singly supplied report;
- survival degrees: cut sweep (closure of the initial facts with degree >= t, t descending) vs the max-min fixpoint.

Usage: python -I verify_bruteforce.py <inputs_dir> [world_seed ...]   (no seeds: every world; implicated check on all)
"""
import glob
import itertools
import json
import os
import sys
import time
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f3  # noqa: E402

POS, NEG = "POS", "NEG"


def brute_closure(X, rules, ents, vocab):
    S = set(X)
    while True:
        new = set()
        for rule in rules:
            vs = rule.vars
            for combo in itertools.product(ents, repeat=len(vs)):
                b = dict(zip(vs, combo))
                ok = True
                for ch, pred, args in rule.body:
                    a = f3.atom_text(pred, tuple(b[x] if f3.is_var(x) else x for x in args))
                    if (ch, a) not in S:
                        ok = False
                        break
                if ok:
                    hch, hpred, hargs = rule.head
                    h = f3.atom_text(hpred, tuple(b[x] if f3.is_var(x) else x for x in hargs))
                    if h in vocab and (hch, h) not in S:
                        new.add((hch, h))
        if not new:
            return S
        S |= new


def check_world(w, do_implicated):
    vocab = set(w["vocabulary"])
    parsed = {a: f3.parse_atom(a) for a in w["vocabulary"]}
    rules = [f3.Rule(r) for r in w["rules"]]
    ctx = {"vocab": vocab, "parsed": parsed, "rules": rules}
    ents = w["entities"]
    problems = []
    for with_class in (True, False):
        est, imp, info = f3.estimator(w, ctx, with_class)
        F, K = info["F"], info["K"]
        Kb = brute_closure(F, rules, ents, vocab)
        if Kb != K:
            problems.append(f"closure(F) differs, class={with_class}")
        if do_implicated:
            supply = defaultdict(int)
            for r in w["reports_derive"]:
                supply[(r["polarity"], r["atom"])] += 1
            if with_class:
                for u in w["class_units"]:
                    if u["status"] == "OBSERVED" and float(u["mu_pos"]) >= float(w["alpha_e"]):
                        supply[(POS, u["atom"])] += 1
            CF = f3.conflicts(Kb)
            nimp = 0
            for r in w["reports_derive"]:
                f = (r["polarity"], r["atom"])
                bimp = False
                if supply[f] == 1:
                    bimp = f3.conflicts(brute_closure(F - {f}, rules, ents, vocab)) != CF
                if bimp != imp[r["row_id"]]:
                    problems.append(f"implicated differs {r['row_id']} class={with_class}")
                nimp += bimp
        if with_class:
            est_main = est
        else:
            est_c = est
    sources = w["sources"]
    sups = {
        "learned": {s: float(est_main[s]["d_s"]) for s in sources},
        "given": {s: float(w["given_support"][s]) for s in sources},
        "learned_c": {s: float(est_c[s]["d_s"]) for s in sources},
    }
    for name, sup in sups.items():
        deg = {r["row_id"]: sup[r["source"]] for r in w["reports_derive"]}
        stmts, info = f3.system(w, ctx, deg)
        init, K, s = info["init"], info["K"], info["s"]
        Kb = brute_closure(set(init), rules, ents, vocab)
        if Kb != K:
            problems.append(f"closure(init) differs {name}")
        # instance set vs brute-force enumeration over K
        inst_b = set()
        for rule in rules:
            for combo in itertools.product(ents, repeat=len(rule.vars)):
                b = dict(zip(rule.vars, combo))
                body = []
                for ch, pred, args in rule.body:
                    body.append((ch, f3.atom_text(pred, tuple(b[x] if f3.is_var(x) else x for x in args))))
                if all(x in K for x in body):
                    hch, hpred, hargs = rule.head
                    h = f3.atom_text(hpred, tuple(b[x] if f3.is_var(x) else x for x in hargs))
                    if h in vocab:
                        inst_b.add(((hch, h), tuple(sorted(set(body)))))
        if inst_b != set(info["insts"]):
            problems.append(f"instances differ {name}")
        # cut sweep
        cut = {}
        for t in sorted(set(init.values()), reverse=True):
            Ct = brute_closure({f for f, d in init.items() if d >= t}, rules, ents, vocab)
            for f in Ct:
                if f not in cut:
                    cut[f] = t
        if cut != s:
            problems.append(f"survival map differs {name}")
    return problems


def main():
    inp = sys.argv[1]
    seeds = sys.argv[2:]
    files = sorted(glob.glob(os.path.join(inp, "*.json")))
    if seeds:
        files = [os.path.join(inp, f"{s}.json") for s in seeds]
    total = 0
    for f in files:
        w = json.load(open(f, encoding="utf-8"))
        t = time.time()
        p = check_world(w, do_implicated=True)
        total += len(p)
        print(w["world_seed"], "problems", len(p), p[:5], "time", round(time.time() - t, 1), flush=True)
    print("TOTAL problems", total)


if __name__ == "__main__":
    main()
