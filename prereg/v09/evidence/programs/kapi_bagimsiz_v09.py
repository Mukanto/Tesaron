"""Independent values of single pairs of the v0.9 gate, written before the gate's code was seen. My generator (ikinci_uretec_v3), my checks and estimators (bagimsiz_v09, bagimsiz_secim, adaylar),
the scoring of the agent that recomputed v0.7 (core); the random draws of N7 and all vectors are written out here. Shares no code with v09\\ (gatetest, facts, sharing, finding, worlds).
values(pool, seed, namespace, root) -> {name: exact fraction}; root stands before the pool's prefix ("" in the gate).
kapi_bagimsiz_v09.py dene   two own pairs per pool in the namespace diagnostic; prints relations that must hold, no gate value"""
import hashlib, sys
from collections import Counter
from fractions import Fraction as F
import bagimsiz_secim as B
V, E, U, core = B.V, B.E, B.U, B.core
HALF = F(1, 2)


class Draws(U.S):
    """The same tape and the same uniform integers and shuffles as my generator, under the evaluation label of v0.7."""
    def __init__(s, seed, ns, name):
        s.b = hashlib.shake_256(b"TESARON-V07-EVAL\0" + seed.to_bytes(16, "big") + b"\0" + ns.encode() + b"\0" + name.encode()).digest(1 << 12); s.p = 0


def n7(seed, ns, root):
    """(coin, order): coin 0 keeps rho; coin 1 gives source i the value of source order[i]."""
    f = lambda purpose: Draws(seed, ns, f"{root}v09-eval-normal/N7/{purpose}")
    return f("coin").u(2), f("order").sh(range(8))


def reversed_values(rho):
    d = sorted(set(rho)); m = dict(zip(d, reversed(d))); return [m[x] for x in rho]


def learned(A, names):
    ft = core.fit_classes(A["features"]); u = core.memberships(A["features"], ft["centers"], ft["bw"]); adm = [x for x, w in u.items() if w >= core.ALPHA_A]
    C = B.with_entity(A["reports"], adm); three = [c[:3] for c in C]; R = B.learnF([c for c in C if c[0] == "rule"]); out = {"s14rf": R[0]}
    if "s14f" in names: out["s14f"] = B.learnF(C)[0]
    if "s16f" in names:
        w = {k: float(E.share_weight(m, h, E.agree(R[0][k[0]], R[0][k[1]]))) for k, (m, h) in E.pairs(three).items()}
        out["s16f"] = B.learnF(C, w)[0]
    return out


def judge(W, vectors):
    """G over every proposed pair, Delta only in an eligible one."""
    fb = core.fit_classes(W["features"]); a = core.accuracy(W["reports"], W["truth"])
    sc = core.Scorer(W["reports"], core.memberships(W["features"], fb["centers"], fb["bw"]), W["truth"], core.GROUND); ok = bool(sc.eligible)
    return ok, {n: (F(core.G(d, a)), F(core.M_and_delta(sc, d)[1]) if ok else None) for n, d in vectors.items()}


def values(pool, seed, ns, root=""):
    o = U.tables(seed, ns, root + {"n1": "v09-n1/", "normal": "v09-normal/", "one": "v09-one/"}[pool], [775] * 8 if pool == "n1" else None)
    A, W, rho = V.world(o["on"]["A"]), V.world(o["on"]["B"]), [F(x) for x in o["reference_on"]]
    if pool == "n1":
        assert set(rho) == {F(775, 1000)}, rho
        ok, v = judge(W, {"s16f": learned(A, ("s16f",))["s16f"], "rho": rho}); assert v["rho"] == ((0, 0) if ok else (0, None))
        return {"eligible": ok, "G": v["s16f"][0], "Delta": v["s16f"][1]}
    if pool == "normal":
        n = Counter(s for s, _ in A["reports"]); coin, order = n7(seed, ns, root)
        put = [rho[k] for k in order] if coin else rho
        ok, v = judge(W, {"n3": [F(n[s], n[s] + 1) for s in range(8)], "n7": put, "rho": rho})
        return {"eligible": ok, "coin": coin, "order": order, "N3_G": v["n3"][0], "N3_Delta": v["n3"][1], "C2": v["n7"][0] - HALF * v["rho"][0], "C4": v["n7"][1] - HALF * v["rho"][1] if ok else None}
    d = learned(A, ("s14f", "s16f")); d["s14f_off"] = learned(V.world(o["off"]["A"]), ("s14f",))["s14f"]
    ok, v = judge(W, {**d, "rho": rho, "rev": reversed_values(rho), "half": [HALF] * 8})
    # the degrees learned without copying act in the world without copying
    ok0, z = judge(V.world(o["off"]["B"]), {"s14f_off": d["s14f_off"]})
    r = {"eligible": ok, "eligible_off": ok0, "half": v["half"], "N6_exact": v["rev"][0] == -v["rho"][0]}
    for q, i in (("G", 0), ("Delta", 1)):
        x = {n: v[n][i] for n in v}; x["s14f_off"] = z["s14f_off"][i]
        r.update({f"rho_{q}": x["rho"], f"rev_{q}": x["rev"], f"{q}: s16f-s14rf": None if x["rho"] is None else x["s16f"] - x["s14rf"], f"{q}: s16f-s14f": None if x["rho"] is None else x["s16f"] - x["s14f"],
                  f"{q}: s14f_off-s14f": None if x["rho"] is None or x["s14f_off"] is None else x["s14f_off"] - x["s14f"]})
    return r


if __name__ == "__main__" and sys.argv[1] == "dene":
    coins = Counter(n7(i, "diagnostic", "v09-own/")[0] for i in range(400)); first = Counter(n7(i, "diagnostic", "v09-own/")[1][0] for i in range(400))
    print("coins of 400", dict(coins), "| first place of the order", sorted(first.items()))
    assert reversed_values([F(1), F(2), F(2), F(5)]) == [5, 2, 2, 1]
    for pool in ("n1", "normal", "one"):
        for seed in (0, 1):
            v = values(pool, seed, "diagnostic", "v09-own/"); print(pool, seed, "eligible", v["eligible"], "| fields", len(v), "|", "N6 exact, halves zero: " + str((v["N6_exact"], v["half"] == (0, 0))) if pool == "one" else "", "coin" if pool == "normal" else "", v.get("coin", ""))
