"""Part 2: the twenty pairs with the published degrees -> PAIRS_PUBLISHED.json,
the comparisons -> scratch/part2_report.json, the two tests -> TESTS.json."""
import hashlib
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal, getcontext
from fractions import Fraction as Fr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TABLES = os.path.join(ROOT, "inputs", "part1_tables")
RECORDS = os.path.join(ROOT, "inputs", "part2_records")
OUT = os.path.join(ROOT, "output")
ALPHA = 0.04
PAIRS_SHA = "e0b06ecd6b4a17f9b6e89c22d4db3512804a8dfb2ee3aebabb013b40a531adb1"
S = core.SOURCES
ARMS = core.ARMS


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def dump(obj, *name):
    with open(os.path.join(OUT, *name), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, indent=1)
        fh.write("\n")


# ------------------------------------------------------ the twenty pairs
def published(args):
    index, rec = args
    A, B, links = core.read_pair(os.path.join(TABLES, "pair_%04d" % index))
    scorer = core.Scorer(B)
    if not scorer.eligible:
        return {"eligible": False}, None
    deg = {a: {s: Fr(rec["on"]["degrees"][a][s]) for s in S} for a in ("s14rf", "s16f")}
    deg["rho"] = core.reference(A, B, links)
    m = core.measures(scorer, core.accuracies(B), deg)
    return ({"eligible": True, "G": core.fd(m["G"]), "M": core.fd(m["M"]),
             "Delta": core.fd(m["Delta"]), "C2": core.fs(m["C2"]), "C4": core.fs(m["C4"])},
            {a: core.fd(v) for a, v in m["auc"].items()})


def order(d):
    f = [float(Fr(d[s])) for s in S]
    return [(f[i] > f[j]) - (f[i] < f[j]) for i in range(8) for j in range(i + 1, 8)]


def compare_twenty(mine, pub, recs, aucs):
    """every difference as a line of text"""
    lines = []
    count = {"compared": 0, "different": 0}

    def eq(pair, what, a, b):
        count["compared"] += 1
        if a != b:
            count["different"] += 1
            lines.append("pair %s: %s: own %s, record %s" % (pair, what, a, b))

    biggest = 0.0
    far, reorder = [], []
    for key, own in mine.items():
        rec = recs[int(key)]
        eq(key, "eligible", own["eligible"], rec["eligible"])
        eq(key, "eligible (published degrees)", pub[key]["eligible"], rec["eligible"])
        if not (own["eligible"] and rec["eligible"]):
            continue
        on = rec["on"]
        for s in S:
            eq(key, "rho " + s, Fr(own["rho"][s]), Fr(on["degrees"]["rho"][s]))
            eq(key, "accuracy " + s, Fr(own["accuracy"][s]), Fr(on["accuracies"][s]))
        for a in ("s14rf", "s16f"):
            for s in S:
                x, y = Fr(own[a][s]), Fr(on["degrees"][a][s])
                eq(key, "degree %s %s" % (a, s), x, y)
                biggest = max(biggest, abs(float(x - y)))
                if abs(x - y) > Fr(1, 10 ** 8):
                    far.append([key, a, s])
            if order(own[a]) != order(on["degrees"][a]):
                reorder.append([key, a])
            eq(key, "steps " + a, own["steps"][a], on["steps"][a])
            eq(key, "at_limit " + a, own["at_limit"][a], on["at_limit"][a])
        for label, src in (("own degrees", own), ("published degrees", pub[key])):
            for a in ARMS:
                eq(key, "G %s (%s)" % (a, label), Fr(src["G"][a]), Fr(on["G"][a]))
                eq(key, "M %s (%s)" % (a, label), Fr(src["M"][a]), Fr(on["M"][a]))
                eq(key, "Delta %s (%s)" % (a, label), Fr(src["Delta"][a]), Fr(on["delta"][a]["Delta"]))
            eq(key, "C2 (%s)" % label, Fr(src["C2"]), Fr(on["C2"]))
            eq(key, "C4 (%s)" % label, Fr(src["C4"]), Fr(on["C4"]))
        for a in ARMS:
            eq(key, "AUC OR %s (published degrees)" % a, Fr(aucs[key][a]["OR"]), Fr(on["delta"][a]["auc_or"]))
            eq(key, "AUC D %s (published degrees)" % a, Fr(aucs[key][a]["D"]), Fr(on["delta"][a]["auc_d"]))
    return {"counts": count, "lines": lines, "largest_degree_difference": biggest,
            "degrees_beyond_1e-8": far, "order_or_tie_changed": reorder}


# ------------------------------------------------------------ p values
def dec(fr):
    return Decimal(fr.numerator) / Decimal(fr.denominator)


def atan_dec(x):
    """arctangent of a positive Decimal: halve the angle, then the series"""
    k = 0
    while x > Decimal("0.01"):
        x = x / (1 + (1 + x * x).sqrt())
        k += 1
    term, total, n, x2 = x, x, 1, x * x
    eps = Decimal(10) ** -(getcontext().prec + 5)
    while abs(term) > eps:
        term = -term * x2
        n += 2
        total += term / n
    return total * 2 ** k


def t_tail(t2, positive, df):
    """P(T_df >= t) for t with square t2 (Decimal), by the finite sum for an
    integer number of degrees of freedom, with 400 digits."""
    nu = Decimal(df)
    c2 = nu / (nu + t2)                       # cos^2
    s_ = (t2 / (nu + t2)).sqrt()              # sin
    total = Decimal(0)
    if df % 2:
        term = Decimal(1)
        for k in range(1, (df - 1) // 2 + 1):          # exponents 0, 2, ..., df-3
            total += term
            term = term * c2 * (2 * k) / (2 * k + 1)
        angle = atan_dec((t2 / nu).sqrt()) if t2 else Decimal(0)
        pi = 4 * atan_dec(Decimal(1))
        inside = 2 / pi * (angle + s_ * c2.sqrt() * total)
    else:
        term = Decimal(1)
        for k in range(1, df // 2 + 1):                # exponents 0, 2, ..., df-2
            total += term
            term = term * c2 * (2 * k - 1) / (2 * k)
        inside = s_ * total
    return (1 - inside) / 2 if positive else (1 + inside) / 2


def t_tail_float(t, df):
    """second way: incomplete beta as a series of positive terms, binary64"""
    a = df / 2
    x = df / (df + t * t)
    if t == 0:
        return 0.5
    term, total, n = 1.0, 1.0, 0
    while term > 1e-18 * total:
        term *= (a + 0.5 + n) / (a + 1 + n) * x
        n += 1
        total += term
    logfront = (a * math.log(x) + 0.5 * math.log(1 - x) + math.lgamma(a + 0.5)
                - math.lgamma(a) - math.lgamma(0.5) - math.log(a))
    tail = 0.5 * math.exp(logfront) * total
    return tail if t > 0 else 1 - tail


def test(values, critical):
    n = len(values)
    mean = sum(values, Fr(0)) / n
    var = sum(((v - mean) ** 2 for v in values), Fr(0)) / (n - 1)
    cfloat = critical[n - 1]
    c = Fr(cfloat)
    passes = var > 0 and mean > 0 and n * mean ** 2 >= c * c * var
    out = {"alpha": ALPHA, "mean": core.fs(mean), "variance": core.fs(var),
           "t": None, "p": None, "critical": cfloat, "passes": bool(passes)}
    extra = {}
    if var > 0:
        t2 = dec(n * mean ** 2 / var)
        t = t2.sqrt() if mean >= 0 else -t2.sqrt()
        p = t_tail(t2, mean >= 0, n - 1)
        out["t"], out["p"] = float(t), float(p)
        extra = {"p_second_way": t_tail_float(float(t), n - 1),
                 "t_float_way": float(mean) / math.sqrt(float(var) / n)}
    return out, extra


def main():
    getcontext().prec = 400
    with open(os.path.join(OUT, "PAIRS.json"), "rb") as fh:
        if hashlib.sha256(fh.read()).hexdigest() != PAIRS_SHA:
            raise SystemExit("PAIRS.json was changed")
    names = sorted(os.listdir(RECORDS))
    recs, twice = {}, []
    for nme in names:
        r = load(os.path.join(RECORDS, nme))
        if r["index"] in recs:
            twice.append(r["index"])
        recs[r["index"]] = r
    report = {"files": len(names), "indices_0_to_999_once":
              len(names) == 1000 and not twice and sorted(recs) == list(range(1000)),
              "name_is_index": all("cift_%04d.json" % load(os.path.join(RECORDS, x))["index"] == x for x in names)}

    # 1 and 5: the twenty pairs
    mine = load(os.path.join(OUT, "PAIRS.json"))
    with ProcessPoolExecutor(4) as ex:
        done = list(ex.map(published, [(int(k), recs[int(k)]) for k in mine]))
    pub = {k: d[0] for k, d in zip(mine, done)}
    dump(pub, "PAIRS_PUBLISHED.json")
    report["twenty"] = compare_twenty(mine, pub, recs, {k: d[1] for k, d in zip(mine, done)})

    # 2 and 3: all records
    good = [recs[i] for i in sorted(recs) if recs[i]["eligible"] is True]
    bad_flag = [i for i in recs if recs[i]["eligible"] not in (True, False)]
    c2, c4, wrong = [], [], []
    for r in good:
        on = r["on"]
        acc = {s: Fr(on["accuracies"][s]) for s in S}
        g = {a: core.g_measure([float(Fr(on["degrees"][a][s])) for s in S], acc) for a in ARMS}
        v2 = g["s16f"] - g["rho"] / 2
        v4 = Fr(on["delta"]["s16f"]["Delta"]) - Fr(on["delta"]["rho"]["Delta"]) / 2
        if v2 != Fr(on["C2"]):
            wrong.append([r["index"], "C2"])
        if v4 != Fr(on["C4"]):
            wrong.append([r["index"], "C4"])
        for a in ARMS:
            if g[a] != Fr(on["G"][a]):
                wrong.append([r["index"], "G " + a])
            if Fr(on["delta"][a]["M"]) != Fr(on["M"][a]):
                wrong.append([r["index"], "M " + a])
            if Fr(on["delta"][a]["M"]) - Fr(on["delta"][a]["mean_m"]) != Fr(on["delta"][a]["Delta"]):
                wrong.append([r["index"], "M - mean " + a])
        c2.append(v2)
        c4.append(v4)
    report.update(eligible=len(good), ineligible=sorted(i for i in recs if recs[i]["eligible"] is False),
                  flag_neither=bad_flag, record_differences=wrong)

    # 4: the tests
    critical = {e["df"]: float.fromhex(e["hex"]) for e in load(os.path.join(ROOT, "inputs", "critical_values.json"))
                if e["alpha"] == ALPHA}
    report["critical_file"] = {
        "decimal_equals_hex": all(float(e["value"]) == float.fromhex(e["hex"])
                                  for e in load(os.path.join(ROOT, "inputs", "critical_values.json"))),
        "largest_error_of_the_tail": max(abs(float(t_tail(Decimal(c) ** 2, True, d) - Decimal("0.04")))
                                         for d, c in critical.items())}
    n = len(good)
    t2, e2 = test(c2, critical)
    t4, e4 = test(c4, critical)
    dropped = 1000 - n
    if dropped > 10:
        raise SystemExit("more than ten dropped pairs: no verdict")
    dump({"n": n, "dropped": dropped, "C2": t2, "C4": t4, "claim": t2["passes"] and t4["passes"]}, "TESTS.json")
    report["tests_extra"] = {"C2": e2, "C4": e4}
    dump(report, "scratch", "part2_report.json")
    with open(os.path.join(OUT, "PAIRS.json"), "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == PAIRS_SHA


if __name__ == "__main__":
    main()
