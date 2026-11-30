"""Truth-free diagnosis of why the training-fold blame counts c_s are low (PLAN D4; milestone 1c).

Two hypotheses. H-A: the atom-cluster split cuts conflicts that arise through rules between different atoms. H-B: a larger
omega makes facts more often multiply supplied, so fewer facts are singly supplied (only singly supplied facts can be
implicated by S-12). Per world and per omega this module reports counts and shares only (no atom, row id, claim, truth label,
reliability or AUC): the structure of the evidence, of the closure and of the rule instances.

A. Estimator decomposition (frozen S-12, cone method), for five estimator inputs: the whole D_derive ("full", no split), the
   two random halves of the D_derive REPORT ROWS ("half1", "half2"; one PCG64(750000 + i) draw per report row in row-id order,
   < 0.5 is half 1; not atom-clustered) and the two atom-cluster training folds ("foldA", "foldB", as in the density study).
   For each: C = median_s c_s, |C(F)|, the conflict atoms classified by the channels of F (the initial evidence: report facts
   and class facts with mu+ >= 0.7): "direct" (both channels in F), "one_derived" (exactly one channel in F, the other only
   via rules), "both_derived"; for every derived conflict channel, a count per rule id of the ground instances (over the
   closure of F) whose head is that fact; the implicated reports, "own_atom" (the report's atom is a conflict atom) or
   "remote" (otherwise: the report fact feeds a conflict through rules).
B. Rule instances cut by the split, on the closure of the WHOLE D_derive. For each ground instance of R1..R5 (R6 has no
   relation atom) only its relation atoms are looked at, with their folds: "retained" (all in one fold), "head_cut" (all
   relation premises in one fold, the relation head in the other: it can fire but cannot meet reports on its head atom),
   "premises_cut" (relation premises in different folds; only R4 has two: it fires in no training fold). R_cut =
   (head_cut + premises_cut) / total, R_retain = 1 - R_cut. R1 has a class head and one relation premise, so it is
   "retained" by construction (reported anyway). This is a structural potential by fold labels: a premise that is itself
   derived counts by its atom's fold, whether or not it is supported inside one training fold.
C. Single-supply share. facts = the distinct (polarity, atom) among the given reports; supply = the number of distinct
   sources reporting that fact (class facts excluded). P_single = the share of facts with supply 1, pooled and for POS and
   NEG; per source, the share of its reports whose fact is singly supplied (min / median / max over the sources). For the
   same five inputs.

`diagnose_world(i, inputs)` takes a `WorldInputs` (never a World). `aggregate_diagnosis` pools worlds: per quantity n, min,
median, max and, for integer counts, the pooled sum.
"""

from __future__ import annotations

import statistics
from collections import Counter

import numpy as np

from audit.v04.diagnosis import KIND_CLS, closure_of, kind_of
from audit.v04.prestudy import conflict_atoms
from audit.v06.estimate import c_median, learn_support, s12_facts
from audit.v06.folds import fold_reports, split_relation_atoms
from audit.v06.seeds import dev_seeds, half_seed
from tesaron.decoder.datalog import ground_instances, instantiate
from tesaron.enums import Channel

__all__ = ["CUT_RULES", "RULE_IDS", "SETS", "aggregate_diagnosis", "analyze_estimator", "classify_cut", "cut_counts",
           "diagnose_world", "ground_rule_instances", "half_split", "single_supply"]

RULE_IDS = ("R1", "R2", "R3", "R4", "R5", "R6")
CUT_RULES = ("R1", "R2", "R3", "R4", "R5")  # R6 is class-only
SETS = ("full", "half1", "half2", "foldA", "foldB")
CUT_KINDS = ("retained", "head_cut", "premises_cut")


def _share(num: int, den: int):
    return None if den == 0 else num / den


# ============================================================================================ the rule instances
def ground_rule_instances(closure, rules, vocab) -> list:
    """[(rule id, head fact, body facts)] of every ground instance over `closure` whose head atom is in the vocabulary
    (the premises are in the closure by construction)."""
    out = []
    for rule in sorted(rules, key=lambda r: r.id):
        for theta in ground_instances(rule, closure):
            head = instantiate(rule.head, theta)
            if head not in vocab:
                continue
            body = tuple((lit.channel, instantiate(lit, theta)) for lit in rule.body)
            out.append((rule.id, (rule.head.channel, head), body))
    return out


# ================================================================================================ A. the estimator
def analyze_estimator(reports, class_units: dict, rules, vocab, sources) -> dict:
    """The decomposition A for one estimator input (counts; see the module docstring)."""
    _, rec = learn_support(reports, class_units, rules, vocab, sources)
    evidence = s12_facts(reports, class_units)
    closure = closure_of(evidence, rules, vocab)
    conflicts = conflict_atoms(closure)
    classes = Counter()
    derived_channels = set()
    for atom in conflicts:
        derived = [f for f in ((Channel.POS, atom), (Channel.NEG, atom)) if f not in evidence]
        classes[("direct", "one_derived", "both_derived")[len(derived)]] += 1
        derived_channels.update(derived)
    by_rule = Counter()
    if derived_channels:
        for rule_id, head, _ in ground_rule_instances(closure, rules, vocab):
            if head in derived_channels:
                by_rule[rule_id] += 1
    atom_of = {r.row_id: r.atom for r in reports}
    implicated = rec["implicated_row_ids"]
    own = sum(1 for row in implicated if atom_of[row] in conflicts)
    if rec["n_conflict_atoms"] != len(conflicts):
        raise AssertionError("the estimator's conflict count differs from the closure's")
    return {
        "n_reports": len(reports),
        "C": float(c_median(rec)),
        "n_conflict_atoms": len(conflicts),
        "conflict_class": {k: classes.get(k, 0) for k in ("direct", "one_derived", "both_derived")},
        "derived_by_rule": {k: by_rule.get(k, 0) for k in RULE_IDS},
        "implicated": {"total": len(implicated), "own_atom": own, "remote": len(implicated) - own},
    }


# =================================================================================================== B. the cut
def classify_cut(body, head, assignment: dict) -> str | None:
    """"retained", "head_cut" or "premises_cut" of one instance by the folds of its relation atoms; None if it has no relation
    premise (R6)."""
    premise_folds = {assignment[a] for _, a in body if kind_of(a) != KIND_CLS}
    if not premise_folds:
        return None
    if len(premise_folds) > 1:
        return "premises_cut"
    head_atom = head[1]
    if kind_of(head_atom) != KIND_CLS and assignment[head_atom] not in premise_folds:
        return "head_cut"
    return "retained"


def cut_counts(instances, assignment: dict) -> dict:
    """{rule id: {retained, head_cut, premises_cut, total}} for R1..R5 and "all"; plus the shares R_cut and R_retain."""
    counts = {k: Counter() for k in CUT_RULES}
    for rule_id, head, body in instances:
        kind = classify_cut(body, head, assignment)
        if kind is not None and rule_id in counts:
            counts[rule_id][kind] += 1
    out = {"counts": {}, "R_cut": {}, "R_retain": {}}
    total = Counter()
    for rule_id in CUT_RULES:
        c = counts[rule_id]
        total.update(c)
        out["counts"][rule_id] = {k: c.get(k, 0) for k in CUT_KINDS} | {"total": sum(c.values())}
        cut = _share(c.get("head_cut", 0) + c.get("premises_cut", 0), sum(c.values()))
        out["R_cut"][rule_id] = cut
        out["R_retain"][rule_id] = None if cut is None else 1 - cut
    out["counts"]["all"] = {k: total.get(k, 0) for k in CUT_KINDS} | {"total": sum(total.values())}
    cut = _share(total.get("head_cut", 0) + total.get("premises_cut", 0), sum(total.values()))
    out["R_cut"]["all"] = cut
    out["R_retain"]["all"] = None if cut is None else 1 - cut
    return out


# ============================================================================================ C. single supply
def single_supply(reports) -> dict:
    """Facts, singly supplied facts and the single-supply shares of a set of reports (class facts excluded)."""
    supply: dict = {}
    for r in reports:
        supply.setdefault((r.polarity, r.atom), set()).add(r.source)
    single = {f for f, s in supply.items() if len(s) == 1}
    by_pol = {ch: [f for f in supply if f[0] is ch] for ch in (Channel.POS, Channel.NEG)}
    per_source: dict = {}
    for r in reports:
        n, k = per_source.get(r.source, (0, 0))
        per_source[r.source] = (n + 1, k + ((r.polarity, r.atom) in single))
    shares = sorted(k / n for n, k in per_source.values())
    return {
        "n_facts": len(supply),
        "n_single": len(single),
        "P_single": {
            "pooled": _share(len(single), len(supply)),
            "pos": _share(sum(1 for f in by_pol[Channel.POS] if f in single), len(by_pol[Channel.POS])),
            "neg": _share(sum(1 for f in by_pol[Channel.NEG] if f in single), len(by_pol[Channel.NEG])),
        },
        "per_source": ({"min": shares[0], "median": statistics.median(shares), "max": shares[-1]} if shares
                       else {"min": None, "median": None, "max": None}),
    }


# ================================================================================================ the per-world run
def half_split(reports, seed: int) -> tuple:
    """(half 1, half 2): one PCG64(seed) draw per report row in row-id order; < 0.5 is half 1. Not atom-clustered."""
    rng = np.random.Generator(np.random.PCG64(seed))
    h1, h2 = [], []
    for r in sorted(reports, key=lambda r: r.row_id):
        (h1 if rng.random() < 0.5 else h2).append(r)
    return tuple(h1), tuple(h2)


def diagnose_world(i: int, inputs) -> dict:
    """{"estimator": {set: A}, "cut": B, "single": {set: C}} of development world i at one omega. Counts and shares only."""
    _, _, split_seed = dev_seeds(i)
    assignment = split_relation_atoms(inputs.vocab, split_seed)
    folds = fold_reports(inputs.reports, assignment)
    half1, half2 = half_split(inputs.reports, half_seed(i))
    sets = {"full": inputs.reports, "half1": half1, "half2": half2, "foldA": folds["A"], "foldB": folds["B"]}
    estimator = {name: analyze_estimator(rep, inputs.class_units, inputs.rules, inputs.vocab, inputs.sources)
                 for name, rep in sets.items()}
    full_closure = closure_of(s12_facts(inputs.reports, inputs.class_units), inputs.rules, inputs.vocab)
    cut = cut_counts(ground_rule_instances(full_closure, inputs.rules, inputs.vocab), assignment)
    return {"estimator": estimator, "cut": cut, "single": {name: single_supply(rep) for name, rep in sets.items()}}


# ======================================================================================== aggregation over worlds
def _summary(values) -> dict:
    defined = [v for v in values if v is not None]
    out = {"n": len(defined), "n_undefined": len(values) - len(defined)}
    if defined:
        out.update({"min": min(defined), "median": statistics.median(defined), "max": max(defined)})
        if all(isinstance(v, int) and not isinstance(v, bool) for v in defined):
            out["sum"] = sum(defined)
    return out


def _pool(records: list):
    if isinstance(records[0], dict):
        return {k: _pool([r[k] for r in records]) for k in sorted(records[0])}
    return _summary(records)


def aggregate_diagnosis(records: list) -> dict:
    """The per-world records of one omega pooled over worlds."""
    return _pool(records)
