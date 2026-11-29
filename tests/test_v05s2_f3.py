"""v0.5 stage 2: F3 end to end. A small F3 agent, written here from INSTRUCTIONS_F3.md alone (plain Python, no import of tesaron or
audit), recomputes every field of the schema from the F3 inputs of a test step run on development worlds with a SYNTHETIC truth
function and a SYNTHETIC given support (R1-4); the frozen compare script must find 0 disagreements with the run's own numbers. The
agent also recomputes arms S and O and the flat-profile benchmark (PREREG 3.4). No real correctness is computed."""

import itertools
import json
import math
from math import comb
import shutil
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import test_v05s2_common as common
from audit.v05.f3 import compare as CMP

ROOT = Path(__file__).resolve().parent.parent
Z = 1.6448536269514722


def frac(f: Fraction) -> str:
    return f"{f.numerator}/{f.denominator}"


def atom_of(text):
    pred, rest = text.split("(", 1)
    return pred, tuple(rest[:-1].split(","))


def text_of(atom):
    return f"{atom[0]}({','.join(atom[1])})"


def is_var(a):
    return a[:1].isupper()


class Agent:
    """Follows INSTRUCTIONS_F3.md, step by step."""

    def __init__(self, inp):
        self.inp = inp
        self.ents = inp["entities"]
        self.vocab = {atom_of(a) for a in inp["vocabulary"]}
        self.rules = inp["rules"]
        self.truth = {atom_of(a): v for a, v in inp["truth"].items()}
        self.floor, self.alpha_e = float(inp["floor"]), float(inp["alpha_e"])
        self.units_cls = {atom_of(u["atom"]): (float(u["mu_pos"]), u["status"]) for u in inp["class_units"]}

    def ground(self, lit, theta):
        return (lit["channel"], lit["pred"], tuple(theta[a] if is_var(a) else a for a in lit["args"]))

    def instances(self, facts):
        out = []
        for rule in self.rules:
            lits = [rule["head"], *rule["body"]]
            vs = sorted({a for l in lits for a in l["args"] if is_var(a)})
            for vals in itertools.product(self.ents, repeat=len(vs)):
                theta = dict(zip(vs, vals))
                body = [self.ground(l, theta) for l in rule["body"]]
                head = self.ground(rule["head"], theta)
                if all(b in facts for b in body) and (head[1], head[2]) in self.vocab:
                    out.append((head, body))
        return out

    def closure(self, facts):
        facts = {f for f in facts if (f[1], f[2]) in self.vocab}
        while True:
            new = {h for h, _ in self.instances(facts)} - facts
            if not new:
                return facts
            facts |= new

    def conflicts(self, facts):
        cl = self.closure(facts)
        return {(p, a) for c, p, a in cl if c == "POS"} & {(p, a) for c, p, a in cl if c == "NEG"}

    def estimate(self, with_class):
        reports = self.inp["reports_derive"]
        supply = {}
        for r in reports:
            f = (r["polarity"], *atom_of(r["atom"]))
            supply[f] = supply.get(f, 0) + 1
        if with_class:
            for atom, (mu, status) in self.units_cls.items():
                if status == "OBSERVED" and mu >= self.alpha_e:
                    f = ("POS", *atom)
                    supply[f] = supply.get(f, 0) + 1
        facts = set(supply)
        base = self.conflicts(facts)
        implicated = set()
        for r in reports:
            f = (r["polarity"], *atom_of(r["atom"]))
            if supply[f] == 1 and self.conflicts(facts - {f}) != base:
                implicated.add(r["row_id"])
        self.implicated = implicated
        out = {}
        for s in self.inp["sources"]:
            mine = [r for r in reports if r["source"] == s]
            n, c = len(mine), sum(1 for r in mine if r["row_id"] in implicated)
            out[s] = {"n_s": n, "c_s": c, "d_s": Fraction(n - c + 1, n + 2)}
        return out

    def system(self, support=None, degree_of=None):
        """The statements of the system whose relation units get `degree_of(report)` (default: the support of the report's source)."""
        degree_of = degree_of or (lambda r: support[r["source"]])
        pos, neg = {}, {}
        for r in self.inp["reports_derive"]:
            a = atom_of(r["atom"])
            (pos if r["polarity"] == "POS" else neg).setdefault(a, []).append(degree_of(r))
        units = {}
        for a in set(pos) | set(neg):
            units[a] = (max(pos.get(a, [0.0])), max(neg.get(a, [0.0])))
        for a, (mu, status) in self.units_cls.items():
            if status != "NOT_COMPUTED":
                units[a] = (mu, 0.0)
        initial = {}
        for a, (mp, mn) in units.items():
            if mp >= self.floor:
                initial[("POS", *a)] = mp
            if mn >= self.floor:
                initial[("NEG", *a)] = mn
        cl = self.closure(set(initial))
        s = {f: initial.get(f, 0.0) for f in cl}
        inst = self.instances(cl)
        changed = True
        while changed:
            changed = False
            for head, body in inst:
                cand = min(s[b] for b in body)
                if cand > s[head]:
                    s[head], changed = cand, True
        stm = {}
        for a in sorted({(f[1], f[2]) for f, v in s.items() if v > 0}):
            sp, sn = s.get(("POS", *a), 0.0), s.get(("NEG", *a), 0.0)
            if sp == sn:
                continue
            value, degree = ("T", sp) if sp > sn else ("F", sn)
            mp, mn = units.get(a, (0.0, 0.0))
            stm[a] = {"value": value, "degree": degree, "derived": mp < degree and mn < degree,
                      "correct": (value == "T") == self.truth[a]}
        return stm


def bands_of(degs, B):
    n = len(degs)
    out = []
    for x in degs:
        L, E = sum(1 for y in degs if y < x), sum(1 for y in degs if y == x)
        u = Fraction(2 * L + E, 2 * n)
        out.append(int(math.floor(u * B)))
    return out


def outcome(pairs, B, tol):
    degs = [d for d, _ in pairs]
    n = len(degs)
    bands = bands_of(degs, B) if n else []
    sizes = [sum(1 for b in bands if b == k) for k in range(B)]
    defined = all(x >= 20 for x in sizes)
    if not defined:
        return {"n": n, "n_bands": B, "band_sizes": sizes, "defined": False, "errors": None, "outcome": "UNDEFINED"}
    errs = [Fraction(sum(1 for (d, ok), b in zip(pairs, bands) if b == k and not ok), sizes[k]) for k in range(B)]
    holds = all(errs[k + 1] <= errs[k] + tol for k in range(B - 1))
    return {"n": n, "n_bands": B, "band_sizes": sizes, "defined": True, "errors": [frac(e) for e in errs],
            "outcome": "HOLDS" if holds else "FAILS"}


def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [None] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = Fraction(i + j + 2, 2)
        i = j + 1
    return r


def spearman(x, y):
    rx, ry = ranks(x), ranks(y)
    n = len(x)
    mx, my = sum(rx) / n, sum(ry) / n
    vx, vy = sum((a - mx) ** 2 for a in rx), sum((b - my) ** 2 for b in ry)
    if vx == 0 or vy == 0:
        return None
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    return float(cov) / math.sqrt(float(vx * vy))


def flat_p(sizes, wrong):
    """P_w of INSTRUCTIONS_F3.md step 7c, from the definition (three nested sums)."""
    n, tol, total = sum(sizes), Fraction(1, 20), 0
    for w0 in range(0, min(sizes[0], wrong) + 1):
        for w1 in range(0, min(sizes[1], wrong - w0) + 1):
            w2 = wrong - w0 - w1
            if w2 > sizes[2]:
                continue
            e0, e1, e2 = Fraction(w0, sizes[0]), Fraction(w1, sizes[1]), Fraction(w2, sizes[2])
            if e1 <= e0 + tol and e2 <= e1 + tol:
                total += comb(sizes[0], w0) * comb(sizes[1], w1) * comb(sizes[2], w2)
    return Fraction(total, comb(n, wrong))


def distribution(ps):
    """P(X = k) of independent trials with success probabilities ps (a plain convolution)."""
    pmf = [Fraction(1)]
    for p in ps:
        pmf = [(pmf[k] * (1 - p) if k < len(pmf) else 0) + (pmf[k - 1] * p if k >= 1 else 0) for k in range(len(pmf) + 1)]
    return pmf


def agent_world(inp):
    """(the world file, the exact values the table needs)."""
    ag = Agent(inp)
    est_c = ag.estimate(False)
    est = ag.estimate(True)  # the last call: `ag.implicated` is that of the estimator with class facts
    implicated = set(ag.implicated)
    tol = Fraction(1, 20)
    doc = {"world_seed": inp["world_seed"],
           "sources": {s: {**v, "d_s": frac(v["d_s"])} for s, v in est.items()},
           "sources_c": {s: {**v, "d_s": frac(v["d_s"])} for s, v in est_c.items()}}
    systems = {"learned": ag.system({s: float(v["d_s"]) for s, v in est.items()}),
               "given": ag.system({s: float(v) for s, v in inp["given_support"].items()}),
               "learned_c": ag.system({s: float(v["d_s"]) for s, v in est_c.items()})}
    for name in ("learned", "given"):
        stm = systems[name]
        items = [(a, v) for a, v in stm.items()]
        bands = bands_of([v["degree"] for _, v in items], 3)
        pairs = [(v["degree"], v["correct"]) for _, v in items]
        derived = [(v["degree"], v["correct"]) for a, v in items if v["derived"]]
        relation = [(v["degree"], v["correct"]) for a, v in items if not a[0].startswith("c")]
        doc[name] = {
            "statements": {text_of(a): {"value": v["value"], "degree": repr(v["degree"]), "derived": v["derived"], "band": b,
                                        "correct": v["correct"]} for (a, v), b in zip(items, bands)},
            "t2": outcome(pairs, 3, tol),
            "arms": {"D": outcome(derived, 3, tol), "L": outcome(relation, 3, tol), "B2": outcome(pairs, 2, tol),
                     "B5": outcome(pairs, 5, tol), "Z": outcome(pairs, 3, Fraction(0))},
        }
    cpairs = [(v["degree"], v["correct"]) for v in systems["learned_c"].values()]
    doc["learned_c"] = {"t2": outcome(cpairs, 3, tol)}
    lp = [(v["degree"], v["correct"]) for v in systems["learned"].values()]
    doc["nt2"] = outcome([(1.0 - d, ok) for d, ok in lp], 3, tol)
    srcs = sorted(est)
    doc["spearman"] = spearman([est[s]["d_s"] for s in srcs], [float(inp["given_support"][s]) for s in srcs])

    def t2_of(stm):
        return outcome([(v["degree"], v["correct"]) for v in stm.values()], 3, tol)

    # arm S: the 20 permutations of the input; source names[i] gets the d_s of names[perm[i]]
    outs = []
    for perm in inp["permutations"]:
        sup = {srcs[i]: float(est[srcs[perm[i]]]["d_s"]) for i in range(len(srcs))}
        outs.append(t2_of(ag.system(sup))["outcome"])
    doc["arm_s"] = {"outcomes": outs, "h": frac(Fraction(outs.count("HOLDS"), 20))}
    # arm O: report r of source s gets (n_s - c_s + [r implicated]) / (n_s + 1)
    def own(r):
        v = est[r["source"]]
        d = Fraction(v["n_s"] - v["c_s"] + (1 if r["row_id"] in implicated else 0), v["n_s"] + 1)
        return d.numerator / d.denominator

    doc["arm_o"] = t2_of(ag.system(degree_of=own))
    # the flat-profile benchmark: P_w of each defined system
    exact = {}
    for name in ("learned", "given"):
        o = doc[name]["t2"]
        if o["defined"]:
            wrong = sum(1 for v in doc[name]["statements"].values() if not v["correct"])
            exact[name] = flat_p(o["band_sizes"], wrong)
        else:
            exact[name] = None
    doc["flat_profile"] = {k: None if v is None else repr(v.numerator / v.denominator) for k, v in exact.items()}
    return doc, exact


def wilson(h, n):
    p = h / n
    z2 = Z * Z
    centre = p + z2 / (2 * n)
    spread = Z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n))
    return (centre - spread) / (1 + z2 / n)


def row(outs, with_holds=True):
    h, f, u = outs.count("HOLDS"), outs.count("FAILS"), outs.count("UNDEFINED")
    d = h + f
    b = wilson(h, d) if d else None
    out = {"n_holds": h, "n_fails": f, "n_undefined": u, "n_defined": d, "wilson_lower": None if b is None else format(b, ".3f")}
    if with_holds:
        out["holds"] = d >= 16 and b is not None and b >= 0.80
    return out


def agent_table(docs, draws, exacts):
    order = sorted(range(len(docs)), key=lambda i: draws[i])
    docs = [docs[i] for i in order]
    exacts = [exacts[i] for i in order]
    seeds = [d["world_seed"] for d in docs]
    t = [d["learned"]["t2"]["outcome"] for d in docs]
    t2 = row(t, False)
    t2["verdict"] = "INSUFFICIENT" if t2["n_defined"] < 16 else ("HOLDS" if wilson(t2["n_holds"], t2["n_defined"]) >= 0.80 else "FAILS")
    t2["first_failing_world"] = next((s for s, o in zip(seeds, t) if o == "FAILS"), None)
    arms = {"R": row([d["given"]["t2"]["outcome"] for d in docs])}
    for a in ("D", "L", "B2", "B5", "Z"):
        arms[f"{a}_learned"] = row([d["learned"]["arms"][a]["outcome"] for d in docs])
        arms[f"{a}_given"] = row([d["given"]["arms"][a]["outcome"] for d in docs])
    arms["C"] = row([d["learned_c"]["t2"]["outcome"] for d in docs])
    arms["U"] = row(["FAILS" if o == "UNDEFINED" else o for o in t])
    arms["O"] = row([d["arm_o"]["outcome"] for d in docs])
    nt = [d["nt2"]["outcome"] for d in docs]
    nt2 = {"n_defined_t2": sum(o != "UNDEFINED" for o in t),
           "n_nt2_holds_on_t2_defined": sum(o != "UNDEFINED" and p == "HOLDS" for o, p in zip(t, nt)),
           "n_both_hold": sum(o == "HOLDS" and p == "HOLDS" for o, p in zip(t, nt))}
    pooled = {}
    for name in ("learned", "given"):
        bands = []
        for k in range(3):
            n = sum(1 for d in docs for s in d[name]["statements"].values() if s["band"] == k)
            w = sum(1 for d in docs for s in d[name]["statements"].values() if s["band"] == k and not s["correct"])
            bands.append({"n": n, "wrong": w, "error": frac(Fraction(w, n)) if n else None})
        pooled[name] = bands
    flat = {}
    for name in ("learned", "given"):
        mine = [(d, e[name]) for d, e in zip(docs, exacts) if d[name]["t2"]["outcome"] != "UNDEFINED"]
        ps = [p for _, p in mine]
        total = sum(ps, Fraction(0))
        pmf, cum, q95 = distribution(ps), Fraction(0), None
        for q, m in enumerate(pmf):
            cum += m
            if cum >= Fraction(95, 100):
                q95 = q
                break
        n_st = sum(len(d[name]["statements"]) for d, _ in mine)
        n_wr = sum(1 for d, _ in mine for v in d[name]["statements"].values() if not v["correct"])
        flat[name] = {"n_defined": len(mine), "n_holds": sum(1 for d, _ in mine if d[name]["t2"]["outcome"] == "HOLDS"),
                      "sum_p": repr(total.numerator / total.denominator), "q95": q95, "n_statements": n_st, "n_wrong": n_wr,
                      "pooled_error": frac(Fraction(n_wr, n_st)) if n_st else None}
    mine = [d for d in docs if d["learned"]["t2"]["outcome"] != "UNDEFINED"]
    hs = [Fraction(d["arm_s"]["h"]) for d in mine]
    corrected = [Fraction(d["arm_s"]["outcomes"].count("HOLDS") + 1, 21) for d in mine]
    sum_u = sum(d["arm_s"]["outcomes"].count("UNDEFINED") for d in mine)
    n_holds = sum(1 for d in mine if d["learned"]["t2"]["outcome"] == "HOLDS")
    tail = sum(distribution(corrected)[n_holds:], Fraction(0))
    s_block = {"n_defined_t2": len(mine), "n_holds": n_holds, "sum_h": frac(sum(hs, Fraction(0))), "sum_u": sum_u,
               "p_at_least": repr(tail.numerator / tail.denominator)}
    sp = [d["spearman"] for d in docs if d["spearman"] is not None]
    srt = sorted(sp)
    med = None if not srt else (srt[len(srt) // 2] if len(srt) % 2 else (srt[len(srt) // 2 - 1] + srt[len(srt) // 2]) / 2)
    return {"t2": t2, "arms": arms, "nt2": nt2, "pooled": pooled, "flat": flat, "s": s_block,
            "spearman": {"median": med, "n_defined": len(sp), "n_positive": sum(v > 0 for v in sp),
                         "n_undefined": len(docs) - len(sp)}}


class F3EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_dir = common.make_run("a", 2)
        cls.tmp = Path(tempfile.mkdtemp(prefix="v05s2_f3_"))
        cls.agent = cls.tmp / "agent"
        cls.agent.mkdir()
        docs, draws, exacts = [], [], []
        for p in sorted((cls.run_dir / "F3_INPUTS").glob("*.json")):
            inp = json.loads(p.read_text(encoding="utf-8"))
            doc, exact = agent_world(inp)
            (cls.agent / f"{inp['world_seed']}.json").write_text(json.dumps(doc), encoding="utf-8")
            docs.append(doc)
            draws.append(inp["draw_index"])
            exacts.append(exact)
        (cls.agent / "verdict_table.json").write_text(json.dumps(agent_table(docs, draws, exacts)), encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def test_the_agent_and_the_run_agree_on_every_field(self):
        doc = CMP.compare_dirs(self.run_dir, self.agent)
        self.assertEqual(doc["n_worlds_run"], 2)
        self.assertEqual(doc["n_worlds_agent"], 2)
        self.assertEqual(doc["disagreements"][:3], [])
        self.assertTrue(doc["all_equal"])

    def test_the_command_line_writes_f3_compare_and_exits_zero(self):
        out = self.tmp / "F3_COMPARE.json"
        self.assertEqual(CMP.main([str(self.run_dir), str(self.agent), "-o", str(out)]), 0)
        self.assertTrue(json.loads(out.read_text(encoding="utf-8"))["all_equal"])
        self.assertNotIn(b"\r", out.read_bytes())

    def test_a_tampered_agent_file_is_found_with_its_affected_test(self):
        seed = "930000"
        path = self.agent / f"{seed}.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        s = sorted(doc["sources"])[0]
        saved = path.read_text(encoding="utf-8")
        try:
            doc["sources"][s]["d_s"] = "1/1"
            path.write_text(json.dumps(doc), encoding="utf-8")
            res = CMP.compare_dirs(self.run_dir, self.agent)
            self.assertFalse(res["all_equal"])
            d = [x for x in res["disagreements"] if x["field"] == f"sources/{s}/d_s"]
            self.assertEqual(len(d), 1)
            self.assertEqual(d[0]["affected_tests"], ["T-2"])
        finally:
            path.write_text(saved, encoding="utf-8")
        self.assertTrue(CMP.compare_dirs(self.run_dir, self.agent)["all_equal"])

    def test_the_interpretation_fields_are_really_compared(self):
        path = self.agent / "930000.json"
        saved = path.read_text(encoding="utf-8")
        try:
            doc = json.loads(saved)
            doc["arm_s"]["outcomes"][3] = "FAILS" if doc["arm_s"]["outcomes"][3] == "HOLDS" else "HOLDS"
            path.write_text(json.dumps(doc), encoding="utf-8")
            res = CMP.compare_dirs(self.run_dir, self.agent)
            d = [x for x in res["disagreements"] if x["field"] == "arm_s/outcomes/3"]
            self.assertEqual(len(d), 1)
            self.assertEqual((d[0]["affected_tests"], d[0]["affects_verdict"], d[0]["affects_interpretation"]),
                             (["interpretation"], False, True))
        finally:
            path.write_text(saved, encoding="utf-8")
        self.assertTrue(CMP.compare_dirs(self.run_dir, self.agent)["all_equal"])

    def test_the_agent_numbers_for_s_o_and_the_flat_profile_exist_and_are_shaped(self):
        doc = json.loads((self.agent / "930000.json").read_text(encoding="utf-8"))
        self.assertEqual(len(doc["arm_s"]["outcomes"]), 20)
        self.assertIn(doc["arm_o"]["outcome"], ("HOLDS", "FAILS", "UNDEFINED"))
        self.assertEqual(sorted(doc["flat_profile"]), ["given", "learned"])
        table = json.loads((self.agent / "verdict_table.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(table["flat"]["learned"]),
                         ["n_defined", "n_holds", "n_statements", "n_wrong", "pooled_error", "q95", "sum_p"])
        self.assertEqual(sorted(table["s"]), ["n_defined_t2", "n_holds", "p_at_least", "sum_h", "sum_u"])
        self.assertIn("O", table["arms"])

    def test_the_run_is_the_sources_a_real_estimator_counts(self):
        # the F3 inputs carry D_derive reports only, and the agent's n_s adds up to their number
        inp = json.loads((self.run_dir / "F3_INPUTS" / "930000.json").read_text(encoding="utf-8"))
        doc = json.loads((self.agent / "930000.json").read_text(encoding="utf-8"))
        self.assertEqual(sum(v["n_s"] for v in doc["sources"].values()), len(inp["reports_derive"]))


if __name__ == "__main__":
    unittest.main()
