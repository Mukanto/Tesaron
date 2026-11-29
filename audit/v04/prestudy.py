"""Pre-study P of a conflict-aware decoder, Tesaron v0.4 (prereg/v04/PRESTUDY_PLAN.md, the binding plan).

    py -m audit.v04.prestudy run [--quick] [--out PATH]

A descriptive design study with no verdict. The conflict-aware decoder is the inconsistency cut of possibilistic logic
applied to the unchanged system: every initial fact has the degree of its unit on its channel, inc is the largest degree
t at which the pass-1 closure of the t-cut has an atom with both channels, and the output at alpha is the crisp closure
of the alpha-cut (inc is None or alpha > inc) or the closure of the facts with degree > inc (alpha <= inc). The decoder is
a measurement function here; nothing in tesaron/ changes.

No outcome exists in this study. The metric code of v0.3 computes new_true and new_false together with the other metrics;
`v03_reference` keeps only the four tau metrics, the decoder's facts and one feasibility flag and drops the rest at once.
The study computes the four metrics of both decoders itself (SPEC section 8) and asserts that the crisp ones equal v0.3's.
Everything is held in memory and written once at the end; a failed check stops the run and writes nothing.

Layout: the first half is a pure core over facts, degrees, rules, a vocabulary and a truth function (unit-tested on tiny
hand-made inputs in tests/test_v04_prestudy.py); the second half applies it to real worlds and writes the JSON.

Output of `--quick` (console): flags only (definedness, the checks that ran and passed). No reading, metric value or count
of conflicts is printed; the readings are in the JSON file.

Interpretation notes (where the plan leaves room), also stored in the JSON under "interpretation": see INTERPRETATION.
"""

from __future__ import annotations

import argparse
import platform
import statistics
import sys
import time
from fractions import Fraction
from pathlib import Path

import numpy as np

from audit.checks import ALPHA0, ALPHAS
from audit.design.v03_tau_rule_study import FOUR, feasible4
from audit.exact import feasible
from audit.system import FIXED
from audit.v03.tau import q40, taus_to_json
from audit.v03.worldset import generate_valid_v03
from audit.v04.diagnosis import (
    KIND_REL, StudyCheckError, check, closure_of, fact_str, frac_json, inside, is_wrong_fact, kind_of, make_sources_of,
    share, sha256_file, write_json_new,
)
from tesaron.belnap import encoded_values, interface_facts, unit_value
from tesaron.criterion.metrics import compute_H
from tesaron.enums import Belnap, Channel

ROOT = Path(__file__).resolve().parent.parent.parent
PLAN_REL = "prereg/v04/PRESTUDY_PLAN.md"
CODE_REL = "audit/v04/prestudy.py"
DEFAULT_OUT_REL = "prereg/v04/PRESTUDY.json"
SIZES_FULL = {"n_cal": 40, "n_test": 50}
SIZES_QUICK = {"n_cal": 5, "n_test": 3}

FLOOR = 0.50  # facts below this degree never enter the inconsistency scan (the lowest grid level)
TEST_START, CAL_START, ENC_OFFSET = 980000, 980500, 10000
DEV_RANGE = (930000, 979999)  # v0.3's development ranges, inclusive
SEED_LIMIT = 1_000_000
MIN_H = 10
# keys that must never appear in the document (the study reads no outcome)
FORBIDDEN_KEY_PARTS = ("new_false", "new_true", "outcome", "violating")

LABELS = {
    "P-R1": {"ge": "wrong evidence is mostly exposed after derivation", "lt": "mostly silent even after derivation"},
    "P-R2": {"ge": "the cut usually falls at or above alpha0: the decoder usually stops before the default configuration",
             "lt": "no label stated by the plan for a share below 1/2"},
    "P-R3_defined": {"adequate": "adequate definedness", "low": "low definedness",
                     "insufficient": "T-1 would end in insufficient worlds"},
    "P-R3_median": {"single": "compares a single step", "more": "no label stated by the plan for a median above 2"},
    "P-R4": {"ge": "the cut removes mostly wrong evidence", "lt": "the cut removes mostly correct evidence (drowning)"},
}
INTERPRETATION = [
    "degree of a fact = the value of its unit's mu_pos (POS) or mu_neg (NEG); a fact is admitted at alpha iff degree >= "
    "alpha, compared as IEEE doubles exactly as the interface does; facts of NOT_COMPUTED units and atoms outside the "
    "vocabulary are not facts (as in the interface and the decoder)",
    "inc: the distinct degrees of the facts with degree >= 0.50 are scanned from the top and the first t whose t-cut "
    "closure has an atom with both channels is inc; the 0.50-cut is tested first and inc is None if it has no such atom "
    "(the closure is monotone in the cut, so nothing above 0.50 can have one either)",
    "output at alpha: crisp closure of the alpha-cut if inc is None or alpha > inc, else the closure of the facts with "
    "degree > inc (independent of alpha)",
    "a conflict atom 'disappears' for fact f if it is not a conflict atom (both channels) of the closure of "
    "F0(alpha_lo) minus {f}; an atom absent altogether counts as disappeared; a fact is exposed iff at least one conflict "
    "atom of the closure of F0(alpha_lo) disappears; a world without conflict atoms exposes nothing",
    "exposure steps are the adjacent grid levels (alpha_hi to alpha_lo) of the crisp decoder; sources and contested are "
    "read at alpha_lo (sources by study D's make_sources_of; contested = the encoded value of the atom at alpha_lo is B)",
    "cut at 0.50: removed facts are the facts of F0(0.50) with degree <= inc (none if inc is None); precision and recall "
    "are pooled sums over the worlds",
    "calibration worlds are v0.3's calibration worlds (crisp metrics at (alpha0, k = 0) defined); the decoders' four "
    "metrics are equally defined because E, H, K and I do not depend on the decoder; tau of each decoder is Q-40 on its "
    "own four metrics at (0.7, 0)",
    "feasibility as v0.3: a None metric (fidelity with empty I) makes a point infeasible; the number of distinct feasible "
    "uncertainty values counts distinct exact fractions over the feasible k = 0 points; a world is T-1-defined if it has "
    "at least two",
    "P-R2 median of an even count is the mean of the two middle values; quartiles are statistics.quantiles(n=4, "
    "method='inclusive') as floats (None below two values); the share of worlds with inc >= 0.70 counts None as not >= "
    "0.70; P-R3's median is over all worlds of the test set, zeros included, as an exact fraction",
    "the plan states no label for a P-R2 share below 1/2 and for a P-R3 median above 2; the strings used say so",
]


# ====================================================================================================== pure core
def cut_facts(degrees: dict, t: float, strict: bool = False) -> frozenset:
    """The facts with degree >= t (or > t if strict)."""
    return frozenset(f for f, d in degrees.items() if (d > t if strict else d >= t))


def fact_degrees(units, vocab, floor: float = FLOOR) -> dict:
    """{fact: degree} of the initial facts with degree >= floor: the interface facts at `floor` (so a NOT_COMPUTED unit
    gives none), restricted to the vocabulary, with the value of the unit's degree on that channel."""
    out = {}
    for ch, atom in interface_facts(units, floor):
        if atom not in vocab:
            continue
        unit = units[atom]
        out[(ch, atom)] = (unit.mu_pos if ch is Channel.POS else unit.mu_neg).value
    return out


def conflict_atoms(closure) -> frozenset:
    """The atoms with both channels in a closure."""
    pos = {a for ch, a in closure if ch is Channel.POS}
    neg = {a for ch, a in closure if ch is Channel.NEG}
    return frozenset(pos & neg)


def inconsistency_level(degrees: dict, closure_fn):
    """inc: the largest t, over the distinct fact degrees, at which closure_fn(t-cut) has a conflict atom; None if the cut
    at the lowest degree (the floor cut) has none. Monotone: a smaller t gives a larger closure."""
    if not degrees:
        return None
    levels = sorted(set(degrees.values()), reverse=True)
    if not conflict_atoms(closure_fn(cut_facts(degrees, levels[-1]))):
        return None
    for t in levels:
        if conflict_atoms(closure_fn(cut_facts(degrees, t))):
            return t
    raise AssertionError("unreachable: the lowest cut has a conflict")


def output_facts(degrees: dict, inc, alpha) -> frozenset:
    """The initial facts the conflict-aware decoder closes at alpha: the alpha-cut if inc is None or alpha > inc, else the
    facts with degree > inc."""
    if inc is None or alpha > inc:
        return cut_facts(degrees, alpha)
    return cut_facts(degrees, inc, strict=True)


def world_value(truth, atom) -> Belnap:
    return Belnap.T if truth(atom) else Belnap.F


def closure_value(closure, atom) -> Belnap:
    return Belnap.from_channels((Channel.POS, atom) in closure, (Channel.NEG, atom) in closure)


def four_metrics(closure, units, alpha, K, truth) -> dict:
    """Fidelity, deviation, consistency and uncertainty (SPEC section 8; exact Fractions, None where undefined) of the
    output whose pass-1 closure is `closure` (k = 0: full = verdict = the closure's Belnap values). K is E union H."""
    E = sorted(units)
    enc = {a: unit_value(units[a], alpha) for a in E}
    I = [a for a in E if enc[a] is not Belnap.U]
    full = {a: closure_value(closure, a) for a in set(E) | set(K)}
    n_fid = sum(1 for a in I if full[a] is world_value(truth, a))
    decided = [a for a in I if enc[a] in (Belnap.T, Belnap.F)]
    n_dev = sum(1 for a in decided if full[a] is not enc[a])
    n_both = sum(1 for a in K if full[a] is Belnap.B)
    n_unc = sum(1 for a in K if full[a] is Belnap.U)
    return {
        "fidelity": Fraction(n_fid, len(I)) if I else None,
        "deviation": Fraction(n_dev, len(decided)) if decided else Fraction(0),
        "consistency": Fraction(len(K) - n_both, len(K)) if K else None,
        "uncertainty": Fraction(n_unc, len(K)) if K else None,
    }


def distinct_feasible_uncertainty(points: list, taus) -> int:
    """The number of distinct uncertainty values among the feasible points (four-metric dicts)."""
    return len({m["uncertainty"] for m in points if feasible4(m, taus)})


def exposure_step(f0_lo: frozenset, f0_hi: frozenset, truth, closure_fn) -> dict:
    """The exposure of the newly admitted wrong facts of one adjacent step. N = the wrong facts in F0(alpha_lo) minus
    F0(alpha_hi); a fact of N is exposed iff some conflict atom of the closure of F0(alpha_lo) is no longer a conflict atom
    in the closure of F0(alpha_lo) minus that fact. Returns {"n_conflict_atoms", "rows": [(fact, exposed)]} (facts sorted)."""
    new_wrong = sorted(f for f in f0_lo - f0_hi if is_wrong_fact(f, truth))
    conflicts = conflict_atoms(closure_fn(f0_lo))
    rows = []
    for f in new_wrong:
        remaining = conflict_atoms(closure_fn(f0_lo - {f})) if conflicts else frozenset()
        rows.append((f, bool(conflicts - remaining)))
    return {"n_conflict_atoms": len(conflicts), "rows": rows}


def cut_counts(degrees: dict, inc, truth) -> dict:
    """The facts the cut removes at alpha = 0.50 (degree <= inc, none if inc is None) and the wrong facts admitted."""
    wrong = {f for f in degrees if is_wrong_fact(f, truth)}
    removed = set() if inc is None else {f for f, d in degrees.items() if d <= inc}
    return {"n_admitted": len(degrees), "n_admitted_wrong": len(wrong), "n_removed": len(removed),
            "n_removed_wrong": len(removed & wrong), "n_removed_correct": len(removed - wrong)}


# ----------------------------------------------------------------------------------------------------- readings
def median_value(values: list):
    """The median (the mean of the two middle values for an even count); None for an empty list."""
    if not values:
        return None
    v = sorted(values)
    mid = len(v) // 2
    return v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2


def _half_label(sh, key: str):
    if sh is None:
        return None
    return LABELS[key]["ge"] if 2 * sh["num"] >= sh["den"] else LABELS[key]["lt"]


def reading_r1(worlds: list) -> dict:
    """P-R1: the share of newly admitted wrong facts (all adjacent steps, pooled) that are exposed."""
    steps = [s for w in worlds for s in w["exposure"]]
    sh = share(sum(s["n_exposed"] for s in steps), sum(s["n_N"] for s in steps))
    return {"share_exposed": sh, "label": _half_label(sh, "P-R1"), "n_steps": len(steps)}


def reading_r2(worlds: list) -> dict:
    """P-R2: the inc list (sorted, None excluded), its median and quartiles, the worlds with no conflict, the share with
    inc >= alpha0 (over all worlds)."""
    vals = sorted(w["inc"] for w in worlds if w["inc"] is not None)
    sh = share(sum(1 for v in vals if v >= ALPHA0), len(worlds))
    return {
        "inc_values": vals, "median": median_value(vals),
        "quartiles": statistics.quantiles(vals, n=4, method="inclusive") if len(vals) >= 2 else None,
        "n_worlds_inc_none": sum(1 for w in worlds if w["inc"] is None), "n_worlds": len(worlds),
        "share_inc_ge_alpha0": sh, "label": _half_label(sh, "P-R2"),
    }


def defined_label(n_defined: int) -> str:
    """P-R3's label for the number of T-1-defined worlds (>= 30, 16 to 29, < 16)."""
    key = "adequate" if n_defined >= 30 else ("low" if n_defined >= 16 else "insufficient")
    return LABELS["P-R3_defined"][key]


def reading_definedness(worlds: list, decoder: str) -> dict:
    """The definedness numbers of one decoder ("conflict_aware" or "crisp") with its own tau: T-1-defined worlds (at least
    two distinct feasible uncertainty values) and the median over all worlds of the number of distinct values."""
    counts = [w["distinct_feasible_uncertainty"][decoder] for w in worlds]
    n_defined = sum(1 for c in counts if c >= 2)
    med = median_value([Fraction(c) for c in counts])
    return {"n_t1_defined": n_defined, "n_worlds": len(worlds),
            "median_distinct_feasible_uncertainty": None if med is None else frac_json(med),
            "label_defined": defined_label(n_defined),
            "label_median": None if med is None else LABELS["P-R3_median"]["single" if med <= 2 else "more"]}


def reading_r4(worlds: list) -> dict:
    """P-R4: precision and recall of the cut at alpha = 0.50, pooled over the worlds."""
    tot = lambda k: sum(w["cut_050"][k] for w in worlds)
    prec = share(tot("n_removed_wrong"), tot("n_removed"))
    rec = share(tot("n_removed_wrong"), tot("n_admitted_wrong"))
    return {"precision": prec, "recall": rec, "label_precision": _half_label(prec, "P-R4"),
            "sums": {k: tot(k) for k in ("n_admitted", "n_admitted_wrong", "n_removed", "n_removed_wrong",
                                         "n_removed_correct")}}


def readings(worlds: list) -> dict:
    ca, crisp = reading_definedness(worlds, "conflict_aware"), reading_definedness(worlds, "crisp")
    return {"P-R1": reading_r1(worlds), "P-R2": reading_r2(worlds),
            "P-R3": dict(ca, decoder="conflict_aware"),
            "P-R4": reading_r4(worlds),
            "P-R5": dict(crisp, decoder="crisp", label="reported only")}


def readings_defined(rd: dict) -> bool:
    """Every reading has its numbers (no None where the plan asks for a number)."""
    return all([
        rd["P-R1"]["share_exposed"] is not None, rd["P-R2"]["median"] is not None, rd["P-R2"]["quartiles"] is not None,
        rd["P-R2"]["share_inc_ge_alpha0"] is not None,
        rd["P-R3"]["median_distinct_feasible_uncertainty"] is not None,
        rd["P-R4"]["precision"] is not None, rd["P-R4"]["recall"] is not None,
        rd["P-R5"]["median_distinct_feasible_uncertainty"] is not None,
    ])


def forbidden_keys(doc, path: str = "") -> list:
    """Paths of every dict key (at any depth) that contains a forbidden part: the document must hold no outcome."""
    bad = []
    if isinstance(doc, dict):
        for k, v in doc.items():
            here = f"{path}/{k}"
            if any(part in str(k).lower() for part in FORBIDDEN_KEY_PARTS):
                bad.append(here)
            bad += forbidden_keys(v, here)
    elif isinstance(doc, (list, tuple)):
        for i, v in enumerate(doc):
            bad += forbidden_keys(v, f"{path}[{i}]")
    return bad


# =========================================================================================== real worlds
def prestudy_seed(role: str, i: int) -> int:
    """The seed of draw i for the four roles of the pre-study (plan section 2); no auxiliary role."""
    if role == "world-test":
        s = TEST_START + i
    elif role == "world-cal":
        s = CAL_START + i
    elif role in ("enc-test", "enc-cal"):
        s = prestudy_seed("world-" + role[4:], i) + ENC_OFFSET
    else:
        raise ValueError(f"the pre-study has no seed role {role!r}")
    check(s < SEED_LIMIT and not DEV_RANGE[0] <= s <= DEV_RANGE[1], f"seed {s} is outside the allowed range")
    return s


def v03_reference(world, ctx, enc, alpha, taus=None):
    """(the four tau metrics, v0.3's feasibility under taus or None, the decoder's facts) of v0.3's own evaluation at
    (alpha, k = 0). The exact metric dict of v0.3 also holds new_true and new_false; they are not read: new_true is only
    checked to be defined (|H| >= 10), and nothing else leaves this function."""
    out, _, ex = FIXED.evaluate_exact(world, ctx, enc, alpha, 0)
    check(ex["new_true"] is not None, "new_true undefined on a valid world")
    four = {k: ex[k] for k in FOUR}
    feas = None if taus is None else bool(feasible(ex, taus))
    return four, feas, frozenset(out.facts)


class WorldEval:
    """One world: its initial facts with degrees, the memoised closures, inc and the four metrics of both decoders."""

    def __init__(self, rec):
        self.rec = rec
        world, ctx, enc = rec.world, rec.context, rec.encoding
        self.world, self.ctx, self.enc = world, ctx, enc
        self.units, self.vocab, self.rules, self.truth = enc.units, ctx.vocabulary, tuple(ctx.rules), world.truth
        check(rec.h_size >= MIN_H, f"world {rec.world_seed}: |H| < {MIN_H}")
        E = sorted(self.units)
        H = compute_H(E, self.truth, world.rules, self.vocab)  # as the metrics: H uses the world's rules
        check(len(H) >= MIN_H, f"world {rec.world_seed}: |H| < {MIN_H}")
        self.K = sorted(set(E) | set(H))
        self.degrees = fact_degrees(self.units, self.vocab)
        self._closures: dict = {}
        self.inc = inconsistency_level(self.degrees, self.closure)

    def closure(self, facts, memo: bool = True) -> frozenset:
        facts = frozenset(facts)
        hit = self._closures.get(facts)
        if hit is None:
            hit = closure_of(facts, self.rules, self.vocab)
            if memo:
                self._closures[facts] = hit
        return hit

    def f0(self, alpha) -> frozenset:
        return cut_facts(self.degrees, alpha)

    def level(self, alpha, counters: dict, taus_crisp=None) -> dict:
        """Both decoders at alpha (k = 0), with every per-level check. Returns the closures, the four metrics, and v0.3's
        feasibility of the crisp point (None without taus_crisp)."""
        seed = self.rec.world_seed
        f0 = self.f0(alpha)
        check(f0 == frozenset(f for f in interface_facts(self.units, alpha) if f[1] in self.vocab),
              f"world {seed} alpha {alpha}: the alpha-cut differs from the interface facts")
        counters["f0_equals_interface"] += 1
        crisp_cl = self.closure(f0)
        ref_four, ref_feas, ref_facts = v03_reference(self.world, self.ctx, self.enc, alpha, taus_crisp)
        check(crisp_cl == ref_facts, f"world {seed} alpha {alpha}: the crisp closure differs from the decoder's facts")
        counters["closure_equals_decoder"] += 1
        crisp = four_metrics(crisp_cl, self.units, alpha, self.K, self.truth)
        check(crisp == ref_four, f"world {seed} alpha {alpha}: the crisp metrics differ from v0.3's")
        counters["metrics_equal_v03"] += 1
        ca_cl = self.closure(output_facts(self.degrees, self.inc, alpha))
        ca = four_metrics(ca_cl, self.units, alpha, self.K, self.truth)
        cut = self.inc is not None and alpha <= self.inc
        if not cut:
            check(ca_cl == crisp_cl and ca == crisp, f"world {seed} alpha {alpha}: the decoders differ above inc")
            counters["equal_above_inc"] += 1
        else:
            check(not conflict_atoms(ca_cl), f"world {seed} alpha {alpha}: the cut closure has a conflict")
            counters["cut_conflict_free"] += 1
        counters["levels"] += 1
        return {"crisp_closure": crisp_cl, "ca_closure": ca_cl, "crisp": crisp, "ca": ca, "cut": cut, "feasible_v03": ref_feas}


def new_counters() -> dict:
    return {k: 0 for k in ("levels", "f0_equals_interface", "closure_equals_decoder", "metrics_equal_v03",
                           "equal_above_inc", "cut_conflict_free", "feasible_equal_v03", "h_ok")}


def metrics_json(m: dict) -> dict:
    return {k: m[k] for k in FOUR}  # Fractions become "p/q" strings in write_json_new


def analyze_calibration_world(rec, counters: dict) -> dict:
    """The record of one calibration world: inc and both decoders' four metrics at (alpha0, k = 0)."""
    ev = WorldEval(rec)
    counters["h_ok"] += 1
    at0 = None
    for alpha in ALPHAS:
        lv = ev.level(alpha, counters)
        if alpha == ALPHA0:
            at0 = lv
    check(at0 is not None, "alpha0 is not on the grid")
    for name in ("crisp", "ca"):
        check(all(at0[name][k] is not None for k in FOUR), f"world {rec.world_seed}: an undefined calibration metric")
    return {"world_seed": rec.world_seed, "enc_seed": rec.enc_seed, "draw": rec.draw, "h_size": rec.h_size, "inc": ev.inc,
            "alpha0": {"crisp": metrics_json(at0["crisp"]), "conflict_aware": metrics_json(at0["ca"])}}


def analyze_test_world(rec, taus_ca, taus_crisp, counters: dict) -> dict:
    """The record of one test world: inc, both decoders at every alpha, definedness, exposure and the cut at 0.50."""
    ev = WorldEval(rec)
    counters["h_ok"] += 1
    world, ctx, units = ev.world, ev.ctx, ev.units
    levels, lv_by_alpha = [], {}
    for alpha in ALPHAS:
        lv = ev.level(alpha, counters, taus_crisp)
        lv_by_alpha[alpha] = lv
        feas_crisp, feas_ca = feasible4(lv["crisp"], taus_crisp), feasible4(lv["ca"], taus_ca)
        check(feas_crisp == lv["feasible_v03"], f"world {rec.world_seed} alpha {alpha}: crisp feasibility differs from v0.3's")
        counters["feasible_equal_v03"] += 1
        n_inside = sum(1 for a in units if unit_value(units[a], alpha) is not Belnap.U)
        levels.append({
            "alpha": alpha, "n_inside": n_inside, "cut_applies": lv["cut"],
            "crisp": {"metrics": metrics_json(lv["crisp"]), "feasible": feas_crisp},
            "conflict_aware": {"metrics": metrics_json(lv["ca"]), "feasible": feas_ca},
            "output_differs": lv["ca_closure"] != lv["crisp_closure"], "metrics_differ": lv["ca"] != lv["crisp"],
        })
    distinct = {"crisp": distinct_feasible_uncertainty([lv_by_alpha[a]["crisp"] for a in ALPHAS], taus_crisp),
                "conflict_aware": distinct_feasible_uncertainty([lv_by_alpha[a]["ca"] for a in ALPHAS], taus_ca)}

    sources_of = make_sources_of(world, ctx, units)
    steps = []
    for hi, lo in zip(ALPHAS, ALPHAS[1:]):
        f_hi, f_lo = ev.f0(hi), ev.f0(lo)
        ex = exposure_step(f_lo, f_hi, ev.truth, lambda facts: ev.closure(facts, memo=False))
        enc_lo = encoded_values(units, lo)
        rows = []
        for f, exposed in ex["rows"]:
            kind = kind_of(f[1])
            rows.append({"fact": fact_str(f), "kind": kind, "contested": enc_lo[f[1]] is Belnap.B, "exposed": exposed,
                         "sources": sources_of(f, lo) if kind == KIND_REL else []})
        steps.append({"alpha_hi": hi, "alpha_lo": lo, "n_conflict_atoms": ex["n_conflict_atoms"], "n_N": len(rows),
                      "n_exposed": sum(1 for r in rows if r["exposed"]), "N": rows})
    return {
        "world_seed": rec.world_seed, "enc_seed": rec.enc_seed, "draw": rec.draw, "h_size": rec.h_size,
        "n_facts_050": len(ev.degrees), "inc": ev.inc, "levels": levels, "distinct_feasible_uncertainty": distinct,
        "feasible_alphas": {"crisp": [lv["alpha"] for lv in levels if lv["crisp"]["feasible"]],
                            "conflict_aware": [lv["alpha"] for lv in levels if lv["conflict_aware"]["feasible"]]},
        "exposure": steps, "cut_050": cut_counts(ev.degrees, ev.inc, ev.truth),
    }


def check_defined(cal_worlds: list, worlds: list) -> bool:
    """Every quantity of every record is defined: no missing key; None only for a fidelity with empty I."""
    for c in cal_worlds:
        for dec in ("crisp", "conflict_aware"):
            check(all(c["alpha0"][dec][k] is not None for k in FOUR), "an undefined calibration metric")
    for w in worlds:
        check(len(w["levels"]) == len(ALPHAS) and len(w["exposure"]) == len(ALPHAS) - 1, "missing levels or steps")
        for lv in w["levels"]:
            for dec in ("crisp", "conflict_aware"):
                m = lv[dec]["metrics"]
                check(set(m) == set(FOUR) and all(m[k] is not None for k in FOUR if k != "fidelity"), "an undefined metric")
                check(m["fidelity"] is not None or lv["n_inside"] == 0, "a fidelity undefined with a non-empty I")
        check(all(k in w["cut_050"] for k in ("n_admitted", "n_admitted_wrong", "n_removed", "n_removed_wrong",
                                              "n_removed_correct")), "missing cut counts")
        check(set(w["distinct_feasible_uncertainty"]) == {"crisp", "conflict_aware"}, "missing definedness counts")
    return True


# =============================================================================================== the run
def run_study(quick: bool, root: Path = ROOT, log=None) -> tuple:
    """(document, check totals). Everything in memory."""
    sizes = SIZES_QUICK if quick else SIZES_FULL
    t0 = time.perf_counter()
    cal_recs, cal_rejected = generate_valid_v03(sizes["n_cal"], prestudy_seed, "world-cal", "enc-cal", calibration=True)
    cal_counters, cal_worlds = new_counters(), []
    for rec in cal_recs:
        cal_worlds.append(analyze_calibration_world(rec, cal_counters))
        if log:
            log(f"calibration: world {len(cal_worlds)} of {len(cal_recs)} done")
    t_cal = time.perf_counter() - t0
    taus_crisp = q40([{k: _frac(c["alpha0"]["crisp"][k]) for k in FOUR} for c in cal_worlds])
    taus_ca = q40([{k: _frac(c["alpha0"]["conflict_aware"][k]) for k in FOUR} for c in cal_worlds])

    t1 = time.perf_counter()
    test_recs, test_rejected = generate_valid_v03(sizes["n_test"], prestudy_seed, "world-test", "enc-test")
    test_counters, worlds = new_counters(), []
    for rec in test_recs:
        worlds.append(analyze_test_world(rec, taus_ca, taus_crisp, test_counters))
        if log:
            log(f"test: world {len(worlds)} of {len(test_recs)} done")
    t_test = time.perf_counter() - t1

    defined = check_defined(cal_worlds, worlds)
    rd = readings(worlds)
    doc = {
        "plan": {"path": PLAN_REL, "sha256": sha256_file(root / PLAN_REL)},
        "code": {"path": CODE_REL, "sha256": sha256_file(Path(__file__).resolve())},
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "platform": platform.platform()},
        "mode": "quick" if quick else "full", "sizes": dict(sizes), "interpretation": INTERPRETATION,
        "reading_labels": LABELS,
        "seeds": {
            "rule": "world-test 980000 + i, enc-test world seed + 10000, world-cal 980500 + i, enc-cal world seed + 10000; "
                    "no auxiliary role; every seed < 1000000 and outside 930000..979999",
            "test": {"world_seeds": [r.world_seed for r in test_recs], "enc_seeds": [r.enc_seed for r in test_recs],
                     "rejected_draws": test_rejected},
            "calibration": {"world_seeds": [r.world_seed for r in cal_recs], "enc_seeds": [r.enc_seed for r in cal_recs],
                            "rejected_draws": cal_rejected},
        },
        "tau": {"rule": "Q-40 at (alpha0 = 0.7, k = 0) on each decoder's own four metrics over the calibration worlds",
                "conflict_aware": taus_to_json(taus_ca), "crisp": taus_to_json(taus_crisp)},
        "calibration_worlds": cal_worlds,
        "worlds": worlds,
        "readings": rd,
        "checks": {"totals": {"calibration": cal_counters, "test": test_counters}, "defined": defined,
                   "readings_defined": readings_defined(rd)},
        "runtime_seconds": {"calibration": round(t_cal, 1), "test": round(t_test, 1),
                            "total": round(time.perf_counter() - t0, 1)},
    }
    bad = forbidden_keys(doc)
    check(not bad, f"the document has forbidden keys: {bad[:3]}")
    return doc, {"calibration": cal_counters, "test": test_counters}


def _frac(v) -> Fraction:
    return v if isinstance(v, Fraction) else Fraction(v)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -m audit.v04.prestudy", description="Pre-study P of Tesaron v0.4")
    sub = ap.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run the study")
    run.add_argument("--quick", action="store_true", help="tiny sizes; console output is flags only; needs --out outside "
                                                          "prereg/ and run/")
    run.add_argument("--out", type=Path, help=f"output file (default {DEFAULT_OUT_REL}); never overwritten")
    args = ap.parse_args(argv)

    if args.quick:
        if args.out is None:
            print("refusing: --quick needs --out outside prereg/ and run/", file=sys.stderr)
            return 2
        if inside(args.out, ROOT / "prereg") or inside(args.out, ROOT / "run"):
            print("refusing: --quick must not write into prereg/ or run/", file=sys.stderr)
            return 2
    out = args.out if args.out is not None else ROOT / DEFAULT_OUT_REL
    if out.exists():
        print(f"refusing: {out} already exists; the study never overwrites its output", file=sys.stderr)
        return 2

    def log(msg):
        if not args.quick:
            print(msg, file=sys.stderr, flush=True)

    t0 = time.perf_counter()
    try:
        doc, totals = run_study(args.quick, ROOT, log)
    except StudyCheckError as exc:
        print(f"STOP: a check failed ({exc}); nothing was written", file=sys.stderr)
        return 3
    write_json_new(out, doc)
    if args.quick:
        t = {k: sum(b[k] for b in totals.values()) for k in next(iter(totals.values()))}
        rt = doc["runtime_seconds"]
        print(f"defined: {'yes' if doc['checks']['defined'] else 'no'}")
        print(f"readings defined: {'yes' if doc['checks']['readings_defined'] else 'no'}")
        print(f"crisp closure equals decoder: {'yes' if t['closure_equals_decoder'] == t['levels'] else 'no'} ({t['levels']} levels)")
        print(f"crisp metrics equal v0.3's: {'yes' if t['metrics_equal_v03'] == t['levels'] else 'no'}")
        print(f"crisp feasibility equals v0.3's: {'yes' if totals['test']['feasible_equal_v03'] == totals['test']['levels'] else 'no'}")
        print("conflict-aware equals crisp above inc: " + ("ran, passed" if t["equal_above_inc"] else "nothing to check"))
        print("cut closure conflict-free: " + ("ran, passed" if t["cut_conflict_free"] else "nothing to check"))
        print("no forbidden key in the document: yes")
        print(f"wrote {out}")
        print(f"runtime {round(time.perf_counter() - t0, 1)} s (calibration part {rt['calibration']} s, test part {rt['test']} s)")
    else:
        print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
