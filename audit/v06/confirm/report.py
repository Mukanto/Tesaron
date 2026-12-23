"""A26 (PREREG_v0.6 section 4): the fixed sentences and the blocks of the report.

The sentences below are copied from PREREG_v0.6 (section 1 for the scope text, section 2 for the expected-result text, section 4
for the rest); `tests/test_v06_confirm_report.py` compares each against that file. A placeholder is written as in the PREREG
(`⟨a⟩`, `⟨N⟩`, ...) and replaced by the formatted value: AUCs and means with three decimals, t with two, p with four (below 0.0001
as "< 0.0001"), counts as integers, rates with four decimals; an infinite t as "+∞" or "−∞" with "(all world values equal)".

`lines(outcome, data)` returns the printed report as a list of lines:
  invalid     (U6, U7) the fixed sentence with the first failed check's code and stage; that check's code, stage, attempt index and
              fold; the counters up to the stop (attempts made, generation failures, validity rejections, ineligible worlds,
              eligible worlds), each "not yet evaluated" where it was not computed; the run-validity status. Nothing else: no AUC,
              difference, t, p, bootstrap value or verdict sentence, whatever `data` holds.
  not enough  the fixed sentence, the attempts, the eligibility rate, the rejection reasons, the conditional-estimates sentence,
              the descriptive report on the eligible worlds obtained, the scope text under its "not evaluated" heading, the HB
              block and the limitations block. No t-test, p, bootstrap bound, verdict sentence or expected-result text.
  supported / not supported
              the fixed sentence, then blocks 1 to 5, 6, 7, 8 and 9 of section 4 in that order; then the further analyses and the
              interpretation, or, if their computation or formatting raised an Exception (K1 (a), 2026-12-23), one notice in place of both.
Every outcome but the invalid one begins with the line that says it is the run's own report, written before the post-run
recomputation. A crash or an interruption (codes CRASH_… and INTERRUPT) prints "the run stopped at" instead of "the check failed".
Blocks 6 (H3) and 7 (H2) are built from `data.h3` and `data.h2` (`h3_block`, `h2_block`) unless lines are given through the
`h3_lines` / `h2_lines` arguments. For a valid verdict and for outcome 2 with at least one eligible world a missing H3 or H2 result
raises ValueError (explicit lines, even empty ones, count as given); an invalid run needs neither. The
R1-15 diagnostic of the partial-sample report is filled by a later phase through `contested_lines`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from fractions import Fraction

from audit.v06.confirm import t2 as T2
from audit.v06.confirm.verdict import INVALID, NOT_ENOUGH, NOT_SUPPORTED, SUPPORTED

__all__ = ["DEGENERATE_NOTE", "F6_WITHHELD_NOTICE", "FIRST_LINE", "FURTHER_WITHHELD_NOTICE", "LEVELS_NOTE", "H2_IDENTITY_TEXT", "H3_MANDATORY_TEXT", "H3_NO_INFERENCE_TEXT", "K0_NOTE", "NOT_EVALUATED", "T2_S_PROBABILITY_NOTE",
           "ReportData", "contested_block", "further_lines", "interpretation_lines", "fmt_auc", "fmt_count", "fmt_p", "fmt_rate", "fmt_summary", "fmt_t", "h2_block", "h3_block", "lines",
           "p_clause", "subset_zero_variance_line", "zero_variance_line"]

# ------------------------------------------------------------------------------------------------ the fixed texts
SCOPE_TEXT = (
    "Under the prespecified synthetic world-generating distribution and evaluation protocol, v0.6 tests confirmatorily the "
    "ordinal discrimination of the L arm's final system scores within the OC/OR/D components, through whether the equal-weight "
    "macro-AUC exceeds the chance reference of 0.50.",
    "This result does not by itself show that the ordinal discrimination comes from the learned source degrees, that the source "
    "degrees add a contribution over the architecture, or that the correct source assignment is superior to a random assignment.",
    "H1 is not independent confirmatory evidence that the learned source degrees carry source-specific accuracy information. Nor "
    "does it test the cross-layer OC–OR–D ordering or global ordinal monotonicity over all claims.",
    "A macro-AUC above 0.50 is compatible with accuracy deteriorating at the highest scores, including within a component. H1 "
    "gives no guarantee about the error rate of the highest-scored claims.",
    "Because of H3's descriptive status in v0.6, the H1 result will not be interpreted as a source-specific learning contribution.",
)

EXPECTED_TEXT = (
    "On the basis of the previously known v0.5 results and the present architectural considerations, support for H1 (rejection "
    "of H0) may be expected. Such an outcome would support the first part of A-7(b), the within-component ordinal discrimination "
    "of the learned system's final scores. It would not answer the second part, the main forward-looking scientific claim: "
    "whether learned source-specific reliability degrees carry accuracy information beyond the architecture and structural "
    "reporting opportunities. v0.6 cannot test that claim confirmatorily; H3 is descriptive following the K0 diagnosis in "
    "plasmode run 3, regardless of H1's result.",
    "H1 nevertheless remains the prespecified and only confirmatory test. If H1 is not supported (H0 is not rejected), this would "
    "be a finding against the expected ordinal discrimination at the size the design was planned for (a "
    "macro-AUC of 0.556) and would warrant reassessment of the current ordinal-validity expectation. It would not exclude a smaller "
    "discrimination, and non-rejection alone does not establish that ordinal validity is absent.",
    "The expectation concerning H1 reflects information already known from v0.5 and the present architecture. It does not "
    "constitute knowledge of the v0.6 result or justify subsequent design adaptation.",
)

INVALID_SENTENCE = "No verdict: the prespecified validity check ⟨code⟩ failed at ⟨stage⟩."
STOPPED_SENTENCE = "No verdict: the run stopped at ⟨stage⟩ (⟨code⟩)."  # a crash or an interruption: no check failed
FIRST_LINE = ("This is the run's own report, written before the post-run recomputation of §6.1. The final report is that of §8 step "
              "14.")
NOT_ENOUGH_SENTENCE = "Not enough eligible worlds: ⟨n_e⟩ of ⟨M⟩ attempts were eligible, ⟨N⟩ required; no verdict on H1."
CONDITIONAL_SENTENCE = ("Descriptive estimates are conditional on the eligible worlds obtained within the prespecified "
                        "generation-attempt limit.")
SUPPORTED_SENTENCE = (
    "H1 is supported: the equal-weight macro-AUC of the learned system's final scores exceeds the chance reference 0.50 (mean "
    "⟨a⟩ over ⟨N⟩ eligible worlds; one-sided one-sample t-test, t(⟨N−1⟩) = ⟨t⟩, p = ⟨p⟩, α = 0.05; one-sided 95% bootstrap "
    "lower bound ⟨b⟩). On average over the components, folds and worlds, each with equal weight, the system scores ordered "
    "reference-correct above reference-incorrect claims of the same component more often than the reverse. This does not show that "
    "the discrimination comes from the learned source degrees."
)
NOT_SUPPORTED_SENTENCE = (
    "H1 is not supported: mean ⟨a⟩ over ⟨N⟩ eligible worlds; t(⟨N−1⟩) = ⟨t⟩, p = ⟨p⟩; bootstrap lower bound ⟨b⟩. This is a "
    "finding against the expected ordinal discrimination at the size the design was planned for (a macro-AUC of 0.556) and calls "
    "for reassessing the current ordinal-validity expectation. A smaller discrimination is not excluded, and non-rejection alone "
    "does not show that ordinal discrimination is absent."
)
SCOPE_HEADING_PARTIAL = "**Prespecified H1 scope (not evaluated in this run)**"
COMPONENT_NOTE = "H1 does not require each component to exceed 0.50."
COMPONENT_LOW_SENTENCE = "The mean AUC of ⟨components⟩ is at or below 0.50."
MIRROR_TEXT = (
    "The component-wise reversal identity was verified: the reversed-score macro-AUC equals 1 − a, and the corresponding "
    "one-sample t-statistic equals −t. The reversal is an implementation-correctness check, not a separate inferential "
    "hypothesis test; no independent rejection criterion is applied."
)
DISCORDANCE_TEXT = (
    "The bootstrap secondary estimate and the prespecified t-test are discordant with respect to the 0.50 reference. The "
    "confirmatory verdict follows the prespecified one-sample t-test exclusively."
)
HB_TEXT = (
    "Plasmode run 3, H1 boundary (π = 1): 111 of 2,000 rejections at N = 30 (0.0555); 6,005 of 110,000 over the N grid "
    "(0.0546); the 55 grid points share the same power bank and are not independent experiments. No criterion was prespecified "
    "for HB. These results are reported descriptively and do not alter the H1 threshold or sample size."
)
LIMITATIONS_TEXT = (
    "These results come from synthetic worlds generated by code written by the same model family that designed and coded the "
    "system. The decoder was given the true rules. The class evidence, on which OC and part of D rest, starts from the generator's "
    "true class prototypes and uses its true noise level; it is not learned from the sources. The results say nothing about "
    "natural-language input or about calibration.",
    "The 5% level of the H1 test is nominal. It assumes that the t distribution describes the mean of 30 world values, and no "
    "study shows this for the system's own scores; the plasmode's boundary rate (0.0555 at N = 30) comes from synthetic scores.",
    "The estimator's conflict handling, like the decoder's, is supplied with the true rules. Neither H1 nor H3 identifies the "
    "contribution of rule-mediated conflict relative to direct disagreement in estimating source degrees. There is one world "
    "generator (D4); the worlds and the system come from one model family. Unseen sources are not tested (D3), and no "
    "open-world generalization is evaluated. Class evidence is a shared context: OC is not held out and is scored in every "
    "evaluation pass. Cross-fold logical dependence is limited, not removed; the safety wall addresses only the direct "
    "training-closure overlap. The estimand depends on the eligibility rule (D2.4), the four-fold atom-cluster design (F = 4), "
    "and the generation settings (m = 4, ω = 1). H1 is within-component: it does not test cross-component ordering or isolate "
    "the contribution of the learned source degrees. H3 is descriptive and is reported independently of H1. In Run 3's "
    "simulated plasmode experiments, the historical sequential rejection rule (R1 ∩ R3), requiring a rejection by the H1 test "
    "followed by one by the H3 test, was met in 763 of 2,000 opportunity-conditional (κ = 0) K0 experiments (38.15%) at N = 30. "
    "This is a diagnostic of that historical sequential rule under K0; it is neither the full H3 null nor an estimate of the "
    "nominal type-I error, and it is not an inferential result for the current descriptive H3 analysis. It is not subtracted "
    "from or used to correct the H3 contrast. It indicates that opportunity and coverage information can produce an apparent "
    "matched within-pair L–S difference even at κ = 0 under this diagnostic setup. T-2-L is in-sample and provides no evidence "
    "about unseen data; the cross-fitted T-2 is descriptive. Neither provides evidence about unseen sources or worlds from "
    "another generator.",
)
DEGENERATE_NOTE = "all world values equal"

# Block 6 (H3): the author's mandatory text (2026-12-06, section 4), the sentence quoted in section 3.3, and the K0 diagnostic as a
# separate historical plasmode diagnostic (never as if computed on this run's worlds).
H3_MANDATORY_TEXT = (
    "The matched within-pair H3 comparison is reported descriptively and independently of H1. In Run 3's opportunity-conditional "
    "κ = 0 K0 diagnostic, the historical sequential rule R1 ∩ R3 was met in 763 of 2,000 simulated experiments at N = 30. This "
    "shows that the historical sequential criterion can be met under this diagnostic setup. Accordingly, the observed L–S "
    "difference is not treated as confirmatory evidence of source-specific accuracy-reliability learning. K0 is not the full H3 "
    "null, not a nominal type-I calibration, and not a correction distribution; it is not subtracted from the H3 difference."
)
H3_NO_INFERENCE_TEXT = "No bootstrap confidence interval or inferential uncertainty statement is produced for H3."
K0_NOTE = ("K0 is a separate historical plasmode diagnostic of Run 3 (its one-sided 95% Wilson upper bound was 0.3995); it was not "
           "computed on this run's worlds.")
# The notice of section 6.1 (Q1 (a)): printed in place of the H3 block and of the S-dependent quantities of the H2 block when F6 failed.
F6_WITHHELD_NOTICE = (
    "The H3 block and the S-dependent quantities of the H2 block (ΔH3 and ΔHeterogeneity, including the ΔHeterogeneity bootstrap "
    "interval) are withheld: the F6 correctness check of the H3 estimator found a disagreement (§6.1). The H2 quantity ΔH2 and its "
    "bootstrap interval remain reportable. The run remains valid."
)
# Block 7 (H2).
H2_IDENTITY_TEXT = ("ΔH2 = ΔH3 + ΔHeterogeneity on the same worlds (an identity of the means); the S–E difference is never called a "
                    "pure architectural effect.")
H2_MEANING_TEXT = ("ΔHeterogeneity is the contribution of degree heterogeneity under random within-pair assignment and max "
                   "aggregation.")
LEVELS_NOTE = ("Arm E gives every source the same degree, so its AUC_OR is 0.50 by construction; arm S permutes the learned degrees "
               "within matched pairs. Their levels are printed so that the level of L is not read alone.")
# The notice of section 4 (K1 (a)): printed in place of the further descriptive analyses and of the interpretation when either failed.
FURTHER_WITHHELD_NOTICE = (
    "The further descriptive analyses (§3.3) and the interpretation section are withheld: their computation ended with an error "
    "(⟨exception type⟩). The H1 verdict and blocks 1 to 9 do not depend on them and stand."
)
# The line after the printed probability of T-2-S (section 3.3, item 2; author, 2026-12-22).
T2_S_PROBABILITY_NOTE = ("This probability is a descriptive summary, not a randomization test: it treats each world's corrected share as "
                         "exact, and the correction counts the observed assignment as a success in every world.")


# ------------------------------------------------------------------------------------------------------ formatting
def fmt_auc(x) -> str:
    """Three decimals (an AUC, a mean, a bootstrap bound, a difference); never a negative zero."""
    text = f"{float(x):.3f}"
    return "0.000" if text == "-0.000" else text


def fmt_t(t: float, n: int | None = None, degenerate: bool = False) -> str:
    """Two decimals. A degenerate t (U5): "+∞ (all N world values equal)", "−∞ (all N world values equal)" or "0.00
    (zero-variance convention)"."""
    if degenerate or math.isinf(t):
        if math.isinf(t):
            return ("+∞" if t > 0 else "−∞") + f" (all {n} world values equal)"
        return "0.00 (zero-variance convention)"
    text = f"{t:.2f}"
    return "0.00" if text == "-0.00" else text


def fmt_p(p: float) -> str:
    """Four decimals, "< 0.0001" below 0.0001 (the number or the comparison, without the "p")."""
    return "< 0.0001" if p < 0.0001 else f"{p:.4f}"


def p_clause(p: float) -> str:
    """"p = 0.xxxx", or "p < 0.0001" (never "p = < 0.0001")."""
    return "p < 0.0001" if p < 0.0001 else f"p = {p:.4f}"


def fmt_rate(x) -> str:
    return f"{float(x):.4f}"


NOT_EVALUATED = "not yet evaluated"


def fmt_count(value) -> str:
    return NOT_EVALUATED if value is None else str(int(value))


def fmt_summary(summary) -> str:
    """The five-number description of a `confirm.summary.Summary`: mean, SD, median, Q1, Q3 (three decimals); "not computable"
    for N = 0, "SD undefined" for N = 1."""
    if not summary.computable:
        return "not computable (no value)"
    sd = "SD undefined" if summary.sd is None else f"SD {summary.sd:.3f}"
    return (f"mean {fmt_auc(summary.mean)}, {sd}, median {fmt_auc(summary.median)}, Q1 {fmt_auc(summary.q1)}, "
            f"Q3 {fmt_auc(summary.q3)}")


def zero_variance_line(degenerate: bool) -> str:
    """U8: printed directly after the verdict sentence of outcomes 3 and 4."""
    if degenerate:
        return "Zero-variance case: occurred (all world values equal); the convention of §3.2 was applied."
    return "Zero-variance case: did not occur."


def subset_zero_variance_line(values) -> str:
    """U8 on the ≥ 5/≥ 5 subset: from an exact check of the world values (N >= 2), else "not evaluable"."""
    values = [Fraction(v) for v in values]
    if len(values) < 2:
        return "Zero-variance status: not evaluable (N < 2)."
    return zero_variance_line(len(set(values)) == 1)


# ----------------------------------------------------------------------------------------------------- data
@dataclass
class ReportData:
    n_attempts: int = 0
    n_eligible: int = 0
    n_required: int = 30
    max_attempts: int = 64
    counts: dict = field(default_factory=dict)  # attempt status -> count
    validity_reasons: dict = field(default_factory=dict)  # reason of a validity rejection -> count
    ineligible_components: dict = field(default_factory=dict)  # component -> number of ineligible worlds that failed in it
    invalid: tuple = ()  # (code, stage) of the failed check
    h1: object = None  # an H1Result
    lower_bound: Fraction | None = None
    discordant: bool = False
    component_means: dict | None = None  # {"OC": Fraction, "OR": ..., "D": ...} over the eligible worlds
    component_summaries: dict | None = None  # {"OC": Summary, ...}: the five-number summaries printed by block 3
    failure: object = None  # the first failure (code, stage, attempt, fold) of an invalid run
    counters: dict | None = None  # attempts, generation_failures, validity_rejections, ineligible, eligible; None = not evaluated
    mirror_status: str | None = None  # PASS | NOT_EVALUABLE | FAIL
    h3: object = None  # a confirm.h3.H3Result (None: no descriptive result)
    h2: object = None  # a confirm.h2.H2Result
    f6_ok: bool | None = None  # False: the H3 estimator check failed, the H3 block is not published
    further: object = None  # a confirm.further.Further (phase 2b: E_min/E_max, masks, contested atoms, >= 5/>= 5, T-2, structure)
    arm_levels: dict | None = None  # {"E": {level: Summary}, "S": the same or None}: the head of block 7
    further_error: str | None = None  # the type of the error that withheld the further analyses (set by `lines` if formatting raised one)


def _render(template: str, **values) -> str:
    if "p" in values:
        template = template.replace("p = ⟨p⟩", values.pop("p"))
    for key, value in values.items():
        template = template.replace(f"⟨{key}⟩", str(value))
    return template


def _components(data: ReportData, n: int) -> list:
    if not n or not data.component_summaries:
        return ["Component AUCs: not computable (no eligible world)."]
    out = [f"Component AUCs of the learned system over {n} eligible worlds (a world's component AUC is the mean of its four "
           "folds' component AUCs):"]
    out += [f"{g}: {fmt_summary(data.component_summaries[g])}" for g in ("OC", "OR", "D")]
    return out + [COMPONENT_NOTE]


def _low_components(data: ReportData) -> list:
    """The line under block 3 (outcomes 3 and 4): the components whose mean is at or below 0.50, compared exactly; nothing if none is."""
    summaries = data.component_summaries or {}
    low = [g for g in ("OC", "OR", "D") if g in summaries and summaries[g].mean <= Fraction(1, 2)]
    if not low:
        return []
    names = low[0] if len(low) == 1 else ", ".join(low[:-1]) + " and " + low[-1]
    return [_render(COMPONENT_LOW_SENTENCE, components=names)]


LEVEL_NAMES = (("macro", "world value (macro-AUC)"), ("OC", "OC"), ("OR", "OR"), ("D", "D"))


def _interval_text(interval) -> str:
    return f"[{fmt_auc(interval[0])}, {fmt_auc(interval[1])}]"


def h3_block(data: ReportData) -> list:
    """Block 6 of section 4: the world-level matched within-pair L–S differences (U4 summaries), the component-level differences in
    the same form, the author's mandatory text and the K0 note. If F6 failed (Q1 (a)) the block is the withheld notice of section
    6.1 and nothing else. Empty without an H3 result."""
    h3 = data.h3
    if data.f6_ok is False:
        return ["H3, descriptive", F6_WITHHELD_NOTICE]
    if h3 is None:
        return []
    out = ["H3, descriptive"]
    if h3.n == 0:
        out.append("Delta_H3 = M_w(L) − M_w(S): not computable (no eligible world).")
    else:
        out.append(f"Delta_H3,w = M_w(L) − M_w(S) over {h3.n} eligible worlds (matched within-pair comparison; the S value is the "
                   "mean of the 16 within-pair permutations):")
        for key, name in LEVEL_NAMES:
            out.append(f"{name}: {fmt_summary(h3.summaries[key])}")
    out += ["", H3_MANDATORY_TEXT, "", H3_NO_INFERENCE_TEXT, "", K0_NOTE]
    return out


def _level_lines(data: ReportData, withheld: bool, n: int) -> list:
    """The head of block 7: the five-number summaries of M_w and of the component AUCs of the arms E and S (only E if F6 failed) and the
    fixed sentences. Without them the block would let the level of L be read alone, so a missing level is an error."""
    levels = data.arm_levels
    if levels is None or levels.get("E") is None or (not withheld and levels.get("S") is None):
        raise ValueError("block 7 lacks the levels of the arms E and S")
    arms = ("E",) if withheld else ("E", "S")
    out = [f"Levels of the {'arm E' if withheld else 'arms E and S'} over {n} eligible worlds:"]
    for arm in arms:
        out += [f"{arm}, {name}: {fmt_summary(levels[arm][key])}" for key, name in LEVEL_NAMES]
    return out + [LEVELS_NOTE]


def h2_block(data: ReportData) -> list:
    """Block 7 of section 4: H2 (descriptive). It begins with the levels of the arms E and S (`_level_lines`). Full: the identity sentence, the identity of the means, the world-level mean, SD,
    median and Q1–Q3 of ΔH2, ΔH3 and ΔHeterogeneity (and of the three components), and exactly two bootstrap intervals, the
    world-level ΔH2 and ΔHeterogeneity (Q2 (a); none per component, none for ΔH3, none in the partial sample, Q3 (a)). If F6
    failed (Q1 (a)): ΔH2 with its summaries and its interval only (the withheld notice stands once, in block 6, in place of the H3
    block; the identity sentence and any claim that the identity was verified are not printed). Empty without an H2 result."""
    h2 = data.h2
    if h2 is None:
        return []
    withheld = data.f6_ok is False
    if not withheld and any(set(h2.summaries[key]) != {"H2", "H3", "Het"} for key, _ in LEVEL_NAMES):
        raise ValueError("block 7 lacks an S-dependent quantity although F6 passed")
    if "H2" not in h2.summaries["macro"]:
        raise ValueError("block 7 lacks ΔH2")
    out = ["H2, descriptive"]
    if h2.n:
        out += _level_lines(data, withheld, h2.n)
    if not withheld:  # with F6 failed the notice stands once, in block 6; no identity sentence here
        out += [H2_IDENTITY_TEXT, H2_MEANING_TEXT]
    if h2.n == 0:
        names = "ΔH2" if withheld else "ΔH2, ΔH3 and ΔHeterogeneity"
        return out + [f"{names}: not computable (no eligible world)."]
    out.append(f"Number of eligible worlds: {h2.n}.")
    if withheld:
        out.append(f"ΔH2 = AUC_L − AUC_E over {h2.n} eligible worlds:")
    else:
        out.append(f"ΔH2 = AUC_L − AUC_E, ΔH3 = AUC_L − AUC_S, ΔHeterogeneity = AUC_S − AUC_E over {h2.n} eligible worlds:")
    for key, name in LEVEL_NAMES:
        s = h2.summaries[key]
        if withheld:
            out.append(f"{name}: ΔH2 {fmt_summary(s['H2'])}")
            continue
        if not h2.mean_identity[key]:  # a broken identity is an invalid run and never reaches the report
            raise ValueError("the identity of the means is broken: that is an invalid run, not a report")
        out.append(f"{name}: identity of the means holds exactly (ΔH2 {fmt_auc(s['H2'].mean)} = ΔH3 {fmt_auc(s['H3'].mean)} + "
                   f"ΔHeterogeneity {fmt_auc(s['Het'].mean)})")
        out.append(f"  ΔH2: {fmt_summary(s['H2'])}")
        out.append(f"  ΔH3: {fmt_summary(s['H3'])}")
        out.append(f"  ΔHeterogeneity: {fmt_summary(s['Het'])}")
    if h2.intervals is not None:
        out.append("Two-sided 95% percentile bootstrap interval, world level (descriptive; none per component):" if withheld else
                   "Two-sided 95% percentile bootstrap intervals, world level (descriptive; none for ΔH3, none per component):")
        out.append(f"ΔH2 {_interval_text(h2.intervals['H2'])}")
        if not withheld:
            out.append(f"ΔHeterogeneity {_interval_text(h2.intervals['Het'])}")
    return out


# ------------------------------------------------------------------------------------------- the further descriptive analyses
FURTHER_HEADING = "Further descriptive analyses (§3.3)"
INTERPRETATION_HEADING = "Interpretation"


def _undefined_note(cell: dict) -> str:
    return f"; undefined in {cell['n_undefined']} world(s)" if cell["n_undefined"] else ""


def _cell_line(name: str, cell: dict) -> str:
    return f"{name}: {fmt_summary(cell['summary'])}{_undefined_note(cell)}"


def _five_text(d: dict) -> str:
    return ", ".join(f"{k} {v}" for k, v in d.items()) if d else "not computable"


def contested_block(data: ReportData) -> list:
    """The L-arm contested-atom diagnostic (R1-15): the world-level mean, SD, median and Q1–Q3 of the pooled proportion per pair type,
    the number of evaluable worlds and the eligible atoms of each world; "not computable" with zero evaluable worlds."""
    further = data.further
    if further is None:
        return []
    res = further.contested
    out = ["Contested atoms, L arm only (R1-15)"]
    for t in ("D|OC", "D|OR"):
        out.append(f"{t}: number of evaluable worlds {res.n_evaluable[t]}; "
                   + ("not computable (no evaluable world)" if not res.n_evaluable[t] else fmt_summary(res.summaries[t])))
        out.append(f"{t}: eligible contested atom-passes per world (four folds pooled): "
                   + ", ".join(str(w.n_atoms[t]) for w in res.worlds))
    out.append("Contested atom-passes with no correct side (not eligible, left out of every denominator), per world: "
               + ", ".join(str(w.n_inconsistent) for w in res.worlds))
    return out


def _subset_block(title: str, sub, withheld: str | None = None) -> list:
    out = [title]
    if withheld:
        return out + [withheld]
    out.append(f"Worlds: {sub.n_worlds}; kept claims by component {', '.join(f'{g} {sub.n_kept[g]}' for g in ('OC', 'OR', 'D'))}; "
               f"claims removed {sub.n_removed} in {sub.n_affected_worlds} world(s).")
    for arm in sub.arms:
        for level, name in (("macro", "world value"), ("OC", "OC"), ("OR", "OR"), ("D", "D")):
            out.append(_cell_line(f"arm {arm}, {name}", sub.arms[arm][level]))
    for arm in sub.unavailable:
        out.append(f"arm {arm}: not available in this run.")
    if "L" in sub.arms and "S" in sub.arms:
        for level, name in (("macro", "world value"), ("OC", "OC"), ("OR", "OR"), ("D", "D")):
            out.append(_cell_line(f"L − S, {name}", sub.difference[level]))
    return out


def _t2_lines(data: ReportData) -> list:
    """T-2 (secondary, descriptive): T-2-L, the conservative line and the table of PLAN R1-8, T-2-Flat, T-2-S and the four cross-fitted
    rows. The reading table is in the Interpretation section (`interpretation_lines`)."""
    t2 = data.further.t2
    row, row_all = t2.row, t2.row_all
    bound = lambda r: "not computable" if r["wilson_lower"] is None else f"{r['wilson_lower']:.4f}"
    out = ["T-2 (secondary, descriptive; never merged with H1)",
           "T-2-L (degrees learned in-sample on the whole D_derive, floor 0.50, three bands, at least 20 statements per band, tolerance 1/20):",
           f"Planned worlds: {t2.n_planned}", f"Defined worlds: {t2.n_defined}", f"Undefined worlds: {t2.n_undefined}",
           f"HOLDS among defined worlds: {t2.n_holds}",
           f"Wilson lower bound by v0.5's rule, L(H_d, N_d): {bound(row)}",
           f"Conservative lower bound over all {t2.n_planned} worlds, L(H_d, N): {bound(row_all)}",
           f"Main T-2 decision (v0.5's rule): {t2.decision}", f"H_min(N_d) = {t2.h_min} HOLDS needed among {t2.n_defined} defined worlds"]
    if t2.undefined_by_smallest_band:
        out.append("Undefined worlds by the size of their smallest band: "
                   + ", ".join(f"{k}: {v}" for k, v in t2.undefined_by_smallest_band.items()))
    flat = t2.flat
    if flat["n_defined"]:
        out.append(f"T-2-Flat (v0.5's flat-profile benchmark, no common degree): over {flat['n_defined']} defined worlds, sum of P_w "
                   f"{float(flat['sum_p']):.3f}, q_95 {flat['q95']}, probability of at least {flat['n_holds']} HOLDS "
                   f"{fmt_rate(flat['p_at_least_h_d'])}; statements {flat['n_statements']}, wrong {flat['n_wrong']}")
    else:
        out.append("T-2-Flat: not computable (no defined world).")
    sh = t2.shuffle
    if sh is None:
        out.append("T-2-S: not available (a world carries no permutation outcome).")
    elif not sh["n_defined_t2"]:
        out.append("T-2-S (the learned degrees shuffled among the sources, 20 permutations per world): not computable (no world with a "
                   "defined T-2-L).")
    else:
        out.append(f"T-2-S (the learned degrees shuffled among the sources, 20 permutations per world; the seeds of the perm role): over "
                   f"{sh['n_defined_t2']} worlds with a defined T-2-L, HOLDS in {sh['n_holds']}; sum of h_w = H_w / 20 "
                   f"{float(sh['sum_h']):.2f}; undefined permutations {sh['sum_u']}; one-sided Poisson-binomial probability of at least "
                   f"{sh['n_holds']} HOLDS (corrected probabilities (H_w + 1) / 21) {fmt_rate(sh['p_at_least'])}")
        out.append(T2_S_PROBABILITY_NOTE)
    if t2.cross_fitted is None:
        out.append("The cross-fitted T-2: not available (a world carries no fold outcome).")
    else:
        out.append("The cross-fitted T-2 (per evaluation fold, the fold's own atoms; four rows, never pooled):")
        for r in t2.cross_fitted:
            lower = "not computable" if r["wilson_lower"] is None else f"{r['wilson_lower']:.4f}"
            out.append(f"  fold {r['fold']}: HOLDS {r['n_holds']}, FAILS {r['n_fails']}, undefined {r['n_undefined']}, evaluable "
                       f"{r['n_defined']}; Wilson lower bound of the HOLDS proportion over the defined results {lower}; {r['status']}")
    return out


def interpretation_lines(data: ReportData) -> list:
    """The "Interpretation" section (outcomes 3 and 4): the H1 × T-2 reading table verbatim with the applicable row marked, or the
    sentence that says why no row applies (or that no prespecified row covers the observed combination)."""
    t2 = data.further.t2
    out = [INTERPRETATION_HEADING, T2.READING_FIXED_SENTENCE, "| H1 | T-2-L (in-sample) | Reading |", "|---|---|---|"]
    verdict = T2.reading(data.h1, t2.decision)
    marked = verdict[1] if verdict[0] == "row" else None
    for index, (h1, t2_, reading) in enumerate(T2.READING_ROWS):
        out.append(("=> " if index == marked else "") + f"| {h1} | {t2_} | {reading} |")
    if verdict[0] == "row":
        h1, t2_, reading = T2.READING_ROWS[verdict[1]]
        out.append(f"Applicable row: H1 {h1}, T-2 {t2_}: {reading}")
    elif verdict[0] == "none":
        out.append(T2.NO_ROW_PREFIX + " ".join(verdict[1]))
    else:
        out.append(T2.UNCOVERED_SENTENCE)
    return out


def _structure_lines(data: ReportData) -> list:
    st = data.further.structure
    agg = st["aggregate"]
    out = ["Structural reports (counts only; per world-fold min, median and max over worlds and folds)"]
    if agg:
        out.append("Claims in the universe: " + _five_text(agg.get("n_universe", {})))
        for g in ("OC", "OR", "D"):
            out.append(f"{g}: claims {_five_text(agg['n_claims'][g])}; source-independent claims "
                       f"{_five_text(agg['n_source_independent'][g])}; training-closure overlap {_five_text(agg['closure_overlap'][g])}")
        for name, key in (("D by deriving rule (a claim derived by several rules counts under each)", "d_by_rule"),
                          ("D by polarity", "d_by_polarity")):
            out.append(f"{name}: " + ("; ".join(f"{k} {_five_text(v)}" for k, v in agg.get(key, {}).items()) or "no claim"))
        out.append("Contested atoms: " + ", ".join(f"{t} {_five_text(agg['contested_atoms'][t])}" for t in ("D|OC", "D|OR")))
        out.append("R4 ground instances: " + _five_text(agg.get("r4_instances", {})))
    cw = st["correct_wrong"]
    for g in ("OC", "OR", "D"):
        out.append(f"{g}: correct claims per world-fold {_five_text(cw[g]['correct'])}; wrong claims {_five_text(cw[g]['wrong'])}")
    sel = st["selection"]["acceptance"]
    out.append(f"Selection: {sel['n_eligible']} of {sel['n_valid']} valid worlds eligible, {sel['n_attempts']} attempts.")
    return out


def further_lines(data: ReportData, outcome: str) -> list:
    """After block 9, outcomes 3 and 4 only (2b-6 (a)): the section "Further descriptive analyses (§3.3)" with the remaining analyses of
    §3.3 in the order of §3.3 (the contested-atom diagnostic among them), then the "Interpretation" section. Outcome 2 prints none of
    this (its contested-atom diagnostic is in its descriptive report); an invalid run neither. Empty without a `Further` result."""
    f = data.further
    if f is None or outcome not in (SUPPORTED, NOT_SUPPORTED):
        return []
    out = [FURTHER_HEADING, f"Number of eligible worlds: {f.n}.", ""]
    out += ["Sensitivity arms E_min and E_max (T5; descriptive; no ordering of the arms is assumed)",
            f"Number of evaluable worlds: {f.sensitivity.n_evaluable}"]
    for arm in ("E_min", "E_max"):
        s = f.sensitivity.summaries[arm]
        out.append(f"{arm}: world value M_w {fmt_summary(s['M'])}")
        out.append(f"{arm}: ΔH2 = M_w(L) − M_w({arm}) {fmt_summary(s['dH2'])}")
        out.append(f"{arm}: ΔHeterogeneity = M_w(S) − M_w({arm}) "
                   + (fmt_summary(s["dHet"]) if s["dHet"] is not None else "withheld (the S arm is not available)"))
    out += ["", "Other arms (world value and component AUCs, summarized over worlds)"]
    for arm, name in (("IN", "in-sample learned arm"), ("TRUE", "true-reliability reference arm")):
        cell = f.other_arms[arm]
        if not cell["n_worlds"]:
            out.append(f"{name}: not available in this run.")
            continue
        out.append(f"{name}: {cell['n_worlds']} world(s)")
        for level, lname in (("macro", "world value"), ("OC", "OC"), ("OR", "OR"), ("D", "D")):
            out.append(_cell_line(f"  {lname}", cell[level]))
    out += ["", "Pooled AUC of the L arm only (all claims of a fold in one set; mean of the four folds per world; no confirmatory "
                "evidence of cross-component ordering)", _cell_line("pooled AUC", f.pooled)]
    out += [""] + _subset_block("Source-path-sensitive subset (s_all1 differs from s_class; the same mask in every arm; arms L, S, E, IN, TRUE)",
                                f.source_path)
    out += [""] + _subset_block("Assignment-sensitive subset (max over the 16 permutations of L's degrees exceeds the min; ε = 0; one mask per world-fold, the same in every arm; arms L, S, E, IN, TRUE)",
                                f.assignment, None if f.assignment is not None else "withheld (the S arm is not available)")
    out += [""] + contested_block(data)
    ff = f.five_five
    st = ff.stat
    out += ["", "≥ 5/≥ 5 sensitivity (a descriptive size; no p-value, no critical value, no decision, no bootstrap interval)",
            f"Worlds remaining: {ff.n_remaining} of {ff.n_planned}; removed {ff.n_removed}.",
            "Removals by component and fold (worlds failing the condition in that cell): "
            + ", ".join(f"{g} fold {fold} {n}" for (fold, g), n in sorted(ff.removals.items(), key=lambda kv: (kv[0][1], kv[0][0])))]
    if st.n == 0:
        out.append("N = 0: the mean, s_M and t are not computable.")
    elif st.n == 1:
        out.append(f"N = 1: M = {fmt_auc(st.mean)}; s_M and t are not computable.")
    else:
        out.append(f"N = {st.n}: M = {fmt_auc(st.mean)}, s_M = {st.sd:.3f}, t = {fmt_t(st.t, st.n, st.degenerate)}")
    out.append(subset_zero_variance_line(f.five_five_values))
    sub = f.subset
    out.append("The descriptive analyses on the subset (mean, SD, median, Q1–Q3 and the H2 decomposition only):")
    out += [f"  component AUC {g}: {fmt_summary(sub['components'][g])}" for g in ("OC", "OR", "D")]
    if sub["h3"] is not None:
        out.append("  Δ_H3,w on the subset: " + fmt_summary(sub["h3"].summaries["macro"]))
    h2m = sub["h2"].summaries["macro"]
    for key, name in (("H2", "ΔH2"), ("H3", "ΔH3"), ("Het", "ΔHeterogeneity")):
        if key in h2m:
            out.append(f"  {name} on the subset: " + fmt_summary(h2m[key]))
    out += [""] + _subset_block("Safety-wall sensitivity (both polarities of every target atom of the training S-12 closure removed; the same mask "
                                "in every arm; arms L, S, E, IN, TRUE)", f.safety_wall)
    out += [""] + _t2_lines(data)
    out += [""] + _structure_lines(data)
    out += ["", *interpretation_lines(data)]
    return out


def _verdict_lines(outcome: str, data: ReportData, h3_lines, h2_lines) -> list:
    h1 = data.h1
    template = SUPPORTED_SENTENCE if outcome == SUPPORTED else NOT_SUPPORTED_SENTENCE
    out = [_render(template, a=fmt_auc(h1.mean), N=h1.n, **{"N−1": h1.df}, t=fmt_t(h1.t, h1.n, h1.degenerate), p=p_clause(h1.p),
                   b=fmt_auc(data.lower_bound))]
    out.append(zero_variance_line(h1.degenerate))
    out += ["", "H1 scope", *SCOPE_TEXT, "", "Expected result", *EXPECTED_TEXT, "", "Component AUCs"]
    out += _components(data, h1.n)
    out += _low_components(data)
    out += ["", "Mirror identity", MIRROR_TEXT]
    if data.discordant:
        out += ["", "Bootstrap discordance", DISCORDANCE_TEXT]
    if h3_lines:
        out += ["", *h3_lines]  # block 6 (H3, descriptive): filled by a later phase
    if h2_lines:
        out += ["", *h2_lines]  # block 7 (H2, descriptive): filled by a later phase
    out += ["", "HB", HB_TEXT, "", "Limitations", *LIMITATIONS_TEXT]
    return out


def _not_enough_lines(data: ReportData, h3_lines, h2_lines, contested_lines) -> list:
    out = [_render(NOT_ENOUGH_SENTENCE, n_e=data.n_eligible, M=data.n_attempts, N=data.n_required)]
    out.append(f"Attempts: {data.n_attempts} of at most {data.max_attempts}; eligible: {data.n_eligible}; eligibility rate: "
               f"{fmt_rate(Fraction(data.n_eligible, data.n_attempts)) if data.n_attempts else 'not computable'}.")
    c = data.counts
    out.append(f"Rejection reasons: generation failures {c.get('generation_failed', 0)}; validity rejections "
               f"{c.get('invalid', 0)}; ineligible worlds {c.get('ineligible', 0)}.")
    if data.validity_reasons:
        out.append("Validity rejections by reason: " + ", ".join(f"{k} {v}" for k, v in sorted(data.validity_reasons.items())) + ".")
    if data.ineligible_components:
        out.append("Ineligible worlds that failed in a component: "
                   + ", ".join(f"{g} {data.ineligible_components.get(g, 0)}" for g in ("OC", "OR", "D")) + ".")
    out += ["", CONDITIONAL_SENTENCE, "", "Descriptive report on the eligible worlds obtained"]
    out += _components(data, data.n_eligible)
    if data.mirror_status == "PASS":
        out.append("Mirror identity (AUCs only; no t-statistic): verified.")
    elif data.mirror_status == "NOT_EVALUABLE":
        out.append("Mirror identity: not evaluable (no eligible world).")
    for block in (h3_lines, h2_lines, contested_lines):
        if block:
            out += ["", *block]  # H3, H2 and the R1-15 diagnostic: filled by a later phase
    out += ["", SCOPE_HEADING_PARTIAL, *SCOPE_TEXT, "", "HB", HB_TEXT, "", "Limitations", *LIMITATIONS_TEXT]
    return out


def _invalid_lines(data: ReportData) -> list:
    failure = data.failure
    code, stage = (failure.code, failure.stage) if failure is not None else data.invalid[0]
    attempt = None if failure is None else failure.attempt
    fold = None if failure is None else failure.fold
    na = "not applicable"
    stopped = code.startswith("CRASH_") or code == "INTERRUPT"
    out = [_render(STOPPED_SENTENCE if stopped else INVALID_SENTENCE, code=code, stage=stage)]
    out.append(f"Failed check: {code}; stage: {stage}; attempt: {na if attempt is None else attempt}; "
               f"fold: {na if fold is None else fold}.")
    c = data.counters or {}
    out.append(f"Attempts made: {fmt_count(c.get('attempts'))}.")
    out.append(f"Generation failures: {fmt_count(c.get('generation_failures'))}.")
    out.append(f"Validity rejections: {fmt_count(c.get('validity_rejections'))}.")
    out.append(f"Ineligible worlds: {fmt_count(c.get('ineligible'))}.")
    out.append(f"Eligible worlds: {fmt_count(c.get('eligible'))}.")
    if attempt is not None and failure.stage == f"attempt {attempt}":
        out.append(f"Eligibility of attempt {attempt}: {NOT_EVALUATED}.")  # its F1-F4 failed before any label was read
    out.append("Run-validity status: invalid.")
    return out


def _tail(data: ReportData, outcome: str) -> list:
    """`further_lines`, or the one notice in its place if the further analyses were not computed or cannot be formatted (K1 (a); an
    Exception only, never a BaseException). The type of a formatting error is recorded in `data.further_error`."""
    if data.further is None or outcome not in (SUPPORTED, NOT_SUPPORTED):
        return []
    error = data.further_error or getattr(data.further, "error", None)
    if error is None:
        try:
            return further_lines(data, outcome)
        except Exception as exc:  # noqa: BLE001  the section is withheld, the verdict stands
            error = type(exc).__name__
    data.further_error = error
    return [_render(FURTHER_WITHHELD_NOTICE, **{"exception type": error})]


def lines(outcome: str, data: ReportData, h3_lines=None, h2_lines=None, contested_lines=None, further_lines_=None) -> list:
    """The report of `outcome` (one of the four of `confirm.verdict`) as a list of lines. `h3_lines` and `h2_lines` (blocks 6 and 7), the
    contested-atom lines of the partial-sample report and `further_lines_` (the section of the further descriptive analyses, printed
    after the limitations block) are built from `data` when they are None; explicit lines, even empty ones, count as given."""
    if outcome in (SUPPORTED, NOT_SUPPORTED) or (outcome == NOT_ENOUGH and data.n_eligible >= 1):
        # blocks 6 and 7 and the further analyses must be there: a missing result is an error, never a silent omission (the H3 block
        # of a run whose F6 failed is present as a withheld block; with F6 failed the H3 data and the S-dependent H2 data may be
        # absent, ΔH2 may not)
        if h3_lines is None and data.h3 is None and data.f6_ok is not False:
            raise ValueError("block 6 (H3) is missing: the report has no H3 result")
        if h2_lines is None and data.h2 is None:
            raise ValueError("block 7 (H2) is missing: the report has no H2 result")
        if further_lines_ is None and data.further is None:
            raise ValueError("the further descriptive analyses are missing: the report has no such result")
    if h3_lines is None:
        h3_lines = h3_block(data)
    if h2_lines is None:
        h2_lines = h2_block(data)
    if contested_lines is None:
        contested_lines = contested_block(data) if outcome == NOT_ENOUGH else []
    if outcome == INVALID:
        return _invalid_lines(data)
    if outcome == NOT_ENOUGH:
        out = _not_enough_lines(data, h3_lines, h2_lines, contested_lines)
    elif outcome in (SUPPORTED, NOT_SUPPORTED):
        out = _verdict_lines(outcome, data, h3_lines, h2_lines)
    else:
        raise ValueError("unknown outcome")
    tail = _tail(data, outcome) if further_lines_ is None else list(further_lines_)
    return [FIRST_LINE, "", *out] + (["", *tail] if tail else [])
