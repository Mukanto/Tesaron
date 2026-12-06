# Tesaron v0.6 plan: decomposing reading (b) of A-7

Status: plan, 2026-11-30. This is not a pre-registration.
- The author's decisions D1 to D6 and the development redaction boundary are recorded (§5, §6, §7).
- **Blind review 1** (Independent, `tesaron_v06_plan_review1`): 1 blocking, 9 major, 7 minor findings, all verified
  by the designer. All are now addressed in this plan:
  - by the author's decisions: R1-1 (revised D6: H1 → H3, H2 descriptive), R1-2, R1-4, R1-5, R1-6, R1-7, R1-8, R1-12,
    R1-14, R1-17;
  - by the designer's corrections and proposals, which come to the author before the freeze: R1-3, R1-9, R1-10,
    R1-11, R1-13, R1-15, R1-16.
  - Earlier text that a decision replaced is struck through, not deleted.
- **Next:** the development tools (three runners, §7), the structural study (density m*, §5 D4), the plasmode, then
  the pre-registration draft and its own blind review.
- No performance metric of this plan is computed on any world before the v0.6 freeze (§7).
- The author (Hazar Şimşek) makes the theory decisions. The designer (Claude) writes the plan and marks its own
  proposals and notes as such.

**Principle (author):** do not search for parameters that make T-2 pass; test what the degrees actually report.

## 1. What v0.5 left open

v0.5 tested reading (b) as T-2 ([`REPORT_v0.5.md`](../../REPORT_v0.5.md)).
- **The hypothesis:** an ordering, not a calibration. Statements of higher degree are not less often correct.
- **The rule:**
  - three bands of statements by degree, per world;
  - a world holds if the error share does not rise by more than 1/20 from one band to the next;
  - a one-sided Wilson lower bound over 50 worlds must reach at least 0.80, so 45 holding worlds are needed.

| Finding | Value | What it suggests (author) |
|---|---|---|
| T-2, learned degrees | 40 of 50 worlds hold; not demonstrated | the three-band ordering criterion was not met |
| arm S, learned degrees shuffled among the sources | 32.30 holding worlds expected, 40 observed (one-sided p = 0.0158) | the learned degrees may carry source-specific signal |
| the 10 failing worlds | in 8 the middle band has more errors than the lowest band, by more than 1/20; in 2 the highest has more errors than the middle; in all 10 the highest band has fewer errors than the lowest | errors are not spread evenly |
| concentration of errors | in each failing world one tie group (one degree) carries 40% to 90% of the wrong statements of the broken band (the designer's range; the post-run audit wrote 40% to 78%, REPORT_v0.5 §9, B2); 71% of all wrong statements are derived (4601 of 6512; "derived" is v0.5's label, S-14: degree above the atom's own unit degrees on both channels; it is not v0.6's D stratum) | derivations and tied error clusters need study; more worlds alone may not help |
| reference arm R, true reliabilities | 49 of 50 hold | what given degrees achieve |

- **The author's reading:** v0.5 is neither a failed project nor a demonstrated hypothesis. It shows that the research
  question needs a sharper definition.
- **Not usable as parameters:** the post-run audit found that, on development worlds, the rule is met at m = 5
  (47 of 50) or with two bands (49 of 50). These are post hoc analyses made after the result. v0.6 does not adopt
  them as parameters.

## 2. Three questions inside reading (b) (author, 2026-11-30)

| Id | Question | Place in v0.6 |
|---|---|---|
| B1 | **Ordinal validity:** are statements of higher degree systematically more often correct than statements of lower degree? | the first test |
| B2 | **Calibration:** when the system gives degree 0.80, are about 80% of those statements correct? | separate research, not in v0.6 |
| B3 | **Learned contribution:** does the ordering come from the source degrees Tesaron learns, or from the architecture (max, min, class typicalities)? | the critical control of the first test |

How these map onto v0.5:
- v0.5 tested one operational form of B1.
- It described B3 only through arm S, without a verdict.
- It did not test B2.

Designer's notes:
- **B1's wording is stronger than T-2.** T-2 was a non-inferiority claim: by v0.5 decision 8, a flat error profile
  satisfies it. "Systematically more often correct" is a superiority claim, and a flat profile does not satisfy it.
  The author settled this in decision D1 (§6): superiority is primary, and the v0.5-compatible T-2 is secondary.
- **B2 needs a theory decision first.** In `SPEC.md` a membership degree is never a probability, and v0.5 decision 2
  excluded calibration. B2 would require a probabilistic meaning for the degrees.

## 3. Goal of v0.6 (author)

> Do Tesaron's degrees carry information about the correctness of statements beyond the ordering that the architecture
> itself produces?

## 4. Arms

- **Origin.** The author proposed the arms. Decisions D1, D3 and D6 then fixed how they are used.
- **Held-out evaluation.** Cross-fitting (D3) is not a separate arm. It is how the learned, equal and shuffled arms are
  evaluated: degrees are learned on one fold and every arm is scored on the other fold's claims.
- **Names.** Named arms replace letters, because v0.5 already used C and D for other arms.

| Arm | System | Role | v0.5 counterpart |
|---|---|---|---|
| learned (cross-fitted) | source degrees learned from consistency with the rules (S-12) on the training fold, applied to the evaluation fold | the main system; H1 and H3 (confirmatory), H2 (descriptive) | the learned system (then in-sample) |
| equal | every source at one common degree c (rule below) | homogeneous-degree control; H2, descriptive (revised D6) | considered and dropped (see below) |
| shuffled | the cross-fitted learned degrees permuted among the sources, P permutations | source-specific learning; H3 | arm S |
| true | the sources' true reliabilities | reference performance, descriptive | arm R (given system) |
| in-sample learned | degrees learned on the evaluation fold itself, as in v0.5 | the effect of in-sample blame, descriptive | the learned system |

Designer's notes on the arms:
- **equal:**
  - v0.5 dropped this arm because, with every source at one degree, almost all relation statements fall into one tie
    group and one band. T-2 was then undefined on all 10 development worlds of the smoke test (truth-free). A
    tie-aware AUC (§5) is defined in this case.
  - The common degree c is not neutral. A derived claim's degree is the min of its premises' degrees, so c decides how
    relation claims tie with the class typicalities. Under v0.5's emission threshold it also decided which relation
    statements exist; D2.3 removes that role (see below).
  - **Not the architecture without learning (blind review 1, R1-1).** With one common degree, every relation unit
    gets c whatever its number of reporters, so the max over agreeing reporters (one of the three architectural
    mechanisms of v0.5 review 1, R1-1) orders nothing. Any non-constant degree vector, learned or not, turns agreement
    into an ordering of relation claims. The author therefore renamed the arm a homogeneous-degree control and made H2
    descriptive (revised D6).
  - **The rule for c (author, 2026-11-30).** In each cross-fitting pass, c is the median of the source reliability
    estimates learned on that pass's training fold. Every source of the equal arm gets this value. The smallest and the
    largest training-fold estimates are used in complementary descriptive sensitivity analyses; they cannot change the
    definition of c or any confirmatory result.
- **cross-fitting (D3 below):**
  - **Terms (author, 2026-11-30):** cross-validation and held-out evaluation are not the same thing. Cross-fitting
    combines them.
  - **Leakage rule (author):**
    - Sources may be shared between the training and evaluation parts. This is a deliberate choice: the question is
      how the system judges future reports of known sources.
    - The same report, or statements derived from it, must never fall on both sides. That would be data leakage.
    - **Blind review 1 (R1-2):** the atom-cluster split meets this rule for reports, not for derived statements. The
      training fold's closure can derive facts on atoms that the evaluation fold scores. The author accepted this as a
      limitation and added a real-pipeline null family and a safety-wall sensitivity (D3, "Cross-fold dependence").
  - **Purpose:** in v0.5 the same reports set the source degrees and were then scored (in-sample blame,
    `PREREG_v0.5.md` §2). On development worlds 930000–930019, a median of 15.5 observed statements per world had an
    implicated report on their own side: about 4% of all statements and about 10% of the observed relation statements
    (v0.5 review 1, R1-2). Cross-fitting separates two things: "the system doubts a report that
    conflicts" (local) and "the system has learned which sources are reliable" (transferable).
  - **Settled by D3:** the unit of the split (ground-atom clusters, two folds) and class evidence (shared). The report
    density m is one world parameter, chosen by a structural rule computed on the training folds (D4, as revised after
    blind review 1, R1-7).
- **Which statements are scored.** With v0.5's emission threshold, an arm would change which statements exist, not
  only their order. D2.3 settles this: every arm is scored on a common claim universe built without the threshold.
- **The common degree of the equal arm under D2.3.** Scores are unthresholded, so c no longer decides which claims
  exist. It still decides how relation claims tie with the class typicalities through min; it is fixed by the author's
  truth-free rule above.

## 5. Measurement

**Primary hypothesis (author, decision D1, 2026-11-30).** ~~The learned degrees carry information about the
correctness of statements beyond a random ordering.~~
- **Revised wording (author, 2026-12-01, after plasmode run 3, option (a)):** "Do the learned system's final scores
  distinguish ordinally, within the OC/OR/D components, reference-correct from reference-incorrect claims?" The
  wording "Do the learned degrees carry accuracy information?" is not used for H1 (see "Scope and interpretation limit of H1", in "What H1 and H3 test").
- **Scope of D1 as bounded after blind review 1 (author, R1-6, 2026-11-30):** "A-7(b) investigates, under the
  prespecified synthetic world distribution and evaluation protocol, the within-component ordinal discrimination of
  the learned system's scores, and the additional contribution of the correct assignment of source degrees over random
  assignment."
- The claim that the learned degrees carry information rests mainly on H3, not on H1. H1 alone does not establish a
  source-specific learning contribution (see "What H1 and H3 test", after D6).
  - **Status after plasmode run 3 (author, 2026-12-01):** H3 is descriptive and H1 the only confirmatory hypothesis
    (see "Decided (author, 2026-12-01, after run 3's K0 diagnosis)"); H1's scope wording decided the same day
    (see "Scope and interpretation limit of H1", in "What H1 and H3 test").
- H0: AUC ≤ 0.50. H1: AUC > 0.50. The AUC is tie-aware: a tie counts 0.5.
- The primary analysis uses held-out data. Degrees are learned on one part of the data and evaluated on another (D3).
- The uncertainty estimate accounts for the dependence between statements, between sources and between worlds.
- **Secondary:** the v0.5-compatible T-2 criterion (three bands, non-inferiority) is reported for comparability with
  v0.5. It does not replace the primary AUC hypothesis and does not take precedence over it. (Defined after blind review 1, R1-8: "The secondary T-2 analyses", after D6.)
- **Also reported:** the effect size, confidence intervals and performance in the separate evaluation strata (for
  example observed and derived statements).

Designer's note on D1:
- **What H1 compares against.** H1 compares against a random ordering (0.50), not against the ordering the
  architecture produces without learning.
- **Why this matters.** The goal of v0.6 (§3) is "beyond the architecture".
  - v0.5's first blind review found that the architecture alone orders correctness (R1-1: max over agreeing
    reporters, min, class typicality).
  - The v0.5 report's pooled band errors (0.507, 0.367, 0.179 from the lowest to the highest band) already show that
    correct statements gather at higher degrees.
  - So H1 is likely to hold also for an arm without learning.
- **Consequence.** Whether the architecture contrast enters the verdict therefore decides whether v0.6 can answer its
  goal (decision D6). Blind review 1 (R1-1) showed that learned against equal is not that contrast; the revised D6
  answers the goal with H3.

**Confirmatory framework (author, decision D6 revised after blind review 1, 2026-11-30): H1 → H3; H2 descriptive.**
The first version of D6 (2026-11-30) was a fixed sequence H1 → H2 → H3 with H2 confirmatory. Blind review 1 (R1-1)
found that the equal arm switches off the max over agreeing reporters, so H2 contains a heterogeneity term that needs
no learning, depends on c, and gated H3. The author revised D6:

| Step | Hypothesis | H0 | H1 | Comparison |
|---|---|---|---|---|
| H1 | ordinal validity | E[AUC_L] ≤ 0.50 | E[AUC_L] > 0.50 | against a random ordering |
| H3 | source-specific learning | E[AUC_L − AUC_S] ≤ 0 | E[AUC_L − AUC_S] > 0 | paired, on the same synthetic worlds, accounting for the randomness of the shuffling |

- **Revised (author, 2026-12-01, after plasmode run 3's K0 diagnosis):** H1 is the only confirmatory hypothesis; H3,
  the matched within-pair L–S comparison, is descriptive, with no p-value or rejection decision (see "Decided (author, 2026-12-01, after run 3's K0 diagnosis)"). The
  procedure below is kept as the record of the earlier framework.
- **Procedure:**
  - H1 is tested first. H3 is tested only if H1 is rejected.
  - Both tests use the pre-specified one-sided level α = 0.05.
  - The fixed sequence controls the family-wise type-I error rate.
- **H2, the equal-degree comparison, is descriptive.** It is not a confirmatory step and gates nothing. For every
  world and every evaluation component, the following are reported:
  - ΔH2 = AUC_L − AUC_E;
  - ΔH3 = AUC_L − AUC_S;
  - ΔHeterogeneity = AUC_S − AUC_E;
  - with the exact identity ΔH2 = ΔH3 + ΔHeterogeneity.
- **Reading of ΔHeterogeneity.** It is the contribution of degree heterogeneity under random source assignment and max
  aggregation. It is not read as a pure architectural effect, nor as learned source-specific information.
- **The research claim** of source-specific learning is evaluated through H3, not through H2.
- **Results:** each confirmatory hypothesis gets its own result. Descriptive estimates and confidence intervals are
  reported even where the sequence stops.
- **The true-reliability arm** stays a reference benchmark, outside the confirmatory sequence.
- **Names.** The hypothesis labels H1, H2, H3 are kept, so that H2 keeps its meaning as the equal-degree comparison.

**What H1 and H3 test (author, after blind review 1, R1-6, 2026-11-30).**
- **H1.** The learned system's scores distinguish correct from incorrect claims better than chance within each
  predefined component. This discrimination is summarized by the macro-AUC, which gives the components equal weight.
  - H1 does not require each of OC, OR and D to exceed 0.50 on its own. It requires the equal-weight mean of the three
    component AUCs to exceed 0.50. The protocol states this distinction explicitly.
  - The equal component weights and the world as the statistical unit are kept.
  - In short: do the learned system's end-to-end scores carry an ordinal discrimination signal?
  - **Scope and interpretation limit of H1 (author, 2026-12-01, after plasmode run 3, option (a); the author's text,
    translated; to be carried into the preregistration):**
    - "Under the prespecified synthetic world-generating distribution and evaluation protocol, v0.6 tests
      confirmatorily the ordinal discrimination of the L arm's final system scores within the OC/OR/D components,
      through whether the equal-weight macro-AUC exceeds the chance reference of 0.50.
    - This result does not by itself show that the ordinal discrimination comes from the learned source degrees, that
      the source degrees add a contribution over the architecture, or that the correct source assignment is superior
      to a random assignment.
    - H1 is not independent confirmatory evidence that the learned source degrees carry source-specific accuracy
      information. Nor does it test the cross-layer OC–OR–D ordering or global ordinal monotonicity over all claims.
    - Because of H3's descriptive status in v0.6, the H1 result will not be interpreted as a source-specific learning
      contribution."
    - **Precision (author):** H1 tests the chance reference AUC = 0.50, not a separate control arm. It measures the L
      arm's final scores, the tie-aware AUC within OC, OR and D separately, their equal-weight macro mean, and the
      expectation over independent synthetic worlds: the system's ordinal discrimination, without isolating the
      contribution of the source degrees.
    - **Three claims kept apart (author):** are the final system scores related to correctness? yes, that is the claim
      H1 tests; does the relation come from the learned source degrees? H1 does not show it; do the source degrees add
      a contribution over the architecture? H1 does not show it. The last two were H3's research field, which v0.6
      cannot answer confirmatorily because of run 3's K0 result.
    - **Results wording (author):** if H1 is rejected, "the system scores showed ordinal discrimination" may be said;
      "source-reliability learning succeeded" may not.
    - **v0.5 (author):** the band-error sequence 0.507 → 0.367 → 0.179 is a previously known sign that the architecture
      and inference structure can already produce ordinal discrimination; it is recorded as expectation and design
      history and does not prove the new H1 macro-AUC result, which must come from the new independent world-level
      experiment (consistent with R1-7 below). HB's pooled 0.0546 is kept separate from this scope statement; with no
      prespecified threshold, no new decision rule is derived from it.
    - Author's verdict: "TESARON v0.6 can confirm the ordinal discrimination of the final system scores. It cannot
      confirm how much of that discrimination comes from the learned source degrees."
- **H3.** Does assigning the learned source degrees to the right sources improve the ranking, compared with a random
  assignment of the same degrees?
- **Cross-component ordering is not tested by H1.** The macro-AUC never compares a claim of one component with a claim
  of another. B1 as worded concerns all statements; H1 answers it within components, on average over pairs, and not as
  monotonicity.
- **Boundary.** These definitions make H1's claim honest. They do not strengthen generalization beyond the synthetic
  world distribution, on which the estimand is conditional.
- **What H1's result carries (author, after blind review 1, R1-7, 2026-11-30).** Fixed sentence: ~~"On the basis of
  v0.5's results and the present architectural reasons, the alternative hypothesis of H1 is expected to be supported
  (H0 rejected). Such a result will not provide as much new information as H3 for the main forward-looking scientific
  claim of A-7(b). H1 nevertheless remains the prespecified confirmatory test and the gate of H3. If H1 is not
  supported, that will be a meaningful finding that questions the present assumption of ordinal validity."~~
  - **Replaced (author, 2026-12-01, after plasmode run 3, option (a) with the author's corrected text):** the old
    sentence called H1 the gate of H3 and explained H1's contribution by comparison with H3; both are void now that H3
    is descriptive. The author also corrected the last sentence so that a non-rejection is not presented as evidence
    that ordinal validity is false. New fixed text (the author also gave a Turkish version, recorded in the wiki
    decision register):
    - "On the basis of the previously known v0.5 results and the present architectural considerations, rejection of H1
      may be expected. Such an outcome would support the ordinal discriminative ability of the learned system's final
      scores, but would not answer the main forward-looking scientific claim of A-7(b): whether learned source-specific
      reliability degrees carry accuracy information beyond the architecture and structural reporting opportunities.
      v0.6 cannot test that claim confirmatorily; H3 is descriptive following the K0 diagnosis in plasmode run 3 and
      will be reported descriptively regardless of H1's result.
    - H1 nevertheless remains the prespecified and only confirmatory test. If H1 is not rejected, this would be a
      meaningful finding against the expected ordinal discrimination of the present system and would warrant
      reassessment of the current ordinal-validity expectation. Non-rejection alone, however, does not establish that
      ordinal validity is absent.
    - The expectation concerning H1 reflects information already known from v0.5 and the present architecture. It
      does not constitute knowledge of the v0.6 result or justify subsequent design adaptation."
    - Three distinctions it makes permanent (author): the expectation (stated openly in the design history); the
      confirmatory scope (H1 tests only the final scores' ordinal discrimination, not source-specific learning); H3
      reported independently of H1 (no gate relation).
  - Expecting H1's result is not knowing it. v0.5 and v0.6 differ in their estimands and data flows, so v0.5's
    evidence is not identified with a v0.6 result.

**Secondary analyses added after blind review 1 (author, R1-6, 2026-11-30).** Both are descriptive.
- **The cross-component (pooled) AUC.**
  - For world w and evaluation pass p: AUC_pooled,w,p = AUC(OC_w,p ∪ OR_w,p ∪ D_w,p), all claims of the pass in one
    set.
  - The two passes' values are averaged per world; the world-level values are summarized descriptively over worlds.
  - It measures another estimand than the macro-AUC: it judges all correct–wrong pairs together, so orderings across
    components enter the comparison.
  - It is not the exact counterpart of B1's monotonicity claim. It measures the global ranking of correct and wrong
    claims; it does not by itself guarantee that higher score bands have systematically higher correctness rates. The
    T-2 band analysis is kept separately for that.
  - Claim counts and the distribution of correct–wrong pairs give it a natural weighting: a large component weighs more
    than a small one. The result is presented as a "global ranking", never as an equal-component-weight result.
  - It differs from the pooled AUC of D2.1, which pools the pairs of all worlds together.
- **H3 repeated on the source-path-sensitive subset.**
  - s_all1(f): the score with every source degree set to 1, class and relation evidence kept together.
  - s_class(f): the score from the shared PCM class evidence alone, under the same rules and inference settings.
  - A claim with s_all1(f) ≠ s_class(f) is **source-path-sensitive**. This shows that source paths can affect the score
    under unit source degrees. It does not by itself show that the learned source degrees change the actual score, so
    the term is "source-path-sensitive", not "sensitive to source degrees".
  - The subset is built without seeing truth labels, and the same mask is used in the L, S and E arms.
  - The analysis stays descriptive; it is not presented as a new confirmatory test of H3.
  - **Undefined components.** About 95% of OC claims are source-independent, so the source-path-sensitive OC subset
    may lack correct or wrong claims, and its AUC may be undefined. Following D2.2:
    - the OC, OR and D AUCs are reported separately;
    - an undefined component AUC is stated explicitly;
    - an undefined component is never dropped silently to compute a new macro-AUC;
    - where needed, the OR and D results are given as separate descriptive outputs, never as the same estimand as the
      original macro-AUC.
- **The second mask: assignment-sensitive claims (author, follow-up to R1-6, 2026-11-30).**
  - **Why a second mask.** Every relation-headed rule (R2, R3, R4, R5) has a relation premise, so every relation claim
    has s_class = 0 < s_all1 and is source-path-sensitive. In D, the first mask therefore does not isolate the effect of
    assigning the source degrees differently: relation claims whose score is capped by a low typicality keep the same
    score in every arm and stay in the mask.
  - **Definition (first version, 2026-11-30; replaced 2026-12-06 (see "Tolerance and permutation space", below)).** ~~For each world, evaluation pass
    and claim: s_0(f) is the score in the L arm, s_k(f) the score under the k-th random source assignment, P the
    prespecified number of permutations. M_A(f) = 1 if max_{0≤k≤P} s_k(f) − min_{0≤k≤P} s_k(f) > ε, and 0 otherwise.~~
    - 1: the score varies across the examined source assignments.
    - 0: the score stays constant across all examined source assignments.
    - The numerical tolerance ε is fixed in advance: the numerical counterpart of "a zero difference" must be defined.
  - **Tolerance and permutation space (author, 2026-12-06, option (a); the author's text, translated, to be carried into
    the preregistration).**
    - "The tolerance of the assignment-sensitive mask is set to ε = 0. In every world and evaluation fold the mask uses
      all 16 allowed within-pair permutations built from the same four matched source pairs as the conditional S arm
      of run 3. The identity permutation belongs to this space.
    - A claim is classified as assignment-sensitive if it receives different scores under any two of the 16 allowed
      assignments: M_A(f) = 1 ⇔ max_{π∈Ω} s_π(f) > min_{π∈Ω} s_π(f), with |Ω| = 16. The classification rests on the
      whole allowed permutation space, not on Monte Carlo sampling.
    - This definition evaluates invariance not over all 8! global assignments but in the within-pair permutation space
      conditional on the prespecified opportunity/coverage matching. Exchanging sources that carry the same degree
      values does not change the mask as long as it does not change the score values.
    - The mask is kept separate from the source-path-sensitive mask. The assignment-sensitive subset analyses are
      reported descriptively; they do not change the confirmatory decisions of H1 or H3, and no arithmetic correction
      through K0 is made."
    - **Formally (author):** for world w, evaluation fold k and claim f, Ω_{w,k} = {π_1, …, π_16}, π_1 the identity;
      M_A(f; w, k) = 1 if max_{π∈Ω_{w,k}} s_π(f) > min_{π∈Ω_{w,k}} s_π(f), and 0 otherwise. The implementation
      compares max > min directly (equivalent to max − min > 0, without a subtraction).
    - **Implementation conditions (author):** the four matched pairs prespecified for the same world-fold; exactly 16
      permutations enumerated; the identity included; permutations defined over source identities; permutations that
      give the same degree values never de-duplicated; the matching never redone by looking at scores, AUCs or truth
      labels ("the mask must not choose its own comparison space according to the variability it wants to measure").
    - **Reasons (author):** (1) the permutation space must agree with H3's conditional S design; returning to all 8!
      would study another question, ignoring opportunity and coverage differences, and keeping the old P random draws
      would depart from the conditional symmetry design adopted for run 3; (2) ε = 0 is mathematically justified: the
      relation-unit degree is selected by max, the fixpoint score by min and max, Membership values are not rounded,
      and no new arithmetic value is produced, so a different assignment distributes the same input floats to other
      sources and an unchanged score is an exact equality (designer, from the code: `audit/v06/units.py`
      `relation_units` with `tesaron.degrees.tconorm_max`, `audit/v05/statements.py` `survival_fixpoint`,
      `tesaron.degrees._Degree`); a small positive tolerance has no defensible numerical reason; (3) all 16
      permutations are computable, so no Monte Carlo approximation is needed.
    - **Equal degrees (author):** if d_a = d_b, exchanging the two leaves the source–degree assignment vector unchanged,
      so s_πi(f) = s_πj(f) and that exchange alone cannot set the mask to 1: the mask is sensitive to the degree
      assignment that actually changes, not to source names.
    - **Relation to H3 (author):** the mask and H3 use the same permutation set but not the same estimand. H3's S arm
      computes the AUC under each of the 16 permutations and averages them; the mask decides for each claim whether its
      score varies across the 16. Two complementary descriptive analyses. Because run 3's K0 screen did not meet its
      prespecified bound, the mask is not evidence of source-specific accuracy-reliability learning either, and it does
      not change H3's descriptive status. (Designer: the within-pair space meets the form of the symmetry condition
      below, opportunity and coverage taken into account; K0 shows that the matching leaves residual opportunity
      information, so the condition "exchangeable under the null" is not established and the symmetry argument does not
      turn the masked analysis into evidence.)
    - Author's assessment: the decision keeps three things apart: the sources' structurally different opportunities,
      the assignment of the learned degrees to the sources, and the effect of that assignment on the score. Using the
      16 permutations does not return H3 to its old status; it makes the present descriptive design internally
      consistent.
  - **Rules for the mask:**
    1. it is built independently of the reference truth labels;
    2. it is used unchanged in the L, S and E arms;
    3. it is built separately for each world and evaluation pass;
    4. it is never changed after looking at results;
    5. its results are reported descriptively only.
    - ~~It is not an invariance test under all possible permutations. It is a sensitivity classification conditional on
      the P examined permutations.~~ (Since 2026-12-06: invariance over the whole allowed within-pair space of 16
      permutations, not over all 8! assignments.)
  - **What the symmetry gives, and what it does not.** H3's null is H0: E[AUC_L − AUC_S] ≤ 0. That is not the same as
    the sharp null under which the source assignments are fully exchangeable.
    - The mask is symmetric in L and the P permutations. So it does not systematically favour L when: the source
      assignments are exchangeable under the null; the permutation mechanism preserves that exchangeability; and, where
      sources differ in reporting opportunity or coverage, the allowed permutation space takes this into account. Under
      these conditions, no systematic advantage of L over the permutations is expected under the common, symmetric mask.
    - This does not show that the masked analysis is unbiased under the broader H3 null E[Δ] ≤ 0, nor that any test on
      it keeps a nominal error rate.
    - No new confirmatory p-value or H3 success criterion is attached to this analysis. The primary H3 test, unmasked,
      is not changed in any way. (After plasmode run 3, H3 itself is descriptive, author, 2026-12-01.)
  - **AUC works over pairs.** A claim whose score is constant across all assignments can still contribute to the AUC
    through the correct–wrong pairs it forms with other claims. Removing constant-score claims can remove some
    low-typicality fixed reference points, but also some useful correct–wrong comparisons; what remains measures the
    ranking among assignment-sensitive claims.
    - The analysis is reported as the **"descriptive AUC on assignment-sensitive claims"**, never as an "undiluted H3
      effect": the AUC difference on the subset is a different estimand from the original H3 estimand.
    - A low-typicality claim whose score changes even slightly across assignments stays in the mask. The mask does not
      measure the typicality bottleneck directly; it measures sensitivity to the source assignment.
  - **Reporting.** For both masks, the OC, OR and D results are reported separately. If a component AUC is undefined on
    a subset, the component weights are not redistributed.
  - **Two questions, two masks.** The masks answer two different questions, and reducing them to one would lose
    information:
    1. **Is there a source path?** Can the claim be affected by an inference path that involves a source? A structural
       property of the inference architecture (source-path-sensitive mask).
    2. **Does the source assignment matter?** Does the claim's score change when the same learned degree values are
       assigned to other sources? A property of the assignment of the learned degrees (assignment-sensitive mask).
  - Both masks are kept and both stay descriptive. The confirmatory backbone ~~H1 → H3~~ (H1 alone since plasmode run 3,
    author, 2026-12-01) is not touched.
- **Also reported (truth-free):** per world and per component, the share of claims whose score is source-independent.
- **Designer's proposal (blind review 1, R1-15), for the author before the freeze: within-atom concordance of
  contested atoms.** Keeping both polarities of a contested atom is sound, and their labels are complementary. But
  when the two claims fall into different strata (D|OC and D|OR pairs: 782 and 209 of 1,942 contested atoms over 40
  folds at m = 4), the macro-AUC never compares them, so which side the system favours on a contested atom is not
  evaluated in the primary analysis. Proposal: report descriptively, per world and per stratum pair, the share of
  contested atoms on which the correct side scores higher (ties 0.5), for each arm. Confirmatory reporting only (it
  needs truth labels).
  - **Decided (author, 2026-12-06, option (a)): an L-only descriptive diagnostic, with two reporting details.** It
    makes visible a behaviour of the final system, the object of H1, that lies outside H1's scope; adding the other
    arms, above all S beside L, could invite an H3-like comparison, and given H3's descriptive status and the K0
    caveat that context is worth less than its risk; (c), mentioning the gap only in the limitations paragraph, would
    lose more information than needed. Frozen text (author):
    - "For each world and separately for the D|OC and D|OR pair types, calculate the proportion of contested atoms for
      which the correct-side claim receives the higher final score in arm L, assigning 0.5 to a tie. Report the
      world-level mean, SD, median, and Q1–Q3 across worlds with at least one contested atom of the relevant pair
      type. Report the number of eligible contested atoms for each world and pair type, and the number of evaluable
      worlds in each summary. If a world has no contested atom of a given pair type, its value is undefined and is not
      imputed. This is an L-only descriptive diagnostic: no p-value, inferential interval, threshold, decision, or
      comparison with another arm is reported. It does not extend the scope of H1 or test cross-component ordering."
    - The two details (author): the denominator (the number of atoms) is reported beside each world's share; the
      summaries are computed at the world level over the worlds with a defined value, never by pooling atoms, with
      the number of evaluable worlds stated, so a world with few atoms does not weigh less than one with many, and a
      world with a zero denominator is never brought into the computation artificially.
    - Designer: the old counts (782 and 209 of 1,942) come from blind review 1's two-fold design; the truth-free counts
      of contested atoms by pair type at F = 4 are recomputed by the development runner (structural, no labels) and
      recorded before the freeze.

**The secondary T-2 analyses (author, after blind review 1, R1-8, 2026-11-30).** Two evaluation purposes, never merged
into one analysis: continuity with v0.5 (the same T-2 definition applied to v0.6 worlds), and v0.6's data separation
(how the band behaviour changes with cross-fitted degrees).
- **1. The v0.5 replication.**

  | Dimension | Decision |
  |---|---|
  | Degrees | learned in-sample on the whole `D_derive` |
  | Statement floor | 0.50 |
  | Unit | the world |
  | Bands | 3 |
  | Smallest band | at least 20 statements in every band |
  | Tolerance | 1/20 |
  | Success criterion | one-sided 95% Wilson lower bound ≥ 0.80 |
  | Status | secondary, descriptive |

  - In-sample learning is kept on purpose. The aim is not to measure independent generalization but to observe v0.5's
    band behaviour again under v0.6's conditions. That T-2 is in-sample is not a design error; it is an explicitly
    bounded historical comparison.
  - Its result is no evidence that the learned degrees behave the same way on unseen data.
- **2. The HOLDS threshold when N changes.** A fixed count such as 45 of 50 would be wrong at another N. For N worlds
  and the one-sided 95% Wilson lower bound (z = 1.644854):
  H_min(N) = ⌈0.80 N + 1.644854 · √(0.16 N)⌉ = ⌈0.80 N + 0.657942 · √N⌉.

  | N | HOLDS needed |
  |---|---|
  | 50 | 45 |
  | 100 | 87 |
  | 150 | 129 |
  | 200 | 170 |
  | 500 | 415 |

  - These thresholds are for the one-sided 95% Wilson lower bound without continuity correction. They must not be
    confused with a two-sided 95% Wilson interval.
  - The threshold is fixed in the protocol once D5's power analysis has fixed N. N is still chosen by the joint power
    of H1 and H3 (D5.3).
  - Designer's check (2026-11-30): for N = 16, 30, 50, 100, 150, 200 and 500, H_min(N) meets the Wilson criterion and
    H_min(N) − 1 does not.
  - **Undefined worlds (author).** A world with fewer than 20 statements in any of the three bands is not silently
    removed from the T-2 denominator. It is marked as not evaluable for T-2, the number of such worlds is reported, and
    it is never counted as HOLDS. This prevents raising the success rate by keeping only favourable worlds.
  - **The denominator (author, 2026-11-30): v0.5's rule for the main result, a conservative line next to it.** v0.5's
    rule (PREREG_v0.5 §3.3) excluded undefined worlds from the share. Two purposes are not forced into one decision
    rule:
    - **Main T-2-L, v0.5's rule verbatim.** With N_d the number of defined worlds and H_d the HOLDS among them:
      T-2-L = "insufficient worlds" if N_d < 16; HOLDS if L_Wilson(H_d, N_d) ≥ 0.80; not HOLDS otherwise. Undefined
      worlds never count as HOLDS and are excluded from the share. The Wilson bound comes from the frozen v0.5
      `wilson_row`; the threshold is not re-coded.
    - **The conservative line.** Denominator: all N planned eligible worlds of v0.6; numerator: the defined worlds
      that HOLD; undefined worlds count as non-HOLDS: L_Wilson(H_d, N) ≥ 0.80. It does not replace the main T-2
      decision. It answers: is T-2's success seen only on the evaluable worlds, or does it survive when undefined
      worlds count as failures?
    - Designer's note: this line is v0.5's arm U ("UNDEFINED as FAILS", PREREG_v0.5 §3.4 and I-7), computed by the
      frozen `undefined_as_fails_row`.
    - **Reporting table:**

      | Indicator | Reported value |
      |---|---|
      | planned worlds | N |
      | defined worlds | N_d |
      | undefined worlds | N − N_d |
      | HOLDS among defined worlds | H_d |
      | Wilson lower bound by v0.5's rule | L(H_d, N_d) |
      | conservative lower bound over all N | L(H_d, N) |
      | main T-2 decision | by v0.5's rule |

    - The reasons for undefinedness are reported structurally, so that the evaluable worlds are not assumed to be a
      random subset.
    - The alternative of making the conservative rule the T-2 rule was not chosen: it changes the measurement rule
      and so weakens the comparison with v0.5.
- **3. The shuffled and flat-profile benchmarks, recomputed.** The in-sample computations of T-2 are not the same
  experimental implementation as the cross-fitted L, S and E arms of H1 and H3. Separate labels:
  - **T-2-L:** the degrees learned on the whole `D_derive`;
  - **T-2-S:** the same degrees shuffled among the sources;
  - **T-2-Flat:** v0.5's flat-profile rule.
  - These are not confirmatory arms of H1 or H3. In particular, T-2-Flat does not use the c of the cross-fitted E arm.
  - Designer's note: as in PREREG_v0.5 §3.4, T-2-S uses 20 permutations per world and the one-sided Poisson-binomial
    probability with h̃_w = (H_w + 1)/21. T-2-Flat is v0.5's flat-profile benchmark: for a defined world, the exact
    multivariate-hypergeometric probability that T-2 holds when the world's wrong statements are placed uniformly at
    random with the band sizes fixed. It involves no common degree.
- **4. The cross-fitted T-2, separately.** T-2 computed per fold with the cross-fitted degrees:
  - follows v0.6's training/evaluation separation;
  - helps to study the effect of in-sample optimism on the band behaviour;
  - is not taken as directly comparable with v0.5;
  - is reported descriptively only.
  - The difference between the two analyses is made visible. If the in-sample T-2 is good and the cross-fitted T-2
    weak, that is an important finding: the in-sample band behaviour of the learned degrees is not kept outside the
    training data. It may not, by itself, decide anything about H1 or H3.
- **5. When H1 and T-2 differ.** Fixed sentence: "T-2 cannot change any result of H1 or H3, or its reading."

  | H1 | T-2 | Reading |
  |---|---|---|
  | rejected | holds | Both within-component ordinal discrimination and non-deterioration by the band criterion are observed. |
  | rejected | fails | Overall within-component ranking success is present, but the band behaviour at the 0.50 floor did not meet the T-2 condition. |
  | not rejected | holds | Non-deterioration by the band criterion is observed, but overall within-component ordinal discrimination is not confirmed. |
  | not rejected | fails | Neither measurement met its own success condition. |

  - These are not logical contradictions; they are the results of different estimands. H1 measures ordinal
    discrimination through the within-component tie-aware AUC on the unthresholded common claim universe. T-2 measures
    non-deterioration by the band criterion on statements at the 0.50 floor. H3 still tests the additional contribution
    of the correct assignment of source degrees over a random assignment.
- **6. The density m.** Keeping T-2's algorithm and decision criteria identical does not mean that the experimental
  conditions stay identical. If m changes with R1-7:
  - the T-2 algorithm does not change;
  - the three bands and the smallest band size are kept;
  - the 1/20 tolerance is kept;
  - the new density is reported explicitly;
  - the comparison with v0.5 is defined as a replication under a different density.
  - Methodological comparability is kept; full equality of the experimental conditions is not claimed.
- **Document check before the freeze (author).** The selection of contested atoms, the order in which the 0.50 floor is
  applied and the band boundaries are transferred verbatim from the original definition (PREREG_v0.5 §3.1–§3.4, SPEC
  S-14), not recreated from memory.
  - Designer's proposal, **accepted by the author (2026-11-30):** the T-2 analyses call the frozen v0.5 functions
    unchanged (the statements of `audit/v05/statements.py`, `band_outcome`, `wilson_row` and
    `undefined_as_fails_row` of `audit.v05.runner.arms`, the arm S permutation code and the flat-profile code
    `flat_profile_probability`), identified by their hashes in the v0.5 freeze manifest, rather than re-implementing
    them. This lowers the risk of a silent algorithmic divergence between the two versions.
  - **Density and the frozen functions (designer's code check, 2026-11-30).** The T-2 functions take no density
    parameter: m enters only world generation, as an argument of `audit.v05.worlds.v05_world_params(seed, m)`. Only the
    v0.5 runner (`run_v05.py`) fixes m = 4, and v0.6 does not use that runner. So v0.6 can call the functions unchanged
    at its own prespecified m.

Designer's reading, confirmed by the author (2026-11-30):
- By D1 the primary analysis uses held-out data, so AUC_learned is the AUC of the cross-fitted learned degrees on
  held-out statements.
- AUC_equal and AUC_shuffled are computed on the same held-out evaluation data. The shuffled arm permutes the
  cross-fitted degrees among the sources, and its AUC is averaged over P permutations per world.
- The in-sample learned arm (the v0.5 system) is descriptive. Its difference from the cross-fitted arm shows the
  effect of in-sample blame.

**D2.1, the statistical unit (author, 2026-11-30).**
- The primary inferential unit is an independently generated synthetic world.
- Each world contributes one AUC per evaluation arm: AUC_L,w (learned), AUC_E,w (equal) and AUC_S,w (shuffled).
- The hypotheses in world-level terms:
  - H1: E[AUC_L,w] > 0.50, evaluated with the mean world-level learned AUC against 0.50;
  - H2 (descriptive since the revised D6): E[AUC_L,w − AUC_E,w] > 0;
  - H3: E[AUC_L,w − AUC_S,w] > 0.
- H2 and H3 use paired world-level differences. The pairing controls the variation that comes from how hard a world is.
- Every world receives equal weight, whatever its number of eligible statements. A world with 2,000 statements is not
  ten times as many independent experiments as a world with 200.
- Statement-, source- and derivation-level dependencies are not treated as independent experimental replicates.
- Worlds with an undefined AUC are handled by a prespecified eligibility rule.
- A pooled AUC may be reported as a secondary, descriptive analysis, not as the primary inferential result. It answers
  another question: the ordering of a random pair of statements over all worlds together, rather than the ordering
  within a random world.

**Safeguards (author):**
1. **World independence:** every world is generated independently. Variants derived from one parent world do not count
   as independent worlds.
2. **AUC computability:** every world must have both correct and wrong evaluation statements. How worlds with an
   undefined AUC are handled is fixed in advance. Removing worlds after seeing results is not acceptable.
3. **Equal weight:** every world contributes one AUC, and one difference each for H2 and H3. The number of statements
   gives a world no extra statistical weight.

When all eligible statements of a world are evaluated, clustering within the world affects the value of its AUC but
does not increase the number of independent samples; the uncertainty is computed over worlds. If statements were
themselves sampled, that extra sampling uncertainty would have to be handled separately.

**D2.2, statement strata and AUC aggregation (author, 2026-11-30): three strata with equal weights.**
- **Assignment.** Evaluation statements are assigned to mutually exclusive groups independently of their degrees, and
  in the same way for every arm:
  1. **Observed class (OC):** class statements with direct evidence in the evaluation part for the same ground atom and
     polarity.
  2. **Observed relation (OR):** relation statements with direct evidence in the evaluation part for the same ground
     atom and polarity.
  3. **Derived / Other (D):** statements produced by the inference engine without direct evidence in the evaluation
     part for the same ground atom and polarity.
  - The operational definitions of the three groups, written after blind review 1 (R1-5), are in D2.3 ("Revised
    definitions"). They govern where they differ from the wording above.
- A directly observed statement stays in its observed group even if it is also derivable. No statement is counted
  twice.
- **Aggregation.** In every world, the AUC is computed within each group separately, tie-aware (a tie counts 0.5). The
  world-level statistic is the equal-weight macro-AUC:
  - AUC_macro = (AUC_OC + AUC_OR + AUC_D) / 3.
  - The three components carry equal weight whatever their numbers of statements.
  - The same aggregation applies to every arm and to H1, H2 and H3.
- **Expected property.** The equal-degree arm should give AUC_OR = 0.50 by construction, provided both correctness
  classes are present. (Blind review 1, R1-1: this is the sign that homogeneous degrees switch off the max over
  agreeing reporters; see the revised D6.)
- **Reporting and missing components.**
  - Component AUCs are always reported next to the macro-AUC.
  - Undefined component AUCs are handled by prespecified rules for world eligibility and missing components.
  - Component weights are never renormalized dynamically.
- **Interpretation:**
  - H1 evaluates the overall ordinal validity of the three-component score (since R1-6: within components, on
    average over pairs, through the equal-weight macro-AUC; see "What H1 and H3 test");
  - H2 (descriptive, revised D6) the comparison with the homogeneous-degree control, decomposed as ΔH3 +
    ΔHeterogeneity;
  - H3 the contribution of source-specific learned degrees.
  - ~~The OC component cannot be attributed to source-reliability learning and must not be read that way.~~
    **Corrected by the author after blind review 1 (R1-12, 2026-11-30):** "The OC component largely reflects the
    shared PCM class typicality. A non-zero part of the OC claims can, however, be affected by inference paths that
    involve sources, through R1 derivations. These claims are defined as source-path-sensitive and reported
    separately. Source-path sensitivity alone does not show that the actual assignment of the learned source degrees
    changes the score; that property is examined separately with the assignment-sensitive mask. The OC component as a
    whole can therefore not be taken as independent of source-reliability learning."

**D2.3, the evaluation universe and claim-level scoring (author, 2026-11-30): a common claim universe.**
- **Unit.** The unit of evaluation is a claim: a unique pair of a ground atom and a polarity.
- **Universe.** For each world and evaluation partition, the common claim universe is built once:
  - from all evidence in the evaluation partition, with the fixed inference rules;
  - without the 0.50 emission threshold.
  - Every arm is evaluated on this same universe.
- **Score, for each claim and arm:**
  - the claim's unthresholded, polarity-specific support degree after evidence combination and inference;
  - a claim with no support at all in an arm scores 0 (since R1-5: inside the common universe this cannot happen; a
    zero score there is an invariant violation, see "Revised definitions");
  - a claim never scores 0 merely because its support is below the 0.50 emission threshold;
  - both polarities of a contested atom are kept as separate claims when both are in the universe;
  - each unique atom-polarity pair counts once, however many derivation paths it has.
- **Correctness (wording corrected by the author, 2026-11-30).** "The correctness label of every claim is determined by
  the ground-truth value of the reference world, independently of the arm, of the degree and of the final verdict the
  system emits."
  - A positive claim is correct if its atom is true; a negative claim is correct if its atom is false.
  - The label does not change whatever degree the system gives.
- **Groups.** Membership of OC, OR and D is determined by direct evidence in the evaluation partition, independently of
  degrees and of the arm.
- **What is evaluated.** The primary AUC evaluates the ordering of polarity-specific support, not the emitted final
  truth verdict.
- **Secondary.** The v0.5-compatible T-2 analysis keeps its own operational and emission definitions, as a separate
  secondary analysis (defined after blind review 1, R1-8: "The secondary T-2 analyses", after D6).

**Revised definitions of D2.2 and D2.3 (author, after blind review 1, R1-5, 2026-11-30).**
- **A. Initial facts.** Initial facts are channel-specific unit supports with a strictly positive membership degree.
  For a unit channel with degree μ:
  - the channel is included as an initial fact only if μ > 0;
  - a channel with μ = 0 creates no initial fact;
  - the POS and NEG channels are treated independently;
  - units with status NOT_COMPUTED create no initial fact.
  - The implementation must not call the standard Belnap threshold interface with a zero threshold to obtain this
    universe.
- **B. Cut levels and claim scores.**
  - Let λ ∈ (0, 1] be the deduction cut level. For each λ, take the initial facts with degree ≥ λ and compute the
    least fixed point of the frozen two-channel Datalog rules.
  - Abduction is disabled (k = 0). Only the first deductive stage is included; hypotheses are excluded.
  - The score of a claim f: s(f) = max { λ ∈ (0, 1] : f belongs to the deductive closure at cut level λ }.
  - A claim that lies in no closure at a positive cut level scores 0.
  - Scores are computed independently by two methods, which must give the same score for every claim:
    1. a threshold sweep over all distinct positive initial degrees;
    2. max–min fixed-point propagation.
  - The scoring cut level λ is distinct from α_e = 0.7, the class-evidence threshold of the S-12 source estimator.
  - The v0.6 definition deliberately extends v0.5's survival-degree computation below the earlier 0.50 floor.
- **C. The common claim universe.**
  - For each evaluation fold, the universe is built from:
    - that fold's own relation-report evidence;
    - the shared PCM class units;
    - the first-stage deductive closure of the frozen rules.
  - It is built with positive channel support, without the 0.50 emission threshold.
  - A claim is a unique pair of a ground atom and a polarity.
  - All experimental arms must contain the same claim set. This follows from the invariant that all source degrees,
    and the common c across arms, are strictly positive.
  - A claim of the common universe that scores 0 in any arm is an invariant violation, and the run fails.
  - The reference world's correctness labels are assigned independently of the arm, the score and the emitted verdict.
- **D. Mutually exclusive claim groups.** Every claim of the common universe belongs to exactly one group:
  - **OC, shared-PCM observed class:** positive class claims whose class unit in the shared PCM encoding has status
    OBSERVED and μ⁺ > 0. The group rests on the shared class encoding, not on class reports of the evaluation fold.
  - **OR, observed relation:** relation claims with at least one direct report of the same atom and polarity in the
    evaluation fold. Membership is set by the presence of a report row, not by the resulting degree.
  - **D, Derived / Other:** all remaining claims of the common universe, including:
    - negative class claims;
    - positive class claims of entities without an observed PCM class unit;
    - relation claims without a direct same-polarity report in the evaluation fold (including claims derived from
      evaluation evidence).
  - The groups are mutually exclusive and exhaustive.
  - The world-level macro-AUC gives each group equal weight: AUC_macro = (AUC_OC + AUC_OR + AUC_D)/3. If a component is
    undefined, the weights are not redistributed dynamically.
  - In reports, D is spelled out as "Derived / Other": the group holds every remaining claim without direct evidence of
    the same polarity, not only derived claims.
- **E. Data-row scope.**
  - The v0.5 encoder's row selection and its split into `D_derive` and `D_validate` stay unchanged.
  - Only the relation-report rows already assigned to `D_derive` are split into the atom-cluster cross-fitting folds.
  - The single shared PCM fit uses only the feature rows of `D_derive`.
  - Source-reliability estimation, the evaluation relation units and the AUC claim universe use no row of
    `D_validate`.
  - `D_validate` is not used in the v0.6 A-7(b) confirmatory pipeline.
- **Mandatory verification tests (author).** Writing the definitions is not enough to close R1-5.
  1. **Common-universe invariance.** For the same world and evaluation fold, compare the presence of initial facts and
     claims in L, S, E and, where present, the reference arm. Expected: U_L = U_S = U_E = U_ref. The same atom-polarity
     pairs are present in every arm; only the degrees differ.
  2. **Completeness of the group partition.** Every claim is in exactly one group: OC ∩ OR = OC ∩ D = OR ∩ D = ∅ and
     OC ∪ OR ∪ D = U. Group membership does not change when the degrees are changed.
  - These tests keep the code from slipping back into a degree-based classification.
- **Designer's check (2026-11-30).** S-12 gives d_s = (n_s − c_s + 1)/(n_s + 2), which is strictly positive because
  c_s ≤ n_s. So the invariant holds for the learned, shuffled and in-sample arms, for the equal arm (c is a median of
  such values) and for the true-reliability arm (reliabilities ≥ 0.55).

Designer's notes on D2.3:
- **The score as a decoder quantity.** The unthresholded support degree is v0.5's degree with the floor removed: the
  highest cut level λ ∈ (0, 1] at which the unchanged decoder still derives the claim (the max-min fixpoint over all
  evidence). (The first version wrote α for the cut level; λ, as in the revised definitions, avoids a clash with α_e
  and with the test level α.)
- **Universe and arms.** Every arm's closure equals the universe's closure (all degrees strictly positive; revised
  definitions C), so no arm can produce a claim outside the universe.
- **Consequence for class evidence:**
  - A class unit's typicality is strictly positive for every class of every entity with feature rows in the partition:
    u = 1/(1 + (d²/η)^(1/(m−1))) > 0. So without a threshold every such class atom enters OC as a positive claim, most
    of them with low typicality.
  - Every rule with a class premise (R1, R2, R5, R6) then fires for every entity, at low degrees. (Precision after
    blind review 1, R1-13: R6, c_i(X) → ¬c_j(X), fires for every entity with a class unit; R1, R2 and R5 fire for every
    relation claim of the universe, because their class premise is now always present.)
  - **Consequences (designer, after R1-13; blind review 1's truth-free counts at m = 4, 40 folds):**
    - every entity's R6 head-class atom becomes contested, positive in OC and negative in D: 782 of 1,942 contested
      atoms;
    - R5 adds many low-score negative relation claims and R2 low-score positive ones, which make up most of D: over the
      40 folds, 5,551 positive relation, 1,820 negative relation, 786 negative class and 10 positive class claims;
    - D's composition by rule and polarity is reported (truth-free; proposed for the structural allowlist).
  - Many derived claims therefore have degrees set by typicality alone (min with a low typicality). These degrees are
    the same in every arm. ~~They do not bias H2 or H3, but they dilute the D component's differences between arms,
    and with them the power of H3 and the precision of H2.~~
  - **Correction (designer, after blind review 1, R1-6; acknowledged by the author, 2026-11-30).** These claims do not
    only dilute. A source-independent claim keeps the same score in L and S, but when it is paired with a
    source-dependent correct or wrong claim it is a fixed reference point in the AUC's pairwise comparison. Where the
    arm-dependent scores sit relative to it changes the AUC difference, in direction and in size.
  - OC becomes mostly the typicality ordering of all classes, which raises the level of H1.
  - **Correction (designer, 2026-11-30; acknowledged by the author).** An earlier version of this note said that OC is identical across arms and
    cancels in H2 and H3. That is not exact. An OC claim's score is the largest of its typicality and its derivation
    paths.
    - Rule R1 (r_a(X, Y), c_i(X) → c_j(Y)) can raise a low-typicality class claim up to the degree of a relation report.
    - Such an OC score depends on the source degrees, so OC differs between arms wherever a derivation exceeds the
      typicality.
    - The difference is expected to be small, but it is not zero.
    - The claim that the equal arm gives AUC_OR = 0.50 stays true: every derivation of a relation claim (R2, R3, R4,
      R5) has a degree of at most c, so every OR claim scores exactly c.
  - **Measuring it truth-free.** The size of the dilution, and of the OC dependence, can be measured truth-free on
    development worlds:
    - the counts of claims per group;
    - the share of D claims whose degree does not depend on source degrees;
    - the share of OC claims whose score does.
    - These feed the power calculation (D5).

**D2.4, world eligibility and undefined components (author, 2026-11-30): prespecified eligibility with replacement
sampling.**
- **Criterion.** A synthetic world is eligible for the primary analysis if each of the three components (OC, OR, D)
  contains:
  - at least one claim that is correct by the reference;
  - at least one claim that is wrong by the reference.
  - This is the minimal structural condition for all three component AUCs to be defined.
- **What eligibility depends on.** Only the common claim universe and the reference truth labels. It is independent of
  the arms, the degrees, the learned reliabilities and the inference scores.
- **Sampling procedure:**
  1. Generate independent worlds from a prespecified seed sequence.
  2. Accept the first N eligible worlds, N being set by the power analysis.
  3. Apply a prespecified maximum number of generation attempts.
  4. If the required number of eligible worlds is not reached within that limit, report "not enough eligible worlds"
     and announce no confirmatory result.
  5. Report every rejected world and the reason for its rejection. (On development worlds, only the eligibility
     status and the failing component are output, never counts of correct or wrong claims; R1-4.)
- **The estimand** depends explicitly on the prespecified eligibility criteria.
- **No imputation.** No undefined component AUC is artificially set to 0.50. Component weights are never renormalized
  dynamically.
- ~~**Higher minimum counts.** Thresholds above one claim may be examined on independent development worlds, but
  never chosen from the results of the confirmatory analysis.~~ **Replaced by the author after blind review 1 (R1-17,
  2026-11-30):** "The primary eligibility condition is that, in every evaluation pass, each of the OC, OR and D
  components holds at least one reference-correct and one reference-wrong claim. This threshold is fixed in advance and
  is not raised on the basis of development results. After the confirmatory analysis is complete, a descriptive
  sensitivity analysis is reported, restricted to the worlds in which every component of every evaluation pass holds at
  least five correct and five wrong claims. This analysis cannot change the primary eligibility condition, the H1/H3
  tests or the confirmatory decisions."
  - **Why (author).** The primary estimand is not changed, but a single correct–wrong pair can give a component a third
    of the macro-AUC's weight. That is mathematically valid, but not equivalent to the other components in stability.
  - **The sensitivity condition:** n⁺_{g,p,w} ≥ 5 and n⁻_{g,p,w} ≥ 5 for every world w, evaluation pass p and component
    g ∈ {OC, OR, D}; the macro-AUC results are reported again, descriptively, on the worlds that meet all conditions.
  - **Safeguards:**
    1. the subset selection is independent of source degrees, scores and AUC results;
    2. the same world set is used for the L, S and E comparisons;
    3. the number of remaining worlds is reported, with how many were removed by which component or pass;
    4. no new confirmatory p-value is produced for this analysis, and the H1/H3 decision is not changed.
    - It shows how the results look under more balanced component samples. It examines another world subset, so it
      does not replace the original H1 estimand.
    - If too few worlds remain under the threshold of five, the threshold is not lowered; the result is reported as
      too few worlds for the sensitivity analysis.
  - **Development and confirmatory reporting (consistent with R1-4).** Before the freeze: no AUC is computed or shown;
    no threshold is optimized on counts of correct or wrong claims; only the allowed structural outputs (eligibility
    status and the failing component) are used. After the confirmatory experiment: the per-component distributions of
    correct and wrong counts are reported in aggregate; the ≥ 5/≥ 5 sensitivity analysis is run; claim identities and
    claim–score–truth mappings are never opened in development reports.
- **Selection effects.** The acceptance rate and the structural properties of accepted and rejected worlds are
  reported, to characterize selection effects.

**The measure: a tie-aware ranking AUC.**
- **Definition:** AUC = P(d_correct > d_wrong) + ½ · P(d_correct = d_wrong), over the pairs of one correct and one
  wrong claim within a group. This is the Mann–Whitney U divided by n_correct · n_wrong.
- **Values:** 0.50 is a random ordering; above 0.50, correct claims gather at higher degrees; 1.00 is a perfect
  ordering.
- **Scope:** it measures the ordering only and makes no calibration claim.
- **Dependence** between claims (within a world, and through shared reports and derivations) is handled by the world
  as the unit (D2.1) and by the strata (D2.2).

**D2.5, the statistical test and its level (author, 2026-11-30): one-sided t-tests at α = 0.05.** The unit is the
independent synthetic world.

| Step | Test | H0 | H1 |
|---|---|---|---|
| H1, ordinal validity | one-sample, one-sided t-test of the world-level learned macro-AUC against 0.50 | E[AUC_L,w] ≤ 0.50 | E[AUC_L,w] > 0.50 |
| H3, source-specific learning | one-sample, one-sided t-test of the paired world-level differences | E[AUC_L,w − AUC_S,w] ≤ 0 | E[AUC_L,w − AUC_S,w] > 0 |

- **Level.** Every test uses α = 0.05. The fixed-sequence procedure of D6 (revised: H1 → H3) controls the family-wise
  type-I error rate.
- **H2 (descriptive, revised D6).** The paired world-level differences AUC_L,w − AUC_E,w are reported with their
  bootstrap intervals and the decomposition ΔH3 + ΔHeterogeneity, without a confirmatory test.
- **Confidence intervals.**
  - They come from a world-level bootstrap.
  - The paired arms stay paired in the resampling: one bootstrap sample selects the same worlds for every arm.
  - For inference, the one-sided 95% lower confidence bound is reported. Two-sided 95% bootstrap intervals may be given
    as complementary estimates.
  - The t-tests carry the hypotheses; the bootstrap intervals assess the uncertainty by a second method.
- **The shuffled arm.**
  - Each world's score is the mean AUC over P permutations of the source degrees: AUC_S,w = (1/P) Σ_k AUC_S,w,k.
  - P is prespecified and the same for every world.
  - The permutation seeds and every permutation's result are stored (in the confirmatory run).
  - The Monte Carlo uncertainty is assessed during development, by checking that it shrinks as P grows, and reported
    in the methods.
  - **Revised after blind review 1 (R1-4, author, 2026-11-30).** The real shuffled-arm permutation distribution is
    not examined during development. P is chosen from:
    - prespecified theoretical Monte Carlo error bounds for scores bounded in [0, 1];
    - plasmode simulations with synthetic scores and prespecified structural and tie scenarios;
    - a conservative sensitivity range for score and permutation variability.
    - The real system's permutation AUC distribution, or a pooled standard deviation of it, cannot be used to choose P.
    - P, the randomization procedure and the permutation seeds or seed-generation protocol are frozen before
      confirmatory generation.
- **Validity of the t-test.**
  - The macro-AUC of three components can be discrete and asymmetric, above all with small groups. A bounded measure
    does not guarantee normality.
  - The validity of the t-test under the planned world-level score distributions, including its type-I error rate
    under the null, is assessed by independent null simulations before any confirmatory data are generated. This is
    done in D5, together with the power analysis.
  - The test procedure cannot change after the confirmatory results are seen.

Designer's note on the development checks:
- **They must not become a pilot.** The null simulations and the Monte Carlo check run on development worlds and need
  truth labels.
- **Redaction boundary.** v0.5's no-pilot rule worked with a redaction boundary, and these checks need one too. Before
  the freeze, no AUC of the learned or the equal arm, and no mean AUC of the shuffled arm, is read or reported on any
  world.
- **What may be read.** For example:
  - the type-I error rate of the test under degrees permuted within each group;
  - ~~for the Monte Carlo error, only the spread of the shuffled AUCs across permutations and how it falls with P~~
    (withdrawn: blind review 1, R1-4, found that this spread needs real permutation AUCs and shows the scale of H3's
    effect before the freeze; the author withdrew the permission).
- The author fixed the boundary as a separate decision (§7), revised after blind review 1 (R1-4). The
  pre-registration restates it.

**D3, the cross-fitting design (author, 2026-11-30): two-fold cross-fitting by ground-atom clusters.**
- **Assignment.** All reports on one ground atom go together into one of two folds, whatever their polarity and
  source. For example, every positive and negative report on Bird(x), from sources A, B and C, lands in the same fold.
  No atom is trained on part of its direct reports and tested on the rest.
- **Two evaluation passes:**
  1. fold A trains the source-reliability estimates; fold B is evaluated;
  2. fold B trains; fold A is evaluated.
- **Revised reading (author, after blind review 1, R1-2, 2026-11-30).** The first version said that "the evidence of
  one fact never sits partly in training and partly in evaluation" and that "every report is evaluated exactly once".
  The revised reading:
  - The atom-cluster split puts all direct reports on one ground atom into one fold.
  - It does not guarantee independence between rule-linked atoms, or between relation evidence and the shared class
    evidence.
  - The training fold's closure can contain atoms that are scored in the evaluation fold.
  - Direct reports are evaluated once, but a unique atom-polarity claim can be scored in both evaluation passes.
  - The two fold-level results are not independent experimental replicates; they are aggregated into one world-level
    statistic.
  - The design is not described as one that fully isolates all evidence or facts between the folds.
- **World statistic.** M_w = (M_w,A + M_w,B)/2, the equal-weight mean of the two fold-level macro-AUCs. Each world stays
  one statistical unit.
- **Eligibility per fold.** Each evaluation fold must meet the D2.4 criterion for all three components (OC, OR, D) on
  its own. Looking only at the whole world is not enough. Whether this condition lowers the acceptance rate noticeably
  is measured in D5.
- **Universe per fold.** The evaluation claim universe is built only from the relation evidence of that evaluation
  fold, without any emission threshold. No derived claim combines relation evidence from both folds.
- **Sources.** Source identities may appear in both folds.
  - Whether every source has enough reports in both folds under a random atom-level split is checked.
  - If needed, a constrained split is used, based only on prespecified structural information (report counts and
    source coverage), never on truth labels or performance results.
- **Class evidence.**
  - A single possibilistic c-means (PCM) fit gives the same class typicalities in both passes. Class evidence is not
    split.
  - It serves as shared epistemic context, not as held-out relation reports. The design therefore evaluates held-out
    relation evidence given a shared class context, and this is stated explicitly.
- **R4-type inferences** (two relation premises) are possible only when both premise atoms belong to the same evaluation
  fold.
  - For two distinct, independently assigned premise atoms the probability is 0.25 in a given evaluation pass, and 0.50
    in at least one of the two passes (both in A, or both in B; split premises meet in no pass).
  - This thinning is a real cost in power. Its effect is studied on development worlds with structural measures only.
- **What is estimated and what is not.**
  - The estimand depends on the two-fold design and its eligibility requirements.
  - The experiment tests generalization to new atom-level reports from known sources. It does not test
    generalization to previously unseen sources.

**Cross-fold dependence (author, after blind review 1, R1-2, 2026-11-30): accept the limitation, calibrate the whole
pipeline, add a prespecified safety-wall sensitivity.**
- **Why.** The training estimator (S-12) looks for conflicts in the closure of the training fold's reports and of the
  class facts with μ⁺ ≥ 0.7. That closure derives facts on atoms that the evaluation fold scores. Example with R3
  (r_a(X, Y) → r_b(Y, X)): source s reports r_a(x, y) in fold A and r_b(y, x) in fold B. The error of the A-report and
  the correctness of the B-claim are linked through the rule, not only through s's reliability. A blame of the
  A-report lowers d_s and with it the B-claim's score. The link exists only in the learned arm (the shuffle breaks it),
  so any effect enters H3 directly.
- **The equal-reliability null family.**
  - **Retired as a confirmatory gate (author, 2026-12-01, after plasmode run 3):** a consequence of H3 becoming
    descriptive, not a claim that the null family failed (see "Decided (author, 2026-12-01, after run 3's K0 diagnosis)").
  - Before the confirmatory design is frozen, the full evaluation pipeline is run on synthetic worlds in which all
    sources have equal true reliability under comparable reporting conditions.
  - The null family preserves the relevant pipeline structure:
    - rule-induced dependencies;
    - the source reporting structure and exposure profiles;
    - the atom-based fold assignment;
    - the shared PCM class typicalities;
    - the training-fold closure and reliability learning;
    - the learned and shuffled arms;
    - the revised H1 → H3 sequence.
  - Source identity carries no source-specific true-reliability information, conditional on prespecified
    reporting-opportunity and coverage strata.
  - Only the H3 rejection rate under the full sequential procedure is disclosed. Real arm AUCs and performance
    differences stay hidden. The runner works inside the sealed exception of the redaction boundary (§7, R1-4).
  - **Pass criterion:**
    - the one-sided 95% Wilson upper confidence bound of the H3 rejection rate is at most 0.10;
    - the independent simulation unit is a complete null experiment with the planned number of eligible worlds, not a
      single world;
    - failing the criterion blocks the freeze and requires a methodological review.
  - The criterion is a prespecified screening tolerance against a large false-positive inflation. It does not
    establish exact calibration at the nominal 0.05 level.
- **The safety-wall sensitivity.**
  - In each evaluation pass, both polarities of every target atom that lies in the union of the training-fold
    closure's relation evidence and the shared class evidence, under the fixed rules, are removed.
  - **Operational definition (author, 2026-11-30).** The secondary safety-wall analysis uses the training
    estimator's S-12 closure. For each cross-fitting pass:
    1. take all relation reports of that pass's training fold;
    2. include only the shared PCM class facts with μ⁺ ≥ 0.7;
    3. compute the S-12 closure with the fixed inference rules;
    4. identify every target atom in that closure;
    5. remove both polarities of those atoms from the evaluation claim universe.
  - The mask is computed once per evaluation pass and applied identically to the learned, shuffled and equal arms.
  - The mask does not cover all PCM class units. In particular, class facts below μ⁺ ≥ 0.7 are not included merely
    because their typicality is positive.
  - The analysis removes the claims directly exposed to the training estimator's blame-producing closure. It does
    not establish full statistical independence between training and evaluation data.
  - The primary evaluation universe stays unchanged.
  - The component AUCs, and the macro-AUC where defined, are recomputed. Component weights are never renormalized
    dynamically.
  - Undefined sensitivity results and the affected worlds are reported.
  - The analysis is secondary. It does not replace the primary evaluation universe.
  - The safety wall addresses the direct training-closure overlap. It does not cover every possible statistical or
    logical dependence.
- **Structural diagnostics.** Development and confirmatory structural reports include:
  - the training-closure overlap by OC, OR and D;
  - the claim overlap between the two evaluation passes;
  - the group-specific Jaccard overlap;
  - the counts of claims scored once and twice;
  - the atom-level report overlap;
  - the number of items the safety wall excludes, and why.
  - During design development, no real AUCs of the system arms and no performance comparisons are disclosed.
- **Order of work (designer).** A complete null experiment needs the planned number of eligible worlds, so the null
  family runs after the plasmode simulations have set N and before the freeze.

**D4, the world generator (author, 2026-11-30): the present generator with new seeds; an independent generator is
deferred to v0.7.**
- **Generator and seeds.** The v0.6 confirmatory experiment uses the present Tesaron synthetic world generator, with
  prespecified, non-overlapping, previously unused seeds.
- **Fixed before confirmatory data.** The generator implementation, the rule templates, the source model and the world
  distribution parameters are fixed before any confirmatory data are generated.
- **Report density.** Allowed changes of report density in the training folds follow predefined rules that are
  independent of truth labels and of predictive performance.
  - **Terminology corrected after blind review 1 (author, R1-7, 2026-11-30).** The density m is a single
    world-generation parameter, defined for the whole synthetic world. The density selection rule is computed on the
    training folds of each world's two cross-fitting passes, and the structural density condition must hold in both
    passes. No separate m is used for evaluation folds or training passes.
  - **The density rule (author, R1-7, 2026-11-30).** With c_{s,w,p}(m) the number of implicated reports of source s in
    the training fold of pass p of world w at density m, and C_{w,p}(m) = median_s c_{s,w,p}(m):
    m* = min { m ∈ G : median_w C_{w,A}(m) ≥ 5 and median_w C_{w,B}(m) ≥ 5 }, with G = {4, 5, 6, 8, 10, 12, 16}.
    - The condition holds for each training pass separately, so that a sufficient density in one pass cannot hide an
      insufficient density in the other.
    - **Safeguards:**
      1. the grid is fixed now;
      2. the same development seed list is used for every m;
      3. only the structural c_s outputs are used; no reference truth and no AUC;
      4. the condition of each training pass is met separately;
      5. if no m of the grid meets the condition, the grid is not extended after looking at results, and the design is
         not frozen;
      6. the chosen m is one value for the whole world; no fold-specific m is created.
    - **Honesty note.** The result 47 of 50 at m = 5 is known, so the new choice cannot be called fully blind to
      results. Using a prespecified, truth-independent structural rule is still different from optimizing T-2 or an
      AUC directly. The choice is recorded as a structurally justified design decision made under known results.
    - The D5 power analysis is redone once m is fixed. N is set by the prespecified plasmode procedure, never by looking
      at real system AUCs.
    - **Final safeguard.** That the chosen m may favour T-2 does not make T-2 a design optimization criterion. m is
      chosen by structural training sufficiency; T-2 is reported under the chosen m.
    - The per-pass medians C_{w,p}(m) are structural outputs of the development runner (truth-free; they count
      conflicts, not errors).
  - **Result of the density study and the methodological review (2026-11-30).**
    - The study (100 development worlds per m, truth-free) gave median C_A / C_B: m = 4: 1.5 / 1.75; 5: 2.0 / 2.0;
      6: 2.5 / 2.0; 8: 3.0 / 3.0; 10: 4.5 / 4.5; 12: 6.0 / 5.5. Read literally, the rule gives m* = 12.
    - **The grid's upper part is outside the valid parameter space (designer's error).** The generator draws whether a
      source considers an atom with `rng.random() < q`, and q_true = 0.1875 m exceeds 1 for m > 16/3 ≈ 5.33; it is
      silently capped at 1. At m = 12 every source considers every true base fact while q_false = 0.09 keeps
      growing: the ratio of considered false to true atoms is 2.25 times v0.5's. m then no longer produces a denser
      instance of the same world family but another reporting regime. The designer did not check q_true ≤ 1 when
      proposing the grid.
    - **Author's decision (2026-11-30): m = 12 is rejected and the design is not frozen** (safeguard 5). The valid
      parameter space is m ≤ 16/3 under the present generator; in the grid only 4 and 5 are valid, and neither meets
      the condition, so m* is undefined. Methodological review, in order: (1) the m = 12 selection is void (code, tests
      and the density file are not committed); (2) the valid space is fixed; (3) the rationale of c_s ≥ 5 is examined
      (statistical necessity or historical structural reference; it is not lowered to fit the observed counts without
      an independent justification); (4) alternative density mechanisms are evaluated (training share; more atom or
      atom-cluster opportunities at valid q_true and q_false); (5) the new design is justified independently and frozen,
      then the structural validation, plasmode and power analysis are redone.
    - **Known information:** m = 4 and 5 did not meet the condition; m ≥ 6 exceeded the q_true bound; m = 12 met it
      numerically, in the invalid region; no world was rejected in 100; 9 minutes of computing; no AUC and no truth
      label were used. The m = 12 result is kept: it revealed the generator's silent saturation.
    - **Principle (author):** finding a data regime that could show H3 better is not the same as testing H3 better.
      The new density mechanism must give the learned and the random-assignment arms the same world-generation
      conditions.
    - **Step 3 decided (author, 2026-11-30): the standard of five is kept.** Pre-registration text: "Training
      sufficiency standard: the condition of at least 5 for the median number of implicated reports per source is kept.
      This threshold is the historical structural evidence standard used in v0.5, set independently of truth labels. It
      is not a condition for the S-12 estimator to be mathematically defined, and it rests on no normal-approximation
      assumption. In v0.6 the same standard is applied separately to the training folds of each world's two
      cross-fitting passes. The condition requires, for each pass, that the median over worlds of the world-level
      source medians is at least 5; it does not guarantee that every single source meets the threshold. The R1-3
      source-level plasmode analysis separately examines how the present amounts of evidence affect the estimator's
      noise and the power of H3. That analysis cannot be used to change the structural threshold."
      - Why (author): if H3 is not rejected, "there is no learnable source-specific information" and "the training
        fold holds too few implicated reports to learn it" must not be confused; the standard guards that distinction.
      - The plasmode also takes into account the distribution of c_s across sources (the low-evidence tail), not only
        its median.
    - **Step 4 decided (author, 2026-11-30): the observation share ω.** Principle: "Do not change the synthetic
      world's truth structure, atom topology or the sources' reporting mechanism to increase training evidence. Bring a
      larger part of the reports already generated in the world into learning and evaluation."
      - **Parameter.** ω = the share of report and feature rows assigned to `D_derive`; ω₀ = 0.8 × 0.7 = 0.56.
        Operationally sampling_ratio = 1 and derive_fraction = ω. The old 0.8 × 0.7 and the new 1 × 0.56 give the same
        expected share, but equivalence of the row-level distribution is not assumed without checking the encoder's
        actual behaviour.
      - **The world parameter** is v0.5's frozen, valid m = 4.
      - **Grid.** G_ω = {0.56, 0.60, 0.64, 0.68, 0.72, 0.76, 0.80, 0.84, 0.88, 0.92, 0.96, 1.00}; all values are valid
        shares. The same 100 world seeds for every ω; nested row selection (a higher ω keeps the `D_derive` rows of a
        lower ω and adds new ones); fold assignments independent of ω and fixed.
      - **The rule, unchanged:** ω* = min { ω ∈ G_ω : median_w C_{w,A}(ω) ≥ 5 and median_w C_{w,B}(ω) ≥ 5 }. No H1,
        H3, AUC or truth label; only the implicated-report counts per source, the world and pass medians, structural
        validity and the reasons for failure.
      - **Failure condition.** If the threshold is not met even at ω = 1, B has failed: the threshold is not lowered,
        the grid is not extended after looking at results, and there is no automatic switch to another mechanism; a
        new methodological review is opened.
      - **Decisions reopened, and kept.** R1-5 E (the encoder's row selection stays unchanged) is reopened in a limited
        way. Kept: the split of the `D_derive` relation reports into two folds; all reports of one atom in one fold;
        one shared PCM fit (now with more feature rows); `D_validate` unused in A-7(b); the POS/NEG channels; S-12; the
        standard of five; H1 → H3.
      - **PCM.** A larger `D_derive` fits PCM on more feature rows, so class typicalities can change, with effects not
        only on OC but also on claims derived through class evidence and on D. B's effect cannot be read only as an
        improvement of S-12's learning.
      - **T-2.** The frozen functions, T-2-L, T-2-S, T-2-Flat and the in-sample/cross-fitted separation are kept. But
        "a verbatim repetition of v0.5's T-2 algorithm is not a verbatim repetition of v0.5's experiment at the same
        observation scope": the algorithm is unchanged, its input (`D_derive`) is wider. The interpretation of T-2
        states this.
      - **To be revalidated (because the observation mechanism changes):** the R1-2 null family (source opportunity
        and coverage at the new ω; H3's false-positive behaviour under the null); the R1-4 redaction (a wider
        `D_derive` opens no real AUC or truth link in development); the D5 power analysis (estimator noise and
        cross-arm dependence at ω*, N recomputed); D2.4 eligibility, the S-12 safety wall and the undefined-component
        conditions.
      - **Known information:** at a `D_derive` share of 56% the two-fold training was structurally insufficient; m ≥ 6
        is the invalid region, and raising the density through m is abandoned; keeping `D_validate` out of A-7(b) has an
        opportunity cost; a wider `D_derive` gives PCM more input (typicalities can change); more training reports affect
        S-12 (a potential positive effect for H3, not a guarantee); the new observation share widens T-2's input (the
        scope difference of the historical comparison is reported).
      - **Conceptual distinction (author).** B keeps v0.5's latent synthetic world distribution but changes v0.6's
        observation and evaluation scope: not the same experiment as v0.5, but a new experiment in the same world
        family with a wider observation scope.
      - **Designer's code check.** With sampling_ratio = 1 the frozen encoder selects every row; the split permutation
        is drawn independently of derive_fraction, and `D_derive` is its first round(ω · n) rows. With the same encoder
        seed, nestedness across ω holds by construction.
      - **Result (2026-11-30): B failed.** The ω study (`prereg/v06/DENSITY_STUDY_omega.json`; m = 4; 100 development
        worlds valid at every ω, no rejection; truth-free) gave median C_A / C_B: 0.56: 1.5 / 1.5; 0.60: 1.5 / 2.0;
        0.64–0.80: 2.0 / 2.0; 0.84: 2.25 / 2.0; 0.88–0.96: 2.5 / 2.5; 1.00: 3.0 / 3.0. No ω of the grid meets the
        condition ("NO omega IN GRID"). By the author's rule the threshold is not lowered, the grid is not extended and
        there is no automatic switch; a new methodological review is opened.
      - **Structural observation (designer; two candidate explanations, not yet verified).** v0.5's single estimator
        on a 56% `D_derive` gave a median of 5; in v0.6 at ω = 1 each training fold holds roughly half of the rows, yet
        the median is 3. Possible causes: (1) the atom-cluster split cuts conflicts that arise between different,
        rule-linked atoms (R1, R3, R4) across the folds; (2) a larger ω raises the number of reports per atom, so facts
        are more often supplied by several reports and fewer are singly supplied (only singly supplied facts can be
        implicated). Both can be separated by a truth-free structural measurement.
      - **The truth-free diagnosis (author's decision; `prereg/v06/DIAGNOSIS_blame.json`, m = 4, the same 100 worlds,
        all 12 ω).** Median C: no split (one estimator on the whole `D_derive`) 4.5 at ω = 0.56, 5.0 at 0.60, 6.0 at
        0.72, 7.0 at 0.88, 8.5 at 1.00; a random half of the report rows (not atom-clustered) 2.0–2.5, 3.0, 4.0,
        4.0–4.5; the atom-cluster folds 1.5, 2.0, 2.5, 3.0.
        - **The volume effect dominates.** Halving the training data roughly halves C; even a random half reaches at
          most 4.5 at any ω.
        - **The clustering effect (H-A) is secondary but real.** 68% of the potential rule instances are cut by the
          two-fold atom split (R2, R3, R5: 50% head cut; R4: 25% head cut and 50% premises cut; R1 retained by
          construction), the shares expected from a random two-fold assignment. Derived conflicts at ω = 1: 4153 with no
          split, about 1233 in a random half, 560 in an atom-cluster fold; most derived conflict channels come from R4.
          The implicated reports at ω = 1: 7079 with no split, about 3775 in a random half, about 2421 in an
          atom-cluster fold.
        - **H-B is not supported.** With no split, the share of singly supplied facts stays flat across ω (about 0.76;
          POS 0.53 → 0.56, NEG 0.91 → 0.85); the per-source median share of reports on singly supplied facts falls
          mildly (0.54 → 0.46). C with no split grows almost in proportion to the reports. The reporting mechanism meets
          the standard without a split from ω = 0.60.
      - **Decision after the diagnosis (author, 2026-11-30): F-fold atom-cluster cross-fitting, as a last bounded
        feasibility review; deferring H3 to v0.7 is the prespecified exit gate.** Not yet a final design decision.
        - **Why.** The diagnosis separated the causes: the problem is first of all that two-fold cross-fitting halves
          the training data, not the report-generating mechanism. Rule-linked clusters alone are not a solution (even a
          random half stays below 5), and combining them with more folds would change two things at once.
        - **Hidden cost.** With F independently assigned folds, two linked atoms fall into different folds with
          probability 1 − 1/F (0.50 at F = 2, 0.80 at F = 5), which can worsen the R1-2 dependence: evaluation claims can
          have rule-linked atoms in training. So success needs more than c_s ≥ 5; the R1-2 null family must pass too.
        - **A. The split.** F-fold atom-cluster cross-fitting: both polarities and all source reports of one ground atom
          stay in one fold; each pass trains on F − 1 folds and evaluates one; every direct report is evaluated exactly
          once; the shared PCM fit as decided in R1-5.
        - **B. The density condition.** C_{w,f} = median_s c_{s,w,−f}, where −f is all training folds except the
          evaluation fold f. Condition: min over f = 1..F of median_w C_{w,f} ≥ 5. The smallest F of a prespecified grid
          that meets it is chosen, so the standard rests on every evaluation pass's training sufficiency, not on the
          average training volume.
        - **C. The world statistic.** AUC^macro_{w,a} = (1/F) Σ_f AUC^macro_{w,a,f} for a = L, S, E; for H3,
          Δ_{w,H3} = (1/F) Σ_f (AUC^macro_{w,L,f} − AUC^macro_{w,S,f}). The folds are not independent experimental units;
          each world stays one statistical unit. The evaluation scores of different training models are never pooled
          into one set; the prespecified equal-weight mean of the fold-level macro-AUCs is kept.
        - **Four mandatory safeguards, all required:** training sufficiency (median C ≥ 5 in every training pass);
          evaluation sufficiency (correct and wrong claims in OC, OR and D in every fold); the R1-2 null family passes
          under the new F and split algorithm; the joint H1 → H3 power is recomputed with the new fold structure. An
          undefined fold is never dropped from the mean, and the remaining folds are never reweighted; eligibility and the
          sample size are recomputed for the new F.
        - **Symbols.** F is the number of folds; P is the number of permutations of the shuffled arm (formerly K in
          this plan; renamed so that the two are not confused).
        - **Not now: rule-linked clusters.** Not rejected, but there is not enough evidence to require them; the size
          distribution of the connected components would come first (a giant component could make F balanced folds
          impossible), and adding them would change two variables at once. Order: first the feasibility of the F-fold
          atom-cluster design, then its null-family behaviour; if it fails, rule-linked clusters are not added
          automatically to rescue it.
        - **The exit gate (4), prespecified.** H3 is no longer tested confirmatorily in v0.6 if any of these occurs: no F
          of the prespecified grid meets c_s ≥ 5; training sufficiency is met but the evaluation folds are too small; the
          R1-2 null family fails; the recomputed joint power target cannot be met; solving these requires changing the
          world-generation mechanism and the experimental architecture together. Then the independent v0.7 generator is
          designed with cross-fitting in mind, so that H3's training/evaluation separation fits the synthetic world from
          its generation onwards. H1's status in v0.6 is then examined separately: deferring H3 does not mean that H1
          automatically stays sound.
        - **ω and the F grid (author, 2026-12-01).** ω = 1.00, fixed (only F is searched; the two variables are never
          searched together); m = 4; every eligible report and feature row is in `D_derive`; `D_validate` is unused.
          ω = 1 keeps v0.5's latent generation mechanism but not its observation scope, so no historical experimental
          equivalence is claimed. G_F = {2, 3, 4, 5, 6, 7, 8}: F = 2 stays as the reference of the known design (a
          consistency check against C = 3.0 at ω = 1); 7 is included so that no value is skipped. Training sufficiency
          is not assumed to improve monotonically with F; every F is measured.
          - **Selection rule:** F* = min { F ∈ G_F : E_train(F) and E_eval(F) }. E_train: median_w C_{w,f} ≥ 5 in every
            training pass. E_eval: in every evaluation fold of every world, each of OC, OR and D holds at least one
            correct and one wrong claim; a separate sealed module checks it and releases only eligible or not and the
            failing component (no counts of correct or wrong claims, no claim identities, no score–truth mappings).
          - The same 100 development worlds for every F; the split algorithm, the seeds and the balancing procedure are
            fixed in advance; split seeds are never changed to make an F look better.
          - **Order:** training and evaluation sufficiency now; the R1-2 null family after F is chosen; the D5 joint power
            after the null family passes; the freeze after every condition passes.
          - **If no F meets both conditions:** the design is not frozen; a new methodological review; the threshold is not
            lowered and the grid is not extended. That F = 8 meets training sufficiency is not a success on its own if
            the evaluation folds become too small.
          - **How E_eval(F) is judged (author, 2026-12-01; fixed before any eligibility rate was seen).**
            I_{w,F} = 1 iff every one of the F evaluation folds of world w holds at least one correct and one wrong
            claim in each of OC, OR and D; p̂_F = (1/100) Σ_w I_{w,F}; E_eval(F) iff p^sim_{L,F} ≥ 0.50.
            - p^sim_{L,F} is the one-sided Wilson lower bound at level 1 − 0.05/7 (Bonferroni over the seven
              candidate F, simultaneous one-sided 95%; it does not require the F to be independent). With 100
              development worlds this needs at least 63 eligible worlds for an F (59 without the correction).
              Designer's check: z = 2.449998, 63 → 0.5075, 62 → 0.4975.
            - Why 0.50 (author): the chosen F must keep evaluation sufficiency in at least half of the world family to
              be generated; 100 of 100 is needlessly strict (D2.4 already removes ineligible worlds); a higher threshold
              such as 0.80 has no independent justification.
            - The condition applies to each candidate F; F* is the smallest F with E_train and E_eval (designer's
              reading of the boxed "min over F" in the author's text, reported to the author).
            - **D5.4:** the chosen F's corrected bound is the p_L of the attempt cap: M = ⌈2N / p^sim_L⌉.
            - **Reporting:** per F only the number of eligible worlds, the eligibility rate, the number of worlds in
              which OC, OR or D failed (not mutually exclusive: a world can fail in several components) and E_eval
              pass or fail; never counts of correct or wrong claims, claim identities or score–truth mappings.
            - **Boundary (author):** passing E_eval does not show that the whole world family is represented; it
              conservatively supports that the prespecified eligibility definition holds in at least half of it.
          - **Result (2026-12-01): F* = 4.**
            - Training sufficiency (`prereg/v06/FOLD_STUDY_train.json`; m = 4, ω = 1.00; 100 worlds, all valid;
              truth-free): min over folds of median_w C_{w,f} = F 2: 2.5 (folds 2.5, 2.75); 3: 4.25; 4: 5.0 (folds 5.5,
              5.5, 5.0, 5.0); 5: 5.75; 6: 6.0; 7: 6.5; 8: 6.5. E_train first holds at F = 4.
            - Evaluation sufficiency (`prereg/v06/FOLD_STUDY_eval_sealed.json`, sealed): 100 of 100 worlds eligible at
              every F, no component failure; p^sim_L ≈ 0.94 ≥ 0.50, so E_eval holds at every F.
            - By the rule, F* = 4. **No margin:** two folds sit exactly at 5.0, as v0.5's m = 4 met its density rule
              with no margin (post-run audit A2). The rule says ≥ 5, so F = 4 passes; choosing a larger F for a margin
              would be a post-hoc choice.
            - At F = 4 an evaluation fold holds a median of 125 reports (at least 79); the median of the smallest
              per-source report count is 11 (at least 5).
            - Consistency: with the balanced assignment F = 2 gives 2.5 / 2.75; the ω study's independent draws gave
              3.0 / 3.0 (close, not identical; a different assignment procedure).
            - **F = 4 is fixed (author, 2026-12-01).** Known information: "F = 4 met the training sufficiency
              condition in two folds exactly at the threshold, 5.0. There is no safety margin. Larger F values produce
              higher training sufficiency, but they were not preferred, by the prespecified rule of the smallest
              eligible F." A known sensitivity of the design, not a failure.
          - **Order of work (author, 2026-12-01).** N is both the output of the power analysis and a structural input of
            a null experiment; this dependence is neither hidden nor removed by redefining R1-2.
            1. The R1-3 source-level plasmode (F = 4, ω = 1, m = 4, the new cross-fitting structure; prespecified
               estimator-noise and dependence scenarios; fully independent of real system AUCs) gives a provisional N₀,
               the eligibility bound p_L and M₀ = ⌈2N₀ / p_L⌉.
            2. The R1-2 null family: every independent complete null experiment holds N₀ eligible worlds and runs the
               full H1 → H3 sequence; pass criterion: one-sided 95% Wilson upper bound ≤ 0.10; the unit is the complete
               null experiment.
            3. The final D5: P(R1 ∩ R3) ≥ 0.80; the final N and M.
            4. N consistency: if the final N equals N₀, the null-family result stands; otherwise R1-2 is rerun with the
               new N. No freeze without a validated null family.
            - If R1-2 fails, N is not changed to make it pass; a new methodological review follows. A larger final N
              does not make an earlier null-family result automatically valid for it.
          - **Designer's plasmode specification, DRAFT awaiting the author (2026-12-01).** Every element below is a
            proposal; nothing is coded before the author approves.
            - **Population.** The 100 development worlds of the F study (m = 4, ω = 1, F = 4, balanced folds, split seed
              720000 + i). A simulated experiment of size N draws N worlds with replacement from them, with fresh
              synthetic randomness per draw.
            - **Kept real (structure and labels):** each fold's claim universe and groups; the max–min derivation
              structure; which sources report each relation fact; the training-fold report counts n_s and blame counts
              c_s; the reference truth labels (an allowed input under D5.1, read only inside a sealed runner).
            - **Synthetic, with their relation to truth set only by parameters:**
              - *Learned source degrees (the H3 effect, source level as R1-3 asks).* c̃_s ~ Binomial(n_s, b_s) and
                d̃_s = (n_s − c̃_s + 1)/(n_s + 2), the S-12 formula. The blame rates are b_s = b̄_w · g_κ(e_s), with b̄_w =
                Σ_s c_s / Σ_s n_s the world's real blame rate (truth-free anchor of the estimator noise and of the low-c_s
                tail), e_s the source's error share on its training reports (from the labels), and g_κ normalized to mean
                1. κ = 0: blame unrelated to accuracy ~~(the H3 null)~~ (corrected, plasmode question 3: the
                opportunity-conditional blame null, not identical with the H3 null); κ > 0: more blame for more errors.
                - **Decided (author, 2026-12-01; plasmode question 3 of 3): option (i), the blame opportunity is the
                  singly supplied training reports only.** (The author's first answer put both S-12 conditions into the
                  opportunity; the designer showed that this gives M = C, so c̃_s = c_s and d̃_s = d_s for every κ: κ
                  loses its effect and the plasmode's L arm becomes the real learned arm, which D5.1 and R1-4 forbid
                  outside the null-family runner. The author corrected it.) The two conditions have different roles:
                  (1) opportunity: the fact is supplied by that report alone; this sets the candidate pool of the
                  synthetic blame mechanism; (2) actual implication: removing the report changes the conflict set; this
                  sets which reports the real S-12 actually implicates.
                  - **Definitions** (per training fold): n_s, all training reports of source s; M_s, the reports of s
                    whose fact is supplied by that report alone; W_s, the reference-wrong reports in that pool; c_s, the
                    reports the real S-12 implicates. M = Σ M_s, W = Σ W_s, C = Σ c_s. Invariants: 0 ≤ C ≤ M and, per
                    source, c_s ≤ M_s; a violation fails the run. (Designer: M_s is computed with the frozen estimator's
                    own supply count, so that the implicated reports lie in the pool by construction.)
                  - **Order:** (1) M_s from the reporting structure only; (2) C from the real S-12 run; (3) the sealed
                    runner reads the reference labels and computes W_s and W; (4) the synthetic blame draws. The pool is
                    built independently of the truth labels.
                  - **Model:** r = e^κ. Unsaturated: π₀ = C / (M + (r − 1)·W), π₁ = r·π₀; c̃_s = Binomial(M_s − W_s, π₀)
                    + Binomial(W_s, π₁); Σ_s E[c̃_s] = C. C is the expected total to be kept, not a total fixed in every
                    draw. d̃_s = (n_s − c̃_s + 1)/(n_s + 2) with the real n_s in the denominator (M_s and n_s are never
                    confused: the first counts blame opportunities, the second the real report coverage of the S-12
                    degree).
                  - **Saturation (author's correction of the designer's wording):** saturation does not start merely
                    because C > W; it starts when the requested π₁ would exceed 1. Unsaturated iff r·C/(M + (r − 1)·W) ≤ 1;
                    saturated iff C > W and r > (M − W)/(C − W); then π₁ = 1 and π₀ = (C − W)/(M − W), and the expected
                    total is again C. κ > 0 alone does not mean a saturated mechanism. κ sets the requested risk ratio;
                    after saturation the realized risk ratio is bounded.
                  - **Boundary cases:** M = 0: C must be 0, all synthetic blame counts 0. C = 0: π₀ = π₁ = 0. C = M: every
                    opportunity is blamed, κ has no effect. W = 0: no wrong opportunity, κ cannot change the
                    distribution; π₀ = C/M for every κ (π₁ is not used in that fold). C > W: saturation only from the
                    threshold above. c_s > M_s: invariant violation, the run fails. M_s = 0: e_s is undefined, the source
                    is outside the opportunity distribution and c̃_s = 0.
                  - **g_κ in both regimes (author):** e_s = W_s/M_s, ē = W/M (weighted by M_s, not equal-weighted over
                    sources); r_eff = π₁/π₀; g_κ^eff(e_s) = (1 + (r_eff − 1)·e_s) / (1 + (r_eff − 1)·ē). Unsaturated
                    r_eff = e^κ; saturated, the bounded realized risk ratio. So b_s = (C/M)·g_κ^eff(e_s), and the
                    two-binomial model and the g_κ notation agree in both regimes. (Designer's completion of the limits:
                    π₀ = 0, i.e. κ = +∞ with C ≤ W, gives g^eff(e) = e/ē; C = 0 gives b_s = 0 whatever g.)
                  - **Range:** κ ∈ [0, +∞]. κ = 0: correct and wrong opportunities blamed with the same probability C/M;
                    κ > 0: the blame risk of wrong reports rises; κ = +∞: the highest possible concentration on wrong
                    reports.
                  - **κ = 0 is not identical with the H3 null (author).** At κ = 0, E[c̃_s]/n_s = (C/M)·(M_s/n_s): if the
                    sources' opportunity rates M_s/n_s are related to their real reliability, the learned degrees can
                    carry that structure. κ = 0 means no blame discrimination conditional on opportunity; the H3 null
                    means that source identity carries no source-specific accuracy information once reporting
                    opportunity and coverage are controlled. They are different hypotheses. Hence: κ = 0 is called the
                    **opportunity-conditional blame null** in the plasmode; the statistical size of H3 is measured
                    separately in the sealed R1-2 null family, where the differences in M_s/n_s and coverage are handled
                    as prespecified strata. Otherwise the information carried by the opportunity structure could be read
                    by mistake as the learning signal of the blame mechanism. (Designer's consequence: the plasmode's
                    rejection rate of the H3 test at κ = 0 is reported under that name, not as the size of H3; the same
                    holds for the family-wise error of H1 → H3 computed at κ = 0.)
                  - **Accepted model limitation (author):** the independent-blame model does not reproduce all the
                    internal dependences of the real S-12; a report's being wrong can affect the implication of a report
                    that conflicts with it, while the two-binomial model treats reports as independent Bernoulli trials.
                    The opportunity structure, the expected total blame and the per-source evidence distribution on the
                    real opportunities are kept; the dependence between reports inside conflict sets is not. The
                    world-level conservative variance scenario does not solve this automatically; the limitation stays
                    among the methodological constraints of D5.
                  - Author's verdict: "The first condition defines the opportunity pool, the second the actual choice of
                    the real S-12. Combining them collapses the model; separating them gives κ a real control function."
                    Together: λ_T controls the relation of class typicalities to truth, κ the blame risk of eligible
                    reports by their truth status; the two mechanisms have separate null points, separate positive
                    signals, and both are sealed.
              - *Class typicalities.* The real multiset of a world's typicality values is reassigned to its class units
                through a latent variable whose association with the class atom's truth is a parameter λ (the D5.1
                note: the pairing of real claims with real degree values is never kept, because that pairing is the real
                AUC).
                - **Decided (author, 2026-12-01; plasmode question 1 of 3): the reassignment function and its scope,
                  option (a), the whole world.** Notation: the parameter is written λ_T, because λ already denotes the
                  scoring cut level (R1-5).
                  - Decision text: "Class typicalities are reassigned, for each simulated world, among all 60 class
                    units according to the global ordering of Z scores built from their reference truth values. One
                    independent noise vector is drawn per world, and the same reassignment is used in every evaluation
                    fold. No within-entity stratification is applied. This choice removes, at λ_T = 0, the systematic
                    pairing between the real typicality values and the claims. In exchange, the real entity-level
                    class-typicality profiles are not kept; this limitation is stated explicitly in the interpretation
                    of the D5 plasmode."
                  - Mechanism: for each class unit u, Z_u = λ_T·T_u + ε_u, with T_u ∈ {0, 1} the reference truth of the
                    class atom (read only inside the sealed runner) and ε_u ~ N(0, 1) independent. The units are sorted
                    by Z, and the world's real typicality values, sorted, are assigned in the same order (the smallest
                    Z takes the smallest value). The values stay positive, so the claim universe and the groups do not
                    change. (At the v0.5 world size: 20 entities × 3 classes = 60 class units, all OC claims.)
                  - Meaning: λ_T is the standardized separation of the latent Z between true and false class units (d′
                    of the equal-variance binormal ROC model); AUC_Z = Φ(λ_T/√2), independent of the world's share of
                    true class atoms, so λ_T has the same statistical meaning in every world. λ_T = 0: expected AUC
                    0.50; λ_T > 0: true class claims take higher typicalities; λ_T → +∞: true class claims take the
                    highest values. λ_T < 0: Z(−λ_T; T) = λ_T·(1 − T) + ε − λ_T, and a constant shift does not change the
                    ordering, so −λ_T is the same mechanism with the truth labels flipped (false class claims take the
                    higher values; λ_T → −∞: they take the highest). Whether negative values enter the allowed range
                    is plasmode question 2.
                  - Technical condition (author): if the real typicality values have no ties, their ordering keeps
                    the ordering of Z exactly; with tied values the tie-aware AUC must account for the ties. The
                    theoretical relation Φ(λ_T/√2) and the AUC computed in a finite sample are kept apart.
                  - Two implementation safeguards (author): (1) the reassignment is made once per simulated world
                    draw: one ε vector for the 60 units, the resulting assignment used unchanged in all four
                    evaluation folds; no redraw per fold, which would change the design of shared PCM typicalities;
                    (2) all 60 values are in one ordering pool: no grouping by entity, no stratification by base class,
                    no other hidden constraint that narrows the scope of the reassignment.
                  - Stated limitation (author): an entity can receive two high typicalities or none, so the real
                    structure of within-entity class profiles is not kept. This can affect the structure of class
                    claims formed by R1 derivations and of the derived claims of the D component. The conservative
                    world-level variance scenario of D5 can take this variability into account, but it is not on its
                    own evidence that structural realism is kept; it is recorded as an explicit limitation of the
                    plasmode.
                  - Author's reason: "First we must build a null point cleansed of the real pairing. Keeping the
                    entity-level structure may look more realistic, but what we want to control here is exactly the
                    learning signal independent of the pre-existing information that structure carries."
              - The equal arm uses c = median of d̃; the shuffled arm P permutations of d̃.
            - **Scenarios.** H3 boundary: κ = 0 at realistic levels. H1 boundary: scores permuted within each component
              with the tie multiplicities kept. Alternatives: κ and λ set so that the mean world-level Δ_H3 = 0.020 and the
              mean macro-AUC_L = 0.556 (if the agreement structure alone already exceeds 0.556, the lowest reachable value
              is used and this is reported as a boolean). Conservative variance: ~~a world-level random effect on κ that
              doubles SD(Δ_H3,w)~~ the two-fold SD variance stress scenario for H3 (decided below, 2026-12-01) (R1-3,
              item 4); ~~N₀~~ N_joint is read from this scenario (R1-3, item 6).
              - **Decided (author, 2026-12-01; the conservative variance scenario): option (c), deviation doubling,
                named the two-fold SD variance stress scenario for H3, not a world-level random effect on κ.** The need
                is not to discover a new blame mechanism but to measure the joint H1 → H3 power and N_joint when the
                prespecified SD(Δ_H3,w) doubles. The two-fold SD target of R1-3 is numeric, and there is no reliable
                anchor for the real-world mechanism it would come from; (c) measures it without hiding the assumption
                and applies the target exactly.
                - Rejected (author): (a) the log-normal κ effect is more mechanistic and elegant, but (κ̄, τ) may fail
                  to meet both the mean and the SD, and then the conservative scenario is undefined; (b) the two-point
                  mixture sets a sharper heterogeneity assumption (no learning in some worlds, strong in others), and
                  how much of the mixture goes to which worlds is a further model assumption; its "largest possible
                  spread" claim should not be taken as certain without optimizing the reachable bounds of Δ(κ) and the
                  mixture parameters explicitly. (a) and (b) stay out of the main power calculation, possible later
                  mechanism studies.
                - Why (c) (author): it applies the required variance stress directly; it keeps the standardized shape
                  of the distribution, its skewness and kurtosis; macro_L stays fixed and the correlation of Δ and
                  macro_L is kept, so the H1 gate behaves the same while H3's variance sensitivity is examined. Nuance:
                  a t-test's power is not only mean and SD; shape and tails matter too; (c) changes only the scale,
                  not the shape.
                - **Transformation:** ~~Δ^(2SD)_{w,b} = 0.020 + 2·(Δ_{w,b} − Δ̄_ref)~~ Δ^(2SD)_{w,b} = Δ̄_ref + 2·(Δ_{w,b} −
                  Δ̄_ref) (centre decided by the author with the implementation contract, 2026-12-01), with Δ_{w,b} the
                  world-level values of the calibrated joint H1–H3 scenario and Δ̄_ref the mean of the calibrated
                  reference (power) bank before the transformation.
                - **Rules:** (1) the transformation is made once, before the N grid and the 2,000-experiment
                  resampling start; no re-centering per N or per experiment. (2) The macro_L values used for H1 are
                  not changed; the H1-only scenario and the π dilution are not affected. (3) The joint H1–H3 power
                  curve is reported at 1× SD and at 2× SD; N_joint is read from the 2× SD curve. (4) Validity check:
                  the implied shuffled-arm value AUC_S′ = macro_L − Δ^(2SD) must satisfy 0 ≤ AUC_S′ ≤ 1 in every world
                  draw; violations are never clipped (clipping would change the mean, the SD and the shape); if there
                  is a violation, (c) is described as a stress transformation at the level of the test statistic, not
                  as a plasmode that produces realistic AUC pairs. (5) The hidden AUCs, the transformed Δ values and
                  the intermediate values never leave the sealed boundary. (Designer's reading, author sees it: the
                  outcome of check (4) is an open boolean, because it decides how the scenario is described.)
                - **Honesty record (author):** this choice does not change the source-level g_κ blame mechanism (plasmode
                  question 3); it builds an extra variance stress test around the world-level H3 differences that
                  mechanism produces. The report must not say "world-level κ heterogeneity is modelled". Nor does the
                  transformation model the real dependences inside reports or conflict sets; that the independent blame
                  of single reports does not capture them is already an explicit limitation. The choice does not by
                  itself settle D5.3's two-scenario rule: keeping the H1-only and joint H1–H3 requirements apart and
                  N₀ = max(N_H1, N_joint) are revised explicitly in the preregistration (D5.3 as revised).
                - Author's preference: "Instead of inventing a world mechanism the present evidence does not support,
                  it applies the already accepted assumption 'the SD can double' directly, auditably and exactly."
              - **Decided (author, 2026-12-01; plasmode question 2 of 3): option (c).** The H1-only power target and the
                joint H1–H3 power target are two separate simulation conditions and are never presented as one joint
                alternative.
                - **Range:** λ_T ∈ [0, +∞] (λ_T = +∞: the true class units above the false ones, each group in ε order).
                  Negative values are not in the main plasmode's parameter space. Reason (author): a negative λ_T is
                  mathematically valid, but it builds a world in which class typicality systematically lifts wrong class
                  claims; using it only to pull the positive ordering signal of the OR and D components down to a total
                  macro-AUC of 0.556 tunes two opposite signals to cancel. The aim is to represent the smallest effect of
                  interest, not to produce artificially reversed class evidence. The negative side may later be examined
                  as a separate stress test.
                - **Assumption of λ_T ≥ 0 (stated as a limitation):** the class evidence is at worst uninformative over
                  the whole world. The mechanism has a partial reversal: a class atom true only through an R1 derivation
                  takes its typicality from the features of the entity's base class, so it can be low. Whether this
                  dominates over the whole world cannot be known without looking at the real pairing.
                - **Joint H1–H3 scenario (no dilution):** λ_T ≥ 0; κ set for E[Δ_H3] = +0.020; π = 0; the undiluted L–S
                  comparison that keeps the real H3 signal. If at λ_T = 0 the macro-AUC already exceeds 0.556, λ_T stays
                  0, and the H1 target is then met as "at least 0.556", not exactly 0.556; this is recorded. If the H3
                  target cannot be reached within κ's range, this is reported as a failure; the scores are never degraded
                  to hit the target.
                - **H1-only scenario (within-component score permutation, dilution π ∈ [0, 1]):** for each world,
                  evaluation pass and component, the claim set stays fixed, the marginal distribution of the scores is
                  kept, scores are reassigned only to other claims of the same component, the same claim indices and the
                  same permutation are used in the L, S and E arms (and in every permutation of the S arm), and the
                  permutation is not chosen by reference truth, source identity or score size. π = 0 keeps the original
                  synthetic score–claim assignment; π = 1 reassigns each component's scores fully at random (expected
                  component AUC 0.50, the H1 boundary already in the plan); intermediate values dilute the ordering
                  signal gradually. The reassignment is bijective, so every arm's score multiset and tie distribution
                  are kept. The size of the chosen subset and the rounding rule are fixed in advance.
                  - *Designer's rule for the subset (author sees it before freeze):* a component with n claims in a fold
                    gets k = ⌊π·n + 1/2⌋ claims, a uniformly random subset of size k drawn without replacement, and a
                    uniformly random permutation of that subset (fixed points allowed, so at π = 1 the expected AUC is
                    exactly 0.50); drawn once per simulated world draw, fold and component.
                  - *Calibration (author):* κ = 0 (the source-specific learning contribution held at its null
                    boundary); then λ_T and, if needed, π are set to reach E[macro-AUC_L] = 0.556, in a fixed order:
                    (1) measure the starting value at λ_T = 0, π = 0; (2) if it is below 0.556, try to reach the target
                    through non-negative λ_T; (3) if it is above 0.556, λ_T is fixed at 0 and π dilutes the score
                    relation; (4) if the target is reachable, the calibration ends; (5) if not, the target is reported as
                    failed, and the parameter range is never widened afterwards. The whole calibration stays in the
                    sealed runner; π, λ_T and the intermediate AUCs never leave it.
                - **N₀ = max(N_H1, N_joint)**, each from direct simulation (marginal powers are never multiplied):
                  N_H1, the sample needed in the H1-only scenario at the 0.556 target; N_joint, the sample that meets
                  P(R1 ∩ R3) ≥ 0.80 directly in the joint scenario.
                  - What this does and does not show (author): "If the H1 macro-AUC in the joint scenario is above
                    0.556, N_joint does not measure the power of the joint alternative in which exactly 0.556 and +0.020
                    hold at the same time." It meets two separate requirements: (1) the H1 test has enough power at its
                    smallest effect of interest; (2) the H1–H3 decision chain has enough power in the H3 alternative
                    scenario. This is not a one-to-one repetition of the joint smallest-effect estimand of D5.3; a
                    protocol that insists on both H1 = 0.556 and H3 = +0.020 in the same world would also have to show
                    that this joint scenario is reachable, which option (c) alone does not guarantee. D5.3 is therefore
                    restated as a two-scenario power requirement, and that it replaces the original joint condition is
                    not hidden (D5.3 below).
                  - *Designer's reading (author sees it):* the conservative variance scenario ~~(the random effect on κ
                    that doubles SD(Δ_H3,w), R1-3 item 4)~~ (since 2026-12-01 the two-fold SD variance stress scenario for
                    H3, R1-3 item 4) applies to the joint scenario, from which N_joint is read; the H1-only scenario is
                    not affected by it.
                - Author's reason: "We must not balance the architectural agreement effect artificially with reversed
                  class evidence. Instead, we should build H1's smallest effect of interest in a separate controlled
                  scenario and keep H3's source-specific signal in the undiluted joint scenario." This prevents both the
                  negative-λ_T problem and the H1 and H3 calibrations spoiling each other; the limitation on the joint
                  smallest-effect power stays visible in the preregistration text.
            - **Power and size.** N on a fixed grid {30, 40, …, 200}; 2,000 simulated experiments per N (Monte Carlo SE
              about 0.009 at a power of 0.80); P fixed for the plasmode at 100 permutations; N₀ = the smallest N whose
              lower 95% Monte Carlo bound of P(R1 ∩ R3) is ≥ 0.80; the sizes of the H1 and H3 t-tests at their
              boundaries and the family-wise error of H1 → H3 are reported.
            - **Designer's plasmode procedure, DRAFT (2026-12-01; the author sees it before freeze; the conservative
              variance scenario was decided by the author the same day: the two-fold SD variance stress scenario for
              H3).** It implements plasmode questions 1–3 and the items above; nothing is coded before the author has
              seen it.
              - **Measured cost (timing only, development worlds 0–2, fold 0 of F = 4; no AUC, no label):** the frozen
                max–min fixpoint takes 4–28 ms per arm and fold, the frozen cut sweep 78–243 ms, the S-12 estimator
                0.3–2.9 s per training fold. One simulated world draw needs 4 folds × (L + E + P = 100 S arms) = 408
                evaluations, about 2–11 s with the frozen fixpoint alone; 2,000 experiments over the N grid are out of
                reach that way. Hence the compiled evaluation and the banks below.
              - **Fixed real structure (computed once per world and fold by the sealed runner):** the training reports;
                the real S-12 run (n_s, c_s, C); the supply counts of the frozen estimator (M_s); the evaluation reports
                and the provenance of their relation units; the 60 class units with their typicality values; the claim
                universe and the groups (from an evaluation at a constant support, legitimate because the universe does
                not depend on the support, PLAN D2.3 C; the real learned support is never used for scores); the
                reference labels (claim correctness, T_u, W_s), read only here.
              - **Compiled max–min evaluation:** every support in (0, 1] gives the same initial fact set and therefore
                the same closure and the same ground rule instances (the common-universe invariant), so the instances
                are compiled once per world and fold and the fixpoint is evaluated vectorized over a batch of degree
                vectors (L, E and the P = 100 S arms). **Exactness guard:** in every draw the L arm of every fold is
                recomputed with the frozen `survival_fixpoint` and asserted equal (max and min only select values, so
                equality is exact); the cut sweep is not run in the plasmode (its equality with the fixpoint is
                asserted in every confirmatory evaluation).
              - **One synthetic world draw:** ε (60 values) → typicalities (λ_T, question 1); per fold, one uniform per
                opportunity report, a report blamed iff its uniform < π of its truth status (question 3; common random
                numbers, monotone in π₀ and π₁) → c̃_s, d̃_s; E = the median of d̃ (the c rule); S = P permutations of
                d̃; scores by the compiled evaluation; tie-aware AUC per arm and component; fold macro-AUCs; world
                statistics = means over the four folds: macro_L and Δ_H3 = macro_L − (mean over the P permutations of
                macro_S). H1-only: dilution after the scores (question 2), the subset order and permutation drawn per
                fold and component; subsets nested in π (the first k claims of one random order).
              - **Calibration:** per scenario a calibration bank of 20 draws per world (2,000 world draws) with common
                random numbers fixed for the whole calibration; the target is the mean over all world draws. Bisection
                on one parameter at a time, on a bounded scale: u = 1 − e^(−κ) ∈ [0, 1] (u = 1 is κ = +∞), A =
                Φ(λ_T/√2) ∈ [0.5, 1] (A = 1 is λ_T = +∞), π ∈ [0, 1]. Reachability is decided at the end points first;
                bisection stops when |mean − target| ≤ 0.0005 or after 40 halvings.
                - Joint: (J1) λ_T = 0, solve κ for mean Δ_H3 = 0.020; if the mean at κ = +∞ is below 0.020, the H3
                  target is unreachable (failure reported). (J2) if mean macro_L ≥ 0.556 at (κ, λ_T = 0), done ("at
                  least 0.556"); otherwise an outer bisection on λ_T with κ re-solved at every step; if at λ_T = +∞
                  the mean macro_L is still below 0.556, the H1 target of the joint scenario is unreachable (failure
                  reported) and the scenario runs at λ_T = +∞.
                - H1-only: the author's order (κ = 0; λ_T = 0, π = 0 start; λ_T if below; π if above).
                - Opportunity-conditional blame null: κ = 0 at the joint scenario's λ_T, no calibration.
                - H1 boundary: π = 1 applied to the H1-only draws.
              - **Power banks:** fresh draws on separate seed streams, 500 per world and scenario (50,000 world draws),
                held only in the sealed process's memory, never written.
              - **Experiments:** for each N of G_N = {30, 40, …, 300} (extended from 200: resampling is cheap, and N at
                +0.020 with a doubled SD may exceed 200), 2,000 experiments of N world draws (a world uniformly with
                replacement from the 100, then a bank draw uniformly); H1: one-sided one-sample t-test of macro_L
                against 0.50 at α = 0.05; H3, only after H1 is rejected: one-sided t-test of Δ_H3 against 0. Power =
                share of experiments rejecting; its lower bound = the one-sided 95% Wilson bound. N_H1 = the smallest N
                with the lower bound of P(R1) ≥ 0.80 in the H1-only scenario; N_joint = the same for P(R1 ∩ R3) in the
                joint scenario under the two-fold SD variance stress transformation (applied once to the joint power
                bank before the resampling; the 1× SD curve from the untransformed bank is reported too); N₀ =
                max(N_H1, N_joint). If no N ≤ 300 meets a requirement, "> 300" is
                reported and D5.3's budget rule applies (the author decides before freeze). The experiments reuse bank
                draws, so the Wilson bound slightly understates the Monte Carlo error; this is stated.
              - **Seeds (new range, unused in the repository):** numpy SeedSequence with entropy 760000 + i
                (calibration) and 770000 + i (power banks) for world i, spawn keys (scenario index, draw index);
                experiment resampling 780000.
              - **Estimated cost (to be measured by the implementation before the real run; timing only):** the
                compiled batch is expected at a few to a few tens of ms per fold, so one bank of 50,000 draws takes
                about 0.5–2 hours on one core, the exactness guard about as much again; with 12 cores the whole
                plasmode is expected within a few hours.
              - **Outputs:** only the open outputs of the sealed decision (as extended), in one JSON; the process log
                holds progress counters only.
              - **Implementation contract (author's conditions, 2026-12-01, closing five items before the hand-over to
                the coder; written by the designer; approved by the author the same day).** The author approved the architecture (common
                random numbers, separate calibration and power banks, one truth-access point) on these conditions. Not
                to be relaxed for performance: truth-label access, the sealing of synthetic performance results, the
                independent world unit.
                1. **Calibration algorithm.**
                   - Tolerances are on the target function, not on the parameter: κ: |Ê[Δ_H3] − 0.020| ≤ 0.0005; H1
                     (its own tolerance): |Ê[macro_L] − 0.556| ≤ 0.0005 in the H1-only scenario; in the joint scenario
                     the H1 condition is one-sided, Ê[macro_L] ≥ 0.556 (the smallest λ_T reaching it, "at least
                     0.556").
                   - Before any bisection, a monotonicity pre-scan on a fixed grid: u = 1 − e^(−κ) ∈ {0, 0.1, …, 1}; A =
                     Φ(λ_T/√2) ∈ {0.50, 0.55, …, 1.00}; π ∈ {0, 0.1, …, 1}. The target must be non-decreasing in u and
                     A and non-increasing in π along the grid, a reversal no larger than the tolerance 0.0005 not
                     counted. The end points must bracket the target; otherwise target_reached = false and no parameter
                     is forced. Bisection runs in the first grid cell that brackets the target; every midpoint value
                     must lie within its bracket's values ± 0.0005, otherwise calibration_valid = false and the
                     bisection result is not accepted.
                   - **Joint scenario, nested (author's algorithm):** for a κ candidate, λ*(κ) = 0 if Ê[macro_L](κ, 0)
                     ≥ 0.556; otherwise the smallest λ_T with Ê[macro_L] ≥ 0.556 (inner pre-scan and bisection on A); if
                     even λ_T = +∞ does not reach it, λ*(κ) = +∞ and the joint H1 flag is false. The path function
                     D(κ) = Ê[Δ_H3](κ, λ*(κ)) gets the pre-scan on the u grid and the bisection for 0.020. Final step:
                     both conditions are evaluated again at (κ*, λ*(κ*)).
                   - **H1-only:** κ = 0; start at λ_T = 0, π = 0; below 0.556 → pre-scan and bisection on A; above →
                     λ_T = 0 and pre-scan and bisection on π; unreachable → target_reached = false, the range is never
                     widened.
                   - Flags (open): target_reached and calibration_valid per scenario and target. A false flag: the
                     scenario's N is not produced; the predefined failure procedure (reported; the author decides
                     before freeze, as under D5.3's budget rule).
                2. **Calibration bank, power bank, independence.**
                   - Separate seed streams (calibration 760000 + i, power 770000 + i). The parameters are frozen in the
                     sealed process before the first power-bank draw is generated; in code, the power-bank generator
                     takes only a frozen parameter object returned by a finished calibration.
                   - **Calibration-internal precision rule (designer's reconciliation of "check the 0.0005 precision"
                     with "never retune from the power bank"):** both banks use the same 100 worlds, so the between-world
                     part of the target's variance is common to them; what separates them is the within-world synthetic
                     noise, SE_w = √(Σ_i s_i² / B) / 100, with s_i² the variance over world i's B calibration draws. At the
                     solution, |Ê_cal − target| + 2·SE_w ≤ 0.0005 is required; otherwise the calibration bank grows by the
                     fixed rule 20 → 40 → 80 → 160 draws per world (new draws extend the same seed streams, so earlier
                     draws and the common random numbers are kept) and the calibration is rerun; not met at 160 →
                     calibration_precise = false (a false flag as above). All of this happens before the power bank
                     exists.
                   - **Power-bank verification, pass/fail only:** |Ê_power − target| ≤ 0.0005 for each calibrated
                     two-sided target, and Ê_power[macro_L] ≥ 0.556 − 0.0005 for the joint H1 condition. A failure:
                     verified = false (open), that scenario's N is not produced, the predefined failure procedure. The
                     parameters are never re-tuned from power-bank results.
                3. **World level and draw level.**
                   - The bank has two levels: the world level (the 100 development worlds, the independent units, with
                     their fixed real structure) and the draw level (500 independent plasmode randomizations per world
                     and scenario). 500 draws of one world measure that world's conditional synthetic variability; they
                     do not stand in for world-level heterogeneity.
                   - One experiment: (1) N world units sampled with replacement from the 100 (resampling from the
                     empirical world distribution, stated as such, not independent world generation; for N > 100,
                     worlds necessarily repeat); (2) one bank draw per sampled unit, drawn without replacement within a
                     world that repeats (distinct plasmode randomizations); (3) the L, S and E arms of a draw share its
                     inputs and randomness; (4) the sequential H1 → H3 test; (5) the experiment's single outcome is the
                     relevant rejection event (P(R1 ∩ R3): H1 rejected and then H3 rejected; for N_H1: H1 rejected).
                   - Limitation: the world-level heterogeneity is represented by 100 worlds; power at N > 100 treats
                     their empirical distribution as the population.
                   - 2,000 experiments per N and scenario, independent with-replacement resamples of the bank (the
                     Wilson assumption holds conditional on the bank); the 1× and 2× SD curves use the same experiment
                     indices (paired), each with its own Wilson bound; independent resampling streams per N (seed
                     780000, spawn key (N)).
                   - Decision rule: LCB_Wilson,95%(P) ≥ 0.80, one-sided, z = 1.6449; at 2,000 experiments this needs at
                     least 1,630 successes (LCB 0.80030; 1,629 gives 0.79978). The bound covers the Monte Carlo
                     uncertainty of the 2,000 resamples given the bank, not the finiteness of the bank; stated in the
                     report.
                   - N grid {30, 35, 40, …, 300} (step 5, 55 values). N_req = the smallest grid N at which the LCB is ≥
                     0.80 and stays ≥ 0.80 at every larger grid N (no decision on a single chance crossing). Open
                     boolean "power curve monotone within Monte Carlo error": false if some N1 < N2 has P̂(N1) − P̂(N2) >
                     2·√(SE1² + SE2²); if false, the adequacy of the bank is examined (reported; the author decides
                     before freeze). N_joint is read from the 2× SD curve; an N read from 1× SD is never used as the
                     conservative sample size.
                4. **The AUC_S′ gate (mandatory).**
                   - AUC′_S,w,b = macro_L,w,b − Δ′_w,b, on unrounded numbers; Valid_S′ = (0 ≤ AUC′_S,w,b ≤ 1 for every w,
                     b). The reference centre is fixed once, never recomputed per world or per N.
                   - true: the 2× SD stress transformation is valid in the AUC range; the power calculation continues.
                     It shows only that the transformed macro-AUC values lie in the allowed range; it does not prove a
                     plasmode mechanism realizable at the score level; the scenario stays a post-AUC, statistic-level
                     variance stress transformation.
                   - false: the 2× SD scenario is invalid at the AUC level; N_joint is not produced; the predefined
                     failure/budget procedure follows; values are never clipped. (Designer: the statistic-level
                     transformation is not computed as a separate analysis in this run; that would need the author's
                     decision.)
                   - The centre Δ̄_ref: decided below.
                5. **D5.3:** the revised D5.3 text states the H1-only requirement N_H1, the joint requirement N_joint and
                   N₀ = max(N_H1, N_joint); added there: the decision rule LCB ≥ 0.80, the "stays above" rule, H1-only at
                   exactly 0.556 (within tolerance) and the joint scenario at "at least 0.556".
                6. **The truth-access interface (author's contract).** T_u, W_s and the evaluation-claim correctness come
                   only through the sealed label interface; M_s and M from label-free structure (the frozen estimator's
                   supply counts); c_s from the real S-12. Rules: (1) the only API that can reach the raw labels; (2)
                   development code, world objects passed outward and data structures never carry label columns; (3) its
                   return values live only in the sealed runner's memory; (4) labels are never logged, serialized,
                   written to disk or put into error messages; (5) label reads may be vectorized. The interface is
                   owned by the sealed evaluators, not a general helper callable from outside: an object constructed
                   only inside a sealed runner's entry point from the World it alone holds (the eligibility runner and
                   the plasmode runner both construct it; the present module-level `claim_labels` becomes its method).
                   AUCs computed from labels stay inside the sealed boundary too; one access point alone does not make
                   later computations sealed, so the output writer has a key allowlist. Enforced by tests: the import
                   graph (only sealed runner modules reach the interface), an AST scan of the sealed modules (no print,
                   logging, json, pickle or open except the single output writer; raise statements with constant
                   messages only) and the output-key allowlist.
                - **Implementation record (coder, 2026-12-01; read against this contract by the designer; the author sees
                  it).** Code: `audit/v06/plasmode/` (runner `py -m audit.v06.plasmode.runner`), `audit/v06/sealed_labels.py`,
                  `audit/v06/ttest.py`, tests `tests/test_v06_plasmode_*.py`; `sealed_eligibility` now takes its labels
                  from the interface. Interpretations:
                  1. The AUC is a vectorized mid-rank Mann–Whitney computation, tested equal to `tie_aware_auc`; fold
                     macros are floats.
                  2. Exactness guard: in every power-bank draw (every fold's L arm against the frozen fixpoint); in the
                     calibration, at the final point only, by recomputing every calibration draw there with the guard on
                     and asserting equality with the cached values (at every bisection midpoint it would cost about 86
                     CPU-hours).
                  3. Bisection does not stop at the first midpoint within the tolerance if the precision rule fails
                     there and could still hold at this bank size; it keeps halving (≤ 40). The tolerance is never
                     loosened.
                  4. The joint H1 condition's precision rule: Ê − 2·SE_w ≥ 0.5555 and Ê ≥ 0.556.
                  5. The monotonicity pre-scan compares each grid value with the running extreme of the earlier values,
                     not only with its neighbour (stricter).
                  6. A false flag of the joint scenario, including an unreachable joint H1 condition (λ* = +∞), means J is
                     not run and N_joint is not produced (contract item 1; it supersedes the draft's "the scenario runs at
                     λ_T = +∞").
                  7. H and HB compute only the L arm (only R1 is needed); the RNG consumption order is unchanged.
                  8. The new AST scan covers `plasmode/*.py` and `sealed_labels.py`; the earlier `sealed_eligibility`
                     console is outside it (its messages carry counts, never labels); the truth-read rule covers it.
                  9. (Designer's edit.) A failed run prints a constant line plus the exception's class name from a fixed
                     list ("other" otherwise), never the exception's message.
                  10. The side of an unreachable H3 target and the K0 reference (author's decision below), as operationalized:
                      the checks in the order H1 gate → monotonicity → end points; an ambiguous end point grows the
                      calibration bank (internal state, never an output code); the K0 reference of the above case is
                      calibrated on the joint scenario's calibration bank at its final size; `reachable_H3_target` is the
                      joint h3 flag (`not_applicable` gives true even if the later bisection fails, which its own flags then
                      show); `run_reference_above` stays the status if K0's power-bank verification fails (its curves are then
                      not released); the long constant `k0_label` passes the allowlist through an exact-match constants
                      parameter, the identity-string refusal unchanged for every other string.
                  11. (Designer's fix of an inconsistency in the designer's own operationalization, raised by the coder.) In the H1-gate
                      case the designer had written `k0_status` = not_run, which made `not_run_h1_gate` unreachable. Following
                      the author's "if the H1 condition cannot be met at κ = 0, K0 cannot run either, and this is reported":
                      in the gate case, if the inner H1 solve at u = 0 is unreached, `k0_status` = not_run_h1_gate (with K0's
                      H1 flags target_reached false, calibration_valid true); if the gate fires only at a larger u, not_run.
                  12. (Designer, on the coder's second question.) The gate stays over every u of the outer grid, although it
                      is stricter than looking only at u*: the end-point classification needs the monotonicity of D along κ
                      confirmed first (author), and D is undefined where the H1 condition cannot be met.
                  13. (Run 2 contract, coder.) TOL_H1 = 0.0014 and TOL_H3 = 0.0005 as named constants; `solve` takes its
                      tolerance as a required keyword (no silent default); SIZES = (20, 40, 80, 160, 320, 640); the open
                      design constants `tolerance_h1`, `tolerance_h3`, `calibration_bank_max` under `sizes`; the final bank
                      size stays sealed; at 640 draws the cache keeps the fixed pre-scan grid points and drops old bisection
                      points (memory; recomputed from the same seed streams if asked again, so results do not change).
                  14. (Designer, before run 2, on the coder's questions; no new information.) (a) The joint scenario's inner
                      one-sided H1 solve searches with the resolution band TOL_H3 (stop at the first λ_T with 0.556 ≤ Ê ≤
                      0.5565), while every H1 precision rule, pre-scan and midpoint check keeps TOL_H1. Reason: with the
                      0.0014 band, λ*(u) could sit anywhere in a wider band from one u to the next and make the outer path
                      D(u) wobble by more than its 0.0005 monotonicity tolerance, a spurious "indeterminate". A finer search
                      resolution is never a looser condition; this supersedes the designer's reading that listed the inner
                      stopping band under TOL_H1. (b) The K0 reference of the `above` case follows the same growth rule: an
                      `above` result whose K0 reference is reached and valid but not precise grows the calibration bank
                      (up to 640); still not precise at 640 → `not_run`. Reason: the frozen rule "no parameters go to a
                      power bank before the precision check passes; precision re-evaluated after each growth" applies to
                      K0's parameters as to H's and J's; without it K0 would be judged at whatever bank size first settled
                      the side. Tests: `tests/test_v06_plasmode_band_growth.py`; v06 tests 343 OK; the freeze manifests
                      verify.
                - **Run 1 of the sealed plasmode (2026-12-01, code `ca29ea5`, `--workers 12`, 983 s; output
                  `prereg/v06/PLASMODE_sealed.json`, sha256 7c901a20…7697d9; open outputs only).** Both calibrations reached
                  their targets with valid monotonicity checks: J: h3 reached, valid, precise; J: h1 reached, valid, NOT
                  precise; H: h1 reached, valid, NOT precise (`h3_unreachable_side` = not_applicable; `reachable_H1_target`
                  and `reachable_H3_target` true). The calibration-internal precision rule failed for the H1 condition in
                  both scenarios at the largest calibration bank (160 draws per world), so no frozen parameters, no power
                  bank, no curves and no N (N_H1, N_joint, N₀ "not_produced"; `k0_status` not_run). This is the
                  predefined failure path; the author decides how to proceed.
                  - What the rule implies (designer's deduction from the code, no sealed value read): for the joint H1
                    condition the solve guarantees Ê ≥ 0.556, so "not precise" means 2·SE_w(macro_L) > 0.0005 at 160 draws
                    per world: the within-world synthetic variability of macro_L is too large for a tolerance of 0.0005 at
                    that bank size. For the H1-only target the output does not say whether the same cause or the
                    bisection's step-like function failed it.
                  - Status of run 1 (author): not a failed or broken run; it showed that the calibration targets are
                    reachable and met the H3 precision condition; it did not meet the H1 precision condition at the set
                    tolerance and therefore produced no power bank and no N. Its output is kept unchanged and never
                    overwritten.
                - **Run 2 of the sealed plasmode (2026-12-01, code `e73da6c`, `--workers 12`, 2,091 s; output
                  `prereg/v06/PLASMODE_sealed_run2.json`, sha256 7d1ac090…fc33a6; open outputs only).**
                  - Flags: J (h3, h1) and H (h1) reached, valid, precise and verified on the power banks; side
                    not_applicable; AUC_S′ gate valid; `k0_status` run_with_joint; all four scenarios run.
                  - **N_H1 = 30, N_joint = 30, N₀ = 30**, the smallest point of the grid: both requirements are met at
                    every grid N. H1-only: P(R1) = 1.000 at N = 30 (Wilson bound 0.9986). Joint under the 2× SD stress:
                    P(R1 ∩ R3) = 0.8575 at N = 30 (bound 0.8442), 0.9380 at 40, 0.9825 at 50, 1.000 from 100; at 1× SD it
                    is 1.000 from N = 30.
                  - H1 boundary (HB, π = 1): rejection rate 0.043–0.066 over the grid (mean 0.055). Its "monotone within
                    MC error" flag is false; for a flat null-boundary curve that flag is not meaningful (many pairwise
                    comparisons of rates near 0.05), and the N rule does not apply to HB.
                  - **K0 (κ = 0 at the joint scenario's λ_T): P(R1 ∩ R3) = 0.8245 at N = 30, 0.9320 at 40, 0.9590 at 50,
                    0.9955 at 80, 1.000 from 100.** Named, as decided, "the rejection behaviour in the
                    opportunity-conditional κ = 0 reference scenario"; not a type-I error rate of the exact H3 null, not
                    evidence about the R1-2 null family.
                  - Provisional attempt cap (D5.4 with the F study's corrected bound): p_L = p^sim_L = 0.94337 (one-sided
                    Wilson at level 1 − 0.05/7, 100/100), M₀ = ⌈2·30 / 0.94337⌉ = 64; P(Binomial(64, p) ≥ 30) = 1.000 at p̂
                    = 1 and at p_L, 0.567 at p_L/2; p* = 0.563 (P = 0.95), p*/p_L = 0.597.
                  - **Designer's reading of K0 (for the author; a structural diagnosis, no sealed value read):** with no
                    accuracy-conditional blame at all, the opportunity structure (M_s/n_s and n_s) alone moves the L–S
                    difference far enough for the H3 test with a uniformly permuted shuffled arm to reject in most
                    experiments. Consequences: (i) a confirmatory H3 rejection under the present uniform shuffled arm
                    would not by itself separate conflict-based (κ) learning from opportunity-borne information, which is
                    the misreading the author warned of (plasmode question 3); (ii) the equal-reliability null family
                    cannot reveal this, because with equal reliabilities the opportunity structure carries no accuracy
                    information; (iii) the joint scenario's +0.020 is the total L–S difference, of which part is
                    opportunity-borne. The open item "whether the shuffled arm's permutation space is restricted by
                    reporting-opportunity or coverage strata" therefore becomes decisive; N₀ and M₀ above are provisional
                    until it is settled (the H1-only requirement does not depend on it).
                - **Decided (author, 2026-12-01, after run 2): conditional H3, option (a), as an explicit estimand change
                  with a new permutation contract.** The author's reason is not only theoretical: run 2's K0 result is a
                  strong design diagnosis that the present comparison arm cannot make the distinction under study.
                  - **Estimand change (kept with the old one, the date and the reason; run 2's results are not deleted).**
                    Old H3 comparison: do the learned degrees, assigned to the right sources, improve the ordering
                    compared with the same degrees assigned at random among all sources? That covers all information
                    carried by source identity, the opportunity and coverage structure included. The research question
                    is narrower: does source-specific learned reliability information carry information beyond the
                    sources' reporting opportunities and coverage differences? New estimand: Δ_H3^cond = E[AUC_L^macro −
                    AUC_S,cond^macro]; a positive difference measures the added contribution of the right source
                    assignment beyond the opportunity structure. Run 2's K0 values are not read as type-I error rates, but
                    they show that the control arm does not separate the opportunity signal well enough; the old N_joint =
                    30 is not a valid sample size for the new H3. The seed of the design had already defined H3's null
                    conditional on opportunity and coverage and recorded that κ = 0 is not the exact H3 null; this carries
                    the distinction into the comparison algorithm.
                  - **Conditional S arm (primary H3 comparison):** in each world and evaluation fold the sources are split
                    into prespecified structural opportunity/coverage strata; within each stratum the learned degree values
                    are permuted among the sources. The multiset of degree values within a stratum is kept, the sources'
                    opportunity/coverage profiles stay fixed, no degree moves across strata; only which source of the same
                    structural stratum holds which learned degree changes.
                  - **Strata key (author's minimum):** X_s = (M_s, n_s, a prespecified coverage profile); the coverage profile
                    also accounts for the sources' structural reporting opportunities across OC/OR/D and the evaluation
                    folds. Reason: at κ = 0, c̃_s ~ Binomial(M_s, C/M) and d̃_s = (n_s − c̃_s + 1)/(n_s + 2), so the
                    distribution of a source's degree depends on both M_s and n_s; the ratio M_s/n_s alone is not enough
                    (two sources with the same ratio but different counts need not have the same degree variance).
                    Never used for strata: W_s or any truth label; synthetic blame counts; AUCs or performance results; κ,
                    λ_T or calibration results; the sizes of the source degrees. The strata boundaries are fixed before
                    the new run; no merging of strata afterwards to lower K0's rejection rate.
                  - **Permutation contract:** |Ω_w,f| = Π_h |h|! (at most 8! = 40,320; 1 if every stratum is a single
                    source, then AUC_L = AUC_S,cond: a structural identifiability limit, not a statistical failure). If the
                    allowed permutations number ≤ 100, all are enumerated and averaged exactly; otherwise 100 independent
                    uniform draws. Permutations are defined on source indices, so tied degree values keep the right
                    weights; the identity permutation belongs to the allowed space; world-folds with a one-element
                    permutation space are not excluded, their zero contrast enters the power calculation.
                  - **Structural support audit first (no truth label, no AUC):** for every world and fold the number of
                    allowed permutations and the share of single-permutation units; it shows how far H3 is identifiable.
                    If the support is insufficient, this is accepted as a result; the strata are never loosened to gain
                    power. "If eight sources do not give the conditional comparison enough permutations, we must accept
                    that H3 cannot be separated in this data structure."
                  - **Order of run 3:** (1) freeze the strata contract (structural keys, coverage profiles, the stratum
                    rule, the permutation algorithm); (2) the structural support audit; (3) the conditional H3 plasmode: J
                    and K0 with the new S arm, κ recalibrated for H3, the 1× and 2× SD scenarios with the AUC_S′ gate;
                    (4) N_joint from the conditional 2× SD power curve, N₀ = max(N_H1, N_joint); (5) the R1-2 null family
                    with the same opportunity/coverage structure and the conditional S arm on the full H1 → H3 pipeline,
                    repeated with a new N if needed; (6) the final D5 with the new N₀, the eligibility computation, the
                    Monte Carlo bounds and the other pass conditions. N_H1 = 30 stands (the H1-only path does not change);
                    the old N_joint = 30, N₀ = 30 and M₀ = 64 are not final.
                  - **Stop rule:** if K0 still produces high rejection rates under the conditional S arm, the strata do
                    not control the opportunity structure enough or another dependence path remains; then no confirmatory
                    H3 production.
                  - **The other options (author):** (b) the widened H3 is a legitimate other research question but merges
                    the opportunity signal with learned reliability; (c) a parametric opportunity null may serve as a
                    sensitivity analysis but rests on the independent-blame assumption (blame dependence inside conflict
                    sets is not represented by independent Bernoulli draws); K0 stays a diagnostic scenario and does not
                    become the new primary S arm.
                  - Author's ground: "What Tesaron tries to show is not that sources produce different amounts of reports
                    or have different opportunities, but that binding the learned reliability degrees to the right sources
                    carries information beyond these structural differences."
                  - **Decided (author, 2026-12-01): the strata contract, option (a), optimal pairs, with four conditions;
                    frozen before coding.**
                    - **Key:** opportunity block (training fold) M_s, n_s; coverage block (evaluation fold) k_s^OC, k_s^OR,
                      k_s^D. Ground (author): at κ = 0, p = C/M, c̃_s ~ Binomial(M_s, p), E[d̃_s] = (n_s − M_s·p + 1)/(n_s + 2),
                      Var(d̃_s) = M_s·p(1 − p)/(n_s + 2)²: the whole distribution of a source's degree under κ = 0 is set
                      by M_s, n_s and the common p, so both enter the key separately (more correct than matching only the
                      expected degree); the coverage block measures where a degree acts on the evaluation side. The equal
                      block weights fit the equal weights of the three components in the macro-AUC.
                    - **Distance (frozen):** z_sj = (rank_avg(x_sj) − 1)/7 within the eight sources (average ranks for ties;
                      a variable equal for all sources gives 0.5 to all); d(s, t) = ¼|z_M,s − z_M,t| + ¼|z_n,s − z_n,t| +
                      ⅙|z_OC,s − z_OC,t| + ⅙|z_OR,s − z_OR,t| + ⅙|z_D,s − z_D,t| (weighted Manhattan; block weights 0.5 and
                      0.5); the pairing M* = argmin over the 105 perfect matchings of Σ_(s,t)∈M d(s, t), ties by the canonical
                      source order. An open, auditable design choice, not the only possible one; kept with its reasons in
                      the preregistration.
                    - **Coverage measurement contract:** k_s^g = #{f ∈ g : s_all1(f) > s_s↓0.5(f)}, the marginal score
                      sensitivity when s's degree is lowered to 0.5 while the other sources stay at 1; it does not measure a
                      source's whole possible contribution (where alternative sources fully substitute one another its
                      contribution may not show), and it counts changed claims, not the size of the change; recorded as
                      limits of the measurement. Conditions: the initial facts and the common claim universe are the same
                      for every source; each source gets its own 0.5 intervention; the frozen rules and the same fixpoint
                      scorer; OC/OR/D membership unchanged; no truth label, no typicality, no performance output reachable
                      (all initial facts, class facts included, at 1). (Designer: the numerical tolerance of the score-drop
                      comparison is 0, exact comparison: every initial degree is 1 or 0.5 and max–min only selects, so every
                      score is exactly 1 or 0.5.)
                    - **Sixteen permutations:** |Ω| = 2⁴ = 16, enumerated (no Monte Carlo permutation noise); mean S AUC =
                      (1/16) Σ_π AUC(S_π): for each permutation the degrees are assigned, the scores recomputed, the AUC
                      computed, then the sixteen AUCs averaged; never average the degrees and compute one AUC (the AUC is
                      not linear). Permutations are counted over source identities, never de-duplicated if two give the
                      same degree vector; a permutation applies to the whole fold (OC, OR, D together), never separately per
                      component. The identity is one of the sixteen: mean AUC_S,cond = (AUC_L + 15·mean AUC_S,non-id)/16, so
                      the L–S difference is 15/16 of the difference to the fifteen non-identity permutations; the new H3
                      estimand and the +0.020 calibration use this definition, and no direct comparison is made with the
                      old 100-permutation S results.
                    - **What the new H3 tests (author):** permutations never cross pairs, so between-pair source differences
                      are kept; the test asks whether, among sources matched on opportunity and coverage, it matters which
                      source holds which learned degree. Reading: "Does the right assignment of the learned source degrees
                      within source pairs matched on prespecified structural opportunity and coverage properties improve
                      the ordering compared with a random within-pair assignment?" Named the **matched within-pair H3**
                      (conditional H3). Effects that could come from opportunity differences between pairs are thus never
                      presented as confirmatory learning.
                    - **Support audit (label-free, AUC-free), per world and fold:** the within-pair weighted distances;
                      within-pair differences of M_s/n_s, n_s and M_s, each divided by the spread across the eight sources;
                      the distribution of the three k_s^g differences; the gap between the best and the second-best pairing
                      (uniqueness of the matching decision). A zero spread is not left undefined: the variable is reported
                      as constant across sources; n_s = 0 puts M_s/n_s in an undefined category.
                    - **K0 stop rule (numeric, fixed before run 3):** U_Wilson,95%(P_K0(R1 ∩ R3)) ≤ 0.10, one-sided; a
                      structural residual-signal screen of the new H3 design, consistent with the screening tolerance of
                      the R1-2 null family; not evidence of nominal 5% type-I control. The whole K0 curve is reported; the
                      candidate N₀ comes first from the joint 2× SD power; the K0 screen is evaluated at that candidate
                      N₀; above 0.10 → no confirmatory production; no larger N chosen to get round a K0 problem; the pairing
                      never re-optimized on the K0 result ("K0 is the design's check, not a tool for improving the design
                      on its results"). (Designer: at 2,000 experiments the bound is ≤ 0.10 for at most 177 rejections, U =
                      0.09951; 178 gives 0.10004.)
                    - **Run 3 contract:** four optimal pairs; five features weighted 1/4, 1/4, 1/6, 1/6, 1/6; weighted
                      Manhattan; full scan of the 105 matchings; canonical tie order; sixteen S permutations, enumerated,
                      identity included; an AUC per permutation, then the mean; K0 rerun with the conditional S arm and
                      screened as above; H3 calibration redone; 2× SD rebuilt and passed through the AUC_S′ gate. N₀ =
                      max(30, N_joint^cond); then the R1-2 null family with the conditional S arm and the new N₀ (repeated if
                      N changes, as decided).
                    - **Amended (author, 2026-12-01, before any run of the pairing; option (c) with a stricter
                      definition): the OC coverage feature.** The coder found k_s^OC ≡ 0 by construction: every OC claim has
                      its own initial class fact, at degree 1 in the coverage measurement, so its score stays 1 whatever the
                      sources; any constant class degree gives the same (R1 derivations are bounded by other class facts at
                      the same constant); only varying real typicalities, which the contract forbids, would make OC
                      source-sensitive. The z_OC term was therefore inert (effective weights ¼, ¼, ⅙, ⅙). Author: k_s^OC = 0
                      does not show that OC is untouched by source-specific learning; it shows only that the chosen
                      structural intervention is masked by OC's direct class evidence. Under R1-12, ΔOC may be expected to be
                      small but is not assumed to be zero, so "k_s^OC = 0 ⇒ ΔOC ≈ 0" cannot be inferred; OC is one third of the
                      primary macro-AUC, and its source-access differences are not left uncontrolled. Option (a) (drop it,
                      reweight) would remove OC's only structural channel; (b) would keep a weight on an inert variable.
                      - **Renamed block:** the evaluation-side structural access and coverage profile. Its three components
                        need not be measured the same way; each represents by which structural routes a source can reach the
                        corresponding evaluation component: OC, r_s^OC, source-specific R1 accessibility; OR, k_s^OR, and D,
                        k_s^D, the number of claims sensitive to the source's degree (the score-sensitivity definitions
                        unchanged). The difference is not hidden: the three are structural features of a source-access
                        profile, not one common statistical measurement.
                      - **r_s^OC** = #{f ∈ OC : f has at least one R1 path specific to s}; an R1 path is specific to s if the
                        set of direct report sources of its relation premise in that evaluation fold is exactly {s}. Rules: (1)
                        only the frozen R1 rule instances; (2) the direct report sources of the relation premise come from the
                        evaluation fold (a derived, unreported relation premise has no direct report source and is not
                        specific to anyone); (3) an OC claim counts once for a source however many s-specific R1 paths it has;
                        (4) different sources that each give the same OC claim their own source-specific path each count it;
                        (5) no real typicality, truth label, score, AUC or learned degree value; (6) the measurement needs no
                        change of a real score, it only asks whether a valid structural path exists. Named "R1 structural
                        accessibility", not score sensitivity; a structural proxy for source access that proves neither a
                        real score effect nor accuracy information (stated in the preregistration amendment).
                      - **Weights unchanged:** M_s ¼, n_s ¼, r_s^OC ⅙, k_s^OR ⅙, k_s^D ⅙; blocks 0.50 / 0.50. A dimension that
                        is constant within a world-fold gets average ranks, 0.5 for every source, and its weight is never
                        redistributed to the other variables, so the weights do not change by world.
                      - The new feature can change the input of the matching; no earlier pairs are kept; the 105 matchings
                        are scanned afresh with the five-dimensional distance. The K0 stop rule stays exactly (U_Wilson,95% ≤
                        0.10); if K0 fails, neither the matching weights nor the stratum rule are changed on the results.
                        Three layers: training opportunity (M_s, n_s) and evaluation access (r_s^OC, k_s^OR, k_s^D) are
                        matched; whether the remaining relation between real accuracy and source reliability shows up by
                        mistake as an H3 signal is screened by K0. Author: "If OC's structural score sensitivity cannot be
                        measured, OC's structural source access must not be ignored either."
                    - **Structural support audit (2026-12-01; `py -m audit.v06.dev_runner pairs --n 100`, 546 s; output
                      `prereg/v06/PAIRS_SUPPORT_AUDIT.json`, sha256 3e235d86…8ea8a1; no truth label, no AUC).** The same 100
                      worlds, 400 world-folds.
                      - |Ω| = 16 in all 400 world-folds: the matched within-pair H3 is identifiable everywhere.
                      - Within-pair weighted distance (a random pairing would give about 3/7 ≈ 0.43 on average): pooled median
                        0.238 (quartiles 0.185, 0.298; max 0.667); per world-fold the four pairs sorted: smallest median 0.155,
                        second 0.214, third 0.268, largest 0.333 (max 0.667); total median 0.976.
                      - Within-pair differences divided by the spread (max − min) across the 8 sources: M_s/n_s median 0.268
                        (quartiles 0.129, 0.444; max 1.0); n_s median 0.200 (0.083, 0.357); M_s median 0.195 (0.077, 0.333); no
                        constant or undefined case.
                      - Access profile differences: r^OC median 0 (q3 1, max 4; constant across the 8 sources in 6 world-folds);
                        k^OR median 2 (q1 1, q3 3, max 15); k^D median 2 (q3 7, max 228); the OC score-sensitivity diagnostic is 0
                        everywhere, as expected.
                      - Uniqueness: best − second-best total median 0.048 (quartiles 0.024, 0.095); a tie (gap 0) in 37 of 400
                        world-folds, resolved by the canonical order.
                      - Designer's reading: support is complete; the matching is moderate, not tight: in a median pair the
                        opportunity rate M_s/n_s differs by about a quarter of its range across the sources, and by more
                        than 44% in a quarter of the pairs. Whether this residual lets opportunity-borne information through
                        is what the K0 screen of run 3 measures; by the author's rule, neither the pairing nor the weights
                        are changed on this audit or on K0.
                    - Author's verdict: the real success of the design is not that the permutations drop from 100 to 16,
                      but that H3 becomes a narrower but more honest claim that no longer confuses source-opportunity
                      differences with the contribution of learned reliability. If eight sources do not make the test
                      strong enough, that is accepted: not a failure of the research but the limit of which distinction the
                      present structure can support.
                - **Run 3 of the sealed plasmode (2026-12-01, code `f21b03f`, `--workers 12`, 1,657 s; output
                  `prereg/v06/PLASMODE_sealed_run3.json`, sha256 2aa543f6…6b239d; open outputs only; S arm: within-pair, 16
                  enumerated permutations incl. identity).**
                  - Flags: J (h3, h1) and H (h1) reached, valid, precise and verified on the power banks; side
                    not_applicable; AUC_S′ gate valid; `k0_status` run_with_joint; all four scenarios run.
                  - Reproduction check: the H and HB curves are identical to run 2's (exact equality of every rate), as
                    they must be, since the S arm does not enter them; N_H1 = 30 again.
                  - **N_joint^cond = 30, N₀ = 30.** Joint under the 2× SD stress: P(R1 ∩ R3) = 0.996 at N = 30 (bound
                    0.9929), 0.9995 at 35, 1.000 from 40; at 1× SD 1.000 from N = 30.
                  - HB: rejection rate 0.043–0.066 over the grid (mean 0.055); as in run 2 its monotonicity flag is false
                    and not meaningful for a flat null-boundary curve.
                  - **K0 (κ = 0 at the joint scenario's λ_T, conditional S arm): P(R1 ∩ R3) = 0.3815 at N = 30, 0.4785 at
                    40, 0.5655 at 50, 0.6395 at 60, 0.751 at 80, 0.8395 at 100, 0.895 at 120, 0.9525 at 150, 0.9815 at
                    200, 0.9985 at 300** (run 2, uniform S arm: 0.8245 at 30, 1.000 from 100). P(R1) in K0: 0.8185 at 30,
                    1.000 from 120; K0's H1 curve differs from run 2's because K0 inherits the joint calibration, which
                    was redone with the conditional S arm. Named as decided: the rejection behaviour in the
                    opportunity-conditional κ = 0 reference scenario; not a type-I error rate, not the size of H3, not
                    evidence about the R1-2 null family.
                  - **K0 screen at the candidate N₀ = 30: 763 of 2,000 rejections, one-sided 95% Wilson upper bound
                    0.3995 > 0.10 (the threshold allows at most 177). The screen fails.** By the stop rule fixed before
                    run 3: no confirmatory H3 production; no larger N chosen; the pairing, the weights and the stratum
                    rule are not changed on this result. M₀ and the R1-2 null family are not computed until the author
                    decides how to proceed.
                  - Designer's reading (structural, no sealed value read): matching on (M_s, n_s, r_s^OC, k_s^OR, k_s^D)
                    removes much of the opportunity-borne L–S difference (K0's joint rejection at N = 30 falls from 0.82
                    to 0.38) but not all of it; the residual grows with N like a real effect (above 0.80 from N = 95).
                    This agrees with the support audit, which found the matching moderate, not tight (a median pair
                    differs in M_s/n_s by about a quarter of its range across the sources). In the plasmode, under purely
                    opportunity-conditional blame, the within-pair assignment still carries information about the
                    ordering, so a confirmatory matched within-pair H3 rejection could not be read as evidence of
                    conflict-based learning.
                - **Decided (author, 2026-12-01, after run 3's K0 diagnosis): option (a), H1 is the only confirmatory
                  hypothesis; H3 becomes a descriptive analysis (R1-3 / D5).** The decision was made after the K0 screen of
                  run 3 and is recorded as such; the outputs of runs 1, 2 and 3 are kept unchanged as design records.
                  - **Reason (author):** "In run 3 the 16 allowed permutations of the matched within-pair S arm exist in
                    every world-fold. But the κ = 0 conditional K0 diagnostic scenario produced a sequential H1 → H3
                    rejection in 763 of 2,000 experiments at N = 30; the one-sided 95% Wilson upper bound of 0.3995
                    exceeds the prespecified bound of 0.10." The matched comparison does not separate enough of the
                    information that comes from the opportunity/coverage structure. Not a failure of the run, but an
                    important limit of the design that it exposed. (b), dropping H3 entirely, was methodologically clean
                    but lost too much information: the real-data L–S difference has descriptive value.
                  - **Status of H3, defined precisely (author):** H3 is not evidence of source-specific learning
                    independent of the opportunity structure; it only describes the observed L–S difference within the
                    matched pairs.
                  - **New reporting status:**
                    1. H1 stays the only confirmatory hypothesis, at α = 0.05 with the prespecified one-sided test
                       procedure.
                    2. The matched within-pair L–S comparison of H3 is reported descriptively only.
                    3. No confirmatory p-value and no rejection decision are produced for H3.
                    4. H3's results are presented together with the K0 diagnostic curve.
                    5. The observed L–S difference is not interpreted as a source-specific learning contribution
                       independent of the opportunity structure.
                    6. No corrected effect is computed that subtracts K0 from the observed H3 difference or calibrates it
                       against K0 (for example Δ_observed − Δ_K0): K0 is a mechanism diagnostic scenario, not a correction
                       distribution. Likewise, K0's 0.3815 is never read as "38% of the real-data H3 effect comes from
                       opportunity".
                    7. Run 3's matching, weights, stratum rules and permutation structure are not changed.
                  - **Status table (author):** H1, L macro-AUC > 0.50: confirmatory. H3, matched within-pair L–S difference:
                    descriptive. K0, the opportunity-conditional κ = 0 scenario: diagnostic. H2, L–E difference:
                    descriptive. OC/OR/D masks: structural/descriptive.
                  - **H3 report:** the mean, SD, median and quartiles of the world-level differences may be given; no
                    confirmatory p-value, significance decision or statement of learning success. The results section must
                    contain (author's text, to be carried into the preregistration in English): "The matched within-pair
                    H3 comparison is reported descriptively. Because the sequential H1 → H3 rejection behaviour is high in
                    the κ = 0 diagnostic scenario as well, the observed L–S difference cannot be separated from
                    information arising from the opportunity/coverage structure. This result cannot be interpreted as
                    confirmatory evidence of source-specific accuracy-reliability learning."
                    **Replaced by the author (2026-12-06, review of PREREG_v0.6 draft 1):** this sentence drew a stronger
                    conclusion than K0 shows (K0 shows that the historical sequential criterion can be met at κ = 0, not
                    which part of the real H3 contrast comes from the opportunity/coverage structure). New text: "The
                    matched within-pair H3 comparison is reported descriptively and independently of H1. In Run 3's
                    opportunity-conditional κ = 0 K0 diagnostic, the historical sequential rule R1 ∩ R3 was met in 763 of
                    2,000 simulated experiments at N = 30. This shows that the historical sequential criterion can be met
                    under this diagnostic setup. Accordingly, the observed L–S difference is not treated as confirmatory
                    evidence of source-specific accuracy-reliability learning. K0 is not the full H3 null, not a nominal
                    type-I calibration, and not a correction distribution; it is not subtracted from the H3 difference."
                  - **Sample size:** N_H1 = 30 kept; N_joint no longer enters the confirmatory sample-size calculation (the
                    two-scenario requirement of D5.3 reduces to the H1-only requirement); N₀ = 30; M₀ = ⌈2·30 / 0.94337⌉
                    = 64.
                  - **R1-2 retired as a gate (author):** the equal-reliability null family's original task was to screen
                    the false-positive behaviour of the full confirmatory H1 → H3 pipeline; with H3 no longer confirmatory
                    it loses its function as a gate and is retired, with this reason. This is a consequence of removing
                    H3's confirmatory status, not a claim that the null family failed. A redesign of R1-2 could only be a
                    separate methodological study of a new version; no new null family is designed on K0's result to
                    rescue v0.6.
                  - **Kept:** H1's boundary behaviour together with the HB results; H3 only within the prespecified
                    descriptive report. The source-specific learning claim is left to a later version with a stronger
                    data structure. Author's verdict: "a smaller scientific claim, but a sounder research result".
                  - **R1-14 diagnostics at M₀ = 64, N₀ = 30 (designer, recomputed; identical to run 2's provisional
                    values, since N₀ and p_L are unchanged):** p_L = 0.94337 (one-sided Wilson at level 1 − 0.05/7,
                    100/100; z = 2.4500); 2N₀/p_L = 63.60; P(Binomial(64, p) ≥ 30) = 1.000 at p̂ = 1 and at p_L, 0.567 at
                    p_L/2; critical rate p* = 0.563 (P = 0.95, exact binomial, bisection), p*/p_L = 0.597.
                  - **HB at N₀ (designer, open output, reported as is; no criterion was prespecified for HB and none is
                    proposed now):** 111 of 2,000, 0.0555, one-sided 95% Wilson bounds 0.0477 (lower) and 0.0645 (upper).
                    Over the grid: 6,005 of 110,000 (0.0546); 12 of the 55 grid points have a lower bound above 0.05
                    (about 3 would be expected at exactly 0.05 with independent points; the points use separate
                    resampling streams but the same power bank, so they are not independent). Reading: H1's plasmode
                    boundary behaviour is near nominal, possibly slightly liberal (about 0.055).
                  - **H1's scope wording: decided by the author the same day, option (a), with the author's refined text
                    (see "Scope and interpretation limit of H1", in "What H1 and H3 test"); D1's primary-hypothesis sentence reworded.** The consequences for the R1-9 controls and
                    verdict table, the R1-10 table and the secondary assignment-sensitive mask follow with the remaining
                    designer items. R1-7's fixed sentence replaced the same day (author, option (a), corrected text; see
                    "What H1's result carries").
                - **Decided (author, 2026-12-01, after run 1): equal relative calibration precision, option (a); run 2.**
                  Not a methodological step back: it corrects a design mismatch, the same absolute tolerance applied to
                  two targets of different size. (The author had asked for a separate H1 tolerance; the designer had set it
                  equal to H3's without a reason, which demanded about 2.8 times stricter relative precision for H1.)
                  - **Tolerances = 2.5% of each target's smallest effect of interest:** ε_H3 = 0.025 × 0.020 = 0.0005
                    (unchanged); ε_H1 = 0.025 × (0.556 − 0.500) = 0.0014. The new tolerance applies to the H1-only scenario
                    and to the H1 calibration of the joint scenario; the H1 target, the calibration order and the
                    definition of reaching the target do not change.
                  - **Effect on N (author's wording):** the calibration uncertainty is bounded by 2.5% of the target effect;
                    since N ∝ 1/δ², its effect on N is held at about 5% (+5.2% / −4.8%). This is a reasonable precision
                    target, not a guarantee that the chosen N cannot change (near N = 300, 5% is about 15, more than one
                    grid step).
                  - **Bank growth, frozen:** 20 → 40 → 80 → 160 → 320 → 640 draws per world, the same seed streams
                    extended (common random numbers kept); the precision condition is re-evaluated after each growth; no
                    parameters go to a power bank before the precision check is complete; the H1 precision of H and of J is
                    checked separately (one passing never stands in for the other). If precision fails at 640 too, the
                    calibration fails and no power bank, power curve or N is produced; no growth to 1280 without a new
                    decision.
                  - **Unchanged:** H3's tolerance and calibration algorithm, the scenario order, the power bank (500 draws
                    per world), 2,000 experiments, the N grid (30–300), the Wilson rule, the 2× SD conservative scenario.
                  - **Record:** run 2 is a separate experiment record with the revised calibration-precision contract,
                    written to a separate output file; the change was made after run 1, and this is stated in the log; no
                    parameter or tolerance was set by looking at hidden AUCs, power or real-system performance (run 1
                    released none).
                  - **Kept distinct (author):** relaxing H1's calibration precision does not relax H1's significance level
                    or its smallest effect of interest; it changes only how precisely the calibration must hit that target.
                  - **Designer's reading for the code (the author sees it):** "the tolerance" of every H1 calibration step
                    becomes 0.0014: the two-sided H1-only rule |Ê − 0.556| + 2·SE_w ≤ 0.0014 (the author's "2·SE_w ≤
                    0.0014" is its necessary part; the form of the rule is kept, point 3 and 6 of the decision); the joint
                    one-sided rule Ê − 2·SE_w ≥ 0.556 − 0.0014 with Ê ≥ 0.556; the inner one-sided solve's stopping band;
                    the monotonicity pre-scan and the midpoint checks on macro_L functions; the K0 reference's precision;
                    the power-bank verifications of H (|Ê − 0.556| ≤ 0.0014), of J's H1 condition and of K0 (Ê ≥ 0.556 −
                    0.0014). Every H3 step keeps 0.0005.
                - **Decided (author, 2026-12-01): the side of an unreachable H3 target is reported, and K0 runs when the
                  target is unreachable from above (option (a)).** Two different methodological failures are not merged
                  under one boolean: below, Δ_H3(κ = +∞) < 0.020, the blame mechanism at its strongest cannot produce the
                  target effect; above, Δ_H3(κ = 0) > 0.0205, the source opportunity structure produces more than the
                  target without any κ-driven, accuracy-conditional effect (the more interesting diagnosis: the
                  opportunity and coverage structure may already produce part of the H3 difference). With this addition
                  the author regards the procedure as closed for the coding contract.
                  - **Output:** `reachable_H3_target` (boolean) is kept; `h3_unreachable_side` ∈ {below, above,
                    not_applicable (the target is reachable), indeterminate (calibration precision or the end-point check
                    cannot set the side reliably), not_evaluated_h1_gate (the joint calibration cannot be evaluated
                    because the H1 condition cannot be met; then it is not reported as H3 unreachability)}. The codes
                    reveal no parameter and no synthetic performance value.
                  - **Monotonicity first:** the end-point classification is valid only after the target function's
                    monotonicity along κ is confirmed; if it is not, neither the bisection nor an end-point reachability
                    result is accepted.
                  - **K0 when unreachable from above:** J is not run; K0 runs on its own as a diagnostic scenario: κ = 0;
                    the smallest λ_T that meets the H1 condition; a frozen parameter object from a finished calibration;
                    the same 500-draw power bank, N grid and 2,000-experiment procedure; the sequential H1 → H3 test; the
                    allowed aggregate rejection curves. No N_joint is assigned from K0; K0 does not replace the 2× SD
                    conservative joint scenario. If the H1 condition cannot be met at κ = 0, K0 cannot run either, and this
                    is reported.
                  - **K0 is not H3's exact null (author):** at κ = 0, π₀ = π₁ = C/M, but M_s/n_s can differ across sources
                    and relate to reliability. K0's rejection rates are never called the false-positive rate under the
                    exact H3 null, the nominal type-I error rate, or evidence that the R1-2 null family passes; their name
                    is "the rejection behaviour in the opportunity-conditional κ = 0 reference scenario". The R1-2 null
                    family still runs under its own prespecified opportunity and coverage strata with the full H1 → H3
                    pipeline; K0 gives a structural diagnosis and never replaces it.
                  - **Designer's operationalization (for the code; the author sees it):** (1) H1 gate: if the inner H1
                    solve is unreachable (λ* = +∞) at any point of the outer u-grid pre-scan → not_evaluated_h1_gate,
                    `reachable_H3_target` = null; an invalid inner solve → indeterminate. (2) The outer pre-scan's
                    monotonicity check (running extreme, tolerance 0.0005) fails → indeterminate, `reachable_H3_target` =
                    null. (3) End points with a precision margin, D(u) = Ê_cal[Δ_H3](u, λ*(u)) and SE_w at each end: above
                    iff D(0) − 2·SE_w > 0.0205; below iff D(1) + 2·SE_w < 0.0195 (the designer writes the below boundary
                    symmetric to the above one: an end value within the tolerance band counts as reaching the target, as
                    everywhere else in the calibration); reachable iff D(0) ≤ 0.0205 and D(1) ≥ 0.0195 (then the bisection
                    and the precision rule as before); otherwise ambiguous → the calibration bank grows by the same rule
                    (20 → 40 → 80 → 160) and the classification is repeated; still ambiguous at 160 → indeterminate. (4) K0
                    in the above case: λ*(0) from the inner one-sided solve at u = 0, which must be reached, valid and
                    precise (Ê − 2·SE_w ≥ 0.5555 and Ê ≥ 0.556), with the guarded recomputation at that point; then frozen
                    and run; its power bank verified pass/fail on Ê[macro_L] ≥ 0.5555; curves released only if verified;
                    never an N. `k0_status` ∈ {run_with_joint, run_reference_above, not_run_h1_gate, not_run}; K0 is not
                    run in the below or indeterminate cases. A constant `k0_label` string in the output names K0 as above.
                - **Decided (author, 2026-12-01): the designer's proposal below, Δ′ = Δ̄_ref + 2·(Δ − Δ̄_ref) with Δ̄_ref
                  the joint power bank's own pre-transformation mean, unrounded, computed once.** The author approved
                  the contract's other proposals with it.
                - **Open point for the author (the centre Δ̄_ref), as presented:** the recorded decision writes Δ^(2SD) = 0.020 +
                  2·(Δ − Δ̄_ref); the author's contract message writes Δ′ = Δ̄_ref + 2·(Δ − Δ̄_ref). Designer's proposal:
                  Δ̄_ref = the joint power bank's own pre-transformation mean, unrounded, computed once, and the second
                  form; the mean is then unchanged (a pure scale stress: 1× and 2× differ only in SD), and its distance
                  from 0.020 is bounded by the power-bank verification (≤ 0.0005). The first form would also move the
                  mean by 0.020 − Δ̄_ref (at most 0.0005), so 1× and 2× would differ in mean as well. A centre taken from
                  the calibration bank would shift the transformed mean by twice the calibration discrepancy.
            - **The redaction question (for the author first).** Because the real reporting structure and the real
              labels are kept, the plasmode's synthetic AUCs come close to the real architecture's ordering (the
              agreement effect of R1-1), even though no real learned degree is used. The design therefore runs the
              plasmode as a sealed runner, like the null family.
            - **Decided (author, 2026-12-01): the plasmode runs sealed.** The sealing covers not only the synthetic
              AUCs but the calibration process, the values of κ and λ and every intermediate result. D5.1 allows the
              real structure and labels as simulation inputs; that does not mean opening every intermediate output to the
              development environment.
              - **Open outputs:** the provisional N₀; the joint power curve over the N grid; the H1 and H3 step powers;
                the t-test sizes at the null boundaries; the Monte Carlo uncertainty; two booleans: is the H1 target 0.556
                reachable, is the H3 target +0.020 reachable.
                - **Extended (author, 2026-12-01, plasmode question 2):** open: N_H1, N_joint, N₀, the H1-only power
                  curve, the joint H1–H3 power curve, the reachability booleans of the targets. Sealed: λ_T, π, κ, the
                  intermediate and component AUCs, the calibration history. (Designer's reading: the step powers, the
                  t-test sizes at the null boundaries and the Monte Carlo uncertainty listed above stay open.)
                - **Extended (author, 2026-12-01, the variance stress scenario):** the joint power curve at 1× SD and at
                  2× SD is open; the transformed Δ values stay sealed. (Designer's reading: the boolean of the AUC_S′
                  validity check is open, because it decides how the scenario is described.)
              - **Sealed:** the synthetic AUCs (per world too); κ and λ; the per-source synthetic degrees; the calibration
                history; the intermediate optimization results; the pairings of real claims with synthetic scores. No
                intermediate AUC is written to a file or a log, or kept in an object the development runner can reach.
                The sealed plasmode runner is separate from the development runner.
              - **κ and λ fixed before running:** the allowed range of λ and the function that reassigns typicalities are
                defined in advance; the meaning of negative values is justified mathematically; the calibration never
                changes parameters by hand to reach a target; if the target is unreachable within the allowed range, this
                is reported as a failure and only the reachability is disclosed. At the H3 null κ = 0 exactly; the null
                hypothesis is never changed by the calibration. (Refined, plasmode question 3: κ = 0 is the
                opportunity-conditional blame null, not identical with the H3 null; H3's size is measured in the R1-2
                null family.)
              - **Two purposes:** H1: the power of the ordinal test under nulls and alternatives built by within-component
                permutation. H3: the power of the L–S difference through the source-level κ mechanism, with estimator
                noise based on the real source structure; the c_s distribution and its low tail are kept. At the H3 null,
                source identity carries no reliability information conditional on the prespecified reporting-opportunity
                and coverage conditions, consistent with the R1-2 null family.
              - **Author's emphasis:** separating the ordinal signal the architecture produces by itself from the
                contribution of the learned source degrees has become one of the most delicate questions of A-7(b).
                Sealing does not solve that separation; it keeps calibration information about the architecture's
                performance from steering design choices before the confirmatory experiment. "We want to design the
                experiment without seeing the real system's success in advance."
          - **Designer's balancing procedure (fixed before any run):** the sorted relation atoms of the vocabulary are
            permuted with PCG64(720000 + i); the atom at position j gets fold j mod F (equal atom counts ±1); the same
            seed for every F. At F = 2 this balanced assignment differs from the earlier independent draws.
        - **Principle (author).** F is not the fold count that produces the highest c_s, but the smallest one that meets
          every prespecified structural and statistical condition. Enough interventions have been made to rescue the v0.5
          generator; the F-fold design is the last reasonable test with the present world family, and moving to v0.7 if
          it fails is not a scientific step back.
- **Separate seeds and independence.** Development and confirmatory seeds are kept apart. Variants derived from one
  base world do not count as independent worlds.
- **The estimand** depends on the present synthetic world distribution.
- **Why this choice.** It keeps experimental continuity with v0.5, and it isolates the contribution of source-specific
  learning from changes in world generation.
- **v0.7.** An independently developed world generator is developed and evaluated in v0.7, as a separate research
  phase. Its results are not merged with those of v0.6, and they are not used to change v0.6's parameters or
  conclusions retroactively.
- **A stated limit.** The absence of an independent generator in v0.6 is stated explicitly as a limitation of external
  validity.
- **The limitations paragraph printed with every result (designer, after blind review 1, R1-16; for the author before
  the freeze).** v0.5's fixed sentence is carried over: "These results come from synthetic worlds generated by code
  written by the same model family that designed and coded the system. The decoder was given the true rules. They say
  nothing about natural-language input or about calibration." One paragraph adds:
  - the estimator's conflicts, like the decoder, use the true rules;
  - one world generator (D4); the worlds and the system come from one model family;
  - unseen sources are not tested (D3);
  - class evidence is a shared context: OC is not held out and is scored in both passes (D3, R1-2);
  - cross-fold logical dependence is limited, not removed (R1-2); the safety wall addresses only the direct
    training-closure overlap;
  - the estimand depends on the eligibility rule, the two-fold design and the chosen density m (D2.4, D3, R1-7);
  - H1 is within-component and does not test the cross-component ordering (R1-6);
  - the secondary T-2 is in-sample and is no evidence about unseen data (R1-8).
- **Decided (author, 2026-12-06, option (b)): the limitations block (R1-16), printed as block 9 of the verdict mapping.**
  The designer's updated paragraph (four folds, m = 4 and ω = 1, H1's scope, H3 descriptive) was accepted with changes:
  K0 does not directly prove that the real H3 difference cannot be separated from opportunity and coverage information;
  it shows that even in the opportunity-conditional κ = 0 diagnostic scenario this information structure can produce
  rejections in the matched L–S comparison; and since H3 is descriptive, "rejected" belongs only to the K0 diagnostic's
  rejection frequency, never to an H3 result. Final text (author):
  - "These results come from synthetic worlds generated by code written by the same model family that designed and
    coded the system. The decoder was given the true rules. They say nothing about natural-language input or about
    calibration.
  - The estimator's conflict handling, like the decoder's, is supplied with the true rules. There is one world
    generator (D4); the worlds and the system come from one model family. Unseen sources are not tested (D3), and no
    open-world generalization is evaluated. Class evidence is a shared context: OC is not held out and is scored in
    every evaluation pass. Cross-fold logical dependence is limited, not removed; the safety wall addresses only the
    direct training-closure overlap. The estimand depends on the eligibility rule (D2.4), the four-fold atom-cluster
    design (F = 4), and the generation settings (m = 4, ω = 1). H1 is within-component: it does not test cross-component
    ordering or isolate the contribution of the learned source degrees. H3 is descriptive and is reported independently
    of H1. In the plasmode's opportunity-conditional κ = 0 K0 diagnostic, the prespecified rejection criterion was met
    in 763 of 2,000 runs (38.15%) at N = 30. This diagnostic is not the full H3 null, is not an estimate of H3's type-I
    error, and is not subtracted from or used to correct the H3 contrast. It indicates that opportunity and coverage
    information can produce an apparent matched within-pair L–S difference even at κ = 0 under this diagnostic setup.
    The secondary T-2 analysis is in-sample and provides no evidence about unseen data."
  - Reasons (author): the open-world limit is stated explicitly, so the generalization limit is not reduced to unseen
    sources; the exact K0 count (763/2,000 = 38.15%) is more auditable than "38%"; K0 and H3 are kept apart (not the
    full null family, not a type-I estimate, never subtracted or used as a correction); H3's status is kept
    (descriptive, independent of H1), so K0's rejection rate is not read as a confirmatory verdict on H3; H1's scope
    limit covers both the cross-component ordering and the independent contribution of the learned degrees.
  - Designer's note for the PREREG review (wording only, not a change of content): in the K0 sentence "runs" means the
    simulated experiments of plasmode run 3 and "the prespecified rejection criterion" the sequential H1 → H3
    rejection (R1 ∩ R3); the draft may say so explicitly if the author wishes.
  - **K0 sentence clarified (author, 2026-12-06), replacing the two K0 sentences above ("In the plasmode's … at N =
    30. This diagnostic is not … the H3 contrast."):** "In Run 3's simulated plasmode experiments, the historical
    sequential rejection rule (R1 ∩ R3), requiring H1 rejection followed by H3 rejection, was met in 763 of 2,000
    opportunity-conditional (κ = 0) K0 experiments (38.15%) at N = 30. This is a diagnostic of that historical
    sequential rule under K0; it is neither the full H3 null nor an estimate of the nominal type-I error, and it is not
    an inferential result for the current descriptive H3 analysis. It is not subtracted from or used to correct the H3
    contrast." So run 3's simulated experiments are not confused with today's descriptive status of H3, and K0 is
    never presented as a test result of the current H3. (Designer's reading: the following sentence, "It indicates
    that opportunity and coverage information can produce an apparent matched within-pair L–S difference even at κ =
    0 under this diagnostic setup.", was not changed and stays; the author confirms in the PREREG review.)

**D5.1, power and type-I error under the redaction boundary (author, 2026-11-30): a structural plasmode simulation
with synthetic scores.**
- **Inputs.** Power and type-I calibration use the development worlds' claim universes, component assignments, fold
  structures, tie patterns and reference truth labels.
- **What is never used.** Real learned, equal-control and shuffled arm AUCs are never computed, disclosed or used to
  calibrate the confirmatory design.
  - **Revised after blind review 1 (R1-4, author, 2026-11-30).** "Never computed" is replaced by the distinction
    between inaccessible raw computations and the sealed null-family exception (§7, "The development redaction
    boundary"). Real system AUCs of any arm or component are not computed as open development diagnostics; only the
    equal-reliability null-family runner computes them transiently, inside the sealed exception.
- **Synthetic scores.**
  - They come from a prespecified, arm-independent procedure.
  - Score distributions and structural tie patterns may be kept or resampled without using real arm performance.
    (Since R1-4, "tie patterns" means tie-group multiplicities and size histograms only, without claim identities or
    any link to truth labels.)
  - Their relation to the reference truth is imposed through prespecified simulation parameters.
- **Two simulation regimes:**
  - **Null simulations:** the H1 boundary (AUC = 0.50); the H3 boundary (mean paired difference = 0). (The H2 boundary
    of the first version is no longer confirmatory after the revised D6.)
  - **Added after blind review 1 (R1-2):** the equal-reliability null family on the real pipeline, with its own pass
    criterion (D3, "Cross-fold dependence"). (Retired as a gate after plasmode run 3, author, 2026-12-01.)
  - **Alternative simulations:**
    - prespecified effect sizes for H1 and H3;
    - prespecified scenarios of world-level variance and cross-arm dependence;
    - paired world-level simulation that preserves the evaluation design.
- **The fixed-sequence procedure** is evaluated under the relevant null configurations, for both the size of each test
  and the overall family-wise type-I error.
- **Sensitivity analyses** cover plausible ranges of:
  - the between-world variance;
  - the within-world correlation of paired arms;
  - component-level score distributions and ties;
  - Monte Carlo permutation variability.
- **Choosing N.** The design and the sample size are chosen from a prespecified conservative sensitivity scenario, not
  from observed system performance.
- **What may be shown.** Only allowed structural diagnostics, simulated type-I error rates, simulated power and Monte
  Carlo uncertainty summaries (from theoretical bounds and plasmode simulations, never from real permutation AUCs;
  R1-4). Real system-arm AUCs and performance differences stay hidden until the confirmatory
  analysis is authorized.
- **Not for tuning.** Development simulations cannot be used to tune the real system or to choose confirmatory
  parameters from observed predictive performance.

Designer's note on D5.1:
- **What "keeping the score distribution" may mean.** It may only mean keeping the multiset of degree values and their
  tie structure. Degree values themselves are truth-free. (Since R1-4, tie structure means multiplicities and size
  histograms only; the plasmode specification is still open, see blind review 1, R1-3.)
- **What it may not mean.** It must not keep the pairing between real claims and real degrees, because that pairing
  is exactly the real AUC.
- **How.** The synthetic procedure reassigns degree values to claims through a latent variable whose association with
  truth is set only by the simulation parameter.
- **Requirements for the plasmode specification (designer, after blind review 1, R1-3).** Blind review 1 found that a
  claim-level latent variable understates the world-level variance: in the real system the L–S difference comes from 8
  source degrees per world, shared by all claims of a source and carried by max and min, and errors cluster. In the
  reviewer's toy, a claim-level plasmode tuned to the same mean effect had a world-level SD of the paired difference 2.1
  to 3.0 times smaller, which would understate a paired t-test's N 4.5 to 9 times. The specification, written before any
  development run and brought to the author, therefore:
  1. generates effects at the source level: synthetic source degrees pushed through the real max–min on the real claim
     universe, keeping each claim's supporting sources and the fold structure, not a per-claim latent variable;
  2. keeps identical synthetic scores in every arm for claims whose score is source-independent;
  3. places the H3 null at realistic score levels (discreteness, ties, the real component structure), not only at an
     AUC of 0.50;
  4. states a numeric conservative value for the world-level SD of the paired L–S difference, with its justification,
     and a sensitivity range up to at least twice that value;
  5. writes the coherence relation of the effects into the scenarios: δ(H2) = δ(H3) + (AUC_S − AUC_E), so δ2 = δ3
     implies AUC_S = AUC_E, against the structural agreement effect of R1-1 (H2 is descriptive now, but the scenarios
     must stay coherent);
  6. since the author chose strict redaction (R1-4, option a), no real quantity anchors the variance scenario: this is
     stated, and N is chosen at the upper end of the conservative range.

**D5.2, smallest effects of interest (author, 2026-11-30).** Prespecified for the power analysis and the interpretation:

| Hypothesis | Reference | Smallest effect of interest |
|---|---|---|
| H1, ordinal validity | AUC 0.50 | AUC 0.556, so δ1 = 0.056 above the null boundary; about d = 0.20 standardized separation under the equal-variance binormal model, AUC = Φ(d/√2) |
| H2, equal-degree comparison (descriptive since the revised D6) | difference 0 | world-level macro-AUC difference δ2 = +0.020, an interpretation reference only |
| H3, source-specific learning | difference 0 | world-level macro-AUC difference δ3 = +0.020 |

- **How δ2 and δ3 read.**
  - ~~The observed-class component cancels in the paired comparisons of H2 and H3, so Δmacro = (ΔOR + ΔD)/3.~~
    **Corrected by the author after blind review 1 (R1-12, 2026-11-30):** for H3 (and the descriptive H2), the paired
    macro-AUC difference decomposes as Δmacro = (ΔOC + ΔOR + ΔD)/3. OC cancels exactly only when ΔOC = 0. The
    difference in the OC component is generally expected to be small, but it is not assumed to be zero. On
    development worlds at m = 4, the **OC score variability under five test degree vectors** was a median of 5.3% of
    OC claims per fold, with an observed maximum of 28%. Blind review 1 measured it as the share of OC claims whose
    score differed across five test degree vectors (the constants 0.30, 0.60 and 0.90, and two draws from
    U(0.55, 0.97)). It is not a measurement of the source-path-sensitive mask (s_all1 ≠ s_class) and is not identified
    with it (author, 2026-11-30).
    These shares concern claim counts; they do not set the size of ΔOC directly, because the AUC rests on pairwise
    comparisons and a few changed scores can affect many pairs. At the chosen v0.6 density, these shares are measured
    again, per world and fold, and reported; the m = 4 values stay historical development findings and are never used
    as results of the new experiment. H2 is descriptive; H3 is the confirmatory analysis.
  - An equal improvement of 0.030 in each of OR and D corresponds to 0.020 in the macro-AUC.
  - This is an illustrative balanced effect scenario. It does not mean that each component must improve by 0.030 on
    its own.
- **Designer's correction (2026-11-30)** to the reading above, which the designer had proposed:
  - In general Δmacro = (ΔOC + ΔOR + ΔD)/3. The formula (ΔOR + ΔD)/3 holds only when ΔOC = 0.
  - Under unthresholded scoring, an OC claim raised above its typicality by an R1 derivation depends on the source
    degrees (see the correction note under D2.3). ΔOC is expected to be small but is not zero.
  - The smallest effects of interest themselves (δ1, δ2, δ3) are unaffected. The power simulations include ΔOC through
    the share of OC claims whose score depends on source degrees.
  - The author acknowledged this correction (2026-11-30).
- **Effect scenarios.** The power simulations include both balanced and prespecified asymmetric component-effect
  scenarios.
- **No effect on the tests.** These values are design and interpretation targets only. They do not change the
  confirmatory null hypotheses, the levels or the fixed-sequence procedure of D1, D2.5 and D6.
- **Non-rejection.** Failing to reject a null hypothesis does not mean that the true effect is below the smallest
  effect of interest.

**D5.3, power target and sample size (author, 2026-11-30): joint sequential power of at least 0.80.**
- **The target.** N, the number of eligible independent synthetic worlds, is set by the probability that both
  confirmatory hypotheses are rejected within the prespecified fixed sequence: P(R1 ∩ R3) ≥ 0.80.
  - R1: H1 is rejected.
  - R3: H3 is rejected after H1.
  - (The first version read P(R1 ∩ R2 ∩ R3); with H2 descriptive under the revised D6, the target covers H1 and H3.
    Designer's consequence of the revised D6, recorded in the decision register.)
- **Effects.** Power is evaluated at the smallest effects of interest: H1 at AUC 0.556; H3 at a mean paired macro-AUC
  difference of +0.020.
- **Scenario.** N is chosen from the prespecified conservative sensitivity scenario of the structural plasmode
  simulations (D5.1).
- **What is estimated and reported.**
  - The joint rejection probability is estimated directly.
  - The rejection probability at each step and the probability of reaching each step are also reported.
- **Monte Carlo uncertainty.** The uncertainty of the estimated power is quantified and reported. The chosen N must
  meet the joint target of 0.80 even when this simulation uncertainty is taken into account.
- **Choice.** The smallest N that meets the prespecified power criterion is chosen before any confirmatory data are
  generated.
- **If the required N exceeds the computing budget**, before the design is frozen:
  1. allocate more computing resources; or
  2. accept and document a lower joint power target explicitly.
- **Fixed after results.** The smallest effects of interest, the level, the test procedure and N do not change after
  the confirmatory results are seen.
- **No hiding.** If the target power is not reached, this is not hidden by reporting only the marginal power for H1.
- **Revised (author, 2026-12-01; plasmode question 2): a two-scenario power requirement.** This revision replaces the
  original joint condition above ("both confirmatory hypotheses rejected at the smallest effects of interest", H1 at
  0.556 and H3 at +0.020 together); the replacement is stated, not hidden.
  - N₀ = max(N_H1, N_joint), each estimated by direct simulation; marginal powers are never multiplied.
    - N_H1: the smallest N at which H1 has power ≥ 0.80 in the H1-only scenario at macro-AUC_L = 0.556 (κ = 0;
      within-component score permutation π).
    - N_joint: the smallest N with P(R1 ∩ R3) ≥ 0.80 in the undiluted joint scenario at E[Δ_H3] = +0.020 (λ_T ≥ 0,
      π = 0).
  - Limitation (author): if the H1 macro-AUC of the joint scenario is above 0.556, N_joint does not measure the power of
    the joint alternative in which exactly 0.556 and +0.020 hold at the same time. The two requirements show that the
    H1 test has enough power at its smallest effect of interest and that the H1–H3 decision chain has enough power in
    the H3 alternative scenario. A protocol requiring both smallest effects in the same world would also have to show
    that this joint scenario is reachable; the two-scenario design does not guarantee that.
  - The Monte Carlo rule, the budget rule, "fixed after results" and "no hiding" above apply to both requirements.
  - Made operational (implementation contract, 2026-12-01): each requirement is met when the one-sided 95% Wilson
    lower bound of its rejection probability over 2,000 experiments is ≥ 0.80 (at least 1,630 successes), at the
    smallest grid N from which this holds at every larger grid N; the H1-only scenario is calibrated to exactly 0.556
    (within 0.0005), the joint scenario to "at least 0.556"; N_joint is read under the two-fold SD variance stress
    transformation.

**D5.4, the maximum number of world-generation attempts (author, 2026-11-30): a formula on a conservative eligibility
rate.**
- **The formula.** M = ⌈2N / p_L⌉.
  - N is the required number of eligible independent worlds.
  - p_L is the one-sided 95% Wilson lower confidence bound of the estimated joint world eligibility rate.
- **Joint eligibility.** A world is eligible only if both cross-fitting evaluation folds meet all component
  requirements of D2.4 on their own.
  - The rate is estimated on development worlds generated under the frozen D2.4 and D3 procedures.
  - It rests on the joint eligibility event across both folds, not on a per-fold rate, unless an independence
    assumption is explicitly justified.
- **Why the factor 2.** At the conservative rate p_L, it makes about 2N eligible worlds expected.
- **The binomial diagnostic.** 2N/p_L is not by itself a guarantee of completion. The probability of reaching at least N
  eligible worlds within M attempts, P(Binomial(M, p_L) ≥ N), is computed and reported as a design diagnostic. No new
  success threshold is introduced.
- **The extended diagnostic (author, after blind review 1, R1-14, 2026-11-30).** With M = ⌈2N / p_L⌉ the expected
  number of eligible worlds at p_L is about 2N, so P(Binomial(M, p_L) ≥ N) ≈ 1 for any realistic N. That shows that
  the formula works at the design rate, not how robust it is. The question is: how far may the true eligibility rate
  fall below the conservative bound before the probability of reaching N eligible worlds drops below 95%?

  | Scenario | Probability | Meaning |
  |---|---|---|
  | development estimate | p = p̂ | the observed eligibility rate |
  | conservative estimate | p = p_L | the lower bound used for M |
  | stress scenario | p = p_L / 2 | the eligibility rate halved |
  | critical threshold | p = p* | the rate at which the probability of enough worlds is 95% |

  - p* solves P(Binomial(M, p*) ≥ N) = 0.95; the ratio ρ = p*/p_L is reported with it.
  - Designer's examples (exact binomial tails, rounded):

    | N | p_L | M | P at p_L | P at p_L/2 | p* | p*/p_L |
    |---|---|---|---|---|---|---|
    | 30 | 0.974 | 62 | 1.000 | 0.569 | 0.579 | 0.595 |
    | 60 | 0.901 | 134 | 1.000 | 0.559 | 0.515 | 0.572 |
    | 40 | 0.518 | 155 | 1.000 | 0.541 | 0.315 | 0.609 |

    In these three cases the critical threshold is about 57–61% of p_L: the formula also buffers a serious fall of
    the eligibility rate.
  - **Rules:**
    1. the M formula does not change;
    2. no new success or failure threshold is introduced;
    3. the four probability outputs are computed before the design freeze;
    4. p* is found by numerical root finding with the exact binomial probability;
    5. the development estimate, the Wilson lower bound and the stress scenario are shown separately;
    6. these diagnostics are not changed after looking at confirmatory results.
  - **Assumption.** The binomial model assumes independent world-generation attempts with a common eligibility
    probability. If the eligibility rate is seriously heterogeneous across seeds or generation conditions, this
    diagnostic alone may not be enough.
- **If fewer than N eligible worlds are obtained in M attempts:**
  - the confirmatory experiment is declared to have too few eligible worlds;
  - no verdict is given on any confirmatory hypothesis;
  - the number of attempts, the eligibility rate and the rejection reasons are reported.
- **Frozen before generation.** The formula, the development sample, the estimated p_L and the resulting integer M are
  frozen before confirmatory world generation begins. M cannot change once confirmatory generation has started.

Designer's note: if the development eligibility rate is low (for example p̂ below 0.5), the designer tells the author
before the freeze. Eligibility then narrows the estimand noticeably, and that should be a conscious decision.

**Verdict rule and descriptive contrasts.**
- The verdict rule is fixed before any world is drawn. Its falsifiability is certified with Truth_Gate, as in v0.5.
- ~~Learned against shuffled (H3) is confirmatory, after H1 (revised D6).~~ **Replaced (author, 2026-12-06):** "H1 is
  the sole confirmatory test. The paired within-pair L–S contrast (H3) is descriptive and is reported independently of
  H1's outcome. H3 carries no confirmatory p-value, rejection decision, or pass/fail category. K0 is reported as a
  diagnostic reference alongside H3 and is not used for statistical correction."
- Descriptive: learned against equal (H2) with its decomposition ΔH3 + ΔHeterogeneity; cross-fitted against in-sample
  learned (in-sample blame); the true-reliability arm.

## 6. Decisions before any code (author; asked one at a time)

| Id | Decision | Status |
|---|---|---|
| D1 | the primary claim: B1, as superiority or as non-inferiority | **decided (2026-11-30):** (c) superiority primary (H0: AUC ≤ 0.50, H1: AUC > 0.50, ties 0.5) on held-out data, with dependence-aware uncertainty; the v0.5-compatible T-2 secondary; effect size, confidence intervals and strata reported. **Bounded after blind review 1 (R1-6, 2026-11-30):** H1 = within-component discrimination summarized by the equal-weight macro-AUC (not each component above 0.50); the information claim rests on H3; secondary descriptive cross-component pooled AUC and H3 on the source-path-sensitive subset (s_all1 ≠ s_class). **Scope after plasmode run 3 (author, 2026-12-01):** H1 confirms the ordinal discrimination of the L arm's final scores against the chance reference 0.50 (equal-weight macro-AUC within OC/OR/D); not evidence that it comes from the learned source degrees or adds to the architecture |
| D2 | the primary measure and verdict rule: AUC or another ordinal measure; unit of inference; observed and derived statements; threshold | **D2.1 decided (2026-11-30):** (a) the world is the unit, one AUC per arm per world, equal weights, paired differences for H2 and H3, eligibility rule prespecified, pooled AUC only descriptive. **D2.2 decided (2026-11-30):** (c) three strata OC, OR, D assigned by direct evidence independently of degrees; equal-weight macro-AUC = (AUC_OC + AUC_OR + AUC_D)/3 for every arm and hypothesis; component AUCs always reported; weights never renormalized. **D2.3 decided (2026-11-30):** (c) common claim universe per world and evaluation partition, built from all evaluation evidence without the 0.50 threshold; score = unthresholded polarity-specific support (0 only without any support); contested atoms keep both claims; correctness from the reference world; groups by direct evidence; v0.5-compatible T-2 secondary with its own definitions. **D2.4 decided (2026-11-30):** (a) eligible if each of OC, OR and D has at least one correct and one wrong claim (truth labels and universe only); the first N eligible worlds from a prespecified seed sequence, with a maximum number of attempts; otherwise "not enough eligible worlds" and no confirmatory result; rejections, acceptance rate and selection effects reported; no imputation, no renormalization. **After blind review 1 (R1-17):** the minimum stays at one correct and one wrong claim per component and pass, never raised from development results; a descriptive ≥ 5/≥ 5 sensitivity analysis after the confirmatory run. **D2.5 decided (2026-11-30):** (a) one-sided one-sample t-tests at α = 0.05 on world-level values (H1 against 0.50; H2, H3 on paired differences; H2 descriptive since the revised D6); world-level paired bootstrap intervals with a one-sided 95% lower bound; shuffled arm = mean over a fixed P, seeds and results stored, Monte Carlo error assessed in development (since R1-4: P from theoretical bounds and plasmode simulations, never from real permutation AUCs); t-test validity checked by null simulations before confirmatory data; no change after results. D2 complete; the smallest AUC of interest moves to D5. **D2.2–D2.3 made operational after blind review 1 (R1-5, 2026-11-30):** initial facts μ > 0; score s(f) = max λ ∈ (0, 1] over first-stage closures, two independent computations; common universe with a zero-score invariant; OC = shared-PCM observed class (μ⁺ > 0), OR = same-polarity report in the evaluation fold, D = Derived / Other; D_derive rows only, D_validate unused; two mandatory verification tests |
| D3 | how source degrees are cross-fitted | **decided (2026-11-30):** (a) two-fold cross-fitting by ground-atom clusters; each fold trains once and is evaluated once; M_w = mean of the two fold macro-AUCs; each evaluation fold eligible on its own; universe from the evaluation fold's relation evidence only; sources shared (structural coverage constraint if needed); one shared PCM fit as class context; R4 probability 0.25 per pass, 0.50 in at least one pass; unseen sources not tested. **Revised after blind review 1 (R1-2, 2026-11-30):** (a) the split isolates direct reports, not derived facts; claims can be scored in both passes; equal-reliability null family on the real pipeline before the freeze (Wilson upper bound of the H3 rejection rate ≤ 0.10, unit = a complete null experiment; failure blocks the freeze); safety-wall sensitivity (secondary); structural overlap diagnostics. **After plasmode run 3 (author, 2026-12-01):** the equal-reliability null family is retired as a gate, since H3 is descriptive |
| D4 | the independent world generator | **decided (2026-11-30):** (a) the present generator with new, prespecified, non-overlapping, previously unused seeds; an independent generator is deferred to v0.7 (§5, D4). **Density after blind review 1 (R1-7, 2026-11-30):** one m per world, m* = smallest m in {4, 5, 6, 8, 10, 12, 16} with median_w C_{w,A}(m) ≥ 5 and median_w C_{w,B}(m) ≥ 5; no grid extension; D5 redone after m is fixed |
| D5 | the number of new worlds and the power calculation, including where its effect sizes come from (§7) | **D5.1 decided (2026-11-30):** (a) structural plasmode simulation with synthetic, arm-independent scores on development worlds; null and alternative regimes; fixed-sequence size and family-wise error checked; sensitivity ranges; N from a conservative prespecified scenario. **Revised after blind review 1 (R1-4):** strict performance redaction; real AUCs only transiently inside the sealed equal-reliability null-family runner, which releases only the aggregate H3 rejection rate, its Wilson upper bound and pass/fail. **D5.2 decided (2026-11-30):** δ1 = 0.056 (AUC 0.556, d ≈ 0.20), δ2 = δ3 = +0.020 macro-AUC; balanced and asymmetric component scenarios; design and interpretation targets only. **D5.3 decided (2026-11-30):** (a) N = smallest number of eligible worlds with P(R1 ∩ R2 ∩ R3) ≥ 0.80 (P(R1 ∩ R3) since the revised D6) at the smallest effects, under the conservative plasmode scenario, Monte Carlo uncertainty included; stepwise rejection and reach probabilities reported; over budget → more resources or an explicit lower target before the freeze. **D5.3 revised (author, 2026-12-01, plasmode question 2):** a two-scenario requirement, N₀ = max(N_H1, N_joint): H1-only power ≥ 0.80 at 0.556 (κ = 0, within-component score permutation) and P(R1 ∩ R3) ≥ 0.80 in the undiluted joint scenario at +0.020; it replaces the joint smallest-effect condition, and this is stated. **D5.4 decided (2026-11-30):** M = ⌈2N / p_L⌉ with p_L the one-sided 95% Wilson lower bound of the joint (both-fold) eligibility rate on development worlds; P(Binomial(M, p_L) ≥ N) reported; fewer than N eligible worlds → no verdict; formula, sample, p_L and M frozen before confirmatory generation. **Diagnostic extended after blind review 1 (R1-14):** P(Binomial(M, p) ≥ N) at p̂, p_L and p_L/2, the critical rate p* (exact binomial, root finding) and p*/p_L; M unchanged; no new threshold. **D5 complete.** **After plasmode run 3 (author, 2026-12-01):** H1 the only confirmatory hypothesis; N_joint leaves the sample-size calculation; N₀ = N_H1 = 30, M₀ = 64 |
| D6 | which arm results count as support for the hypothesis | **decided (2026-11-30):** (c) fixed-sequence test H1 → H2 → H3. **Revised after blind review 1 (R1-1, 2026-11-30):** (a) confirmatory H1 (E[AUC_L] > 0.50) → H3 (E[AUC_L − AUC_S] > 0, paired, shuffling randomness accounted for), one-sided α = 0.05 each, family-wise error controlled; H2 descriptive, no gate, reported per world and component as ΔH2 = ΔH3 + ΔHeterogeneity; the equal arm is a homogeneous-degree control with c = median of the training fold's learned degrees per pass (minimum and maximum as descriptive sensitivity); true arm a reference outside the sequence. **Revised after plasmode run 3 (author, 2026-12-01):** H1 the only confirmatory hypothesis; H3, the matched within-pair L–S comparison, descriptive with the K0 diagnostic curve, no p-value or rejection decision, no K0-corrected effect |

The designer also fixes the following with a stated rationale, never from observed predictive performance. Each comes to
the author before the freeze.
- ~~the rule for the common degree of the equal arm~~ (decided by the author with the revised D6);
- ~~the report density of the training folds, by a truth-free rule in the manner of v0.5's density study~~ (decided
  by the author after blind review 1, R1-7: one m per world by the structural rule of D4; the designer runs the
  structural study and brings m* to the author);
- the structural source-coverage constraint for the fold split, if one is needed (D3);
- the number P of permutations, from theoretical bounds and plasmode simulations (D2.5 as revised after R1-4);
- the specification of the plasmode and null simulations, the conservative scenario and the sensitivity ranges (D5);
- the equal-reliability null family (R1-2): the common reliability value, the reporting-opportunity and coverage
  strata, the number of complete null experiments, and how they are built within the computing budget;
- the tolerance ε of the assignment-sensitive mask (R1-6 follow-up). Designer's note: the scores are selected by max
  and min from the same floating-point degree values, with no arithmetic, and a permutation reassigns the same values,
  so exact equality (ε = 0) is well defined; the proposal comes to the author with the other items; **decided by the
  author (2026-12-06, option (a)): ε = 0 over the 16 allowed within-pair permutations of the same world-fold, identity
  included (see the assignment-sensitive mask, "Tolerance and permutation space")**;
- whether the shuffled arm's permutation space is restricted by reporting-opportunity or coverage strata (the author's
  condition for the symmetry argument of the assignment-sensitive mask; the confirmatory H3 currently permutes
  uniformly among all sources); (author, 2026-12-01, plasmode question 3: in the R1-2 null family, the differences in
  M_s/n_s, the blame-opportunity rate, and in coverage are handled as prespecified strata); **decided by the author after
  plasmode run 2 (2026-12-01): the confirmatory H3 uses the conditional S arm, permutations only within prespecified
  structural opportunity/coverage strata (see "Decided (author, 2026-12-01, after run 2): conditional H3")**;
- the implementation of the three runners that enforce the redaction boundary (§7; their interfaces are the author's,
  R1-5), with tests that the development runner cannot reach the AUC functions and that no log of the sealed runner
  holds an AUC value.

The scored set is settled by D2.3.

**What the pre-registration must also fix (designer, after blind review 1, R1-9 and R1-10).** Proposals; each comes to
the author before the freeze.
- **Controls and certification (R1-9; protocol rules 1.3, 1.5, 1.6, 1.15 and the checklist):**
  - **Decided (author, 2026-12-06, option (a)): R1-9 after plasmode run 3.** Statistical control and software
    verification are kept apart: H1 keeps a statistical control that catches it working wrongly; the H3 estimator gets
    software checks that catch it being computed wrongly; H3 gets no confirmatory pass condition and no reverse-assignment
    comparison on the real data. New layout (author): H1 control kept (the reversal twin must fail; revised the same day into a deterministic mirror-identity check (see "Decided (author, 2026-12-06, option (b)): the v0.6 verdict mapping", under the verdict table below)); H3 control removed
    (no statistical failure condition for H3); gate tied to H1's confirmatory decision only; fidelity extended with an
    independent 16-permutation implementation and a synthetic sign test; verdict table separates H1, confirmatory, from
    H3, descriptive. Author: "showing that an estimator is computed correctly does not show that the phenomenon it
    measures is scientifically established; in TESARON's evidence architecture these two gates must stay apart."
  - **H1:** a reversal twin (1 − score within each component) ~~must fail~~; **revised (author, 2026-12-06):** a
    deterministic mirror-identity check, not an inferential control with a rejection criterion (see "Decided (author, 2026-12-06, option (b)): the v0.6 verdict mapping", under the verdict table below);
  - **H3:** ~~the learned d_s assigned to the sources in reverse rank order must fail; the equal-reliability null family
    (R1-2) shows H3's size on the real structure;~~ (after plasmode run 3, H3 is descriptive and R1-2 retired as a gate:
    this control comes back to the author with the remaining R1-9 items); **replaced (author, 2026-12-06; the author's
    text):**
    - "The former reverse-rank H3 control is removed. H3 is descriptive and has no inferential pass/fail control. The
      equal-reliability null-family certification (R1-2) is no longer part of the v0.6 confirmatory procedure.
    - The implementation correctness of the paired within-pair 16-permutation L–S estimator is instead covered under
      the correctness checks. No reverse-rank contrast on the real evaluation data is introduced as a separate control
      statistic."
    - Reasons (author): keeping a failure condition for H3 would bring back, under another name, the confirmatory
      structure that was removed; (b), a real-data number for the reversed assignment, is rejected: the permutation ρ =
      (1, 1, 1, 1) that reverses all four pairs already belongs to Ω (|Ω| = 16), so presenting it as a separate control
      arm would single out one permutation of the same S space; it need not fall below the mean on the real data, and a
      real-data-specific result would need its own reading and invite a learning-superiority narrative; (c), a
      Truth_Gate certification of H3, would carry the structure built for confirmatory tests over to an H3 that is no
      longer confirmatory, an unneeded layer.
  - **gate:** plus and minus worlds with synthetic correctness on real universe structures, judged by the same
    world-level t-test functions, certified with Truth_Gate as in v0.5; (since 2026-12-06, author: tied to H1's
    confirmatory decision only);
  - **fidelity:** independent implementations, importing nothing from `tesaron.decoder`, `tesaron.encoder` or
    `tesaron.belnap`, of the fold split, the universe, the scores (the two computations of R1-5 B), the groups, the
    tie-aware AUC, the macro-AUC and the per-fold estimator; plus the two mandatory tests of R1-5;
    - **H3 estimator correctness checks (author, 2026-12-06; the author's text):**
      1. "An independent reference implementation of the paired within-pair 16-permutation L–S estimator must
         reproduce the production implementation's 16 individual permutation AUCs and their prespecified aggregate.
      2. A prespecified synthetic fixture must verify the expected direction of the estimator: a positive L–S
         difference for the correctly assigned configuration and a negative difference for the configuration in which
         all four source pairs are reversed.
      These are implementation-correctness checks only. They do not constitute an inferential H3 test, an empirical
      control result, or evidence of source-specific reliability learning."
    - **Details (author):** compared are the complete enumeration of the 16 allowed permutations, the separate tie-aware
      AUC under each permutation, the mean of the 16 values and the final L–S difference. Equality of the final
      difference alone is not enough: the 16 intermediate AUCs must match too, or implementation errors that cancel each
      other could go unnoticed. Bit-for-bit equality may be kept, with the floating-point summation order fixed; or
      the AUCs may be compared as exact integer numerators and denominators. Sign test: Δ_π = AUC_π − (1/16) Σ_{σ∈Ω}
      AUC_σ, with Δ_identity > 0 and Δ_reverse < 0 for the all-pairs-reversed assignment; this is a deliberately built
      property of the fixture, not a general theorem; its purpose is to catch a wrongly implemented permutation
      direction, sign or L–S subtraction order. Both checks run on synthetic data; no new statistical result is
      drawn from or reported on the real v0.6 data.
  - **verdict table:** every combination of H1 and H3 outcomes, and "not enough eligible worlds", mapped to fixed
    sentences, with "not tested" wording after the sequence stops. (Since 2026-12-06, author: H1 confirmatory and H3
    descriptive kept apart; H3 is reported descriptively regardless of H1, R1-7 as replaced; the fixed sentences come
    to the author with the remaining items.)
    - **Decided (author, 2026-12-06, option (b)): the v0.6 verdict mapping.** The designer's draft architecture is
      accepted with three corrections (the reversal twin, the two-sided bootstrap discordance, the HB number) and
      clarifications of which blocks appear with which outcome. The mapping is frozen in this form.
      - **Designer's error, corrected by the author.** The draft said the reversal twin "is not rejected, as required"
        and that it could be rejected only through an implementation error. That is false: with the tie-aware AUC,
        AUC(1 − s) = 1 − AUC(s), so a′_w = 1 − a_w for every world and t_reverse = −t_original exactly; with the
        one-sided rejection region t ≥ t₀.₉₅,N−1, the twin cannot be rejected when H1 is supported, but when the data
        give, say, t = −2.0 the twin has t = +2.0 and is rejected. That is not a code error but ordinal discrimination
        in the opposite direction; declaring the run invalid would censor a valid finding against H1's expected
        direction and contradict R1-7, under which a non-rejection is a meaningful finding.
      - **Outcomes, in order of precedence (one is printed):**
        1. **Invalid run:** a shared score, universe, seal or mathematical-implementation invariant is broken; no
           performance output. Fixed sentence: "No verdict: the prespecified validity check ⟨code⟩ failed at ⟨stage⟩."
           The invalidating conditions include the reversal identity failing: "the reversed-score AUCs are not
           complementary to the original AUCs, or the corresponding t-statistic is not the negative of the original
           statistic" (replacing "the reversal twin is rejected", which is removed). Printed: the fixed code of the
           failed check, the stage of the failure, the attempt and eligibility counts, the prespecified structural
           error counts, the run-validity status. Not printed: AUC values, H1/H3 differences, t-statistics and
           p-values, bootstrap results, verdict sentences. No performance reading follows a failed correctness check.
        2. **Not enough eligible worlds:** the 64 generation attempts are complete and fewer than 30 eligible worlds
           were obtained. Fixed sentence: "Not enough eligible worlds: ⟨n_e⟩ of ⟨M⟩ attempts were eligible, ⟨N⟩
           required; no verdict on H1." followed by the attempts, the eligibility rate and the rejection reasons, and
           by a descriptive report on the eligible worlds obtained: the OC, OR and D component AUCs, the matched
           within-pair H3 L–S difference, H2 with the heterogeneity decomposition, all descriptive; no H1 t-test or
           p-value, no bootstrap lower bound, no supported/not-supported sentence. The sentence "Descriptive estimates
           are conditional on the eligible worlds obtained within the prespecified generation-attempt limit." is
           added. With zero eligible worlds no estimate is computed; with one or very few worlds the statistics that
           cannot be computed are shown as missing, with no impression of artificial precision.
        3. **H1 supported:** 30 eligible worlds, every validity check complete, t at or above the prespecified
           critical value. Fixed sentence: "H1 is supported: the equal-weight macro-AUC of the learned system's final
           scores exceeds the chance reference 0.50 (mean ⟨a⟩ over ⟨N⟩ eligible worlds; one-sided one-sample t-test,
           t(⟨N−1⟩) = ⟨t⟩, p = ⟨p⟩, α = 0.05; one-sided 95% bootstrap lower bound ⟨b⟩). Within the OC/OR/D components
           the system scores showed ordinal discrimination between reference-correct and reference-incorrect claims.
           This does not show that the discrimination comes from the learned source degrees."
        4. **H1 not supported:** the same validity conditions, t below the critical value. Fixed sentence: "H1 is not
           supported: mean ⟨a⟩ over ⟨N⟩ eligible worlds; t(⟨N−1⟩) = ⟨t⟩, p = ⟨p⟩; bootstrap lower bound ⟨b⟩. This is a
           meaningful finding against the expected ordinal discrimination of the present system and calls for
           reassessing the current ordinal-validity expectation; non-rejection alone does not show that ordinal
           discrimination is absent."
      - **Process order (author):** at most 64 generation attempts; if the first 30 eligible worlds are obtained, H1
        uses these 30; with fewer than 30 eligible after 64 attempts no H1 verdict, but the descriptive analyses on the
        eligible worlds obtained are presented.
      - **Critical value:** the decision uses the exact critical value of the t distribution, t₀.₉₅,N−1 (computed by
        `audit.v06.ttest.t_crit_95`; 1.69913 at N = 30), never the rounded 1.6991, which is display only. The t-test
        alone decides the verdict (D2.5).
      - **Blocks printed with a valid verdict (outcomes 3 and 4), in this order:**
        1. H1's scope text ("Scope and interpretation limit of H1"), unchanged.
        2. R1-7's replaced text ("What H1's result carries"): only with a valid H1 verdict; not with "not enough
           eligible worlds" (no verdict, so no result reading) and never with an invalid run.
        3. The OC, OR and D component AUCs separately, with "H1 does not require each component to exceed 0.50." (the
           macro-AUC exceeding 0.50 does not require each of the three components to exceed it).
        4. The reversal identity, as a deterministic mirror check with no rejection criterion: "The component-wise
           reversal identity was verified: the reversed-score macro-AUC equals 1 − a, and the corresponding
           one-sample t-statistic equals −t. The reversal is an implementation-correctness check, not a separate
           inferential hypothesis test; no independent rejection criterion is applied."
        5. Bootstrap discordance, in either direction (t-test supports H1 and the bootstrap lower bound does not exceed
           0.50, or t-test does not support H1 and the bound exceeds 0.50): "The bootstrap secondary estimate and the
           prespecified t-test are discordant with respect to the 0.50 reference. The confirmatory verdict follows the
           prespecified one-sample t-test exclusively." The bootstrap never changes the verdict; its resampling unit is
           the world (never folds or claims, by the statistical-unit decision).
        6. H3 descriptive: the mean, SD, median and quartiles of the world-level matched within-pair L–S differences
           (computed from world-level differences; the 16 permutations and the folds are never used as independent
           observations); the author's mandatory results sentence; beside it run 3's K0 diagnostic, P(R1 ∩ R3) =
           0.3815 at N = 30 (763/2000), one-sided 95% Wilson upper bound 0.3995, labelled as not the exact H3 null, not
           a nominal type-I calibration and not a correction distribution; never subtracted from the H3 difference.
           K0 is presented as a separate historical plasmode diagnostic: with fewer eligible worlds (say 22 of 64) it
           is never shown as if computed on those worlds.
        7. H2 descriptive with ΔH2 = ΔH3 + ΔHeterogeneity, on the same set of worlds; the identity holds for the mean
           differences, and SDs or quartiles are not expected to add; the S–E difference is never called a pure
           architectural effect.
        8. HB: 111/2000 = 0.0555 at N = 30; over the N grid 6,005/110,000 = 0.0546; the 55 grid points share the same
           power bank and are not independent experiments. "No criterion was prespecified for HB. These results are
           reported descriptively and do not alter the H1 threshold or sample size."
        9. The limitation sentence carried from v0.5 (synthetic worlds, the same model family, rules given in advance,
           no test of natural-language or open-world generalization). (Since 2026-12-06: v0.5's sentence followed by
           the R1-16 paragraph as decided, see "Decided (author, 2026-12-06, option (b)): the limitations block".)
      - **No H1 × H3 meaning table** (author, accepted): H3 has no outcome categories.
      - **The two H3 software checks of R1-9 (author):** the independent 16-permutation L–S reference implementation and
        the synthetic sign test are deterministic software-verification conditions run before confirmatory generation,
        not real-data results. If the reference implementation does not agree, publication of the H3 descriptive
        estimator is blocked. An error that affects H1's shared score computation or data integrity invalidates the
        whole run; an error specific to H3 is never turned into a statistical gate for H1. This keeps the independent
        reporting status of H1 and H3.
      - ~~**Designer's completions, to be confirmed by the author in the PREREG draft review:** with "not enough eligible
        worlds", (i) the reversal identity is verified on the component AUCs only (no t-statistic is produced), (ii)
        H1's scope text, the HB block and the limitation sentence, which carry no result, are printed with the
        descriptive report.~~ **Confirmed by the author (2026-12-06) with two refinements:**
        - (i) With n_e < 30 the mirror identity is checked on the eligible worlds both per component, AUC^rev_{c,w} = 1 −
          AUC_{c,w} for c ∈ {OC, OR, D}, and for the macro combination, AUC^rev_{macro,w} = 1 − AUC_{macro,w}, so that
          the component computation and the macro combination are both verified. No t-statistic, no p-value, no
          inference on the twin; a broken identity fails the validity check (invalid run); with zero eligible worlds the
          check is marked *not evaluable*, which is not a failure.
        - (ii) H1's scope text, the HB block and the limitation sentence are printed with the descriptive report. The
          scope text is headed "**Prespecified H1 scope (not evaluated in this run)**": H1's scope does not change when
          30 eligible worlds are not obtained, but the test is not completed. The HB block is presented as a diagnostic
          finding of the completed plasmode run 3, never as if obtained from the partial world sample. The limitation
          sentence is kept in every case: the absence of a verdict does not remove the limits of synthetic worlds and a
          fixed model family. R1-7's text stays printed only with a valid H1 verdict.
      - Author's assessment: the mapping produces a real confirmatory verdict for H1 while keeping H3 in the same report
        without turning it into a second confirmatory hypothesis; turning the twin into a mirror check avoids
        classifying a real finding that contradicts the expectation as a software error.
- **Implicit choices (R1-10), with a proposed value or rule each:**

  | Choice | Proposal |
  |---|---|
  | fold-split generator and seed role | PCG64 from a salted role; an ineligible split is never redrawn |
  | rows split | `D_derive` report rows only (decided, R1-5 E) |
  | P permutations | independent uniform permutations per pass, the identity allowed, seeds stored; whether the space is restricted by opportunity strata is open (R1-6 follow-up) |
  | the in-sample arm | degrees learned on the evaluation fold itself (v0.5 learned on the whole `D_derive`, which T-2-L keeps) |
  | bootstrap | percentile, B = 10,000 resamples, salted seed |
  | what counts against M | every draw: generation failures, v0.3 validity (PCM usable, \|H\| ≥ 10) and D2.4 eligibility |
  | the power criterion | the lower 95% Monte Carlo bound of P(R1 ∩ R3) ≥ 0.80 |
  | seed ranges | development and confirmatory ranges fixed and disjoint, previously unused |
  | the coverage threshold for "enough reports" | a number fixed before the structural study (at m = 4 the smallest per-source per-fold count was 7, median 11.5) |

  **Decided (author, 2026-12-06, option (b)): R1-10 after plasmode run 3.** The table above is the first proposal
  (history). The designer's revised table was accepted for most rows, with five precisions (rows 1, 2, 6, 8, 9) that make
  the preregistration language exact, and the following frozen texts:

  | # | Choice | Decided |
  |---|---|---|
  | 1 | fold split | "Atom-cluster split into F = 4 folds, balanced in the number of relation atoms (fold atom counts differ by at most one); all reports, both polarities, and all sources belonging to the same ground atom remain together. The split is never redrawn; an ineligible split counts against M." The balance is over atom counts, never over report counts or per-source opportunities. The confirmatory split stream derives from the post-freeze salt (row 8); PCG64(720000 + i) of the F study was the development procedure. |
  | 2 | rows | "Only D_derive is used; D_validate is excluded from the A-7(b) confirmatory pipeline. Relation-report rows are partitioned by ground-atom clusters. The common PCM fit uses the D_derive feature rows once and is shared across folds." (So "report rows only" can never be read as excluding the shared PCM fit.) |
  | 3 | P permutations | per world-fold the 16 allowed within-pair permutations of the four matched pairs (\|Ω\| = 2⁴ = 16), identity included, counted over source identities, never de-duplicated, one AUC per permutation and then the mean; no RNG seed. "No permutation Monte Carlo error" refers only to the enumeration of the 16-element permutation space; it does not remove the Monte Carlo uncertainty of world generation or of the bootstrap. |
  | 4 | in-sample arm | degrees learned on each evaluation fold itself; a descriptive arm. |
  | 5 | bootstrap | world-level resampling with replacement (never folds or claims), percentile, B = 10,000, salted seed; paired arms resampled with the same world indices. H1: the secondary one-sided 95% lower bound, the 5th percentile of the bootstrap distribution. H2: descriptive intervals with the same world-level pairing. H3: mean, SD, median and Q1–Q3 only; "No bootstrap confidence interval or inferential uncertainty statement is produced for H3." (A one-sided lower bound above zero could create significance language in a descriptive report.) |
  | 6 | what counts against M | E_attempt = E_generation ∧ E_v0.3 ∧ E_D2.4, with D2.4 requiring at least one correct and one wrong claim in each of OC, OR and D in all four evaluation folds. Condition (author): p_L must be the Wilson lower bound of the probability that a raw generation attempt passes every stage and yields an eligible world; if the 0.94337 computation did not already cover the joint success of the three stages, M₀ = 64 could not be kept automatically and p_L would be recomputed and put into the D5.4 formula again (not a new threshold: the denominator and the probability must measure the same event). |
  | 7 | power criterion | one-sided 95% Wilson lower bound of P(R1) ≥ 0.80, at N = 30 and at every larger grid N; N_H1 = N₀ = 30; N_joint^cond and P(R1 ∩ R3) are not criteria; the old joint H1–H3 power condition does not return to the verdict architecture. |
  | 8 | seeds | two separate fields. Development history: every seed range used (v0.2–v0.5, the v0.6 design studies and the plasmode runs), listed in the PREREG. Confirmatory generation: separate roles (world, encoding, split, bootstrap) derived deterministically from the salt fixed after the freeze; each role's stream deterministic, the roles separated; a reproducible derivation procedure, not only a list. The 16-permutation enumeration needs no RNG seed. (The author's remark on a hash commitment of the salt is an open point, see below.) |
  | 9 | coverage threshold | superseded by the F-study rule; no new per-source report threshold. E_train: min over f of median_w C_{w,f} ≥ 5, where C_{w,f} = median_s c_{s,w,−f} is the median over sources of the per-source blame counts in the training folds of evaluation fold f (not that every source has five reports); E_eval: the Bonferroni Wilson lower bound (simultaneous over the seven candidate F) ≥ 0.50; the smallest F meeting both is F = 4. Per-source per-fold report counts are a descriptive report, not a threshold. |

  - **Verifications (designer, 2026-12-06, from the code and the committed outputs; no label, no AUC read):**
    - Row 1: `audit.v06.folds.split_relation_atoms_balanced` permutes the sorted relation atoms of the vocabulary (class
      atoms excluded) with PCG64(split seed).permutation and gives the atom at position j fold j mod F; the assignment is
      independent of the reports. Precision: the balance is over the vocabulary's relation atoms, so the number of atoms
      that carry reports can differ between folds by more than one.
    - Row 2: the single shared PCM fit uses only the feature rows of `D_derive` (this plan, D3 and R1-5); `D_validate`
      is unused.
    - **Row 6, the author's condition: met; M₀ = 64 stands.** The F study's development sample is the first 100 raw
      draws: `audit.v06.drawing.draw_valid_omega` counts every raw draw, and both FOLD_STUDY outputs record `draws` 100,
      `n_valid` 100, `generator_failed` 0, `n_rejected_draws` 0 at ω = 1; FOLD_STUDY_eval_sealed.json records 100 of 100
      eligible at F = 4. So the 100/100 behind p_L = 0.94337 is the joint event generation ∧ v0.3 validity ∧ D2.4 over
      raw attempts (the validity check is `audit.v05.worlds.check_valid_v05`, v0.3's `check_valid_v03_run` with
      calibration off), and M₀ = ⌈2·30 / 0.94337⌉ = 64 is confirmed.
    - Row 9: the plan defines C_{w,f} = median_s c_{s,w,−f} and the condition as the minimum over folds of median_w
      C_{w,f} ≥ 5, as the author states.
  - ~~**Open (designer → author): the salt procedure.**~~ The author's row 8 had the salt fixed after the freeze and added
    that its commitment could be recorded by hash before the freeze and revealed after confirmatory generation; a
    pre-freeze commitment needs the salt to exist before the freeze. v0.5's procedure: the Independent session draws
    the salt (32 random bytes) only after the freeze commit is public, its read-only record is hashed, and the salt is
    published with the run.
  - **Decided (author, 2026-12-06, option (a)): post-freeze salt generation, v0.5's procedure.** The freeze comes first,
    the salt draw after. (b), a pre-freeze hash commitment, would guarantee that the salt is not changed but would not
    stop whoever holds it from generating worlds before the freeze: it moves trust from the cryptographic commitment to
    the salt holder; (a) removes that dependence. The author's text (to be carried into the preregistration):
    - "Post-freeze salt generation. The v0.6 confirmatory seed procedure follows the v0.5 post-freeze procedure.
      1. The complete protocol and implementation are frozen in a public commit before salt generation.
      2. An independent session generates a single 32-byte cryptographically random salt using secrets.token_hex(32),
         only after the freeze commit is publicly available.
      3. The salt is recorded in run/v06/SALT.json and retained as a read-only, append-only run artifact. No redraw or
         seed selection is permitted.
      4. The SHA-256 digest of the decoded 32 salt bytes is recorded in an append-only addendum to the freeze record.
         The original freeze commit is not amended.
      5. Role-specific random streams (world, encoding, split, bootstrap) are derived deterministically using the
         prespecified, frozen role-derivation procedure.
      6. The salt and its digest are retained to permit independent verification and exact reproduction after
         confirmatory generation.
      No pre-freeze salt commitment is required. The salt does not exist until after public protocol freezing, so no
      design participant can use it to generate or inspect confirmatory worlds before the design is frozen. Any
      operational failure must not trigger a new salt draw. A new confirmatory generation with a different salt
      requires a documented protocol revision, independent review, and a new freeze decision."
    - **Order (author):** (1) the design is frozen (code, PREREG, the seed-derivation algorithm, the role separation and
      the reporting contract complete; the freeze commit public); (2) the independent session draws the salt once,
      `salt_hex = secrets.token_hex(32)`, no redraw; (3) `run/v06/SALT.json` is written and kept read-only; (4) the
      SHA-256 is computed and written to the freeze record as an append-only addendum in a later commit; (5)
      confirmatory generation builds the world, encoding, split and bootstrap streams with the frozen derivation; (6)
      after generation the recorded salt is checked against the SHA-256 and every stream can be reproduced.
    - **Digest bytes (author):** the hash is over the 32 raw bytes the hex text represents, `hashlib.sha256(bytes.fromhex(
      salt_hex)).hexdigest()`, so JSON formatting or whitespace cannot affect verification. (v0.5 recorded the SHA-256 of
      the read-only salt record file; v0.6 hashes the decoded salt bytes.) The original freeze commit is never amended;
      the post-freeze hash record verifies the salt's integrity, and the evidence of when it was generated is the
      independent draw record and the public commit that follows it.
    - **Last safeguard (author):** a post-freeze salt is not enough on its own. The seed-derivation algorithm, the role
      names, the indexing, the byte encoding and the conversion to the PRNG must also be frozen before the salt is
      drawn; otherwise different world sequences could be produced by changing the derivation path even with the same
      salt.

## 7. Known information and the no-pilot rule

- **Known to the designer and the author:**
  - every v0.5 result;
  - the post-run audit's numbers on development worlds.
- **Not computed by anyone in this project:** an AUC on any v0.5 world. `run/v05/PER_WORLD.json` holds every
  statement's degree and correctness, so this AUC can be computed from public data.
- **v0.5's worlds (designer's reading of the boundary below):**
  - No v0.6 performance metric is computed on v0.5's test or development worlds before the v0.6 freeze either.
  - ~~If the author ever wants a descriptive look before then, it is recorded as known information. Design choices
    may then change only by the author, with that disclosure, as with v0.2's Q-ε_d.~~ **Removed by the author after
    blind review 1 (R1-7, 2026-11-30).** A descriptive look can itself shape design decisions; calling an analysis
    descriptive rather than confirmatory does not remove its influence on design choices.
  - If a new inspection of v0.5 AUCs is ever needed, it is not a routine design option. It is a documented protocol
    change that requires independent review, and that review cannot restore blindness afterwards.
- **Known v0.5 results, documented as known information (author, R1-7).** The pre-registration must not give the
  impression that these were never seen:
  - T-2 at m = 4: 40 of 50 (the test worlds, and also the development worlds of the post-run audit);
  - T-2 at m = 5: 47 of 50 (development worlds, post-run audit);
  - the pooled band errors: 0.507, 0.367 and 0.179;
  - the error structure concentrated in derived tie groups.
- **Known-information table (author's first version, R1-7, 2026-11-30).** Not only the design decisions, but the
  direction in which each could create an advantage. The pre-registration carries the completed table.

  | Design decision | Known beforehand | Expected direction of the effect |
  |---|---|---|
  | a higher m than 4, by the structural condition | T-2 failed at m = 4, passed at m = 5 | in favour of T-2; potentially positive for H1 and H3 too |
  | two-fold cross-fitting | the training data are halved | possibly negative for learning and H3 |
  | the within-component macro-AUC | the problems in derived tie groups were seen before | can hide cross-component errors; can make H1 look more favourable than the pooled AUC |
  | T-2 kept in-sample | v0.5's T-2 already showed the positive and negative band behaviour | in favour of the in-sample result; the cross-fitted T-2 may be weaker |
  | H3's L–S comparison | the source-specific learning contribution is the main forward-looking question | no predetermined direction |

  - **H2.** A higher density can strengthen the L arm, but ΔH2 = AUC_L − AUC_E, so the change in the E arm matters too.
    With the present information, the direction of H2 cannot be fixed.
  - **H3.** Denser reporting can strengthen the learned estimates, but it does not guarantee that the correct source
    assignment beats a random one.
- **The development redaction boundary (author, 2026-11-30, a separate decision).**
  - **Truth labels may be used.** Development worlds may use the reference worlds' truth labels for structural
    diagnostics, eligibility analysis and prespecified statistical calibration.
  - **Allowed outputs:**
    - claim counts by OC, OR and D;
    - the share of source-independent claims within D;
    - world eligibility and rejection rates;
    - structural diagnostics of fold balance and source coverage;
    - empirical type-I error rates under prespecified null simulations;
    - simulated power from the plasmode simulations of D5.1;
    - ~~permutation-to-permutation variability and its decrease as P grows~~ (withdrawn, R1-4);
    - the H3 rejection rate of the equal-reliability null family (R1-2), within the sealed exception below;
    - the structural diagnostics of cross-fold dependence (training-closure overlap by group, claim overlap between
      passes, Jaccard overlap, claims scored once and twice, atom-level report overlap, safety-wall exclusions; R1-2).
  - **Outputs that stay inaccessible until the confirmatory design is frozen:**
    - learned-arm AUCs;
    - equal-arm AUCs;
    - mean shuffled-arm AUCs;
    - performance differences between arms;
    - any per-world or pooled performance comparison.
  - **Null simulations** may report only prespecified rejection-rate summaries, never the underlying performance scores.
  - **No design choice from performance.** Development results cannot be used to choose parameters or design elements
    from observed predictive performance.
  - **Enforced in code.** All redaction rules are implemented and documented before any confirmatory data are generated.
    The boundary is not left to the researcher's discipline alone. The development tools have a reporting layer that
    does not release performance metrics, and the null test's rejection rate is the only performance-like output
    allowed. A developer cannot inspect AUC results by accident.
- **The redaction boundary as revised after blind review 1 (author, R1-4, 2026-11-30): strict performance
  redaction, with a sealed null-family exception.** Where this block and the list above differ, this block governs.
  - **A. The general development restriction.** Real system AUCs derived from real confidence degrees and reference
    world truth labels are not computed as open development diagnostics. The restriction covers:
    - the learned, equal, shuffled, true-reliability reference and in-sample arms;
    - OC, OR, D and the macro-AUC;
    - world-level, fold-level, pooled and component-level AUCs;
    - all arm comparisons and AUC differences;
    - individual permutation AUCs and their variance, standard deviation or distribution.
    - Such outputs cannot be disclosed, made persistent, logged or used for design adaptation.
  - **B. The sealed null-family exception.**
    - The equal-reliability null-family runner may transiently compute the AUCs needed to run the prespecified
      H1 → H3 procedure with the real reference labels.
    - Raw scores, AUCs, differences, test statistics and individual p-values stay inaccessible and are not stored
      persistently or logged.
    - The only allowed null-family outputs:
      - the aggregate H3 confirmatory rejection rate over independent complete simulation runs;
      - its one-sided 95% Wilson upper confidence bound;
      - the prespecified pass or fail decision.
    - These summaries may be used only to evaluate the prespecified null-family calibration criterion. They cannot be
      used to tune system parameters, P, effect assumptions or the confirmatory design.
  - **C. Choosing P by Monte Carlo.** The real shuffled-arm permutation distribution is not examined during
    development. P is chosen from theoretical Monte Carlo error bounds for scores bounded in [0, 1], plasmode
    simulations with synthetic scores and prespecified structural and tie scenarios, and a conservative sensitivity
    range for score and permutation variability (D2.5 as revised).
  - **D. The structural output allowlist.** Allowed structural summaries include:
    - claim counts by OC, OR and D, without counts by correctness class;
    - source-dependent OC shares;
    - fold-level group sizes;
    - tie-group multiplicities and size histograms, without claim identities or any link to truth labels;
    - structural R4 retention rates;
    - cross-fold source coverage;
    - cross-fold atom and claim overlap;
    - safety-wall exclusion counts;
    - the per-pass medians C_{w,p}(m) of implicated-report counts for the density rule (R1-7; designer's addition,
      truth-free);
    - eligibility status and the failing component, without counts of correct or wrong claims.
    - Structural outputs must not preserve claim–score–truth mappings or reveal the clustering of correctness.
  - **Enforcement in code (author, 2026-11-30, with R1-5).** The boundary is implemented in code, not only in the
    documentation. The development and null-family runners have separate reporting interfaces:
    - **Development runner (structural reports):** has no access to the AUC evaluation functions and exports only
      structural diagnostics.
    - **Sealed null runner (restricted internal computation):** may compute AUCs; externally it releases only the H3
      rejection count, the rejection rate, the Wilson upper bound and the decision. Its debug logs must not write AUC
      values either; otherwise the boundary is breached at the implementation layer.
    - **Confirmatory runner (after the design freeze):** runs all pre-registered tests and produces the confirmatory
      report.
  - **E. The reporting boundary.**
    - Every earlier statement that real AUCs are "never computed" is replaced by the distinction between inaccessible
      raw computations and the sealed null-family exception.
    - Every earlier general permission for "permutation variability" is withdrawn.
    - The only performance-based development output allowed is the prespecified aggregate null-family H3 rejection
      summary.
- **New data for the verdict:**
  - v0.6 uses new test worlds and a new salt drawn after the freeze is public;
  - v0.5's test worlds are not reused for the verdict.

## 8. Work order (author)

1. Redefine reading (b): document B1, B2 and B3 as separate research claims.
2. Write this plan: metrics, arms, cross-fitting and the dependence between errors.
3. Blind review in the Independent session, above all of whether the design separates the architecture's effect from
   learning.
4. Pre-registration and freeze: parameters, sample size and verdict rules fixed before any result is seen.
   - **Sequence of the pre-registration phase (author, 2026-12-06, option (a): text first, then code).** The main
     safeguard is that the confirmatory implementation never starts to define the protocol: the PREREG text fixes the
     estimands, the sampling scheme, the statistical decisions and the reporting obligations; the code implements them
     and makes them auditable.
     1. PREREG_v0.6 draft: the designer drafts it from the present decisions, parallel to PREREG_v0.5.
     2. Methodological review: the author reviews the draft for scope, internal consistency, definitions, decision
        rules, numerical parameters and reporting obligations; ambiguities are never left to the coding.
     3. Text–code mapping table: before coding, every normative PREREG item gets its function, inputs, outputs and
        verification test, so that no decision stays implicit in the code alone.
     4. Confirmatory runner: kodlayici implements the approved text; the truth-free counts of contested atoms are
        computed and recorded in this step.
     5. Independent blind review of text and code together. A real protocol problem it finds is corrected first in the
        text, and the code is then updated to the corrected text; the code's current behaviour never defines the
        protocol retroactively.
     6. Truth_Gate, freeze and salt: after the review findings are closed and the required approvals are complete.
     - Why not (b), text and code in parallel (author): parallel development raises the risk that implementation
       details leak into design decisions. H1's sole confirmatory status, H3's descriptive position, the 16-permutation
       space, the mask definitions and the verdict mapping are one connected protocol; a silent change of any of them
       during coding would be a pre-registration integrity problem, not only a software bug.
     - Approving the text does not freeze the protocol: first the design review of the text, then the review of the
       code's conformity to the text, last the independent review and the formal freeze.
5. The runs: synthetic worlds first, with independent verification. Real knowledge graphs are separate, later research.

## 9. The research line (author)

- v0.2–v0.4: the cost in accuracy of admitting weaker evidence.
- v0.5: the ordering relation between confidence degrees and accuracy.
- v0.6: whether this relation comes from learned epistemic information.
- v0.7: whether the ordering generalizes to independent and real knowledge settings.
