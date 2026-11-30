# Tesaron v0.6 plan: decomposing reading (b) of A-7

Status: plan, 2026-11-30. This is not a pre-registration.
- The author's decisions D1 to D6 and the development redaction boundary are recorded (§5, §6, §7).
- **Next step:** a blind review of this plan in the Independent session (§8).
- Until that review:
  - no code is written;
  - no world is drawn.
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
| concentration of errors | in each failing world one tie group (one degree) carries 40% to 90% of the wrong statements of the broken band; 71% of all wrong statements are derived (4601 of 6512) | derivations and tied error clusters need study; more worlds alone may not help |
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
| learned (cross-fitted) | source degrees learned from consistency with the rules (S-12) on the training fold, applied to the evaluation fold | the main system; H1, H2, H3 | the learned system (then in-sample) |
| equal | every source at one degree | the architecture without learning; H2 | considered and dropped (see below) |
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
  - c must be fixed by a stated rule before any truth is seen. One candidate is the median learned d_s of the world, as
    v0.5 review 1 proposed for this arm.
- **cross-fitting (D3 below):**
  - **Terms (author, 2026-11-30):** cross-validation and held-out evaluation are not the same thing. Cross-fitting
    combines them.
  - **Leakage rule (author):**
    - Sources may be shared between the training and evaluation parts. This is a deliberate choice: the question is
      how the system judges future reports of known sources.
    - The same report, or statements derived from it, must never fall on both sides. That would be data leakage.
  - **Purpose:** in v0.5 the same reports set the source degrees and were then scored (in-sample blame,
    `PREREG_v0.5.md` §2). On development worlds, a median of 15.5 observed statements per world (about 4%) had an
    implicated report on their own side. Cross-fitting separates two things: "the system doubts a report that
    conflicts" (local) and "the system has learned which sources are reliable" (transferable).
  - **Settled by D3:** the unit of the split (ground-atom clusters, two folds) and class evidence (shared). The report
    density of the training folds follows a truth-free rule (§6).
- **Which statements are scored.** With v0.5's emission threshold, an arm would change which statements exist, not
  only their order. D2.3 settles this: every arm is scored on a common claim universe built without the threshold.
- **The common degree of the equal arm under D2.3.** Scores are unthresholded, so c no longer decides which claims
  exist. It still decides how relation claims tie with the class typicalities through min, so it is still fixed by a
  stated rule before any truth is seen.

## 5. Measurement

**Primary hypothesis (author, decision D1, 2026-11-30).** The learned degrees carry information about the
correctness of statements beyond a random ordering.
- H0: AUC ≤ 0.50. H1: AUC > 0.50. The AUC is tie-aware: a tie counts 0.5.
- The primary analysis uses held-out data. Degrees are learned on one part of the data and evaluated on another (D3).
- The uncertainty estimate accounts for the dependence between statements, between sources and between worlds.
- **Secondary:** the v0.5-compatible T-2 criterion (three bands, non-inferiority) is reported for comparability with
  v0.5. It does not replace the primary AUC hypothesis and does not take precedence over it.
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
- **Consequence.** Whether the architecture contrast (learned against equal) enters the verdict therefore decides
  whether v0.6 can answer its goal (decision D6).

**Confirmatory framework (author, decision D6, 2026-11-30): a fixed-sequence hierarchical test.** Three hypotheses, in
this order:

| Step | Hypothesis | H0 | H1 | Comparison |
|---|---|---|---|---|
| H1 | ordinal validity | AUC_learned ≤ 0.50 | AUC_learned > 0.50 | against a random ordering |
| H2 | contribution beyond the architectural baseline | AUC_learned ≤ AUC_equal | AUC_learned > AUC_equal | paired, on the same synthetic worlds |
| H3 | source-specific learning | AUC_learned ≤ AUC_shuffled | AUC_learned > AUC_shuffled | paired, on the same synthetic worlds, accounting for the randomness of the shuffling |

- **Procedure:**
  - H1 is tested first.
  - H2 is tested only if H1 is rejected, and H3 only if H2 is rejected.
  - Each hypothesis is tested at the pre-specified level α.
  - The fixed sequence controls the family-wise type-I error rate without splitting α among the three tests.
- **Results:** each hypothesis gets its own result. Descriptive estimates and confidence intervals are reported even
  where the sequence stops.
- **The true-reliability arm** stays a reference benchmark, outside the confirmatory sequence.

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
  - H2: E[AUC_L,w − AUC_E,w] > 0;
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
  3. **Derived (D):** statements produced by the inference engine without direct evidence in the evaluation part for
     the same ground atom and polarity.
- A directly observed statement stays in its observed group even if it is also derivable. No statement is counted
  twice.
- **Aggregation.** In every world, the AUC is computed within each group separately, tie-aware (a tie counts 0.5). The
  world-level statistic is the equal-weight macro-AUC:
  - AUC_macro = (AUC_OC + AUC_OR + AUC_D) / 3.
  - The three components carry equal weight whatever their numbers of statements.
  - The same aggregation applies to every arm and to H1, H2 and H3.
- **Expected property.** The equal-degree arm should give AUC_OR = 0.50 by construction, provided both correctness
  classes are present.
- **Reporting and missing components.**
  - Component AUCs are always reported next to the macro-AUC.
  - Undefined component AUCs are handled by prespecified rules for world eligibility and missing components.
  - Component weights are never renormalized dynamically.
- **Interpretation:**
  - H1 evaluates the overall ordinal validity of the three-component score;
  - H2 the improvement over the equal-degree architecture;
  - H3 the contribution of source-specific learned degrees.
  - The OC component cannot be attributed to source-reliability learning and must not be read that way.

**D2.3, the evaluation universe and claim-level scoring (author, 2026-11-30): a common claim universe.**
- **Unit.** The unit of evaluation is a claim: a unique pair of a ground atom and a polarity.
- **Universe.** For each world and evaluation partition, the common claim universe is built once:
  - from all evidence in the evaluation partition, with the fixed inference rules;
  - without the 0.50 emission threshold.
  - Every arm is evaluated on this same universe.
- **Score, for each claim and arm:**
  - the claim's unthresholded, polarity-specific support degree after evidence combination and inference;
  - a claim with no support at all in an arm scores 0;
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
  secondary analysis.

Designer's notes on D2.3:
- **The score as a decoder quantity.** The unthresholded support degree is v0.5's degree with the floor removed: the
  highest α in (0, 1] at which the unchanged decoder still derives the claim (the max-min fixpoint over all evidence).
- **Universe and arms.** Every arm's closure lies inside the universe's closure, so no arm can produce a claim outside
  the universe.
- **Consequence for class evidence:**
  - A class unit's typicality is strictly positive for every class of every entity with feature rows in the partition:
    u = 1/(1 + (d²/η)^(1/(m−1))) > 0. So without a threshold every such class atom enters OC as a positive claim, most
    of them with low typicality.
  - Every rule with a class premise (R1, R2, R5, R6) then fires for every entity, at low degrees.
  - Many derived claims therefore have degrees set by typicality alone (min with a low typicality). These degrees are
    the same in every arm. They do not bias H2 or H3, but they dilute the D component's differences between arms, and
    with them the power of H2 and H3.
  - OC becomes the typicality ordering of all classes. It is identical across arms (it cancels in H2 and H3) and
    raises the level of H1.
  - The size of this dilution can be measured truth-free on development worlds: counts of claims per group, and the
    share of D claims whose degree does not depend on source degrees. It feeds the power calculation (D5).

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
  5. Report every rejected world and the reason for its rejection.
- **The estimand** depends explicitly on the prespecified eligibility criteria.
- **No imputation.** No undefined component AUC is artificially set to 0.50. Component weights are never renormalized
  dynamically.
- **Higher minimum counts.** Thresholds above one claim may be examined on independent development worlds, but never
  chosen from the results of the confirmatory analysis.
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
| H2, contribution over the equal-degree baseline | one-sample, one-sided t-test of the paired world-level differences | E[AUC_L,w − AUC_E,w] ≤ 0 | E[AUC_L,w − AUC_E,w] > 0 |
| H3, source-specific learning | one-sample, one-sided t-test of the paired world-level differences | E[AUC_L,w − AUC_S,w] ≤ 0 | E[AUC_L,w − AUC_S,w] > 0 |

- **Level.** Every test uses α = 0.05. The fixed-sequence procedure of D6 controls the family-wise type-I error rate.
- **Confidence intervals.**
  - They come from a world-level bootstrap.
  - The paired arms stay paired in the resampling: one bootstrap sample selects the same worlds for every arm.
  - For inference, the one-sided 95% lower confidence bound is reported. Two-sided 95% bootstrap intervals may be given
    as complementary estimates.
  - The t-tests carry the hypotheses; the bootstrap intervals assess the uncertainty by a second method.
- **The shuffled arm.**
  - Each world's score is the mean AUC over K permutations of the source degrees: AUC_S,w = (1/K) Σ_k AUC_S,w,k.
  - K is prespecified and the same for every world.
  - The permutation seeds and every permutation's result are stored.
  - The Monte Carlo uncertainty is assessed during development, by checking that it shrinks as K grows, and reported
    in the methods.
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
  - for the Monte Carlo error, only the spread of the shuffled AUCs across permutations and how it falls with K.
- The author fixed the boundary as a separate decision (§7). The pre-registration restates it.

**D3, the cross-fitting design (author, 2026-11-30): two-fold cross-fitting by ground-atom clusters.**
- **Assignment.** All reports on one ground atom go together into one of two folds, whatever their polarity and
  source. For example, every positive and negative report on Bird(x), from sources A, B and C, lands in the same fold.
  So the evidence of one fact never sits partly in training and partly in evaluation, which would be indirect leakage.
- **Two evaluation passes:**
  1. fold A trains the source-reliability estimates; fold B is evaluated;
  2. fold B trains; fold A is evaluated.
- Every report is evaluated exactly once. No atom is trained on part of its reports and tested on the rest.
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

**D4, the world generator (author, 2026-11-30): the present generator with new seeds; an independent generator is
deferred to v0.7.**
- **Generator and seeds.** The v0.6 confirmatory experiment uses the present Tesaron synthetic world generator, with
  prespecified, non-overlapping, previously unused seeds.
- **Fixed before confirmatory data.** The generator implementation, the rule templates, the source model and the world
  distribution parameters are fixed before any confirmatory data are generated.
- **Report density.** Allowed changes of report density in the training folds follow predefined rules that are
  independent of truth labels and of predictive performance.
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

**D5.1, power and type-I error under the redaction boundary (author, 2026-11-30): a structural plasmode simulation
with synthetic scores.**
- **Inputs.** Power and type-I calibration use the development worlds' claim universes, component assignments, fold
  structures, tie patterns and reference truth labels.
- **What is never used.** Real learned, equal-control and shuffled arm AUCs are never computed, disclosed or used to
  calibrate the confirmatory design.
- **Synthetic scores.**
  - They come from a prespecified, arm-independent procedure.
  - Score distributions and structural tie patterns may be kept or resampled without using real arm performance.
  - Their relation to the reference truth is imposed through prespecified simulation parameters.
- **Two simulation regimes:**
  - **Null simulations:** the H1 boundary (AUC = 0.50); the H2 boundary (mean paired difference = 0); the H3 boundary
    (mean paired difference = 0).
  - **Alternative simulations:**
    - prespecified effect sizes for H1, H2 and H3;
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
  Carlo uncertainty summaries. Real system-arm AUCs and performance differences stay hidden until the confirmatory
  analysis is authorized.
- **Not for tuning.** Development simulations cannot be used to tune the real system or to choose confirmatory
  parameters from observed predictive performance.

Designer's note on D5.1:
- **What "keeping the score distribution" may mean.** It may only mean keeping the multiset of degree values and their
  tie structure. Degree values themselves are truth-free.
- **What it may not mean.** It must not keep the pairing between real claims and real degrees, because that pairing
  is exactly the real AUC.
- **How.** The synthetic procedure reassigns degree values to claims through a latent variable whose association with
  truth is set only by the simulation parameter.

**D5.2, smallest effects of interest (author, 2026-11-30).** Prespecified for the power analysis and the interpretation:

| Hypothesis | Reference | Smallest effect of interest |
|---|---|---|
| H1, ordinal validity | AUC 0.50 | AUC 0.556, so δ1 = 0.056 above the null boundary; about d = 0.20 standardized separation under the equal-variance binormal model, AUC = Φ(d/√2) |
| H2, contribution over the equal-degree baseline | difference 0 | world-level macro-AUC difference δ2 = +0.020 |
| H3, source-specific learning | difference 0 | world-level macro-AUC difference δ3 = +0.020 |

- **How δ2 and δ3 read.**
  - The observed-class component cancels in the paired comparisons of H2 and H3, so Δmacro = (ΔOR + ΔD)/3.
  - An equal improvement of 0.030 in each of OR and D corresponds to 0.020 in the macro-AUC.
  - This is an illustrative balanced effect scenario. It does not mean that each component must improve by 0.030 on
    its own.
- **Effect scenarios.** The power simulations include both balanced and prespecified asymmetric component-effect
  scenarios.
- **No effect on the tests.** These values are design and interpretation targets only. They do not change the
  confirmatory null hypotheses, the levels or the fixed-sequence procedure of D1, D2.5 and D6.
- **Non-rejection.** Failing to reject a null hypothesis does not mean that the true effect is below the smallest
  effect of interest.

**D5.3, power target and sample size (author, 2026-11-30): joint sequential power of at least 0.80.**
- **The target.** N, the number of eligible independent synthetic worlds, is set by the probability that all three
  hypotheses are rejected within the prespecified fixed sequence: P(R1 ∩ R2 ∩ R3) ≥ 0.80.
  - R1: H1 is rejected.
  - R2: H2 is rejected after H1.
  - R3: H3 is rejected after H1 and H2.
- **Effects.** Power is evaluated at the smallest effects of interest: H1 at AUC 0.556; H2 and H3 at a mean paired
  macro-AUC difference of +0.020.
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
- **No hiding.** If the target power is not reached, this is not hidden by reporting only the marginal power for H1
  or H2.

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
- Learned against equal (H2) and learned against shuffled (H3) are confirmatory (D6).
- Descriptive: cross-fitted against in-sample learned (in-sample blame), and the true-reliability arm.

## 6. Decisions before any code (author; asked one at a time)

| Id | Decision | Status |
|---|---|---|
| D1 | the primary claim: B1, as superiority or as non-inferiority | **decided (2026-11-30):** (c) superiority primary (H0: AUC ≤ 0.50, H1: AUC > 0.50, ties 0.5) on held-out data, with dependence-aware uncertainty; the v0.5-compatible T-2 secondary; effect size, confidence intervals and strata reported |
| D2 | the primary measure and verdict rule: AUC or another ordinal measure; unit of inference; observed and derived statements; threshold | **D2.1 decided (2026-11-30):** (a) the world is the unit, one AUC per arm per world, equal weights, paired differences for H2 and H3, eligibility rule prespecified, pooled AUC only descriptive. **D2.2 decided (2026-11-30):** (c) three strata OC, OR, D assigned by direct evidence independently of degrees; equal-weight macro-AUC = (AUC_OC + AUC_OR + AUC_D)/3 for every arm and hypothesis; component AUCs always reported; weights never renormalized. **D2.3 decided (2026-11-30):** (c) common claim universe per world and evaluation partition, built from all evaluation evidence without the 0.50 threshold; score = unthresholded polarity-specific support (0 only without any support); contested atoms keep both claims; correctness from the reference world; groups by direct evidence; v0.5-compatible T-2 secondary with its own definitions. **D2.4 decided (2026-11-30):** (a) eligible if each of OC, OR and D has at least one correct and one wrong claim (truth labels and universe only); the first N eligible worlds from a prespecified seed sequence, with a maximum number of attempts; otherwise "not enough eligible worlds" and no confirmatory result; rejections, acceptance rate and selection effects reported; no imputation, no renormalization. **D2.5 decided (2026-11-30):** (a) one-sided one-sample t-tests at α = 0.05 on world-level values (H1 against 0.50; H2, H3 on paired differences); world-level paired bootstrap intervals with a one-sided 95% lower bound; shuffled arm = mean over a fixed K, seeds and results stored, Monte Carlo error assessed in development; t-test validity checked by null simulations before confirmatory data; no change after results. D2 complete; the smallest AUC of interest moves to D5 |
| D3 | how source degrees are cross-fitted | **decided (2026-11-30):** (a) two-fold cross-fitting by ground-atom clusters; each fold trains once and is evaluated once; M_w = mean of the two fold macro-AUCs; each evaluation fold eligible on its own; universe from the evaluation fold's relation evidence only; sources shared (structural coverage constraint if needed); one shared PCM fit as class context; R4 probability 0.25 per pass, 0.50 in at least one pass; unseen sources not tested |
| D4 | the independent world generator | **decided (2026-11-30):** (a) the present generator with new, prespecified, non-overlapping, previously unused seeds; an independent generator is deferred to v0.7 (§5, D4) |
| D5 | the number of new worlds and the power calculation, including where its effect sizes come from (§7) | **D5.1 decided (2026-11-30):** (a) structural plasmode simulation with synthetic, arm-independent scores on development worlds; null and alternative regimes; fixed-sequence size and family-wise error checked; sensitivity ranges; N from a conservative prespecified scenario. **D5.2 decided (2026-11-30):** δ1 = 0.056 (AUC 0.556, d ≈ 0.20), δ2 = δ3 = +0.020 macro-AUC; balanced and asymmetric component scenarios; design and interpretation targets only. **D5.3 decided (2026-11-30):** (a) N = smallest number of eligible worlds with P(R1 ∩ R2 ∩ R3) ≥ 0.80 at the smallest effects, under the conservative plasmode scenario, Monte Carlo uncertainty included; stepwise rejection and reach probabilities reported; over budget → more resources or an explicit lower target before the freeze. **D5.4 decided (2026-11-30):** M = ⌈2N / p_L⌉ with p_L the one-sided 95% Wilson lower bound of the joint (both-fold) eligibility rate on development worlds; P(Binomial(M, p_L) ≥ N) reported; fewer than N eligible worlds → no verdict; formula, sample, p_L and M frozen before confirmatory generation. **D5 complete** |
| D6 | which arm results count as support for the hypothesis | **decided (2026-11-30):** (c) fixed-sequence test H1 (AUC_learned > 0.50) → H2 (AUC_learned > AUC_equal, paired) → H3 (AUC_learned > AUC_shuffled, paired, shuffling randomness accounted for), each at α, family-wise error controlled; separate results; true arm a reference outside the sequence |

The designer also fixes the following with a stated rationale, never from observed predictive performance. Each comes to
the author before the freeze.
- the rule for the common degree of the equal arm;
- the report density of the training folds, by a truth-free rule in the manner of v0.5's density study;
- the structural source-coverage constraint for the fold split, if one is needed (D3);
- the number K of permutations, with the Monte Carlo check of D2.5;
- the specification of the plasmode and null simulations, the conservative scenario and the sensitivity ranges (D5);
- the reporting layer of the development tools that enforces the redaction boundary (§7).

The scored set is settled by D2.3.

## 7. Known information and the no-pilot rule

- **Known to the designer and the author:**
  - every v0.5 result;
  - the post-run audit's numbers on development worlds.
- **Not computed by anyone in this project:** an AUC on any v0.5 world. `run/v05/PER_WORLD.json` holds every
  statement's degree and correctness, so this AUC can be computed from public data.
- **v0.5's worlds (designer's reading of the boundary below):**
  - No v0.6 performance metric is computed on v0.5's test or development worlds before the v0.6 freeze either.
  - If the author ever wants a descriptive look before then, it is recorded as known information. Design choices may
    then change only by the author, with that disclosure, as with v0.2's Q-ε_d.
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
    - permutation-to-permutation variability and its decrease as K grows.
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
