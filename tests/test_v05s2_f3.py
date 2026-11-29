"""v0.5 stage 2: F3 end to end. A small F3 agent, written here from INSTRUCTIONS_F3.md alone (plain Python, no import of tesaron or
audit), recomputes every field of the schema from the F3 inputs of a test step run on development worlds with a SYNTHETIC truth
function; the frozen compare script must find 0 disagreements with the run's own numbers. No real correctness is computed."""

import itertools
import json
import math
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
        out = {}
        for s in self.inp["sources"]:
            mine = [r for r in reports if r["source"] == s]
            n, c = len(mine), sum(1 for r in mine if r["row_id"] in implicated)
            out[s] = {"n_s": n, "c_s": c, "d_s": Fraction(n - c + 1, n + 2)}
        return out

    def system(self, support):
        pos, neg = {}, {}
        for r in self.inp["reports_derive"]:
            a = atom_of(r["atom"])
            (pos if r["polarity"] == "POS" else neg).setdefault(a, []).append(support[r["source"]])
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


def agent_world(inp):
    ag = Agent(inp)
    est, est_c = ag.estimate(True), ag.estimate(False)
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
    return doc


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


def agent_table(docs, draws):
    order = sorted(range(len(docs)), key=lambda i: draws[i])
    docs = [docs[i] for i in order]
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
    sp = [d["spearman"] for d in docs if d["spearman"] is not None]
    srt = sorted(sp)
    med = None if not srt else (srt[len(srt) // 2] if len(srt) % 2 else (srt[len(srt) // 2 - 1] + srt[len(srt) // 2]) / 2)
    return {"t2": t2, "arms": arms, "nt2": nt2, "pooled": pooled,
            "spearman": {"median": med, "n_defined": len(sp), "n_positive": sum(v > 0 for v in sp),
                         "n_undefined": len(docs) - len(sp)}}


class F3EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_dir = common.make_run("a", 2)
        cls.tmp = Path(tempfile.mkdtemp(prefix="v05s2_f3_"))
        cls.agent = cls.tmp / "agent"
        cls.agent.mkdir()
        docs, draws = [], []
        for p in sorted((cls.run_dir / "F3_INPUTS").glob("*.json")):
            inp = json.loads(p.read_text(encoding="utf-8"))
            doc = agent_world(inp)
            (cls.agent / f"{inp['world_seed']}.json").write_text(json.dumps(doc), encoding="utf-8")
            docs.append(doc)
            draws.append(inp["draw_index"])
        (cls.agent / "verdict_table.json").write_text(json.dumps(agent_table(docs, draws)), encoding="utf-8")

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

    def test_the_run_is_the_sources_a_real_estimator_counts(self):
        # the F3 inputs carry D_derive reports only, and the agent's n_s adds up to their number
        inp = json.loads((self.run_dir / "F3_INPUTS" / "930000.json").read_text(encoding="utf-8"))
        doc = json.loads((self.agent / "930000.json").read_text(encoding="utf-8"))
        self.assertEqual(sum(v["n_s"] for v in doc["sources"].values()), len(inp["reports_derive"]))


if __name__ == "__main__":
    unittest.main()
