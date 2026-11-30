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
| shuffled | the cross-fitted learned degrees permuted among the sources, K permutations | source-specific learning; H3 | arm S |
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

**Primary hypothesis (author, decision D1, 2026-11-30).** The learned degrees carry information about the
correctness of statements beyond a random ordering.
- **Scope of D1 as bounded after blind review 1 (author, R1-6, 2026-11-30):** "A-7(b) investigates, under the
  prespecified synthetic world distribution and evaluation protocol, the within-component ordinal discrimination of
  the learned system's scores, and the additional contribution of the correct assignment of source degrees over random
  assignment."
- The claim that the learned degrees carry information rests mainly on H3, not on H1. H1 alone does not establish a
  source-specific learning contribution (see "What H1 and H3 test", after D6).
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
- **H3.** Does assigning the learned source degrees to the right sources improve the ranking, compared with a random
  assignment of the same degrees?
- **Cross-component ordering is not tested by H1.** The macro-AUC never compares a claim of one component with a claim
  of another. B1 as worded concerns all statements; H1 answers it within components, on average over pairs, and not as
  monotonicity.
- **Boundary.** These definitions make H1's claim honest. They do not strengthen generalization beyond the synthetic
  world distribution, on which the estimand is conditional.
- **What H1's result carries (author, after blind review 1, R1-7, 2026-11-30).** Fixed sentence: "On the basis of
  v0.5's results and the present architectural reasons, the alternative hypothesis of H1 is expected to be supported
  (H0 rejected). Such a result will not provide as much new information as H3 for the main forward-looking scientific
  claim of A-7(b). H1 nevertheless remains the prespecified confirmatory test and the gate of H3. If H1 is not
  supported, that will be a meaningful finding that questions the present assumption of ordinal validity."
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
  - **Definition.** For each world, evaluation pass and claim: s_0(f) is the score in the L arm, s_k(f) the score under
    the k-th random source assignment, K the prespecified number of permutations.
    M_A(f) = 1 if max_{0≤k≤K} s_k(f) − min_{0≤k≤K} s_k(f) > ε, and 0 otherwise.
    - 1: the score varies across the examined source assignments.
    - 0: the score stays constant across all examined source assignments.
    - The numerical tolerance ε is fixed in advance: the numerical counterpart of "a zero difference" must be defined.
  - **Rules for the mask:**
    1. it is built independently of the reference truth labels;
    2. it is used unchanged in the L, S and E arms;
    3. it is built separately for each world and evaluation pass;
    4. it is never changed after looking at results;
    5. its results are reported descriptively only.
    - It is not an invariance test under all possible permutations. It is a sensitivity classification conditional on
      the K examined permutations.
  - **What the symmetry gives, and what it does not.** H3's null is H0: E[AUC_L − AUC_S] ≤ 0. That is not the same as
    the sharp null under which the source assignments are fully exchangeable.
    - The mask is symmetric in L and the K permutations. So it does not systematically favour L when: the source
      assignments are exchangeable under the null; the permutation mechanism preserves that exchangeability; and, where
      sources differ in reporting opportunity or coverage, the allowed permutation space takes this into account. Under
      these conditions, no systematic advantage of L over the permutations is expected under the common, symmetric mask.
    - This does not show that the masked analysis is unbiased under the broader H3 null E[Δ] ≤ 0, nor that any test on
      it keeps a nominal error rate.
    - No new confirmatory p-value or H3 success criterion is attached to this analysis. The primary H3 test, unmasked,
      is not changed in any way.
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
  - Both masks are kept and both stay descriptive. The confirmatory backbone H1 → H3 is not touched.
- **Also reported (truth-free):** per world and per component, the share of claims whose score is source-independent.
- **Designer's proposal (blind review 1, R1-15), for the author before the freeze: within-atom concordance of
  contested atoms.** Keeping both polarities of a contested atom is sound, and their labels are complementary. But
  when the two claims fall into different strata (D|OC and D|OR pairs: 782 and 209 of 1,942 contested atoms over 40
  folds at m = 4), the macro-AUC never compares them, so which side the system favours on a contested atom is not
  evaluated in the primary analysis. Proposal: report descriptively, per world and per stratum pair, the share of
  contested atoms on which the correct side scores higher (ties 0.5), for each arm. Confirmatory reporting only (it
  needs truth labels).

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
  cross-fitted degrees among the sources, and its AUC is averaged over K permutations per world.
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
  - Each world's score is the mean AUC over K permutations of the source degrees: AUC_S,w = (1/K) Σ_k AUC_S,w,k.
  - K is prespecified and the same for every world.
  - The permutation seeds and every permutation's result are stored (in the confirmatory run).
  - The Monte Carlo uncertainty is assessed during development, by checking that it shrinks as K grows, and reported
    in the methods.
  - **Revised after blind review 1 (R1-4, author, 2026-11-30).** The real shuffled-arm permutation distribution is
    not examined during development. K is chosen from:
    - prespecified theoretical Monte Carlo error bounds for scores bounded in [0, 1];
    - plasmode simulations with synthetic scores and prespecified structural and tie scenarios;
    - a conservative sensitivity range for score and permutation variability.
    - The real system's permutation AUC distribution, or a pooled standard deviation of it, cannot be used to choose K.
    - K, the randomization procedure and the permutation seeds or seed-generation protocol are frozen before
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
  - ~~for the Monte Carlo error, only the spread of the shuffled AUCs across permutations and how it falls with K~~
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
    criterion (D3, "Cross-fold dependence").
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
- Learned against shuffled (H3) is confirmatory, after H1 (revised D6).
- Descriptive: learned against equal (H2) with its decomposition ΔH3 + ΔHeterogeneity; cross-fitted against in-sample
  learned (in-sample blame); the true-reliability arm.

## 6. Decisions before any code (author; asked one at a time)

| Id | Decision | Status |
|---|---|---|
| D1 | the primary claim: B1, as superiority or as non-inferiority | **decided (2026-11-30):** (c) superiority primary (H0: AUC ≤ 0.50, H1: AUC > 0.50, ties 0.5) on held-out data, with dependence-aware uncertainty; the v0.5-compatible T-2 secondary; effect size, confidence intervals and strata reported. **Bounded after blind review 1 (R1-6, 2026-11-30):** H1 = within-component discrimination summarized by the equal-weight macro-AUC (not each component above 0.50); the information claim rests on H3; secondary descriptive cross-component pooled AUC and H3 on the source-path-sensitive subset (s_all1 ≠ s_class) |
| D2 | the primary measure and verdict rule: AUC or another ordinal measure; unit of inference; observed and derived statements; threshold | **D2.1 decided (2026-11-30):** (a) the world is the unit, one AUC per arm per world, equal weights, paired differences for H2 and H3, eligibility rule prespecified, pooled AUC only descriptive. **D2.2 decided (2026-11-30):** (c) three strata OC, OR, D assigned by direct evidence independently of degrees; equal-weight macro-AUC = (AUC_OC + AUC_OR + AUC_D)/3 for every arm and hypothesis; component AUCs always reported; weights never renormalized. **D2.3 decided (2026-11-30):** (c) common claim universe per world and evaluation partition, built from all evaluation evidence without the 0.50 threshold; score = unthresholded polarity-specific support (0 only without any support); contested atoms keep both claims; correctness from the reference world; groups by direct evidence; v0.5-compatible T-2 secondary with its own definitions. **D2.4 decided (2026-11-30):** (a) eligible if each of OC, OR and D has at least one correct and one wrong claim (truth labels and universe only); the first N eligible worlds from a prespecified seed sequence, with a maximum number of attempts; otherwise "not enough eligible worlds" and no confirmatory result; rejections, acceptance rate and selection effects reported; no imputation, no renormalization. **After blind review 1 (R1-17):** the minimum stays at one correct and one wrong claim per component and pass, never raised from development results; a descriptive ≥ 5/≥ 5 sensitivity analysis after the confirmatory run. **D2.5 decided (2026-11-30):** (a) one-sided one-sample t-tests at α = 0.05 on world-level values (H1 against 0.50; H2, H3 on paired differences; H2 descriptive since the revised D6); world-level paired bootstrap intervals with a one-sided 95% lower bound; shuffled arm = mean over a fixed K, seeds and results stored, Monte Carlo error assessed in development (since R1-4: K from theoretical bounds and plasmode simulations, never from real permutation AUCs); t-test validity checked by null simulations before confirmatory data; no change after results. D2 complete; the smallest AUC of interest moves to D5. **D2.2–D2.3 made operational after blind review 1 (R1-5, 2026-11-30):** initial facts μ > 0; score s(f) = max λ ∈ (0, 1] over first-stage closures, two independent computations; common universe with a zero-score invariant; OC = shared-PCM observed class (μ⁺ > 0), OR = same-polarity report in the evaluation fold, D = Derived / Other; D_derive rows only, D_validate unused; two mandatory verification tests |
| D3 | how source degrees are cross-fitted | **decided (2026-11-30):** (a) two-fold cross-fitting by ground-atom clusters; each fold trains once and is evaluated once; M_w = mean of the two fold macro-AUCs; each evaluation fold eligible on its own; universe from the evaluation fold's relation evidence only; sources shared (structural coverage constraint if needed); one shared PCM fit as class context; R4 probability 0.25 per pass, 0.50 in at least one pass; unseen sources not tested. **Revised after blind review 1 (R1-2, 2026-11-30):** (a) the split isolates direct reports, not derived facts; claims can be scored in both passes; equal-reliability null family on the real pipeline before the freeze (Wilson upper bound of the H3 rejection rate ≤ 0.10, unit = a complete null experiment; failure blocks the freeze); safety-wall sensitivity (secondary); structural overlap diagnostics |
| D4 | the independent world generator | **decided (2026-11-30):** (a) the present generator with new, prespecified, non-overlapping, previously unused seeds; an independent generator is deferred to v0.7 (§5, D4). **Density after blind review 1 (R1-7, 2026-11-30):** one m per world, m* = smallest m in {4, 5, 6, 8, 10, 12, 16} with median_w C_{w,A}(m) ≥ 5 and median_w C_{w,B}(m) ≥ 5; no grid extension; D5 redone after m is fixed |
| D5 | the number of new worlds and the power calculation, including where its effect sizes come from (§7) | **D5.1 decided (2026-11-30):** (a) structural plasmode simulation with synthetic, arm-independent scores on development worlds; null and alternative regimes; fixed-sequence size and family-wise error checked; sensitivity ranges; N from a conservative prespecified scenario. **Revised after blind review 1 (R1-4):** strict performance redaction; real AUCs only transiently inside the sealed equal-reliability null-family runner, which releases only the aggregate H3 rejection rate, its Wilson upper bound and pass/fail. **D5.2 decided (2026-11-30):** δ1 = 0.056 (AUC 0.556, d ≈ 0.20), δ2 = δ3 = +0.020 macro-AUC; balanced and asymmetric component scenarios; design and interpretation targets only. **D5.3 decided (2026-11-30):** (a) N = smallest number of eligible worlds with P(R1 ∩ R2 ∩ R3) ≥ 0.80 (P(R1 ∩ R3) since the revised D6) at the smallest effects, under the conservative plasmode scenario, Monte Carlo uncertainty included; stepwise rejection and reach probabilities reported; over budget → more resources or an explicit lower target before the freeze. **D5.4 decided (2026-11-30):** M = ⌈2N / p_L⌉ with p_L the one-sided 95% Wilson lower bound of the joint (both-fold) eligibility rate on development worlds; P(Binomial(M, p_L) ≥ N) reported; fewer than N eligible worlds → no verdict; formula, sample, p_L and M frozen before confirmatory generation. **Diagnostic extended after blind review 1 (R1-14):** P(Binomial(M, p) ≥ N) at p̂, p_L and p_L/2, the critical rate p* (exact binomial, root finding) and p*/p_L; M unchanged; no new threshold. **D5 complete** |
| D6 | which arm results count as support for the hypothesis | **decided (2026-11-30):** (c) fixed-sequence test H1 → H2 → H3. **Revised after blind review 1 (R1-1, 2026-11-30):** (a) confirmatory H1 (E[AUC_L] > 0.50) → H3 (E[AUC_L − AUC_S] > 0, paired, shuffling randomness accounted for), one-sided α = 0.05 each, family-wise error controlled; H2 descriptive, no gate, reported per world and component as ΔH2 = ΔH3 + ΔHeterogeneity; the equal arm is a homogeneous-degree control with c = median of the training fold's learned degrees per pass (minimum and maximum as descriptive sensitivity); true arm a reference outside the sequence |

The designer also fixes the following with a stated rationale, never from observed predictive performance. Each comes to
the author before the freeze.
- ~~the rule for the common degree of the equal arm~~ (decided by the author with the revised D6);
- ~~the report density of the training folds, by a truth-free rule in the manner of v0.5's density study~~ (decided
  by the author after blind review 1, R1-7: one m per world by the structural rule of D4; the designer runs the
  structural study and brings m* to the author);
- the structural source-coverage constraint for the fold split, if one is needed (D3);
- the number K of permutations, from theoretical bounds and plasmode simulations (D2.5 as revised after R1-4);
- the specification of the plasmode and null simulations, the conservative scenario and the sensitivity ranges (D5);
- the equal-reliability null family (R1-2): the common reliability value, the reporting-opportunity and coverage
  strata, the number of complete null experiments, and how they are built within the computing budget;
- the tolerance ε of the assignment-sensitive mask (R1-6 follow-up). Designer's note: the scores are selected by max
  and min from the same floating-point degree values, with no arithmetic, and a permutation reassigns the same values,
  so exact equality (ε = 0) is well defined; the proposal comes to the author with the other items;
- whether the shuffled arm's permutation space is restricted by reporting-opportunity or coverage strata (the author's
  condition for the symmetry argument of the assignment-sensitive mask; the confirmatory H3 currently permutes
  uniformly among all sources);
- the implementation of the three runners that enforce the redaction boundary (§7; their interfaces are the author's,
  R1-5), with tests that the development runner cannot reach the AUC functions and that no log of the sealed runner
  holds an AUC value.

The scored set is settled by D2.3.

**What the pre-registration must also fix (designer, after blind review 1, R1-9 and R1-10).** Proposals; each comes to
the author before the freeze.
- **Controls and certification (R1-9; protocol rules 1.3, 1.5, 1.6, 1.15 and the checklist):**
  - **H1:** a reversal twin (1 − score within each component) must fail;
  - **H3:** the learned d_s assigned to the sources in reverse rank order must fail; the equal-reliability null family
    (R1-2) shows H3's size on the real structure;
  - **gate:** plus and minus worlds with synthetic correctness on real universe structures, judged by the same
    world-level t-test functions, certified with Truth_Gate as in v0.5;
  - **fidelity:** independent implementations, importing nothing from `tesaron.decoder`, `tesaron.encoder` or
    `tesaron.belnap`, of the fold split, the universe, the scores (the two computations of R1-5 B), the groups, the
    tie-aware AUC, the macro-AUC and the per-fold estimator; plus the two mandatory tests of R1-5;
  - **verdict table:** every combination of H1 and H3 outcomes, and "not enough eligible worlds", mapped to fixed
    sentences, with "not tested" wording after the sequence stops.
- **Implicit choices (R1-10), with a proposed value or rule each:**

  | Choice | Proposal |
  |---|---|
  | fold-split generator and seed role | PCG64 from a salted role; an ineligible split is never redrawn |
  | rows split | `D_derive` report rows only (decided, R1-5 E) |
  | K permutations | independent uniform permutations per pass, the identity allowed, seeds stored; whether the space is restricted by opportunity strata is open (R1-6 follow-up) |
  | the in-sample arm | degrees learned on the evaluation fold itself (v0.5 learned on the whole `D_derive`, which T-2-L keeps) |
  | bootstrap | percentile, B = 10,000 resamples, salted seed |
  | what counts against M | every draw: generation failures, v0.3 validity (PCM usable, \|H\| ≥ 10) and D2.4 eligibility |
  | the power criterion | the lower 95% Monte Carlo bound of P(R1 ∩ R3) ≥ 0.80 |
  | seed ranges | development and confirmatory ranges fixed and disjoint, previously unused |
  | the coverage threshold for "enough reports" | a number fixed before the structural study (at m = 4 the smallest per-source per-fold count was 7, median 11.5) |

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
    - ~~permutation-to-permutation variability and its decrease as K grows~~ (withdrawn, R1-4);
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
      used to tune system parameters, K, effect assumptions or the confirmatory design.
  - **C. Choosing K by Monte Carlo.** The real shuffled-arm permutation distribution is not examined during
    development. K is chosen from theoretical Monte Carlo error bounds for scores bounded in [0, 1], plasmode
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
5. The runs: synthetic worlds first, with independent verification. Real knowledge graphs are separate, later research.

## 9. The research line (author)

- v0.2–v0.4: the cost in accuracy of admitting weaker evidence.
- v0.5: the ordering relation between confidence degrees and accuracy.
- v0.6: whether this relation comes from learned epistemic information.
- v0.7: whether the ordering generalizes to independent and real knowledge settings.
