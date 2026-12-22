"""The run's own `RESULTS.json` (PREREG_v0.6 section 6.1, the post-run recomputation; part 3c-2 B, B-K3): the object of
`audit/v06/f3/OUTPUT_SCHEMA.json` `definitions/prr_result_file`, built from the run's `PrimaryResult`.

Value sources (B-K3). Every value that the `PrimaryResult` and the records keep is taken from there and never computed again: the outcome, the
selection, the counts, the H1 fields, the bootstrap lower bound and the discordance, the block-3 summaries, the world values and world components,
the mirror status and the reversed world values, H3 (the fold features, the matching, the distances, the 16 permutations), H2, the contested
atoms, the universes, the groups, the scores, the assignment, the labels, the failures, and the S-12 record of each training fold. A value that the
run computed but did not keep is obtained only by calling the same production function on the kept inputs again, with the arguments the run used
(`values.component_aucs`, `values.fold_macro`, `values.world_value`, `values.world_components`, `mirror.reverse_scores`, `h1.statistic` for t^2 and
t^rev, `h2.e_world_values` for the E arm, `primary.report_data` for the outcome-2 counts); nothing is written again. The one planned exception is the
integer counts of an AUC (B-K3): they come from `audit.v06.auc.pair_counts`, the comparison loop that `tie_aware_auc` itself is built on, applied to the
correct and wrong score lists selected exactly as `values.component_aucs` selects them (the claims in `sorted(groups)`, the group g, the label); the
AUC rebuilt from the counts must equal the production AUC.

Consistency checks (a mismatch raises `PrrMismatch`; the run then ends in the existing failure package): the recomputed fold macros give the kept
M_w; the recomputed fold components give the kept world components; the recomputed reversed values give the kept reversed world values; the E arm
recomputed gives the E values the kept H2 values rest on; t^2 and t agree with the kept H1 result; t^rev = -t; the AUC from the counts equals the
production AUC; the kept S arm agrees with the L values. No random number is drawn and no generator is touched: a repeated call changes no state.

Number forms: a rational is "p/q" in lowest terms (zero "0/1"), a binary64 value is its `repr` ("0.0" for either zero), an infinite t is "inf" or
"-inf", the critical value is `float.hex`, counts are integers (OUTPUT_SCHEMA.json, INSTRUCTIONS_F3.md section 4).
"""

from __future__ import annotations

import math
from fractions import Fraction

from audit.v06.auc import pair_counts
from audit.v06.confirm import h1 as H1
from audit.v06.confirm import h2 as H2
from audit.v06.confirm import mirror as MIRROR
from audit.v06.confirm import primary as PRIMARY
from audit.v06.confirm import summary as SUMMARY
from audit.v06.confirm import values as V
from audit.v06.confirm.contested import PAIR_TYPES
from audit.v06.confirm.pipeline import N_FOLDS
from audit.v06.confirm.verdict import INVALID, NOT_ENOUGH
from audit.v06.groups import GROUPS

__all__ = ["FORMAT", "PrrMismatch", "atom_text", "build_results", "claim_text", "dbl", "frac", "t_text"]

FORMAT = "tesaron-v0.6-prr-result-1"
LEVELS = ("macro",) + GROUPS
ATTEMPT_STATUSES = ("generation_failed", "invalid", "ineligible", "eligible")


class PrrMismatch(Exception):
    """A recomputed value differs from the value the run kept, or a kept value needed by RESULTS.json is missing (a consistency failure of
    B-K3). It ends the run in the existing failure package (code `CRASH_PrrMismatch`)."""


# ------------------------------------------------------------------------------------------------------------------ number forms
def frac(x) -> str:
    """An exact rational as "p/q" in lowest terms with q >= 1 (zero "0/1")."""
    if isinstance(x, bool) or not isinstance(x, (Fraction, int)):
        raise TypeError("an exact rational is a Fraction or an int")
    x = Fraction(x)
    return f"{x.numerator}/{x.denominator}"


def dbl(x) -> str:
    """The shortest round-trip decimal string of a finite binary64 value (`repr`); "0.0" for either zero; never NaN or an infinity."""
    x = float(x)
    if math.isnan(x) or math.isinf(x):
        raise ValueError("a binary64 value of the results is finite")
    return "0.0" if x == 0.0 else repr(x)


def t_text(t) -> str:
    """The string of a t statistic: `dbl`, or "inf" / "-inf"."""
    t = float(t)
    if math.isnan(t):
        raise ValueError("t is never NaN")
    if math.isinf(t):
        return "inf" if t > 0 else "-inf"
    return dbl(t)


def _frac_or_none(x):
    return None if x is None else frac(x)


def atom_text(atom) -> str:
    return str(atom)


def claim_text(claim) -> str:
    channel, atom = claim
    return f"{channel.name} {atom}"


def _need(condition, message: str) -> None:
    if not condition:
        raise PrrMismatch(message)


# ------------------------------------------------------------------------------------------------------------------ AUC cells
def _auc_cell(scores: dict, groups: dict, labels: dict) -> dict:
    """{group: {"n_correct", "n_wrong", "wins", "ties", "auc"}} of one fold and one score map. The counts come from `pair_counts` on the lists that
    `values.component_aucs` selects; the AUC rebuilt from them must equal the production AUC of that component."""
    production = V.component_aucs(scores, groups, labels)
    out = {}
    for g in GROUPS:
        correct = [scores[c] for c in sorted(groups) if groups[c] == g and labels[c]]
        wrong = [scores[c] for c in sorted(groups) if groups[c] == g and not labels[c]]
        n_correct, n_wrong, wins, ties = pair_counts(correct, wrong)
        rebuilt = None if n_correct == 0 or n_wrong == 0 else Fraction(2 * wins + ties, 2 * n_correct * n_wrong)
        _need(rebuilt == production[g], f"the AUC of component {g} rebuilt from its counts differs from the production AUC")
        out[g] = {"n_correct": n_correct, "n_wrong": n_wrong, "wins": wins, "ties": ties, "auc": _frac_or_none(rebuilt)}
    return out


def _aucs_of(cell: dict) -> dict:
    return {g: (None if cell[g]["auc"] is None else Fraction(cell[g]["auc"])) for g in GROUPS}


def _quad(macro, components: dict) -> dict:
    return {"macro": _frac_or_none(macro), **{g: _frac_or_none(components[g]) for g in GROUPS}}


def _triple(components: dict) -> dict:
    return {g: _frac_or_none(components[g]) for g in GROUPS}


def summary_json(s) -> dict:
    """A `confirm.summary.Summary` as the schema's `summary` object (U4)."""
    return {"n": s.n, "mean": _frac_or_none(s.mean), "variance": _frac_or_none(s.variance), "sd": None if s.sd is None else dbl(s.sd),
            "median": _frac_or_none(s.median), "q1": _frac_or_none(s.q1), "q3": _frac_or_none(s.q3)}


# ------------------------------------------------------------------------------------------------------------------ attempts
def _attempt_json(a) -> dict:
    if a.status == "generation_failed":
        return {"attempt": a.attempt, "status": "generation_failed", "validity_reason": None, "assignment": None, "folds": None, "failures": None}
    if a.status == "invalid":
        return {"attempt": a.attempt, "status": "invalid", "validity_reason": a.reason, "assignment": None, "folds": None, "failures": None}
    _need(a.status in ("eligible", "ineligible"), f"attempt {a.attempt} has the status {a.status!r}, which a successful run does not hold")
    record = a.record
    _need(record is not None and a.labels is not None and len(record.folds) == N_FOLDS and len(a.labels) == N_FOLDS,
          f"attempt {a.attempt} keeps no complete record")
    folds = []
    for fr, labels in zip(record.folds, a.labels):
        _need(set(fr.groups) == set(fr.universe) and set(labels) >= set(fr.universe),
              f"attempt {a.attempt} fold {fr.fold}: the groups or the labels do not cover the universe")
        folds.append({"fold": fr.fold, "claims": {claim_text(c): {"group": fr.groups[c], "correct": bool(labels[c])} for c in fr.universe}})
    return {"attempt": a.attempt, "status": a.status, "validity_reason": None,
            "assignment": {atom_text(atom): int(fold) for atom, fold in record.assignment.items()}, "folds": folds,
            "failures": [[int(fold), group] for fold, group in a.failures]}


def _stop_rule_holds(attempts, n_required: int, max_attempts: int) -> bool:
    """INSTRUCTIONS_F3 section 6.4, from the kept attempt statuses: the n_required-th eligible attempt is the last attempt, or fewer than
    n_required attempts are eligible and the attempts are the maximum."""
    eligible = [a.attempt for a in attempts if a.status == "eligible"]
    if len(eligible) >= n_required:
        return eligible[n_required - 1] == len(attempts) - 1
    return len(attempts) == max_attempts


# ------------------------------------------------------------------------------------------------------------------ worlds
def _s_arm(fold_h3, sources: tuple, comps: dict, macro) -> dict:
    """The S arm of one fold (schema `sArm`) from the kept `FoldH3`."""
    _need(fold_h3.l_macro == macro and dict(fold_h3.l_components) == comps, "the kept H3 fold disagrees with the L values of the fold")
    features = {}
    for name in ("M", "n", "rOC", "kOR", "kD"):
        values = [int(v) for v in fold_h3.features[name]]
        _need(len(values) == len(sources) and all(not isinstance(v, bool) for v in fold_h3.features[name]), f"the feature {name} is not one integer per source")
        features[name] = values
    matching = []
    for a, b in fold_h3.matching:
        _need(0 <= int(a) < int(b) < len(sources), "a matched pair is not (lower, higher) source indices")
        matching.append([sources[int(a)], sources[int(b)]])
    _need(len(fold_h3.perm_components) == 16 and len(fold_h3.perm_macros) == 16, "H3 keeps 16 permutations")
    permutations = [_quad(m, c) for c, m in zip(fold_h3.perm_components, fold_h3.perm_macros)]
    return {"features": features, "matching": matching, "pair_distances": [frac(d) for d in fold_h3.pair_distances],
            "total_distance": frac(fold_h3.total_distance), "permutations": permutations, "mean": _quad(fold_h3.s_macro, fold_h3.s_components)}


def _world_json(i: int, attempt, result, f6_ok: bool, outcome2: bool) -> dict:
    record = attempt.record
    sources = tuple(record.inputs.sources)
    wh3 = result.h3.worlds[i] if f6_ok else None
    fold_entries, fold_comps, fold_macros = [], [], []
    rev_macros, e_comps, e_macros = [], [], []
    for f, (fr, labels) in enumerate(zip(record.folds, attempt.labels)):
        arms = fr.arms
        scores = fr.scores["L"]
        cell = _auc_cell(scores, fr.groups, labels)
        comps = _aucs_of(cell)
        macro = V.fold_macro(comps)
        fold_comps.append(comps)
        fold_macros.append(macro)
        rev_comps = V.component_aucs(MIRROR.reverse_scores(scores), fr.groups, labels)
        rev_macro = V.fold_macro(rev_comps)
        rev_macros.append(rev_macro)
        e_cell = _auc_cell(fr.scores["E"], fr.groups, labels)
        e_comp = _aucs_of(e_cell)
        e_comps.append(e_comp)
        e_macros.append(V.fold_macro(e_comp))
        record_l = arms.record_L
        _need(set(record_l["sources"]) == set(sources), f"attempt {attempt.attempt} fold {f}: the S-12 record names other sources")
        s12_sources = {}
        for s in sources:
            row = record_l["sources"][s]
            degree = arms.supports["L"][s]
            _need(float(row["d_s"]) == degree, f"attempt {attempt.attempt} fold {f}: the degree of {s} is not float(d_s)")
            s12_sources[s] = {"n_s": int(row["n_s"]), "c_s": int(row["c_s"]), "d_s": frac(row["d_s"]), "degree": dbl(degree)}
        fold_entries.append({
            "fold": fr.fold,
            "s12": {"sources": s12_sources, "implicated": [str(r) for r in record_l["implicated_row_ids"]]},
            "scores_L": {claim_text(c): dbl(scores[c]) for c in fr.universe},
            "auc_L": {g: cell[g] for g in GROUPS},
            "macro_L": _frac_or_none(macro),
            "mirror": _quad(rev_macro, rev_comps),
            "E": {"c": dbl(arms.c), "auc": {g: e_cell[g] for g in GROUPS}, "macro": _frac_or_none(e_macros[-1])},
            "S": None if wh3 is None else _s_arm(wh3.folds[f], sources, comps, macro),
        })
    # the world values: the recomputed fold values must give the kept ones (B-K3)
    m_l = result.world_values[i]
    _need(V.world_value(fold_macros) == m_l, f"world {i}: the recomputed fold macro-AUCs do not give the kept world value")
    kept_components = result.world_components[i]
    components = V.world_components(fold_comps)
    _need(components == kept_components, f"world {i}: the recomputed fold components do not give the kept world components")
    m_rev = V.world_value(rev_macros)
    _need(m_rev == result.mirror.rev_values[i], f"world {i}: the recomputed reversed world value differs from the kept one")
    m_e, comp_e = H2.e_world_values(record, attempt.labels)  # the production function again on the kept record and labels
    _need(m_e == V.world_value(e_macros) and comp_e == V.world_components(e_comps), f"world {i}: the E arm values differ between two calls")
    h2_world = result.h2.worlds[i].values
    _need(h2_world["macro"]["H2"] == m_l - m_e, f"world {i}: the kept dH2 is not M_L - M_E")
    levels = {}
    for level in LEVELS:
        kept = h2_world[level]
        levels[level] = {q: _frac_or_none(kept.get(q)) for q in ("H2", "H3", "Het")}
    if wh3 is not None:
        _need(wh3.m_l == m_l and wh3.comp_l == kept_components, f"world {i}: the kept H3 world disagrees with the L values")
        m_s, comp_s = wh3.m_s, wh3.comp_s
        delta = {"macro": _frac_or_none(wh3.delta), **{g: _frac_or_none(wh3.comp_delta[g]) for g in GROUPS}}
    else:
        m_s = comp_s = delta = None
    contested = None
    if outcome2:
        wc = result.further.contested.worlds[i]
        contested = {t: {"n_atoms": int(wc.n_atoms[t]), "proportion": _frac_or_none(wc.proportion[t])} for t in PAIR_TYPES}
        contested["n_inconsistent"] = int(wc.n_inconsistent)
    return {"attempt": attempt.attempt, "folds": fold_entries, "M_L": frac(m_l), "components_L": _triple(kept_components),
            "mirror": {"M_rev": frac(m_rev)}, "M_E": frac(m_e), "components_E": _triple(comp_e),
            "M_S": _frac_or_none(m_s), "components_S": None if comp_s is None else _triple(comp_s),
            "delta_h3": delta, "h2": {level: levels[level] for level in LEVELS}, "contested": contested}


# ------------------------------------------------------------------------------------------------------------------ the top level
def _h1_json(result, crit: float):
    h = result.h1
    if h is None:
        return None
    st = H1.statistic(result.world_values)  # the production function again: t^2 is not kept
    _need((st.n, st.df, st.mean, st.variance, st.degenerate) == (h.n, h.df, h.mean, h.variance, h.degenerate), "the statistic differs from the kept H1 result")
    _need(st.t == h.t and st.p == h.p, "t or p differs from the kept H1 result")
    _need(h.crit == float(crit), "the kept critical value is not the critical value used")
    return {"n": h.n, "df": h.df, "mean": frac(h.mean), "variance": frac(h.variance), "degenerate": bool(h.degenerate),
            "t_squared": _frac_or_none(st.t_squared), "t": t_text(h.t), "p": dbl(h.p), "crit": float.hex(float(h.crit)), "reject": bool(h.reject)}


def _mirror_json(result) -> dict:
    m = result.mirror
    t_rev = None
    if result.h1 is not None:
        rev = H1.statistic(list(m.rev_values)).t  # t^rev from the kept reversed world values
        _need(rev == -result.h1.t, "t^rev is not -t")
        t_rev = t_text(rev)
    return {"status": m.status, "t_rev": t_rev}


def _h2_json(result, f6_ok: bool) -> dict:
    h2 = result.h2
    summaries = {}
    for level in LEVELS:
        row = h2.summaries[level]
        summaries[level] = {q: (summary_json(row[q]) if q in row else None) for q in ("H2", "H3", "Het")}
    identity = h2.mean_identity
    if not f6_ok or identity is None or h2.n == 0:
        identity = None
    else:
        _need(all(v is True or v is False for v in identity.values()), "the identity of the means is not decided")
        identity = {level: bool(identity[level]) for level in LEVELS}
    intervals = None
    if h2.intervals is not None:
        intervals = {"H2": [frac(x) for x in h2.intervals["H2"]], "Het": [frac(x) for x in h2.intervals["Het"]] if "Het" in h2.intervals else None}
    return {"n": h2.n, "summaries": summaries, "mean_identity": identity, "intervals": intervals}


def _partial_json(result, report_data) -> dict:
    ar = result.attempts
    further = result.further
    _need(further is not None, "outcome 2 needs the contested-atom diagnostic, which the result does not keep")
    c = further.contested
    return {"eligibility_rate": None if ar.n_attempts == 0 else frac(Fraction(ar.n_eligible, ar.n_attempts)),
            "validity_reasons": {str(k): int(v) for k, v in sorted(report_data.validity_reasons.items())},
            "ineligible_components": {g: int(report_data.ineligible_components.get(g, 0)) for g in GROUPS},
            "contested": {t: {"n_evaluable": int(c.n_evaluable[t]), "summary": summary_json(c.summaries[t])} for t in PAIR_TYPES}}


def build_results(result, crit: float, manifest_sha256: str) -> dict:
    """The `RESULTS.json` object of a successful run (outcomes 2, 3 and 4). `crit`: the critical value the run used; `manifest_sha256`: the
    SHA-256 of the bytes of `F3_INPUTS/MANIFEST.json`. Refuses an invalid run (outcome 1) and a result that lacks a part the schema needs."""
    if result.outcome == INVALID or result.failure is not None or result.attempts is None:
        raise ValueError("an invalid run has no RESULTS.json")
    _need(result.f6 is not None and result.h2 is not None, "the result keeps no descriptive analysis (H2, F6)")
    ar = result.attempts
    f6_ok = bool(result.f6.ok)
    _need(f6_ok == (result.h3 is not None), "H3 exists iff F6 passed")
    outcome2 = result.outcome == NOT_ENOUGH
    selected = ar.selected_attempts
    n = len(selected)
    _need(n == len(result.world_values) == len(result.world_components) == len(result.h2.worlds) == len(result.mirror.rev_values),
          "the kept per-world values do not match the selected worlds")
    _need(len(ar.attempts) <= 64 and all(a.attempt == k for k, a in enumerate(ar.attempts)), "the attempts are not contiguous from 0")
    counts = ar.counts()
    _need(counts.get("run_invalid", 0) == 0, "a successful run holds no run_invalid attempt")
    report_data = PRIMARY.report_data(result)
    worlds = [_world_json(i, a, result, f6_ok, outcome2) for i, a in enumerate(selected)]
    components = {g: summary_json(result.component_summaries[g] if result.component_summaries else SUMMARY.summarize([])) for g in ("OC", "OR", "D")}
    bootstrap = None if result.lower_bound is None else {"lower_bound": frac(result.lower_bound), "discordant": bool(result.discordant)}
    h3 = None
    if f6_ok:
        h3 = {"n": result.h3.n, "summaries": {level: summary_json(result.h3.summaries[level]) for level in LEVELS}}
    return {
        "format": FORMAT,
        "inputs_manifest_sha256": manifest_sha256,
        "f6_ok": f6_ok,
        "attempts": [_attempt_json(a) for a in ar.attempts],
        "selection": {"selected": [int(i) for i in ar.selected], "n_attempts": ar.n_attempts, "n_eligible": ar.n_eligible,
                      "n_required": ar.n_required, "max_attempts": ar.max_attempts,
                      "counts": {s: int(counts[s]) for s in ATTEMPT_STATUSES},
                      "stop_rule_holds": _stop_rule_holds(ar.attempts, ar.n_required, ar.max_attempts)},
        "outcome": result.outcome,
        "worlds": worlds,
        "h1": _h1_json(result, crit),
        "mirror": _mirror_json(result),
        "bootstrap": bootstrap,
        "components": components,
        "h3": h3,
        "h2": _h2_json(result, f6_ok),
        "partial": _partial_json(result, report_data) if outcome2 else None,
    }
