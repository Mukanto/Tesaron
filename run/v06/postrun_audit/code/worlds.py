"""Worlds from the seeds with the frozen code of the clone (determinism), and own checks of the truth closure, |H|, reports and PCM."""
import sys, os, json, math
S = "E:/Independent/tasks/tesaron_v06_postrun/out/scratch/"; C = S + "clone"; sys.path.insert(0, C); sys.path.insert(0, S + "code")
import numpy as np
import mycore as MC
from audit.v06.confirm.worldpath import _generate, _encode
from audit.v05.worlds import check_valid_v05
from audit.v06.units import class_units
from audit.hashing import encoding_hash
from tesaron.serialize import canonical_hash
from tesaron.worlds import WorldGenerationError
R = C + "/run/v06/run-5cfa967cd6d57d6c/"; seeds = json.load(open(S + "myseeds.json")); W = json.load(open(R + "WORLDS.json")); print(str(W)[:300])
wl = W["worlds"] if isinstance(W, dict) and "worlds" in W else W.get("attempts") if isinstance(W, dict) else W
eq = dict.fromkeys(("valid", "vocab", "rules", "reports", "units", "truth", "sources", "hash", "all_rows"), True); own = dict(truth=True, H=True, pcm=0.0, label_consistency=True); extra = {}; hs = []
def pcm(pts, protos, eta, tol=1e-6):
    c = np.array(protos, float)
    for it in range(1000):
        d2 = np.array([[sum((p[j] - k[j]) ** 2 for j in range(2)) for k in c] for p in pts]); u = 1 / (1 + d2 / eta); w = u * u
        n = np.array([[math.fsum(w[:, k] * pts[:, j]) / math.fsum(w[:, k]) for j in range(2)] for k in range(3)])
        done = max(np.hypot(*(n - c).T)) < tol; c = n
        if done: return c, True
    return c, False
for a in range(30):
    d = json.load(open(R + f"F3_INPUTS/attempt_{a:02d}.json", encoding="utf-8")); w = _generate(seeds[f"world|{a}"]); ctx, enc = _encode(w, seeds[f"encoding|{a}"])
    ok, reason, h = check_valid_v05(w, ctx, enc); hs.append(h)
    eq["valid"] &= ok and d["stage_status"] == "valid" and d["validity_reason"] is None
    t = lambda x: f"{x.pred}({','.join(x.args)})"
    eq["vocab"] &= d["vocabulary"] == [t(x) for x in sorted(w.vocabulary)]
    lit = lambda l: {"pred": l.pred, "args": list(l.args), "channel": l.channel.name}
    eq["rules"] &= d["rules"] == [{"id": r.id, "head": lit(r.head), "body": [lit(b) for b in r.body]} for r in w.rules]
    ids = set(enc.derive_ids); eq["all_rows"] &= ids == {r.row_id for r in w.report_rows} | {r.row_id for r in w.feature_rows}
    eq["reports"] &= d["reports"] == [{"row_id": r.row_id, "source": r.source, "atom": t(r.atom), "polarity": r.polarity.name} for r in sorted(w.report_rows, key=lambda r: r.row_id) if r.row_id in ids]
    cu = class_units(enc); eq["units"] &= d["class_units"] == [{"atom": t(x), "status": cu[x].status.name, "mu_pos": repr(float(cu[x].mu_pos.value)), "mu_neg": repr(float(cu[x].mu_neg.value))} for x in sorted(cu)]
    eq["truth"] &= d["truth"] == {t(x): x in w.true_atoms for x in w.vocabulary}; eq["sources"] &= d["sources"] == sorted(w.source_reliabilities)
    rec = wl[a]; eq["hash"] &= rec.get("world_hash", rec.get("world_sha256")) == canonical_hash(w) and rec.get("encoding_hash", rec.get("encoding_sha256")) == encoding_hash(enc)
    # own: truth = least model of the base facts and the base classes under the positive-head rules
    rules = MC.parse_rules(d["rules"]); voc = {MC.parse_atom(x) for x in d["vocabulary"]}
    base = {("POS", f"c{k}", (e,)) for e, k in zip(w.entities, w.base_classes)} | {("POS", x.pred, x.args) for x in w.base_facts}
    cl, _ = MC.closure_with_instances(base, [r for r in rules if r[1][0] == "POS"], voc); own["truth"] &= {(p, q) for _, p, q in cl} == {MC.parse_atom(k) for k, v in d["truth"].items() if v}
    # own |H|: atoms outside E (class atoms and reported atoms) entailed from the truth values of E
    T = {MC.parse_atom(k): v for k, v in d["truth"].items()}; E = {MC.parse_atom(u["atom"]) for u in d["class_units"]} | {MC.parse_atom(r["atom"]) for r in d["reports"]}
    fx, _ = MC.closure_with_instances({("POS" if T[x] else "NEG", *x) for x in E}, rules, voc); H = {(p, q) for _, p, q in fx} - E; own["H"] &= len(H) == h
    own["label_consistency"] &= all(T[(p, q)] is (c == "POS") for c, p, q in fx)
    # own PCM: centres from the true prototypes, eta = 2 sigma^2, m = 2; mu+ = typicality of the entity mean
    pts = np.array([r.x for r in w.feature_rows]); protos = [(3 * math.cos(2 * math.pi * k / 3), 3 * math.sin(2 * math.pi * k / 3)) for k in range(3)]; eta = 2 * 0.6 ** 2
    c, conv = pcm(pts, protos, eta); assert conv
    for u in d["class_units"]:
        k = int(u["atom"][1]); e = u["atom"][3:-1]; x = np.mean([r.x for r in w.feature_rows if r.entity == e], axis=0); mu = 1 / (1 + ((x - c[k]) ** 2).sum() / eta)
        own["pcm"] = max(own["pcm"], abs(mu - float(u["mu_pos"]))); assert u["mu_neg"] == "0.0"
    src = sorted(d["sources"]); extra[str(a)] = {"true_rel": {s: w.source_reliabilities[s].value for s in src}, "perms": [np.random.Generator(np.random.PCG64(seeds[f"perm|{20 * a + p}"])).permutation(8).tolist() for p in range(20)]}
json.dump(extra, open(S + "extra.json", "w")); print("equal to F3_INPUTS:", eq); print("own checks:", own, "|H| min", min(hs), "max", max(hs))
