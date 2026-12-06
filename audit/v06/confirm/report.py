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
              the fixed sentence, then blocks 1 to 5, 6, 7, 8 and 9 of section 4 in that order.
Blocks 6 (H3) and 7 (H2) and the R1-15 diagnostic of the partial-sample report are filled by a later phase through the
`h3_lines`, `h2_lines` and `contested_lines` arguments; here they print nothing unless lines are given.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from fractions import Fraction

from audit.v06.confirm.verdict import INVALID, NOT_ENOUGH, NOT_SUPPORTED, SUPPORTED

__all__ = ["DEGENERATE_NOTE", "NOT_EVALUATED", "ReportData", "fmt_auc", "fmt_count", "fmt_p", "fmt_rate", "fmt_summary", "fmt_t",
           "lines", "p_clause", "subset_zero_variance_line", "zero_variance_line"]

# ------------------------------------------------------------------------------------------------ the fixed texts
SCOPE_TEXT = (
    "Under the prespecified synthetic world-generating distribution and evaluation protocol, v0.6 tests confirmatorily the "
    "ordinal discrimination of the L arm's final system scores within the OC/OR/D components, through whether the equal-weight "
    "macro-AUC exceeds the chance reference of 0.50.",
    "This result does not by itself show that the ordinal discrimination comes from the learned source degrees, that the source "
    "degrees add a contribution over the architecture, or that the correct source assignment is superior to a random assignment.",
    "H1 is not independent confirmatory evidence that the learned source degrees carry source-specific accuracy information. Nor "
    "does it test the cross-layer OC–OR–D ordering or global ordinal monotonicity over all claims.",
    "Because of H3's descriptive status in v0.6, the H1 result will not be interpreted as a source-specific learning contribution.",
)

EXPECTED_TEXT = (
    "On the basis of the previously known v0.5 results and the present architectural considerations, rejection of H1 may be "
    "expected. Such an outcome would support the ordinal discriminative ability of the learned system's final scores, but would "
    "not answer the main forward-looking scientific claim of A-7(b): whether learned source-specific reliability degrees carry "
    "accuracy information beyond the architecture and structural reporting opportunities. v0.6 cannot test that claim "
    "confirmatorily; H3 is descriptive following the K0 diagnosis in plasmode run 3 and will be reported descriptively "
    "regardless of H1's result.",
    "H1 nevertheless remains the prespecified and only confirmatory test. If H1 is not rejected, this would be a meaningful "
    "finding against the expected ordinal discrimination of the present system and would warrant reassessment of the current "
    "ordinal-validity expectation. Non-rejection alone, however, does not establish that ordinal validity is absent.",
    "The expectation concerning H1 reflects information already known from v0.5 and the present architecture. It does not "
    "constitute knowledge of the v0.6 result or justify subsequent design adaptation.",
)

INVALID_SENTENCE = "No verdict: the prespecified validity check ⟨code⟩ failed at ⟨stage⟩."
NOT_ENOUGH_SENTENCE = "Not enough eligible worlds: ⟨n_e⟩ of ⟨M⟩ attempts were eligible, ⟨N⟩ required; no verdict on H1."
CONDITIONAL_SENTENCE = ("Descriptive estimates are conditional on the eligible worlds obtained within the prespecified "
                        "generation-attempt limit.")
SUPPORTED_SENTENCE = (
    "H1 is supported: the equal-weight macro-AUC of the learned system's final scores exceeds the chance reference 0.50 (mean "
    "⟨a⟩ over ⟨N⟩ eligible worlds; one-sided one-sample t-test, t(⟨N−1⟩) = ⟨t⟩, p = ⟨p⟩, α = 0.05; one-sided 95% bootstrap "
    "lower bound ⟨b⟩). Within the OC/OR/D components the system scores showed ordinal discrimination between reference-correct "
    "and reference-incorrect claims. This does not show that the discrimination comes from the learned source degrees."
)
NOT_SUPPORTED_SENTENCE = (
    "H1 is not supported: mean ⟨a⟩ over ⟨N⟩ eligible worlds; t(⟨N−1⟩) = ⟨t⟩, p = ⟨p⟩; bootstrap lower bound ⟨b⟩. This is a "
    "meaningful finding against the expected ordinal discrimination of the present system and calls for reassessing the current "
    "ordinal-validity expectation; non-rejection alone does not show that ordinal discrimination is absent."
)
SCOPE_HEADING_PARTIAL = "**Prespecified H1 scope (not evaluated in this run)**"
COMPONENT_NOTE = "H1 does not require each component to exceed 0.50."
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
    "system. The decoder was given the true rules. They say nothing about natural-language input or about calibration.",
    "The estimator's conflict handling, like the decoder's, is supplied with the true rules. There is one world generator (D4); "
    "the worlds and the system come from one model family. Unseen sources are not tested (D3), and no open-world "
    "generalization is evaluated. Class evidence is a shared context: OC is not held out and is scored in every evaluation "
    "pass. Cross-fold logical dependence is limited, not removed; the safety wall addresses only the direct training-closure "
    "overlap. The estimand depends on the eligibility rule (D2.4), the four-fold atom-cluster design (F = 4), and the "
    "generation settings (m = 4, ω = 1). H1 is within-component: it does not test cross-component ordering or isolate the "
    "contribution of the learned source degrees. H3 is descriptive and is reported independently of H1. In Run 3's simulated "
    "plasmode experiments, the historical sequential rejection rule (R1 ∩ R3), requiring H1 rejection followed by H3 rejection, "
    "was met in 763 of 2,000 opportunity-conditional (κ = 0) K0 experiments (38.15%) at N = 30. This is a diagnostic of that "
    "historical sequential rule under K0; it is neither the full H3 null nor an estimate of the nominal type-I error, and it is "
    "not an inferential result for the current descriptive H3 analysis. It is not subtracted from or used to correct the H3 "
    "contrast. It indicates that opportunity and coverage information can produce an apparent matched within-pair L–S "
    "difference even at κ = 0 under this diagnostic setup. The secondary T-2 analysis is in-sample and provides no evidence "
    "about unseen data.",
)
DEGENERATE_NOTE = "all world values equal"


# ------------------------------------------------------------------------------------------------------ formatting
def fmt_auc(x) -> str:
    """Three decimals (an AUC, a mean, a bootstrap bound)."""
    return f"{float(x):.3f}"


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


def _verdict_lines(outcome: str, data: ReportData, h3_lines, h2_lines) -> list:
    h1 = data.h1
    template = SUPPORTED_SENTENCE if outcome == SUPPORTED else NOT_SUPPORTED_SENTENCE
    out = [_render(template, a=fmt_auc(h1.mean), N=h1.n, **{"N−1": h1.df}, t=fmt_t(h1.t, h1.n, h1.degenerate), p=p_clause(h1.p),
                   b=fmt_auc(data.lower_bound))]
    out.append(zero_variance_line(h1.degenerate))
    out += ["", "H1 scope", *SCOPE_TEXT, "", "Expected result", *EXPECTED_TEXT, "", "Component AUCs"]
    out += _components(data, h1.n)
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
    out = [_render(INVALID_SENTENCE, code=code, stage=stage)]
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


def lines(outcome: str, data: ReportData, h3_lines=(), h2_lines=(), contested_lines=()) -> list:
    """The report of `outcome` (one of the four of `confirm.verdict`) as a list of lines."""
    if outcome == INVALID:
        return _invalid_lines(data)
    if outcome == NOT_ENOUGH:
        return _not_enough_lines(data, h3_lines, h2_lines, contested_lines)
    if outcome in (SUPPORTED, NOT_SUPPORTED):
        return _verdict_lines(outcome, data, h3_lines, h2_lines)
    raise ValueError("unknown outcome")
