"""Diagnosis study D of Tesaron v0.4 (prereg/v04/DIAGNOSIS_PLAN.md, the binding plan).

    py -m audit.v04.diagnosis run [--quick] [--out PATH] [--no-posthoc]

A descriptive design study with no verdict. At k = 0 it asks, for every world and every alpha of the grid, which wrong
initial facts the interface admits, which conclusions of the (unchanged) pass-1 closure are false, which kind of wrong fact
(relation or class) each false conclusion rests on, and, for every pair of alpha levels the plan names (the adjacent grid
levels and the T-1 pairs of feasible points), where the new false conclusions of the lower alpha come from.

The study reuses the frozen v0.3 code (world generator, encoder, interface, decoder, exact metrics, T-1 judge helpers); it
changes nothing. Everything is held in memory and written at the end; a failed check stops the run and writes nothing.

Layout: the first half is a pure core over facts, rules, a vocabulary and a truth function (unit-tested on tiny hand-made
worlds in tests/test_v04_diagnosis.py); the second half applies it to real worlds and writes the JSON.

Output of `--quick` (console): flags only (definedness, the checks that ran and passed). No share, count of false
conclusions, reading or T-1 outcome is ever printed; the readings are in the JSON file.

Interpretation notes (where the plan leaves room), also stored in the JSON under "interpretation":
  - "disappears" means: the atom is not a false conclusion (verdict T or F and different from W, outside I) in the
    counterfactual closure. A verdict of B or U, or a correct T or F, counts as having disappeared.
  - The four attribution classes partition the false conclusions: gone_rel and gone_cls = joint, gone_rel only = relation
    only, gone_cls only = class only, neither = redundant (gone_x: the atom is not false when wrong x facts are removed).
  - A T-1 pair (p, q) has alpha_q < alpha_p (uncertainty is weakly monotone in alpha at k = 0; checked), so the step of
    the pair runs from alpha_hi = alpha_p to alpha_lo = alpha_q. Non-adjacent pairs use the same step code.
  - Shares are pooled sums of counts (every new false conclusion once per pair); D-R4's median is the mean of the two
    middle values for an even count.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from fractions import Fraction
from pathlib import Path

import numpy as np

from audit.checks import ALPHAS
from audit.exact import feasible, frac_str
from audit.run_v02 import world_record_json
from audit.system import FIXED
from audit.v03 import checks as V
from audit.v03.checks import decided_outside_count
from audit.v03.run_v03 import build_calibration
from audit.v03.seeds import DEV_CORE, seeder
from audit.v03.tau import taus_from_json, taus_to_json
from audit.v03.worldset import generate_valid_v03
from tesaron.belnap import encoded_values, interface_facts
from tesaron.decoder.datalog import seminaive_eval
from tesaron.enums import Belnap, Channel

ROOT = Path(__file__).resolve().parent.parent.parent
PLAN_REL = "prereg/v04/DIAGNOSIS_PLAN.md"
CODE_REL = "audit/v04/diagnosis.py"
DEFAULT_OUT_REL = "prereg/v04/DIAGNOSIS_STUDY.json"
SALT_REL, TAU_REL, TEST_WORLDS_REL, RESULTS_DIR_REL = (
    "run/v03/SALT.json", "run/v03/TAU.json", "run/v03/TEST_WORLDS.json", "run/v03/outputs_results")
SIZES_FULL = {"n_cal": 40, "n_dev_test": 50, "n_v03_test": 50}
SIZES_QUICK = {"n_cal": 5, "n_dev_test": 3, "n_v03_test": 2}
POSTHOC_LABEL = "post hoc: made after v0.3's results were known"

KIND_REL, KIND_CLS = "relation", "class"
ATTR_CLASSES = ("relation_only", "class_only", "joint", "redundant")
NEW_WRONG, ENABLED = "new_wrong_evidence", "enabled"

LABELS = {
    "D-R1": {"ge": "mainly the wrong evidence that the lower alpha admits",
             "lt": "mainly enablement of wrong evidence already admitted"},
    "D-R2": {"ge": "driven by that kind", "lt": "not read as driven by that kind"},
    "D-R3": {"ge": "mostly silent: the evidence at hand shows no conflict", "lt": "mostly contested"},
    "D-R5": {"ok": "no soundness exception", "anomaly": "anomaly: soundness exceptions found, readings are unreliable"},
}
INTERPRETATION = [
    "disappears = not a false conclusion (T or F and different from W, outside I) in the counterfactual closure",
    "attribution classes partition false conclusions: both gone = joint, relation gone only = relation_only, class gone "
    "only = class_only, neither gone = redundant",
    "a T-1 pair (p, q) has alpha_q < alpha_p (checked); its step runs from alpha_hi = alpha_p to alpha_lo = alpha_q",
    "shares are pooled sums of counts; D-R4 median of an even count is the mean of the two middle values",
    "D-R2 labels: >= 1/2 'driven by that kind' (relation, class), else 'not read as driven by that kind'",
]


class StudyCheckError(AssertionError):
    """A check of the study failed. The message never carries a metric value."""


def check(cond, msg: str) -> None:
    if not cond:
        raise StudyCheckError(msg)


# ====================================================================================================== pure core
def kind_of(atom) -> str:
    """Relation or class kind of an atom (class predicates start with "c", as in v0.3's structure arm)."""
    return KIND_CLS if atom.pred.startswith("c") else KIND_REL


def fact_str(fact) -> str:
    return f"{fact[0].name} {fact[1]}"


def is_wrong_fact(fact, truth) -> bool:
    """(POS, a) with W(a) = F, or (NEG, a) with W(a) = T."""
    ch, atom = fact
    return bool(truth(atom)) if ch is Channel.NEG else not truth(atom)


def closure_of(facts, rules, vocab) -> frozenset:
    """The pass-1 closure of `facts` by the system's own semi-naive evaluator (what `decode` does at k = 0)."""
    return frozenset(seminaive_eval(set(facts), tuple(rules), vocab))


def verdict_in(closure, atom) -> Belnap:
    return Belnap.from_channels((Channel.POS, atom) in closure, (Channel.NEG, atom) in closure)


def decided_and_false(closure, inside, truth) -> tuple:
    """(n, false atoms): n = the atoms outside `inside` whose verdict in `closure` is T or F; the false ones are those
    whose verdict differs from W (SPEC section 8's new_false numerator and denominator)."""
    pos = {a for ch, a in closure if ch is Channel.POS}
    neg = {a for ch, a in closure if ch is Channel.NEG}
    n, false = 0, set()
    for atom in pos ^ neg:  # exactly one channel: verdict T or F
        if atom in inside:
            continue
        n += 1
        if (atom in pos) != bool(truth(atom)):
            false.add(atom)
    return n, frozenset(false)


def attribute(stays_without_rel: bool, stays_without_cls: bool) -> str:
    """The attribution class of one false conclusion from the two counterfactuals (does it stay false when the wrong
    relation facts / the wrong class facts are removed)."""
    gone_rel, gone_cls = not stays_without_rel, not stays_without_cls
    if gone_rel and gone_cls:
        return "joint"
    if gone_rel:
        return "relation_only"
    if gone_cls:
        return "class_only"
    return "redundant"


class Level:
    """One alpha level of one world at k = 0: the initial facts, I, the contested atoms and every closure computed from them
    (memoised by the set of removed facts)."""

    def __init__(self, alpha, facts, inside, contested, rules, vocab, truth, sources_of=None):
        self.alpha = alpha
        self.rules = tuple(rules)
        self.vocab = vocab
        self.truth = truth
        self.sources_of = sources_of  # (fact, alpha) -> [{"id", "rho"}] for a relation fact; None in pure tests
        self.facts = frozenset(f for f in facts if f[1] in vocab)
        self.inside = frozenset(inside)
        self.contested = frozenset(contested)
        self.wrong = frozenset(f for f in self.facts if is_wrong_fact(f, truth))
        self.wrong_rel = frozenset(f for f in self.wrong if kind_of(f[1]) == KIND_REL)
        self.wrong_cls = self.wrong - self.wrong_rel
        self._closures: dict = {}
        self._conclusions: dict = {}
        self.n, self.fc = self.conclusions()

    def closure(self, removed=frozenset()) -> frozenset:
        key = frozenset(removed) & self.facts
        hit = self._closures.get(key)
        if hit is None:
            hit = self._closures[key] = closure_of(self.facts - key, self.rules, self.vocab)
        return hit

    def conclusions(self, removed=frozenset()) -> tuple:
        key = frozenset(removed) & self.facts
        hit = self._conclusions.get(key)
        if hit is None:
            hit = self._conclusions[key] = decided_and_false(self.closure(key), self.inside, self.truth)
        return hit

    def false_set(self, removed=frozenset()) -> frozenset:
        return self.conclusions(removed)[1]

    def verdict(self, atom, removed=frozenset()) -> Belnap:
        return verdict_in(self.closure(removed), atom)

    def attribution(self) -> dict:
        """{false conclusion: attribution class} at this level."""
        fs_rel, fs_cls = self.false_set(self.wrong_rel), self.false_set(self.wrong_cls)
        return {a: attribute(a in fs_rel, a in fs_cls) for a in self.fc}

    def soundness_exceptions(self) -> frozenset:
        """False conclusions in the closure without every wrong fact (must be empty: true rules, correct facts)."""
        return self.false_set(self.wrong)


def new_false_fraction(n: int, fc: int) -> Fraction:
    return Fraction(fc, n) if n else Fraction(0)


def wrong_fact_rows(level: Level, facts) -> list:
    out = []
    for f in sorted(facts):
        kind = kind_of(f[1])
        sources = level.sources_of(f, level.alpha) if (kind == KIND_REL and level.sources_of) else []
        out.append({"fact": fact_str(f), "kind": kind, "contested": f[1] in level.contested, "sources": sources})
    return out


def level_record(level: Level) -> dict:
    """The JSON-ready record of a level (everything the static readings need)."""
    attr = level.attribution()
    counts = {c: sum(1 for v in attr.values() if v == c) for c in ATTR_CLASSES}
    soundness = level.soundness_exceptions()
    created = {
        "without_wrong_relation": len(level.false_set(level.wrong_rel) - level.fc),
        "without_wrong_class": len(level.false_set(level.wrong_cls) - level.fc),
        "without_all_wrong": len(soundness - level.fc),
    }
    rows = wrong_fact_rows(level, level.wrong)
    for row in rows:  # a wrong relation fact has a source: the planted wrong report is attributed to it
        check(row["kind"] != KIND_REL or level.sources_of is None or row["sources"], "wrong relation fact without a source")
    return {
        "alpha": level.alpha, "n_inside": len(level.inside), "n_facts": len(level.facts),
        "n_contested_atoms": len(level.contested),
        "n_wrong": len(level.wrong), "n_wrong_relation": len(level.wrong_rel), "n_wrong_class": len(level.wrong_cls),
        "wrong_facts": rows,
        "n": level.n, "n_fc": len(level.fc), "new_false": frac_str(new_false_fraction(level.n, len(level.fc))),
        "fc": [{"atom": str(a), "attribution": attr[a]} for a in sorted(attr)],
        "attribution_counts": counts,
        "soundness": {"ok": not soundness, "exceptions": [str(a) for a in sorted(soundness)]},
        "created": created,
    }


def band_sources(support: dict, alpha_lo, alpha_hi) -> list:
    """The sources with alpha_lo <= rho < alpha_hi ({source: rho})."""
    return [{"id": s, "rho": support[s]} for s in sorted(support) if alpha_lo <= support[s] < alpha_hi]


def analyze_step(hi: Level, lo: Level, band: list) -> dict:
    """The step from alpha_hi to alpha_lo of the plan (section 2). `band` = the newly admitted sources."""
    check(hi.alpha > lo.alpha, "a step runs from a higher to a lower alpha")
    check(hi.facts <= lo.facts and hi.inside <= lo.inside, "facts and I must grow when alpha falls")
    new_wrong_facts = lo.wrong - hi.facts  # N
    n_rel = frozenset(f for f in new_wrong_facts if kind_of(f[1]) == KIND_REL)
    n_cls = new_wrong_facts - n_rel
    delta = lo.fc - hi.fc
    lost = hi.fc - lo.fc
    for a in delta:
        check(a not in hi.inside and hi.verdict(a) is Belnap.U, "a new false conclusion was undecided one level higher")

    fs_without_n = lo.false_set(new_wrong_facts)
    new_wrong = sorted(a for a in delta if a not in fs_without_n)
    enabled = sorted(a for a in delta if a in fs_without_n)
    fs_n_rel, fs_n_cls = lo.false_set(n_rel), lo.false_set(n_cls)
    nw_attr = {a: attribute(a in fs_n_rel, a in fs_n_cls) for a in new_wrong}
    nw_counts = {c: sum(1 for v in nw_attr.values() if v == c) for c in ATTR_CLASSES}

    entered = sorted(a for a in lost if a in lo.inside)
    became_b = sorted(a for a in lost if a not in lo.inside and lo.verdict(a) is Belnap.B)
    check(len(entered) + len(became_b) == len(lost), "a lost false conclusion neither entered I nor became B")
    identity = len(lo.fc) == len(hi.fc) - len(lost) + len(delta)
    check(identity, "accounting identity")

    rows = wrong_fact_rows(lo, new_wrong_facts)
    admitted = {s["id"] for s in band}
    for row in rows:
        if row["kind"] == KIND_REL and lo.sources_of is not None:
            check(row["sources"] and all(s["id"] in admitted for s in row["sources"]),
                  "a newly admitted wrong relation fact must rest on newly admitted sources only")
    n_uncontested = sum(1 for f in new_wrong_facts if f[1] not in lo.contested)
    lowest = min((s["rho"] for s in band), default=None)
    created = {
        "N": len(fs_without_n - lo.fc), "N_rel": len(fs_n_rel - lo.fc), "N_cls": len(fs_n_cls - lo.fc),
    }
    return {
        "alpha_hi": hi.alpha, "alpha_lo": lo.alpha,
        "fc_hi": len(hi.fc), "n_hi": hi.n, "fc_lo": len(lo.fc), "n_lo": lo.n,
        "n_dfc": len(delta), "n_new_wrong": len(new_wrong), "n_enabled": len(enabled),
        "dfc": [{"atom": str(a), "class": NEW_WRONG, "attribution": nw_attr[a]} for a in new_wrong]
               + [{"atom": str(a), "class": ENABLED, "attribution": None} for a in enabled],
        "new_wrong_attribution_counts": nw_counts,
        "gone_without_N_rel": sum(1 for a in new_wrong if a not in fs_n_rel),
        "gone_without_N_cls": sum(1 for a in new_wrong if a not in fs_n_cls),
        "N": rows, "n_N": len(new_wrong_facts), "n_N_rel": len(n_rel), "n_N_cls": len(n_cls),
        "n_N_uncontested": n_uncontested,
        "lost_entered_I": [str(a) for a in entered], "lost_became_B": [str(a) for a in became_b],
        "n_lost": len(lost), "identity_ok": identity,
        "fan_out": frac_str(Fraction(len(new_wrong), len(new_wrong_facts))) if new_wrong_facts else None,
        "silence": frac_str(Fraction(n_uncontested, len(new_wrong_facts))) if new_wrong_facts else None,
        "newly_admitted_sources": band, "lowest_new_rho": lowest, "N_has_class_fact": bool(n_cls),
        "created": created,
    }


# ----------------------------------------------------------------------------------------------------- readings
def share(num: int, den: int):
    """{"num", "den", "exact" (lowest terms), "float" (4 decimals)} or None when the denominator is 0."""
    if den == 0:
        return None
    fr = Fraction(num, den)
    return {"num": num, "den": den, "exact": frac_str(fr), "float": round(float(fr), 4)}


def frac_json(fr: Fraction) -> dict:
    return {"exact": frac_str(fr), "float": round(float(fr), 4)}


def _label(sh, key: str):
    """The reading label of D-R1..D-R3 by the 1/2 threshold of the plan (None if the share is undefined)."""
    if sh is None:
        return None
    return LABELS[key]["ge"] if 2 * sh["num"] >= sh["den"] else LABELS[key]["lt"]


def median_fraction(values: list):
    if not values:
        return None
    v = sorted(values)
    mid = len(v) // 2
    return v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2


def readings_r1_r3(steps: list) -> dict:
    """D-R1..D-R3 pooled over a list of step records."""
    tot = lambda k: sum(s[k] for s in steps)
    r1 = share(tot("n_new_wrong"), tot("n_dfc"))
    rel = share(tot("gone_without_N_rel"), tot("n_new_wrong"))
    cls = share(tot("gone_without_N_cls"), tot("n_new_wrong"))
    r3 = share(tot("n_N_uncontested"), tot("n_N"))
    return {
        "n_steps": len(steps),
        "D-R1": {"share_new_wrong_evidence": r1, "label": _label(r1, "D-R1")},
        "D-R2": {"relation": {"share_gone_without_N_relation": rel, "label": _label(rel, "D-R2")},
                 "class": {"share_gone_without_N_class": cls, "label": _label(cls, "D-R2")}},
        "D-R3": {"share_uncontested": r3, "label": _label(r3, "D-R3")},
        "sums": {k: tot(k) for k in ("n_dfc", "n_new_wrong", "n_enabled", "n_N", "n_N_uncontested",
                                     "gone_without_N_rel", "gone_without_N_cls", "n_lost")},
    }


def readings_pairs(entries: list) -> dict:
    """D-R1..D-R4, D-R6 and D-R7 over violating T-1 pairs; entries = [(world_seed, pair dict, step record)]."""
    steps = [s for _, _, s in entries]
    out = readings_r1_r3(steps)
    fans = [Fraction(s["n_new_wrong"], s["n_N"]) for s in steps if s["n_N"] > 0]
    out["D-R4"] = {
        "n_pairs_with_N": len(fans),
        "median": None if not fans else frac_json(median_fraction(fans)),
        "min": None if not fans else frac_json(min(fans)), "max": None if not fans else frac_json(max(fans)),
        "label": "reported only",
    }
    out["D-R6"] = {"label": "reported only", "pairs": [
        {"world_seed": ws, "alpha_p": p["p_alpha"], "alpha_q": p["q_alpha"],
         "fc_p": s["fc_hi"], "n_p": s["n_hi"], "fc_q": s["fc_lo"], "n_q": s["n_lo"]} for ws, p, s in entries]}
    out["D-R7"] = {"label": "reported only", "pairs": [
        {"world_seed": ws, "alpha_p": p["p_alpha"], "alpha_q": p["q_alpha"],
         "newly_admitted_sources": s["newly_admitted_sources"], "lowest_new_rho": s["lowest_new_rho"],
         "N_has_class_fact": s["N_has_class_fact"]} for ws, p, s in entries]}
    return out


def readings_soundness(worlds: list) -> dict:
    """D-R5 over every world and level: exceptions and the 'created' counts."""
    levels = [lv for w in worlds for lv in w["levels"]]
    exc = [lv for lv in levels if not lv["soundness"]["ok"]]
    created = {k: sum(lv["created"][k] for lv in levels) for k in ("without_wrong_relation", "without_wrong_class",
                                                                   "without_all_wrong")}
    return {"n_levels": len(levels), "n_exception_levels": len(exc),
            "n_exception_atoms": sum(len(lv["soundness"]["exceptions"]) for lv in exc),
            "created": created, "label": LABELS["D-R5"]["ok" if not exc else "anomaly"],
            "readings_unreliable": bool(exc)}


def static_attribution(worlds: list) -> dict:
    """Per alpha (and in total): the attribution classes of all false conclusions, summed over worlds. No reading."""
    out = {}
    for alpha in [str(a) for a in ALPHAS] + ["all"]:
        lvs = [lv for w in worlds for lv in w["levels"] if alpha == "all" or str(lv["alpha"]) == alpha]
        out[alpha] = {**{c: sum(lv["attribution_counts"][c] for lv in lvs) for c in ATTR_CLASSES},
                      "false_conclusions": sum(lv["n_fc"] for lv in lvs), "decided_outside": sum(lv["n"] for lv in lvs),
                      "wrong_relation_facts": sum(lv["n_wrong_relation"] for lv in lvs),
                      "wrong_class_facts": sum(lv["n_wrong_class"] for lv in lvs)}
    return out


def block_readings(worlds: list) -> dict:
    """Readings D-R1..D-R7 of the plan (section 4) for a list of world records, plus the counts and the secondary D-R1..D-R3
    over every adjacent step."""
    entries = [(w["world_seed"], p, w["steps"][p["step"]]) for w in worlds for p in w["t1"]["pairs"] if p["violating"]]
    adjacent = [w["steps"][k] for w in worlds for k in w["adjacent"]]
    return {
        "counts": {
            "n_worlds": len(worlds),
            "n_t1_defined_worlds": sum(1 for w in worlds if w["t1"]["defined"]),
            "n_t1_pairs": sum(len(w["t1"]["pairs"]) for w in worlds),
            "n_violating_pairs": len(entries),
            "n_worlds_with_violating_pair": sum(1 for w in worlds if any(p["violating"] for p in w["t1"]["pairs"])),
        },
        "violating_t1_pairs": readings_pairs(entries),
        "all_adjacent_steps": readings_r1_r3(adjacent),
        "D-R5": readings_soundness(worlds),
        "static_attribution": static_attribution(worlds),
    }


# =========================================================================================== real worlds
def make_sources_of(world, ctx, units):
    """(fact, alpha) -> the sources of a relation fact at alpha: the sources with a report of that polarity on the atom
    among the unit's provenance rows (the D_derive rows) whose support degree is >= alpha."""
    rows = {r.row_id: r for r in world.report_rows}

    def sources_of(fact, alpha):
        ch, atom = fact
        found = {}
        for rid in units[atom].provenance:
            rr = rows[rid]
            rho = ctx.support[rr.source].value
            if rr.polarity is ch and rho >= alpha:
                found[rr.source] = rho
        return [{"id": s, "rho": found[s]} for s in sorted(found)]

    return sources_of


def step_key(alpha_hi, alpha_lo) -> str:
    return f"{alpha_hi}>{alpha_lo}"


def analyze_world(rec, taus) -> tuple:
    """(world record, check counters) of one WorldRecord under taus (the T-1 pairs use the main tau)."""
    world, ctx, enc = rec.world, rec.context, rec.encoding
    units, vocab = enc.units, ctx.vocabulary
    seed = rec.world_seed
    support = {s: ctx.support[s].value for s in sorted(ctx.support)}
    check(support == {s: p.value for s, p in sorted(world.source_reliabilities.items())},
          f"world {seed}: support degree differs from the source reliability")
    sources_of = make_sources_of(world, ctx, units)
    results = FIXED.evaluate_grid(world, ctx, enc, [(a, 0) for a in ALPHAS])
    counters = {"levels": 0, "closure_equals_decoder": 0, "new_false_agreement": 0, "n_agreement": 0, "identity": 0,
                "soundness_levels": 0, "t1_recomputed": 0}

    levels = []
    for a in ALPHAS:
        enc_vals = encoded_values(units, a)
        inside = {x for x, v in enc_vals.items() if v is not Belnap.U}
        contested = {x for x, v in enc_vals.items() if v is Belnap.B}
        level = Level(a, interface_facts(units, a), inside, contested, ctx.rules, vocab, world.truth, sources_of)
        out, _, ex = results[(a, 0)]
        check(frozenset(out.facts) == level.closure(), f"world {seed} alpha {a}: closure differs from the decoder's facts")
        counters["closure_equals_decoder"] += 1
        check(level.n == decided_outside_count(units, vocab, out, a), f"world {seed} alpha {a}: n differs from n_q")
        counters["n_agreement"] += 1
        check(new_false_fraction(level.n, len(level.fc)) == ex["new_false"], f"world {seed} alpha {a}: new_false differs")
        counters["new_false_agreement"] += 1
        counters["levels"] += 1
        counters["soundness_levels"] += 1
        levels.append(level)

    steps: dict = {}

    def get_step(i_hi: int, i_lo: int) -> str:
        key = step_key(ALPHAS[i_hi], ALPHAS[i_lo])
        if key not in steps:
            steps[key] = analyze_step(levels[i_hi], levels[i_lo], band_sources(support, ALPHAS[i_lo], ALPHAS[i_hi]))
            counters["identity"] += 1
        return key

    adjacent = [get_step(i, i + 1) for i in range(len(ALPHAS) - 1)]

    n_q = {(a, 0): levels[i].n for i, a in enumerate(ALPHAS)}
    exacts = V.k_exacts(results, 0, n_q)
    feas = [feasible(ex, taus) for ex in exacts]
    u = [ex["uncertainty"] for ex in exacts]
    nf = [ex["new_false"] for ex in exacts]
    idx = [i for i, f in enumerate(feas) if f]
    pairs = []
    for p in idx:
        for q in idx:
            if u[q] < u[p]:
                check(q > p, f"world {seed}: uncertainty fell with a higher alpha")
                diff, tol = nf[q] - nf[p], V.t1_tolerance(exacts[q]["n_q"])
                pairs.append({
                    "p_alpha": ALPHAS[p], "q_alpha": ALPHAS[q], "new_false_p": frac_str(nf[p]),
                    "new_false_q": frac_str(nf[q]), "n_q": exacts[q]["n_q"], "tolerance": frac_str(tol),
                    "difference": frac_str(diff), "violating": bool(diff > tol), "step": get_step(p, q)})
    outcome = "UNDEFINED" if not pairs else ("FAILS" if any(p["violating"] for p in pairs) else "HOLDS")
    check(outcome == V.t1_outcome(exacts, taus), f"world {seed}: recomputed T-1 differs from the v0.3 judge")
    counters["t1_recomputed"] += 1

    record = {
        "world_seed": seed, "draw": rec.draw, "enc_seed": rec.enc_seed, "h_size": rec.h_size,
        "reliabilities": support,
        "levels": [level_record(lv) for lv in levels],
        "steps": steps, "adjacent": adjacent,
        "t1": {"defined": bool(pairs), "outcome": outcome, "n_feasible_points": len(idx),
               "feasible_alphas": [ALPHAS[i] for i in idx], "pairs": pairs},
    }
    return record, counters


def check_defined(worlds: list) -> bool:
    """Every quantity of every record is defined: no missing key, and None only where the definition gives it (the fan-out and
    the silence without a newly admitted wrong fact, the lowest reliability without a newly admitted source)."""
    level_keys = ("alpha", "n_inside", "n_facts", "n_wrong", "n", "n_fc", "new_false", "attribution_counts", "soundness",
                  "created")
    step_keys = ("fc_hi", "n_hi", "fc_lo", "n_lo", "n_dfc", "n_new_wrong", "n_enabled", "n_N", "n_N_uncontested",
                 "gone_without_N_rel", "gone_without_N_cls", "n_lost", "identity_ok", "created")
    nullable = {"fan_out": "n_N", "silence": "n_N", "lowest_new_rho": None}
    for w in worlds:
        check(len(w["levels"]) == len(ALPHAS) and len(w["adjacent"]) == len(ALPHAS) - 1, "missing levels or steps")
        for lv in w["levels"]:
            check(all(lv.get(k) is not None for k in level_keys), "an undefined level quantity")
        for step in w["steps"].values():
            check(all(step.get(k) is not None for k in step_keys), "an undefined step quantity")
            for key, dep in nullable.items():
                check(key in step, "a missing step field")
                if step[key] is None:
                    check((step["n_N"] == 0) if dep else (not step["newly_admitted_sources"]), f"undefined {key}")
        for pr in w["t1"]["pairs"]:
            check(pr["step"] in w["steps"], "a pair without its step")
    return True


# =============================================================================================== the run
def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def analyze_records(records: list, taus, label: str, log=None) -> tuple:
    worlds, totals = [], {}
    for rec in records:
        record, counters = analyze_world(rec, taus)
        worlds.append(record)
        for k, v in counters.items():
            totals[k] = totals.get(k, 0) + v
        if log:
            log(f"{label}: world {len(worlds)} of {len(records)} done")
    return worlds, totals


def regenerate_v03_test_worlds(n: int, root: Path) -> tuple:
    """The first n of the v0.3 run's 50 test worlds, regenerated by the frozen code from the committed salt exactly as
    run_v03's test step does (the same roles, validity and replacement). Asserts every seed and hash equals
    run/v03/TEST_WORLDS.json. Returns (records, taus of the run, the salt document's core hash, stored document)."""
    salt_doc = json.loads((root / SALT_REL).read_text(encoding="utf-8"))
    core, salt = salt_doc["core_sha256"], salt_doc["salt"]
    records, rejected = generate_valid_v03(n, seeder(core, salt), "world-test", "enc-test", "aux")
    stored = json.loads((root / TEST_WORLDS_REL).read_text(encoding="utf-8"))
    check(len(records) <= len(stored["worlds"]), "more regenerated worlds than stored")
    for rec, st in zip(records, stored["worlds"]):
        check(world_record_json(rec) == st, f"regenerated world {rec.world_seed} differs from {TEST_WORLDS_REL}")
    taus = taus_from_json(json.loads((root / TAU_REL).read_text(encoding="utf-8"))["main"])
    stored_rejected = [r for r in stored["rejected_draws"] if r["draw"] <= records[-1].draw]
    return records, taus, core, {"rejected_draws_equal": rejected == stored_rejected}


def run_study(quick: bool, posthoc: bool, root: Path = ROOT, log=None) -> tuple:
    """(document, check totals). Everything in memory."""
    sizes = SIZES_QUICK if quick else SIZES_FULL
    t0 = time.perf_counter()
    cal = build_calibration(DEV_CORE, None, sizes["n_cal"], 0)
    taus_dev = cal.taus.main
    dev_records, dev_rejected = generate_valid_v03(sizes["n_dev_test"], seeder(DEV_CORE), "world-test", "enc-test", "aux")
    dev_worlds, dev_totals = analyze_records(dev_records, taus_dev, "dev", log)
    doc = {
        "plan": {"path": PLAN_REL, "sha256": sha256_file(root / PLAN_REL)},
        "code": {"path": CODE_REL, "sha256": sha256_file(Path(__file__).resolve())},
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "platform": platform.platform()},
        "mode": "quick" if quick else "full", "sizes": dict(sizes), "interpretation": INTERPRETATION,
        "reading_labels": LABELS,
        "dev": {
            "label": "development worlds (main)", "core": DEV_CORE,
            "tau": taus_to_json(taus_dev), "tau_rule": "Q-40 at (alpha0 = 0.7, k = 0) on the first valid calibration worlds "
            "from 930100 (build_calibration(DEV_CORE, None, n_cal, 0))",
            "calibration_world_seeds": [r.world_seed for r in cal.records],
            "test_world_seeds": [r.world_seed for r in dev_records], "n_rejected_test_draws": len(dev_rejected),
            "worlds": dev_worlds, "readings": block_readings(dev_worlds),
        },
    }
    totals = {"dev": dev_totals}
    defined = check_defined(dev_worlds)
    if posthoc:
        recs, taus_v03, core, flags = regenerate_v03_test_worlds(sizes["n_v03_test"], root)
        v_worlds, v_totals = analyze_records(recs, taus_v03, "v03-test", log)
        for w in v_worlds:  # the recomputed T-1 outcome equals the run's, world by world
            stored = json.loads((root / RESULTS_DIR_REL / f"{w['world_seed']}.json").read_text(encoding="utf-8"))
            check(w["t1"]["outcome"] == stored["fixed_outcomes"]["T-1"], f"world {w['world_seed']}: T-1 differs from the run")
        defined = check_defined(v_worlds) and defined
        doc["v03_test"] = {
            "label": POSTHOC_LABEL, "core_sha256": core, "tau": taus_to_json(taus_v03), "tau_source": TAU_REL,
            "world_seeds": [r.world_seed for r in recs], "regenerated_worlds_equal_stored": True,
            "t1_outcomes_equal_stored": True, **flags, "worlds": v_worlds, "readings": block_readings(v_worlds),
        }
        totals["v03_test"] = v_totals
    else:
        doc["v03_test"] = {"label": POSTHOC_LABEL, "skipped": True}
    doc["checks"] = {"totals": totals, "defined": defined}
    doc["runtime_seconds"] = round(time.perf_counter() - t0, 1)
    return doc, totals


def to_jsonable(obj):
    if isinstance(obj, Fraction):
        return frac_str(obj)
    if isinstance(obj, dict):
        return {str(k): to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set, frozenset)):
        return [to_jsonable(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    return obj


def write_json_new(path: Path, doc: dict) -> None:
    """Sorted keys, indent 1, LF, UTF-8; refuses to overwrite."""
    text = json.dumps(to_jsonable(doc), sort_keys=True, indent=1, allow_nan=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "x", encoding="utf-8", newline="\n") as fh:
        fh.write(text + "\n")


def inside(path: Path, folder: Path) -> bool:
    try:
        path.resolve().relative_to(folder.resolve())
        return True
    except ValueError:
        return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -m audit.v04.diagnosis", description="Diagnosis study D of Tesaron v0.4")
    sub = ap.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run the study")
    run.add_argument("--quick", action="store_true", help="tiny sizes; console output is flags only; needs --out outside "
                                                          "prereg/ and run/")
    run.add_argument("--out", type=Path, help=f"output file (default {DEFAULT_OUT_REL}); never overwritten")
    run.add_argument("--no-posthoc", action="store_true", help="skip the check on the v0.3 test worlds")
    args = ap.parse_args(argv)

    if args.quick:
        if args.out is None:
            print("refusing: --quick needs --out outside prereg/ and run/", file=sys.stderr)
            return 2
        if inside(args.out, ROOT / "prereg") or inside(args.out, ROOT / "run"):
            print("refusing: --quick must not write into prereg/ or run/", file=sys.stderr)
            return 2
    out = (args.out if args.out is not None else ROOT / DEFAULT_OUT_REL)
    if out.exists():
        print(f"refusing: {out} already exists; the study never overwrites its output", file=sys.stderr)
        return 2

    def log(msg):
        if not args.quick:
            print(msg, file=sys.stderr, flush=True)

    t0 = time.perf_counter()
    try:
        doc, totals = run_study(args.quick, not args.no_posthoc, ROOT, log)
    except StudyCheckError as exc:
        print(f"STOP: a check failed ({exc}); nothing was written", file=sys.stderr)
        return 3
    write_json_new(out, doc)
    if args.quick:
        t = {k: sum(b[k] for b in totals.values()) for k in next(iter(totals.values()))}
        print(f"defined: {'yes' if doc['checks']['defined'] else 'no'}")
        print(f"identity checks: {t['identity']} passed")
        print(f"soundness check ran on {t['soundness_levels']} levels")
        print("closure equals decoder: yes" if t["closure_equals_decoder"] == t["levels"] else "closure equals decoder: no")
        print("new_false agreement: yes" if t["new_false_agreement"] == t["levels"] == t["n_agreement"]
              else "new_false agreement: no")
        if not args.no_posthoc:
            print("post hoc: regenerated worlds equal TEST_WORLDS.json: yes")
            print(f"post hoc: recomputed T-1 outcomes equal the run's: yes ({totals['v03_test']['t1_recomputed']} worlds)")
        print(f"wrote {out}")
        print(f"runtime {round(time.perf_counter() - t0, 1)} s")
    else:
        print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
