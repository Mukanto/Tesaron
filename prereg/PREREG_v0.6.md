# Pre-registration: Tesaron v0.6

**Status: FROZEN.** The manifest is `prereg/v06/FREEZE_v0.6.json`; the freeze commit, its date and the core hash are in `prereg/v06/FREEZE_RECORD.md`. The drafts and their changes are listed in §10.

- **Author:** Hazar Şimşek (theory and decisions). Design and draft: Claude (main session). Code: `kodlayici`
  (Sonnet 5.5; from the last corrections of part 3c-2, B on, 2026-12-22, Sonnet 5.6). Blind review: fresh agents in a separate session ("Independent"). Adversarial reading since 2026-12-22: GPT-6.3
  Astra (OpenAI), the "external model" of §10.
- **Structure:** follows the Truth_Gate `PREREG_TEMPLATE.md` (protocol v0.5.1), as v0.3 and v0.5 did.
- **Relation to earlier versions:** v0.2–v0.5 are closed, and their verdicts and readings stand. v0.6 is a new
  pre-registration with a new evaluation protocol, new worlds, a new freeze and a new salt. No earlier frozen
  file or verdict is changed; the published reports of v0.4 and v0.5 got dated corrections of wording.
- **Plan and system:** `prereg/v06/PLAN_v0.6_A7b.md` (the author's decisions D1–D6, blind review 1's repairs, the
  development studies, the sealed plasmode and every decision after plasmode run 3, up to `3841efc` and the sequencing
  record of PLAN §8). `SPEC.md`, `SPEC_v0.3.md` and `SPEC_v0.5.md` are unchanged, and so is the system package
  `tesaron/`. v0.6 changes how the system is evaluated, not the system: its evaluation definitions are stated in §3 of
  this file. (Designer's choice, for the author: no `SPEC_v0.6.md`; S-12 to S-15 of `SPEC_v0.5.md` stay the system's
  definition, and the unthresholded score of D2.3 is an evaluation quantity of the unchanged decoder.)
- **Where this file and the plan differ,** this file governs; every difference is listed in §10.

## 1. Question

**Primary test, the only test with a verdict:**
- **H1, ordinal validity (B1 of the plan, superiority form; decision D1 as bounded by R1-6 and by the scope decision
  after plasmode run 3):**
  - H0: E[AUC_L,w^macro] ≤ 0.50. H1: E[AUC_L,w^macro] > 0.50.
  - AUC_L,w^macro is world w's equal-weight macro-AUC of the learned arm's final scores over the components OC, OR and D
    (§3.1), averaged over the world's four evaluation folds.
  - One-sided one-sample t-test on the world-level values against 0.50, α = 0.05, N = 30 eligible worlds (§3.2, §7).
- **The question in words (author, D1 reworded 2026-12-01):** "Do the learned system's final scores distinguish
  ordinally, within the OC/OR/D components, reference-correct from reference-incorrect claims?" The wording "Do the
  learned degrees carry accuracy information?" is not used for H1.
- **Scope and interpretation limit of H1 (author, fixed text; the paragraph on the highest scores added 2026-12-22, V1):**
  > Under the prespecified synthetic world-generating distribution and evaluation protocol, v0.6 tests confirmatorily
  > the ordinal discrimination of the L arm's final system scores within the OC/OR/D components, through whether the
  > equal-weight macro-AUC exceeds the chance reference of 0.50.
  >
  > This result does not by itself show that the ordinal discrimination comes from the learned source degrees, that the
  > source degrees add a contribution over the architecture, or that the correct source assignment is superior to a
  > random assignment.
  >
  > H1 is not independent confirmatory evidence that the learned source degrees carry source-specific accuracy
  > information. Nor does it test the cross-layer OC–OR–D ordering or global ordinal monotonicity over all claims.
  >
  > A macro-AUC above 0.50 is compatible with accuracy deteriorating at the highest scores, including within a component.
  > H1 gives no guarantee about the error rate of the highest-scored claims.
  >
  > Because of H3's descriptive status in v0.6, the H1 result will not be interpreted as a source-specific learning
  > contribution.
  - H1 tests the chance reference AUC = 0.50, not a separate control arm.
  - H1 does not require each of OC, OR and D to exceed 0.50; it requires their equal-weight mean to exceed 0.50.
  - Results wording: if H1 is supported, "on average over the components, the system scores showed ordinal discrimination"
    may be said (blind review, 2026-12-23: not of each component); "source-reliability learning succeeded" may not.
- **H1 within the thesis (author's definition of 2026-11-30, R1-6; entered here 2026-12-22, V2):** "A-7(b) investigates,
  under the prespecified synthetic world distribution and evaluation protocol, the within-component ordinal discrimination
  of the learned system's scores, and the additional contribution of the correct assignment of source degrees over random
  assignment." H1 tests the first part. It does not answer the second part, which v0.6 reports descriptively only (H3).

**What v0.6 does not test:**
- **Source-specific learning (B3; the plan's goal, §3: "beyond the ordering that the architecture itself produces").**
  The matched within-pair comparison of the learned and shuffled arms (H3) is reported descriptively only, with no
  p-value, rejection decision or pass/fail category (§3.3). Reason: in plasmode run 3 the opportunity-conditional κ = 0
  diagnostic (K0) met the historical sequential rule R1 ∩ R3 in 763 of 2,000 simulated experiments at N = 30 (one-sided
  95% Wilson upper bound 0.3995, above the prespecified 0.10). K0 thus showed that the historical sequential criterion
  can be met under the κ = 0 diagnostic condition, so H3 is kept descriptive in v0.6 (§2); K0 does not separate which
  part of the real H3 contrast comes from the opportunity and coverage structure. v0.6 therefore cannot answer the
  plan's goal confirmatorily; the source-specific learning claim is left to a later version with a stronger data
  structure.
- **Calibration (B2).** Whether a claim of degree d is correct with rate d needs a probabilistic meaning of the degrees,
  which `SPEC.md` does not give.
- **The cross-component ordering and global monotonicity.** The macro-AUC never compares claims of different
  components. The pooled cross-component AUC and the T-2 band analyses are descriptive (§3.3).
- **Natural-language input, real knowledge graphs and open-world generalization** (§4, limitations block).
- **Reading (a) of A-7 (T-1).** T-1 failed in v0.2 and was not demonstrated in v0.3; v0.4 was a diagnosis without a
  verdict. It is not computed.

The run is labelled a **model test of a confirmatory hypothesis on new synthetic worlds**.

**The author's decisions** (wiki `kararlar.md`, callouts "Tesaron v0.6: …"; PLAN §5 and §6 hold the full texts):

| # | Question | Decision |
|---|---|---|
| D1 | the primary claim | superiority (H0: AUC ≤ 0.50, ties 0.5) on held-out data; T-2 secondary (2026-11-30); bounded by R1-6 to within-component discrimination by the equal-weight macro-AUC; scope after plasmode run 3: the L arm's final scores against the chance reference, no attribution to the learned degrees (2026-12-01) |
| D2 | measure and verdict rule | the world as unit, one value per arm per world (D2.1); components OC, OR, D by direct evidence, equal-weight macro-AUC, weights never renormalized (D2.2); a common unthresholded claim universe per world and evaluation fold (D2.3); eligibility: at least one correct and one wrong claim in each component of every evaluation fold, the first N eligible worlds, a maximum number of attempts (D2.4, R1-17); one-sided one-sample t-tests at α = 0.05 on world-level values, world-level bootstrap as a second method (D2.5) |
| D3 | cross-fitting | atom-cluster folds; each fold evaluated once with degrees learned on the other folds; sources shared; one shared PCM fit; unseen sources not tested (2026-11-30); F = 4 by the F study's rule (2026-12-01) |
| D4 | the world generator | the present generator with new, prespecified, non-overlapping, previously unused seeds; an independent generator deferred to v0.7; m = 4 (v0.5's frozen, valid value) with the observation share ω = 1.00 |
| D5 | N and power | structural plasmode with synthetic scores and real structure and labels, sealed (D5.1, R1-4); δ1 = 0.056 (AUC 0.556) (D5.2); after plasmode run 3 the H1-only requirement, N₀ = N_H1 = 30 (D5.3 as revised); M₀ = ⌈2N₀ / p_L⌉ = 64 with the binomial diagnostics of R1-14 (D5.4) |
| D6 | what counts as support | revised after blind review 1 to H1 → H3 with H2 descriptive (2026-11-30); revised after plasmode run 3: H1 is the only confirmatory hypothesis, H3 descriptive with the K0 diagnostic beside it, no K0-corrected effect (2026-12-01) |
| — | after plasmode run 3 (2026-12-01 and 2026-12-06) | H1's scope wording; R1-7's fixed sentence replaced; the assignment-sensitive mask at ε = 0 over the 16 within-pair permutations; R1-9 (H3 control removed, H1 mirror identity, fidelity checks of the H3 estimator); the verdict mapping (§4); R1-10; the post-freeze salt procedure; R1-16 (limitations block); R1-15 (an L-only contested-atom diagnostic); text first, then code |

## 2. Known and prospective

| Part | Known or prospective | Why |
|---|---|---|
| v0.1–v0.5 code and results | known; public | v0.5 (`REPORT_v0.5.md`): T-2 with learned degrees held on 40 of 50 worlds, not demonstrated; arm S (learned degrees shuffled among the sources) expected 32.30 holding worlds, 40 observed, one-sided p = 0.0158; reference arm R (true reliabilities) 49 of 50; the pooled band errors of the learned system 0.507, 0.367 and 0.179 from the lowest to the highest band; in each failing world one tie group carried 40–90% of the broken band's wrong statements (the post-run audit wrote 40–78%); 71% of the wrong statements were derived in v0.5's sense (S-14), which is not v0.6's D component. |
| v0.5's post-run audit on development worlds | known | the T-2 rule was met at m = 5 (47 of 50) and with two bands (49 of 50). These are post hoc analyses; v0.6 does not adopt them as parameters. |
| AUCs on v0.5 worlds | not computed by anyone | `run/v05/PER_WORLD.json` holds every statement's degree and correctness, so such an AUC could be computed from public data. No v0.6 performance metric is computed on v0.5's test or development worlds before the v0.6 freeze; a new inspection would be a documented protocol change with independent review (author, R1-7). |
| The plan (`prereg/v06/PLAN_v0.6_A7b.md`) and its blind review 1 | known; public | the decisions of §1; blind review 1 (`tesaron_v06_plan_review1`): 1 blocking, 9 major, 7 minor findings, all addressed in the plan. |
| **Truth-free development studies** (100 development worlds, world seeds 700000 + i, encoder seeds 710000 + i, split seeds 720000 + i; no AUC, no truth label) | known to the designer and the author; public | the density review (PLAN §5, D4): m = 12 selected numerically in the invalid region of the generator and voided, m ≤ 16/3 valid, the standard of five kept; the ω study (`DENSITY_STUDY_omega.json`): no ω of the grid met the two-fold training condition (median C 3.0 / 3.0 at ω = 1) — a design input from the development phase to the decision ω = 1, never a confirmatory result (author, 2026-12-21); the file is pinned by its SHA-256 and `DENSITY_STUDY_omega_r2.json` is its reproduction with recorded provenance (§9, §10); the blame diagnosis (`DIAGNOSIS_blame.json`): the volume effect dominates, the atom-cluster cut is secondary but real; the F study's training part (`FOLD_STUDY_train.json`): the minimum over folds of median_w C_{w,f} is 2.5, 4.25, 5.0, 5.75, 6.0, 6.5, 6.5 for F = 2…8, so F* = 4 with no margin (two folds exactly at 5.0); the matched-pair support audit (`PAIRS_SUPPORT_AUDIT.json`): 16 within-pair permutations in all 400 world-folds, a moderate, not tight, matching. |
| **Sealed studies with real labels** (sealed runners; open outputs only) | known: only their open outputs | the F study's evaluation part (`FOLD_STUDY_eval_sealed.json`): 100 of 100 development worlds eligible at F = 4 (also the first 100 raw draws: no generation failure, no validity rejection), so p_L = 0.94337; plasmode runs 1–3 (`PLASMODE_sealed.json`, `PLASMODE_sealed_run2.json`, `PLASMODE_sealed_run3.json`): synthetic scores on the real structure and labels; the open outputs are the flags, N values, rejection curves and the K0 screen (below). The synthetic intermediates (synthetic AUCs, κ, λ_T, π, the calibration history, the bank sizes) stay sealed. |
| Plasmode run 3 (the design's last run) | known: open outputs | N_H1 = 30 (H1-only scenario at the smallest effect 0.556: P(R1) = 1.000 at N = 30, Wilson lower bound 0.9986); the H1 boundary HB: 111 of 2,000 rejections at N = 30 (0.0555), 6,005 of 110,000 over the grid (0.0546), grid points not independent; K0: the historical sequential rule R1 ∩ R3 met in 763 of 2,000 simulated experiments at N = 30 (0.3815, Wilson upper bound 0.3995 > 0.10); its one-sided Wilson lower bound stays at or above 0.80 from N = 95. The K0 screen failed, which led to H3's descriptive status (§1). |
| **No real performance before the freeze** | a design decision, enforced in code | Before the freeze nobody computes, reads, prints, stores or reports a real AUC of any arm or component, an arm difference or an individual permutation AUC on any v0.6 world (the redaction boundary, PLAN §7, as revised after R1-4). The development runner has no access to the AUC functions; the sealed runners release only their prespecified open outputs. The equal-reliability null family, the only planned exception, was retired with H3's confirmatory status and was never run. |
| Everything on test worlds | prospective | their seeds need a salt drawn only after the freeze commit is public (§8). |

**Factors that bear on H1, known before the run** (expectations, in both directions; no real pilot rate exists):
- **Toward support of H1, without any learning:** the max over agreeing reporters, the min over premises and the ordered
  class typicalities can produce ordinal discrimination even without informative source-degree assignment (v0.5 blind
  review 1, R1-1); v0.5's pooled band errors fell from 0.507 to 0.179; the unthresholded universe brings many
  low-typicality claims into OC and D whose scores are the same in every arm.
- **Toward support of H1, through learning:** a wrong report is more likely than a correct one to meet an opposing report or
  a derived contradiction and to lower its source's degree; cross-fitting keeps that signal only to the extent that it
  transfers across folds.
- **Against, or limiting:** conflicts expose only part of the wrong evidence (v0.4, P-R1: about a fifth); training
  evidence per source is at the threshold (F = 4 with no margin); contested atoms whose two claims fall into different
  components are never compared by the macro-AUC (R1-15); a component can be below 0.50 while the macro-AUC is above it.

**What the plan and the earlier studies already say about H1 (entered 2026-12-23, after the final blind review).** All of it
was known and public before; this file did not repeat it:
- The plan's note on D1: "So H1 is likely to hold also for an arm without learning." Its note on D2.3: OC becomes mostly the
  typicality ordering of all classes, "which raises the level of H1". Its expected property in D2.2: the equal-degree arm
  should give AUC_OR = 0.50 by construction. So the OR part of ΔH2 is in effect AUC_OR(L) − 0.50.
- In plasmode run 3's K0 scenario (κ = 0) the H1 step alone was met in 0.8185 of the experiments at N = 30 and in 1.000 from
  N = 120. Block 6 quotes only the joint rate of 763 of 2,000.
- Plasmode run 1 missed its precision rule. The author then set the tolerance of the H1 calibration to the same relative
  precision as H3's: 0.0014 in place of 0.0005. In run 2 the K0 rate was 0.8245 at N = 30; after it the S arm was redefined
  as the within-pair arm.
- 12 of the 55 grid points of HB have a one-sided 95% Wilson lower bound above 0.05 (about 3 would be expected at exactly 0.05
  with independent points, which they are not). The plan reads this as near nominal, possibly slightly liberal.
- v0.5's post-run audit found a median Spearman correlation of 0.512 between learned and true reliabilities on v0.5's 100
  development worlds.

**What the estimator's blame rests on, known before the run (2026-12-22, V3).** A truth-free development diagnostic: no
correctness label and no reliability was read. On the development draws 0–29, with four training sets each (120 in all),
S-12 was run with the rules and with every rule removed. The counts are sums over the 120 training sets, so one report can
count in up to three of them. Of 5,674 implications with the rules, 2,753 also occur without any rule (two directly opposing
reports) and 2,921 only with the rules; 187 occur only without the rules. The Spearman correlation of the eight source degrees
between the two runs had median 0.76 and quartiles 0.57 and 0.88. This describes how the estimator works. It does not show
how much of its information about accuracy comes from either kind of conflict.

**Expected result.** The report prints the author's fixed text (reworded 2026-12-22, V2 and V4, and 2026-12-23, K3) with a
valid H1 verdict (§4):

> On the basis of the previously known v0.5 results and the present architectural considerations, support for H1
> (rejection of H0) may be expected. Such an outcome would support the first part of A-7(b), the within-component ordinal
> discrimination of the learned system's final scores. It would not answer the second part, the main forward-looking
> scientific claim: whether learned source-specific reliability degrees carry accuracy information beyond the
> architecture and structural reporting opportunities. v0.6 cannot test that claim confirmatorily; H3 is descriptive
> following the K0 diagnosis in plasmode run 3, regardless of H1's result.
>
> H1 nevertheless remains the prespecified and only confirmatory test. If H1 is not supported (H0 is not rejected), this
> would be a finding against the expected ordinal discrimination at the size the design was planned for (a macro-AUC of
> 0.556) and would warrant reassessment of the current ordinal-validity expectation. It would not exclude a smaller
> discrimination, and non-rejection alone does not establish that ordinal validity is absent.
>
> The expectation concerning H1 reflects information already known from v0.5 and the present architecture. It does not
> constitute knowledge of the v0.6 result or justify subsequent design adaptation.

**Known-information table** (author's first version, R1-7; completed for the design as frozen; designer's update for the
author):

| Design decision | Known beforehand | Expected direction of the effect |
|---|---|---|
| m = 4 and ω = 1.00 (all generated report and feature rows in `D_derive`) | T-2 failed at m = 4 in v0.5; a wider `D_derive` gives more training evidence and changes the PCM fit | probably favourable to the learned estimates; direction on H1 not fixed |
| four-fold cross-fitting (F = 4, smallest F meeting the training rule) | three quarters of the reports train each fold; the training rule is met with no margin | weaker learning than in-sample; possibly negative for any learning contribution |
| the within-component macro-AUC | v0.5's problems sat in derived tie groups | can hide cross-component errors; can make H1 look more favourable than the pooled AUC |
| T-2 kept in-sample (secondary) | v0.5's T-2 showed the band behaviour | in favour of the in-sample result |
| H3's matched within-pair comparison (descriptive) | the K0 diagnostic of plasmode run 3 | an apparent L–S difference can arise from opportunity and coverage information even at κ = 0; no direction is attributed to learning |

## 3. Criteria

### 3.1 Shared definitions

- **Worlds:** the v0.3 generator with S-13 at m = 4 (q_true 0.75, q_false 0.03), with the observation share ω = 1.00
  (sampling_ratio 1, derive_fraction 1, so every generated report and feature row is in `D_derive`); validity as in v0.3
  (`audit.v05.worlds.check_valid_v05`, that is v0.3's `check_valid_v03_run` with calibration off: PCM usable and
  |H| ≥ 10).
- **Data rows (R1-10, author's text):** "Only D_derive is used; D_validate is excluded from the A-7(b) confirmatory
  pipeline. Relation-report rows are partitioned by ground-atom clusters. The common PCM fit uses the D_derive feature
  rows once and is shared across folds."
- **Folds (R1-10, author's text):** "Atom-cluster split into F = 4 folds, balanced in the number of relation atoms
  (fold atom counts differ by at most one); all reports, both polarities, and all sources belonging to the same ground
  atom remain together. The split is never redrawn; an ineligible split counts against M."
  - The atoms are the sorted relation atoms of the vocabulary (class atoms excluded), permuted by PCG64 from the world's
    split seed (§7); the atom at position j of the permuted order gets fold j mod 4. The assignment does not depend on
    the reports, so the numbers of atoms that carry reports can differ between folds by more than one.
  - **Evaluation passes:** each fold f is evaluated once; its source degrees are learned on the other three folds (the
    training folds −f). A world has four evaluation passes.
  - The split isolates direct reports, not derived facts: the training closure can derive facts on atoms that fold f
    scores, and a unique claim can be scored in more than one pass (R1-2). The four fold values are not independent
    replicates; they are averaged into one world value.
  - An R4 inference (two relation premises) from two directly reported premises is possible in an evaluation pass only
    when both premise atoms lie in that fold. (Designer's update of D3 for F = 4: for two independently assigned premise
    atoms this probability is 1/16 for a given fold and 1/4 for some fold; the balanced assignment changes it slightly.)
    A premise can also be a fact derived in the same pass, and its atom may lie in another fold: the rules apply to
    every fact of the closure, without a condition on folds.
- **Arms** (the same claim universe in every arm; §3.1, universe):
  - **learned (L):** the S-12 estimator (`SPEC_v0.5.md`) run on the training folds −f, with the shared class facts of
    μ⁺ ≥ α_e = 0.7; d_s = (n_s − c_s + 1)/(n_s + 2); applied as the source support of the evaluation fold's relation
    units (a unit channel's μ is the largest d_s over its reporting sources). S-12 measures a report's individual
    contribution to conflicts in the deductive closure. Directly opposing reports can create such conflicts without rule
    application, and multiple reports supplying the same fact can prevent individual implication. The estimator is
    therefore sensitive to both direct inter-source disagreement and rule-mediated conflict (V3; the counts are in §2).
  - **shuffled (S):** the 16 within-pair permutations of L's degrees in each world-fold (§3.3, H3).
  - **equal (E):** every source at one common degree c, the median of the sources' S-12 estimates on the pass's training
    folds (author, R1-1). The smallest and the largest of the same eight estimates give two complementary descriptive
    sensitivity arms, E_min and E_max (§3.3, A.8 T5); they are separate from E and from H1.
  - **in-sample learned:** the S-12 estimator run on the evaluation fold itself (descriptive). It is not v0.5's setting, which
    learned on all reports of a world: this arm learns on one fold and L on three, so the two differ in the amount of training
    evidence as well as in the reuse of the evaluated reports.
  - **true-reliability reference:** the sources' true reliabilities as support (descriptive; read only in the
    confirmatory run, after the chain checks of §8).
  - Every source degree in every arm is strictly positive (d_s > 0 because c_s ≤ n_s; c > 0; true reliabilities
    ≥ 0.55).
- **Initial facts (R1-5 A):** channel-specific unit supports with μ > 0; POS and NEG independent; a channel with μ = 0
  or a unit with status NOT_COMPUTED creates no initial fact; the standard Belnap threshold interface is never called
  with a zero threshold.
- **Score (R1-5 B):** for a cut level λ ∈ (0, 1], take the initial facts with degree ≥ λ and the least fixed point of the
  frozen two-channel Datalog rules (abduction off, k = 0; the first deductive stage only). s(f) = max { λ ∈ (0, 1] : f is
  in the closure at λ }; 0 if f is in no closure at a positive λ. Two independent computations must agree on every
  claim: a threshold sweep over all distinct positive initial degrees, and max–min fixed-point propagation. λ is not
  α_e. (This extends v0.5's survival degree below its 0.50 floor.)
- **Common claim universe (R1-5 C):** per world and evaluation fold, built from that fold's own relation reports, the
  shared PCM class units and the first-stage closure of the frozen rules, with positive support and no emission
  threshold. A claim is a unique (ground atom, polarity) pair; both polarities of a contested atom are kept. A rule
  instance whose head atom is not in the vocabulary derives nothing. Every arm has the same claim set; a universe claim
  that scores 0 in any arm is an invariant violation and invalidates the run (§4).
- **Groups (R1-5 D):** exactly one per claim, set by direct evidence, independent of degrees and arms:
  - **OC, shared-PCM observed class:** positive class claims whose shared-PCM class unit has status OBSERVED and μ⁺ > 0;
  - **OR, observed relation:** relation claims with at least one direct report of the same atom and polarity in the
    evaluation fold;
  - **D, Derived / Other:** every other universe claim (negative class claims, positive class claims without an
    observed PCM unit, relation claims without a same-polarity report in the fold).
- **Correctness:** "The correctness label of every claim is determined by the ground-truth value of the reference
  world, independently of the arm, of the degree and of the final verdict the system emits." A positive claim is
  correct iff its atom is true, a negative claim iff its atom is false.
- **Tie-aware AUC:** AUC = P(s_correct > s_wrong) + ½ P(s_correct = s_wrong) over all (correct, wrong) pairs of one
  component in one evaluation fold, computed exactly from integer counts.
- **Fold value:** AUC_macro,w,f = (AUC_OC + AUC_OR + AUC_D)/3; weights never renormalized; no undefined component is set
  to 0.50.
- **World value:** M_w = (1/4) Σ_f AUC_macro,w,f, per arm. Each world is one statistical unit; the number of claims gives
  a world no extra weight.
- **Eligibility (D2.4, R1-17):** a world is eligible iff in every one of its four evaluation folds each of OC, OR and D
  holds at least one reference-correct and one reference-wrong claim. Eligibility depends only on the universe and the
  truth labels, so it is evaluated after the truth-free steps and their fidelity checks (§8, step 11). The threshold of
  one is never raised from development results.

### 3.2 H1 in the worlds, and the verdict statistic

- **Statistic:** with M_1, …, M_N the learned arm's world values of the N = 30 eligible worlds, mean M̄ and sample SD
  s_M: t = (M̄ − 0.50) / (s_M / √N), df = N − 1, one-sided p = P(T_df ≥ t) = 1 − F_t,df(t) (A.8, T2): computed from the
  unrounded t (never from the printed two-decimal t) with `audit.v06.ttest.t_cdf`, or with an upper-tail function
  mathematically equal to 1 − F; a test checks it against independent known values. Printed with four decimals, and as
  "< 0.0001" below 0.0001. The decision never uses p.
- **Zero variance (author's requirement; designer's rule):** the world values are exact rationals, so M̄ and whether
  s_M = 0 are decided in exact arithmetic, by the test function itself and never by a library default. If s_M = 0 (all
  world values equal): M̄ > 0.50 gives t = +∞, p = 0, rejection; M̄ < 0.50 gives t = −∞, p = 1, no rejection; M̄ = 0.50
  gives t = 0, p = 0.5, no rejection (the p-values of the three cases follow from T2's rule at t = +∞, −∞ and 0). The last case is not a result of the t formula (it is 0/0): it is a prespecified
  convention for the degenerate case, chosen as the limit with the mean fixed at the reference, so that no library
  behaviour stands in for the protocol. s_M = 0 is detected exactly, never by an approximate comparison or a tolerance.
  The same function applies the rule to H1, to every recomputation of its statistic (§3.3, ≥ 5/≥ 5) and to the gate
  (§6.3); the report states whether the degenerate case occurred (U8). Printing (author, U5): "t(29) = +∞ (all 30 world
  values equal)" for s_M = 0 and M̄ > 0.50; "t(29) = −∞ (all 30 world values equal)" for M̄ < 0.50; "t(29) = 0.00
  (zero-variance convention)" for M̄ = 0.50; with the p-values 0, 1 and 0.5 printed by the rule below.
- **Decision:** H0 is rejected, and H1 is supported, iff t ≥ t₀.₉₅,N−1, the exact 95% quantile of Student's t with N − 1
  degrees of freedom
  (`audit.v06.ttest.t_crit_95`; 1.69913 at N = 30; the rounded 1.6991 is display only); a t exactly equal to the
  critical value rejects (A.8, T3). The t-test alone decides (D2.5).
- **Wording (author, 2026-12-22, V4):** H1 is the claim itself, so the printed report says "H1 is supported" or "not
  supported". Elsewhere in this file, in the code and in the records, "H1 rejected" is shorthand for "the H1 test rejects
  H0", that is, H1 is supported, and "H1 not rejected" for its opposite.
- **The pinned threshold (author, 2026-12-06, Q3):** the critical value is the binary64 number t_crit =
  `0x1.b2f9fd22b609ap+0` (float.hex; as_integer_ratio 3826093921775693 / 2251799813685248; decimal 1.6991270265334948),
  the output of `audit.v06.ttest.t_crit_95(29)` recorded here. The runner uses this pinned constant and never generates a
  new threshold from a library at run time; a test checks that it equals `t_crit_95(29)` and the tabulated 1.699127 to
  1e-6. The decision t ≥ t_crit is evaluated exactly: M̄ > 0.50 and N (M̄ − 0.50)² ≥ t_crit² s_M², with t_crit taken as
  the exact rational value of this binary64 number. That rational is the exact value of the pinned number, not the
  infinitely precise Student-t quantile; "the exact critical value" in this file means this pinned number.
- **Second method, secondary:** the world-level percentile bootstrap's one-sided 95% lower bound of M̄ (§3.4). It never
  changes the verdict; a discordance with the t-test, in either direction, is printed (§4).
- **Mirror identity (R1-9, as revised by the verdict mapping):** with every score s replaced by 1 − s within each
  component, AUC^rev = 1 − AUC per component, per fold and per world, and t^rev = −t (the zero-variance cases included:
  +∞ ↔ −∞, 0 ↔ 0). A deterministic
  implementation-correctness check with no rejection criterion; a broken identity invalidates the run (§4).
- **The functions that carry the verdict:** `audit.v06.estimate.learn_support`, `audit.v06.universe.evaluate_pass`,
  `audit.v06.groups.assign_groups`, `audit.v06.auc.tie_aware_auc`, `audit.v06.confirm.eligibility.world_eligible`,
  `audit.v06.confirm.attempts.run_attempts`, `audit.v06.confirm.values.world_value`, `audit.v06.confirm.h1.h1_test` and
  `audit.v06.confirm.verdict.outcome`. Appendix A has the full table.

### 3.3 Descriptive analyses, without a verdict

Every analysis below is descriptive: no p-value, no rejection decision, no pass/fail category, and nothing in it can
change H1's verdict or its reading. The one exception is T-2: it has v0.5's own decision rule and two tail probabilities, is
secondary and never merged with H1. All are computed on the same eligible worlds as H1 unless said otherwise.

**An error in a descriptive analysis (author, 2026-12-23, K1 (a)).** The results of these analyses cannot change the verdict,
but an error in their code can end the run. Two cases are kept apart:
- **Withheld, the verdict stands:** an exception, after H1 was decided, while the section "Further descriptive analyses
  (§3.3)" or the section "Interpretation" is computed or formatted. Both sections are then replaced by one fixed notice (§4),
  and `RUN_STATUS.json` records the exception's type. An interruption by the operator is not an exception in this sense.
- **The run ends (§8 step 12):** any other exception after the start. This includes H2, H3, F6 and the contested atoms, which
  are part of `RESULTS.json`, and T-2's computation per attempt, which runs before the verdict. The salt is then spent.

**H3, the matched within-pair L–S comparison (decided after plasmode runs 2 and 3).**
- **Estimand:** Δ_H3,w = M_w(L) − M_w(S), with M_w(S) the world value of the conditional S arm below.
- **The pairing, per world-fold (frozen before coding; label-free):**
  - Key of source s: the opportunity block on the training folds −f, M_s (the reports of s whose fact is supplied by
    that report alone, class facts counted, as in the frozen estimator's supply count) and n_s (all training reports of
    s); the evaluation-side access and coverage block, r_s^OC, k_s^OR and k_s^D.
  - k_s^g = #{f ∈ g : s_all1(f) > s_s↓0.5(f)} for g ∈ {OR, D}: the claims whose score drops when s's degree is lowered to
    0.5 while every other initial fact, class facts included, stays at 1 (exact comparison; every score is 1 or 0.5).
  - r_s^OC = #{f ∈ OC : f has at least one R1 path specific to s}; an R1 path is specific to s if the set of direct
    report sources of its relation premise in that evaluation fold is exactly {s} (only the frozen R1 instances; a
    derived, unreported premise is specific to no source; an OC claim counts once per source; no typicality, label,
    score, AUC or learned degree). "R1 structural accessibility": a structural proxy for source access that proves
    neither a real score effect nor accuracy information.
  - z_sj = (rank_avg(x_sj) − 1)/7 within the eight sources (average ranks; a variable constant across sources gives 0.5
    to all, and its weight is never redistributed).
  - d(s, t) = ¼|z_M,s − z_M,t| + ¼|z_n,s − z_n,t| + ⅙|z_OC,s − z_OC,t| + ⅙|z_OR,s − z_OR,t| + ⅙|z_D,s − z_D,t|,
    computed in exact fractions.
  - The pairing is the perfect matching of the eight sources with the smallest total distance among the 105, found by
    a full scan in the canonical order (the lowest unpaired source is paired with each higher unpaired source in
    increasing order, and the rest in the same way, depth first), the first minimal matching winning ties. An open,
    auditable design choice, not the only possible one.
- **The S arm:** Ω_w,f = the 2⁴ = 16 assignments that keep or swap each pair's two degrees, the identity included,
  counted over source identities and never de-duplicated. For each permutation the degrees are assigned to the whole
  fold (OC, OR and D together), the scores recomputed and the macro-AUC computed; AUC_macro,w,f(S) is the mean of the
  16 values (never one AUC of averaged degrees). No RNG is involved; "no permutation Monte Carlo error" refers only to
  this enumeration.
- **Reported:** the mean, SD, median and Q1–Q3 of the world-level Δ_H3,w; the component-level differences in the same
  form. "No bootstrap confidence interval or inferential uncertainty statement is produced for H3." The mandatory
  sentence and the K0 diagnostic beside it (§4, block 6).
- **Never computed:** a K0-corrected effect (Δ_observed − Δ_K0 or any calibration against K0), or a reverse-assignment
  contrast on the real data (the all-pairs-reversed assignment is one element of Ω).

**H2, the equal-degree comparison.** Per world and component: ΔH2 = AUC_L − AUC_E, ΔH3 = AUC_L − AUC_S, ΔHeterogeneity =
AUC_S − AUC_E, with the exact identity ΔH2 = ΔH3 + ΔHeterogeneity (for the means over worlds; SDs and quartiles are not
expected to add). Two-sided 95% percentile bootstrap intervals for the world-level ΔH2 and ΔHeterogeneity only (two
intervals; the OC, OR and D components get the summary statistics, no intervals; author, 2026-12-06, Q2 (a)), labelled descriptive (§3.4,
A.8 T4); none for ΔH3. ΔHeterogeneity is the contribution of
degree heterogeneity under random within-pair assignment and max aggregation; the S–E difference is never called a pure
architectural effect.

**T5, complementary descriptive sensitivity analyses using extreme training estimates (author, 2026-12-06):** "For each
world and each prespecified training/evaluation transition, let D_{w,r} be the eight source-specific training estimates
from arm L that enter the construction of arm E's common median value. Define the corresponding minimum and maximum as
c^min_{w,r} = min(D_{w,r}) and c^max_{w,r} = max(D_{w,r}). The baseline E arm remains unchanged and continues to assign
the median of these eight estimates to every source. In the E_min sensitivity arm, assign c^min_{w,r} as the common
value to all eight sources for that transition. In the E_max sensitivity arm, assign c^max_{w,r} as the common value to
all eight sources. Minimum and maximum values are calculated separately within each world and transition; estimates
are not pooled across transitions or worlds. For E_min and E_max, recompute scores and component AUCs using the same
evaluation universe, claims, reference labels, scoring rules, and AUC definitions as the corresponding baseline
analysis. Calculate the resulting world-level M_w, ΔH2, and ΔHeterogeneity using the existing definitions and contrast
directions without modification. Report the world-level mean, SD, median, and Q1–Q3 separately for E_min and E_max,
together with the number of evaluable worlds. These analyses are descriptive only. They produce no p-value,
inferential interval, threshold, confirmatory decision, or change to the definition of c, the baseline E arm, or any
confirmatory result." (A transition r is an evaluation pass f, with its training folds −f; ΔH2 with E_min is M_w(L) −
M_w(E_min), ΔHeterogeneity with E_min is M_w(S) − M_w(E_min), and likewise for E_max. c^min ≤ c ≤ c^max holds, but no
ordering of M_w(E_min), M_w(E) and M_w(E_max), or of their AUCs, is assumed: the score and ranking functions are not
assumed to respond linearly or monotonically.)

**Other arms.** The in-sample learned arm and the true-reliability reference arm: world values and component AUCs, summarized
over worlds. The difference between L and the in-sample arm is not the effect of in-sample blame alone: the training sets differ
in size too (§3.1; in ten development draws the median number of implicated reports per source was 6 in L and 1 in the in-sample
arm).

**The cross-component (pooled) AUC (R1-6).** Per world and evaluation fold, AUC(OC ∪ OR ∪ D) with all claims of the fold
in one set; averaged over the four folds per world; summarized over worlds. A "global ranking" with natural weighting by
claim counts, never an equal-component-weight result; not the counterpart of B1's monotonicity claim. **Arm L only
(author, 2026-12-07, 2b-3 (a)).** Because it pools the components, it can also reflect the score order across components; it does
not replace the H1 statistic, does not widen H1's confirmatory scope, is no confirmatory evidence of cross-component
ordering or global ordinal monotonicity, and creates no pooled-AUC obligation for S, E, IN or TRUE.

**Source-path-sensitive subset (R1-6).** s_all1(f): the score with every source degree at 1; s_class(f): the score from
the shared PCM class evidence alone. A claim with s_all1(f) ≠ s_class(f) is source-path-sensitive (truth-free; the same
mask in every arm). The component AUCs of the five arms L, S, E, IN and TRUE (author, 2026-12-07, 2b-4 (b)) and the H3-type
difference are reported on the subset; an undefined
component is stated, never dropped silently, and weights are never renormalized.

**Assignment-sensitive subset (author, 2026-12-06).** The tolerance is ε = 0. In every world-fold the mask uses the same
16 within-pair permutations as the S arm: M_A(f) = 1 ⇔ max_{π∈Ω} s_π(f) > min_{π∈Ω} s_π(f) (compared as max > min). It
is built without truth labels, separately per world and fold, and used unchanged in every arm; exchanging two sources
with the same degree cannot set it to 1. It measures invariance over the allowed within-pair space, not over all 8!
assignments. Reported as the "descriptive AUC on assignment-sensitive claims", never as an undiluted H3 effect; OC, OR
and D separately, undefined components stated. It does not change H3's descriptive status, and no K0 correction is
made. It is kept separate from the source-path-sensitive mask.

**The masks in the five arms (author, 2026-12-07, 2b-4 (b) and A35 (a)):** "A34, A35, and A38 masks are evaluated in all
five arms (L, S, E, IN, TRUE). A34 and A38 are defined independently of arm-specific source degrees and therefore yield
the same mask across arms. A35 is constructed once per world-fold from the L-arm source degrees using the 16 permitted
within-pair permutations associated with the S arm. The resulting A35 mask is used unchanged in all five arms; it is
not recomputed from arm-specific degrees. Consequently, all five arms are evaluated on the same A35-selected claim
subset. All mask-based results are descriptive; no p-value or decision is produced."

**Contested atoms, L arm only (R1-15, author's text).** "For each world and separately for the D|OC and D|OR pair
types, calculate the proportion of contested atoms for which the correct-side claim receives the higher final score in
arm L, assigning 0.5 to a tie. Report the world-level mean, SD, median, and Q1–Q3 across worlds with at least one
contested atom of the relevant pair type. Report the number of eligible contested atoms for each world and pair type,
and the number of evaluable worlds in each summary. If a world has no contested atom of a given pair type, its value is
undefined and is not imputed. This is an L-only descriptive diagnostic: no p-value, inferential interval, threshold,
decision, or comparison with another arm is reported. It does not extend the scope of H1 or test cross-component
ordering."
- **Computation (author, 2026-12-06):** "For each world and pair type, the eligible contested atoms of the four
  evaluation folds are pooled; an atom contributes 1 if the correct-side claim receives the higher score, 0.5 for a tie
  and 0 if it receives the lower score. The sum of the contributions is divided by the total number of eligible atoms
  over the four folds, giving one proportion per world. Fold proportions are never computed separately and averaged."
  The summaries are over the worlds with a defined proportion for that pair type. A contested atom of a fold is an atom
  whose two claims are both in the fold's universe; it is of type D|OC or D|OR when its two claims fall into those
  components.
- It is also reported in the partial-sample case (§4, outcome 2); with zero evaluable worlds it is "not computable".
- The pooled number counts an atom once in each evaluation pass in which it is contested. The report calls it "atom-passes": a
  D|OC atom comes from a class claim and is contested in all four passes, so 80 atom-passes are 20 atoms.

**≥ 5/≥ 5 sensitivity (R1-17).** After the confirmatory analysis: the worlds in which every component of every
evaluation fold holds at least five correct and five wrong claims; the number of remaining worlds and the removals by
component and fold reported; the threshold is never lowered if too few worlds remain. On the subset (A.8, T6): with
N ≥ 2, the number of worlds N, M̄, the sample SD s_M and t = (M̄ − 0.50)/(s_M/√N), the zero-variance convention of §3.2
included; with N = 0 or 1, s_M and t are "not computable" (M̄ too with N = 0). No p-value, no comparison with a critical
value, no rejection decision and no H1 verdict: t is a descriptive standardized size, never read as a confirmatory
test. The descriptive analyses are recomputed on the subset in the same way (the world-level mean, SD, median, Q1–Q3
and the H2 decomposition), with no bootstrap interval of any kind (author, 2026-12-07, 2b-5 (a)), no new p-value and no new H1 verdict.

**Safety-wall sensitivity (R1-2).** Per evaluation pass: take the training folds' relation reports and the shared PCM
class facts with μ⁺ ≥ 0.7, compute the S-12 closure with the fixed rules, and remove both polarities of every target
atom in that closure from the evaluation universe; the same mask in every arm, reported for the five arms L, S, E, IN
and TRUE (author, 2026-12-07, 2b-4 (b)); component and macro AUCs recomputed,
undefined results and affected worlds reported. It removes the claims directly exposed to the training estimator's
closure; it does not establish independence. It also selects by the score: every OC claim with μ⁺ ≥ 0.7 is a class fact of that
closure and is removed, so the subset's AUC_OC is that of the low and middle scores.

**The secondary T-2 analyses (R1-8).** Never merged with H1:
1. **T-2-L, the v0.5 replication:** degrees learned in-sample on the whole `D_derive`; floor 0.50; three bands; at least
   20 statements per band; tolerance 1/20; one-sided 95% Wilson lower bound ≥ 0.80 over the defined worlds by v0.5's
   rule (fewer than 16 defined worlds: "insufficient worlds"), with the frozen v0.5 functions. At N = 30 the rule needs
   H_min(N_d) = ⌈0.80 N_d + 0.657942 √N_d⌉ HOLDS among the N_d defined worlds (28 if all 30 are defined). The
   conservative line L_Wilson(H_d, N) ≥ 0.80 over all N worlds (v0.5's arm U) is reported beside it, with the table of
   PLAN R1-8 (planned, defined and undefined worlds, H_d, both bounds, the main T-2 decision) and the structural reasons
   for undefinedness. T-2-L's in-sample input is a wider `D_derive` than v0.5's (ω = 1), so it is the same algorithm,
   not the same experiment at the same observation scope.
2. **T-2-S and T-2-Flat:** T-2-L's degrees shuffled among the sources, 20 uniform permutations per world (the seeds of
   the `perm` role, §7; 2b-1), with the
   one-sided Poisson-binomial probability at h̃_w = (H_w + 1)/21; v0.5's exact flat-profile benchmark. Not arms of H1
   or H3; T-2-Flat uses no common degree. Where the report prints the probability of T-2-S, the next line is (author,
   2026-12-22): "This probability is a descriptive summary, not a randomization test: it treats each world's corrected
   share as exact, and the correction counts the observed assignment as a success in every world."
3. **The cross-fitted T-2:** T-2 per evaluation fold with the cross-fitted degrees, descriptive, not compared directly
   with v0.5. **Computation (author, 2026-12-07, 2b-2 (a)):** for each evaluation fold f separately, each world's cross-fitted
   degrees of fold f and only the statements of the atoms in fold f; v0.5's T-2 rule (band outcome) per world; then,
   per fold, the numbers of HOLDS, FAILS, undefined and evaluable worlds and the Wilson lower bound of the HOLDS
   proportion over the defined world-fold results only (an undefined result is neither a FAILS nor in the
   denominator), with the Wilson level and formula of the frozen v0.5 T-2 implementation (not Truth_Gate's a = 0.005).
   Four rows, never pooled; no common T-2 decision, no success or failure verdict, no comparison with v0.5; each row
   carries the status "descriptive; not a T-2 decision; not compared with v0.5".
4. **Reading when H1 and T-2 differ** (author's fixed sentence and table): "T-2 cannot change any result of H1 or H3, or
   its reading."

   | H1 | T-2-L (in-sample) | Reading |
   |---|---|---|
   | supported | holds | Ordinal discrimination on average over the components and non-deterioration by the band criterion are both observed. |
   | supported | fails | Ordinal discrimination on average over the components is observed, but the band behaviour at the 0.50 floor did not meet the T-2 condition. |
   | not supported | holds | Non-deterioration by the band criterion is observed, but ordinal discrimination on average over the components is not confirmed. |
   | not supported | fails | Neither measurement met its own success condition. |

**The highest-scored claims, L arm only (author, 2026-12-22, V1).** Defined before the run and computed after it. It is not
part of the run: `RESULTS.json`, `F3_INPUTS/` and `REPORT.txt` do not hold it, and the post-run recomputation (PRR) does not
cover it.
- **When:** only with a valid H1 verdict (outcomes 3 and 4), on the same selected eligible worlds, after the results are
  published. A separate script computes it from the published run package. The script is written and tested before the freeze and
  frozen with the code (`audit/v06/highest_scored.py`; 2026-12-23, after the blind review), so nothing about it is chosen after
  the results are known. Its output is published with its counts and labelled "descriptive, defined before the run, computed
  after it".
  First it must reproduce every published component AUC of arm L exactly; otherwise its numbers are not reported.
- **The set:** in one evaluation fold and one component with n claims, k = ⌈n/10⌉ and the cut is the k-th largest score of the
  component. The set holds every claim with a score at or above the cut, so all ties at the cut are in it.
- **The values, exact fractions:** the error rate of the set, the error rate of the whole component, their difference, and the
  share of the component's claims that the set holds.
- **The summary:** the mean over a world's four folds, then U4's summary over the worlds (§4), for OC, OR and D separately. The
  components are never averaged. The numbers of claims and of wrong claims are given per world, fold and component.
- **No test,** interval, threshold or success criterion. It cannot change H1 or its reading.
- **What it can show is limited.** 10% is a convention. The following counts are truth-free, from the development draws 0–29
  (360 component-folds). In OR nearly every score is one of the eight source degrees (9,143 of 9,145 claims), so the set is in
  effect the claims reported by the source with the highest degree (1,965 of the 1,975 claims in the sets), and its share had
  median 0.21 (at most 0.44). The median share was 0.10 in OC and 0.11 in D. Most OC scores do not depend on the source
  degrees (833 of 7,200 can change with them). A mean over worlds can hide a world with a strong deterioration.

**Structural reports (truth-free).** Per world and fold: claim counts by OC, OR and D; the share of source-independent
claims per component; D's composition by rule and polarity (R1-13); fold-level group sizes; tie-group multiplicities;
R4 retention; cross-fold source coverage; the training-closure overlap by component, the claim overlap between passes,
the group-specific Jaccard overlap, the counts of claims scored in one or more passes, the atom-level report overlap and
the safety-wall exclusions (R1-2); the pairing's distances and the gap to the second-best matching; the contested-atom
counts by pair type (R1-15; their development counts at F = 4 are recorded before the freeze, PLAN §8 step 4). After the
run, the per-component distributions of correct and wrong counts in aggregate; the acceptance rate and the structural
properties of accepted and rejected worlds (selection effects).
- **What the report prints (2026-12-23, after the blind review):** over the world-folds, the claims in the universe, per component
  the claims, the source-independent claims and the training-closure overlap, D's composition by rule and by polarity, the
  contested atoms, the R4 instances and the correct and wrong counts; and the acceptance rate. D mixes claim types with
  different shares of correct claims, and this mixture alone can move AUC_D away from 0.50; its composition is therefore
  printed.
- **What is computed and not output:** the rest of the list above. With the published salt and the frozen code anyone can
  compute it again.

### 3.4 Bootstrap

World-level resampling with replacement (never folds or claims), B = 10,000, the index array of §7 (role `bootstrap`);
a bootstrap replicate is a new sample of worlds, and the paired arms are carried together with the same world indices.
With b_1, …, b_10000 the replicate statistics sorted ascending (1-based, no interpolation):
- H1's secondary one-sided 95% lower bound of M̄ is L_0.95 = b_[500] (A.8, T1);
- the two-sided 95% descriptive intervals of the world-level ΔH2 and ΔHeterogeneity are (b_[250], b_[9750]) (A.8, T4;
  two intervals, none per component; none in outcome 2's partial-sample report).
None for H3. Every bootstrap quantity is descriptive or secondary and is never turned into a verdict.

## 4. Verdict mapping

Frozen by the author on 2026-12-06 (PLAN, R1-9, "Decided (author, 2026-12-06, option (b)): the v0.6 verdict mapping",
with the two completions confirmed the same day). Exactly one outcome is printed; the outcomes are checked in this order
of precedence.

1. **Invalid run.** A shared score, universe, seal or mathematical-implementation invariant is broken: the two score
   computations disagree; a universe claim scores 0 in some arm; the arms' claim sets differ; the group partition is
   incomplete or overlapping; the mirror identity fails ("the reversed-score AUCs are not complementary to the original
   AUCs, or the corresponding t-statistic is not the negative of the original statistic"); a fidelity check of §6.1
   that bears on H1's shared computations disagrees; the exact identity ΔH2 = ΔH3 + ΔHeterogeneity is broken (A.11; it cannot
   fail in exact fractions, so a failure means broken arithmetic); the 1,473 derived seeds are not pairwise distinct (§7); a seal or
   chain check of §8 fails.
   - Fixed sentence: "No verdict: the prespecified validity check ⟨code⟩ failed at ⟨stage⟩."
   - **A stop that is no check (2026-12-23, after the blind review).** A crash or an interruption (codes CRASH_… and INTERRUPT)
     prints instead: "No verdict: the run stopped at ⟨stage⟩ (⟨code⟩)."
   - **The two shared-path invariants have their own codes,** with the attempt and the fold: SCORE_DISAGREEMENT (the two score
     computations disagree) and SCORE_INVARIANT (a claim scores 0 in some arm, or the arms' claim sets differ).
   - **Fail-fast (author, U6):** a failure of a correctness or independent-recomputation check (F1–F5, F7, F8, the chain, the
     seal, the universe invariant, the mirror identity, the seed check; not F6, see below) stops the run at once: no later check runs and no
     further real label is read. A generation failure, a validity rejection or an ineligible world is a normal outcome
     of the attempt process and never triggers fail-fast.
   - **Printed (author, U7):** the fixed code of the first failed check, its stage, the attempt index and the fold where
     it failed (Q15: "fold: not applicable" only for a check that is not tied to a fold, such as the F1 split or a
     world-level check; a check that failed in a particular fold prints that fold's id); the prespecified structural counters, up to the stop: attempts made, generation failures, validity
     rejections, ineligible worlds, eligible worlds; the run-validity status. A counter that was not yet computed is
     printed as "not yet evaluated", never as 0 (for example, every counter when the chain check fails before any
     attempt, and the eligibility of the attempt at which F1–F4 failed). Nothing else is printed.
   - Not printed: AUC values, H1 or H3 differences, t-statistics and p-values, bootstrap results, verdict sentences. No
     performance reading follows a failed correctness check.
   - An error specific to H3's estimator (§6.1, H3 checks) blocks the publication of the H3 block only; it is never
     turned into a gate for H1.
2. **Not enough eligible worlds.** The 64 generation attempts are complete and fewer than 30 eligible worlds were
   obtained.
   - Fixed sentence: "Not enough eligible worlds: ⟨n_e⟩ of ⟨M⟩ attempts were eligible, ⟨N⟩ required; no verdict on H1."
     It is followed by the attempts, the eligibility rate and the rejection reasons, and by "Descriptive estimates are
     conditional on the eligible worlds obtained within the prespecified generation-attempt limit."
   - The descriptive report on the eligible worlds obtained: the OC, OR and D component AUCs; the matched within-pair H3
     difference; H2 with the heterogeneity decomposition (the world-level mean, SD, median and Q1–Q3 with the number of
     worlds stated; no bootstrap interval is computed or printed: author, 2026-12-06, Q3 (a)); the L-arm contested-atom diagnostic (R1-15; "not computable"
     with zero evaluable worlds). No H1 t-test or p-value, no bootstrap bound, no supported/not-supported sentence, no
     R1-7 text.
   - The mirror identity is checked per component (AUC^rev_{c,w} = 1 − AUC_{c,w}, c ∈ {OC, OR, D}) and for the macro
     combination (AUC^rev_{macro,w} = 1 − AUC_{macro,w}); no t-statistic, no inference; a broken identity is an invalid
     run; with zero eligible worlds the check is marked *not evaluable*, which is not a failure.
   - H1's scope text is printed under the heading "**Prespecified H1 scope (not evaluated in this run)**"; the HB block
     as a diagnostic finding of the completed plasmode run 3, never as if obtained from the partial sample; the
     limitations block in every case.
   - With zero eligible worlds no estimate is computed; with one or very few, the statistics that cannot be computed are
     shown as missing.
3. **H1 supported.** 30 eligible worlds, every validity check complete, t ≥ t₀.₉₅,₂₉.
   - Fixed sentence: "H1 is supported: the equal-weight macro-AUC of the learned system's final scores exceeds the
     chance reference 0.50 (mean ⟨a⟩ over ⟨N⟩ eligible worlds; one-sided one-sample t-test, t(⟨N−1⟩) = ⟨t⟩, p = ⟨p⟩,
     α = 0.05; one-sided 95% bootstrap lower bound ⟨b⟩). On average over the components, folds and worlds, each with equal
     weight, the system scores ordered reference-correct above reference-incorrect claims of the same component more often
     than the reverse. This does not show that the discrimination comes from the learned source degrees."
4. **H1 not supported.** The same validity conditions, t < t₀.₉₅,₂₉.
   - Fixed sentence: "H1 is not supported: mean ⟨a⟩ over ⟨N⟩ eligible worlds; t(⟨N−1⟩) = ⟨t⟩, p = ⟨p⟩; bootstrap lower
     bound ⟨b⟩. This is a finding against the expected ordinal discrimination at the size the design was planned for (a
     macro-AUC of 0.556) and calls for reassessing the current ordinal-validity expectation. A smaller discrimination is not
     excluded, and non-rejection alone does not show that ordinal discrimination is absent."
   - Why (author, 2026-12-23, K3): the power is known only for that size. A mean between 0.50 and 0.556 also makes H1 true, and
     there a non-rejection says little. One constructed example has all 360 component-fold AUCs above 0.50, a bootstrap bound above 0.50
     and t = 1.68.

**Process order:** at most 64 generation attempts; if the first 30 eligible worlds are obtained, H1 uses these 30 (in
draw order); with fewer than 30 eligible after 64 attempts there is no H1 verdict, and the descriptive analyses on the
eligible worlds obtained are presented.

**The first line of the report (2026-12-23, after the blind review), outcomes 2 to 4:** "This is the run's own report, written
before the post-run recomputation of §6.1. The final report is that of §8 step 14." `REPORT.txt` is published before that
recomputation and never changes, so it says so itself.

**Blocks printed with a valid verdict (outcomes 3 and 4), in this order:**
1. H1's scope text (§1), unchanged.
2. The expected-result text (§2): only with a valid H1 verdict.
3. The OC, OR and D component AUCs, with "H1 does not require each component to exceed 0.50." If the mean of one or more
   components is at or below 0.50 (compared exactly), the next line is: "The mean AUC of ⟨components⟩ is at or below 0.50."
4. The mirror identity: "The component-wise reversal identity was verified: the reversed-score macro-AUC equals 1 − a,
   and the corresponding one-sample t-statistic equals −t. The reversal is an implementation-correctness check, not a
   separate inferential hypothesis test; no independent rejection criterion is applied."
5. Bootstrap discordance, only if it occurs, in either direction: "The bootstrap secondary estimate and the
   prespecified t-test are discordant with respect to the 0.50 reference. The confirmatory verdict follows the
   prespecified one-sample t-test exclusively."
6. **H3, descriptive:** the mean, SD, median and quartiles of the world-level matched within-pair L–S differences, and
   the author's mandatory text (2026-12-06, replacing the run-3 sentence): "The matched within-pair H3 comparison is
   reported descriptively and independently of H1. In Run 3's opportunity-conditional κ = 0 K0 diagnostic, the
   historical sequential rule R1 ∩ R3 was met in 763 of 2,000 simulated experiments at N = 30. This shows that the
   historical sequential criterion can be met under this diagnostic setup. Accordingly, the observed L–S difference is
   not treated as confirmatory evidence of source-specific accuracy-reliability learning. K0 is not the full H3 null,
   not a nominal type-I calibration, and not a correction distribution; it is not subtracted from the H3 difference."
   K0 is presented as a separate historical plasmode diagnostic (its one-sided 95% Wilson upper bound was 0.3995), never
   as if computed on the run's worlds. The limitations block's sentence "It indicates that …" (block 9) is read only as a
   statement about the K0 diagnostic setup: no share of the real H3 difference is attributed to opportunity or coverage
   information.
7. **H2, descriptive:** with the two world-level descriptive intervals of ΔH2 and ΔHeterogeneity (Q2); if F6 failed,
   only ΔH2 and its interval, with the F6 notice of §6.1 (Q1). ΔH2 = ΔH3 + ΔHeterogeneity on the same worlds (an identity of the means); the S–E difference is
   never called a pure architectural effect. The block begins with the levels of the arms E and S (2026-12-23, after the
   blind review): the five-number summaries of M_w and of the OC, OR and D component AUCs, and the sentences "Arm E gives
   every source the same degree, so its AUC_OR is 0.50 by construction; arm S permutes the learned degrees within matched
   pairs. Their levels are printed so that the level of L is not read alone." In outcome 2 the levels are printed as well; if F6
   failed, only those of E.
8. **HB:** "Plasmode run 3, H1 boundary (π = 1): 111 of 2,000 rejections at N = 30 (0.0555); 6,005 of 110,000 over the N
   grid (0.0546); the 55 grid points share the same power bank and are not independent experiments. No criterion was
   prespecified for HB. These results are reported descriptively and do not alter the H1 threshold or sample size."
9. **The limitations block (R1-16, author's text; three sentences changed 2026-12-22, V3, V4 and a correction; two added
   2026-12-23, after the blind review: the class evidence and the level of the test):**
   > These results come from synthetic worlds generated by code written by the same model family that designed and
   > coded the system. The decoder was given the true rules. The class evidence, on which OC and part of D rest, starts from
   > the generator's true class prototypes and uses its true noise level; it is not learned from the sources. The results
   > say nothing about natural-language input or about calibration.
   >
   > The 5% level of the H1 test is nominal. It assumes that the t distribution describes the mean of 30 world values, and no
   > study shows this for the system's own scores; the plasmode's boundary rate (0.0555 at N = 30) comes from synthetic scores.
   >
   > The estimator's conflict handling, like the decoder's, is supplied with the true rules. Neither H1 nor H3
   > identifies the contribution of rule-mediated conflict relative to direct disagreement in estimating source
   > degrees. There is one world generator (D4); the worlds and the system come from one model family. Unseen sources
   > are not tested (D3), and no open-world generalization is evaluated. Class evidence is a shared context: OC is not
   > held out and is scored in every evaluation pass. Cross-fold logical dependence is limited, not removed; the safety
   > wall addresses only the direct training-closure overlap. The estimand depends on the eligibility rule (D2.4), the
   > four-fold atom-cluster design (F = 4), and the generation settings (m = 4, ω = 1). H1 is within-component: it does
   > not test cross-component ordering or isolate the contribution of the learned source degrees. H3 is descriptive and
   > is reported independently of H1. In Run 3's simulated plasmode experiments, the historical sequential rejection
   > rule (R1 ∩ R3), requiring a rejection by the H1 test followed by one by the H3 test, was met in 763 of 2,000
   > opportunity-conditional (κ = 0) K0 experiments (38.15%) at N = 30. This is a diagnostic of that historical
   > sequential rule under K0; it is neither the full H3 null nor an estimate of the nominal type-I error, and it is
   > not an inferential result for the current descriptive H3 analysis. It is not subtracted from or used to correct
   > the H3 contrast. It indicates that opportunity and coverage information can produce an apparent matched
   > within-pair L–S difference even at κ = 0 under this diagnostic setup. T-2-L is in-sample and provides no evidence
   > about unseen data; the cross-fitted T-2 is descriptive. Neither provides evidence about unseen sources or worlds
   > from another generator.


**No H1 × H3 meaning table:** H3 has no outcome categories. The H1 × T-2 reading table of §3.3 is printed in the
interpretation section.

**After block 9 (author, 2026-12-07, 2b-6 (a)), outcomes 3 and 4:** a section "Further descriptive analyses (§3.3)" prints the
remaining analyses of §3.3 in the order of §3.3, each with its own definitions (not the highest-scored claims, which the
run does not compute); then a section "Interpretation"
prints the H1 × T-2 reading table verbatim with the applicable row marked. If no row applies, the report prints
"No row of the H1 × T-2 reading table applies: " followed by the reason or reasons that hold, chosen from the actual
case: "H1 has no verdict." and/or "T-2 has no decision (insufficient worlds)." (both when both hold). If both have a
result but no row covers the combination, it prints "No prespecified row of the H1 × T-2 reading table covers the
observed combination." Each case has its own test fixture.
- **If either section fails (author, 2026-12-23, K1 (a); §3.3),** both are replaced by: "The further descriptive analyses (§3.3)
  and the interpretation section are withheld: their computation ended with an error (⟨exception type⟩). The H1 verdict and
  blocks 1 to 9 do not depend on them and stand."

**Formatting (author, 2026-12-06; U5):** AUCs and means with three decimals, t with two, p with four; counts as
integers, rates with four decimals; the critical value is never rounded in the decision. In the fixed sentences the p
placeholder reads "p = 0.xxxx", and "p < 0.0001" when p < 0.0001 (never "p = < 0.0001"); an infinite or degenerate t is
printed as in §3.2.

**Summary statistics (author, U4).** Wherever this file asks for "the mean, SD, median and Q1–Q3" of world-level values:
the values are sorted ascending; the mean is the exact sum of the unrounded values divided by N; the SD is the sample SD
with denominator N − 1; the median is the middle value for odd N and the mean of the two middle values for even N; Q1
and Q3 are inclusive Tukey hinges: for odd N the central value belongs to both halves, for even N the sorted values are
split into two equal halves, and Q1 and Q3 are the medians of the lower and upper half (N = 30: Q1 = x_(8), Q3 = x_(23)).
N = 0: no summary is computable. N = 1: the mean, the median and the hinges equal the single value, and the SD is
undefined. A world-level component AUC is the equal-weight mean of the four evaluation folds' component AUCs (claims are
never pooled across folds); block 3 prints this five-number summary for each of OC, OR and D.

**Zero-variance status (author, U8).** Printed directly after the verdict sentence (outcomes 3 and 4): "Zero-variance
case: did not occur." or "Zero-variance case: occurred (all world values equal); the convention of §3.2 was applied."
On the ≥ 5/≥ 5 subset: with N ≥ 2 the same line from an exact check; with N < 2 "Zero-variance status: not evaluable
(N < 2)." 

**Post-run recomputation notices (author, 2026-12-21: P5, Q-A1 (a), Q-A2 (a); §6.1).** Printed in the report of §8 step 14,
never by the run's `REPORT.txt`, each in place of what it withdraws; ⟨path⟩ is a JSON path (rule below the list), ⟨block⟩ the
block's heading.
1. **The verdict (an H1 field):** "The H1 verdict is withdrawn: the post-run recomputation confirmed a disagreement in an H1
   field (⟨path⟩) (§6.1)." In outcome 2, for a field of the attempts or of the selection: "The outcome statement and the
   attempt counts are withdrawn: the post-run recomputation confirmed a disagreement in an H1 field (⟨path⟩) (§6.1)." The
   descriptive blocks computed from the same field are withdrawn with notice 2. A field computed after the selection
   withdraws neither the outcome statement nor the counts of outcome 2 (author, 2026-12-22, 2 (a)); its blocks are
   withdrawn with notice 2.
2. **A descriptive block:** "⟨block⟩ is withdrawn: the post-run recomputation confirmed a disagreement in ⟨path⟩ (§6.1). The
   H1 verdict is not affected." (Its last sentence is left out in outcome 2 and whenever the verdict is withdrawn, by
   notice 1 or by notice 4.)
3. **The bootstrap (P5):** in the verdict sentence ⟨b⟩ is printed as "withdrawn (§6.1)", block 5 is not printed, and the
   report prints: "The bootstrap lower bound and the bootstrap discordance statement are withdrawn: the post-run
   recomputation confirmed a disagreement in the bootstrap computation (⟨path⟩) (§6.1). The H1 verdict does not depend on the
   bootstrap and stands." (Its last sentence is left out whenever the verdict is withdrawn.) If block 5 is withdrawn because of an H1 field
   (any whose list contains it), notice 2 is printed for it instead, and ⟨b⟩ goes with the verdict sentence. If
   `BOOTSTRAP.json` is a verified input failure, notice 4 is printed for blocks 5 and 7, ⟨b⟩ is printed as "withdrawn
   (§6.1)", and this notice is not printed. Notice 2 is then printed for block 7 only if a disagreement is confirmed in a
   field of that block that does not depend on the file.
4. **An input failure:** "The post-run recomputation found a defect in the run's own inputs: ⟨check⟩ in ⟨file⟩ (§6.1).
   ⟨The withdrawn items⟩ are withdrawn."
5. **An incomplete PRR:** "Not independently recomputed after the run. The post-run recomputation could not be completed by
   three agents: ⟨reason⟩ (§6.1). No result is withdrawn on this ground, and this report is not a final report whose
   independent recomputation was completed and accepted."
6. **An objection of the second agent (author, 2026-12-22, 3 (a)):** "The second recomputation differs from the run in
   ⟨path⟩ (§6.1)." with the path of the objection, followed by one of: "A direct computation from the agreed inputs
   gives the run's value; nothing is withdrawn on this ground."; "A direct computation from the agreed inputs does not give the run's
   value.", with notices 1 to 3 for the blocks of the field; "It could not be settled. Nothing is withdrawn on this ground,
   and this report is not a final report."
7. **A contradiction in the run's own results:** "The run's own results contradict each other: ⟨identity⟩ (§6.1). Nothing
   is withdrawn on this ground, and this report is not a final report."

⟨path⟩ in notices 1 to 3 is the first confirmed field that has the notice's block in its list, H1 fields before descriptive
ones, in the order of the schema; a confirmed objection is a confirmed field. If the second agent gave no result, the words
"confirmed a disagreement in" of notices 1 to 3 read "found a disagreement, left unresolved by the second agent, in". The
clause "by three agents" of notice 5 is printed only if three agents were started.

## 5. Interpretations

Accepted by the author (2026-12-06), in the form of PREREG_v0.5 §5: the interpretive choices behind H1, the opposite
reading of each, whether it can change the verdict, and the analysis that shows its effect.

| No. | Interpretation | Opposite reading | Can it change the verdict? | Shown by |
|---|---|---|---|---|
| I-1 | superiority against the chance reference 0.50 (D1) | non-inferiority, as T-2 | it changes what is tested | T-2 (§3.3) |
| I-2 | within components, equal-weight macro-AUC (D2.2, R1-6) | all claims pooled | yes | the pooled AUC (§3.3) |
| I-3 | the unthresholded common universe (D2.3) | v0.5's 0.50 floor | yes | no isolated floor sensitivity; T-2-L compares under several simultaneous changes (floor, population, in-sample learning, statistic) |
| I-4 | eligibility at one correct and one wrong claim per component and fold (D2.4) | a higher minimum | yes | the ≥ 5/≥ 5 sensitivity |
| I-5 | four-fold cross-fitting (D3, F = 4) | in-sample learning | yes | in part: the in-sample arm (it also learns from fewer reports, §3.1); the cross-fitted and in-sample T-2 |
| I-6 | the primary universe keeps claims exposed to the training closure (R1-2) | remove them | yes | the safety-wall sensitivity (for OC it also removes the high scores, §3.3) |
| I-7 | class evidence shared, OC not held out (D3) | hold out class evidence | yes | none (author decision) |
| I-8 | H1 does not attribute the discrimination to the learned degrees (scope decision) | attribute it | no; it bounds the reading | H3, H2 and the masks, descriptive |
| I-9 | H3 descriptive after the K0 diagnosis (D6 as revised) | H3 confirmatory | no | the K0 block (§4) |

## 6. Controls

### 6.1 Fidelity controls

Independent implementations of the paths that decide the verdict or feed the descriptive H3 block (R1-9). The
independent code lives in its own subpackage (to be named in the text–code mapping) and does not import
`tesaron.decoder`, `tesaron.encoder` or `tesaron.belnap`; it may use `audit/indep/` (v0.3's brute-force closure and PCM
loop). Designer's proposal for the table, in the form of PREREG_v0.5 §6.1:

| Id | What is compared | Independent implementation | Pass rule |
|---|---|---|---|
| F1 | the fold split of every world: the assignment, and in every pass the evaluation reports and the training reports | the rule of §3.1 written again | identical assignment; the evaluation reports are exactly the fold's, the training reports exactly those of the other folds |
| F2 | the S-12 estimator on each training fold −f and on each evaluation fold for the in-sample arm (U9): n_s, c_s, d_s per source and the implicated row ids; M_s per source | the brute-force definition of S-12 over the brute-force closure | exactly equal; a disagreement, in-sample included, is an invalid run, because the in-sample arm shares L's S-12 path (a software-correctness check only: it adds no comparison, hypothesis or verdict) |
| F3 | the scores of every claim in every arm and fold: the threshold sweep against the max–min fixpoint (R1-5 B), and both against an independent max–min fixpoint over the brute-force closure | written again | exactly equal |
| F4 | the common universe and the groups; the two mandatory tests of R1-5: (1) U_L = U_S = U_E = U_in-sample = U_true per world and fold, (2) OC, OR and D mutually exclusive and exhaustive, and unchanged when the degrees change | written again | exactly equal; both tests pass |
| F5 | the tie-aware component AUCs, the fold macro-AUCs, the world values M_w and the t-statistic | written again with exact integer numerators and denominators | exactly equal (t to 1e-12) |
| F6 | **H3 estimator correctness checks (author's text):** "1. An independent reference implementation of the paired within-pair 16-permutation L–S estimator must reproduce the production implementation's 16 individual permutation AUCs and their prespecified aggregate. 2. A prespecified synthetic fixture must verify the expected direction of the estimator: a positive L–S difference for the correctly assigned configuration and a negative difference for the configuration in which all four source pairs are reversed. These are implementation-correctness checks only. They do not constitute an inferential H3 test, an empirical control result, or evidence of source-specific reliability learning." The key features, the distances and the chosen matching are compared too. | written again; the fixture is built by hand | all 16 AUCs and the aggregate equal (exact fractions, or bit for bit with a fixed summation order); Δ_identity > 0 and Δ_reverse < 0 on the fixture, with Δ_π = AUC_π − (1/16) Σ_σ AUC_σ |
| F7 | the mirror identity (§3.2), the zero-variance cases included | arithmetic on F5's values | exact |
| F8 | eligibility of every attempt and the selection of the first 30 eligible worlds: the attempt order, the counting of generation failures, validity rejections and ineligible worlds against the 64 attempts, and the stop after the 30th eligible world (author, 2026-12-06) | written again from the universes, the groups and the labels | identical eligibility per attempt and identical selection |

- **When they run (author's order, §8 step 11):** F1–F4 run on every attempt that passes generation and validity,
  whether or not it turns out eligible, and before any correctness label is read, so an error in H1's shared path on an
  ineligible world is not hidden. F8 runs after the labels are read; F5 and F7 on the selected worlds. F6's fixture
  checks run before confirmatory generation (they need no world). A disagreement in F1–F5, F7 or F8 is an invalid run
  (§4). **A disagreement in F6 (author, 2026-12-06, Q1 (a)):** F6 checks the S arm, so its failure affects the
  S-dependent quantities and not ΔH2 = L − E. The H3 block is not published; in the H2 block ΔH3 and ΔHeterogeneity
  (with the ΔHeterogeneity bootstrap interval) are not published, and no claim that the decomposition identity was
  verified is made; ΔH2 and its bootstrap interval are published; the run remains valid. In their place the report
  prints: "The H3 block and the S-dependent quantities of the H2 block (ΔH3 and ΔHeterogeneity, including the ΔHeterogeneity bootstrap interval) are withheld: the F6 correctness check of the H3 estimator found a disagreement (§6.1). The H2 quantity ΔH2 and its bootstrap interval remain reportable. The run remains valid."
- **What F1–F8 take as given (2026-12-23, after the blind review).** The production side and the independent side start from the
  same world, the same encoded inputs (reports, class units, rules, vocabulary), the same split seed and the same label reader. An
  error there is seen by none of these controls. Before 2026-12-23, F1 also took the training reports from the production side; two
  reviewers found independently that a leak of the evaluated fold into the training set would have passed F1–F4. The code had no
  such leak. F7 is an identity of the arithmetic, not evidence about the scores.
- **The post-run recomputation (PRR; author, 2026-12-21: K1–K4, P1–P6, Q-A1 (a), Q-A2 (a)).** PRR is a separate post-run
  stage (§8 step 13), not a new name of F3: F3 is the in-run comparison of claim scores in the table above (A42). The files
  keep their names (A48): `audit/v06/f3/INSTRUCTIONS_F3.md`, `audit/v06/f3/OUTPUT_SCHEMA.json` and `audit/v06/f3/compare.py`.
  - **Procedure.** After the run, a fresh agent in the Independent session receives the frozen instructions, the frozen
    schema, this file and a copy of the run's `F3_INPUTS/`, and nothing else of the run. It writes `PRR_RESULT.json` and
    `INPUT_CHECKS.json`. The frozen script compares `PRR_RESULT.json` with the run's `RESULTS.json`, which follows the same
    schema and holds nothing else (the excluded analyses are printed in `REPORT.txt` only). An invalid run (outcome 1) writes
    neither `RESULTS.json` nor `F3_INPUTS/` (S1 (a)), and PRR does not run.
  - **Scope (S2 (b), P2, P6).** Field by field, each field with its JSON path in the schema:
    - every attempt: its status, and for a valid attempt the fold split, the universe of each fold with its groups and
      labels, and eligibility with its failures; the selection, the counts and the stop rule; the outcome;
    - every selected world and fold: the S-12 values (n_s, c_s, d_s, the implicated rows), L's claim scores, the component
      AUCs with their integer counts, the fold macro-AUC; the world value M_w and the world component AUCs;
    - the verdict statistic (N, df, M̄, the exact variance, the zero-variance flag, t², t, p, the critical value, the
      decision) and the mirror identity (the reversed AUCs, macros and world values, t^rev, the status);
    - the bootstrap lower bound and the discordance; block 3; the equal arm E; the S arm with its key features, matching,
      pair distances and the 16 permutation AUCs; H3 (block 6) and H2 (block 7) in outcomes 2, 3 and 4;
    - in outcome 2: the eligibility rate, the validity rejections by reason, the ineligible worlds by component and the
      contested-atom diagnostic.

    Excluded: the "Further descriptive analyses" (A31–A39b; the contested atoms in outcomes 3 and 4 with them), the structure
    reports (the second-best matching distance and the number of matchings with them), the row selection of the
    Interpretation section (it depends on T-2), HB, K0 and every block without a computed value.
  - **The trust boundary (P3, P4).** PRR takes as given, and never recomputes: whether a world was generated and whether it
    passed validity, with the validity reason; the `D_derive` rows (the encoder's row selection); the class units (the shared
    PCM fit); the reference truth values; the split permutation of every valid attempt and the bootstrap index array
    (10,000 × 30, present only when 30 worlds were selected); and the in-run result `f6_ok`. Everything else is recomputed
    from these. No input is the output of a stage PRR recomputes: never `eligible` or `ineligible`, a number of eligible
    worlds, an AUC, a fold macro, M_w, a statistic or a decision. The labels are an input of eligibility, so PRR reads the
    raw truth values, and eligibility is recomputed, never copied. The two arrays come with their provenance (role, index,
    seed) and every input file with its SHA-256 in `F3_INPUTS/MANIFEST.json`. PRR checks their form (lengths, integer types,
    index ranges, the permutation property; resampling is with replacement) and uses them; it never draws a random number and
    never checks that an array follows from its seed. The instructions state both trust boundaries: the provenance of the
    inherited inputs, and the results recomputed from them.
  - **Numbers (S1 (a)).** Exact rationals are strings "p/q" in lowest terms. Binary64 values are strings, the shortest
    round-trip decimal (Python `repr`), "inf"/"-inf" only for t. The only binary64 operations are the float of an exact
    rational and the square root (each correctly rounded, to nearest, ties to even), max, min and comparisons of given
    doubles, and the equal arm's common degree c = (x_(4) + x_(5))/2 of the eight sorted float(d_s): the sum rounded once,
    then the division by 2 rounded once (P2; this is `statistics.median` of Python 3.14.2 on eight values). No algebraic
    rewriting changes this order. No rounded intermediate value is used.
  - **Comparison (P1).** Every field exactly: the same keys, list lengths, JSON types and strings. The one exception is p:
    both values finite binary64 strings in [0, 1], no NaN, no infinity, and |p_run − p_PRR| ≤ 10⁻¹², an absolute tolerance;
    never a relative one. t, every SD and every rational are exact. A result with a missing or an extra field, or with a field of
    a type that the schema refuses, does not validate; it goes through the format round and is never a disagreement (B-K4; the
    sentence was corrected on 2026-12-23, the script never did otherwise).
  - **Forms (K4).** An agent's value in another form than the one fixed under "Numbers" is an error of form, like any
    other that the schema refuses, and the result does not validate: a fraction not in lowest terms, a decimal that is
    not the `repr` of its double, a count written as 30.0. It is never a disagreement about a number that is right. In the
    second agent's result the script puts the errors of form that §9 names right, and notes them.
  - **The format round (author, 2026-12-23, (c)).** An error of form must not decide a verdict. So before its result is
    used, an agent, the first or the second, gets its own errors of form back:
    1. when the agent has finished, the Independent session makes the format check of §9 on its `PRR_RESULT.json`. The
       run's results are no input of this check;
    2. if there are errors, the same agent gets the list of the tool, unchanged, with the fixed message of §9, and corrects
       the form. It is told nothing else: not whether a disagreement exists, and no number of the run;
    3. then the check is made again; there are at most three corrections. A file that still has errors is a result that
       does not validate, with the consequences below.
    Every version of the file is kept, and the differences between them are listed in the record. A correction is no new
    attempt and does not start an agent again: the same agent finishes its own task, blind to the run, so that several
    corrections cannot choose a result. An agent that wrote no `PRR_RESULT.json` has nothing to correct.
  - **What the comparison rests on (K4).** The script compares only the run's `RESULTS.json` whose SHA-256 is its entry
    in the run manifest (§8 step 12), and refuses any other file. It uses a report of `check_inputs.py`, or an agent's
    `INPUT_CHECKS.json`, only if the report is about the inputs that this `RESULTS.json` names and holds an entry for
    every file and every check. A report that fails this is no evidence: no failure is claimed from it, and the input
    check is not complete until a valid report exists. Before an agent starts and after it has finished, the Independent
    session checks that its `inputs/` holds exactly `MANIFEST.json` and the files that it lists: `MANIFEST.json` by its hash
    in the run manifest, the others by that file. No agent is started on other inputs. If a difference is found afterwards, that
    attempt counts as incomplete, whatever it wrote, and the author is told (2026-12-23: a fixed consequence, so that nobody
    decides about an attempt with its result in hand).
  - **A contradiction in the run's own results (K4).** Two equal files prove nothing if both contradict themselves. The
    script therefore checks a fixed list of identities in the run's file (§9, the repair round). If one fails, it
    withdraws nothing by itself, the comparison is not complete, the author is told, and the report is not final. The
    in-run controls (F5, F7, F8) end such a run as invalid, so this is not expected.
  - **Classes and blocks (P5, P6, Q-A1).** The schema lists, for every field, the printed blocks computed from it, directly
    or through another field (the annotation `x-prr-blocks`): the verdict (V; in outcome 2 the outcome sentence), block 3,
    the mirror identity, the bootstrap (the ⟨b⟩ of the verdict sentence and block 5), H3, H2, the contested atoms and the
    outcome-2 count lines. A field whose list contains V is of class **H1**: eligibility, the selection and every
    attempt-level field, the fold split, universes, groups and labels, the S-12 values, L's scores, the component AUCs and
    their counts, the fold macros, M_w, the statistic, the decision and the mirror identity. Every other field is
    **descriptive**: block 3, the bootstrap lower bound and the discordance, the arms E and S, H3, H2 and the outcome-2
    report. What decides a withdrawal is the computational dependency, not the class label. In outcome 2 no test is made,
    and only the attempts and the selection feed the outcome sentence and the counts: every field computed after the
    selection has a second list without V there (`x-prr-blocks-outcome-2`) and is descriptive (author, 2026-12-22, 2 (a)).
  - **f6_ok (P5).** It is the result of the in-run F6 check, read and never recomputed; PRR does not claim to verify F6. With
    `f6_ok` true the S-dependent fields are recomputed and compared. With `f6_ok` false they do not exist in either file (the
    F6 rule above, Q1 (a)): the H3 block, ΔH3, ΔHeterogeneity, its interval and the identity of the means; ΔH2 and its
    interval are recomputed and compared.
  - **Three kinds of failure, kept apart (Q-A2).** A disagreement in a computed field, a defect of the run's inputs and an
    incomplete recomputation have different consequences. An incomplete recomputation is never treated as a disagreement: a
    result that could not be checked is not a result shown to be wrong.
    - **A field disagreement** sends the task to a second fresh agent with the same instructions and the same inputs (as
      PREREG_v0.5 §6.1, in both classes). If the second agent agrees with the run on the disagreeing field, the first agent
      erred and nothing is withdrawn. Otherwise, whether it agrees with the first agent, with neither, or gives no result, the
      disagreement is confirmed. Each disagreement is judged in its own respect only: the value, the type, the length of
      a list, or the presence of a field. A confirmed disagreement withdraws every block listed for the field (Q-A1 (a)): an
      H1 field withdraws the verdict (in outcome 2, the outcome sentence and the count lines, and only for a field of the
      attempts or the selection) and the descriptive blocks computed from the same values, while the blocks that do not depend on it
      stand. The asymmetry holds: a descriptive field never
      withdraws the verdict (P5). A confirmed disagreement in the bootstrap lower bound or the discordance withdraws the bound
      in the verdict sentence and block 5, and the verdict stands; one in E, S, H3 or H2 withdraws the block that prints it.
    - **An objection of the second agent (author, 2026-12-22, 3 (a)).** The second agent recomputes everything, so it
      can differ from the run where the first agent agrees with it, or in another respect. The script lists every
      difference of the second agent that is not a confirmed disagreement, with its blocks. Nothing is withdrawn for it
      by itself, and no third agent is started. The Independent session settles the objections by this rule, fixed here:
      1. they are taken in the order of the computation (instructions, sections 6 to 13);
      2. each is computed directly from the values and input files that define it, as settled so far, with the formula
         of the instructions, by a short program that is published (p within its tolerance);
      3. if this gives the run's value, the objection is unfounded, which is noted; if not, the disagreement is
         confirmed and withdraws the blocks of the field;
      4. an objection that cannot be settled in this way stays open: nothing is withdrawn on this ground, and the report
         is not designated final.
    - **An input failure:** `INPUT_CHECKS.json` reports a failed check (the manifest, the attempt files, an array's form, the
      reports, the truth map, the rules, the sources, or the presence of the bootstrap array). The Independent session repeats
      the check itself. If it fails again, the defect belongs to the run's input chain, and the blocks that depend on the
      defective input file are withdrawn by the fixed map of the schema (`x-prr-input-blocks`): `MANIFEST.json`, `RUN.json`
      and every attempt file feed every block, the verdict included (they carry the inputs of eligibility and of H1);
      `BOOTSTRAP.json` feeds blocks 5 and 7 only. The report is never declared invalid as a whole beyond what the map gives.
      If 30 worlds are selected and `BOOTSTRAP.json` is absent or unusable, the agent writes null for the bootstrap and for the
      intervals of H2 and computes the rest: its result is complete, and only blocks 5 and 7 are withdrawn (K4).
      **Two reports that agree (author, 2026-12-23, (c)).** The presence of `BOOTSTRAP.json` is never judged from one
      report. If `compare.py` gives a presence failure from one report, or if two reports state `bootstrap_present`
      differently, `check_inputs.py` is run again until two reports in a row agree on it, and these two are given to
      `compare.py`. If this does not happen within five reports, the input check could not be made.
      **A need that is not settled.** If the PRR and the input check are complete and the report still calls the presence
      "undetermined", the comparison is not finished, whatever its exit status. The disagreements and objections about the
      selection are settled first; the file must be present iff `n_required` worlds are then selected, and a mismatch is an
      input failure of `BOOTSTRAP.json`.
      **Before any agent.** `check_inputs.py` is run on the run's `F3_INPUTS/` before the first agent is started. If two
      reports in a row name a file or a field that the format does not allow, no agent receives the folder, because its
      recomputation would not be blind: the PRR is incomplete for this reason, and the failure has the consequences of the
      map (`compare.py` then gets both reports and an empty folder as the attempt). Any other failure does not stop the
      agent.
    - **An incomplete PRR:** the agent writes no result, or one that does not validate after the format round. At most two fresh
      agents are started after the first, each with the same frozen instructions, schema and inputs; nothing is changed
      between the attempts, and every attempt and its output are recorded. The first agent whose result validates is the
      PRR; no later agent is started and no result is chosen among agents. If none of the three completes, the report prints
      the notice of §4 that begins "Not independently recomputed after the run.", and nothing is withdrawn on this ground
      alone, since no disagreement was found. The report then carries this audit status openly and is never presented as a
      final report whose independent recomputation was completed and accepted.

    Every withdrawal and notice is printed in the report of §8 step 14 with the fixed notices of §4.
  - **The register of agents (2026-12-23, after the blind review).** Before an agent of the PRR starts, the first, a later or the
    second one, the Independent session adds a line to a register in its task area: the role, the task folder and the time. The
    report of §8 step 14 names every line. To leave out an agent would then contradict a record made before its result existed.
  - **The starting message (K4).** The agent gets the message below, with the folder and the interpreter filled in and nothing
    added. In a rehearsal one more point says that the truth values are synthetic. The message of the format round later permits
    one further file per round, the copy of the version that is corrected.

    > Your task folder is ⟨folder⟩. Your task is in INSTRUCTIONS_F3.md there. Read it in full and follow it exactly. This
    > message only says where things are and what the rules of the folder are.
    > - Inputs: inputs\ (read-only). Do not change them. You need sections 3, 4 and 6.1 of PREREG_v0.6.md, as the
    >   instructions say.
    > - Your output folder: create output\ in the task folder. PRR_RESULT.json, INPUT_CHECKS.json and, if you need it,
    >   NOTES.md go directly into it. Put your own code in output\code\ and scratch files in output\scratch\. Write nothing
    >   else.
    > - Running code: only with ⟨interpreter⟩ -B, with PYTHONDONTWRITEBYTECODE=1. Give the full path each time. Standard
    >   library only, as section 1 of the instructions says; other packages are installed on this machine and must not be
    >   imported.
    > - Read and write only inside the task folder, except for that interpreter. No network, no git, no other agents, no search
    >   in earlier material.
    > - You do not get the run's own numbers, and you must not look for them. A fixed script compares your result with them
    >   afterwards.
    > - There is no time limit. Computing in pure Python can take long; run long parts in the background and wait for them.
    >   Check your own work before you finish, by the instructions only.
    > - Finish with one short message: done or not done, the paths of the files you wrote, and any problem. State no numbers of
    >   the result in it.

    The Independent session reads an agent's `NOTES.md` when the agent has finished. A difference between the instructions
    and this file that it names goes to the author, and the author's decision is written down before `compare.py` is run. The
    author can choose only among three (2026-12-23): it does not touch a field, which is noted with the reason; it touches named
    fields, and these are settled by the four steps for an objection, with this file as the rule; or it cannot be settled, and the
    report is not designated final.
  - **Two qualifications at two stages, kept apart (author, 2026-12-21: the timing readings (a) and (b) together).** A
    rehearsal on synthetic data qualifies the PRR implementation before the run; the run-specific PRR checks the run's own
    results after it. Neither stands for the other.
    - **Before the gate certificate and the freeze (§8 steps 7 and 9):** "Before gate certification and freeze, the PRR
      implementation must have passed 3c-2 acceptance, including a successful end-to-end synthetic rehearsal in C by a
      fresh independent agent and a comparison yielding zero discrepancies. This pre-run qualification does not constitute
      completion of the run-specific PRR." Here 3c-2 acceptance is the author's acceptance of part 3c-2 after its narrow
      Independent review (K4, §10); C is the tests and the end-to-end rehearsal of part 3c-2 (§10); the rehearsal uses a
      synthetic truth function on development worlds only, and its AUCs are not results of Tesaron (K3); the comparison is
      the rule above.
    - **Before the report is final (§8 steps 13 and 14):** "The run-specific PRR must be completed before the report can be
      designated final and approved. If PRR cannot be completed after the permitted attempts, the report must carry the
      notice 'Not independently recomputed after the run' and must not be designated final and approved." The rule of Q-A2
      stands: nothing is withdrawn on the ground of the incompleteness alone.
- **Not covered by PRR (P3, P4, P5, S2 (b)):**
  - seed derivation, and the step from a seed to a random array (NumPy's PCG64 `permutation` and `integers`): the split
    permutation and the bootstrap index array are data;
  - world generation and validity, the validity reason strings included (taken from the system; recomputed by the post-run
    audit);
  - the encoder's PCM fit (the class units) and its row selection (the `D_derive` rows), taken from the system;
  - the in-run controls F1–F8, F6 and its fixture included (`f6_ok` is read);
  - the "Further descriptive analyses", the structure reports, the Interpretation row, HB and K0;
  - the bitwise value of p (compared to 10⁻¹², P1);
  - the printed form: the rounding to three, two or four decimals, "p < 0.0001" and the wording of the fixed sentences (read
    against §4 and `RESULTS.json` by the post-run audit);
  - outcome 1 (no PRR inputs exist).

### 6.2 The mirror identity in place of a detector control

v0.5's reversal twin was a statistical control. In v0.6 it is not: with the tie-aware AUC, AUC(1 − s) = 1 − AUC(s), so
t^rev = −t exactly, and the twin is rejected whenever the data show ordinal discrimination in the opposite direction
(t ≤ −t₀.₉₅,N−1), which is a valid finding against H1, not an error (author, verdict mapping). The twin is therefore the
deterministic identity check F7 and carries no rejection criterion.

### 6.3 Layer 1: the gate (Truth_Gate v0.5.1), for H1 only

R1-9 fixes that the gate uses "plus and minus worlds with synthetic correctness on real universe structures, judged by
the same world-level t-test functions, certified with Truth_Gate as in v0.5", tied to H1's decision only. The rest is
the designer's proposal of draft 2, written so that every pass and fail is decided by Truth_Gate v0.5.1's own rules.

- **A separate, truth-free path.** One study file and its helper. It reads no real correctness label of any world: it
  builds the development worlds, runs the truth-free pipeline (split, S-12 on the training folds, scores, universe,
  groups) and generates synthetic labels itself. A test proves that the gate module cannot reach the truth reader
  (`audit.v06.sealed_labels`) or a world's truth, and Truth_Gate's leak guard is armed while the study runs. This keeps
  the gate inside the boundary of §2: no real performance is computed before the freeze.
- **The worlds:** the first 30 development draws, draw indices 0–29 (world seeds 700000–700029, encoder seeds
  710000–710029, split seeds 720000–720029; all 100 development draws were valid). Their four folds, universes,
  groups and L-arm scores are computed once and memoised; only the synthetic labels vary between samples.
- **Midrank position:** for each world, evaluation fold and component (OC, OR or D), let the component-fold be the set of
  that component's claims in that fold, with n claims. A tie group is the set of claims of the component-fold whose
  scores are equal as IEEE doubles. A claim of score x has u = (2L + E)/(2n), with L the number of claims of the
  component-fold with a score below x and E the size of its tie group, itself included (an exact fraction; all claims of
  a tie group share one u; a low score gives a low u).
- **Synthetic labels, per sample:** Truth_Gate calls the study's world functions once per sample with its own rng for
  that stream and sample, derived from the base seed 20261105, the stream's name and the sample index
  (`truth_gate/sampling.py`, `stream_rng`: `numpy.random.SeedSequence([20261105, CRC-32 of the stream name, i])`;
  T-b, author, 2026-12-07), so the 100 samples are independent label
  draws on the same 30 fixed worlds (the structures and scores do not change between samples). Claims are visited in
  canonical claim order.
  - `plus`: each claim is wrong with probability w(u) = 0.4 (1 − u), independently;
  - `null`: each claim is wrong with probability 0.3, independently of its score;
  - **eligibility repair (both families):** if a component-fold has no wrong claim, one of its claims is chosen
    uniformly at random by the rng, without regard to its score, and made wrong; if it has no correct claim, one is
    chosen the same way and made correct. Every synthetic world is then eligible. This needs at least two claims in
    every component-fold of the 30 worlds; the study refuses a world structure with a component-fold of fewer than two
    claims, and the designer checks before the freeze, truth-free, that none exists (the gate summary of the
    development counts, part 3c-1, §9).
- **Words kept apart.** Inside one sample, the H1 function decides on that sample's 30-world experiment: "H1 rejected"
  or "H1 not rejected". It returns HOLDS to Truth_Gate iff H1 is rejected, FAILS otherwise, and FAILS for malformed
  input (a score outside [0, 1], a label not 0 or 1, a component-fold without both classes), as v0.5's judge treated
  malformed data. Truth_Gate counts the HOLDS of each stream over the 100 samples and returns a certificate verdict; the
  gate "passes" or "fails" by that verdict.
- **Version lock (author, 2026-12-06; corrected 2026-12-07, §10):** Truth_Gate v0.5.1 is the kapi-oss annotated tag
  `v0.5.1`, with two identities that are recorded and checked separately: the tag object
  `f45d5c6078e93f895f2488497ede110f5b506709` and the commit it points to (the peeled commit)
  `0aed4249f9023a449ee7efc86d17c090777f5eac`. The text of 2026-12-06 called the tag object "commit"; that was wrong.
  The gate may run from a kapi-oss checkout only if its `truth_gate/` tree
  is byte-identical to the tag's (`git diff --quiet v0.5.1 -- truth_gate/`; on 2026-12-06 the local checkout at
  `41967f5`, which v0.5's GATE_TOOL.json records, is identical); GATE_TOOL.json records the checkout commit and the tag
  commit. The moving main branch and its documents are never an implicit reference.
- **Truth_Gate's rules, as implemented in v0.5.1 (`truth_gate/stats.py`, `truth_gate/checks.py`):**
  - Wilson bounds are one-sided score bounds with z = Φ⁻¹(1 − a); a = α_family / (2m) = 0.05 / (2 · 5) = 0.005, so
    z = 2.5758; m = 5 comparisons for this study (K2 separation, the one control, the noise and zeros probes, the null
    world). The certificate records m and a, and the pre-freeze check confirms m = 5 and a = 0.005.
  - SL(A, B), "A is separated below B": the Wilson upper bound of A's HOLDS rate is below the Wilson lower bound of B's.
  - Flags that make the verdict NOT_FALSIFIABLE: plus never HOLDS; minus HOLDS in every sample; not SL(minus, plus); for
    minus, a Wilson lower bound above the size target 0.05 (K2_HIGH_SIZE); for the control, the null world and the
    probes, not SL(stream, plus) or a Wilson lower bound above 0.05 (HIGH_RATE). The flag that makes it WEAK: plus's
    Wilson upper bound below the power target 0.80 (K2_LOW_POWER).
  - **At n = 100 and a = 0.005:** plus avoids WEAK with at least 70 HOLDS; a Wilson lower bound exceeds 0.05 from 11
    HOLDS on, so minus, the control, the null world and each probe must have at most 10 HOLDS; with plus at 100 of 100
    (Wilson lower bound 0.9378), SL holds for a stream with at most 87 HOLDS, so the binding limit is the 10.
- **Families and expectations:**

  | Stream | Construction | Expected (design expectation, not the pass rule) | What the certificate requires |
  |---|---|---|---|
  | world `plus` | the L scores with `plus` labels | H1 rejected in almost every sample (a component AUC of about 0.71 for distinct scores) | Wilson upper bound ≥ 0.80, that is at least 70 HOLDS |
  | world `minus` | the plus procedure run with the minus stream's own generator for sample i, then every score replaced by 1 − s, labels unchanged (declared change: the score key; T-a) | H1 never rejected (component AUCs about 0.29) | at most 10 HOLDS and SL(minus, plus) |
  | world `null` | the L scores with `null` labels | H1 rejected at about the t-test's size | at most 10 HOLDS and SL(null, plus) |
  | control `two_components_reversed` | derived from each plus sample: the scores of OR and D replaced by 1 − s | H1 not rejected (macro about (0.71 + 0.29 + 0.29)/3 ≈ 0.43) | at most 10 HOLDS and SL(control, plus) |
  | probes `noise`, `zeros` | Truth_Gate's generic probes | the judge returns FAILS (malformed or degenerate input) | at most 10 HOLDS and SL(probe, plus) |

  **How the streams are paired (T-a, author, 2026-12-07; checked in the Truth_Gate v0.5.1 source).**
  - In an ordinary run, `world:minus` receives its own generator, built from its own stream name and the same sample
    index; so minus sample i is not a copy of plus sample i with the scores reversed.
  - The exception is Truth_Gate's identical-minus check. In stochastic mode it calls the minus generator once more for
    index 0, this time with the generator of `world:plus`. That paired sample serves the identity check only and is
    never counted.
  - `derived_from="plus"` stays in the declaration: it states that minus follows the plus procedure. It does not mean
    a sample-by-sample pairing.
  - The control and the probes, by contrast, work on a copy of the very plus sample i. The outside report
    `one_component_reversed` is derived from the same plus samples too, since it regenerates them with the generator
    of `world:plus`.

  **What the control guarantees (author's methodological note, 2026-12-07).** The control reverses the OR and D scores
  and keeps OC. Under an ideal complementary reversal its macro-AUC is (A_OC + (1 − A_OR) + (1 − A_D)) / 3, which need
  not be below 0.50 in every case. For example, if OC separates very strongly and the other two components sit near the
  boundary, the control can reject H1 as well. The control is therefore not a mathematical check that must fail
  automatically. The value 0.43 in the table is a design expectation. The control's behaviour is tested on fixtures, in
  both a balanced and an OC-dominant scenario. Whether the real control behaves acceptably is decided by Truth_Gate's
  K4 separation.

- **What the rules show, and what they do not:**
  - plus's Wilson upper bound ≥ 0.80 does not show that the rejection probability is at least 0.80; it shows only that
    the data do not sufficiently show it to be below 0.80. It is not presented as "80% power", nor as "almost every
    sample rejected".
  - a Wilson lower bound ≤ 0.05 for the null world does not show that the null stream is calibrated at the nominal 5%;
    it shows only that the bound does not exceed 0.05, so a rejection probability above 5% is not sufficiently shown.
    It is not presented as calibration or type-I error control.
  - the certificate's name states the whole claim, the equal-weight mean of three components over four folds. Its streams test
    less: that the decision follows the direction of the scores at about the right size. The blind review built seven wrong
    judges that pass the same count rules: one that ignores OC, OR or D, one that uses only OR or only D, one that uses only
    fold 0, and one with the critical value 2.045. That the statistic is the right mean is shown by F5 and by the PRR, not by the
    gate.
- **Conditional operating risk of a chance failure (corrected in draft 3; checked by the author).** In v0.5.1 HIGH_RATE
  is a mandatory flag, so 11 or more HOLDS make the certificate NOT_FALSIFIABLE (not merely WEAK). The null world fails
  the gate if it HOLDS in 11 or more of 100
  independent samples. With a constant true rejection probability p of the gate's own null stream, P(X ≥ 11 | X ~
  Binomial(100, p)) is 1.15% at p = 0.05, 2.07% at 0.0546, 2.17% at 0.055, 3.76% at 0.06 and 9.08% at 0.07. p is not
  known: the plasmode's HB rate (0.0546) comes from a different data-generating mechanism and is not the gate's null
  rate. (Draft 2's "a few in a thousand" was wrong. At the 95% levels the author checked, the thresholds would be 9 and
  10 HOLDS and the risks 9.63% and 4.68% at p = 0.0546; Truth_Gate's per-bound level is 0.005.) The same holds for the
  control and the probes. A chance failure blocks the freeze and comes to the author; the gate is never rerun with a
  new seed to get a pass.
- **Outside the certificate, reported only:** `one_component_reversed`, derived from each plus sample with the OC scores
  replaced by 1 − s. Expected: H1 rejected (macro about (0.29 + 0.71 + 0.71)/3 ≈ 0.57), because H1 requires the
  equal-weight mean, not each component, to exceed 0.50 (I-2). It cannot be a Truth_Gate control, since a control must
  fail, and it takes no part in the certificate's pass or fail. Its rejection rate over the same 100 samples is printed.
- **Automatic checks of the certificate (author, 2026-12-06; in the pre-freeze check):** `m_comparisons` = 5,
  `alpha_per_bound` = 0.005, `study.budget.samples` = 100, `study.budget.base_seed` = 20261105, `study.targets.power` =
  0.80, `study.targets.size` = 0.05, `tool_version` = 0.5.1. Added 2026-12-23, after the blind review, so that a certificate of
  another study or an edited body cannot pass: `study.name` is that of `audit/v06/gate/h1_study.py`, `study.module_sha256` is the
  SHA-256 of that file, `mode` = "full", and `body_sha256` equals the hash recomputed with Truth_Gate's own function. Independent tests pin the thresholds with the tag's Wilson
  function: at n = 100 and a = 0.005, upper(69) ≈ 0.7941 < 0.80 ≤ upper(70) ≈ 0.8025, and lower(10) ≈ 0.0460 ≤ 0.05 <
  lower(11) ≈ 0.0525, so a change of parameters cannot pass silently with old thresholds.
- **Pass:** the certificate is FALSIFIABLE with `verify_exit` 0 (100 samples, base seed 20261105, Truth_Gate's default
  and v0.5's). Any other verdict (WEAK, UNTESTED, NOT_FALSIFIABLE, UNDEFINED) fails the gate and blocks the freeze until
  the author decides.
- **The design of part 3b (author's review, 2026-12-07).** The architecture of A49–A55 is accepted. Part 3b is limited
  to the gate's code and tests: no certification run, no freeze, nothing of part 3c. The designer's completions D1–D7
  are accepted with the author's refinements below; D1, D2, D3 and D5 are fixed here before implementation.
  - **D1, the sample's data:**
    - **Keys:** exactly five keys, inserted in the order `score`, `label`, `world`, `fold`, `component`. The order is
      fixed because Truth_Gate's noise probe walks the dictionary in insertion order, and that order decides which
      array receives which random numbers.
    - **Types:** `score` is float64 (the L-arm score); `label` is int8 (0 wrong, 1 correct); `world` is int16 (0–29);
      `fold` is int8 (0–3); `component` is int8 (0 OC, 1 OR, 2 D).
    - **Why all arrays are numeric:** the probes replace every numeric array, so the structure is destroyed as well.
      Noise draws N(0, 1) values and zeros writes float64 zeros; only boolean arrays are treated specially.
  - **D2, the order in which random numbers are used:**
    - **Generators:** every sample of every stream uses its own generator, the one Truth_Gate passes for that stream
      and sample (`world:plus`, `world:minus`, `world:null`, sample i). No global generator is used.
    - **The order of the label draws:** world 0–29; in each world fold 0–3; in each fold OC, then OR, then D; in each
      component the canonical claim order, which is the sorted order of the claims, as in `values.component_aucs`.
    - **One draw per claim:** each claim takes one `rng.random()`. The claim is wrong iff `Fraction(draw) < w(u)`,
      compared exactly, with w(u) = 2/5 · (1 − u) for plus and minus and 3/10 for null.
    - **The repair:** it runs only after every label has been drawn, and its algorithm is normative:

      ```
      for each world-fold-component in canonical order:
          if no wrong label exists:   choose one claim uniformly; set its label to wrong
          elif no correct label exists: choose one claim uniformly; set its label to correct
      ```

      The choice is `rng.integers(n)` over that component-fold's claim list in canonical order. The `if`/`elif` keeps
      a two-claim group from swinging back and forth. Independence from the scores is tested in two ways: a
      distribution test, and an invariance test showing that the chosen claim does not change when the scores change
      and the generator state is the same.
  - **D3, the judge:**
    - **The order of work:** `judge_h1` validates the schema, then calls `confirm.values`, then `confirm.h1.h1_test`,
      and returns its `reject` as a boolean.
    - **What the validation requires:**
      1. the key set is exactly the five keys of D1, with exactly their types;
      2. the arrays are one-dimensional and of equal length;
      3. the set of worlds is exactly 0–29;
      4. every world has the four folds;
      5. every world-fold has all three components;
      6. every component-fold holds at least two claims and, after the repair, both label classes;
      7. scores are finite and in [0, 1], and labels are exactly 0 or 1.
    - **What the judge returns:** an expected structural validation failure returns `False` (FAILS), which is the
      intended result on probe data. An unexpected implementation or computation exception is not turned into
      `False`: it reaches Truth_Gate, which records it as a hard UNDEFINED. On plus, minus and null this makes the
      verdict UNDEFINED through K1, so a programming error is never confused with an ordinary H1 decision. `judge_h1`
      never returns `None`, under any condition.
  - **D4, reversing the scores:** `1 − s` in IEEE double. Reversal keeps the order reversed (s₁ < s₂ implies
    1 − s₁ ≥ 1 − s₂) and keeps scores in [0, 1], but rounding can make two very close scores equal. Tests check these
    three properties separately. It is not claimed that the floating-point AUC always equals the mathematical
    complement exactly.
  - **D5, the stored structures:**
    - **When they are built:** the 30 worlds' structures are built at the first call, with the guard armed. A
      component-fold of fewer than two claims raises an error; Truth_Gate records a generation failure, and the
      certificate cannot pass.
    - **Immutability:** the stored structures are never modified; they are held in immutable containers, with
      read-only arrays. Each generation call creates independent output arrays. Drawing labels never changes the
      outputs of earlier samples held in memory.
    - **Tests:** the same generator state gives the same output, and the stored scores, groups and canonical order
      are unchanged after many samples.
  - **D6, `GATE_TOOL.json`:**
    - **What it records:** the kapi-oss commit and the tag's commit; the certificate's verdict, body hash, flags and
      verify exit status; the SHA-256 of every file in `audit/` and `tesaron/`; and the outside report.
    - **The outside report:** it is an additional reporting decision, recorded as the reversed component (OC), the
      number of samples (100), the number of H1 rejections, and the statement that the branch is outside the
      certificate. It never changes the certificate's verdict.
    - **The file hashes:** they come from the existing definition `audit.prefreeze_check.gate_file_hashes`. That
      definition leaves out `GATE_TOOL.json`, quick certificates and caches, so no self-referential hash is produced.
  - **D7, the version lock (corrected 2026-12-07, author's option (a); §10):** both guarantees are required:
    1. the frozen check: `truth_gate/`, `kapi/` and `protocol/` identical to the tag and clean;
    2. the tag's identity, by three normative checks in the kapi-oss checkout, each compared exactly:
       - `git cat-file -t refs/tags/v0.5.1` prints `tag` (a lightweight tag is refused);
       - `git rev-parse --verify refs/tags/v0.5.1` prints `f45d5c6078e93f895f2488497ede110f5b506709`, the tag object;
       - `git rev-parse --verify "refs/tags/v0.5.1^{commit}"` prints `0aed4249f9023a449ee7efc86d17c090777f5eac`, the
         peeled commit.

       If any of the three fails, the lock stays closed. The two SHAs protect different things. The commit check alone
       would accept a tag created again on the same commit. The tag object's SHA identifies the tag's content and target,
       and so the frozen v0.5.1 release itself. The peeled commit pins the source version explicitly. The correct
       v0.5.1 matches both and is accepted. A tag re-created on the same commit matches only the commit and is refused.
       A tag moved to another commit matches neither and is refused. D7 as written before this correction compared the
       peeled commit with the tag object's SHA, so it would have refused a correct checkout.
  - **The structural dry run before the certificate (question 1, option (a)).** The dry run tests the import and
    generation behaviour of the real study path, and produces no H1 result. It does not use Truth_Gate's certification
    path (`run_gate`), which loads the study, evaluates the criteria and runs the evaluation twice. Its scope:
    1. check the version lock;
    2. load the study under the leak guard;
    3. generate one plus sample;
    4. build one minus, null, control, noise and zeros sample each;
    5. check Truth_Gate's general data contract (`dict[str, ndarray]`);
    6. generate the paired minus sample of the identity check and check it as well;
    7. never call `Criterion.fn`, `judge_h1`, `confirm.values` or `h1_test`.

    The noise and zeros samples are not expected to pass the H1-specific validation of D3, and must not. The dry run
    checks only the general sample form; the domain validation is tested on fixtures. The dry run produces no HOLDS,
    no FAILS and no H1 decision, writes no certificate and no `GATE_TOOL.json`, and runs in a fresh Python process, so
    that the `sys.modules` check of A50 is not affected by modules loaded by earlier tests. A quick run of 20 samples is
    not used: no H1 result is needed before the repairs of the blind review.
  - **A54's place (question 3, option (a)):** the version lock and the checks of the certificate and `GATE_TOOL.json`
    fields are written and tested in part 3b in `audit/v06/gate/lock.py`. In part 3c, `audit/v06/prefreeze_check.py`
    calls them. `lock.py` must not depend on `audit/v06/prefreeze_check.py`, so no cycle arises. The frozen v0.2
    function `audit.prefreeze_check.gate_file_hashes` is a different module.
  - **The P1 scope (question 4, option (a)):** `audit/v06/gate/` enters the closure scan of the validation path and
    the frozen-dependency register. The scan covers every runtime dependency reachable from `h1_study.py` and
    `certify.py`: the development path, the frozen encoder, the confirm modules, the helpers that build the world
    structures, and the judge. Nowhere in this chain may `seal`, `sealed_labels`, `sealed_eligibility`, `runner` or
    the plasmode be reached. `truth_gate`, outside the repository, is covered by the version lock instead. The
    register thus becomes the gate's real dependency boundary, not only a file list.
  - **Completions of the implementation specification (designer; accepted by the author, 2026-12-07).** Where the
    author's sample specification and this text differed, this text was followed:
    - **Both label classes:** D3 item 6 keeps "both label classes after the repair".
    - **Key order:** the judge does not check the insertion order of the keys (D3 item 1 is the key set and the types).
      The order is a property of the generator and is tested on the output of every stream: plus, minus, null, the
      control and the outside branch. An order check in the judge could make a control FAIL for its structure rather
      than by H1, and so pass it by construction.
    - **The dry run:** it keeps the seven steps above, the lock first, in a fresh process. It is coded and tested on
      fixtures in part 3b. Its run on the 30 real development worlds needs a separate approval.
    - **"runner":** the word covers both `audit.v06.confirm.runner` and the frozen `audit.v05.runner` package. The gate
      therefore does not import `audit.v06.confirm.attempts`, whose closure reaches `audit.v05.runner` through
      `audit.v06.confirm.t2`.
    - **The canonical functions:** the gate uses the existing canonical functions: `audit.v06.seeds.dev_seeds`,
      `audit.v05.worlds.generate_world_v05`, `tesaron.encoder.Context.from_world`, `audit.v06.drawing.encode_at`,
      `audit.v05.worlds.check_valid_v05`, `audit.v06.outer.inputs_of`, and
      `audit.v06.confirm.pipeline.build_world_record` with `true_support` None. Their semantics are not rewritten or
      imitated (author's safeguard 2).
    - **One implementation of the world path (author, 2026-12-07, option 2(a)):**
      - **What moves:** the new module `audit/v06/confirm/worldpath.py` holds the only implementation of `_generate`,
        `_encode` (with the ω = 1.00 scope check) and `EncodingScopeError`.
      - **Old names:** `audit/v06/confirm/attempts.py` keeps the names `_generate`, `_encode` and
        `EncodingScopeError`, but defines nothing of its own: it re-exports the canonical objects. The refactor is
        mechanical. The old interface keeps its behaviour. 3a's commits are not amended; the refactor is a new working-tree
        change.
      - **The gate:** it takes these objects from `worldpath.py`.
      - **What `worldpath.py` may import:** it imports neither `attempts.py` nor a gate module, so no cycle can arise.
        It reads no correctness label, no reliability result and no sealed data. It goes on using `generate_world_v05`,
        `Context.from_world` and `encode_at`. The scope check and `EncodingScopeError` are implemented there only.
      - **The test:** equal results are not enough. A test shows that `attempts._generate`, `attempts._encode` and
        `attempts.EncodingScopeError` are the same objects (`is`) as the canonical ones in `worldpath.py`, and that the
        gate uses those same objects. This keeps a second implementation from coming back by accident.
      - **Why:** keeping one implementation is a stronger architectural guarantee than tying two implementations
        together with equivalence tests forever. Duplicated code in the validation chain can become a source of
        methodological ambiguity over time.
    - **The access module:** `audit.v06.confirm.access`, which the closure reaches through `confirm.arms` and which
      itself imports `confirm.chain`, stays in the closure. It holds the reader functions only and reads no truth. A
      test must show that the gate never builds or requests a truth access and never reaches truth data.
    - **The driver's imports:** `certify.py` does not import the frozen v0.2 driver `audit.gate.certify`, which would
      bring 58 v0.2 modules into the closure. It imports `truth_gate` the same way: installed, else `TRUTH_GATE_DIR`,
      else the kapi-oss checkout.
    - **The authorised file boundary (author, 2026-12-07):** `audit/v06/gate/` (new gate code), `tests/test_v06_gate_*`
      (new gate tests), `audit/v06/confirm/frozen_register.py` and `tests/test_v06_confirm_boundary.py` (the P1
      register and its boundary tests), `audit/v06/confirm/worldpath.py` (the shared module) and
      `audit/v06/confirm/attempts.py` (the mechanical refactor). No other file changes.
      - `attempts.py` is not in the v0.2, v0.3 or v0.5 freeze manifests; it is checked again before it is changed, and a
        frozen file stops the work.
      - The approval does not lift the ban on frozen files.
      - The coder does not edit this document.
    - **The size of the closure:** the designer's scan before implementation found 109 modules. The implementation
      report records the observed closure as a result. The acceptance criterion is not this number, but that the
      real import closure agrees with the register and contains no forbidden module (author's safeguard 1).
- **Zero variance in the gate:** the rule of §3.2 applies through the same H1 function; the random labels give finite t
  in practice, and the degenerate paths are covered by F7 and the test function's unit tests.
- **The driver** as in v0.5 (`certify`, `--verify`), from the `kapi-oss` checkout at `v0.5.1`. GATE_TOOL.json records
  the output, the kapi-oss commit and the SHA-256 of every file in `audit/` and `tesaron/`; the gate is certified on the
  code tree after the blind review's repairs (§8), never on an earlier tree.

## 7. Worlds, N and tolerances

| Item | Value | Why |
|---|---|---|
| Worlds | S-13 at m = 4 (q_true 0.75, q_false 0.03), ω = 1.00 | D4; the density review (PLAN §5) |
| World validity | v0.3's check (PCM usable, \|H\| ≥ 10) | as v0.5 |
| Folds | F = 4, atom-cluster, balanced in relation atoms | the F study's rule (smallest F meeting the training rule); R1-10 |
| Eligibility | each of OC, OR, D with ≥ 1 correct and ≥ 1 wrong claim in all four evaluation folds | D2.4, R1-17 |
| N | 30 eligible worlds, the first 30 in draw order | D5.3 as revised after plasmode run 3: the H1-only requirement |
| M (attempts) | 64 = ⌈2 · 30 / 0.94337⌉ | D5.4; p_L = 0.94337, the one-sided Wilson lower bound at level 1 − 0.05/7 of 100 of 100 development raw draws eligible (generation ∧ validity ∧ eligibility, the same event as the attempt) |
| What counts against M | every draw: a generation failure, a validity rejection, an ineligible world | R1-10 |
| Test level | one-sided α = 0.05, exact t₀.₉₅,₂₉ | D2.5 |
| Power criterion (design) | one-sided 95% Wilson lower bound of P(R1) ≥ 0.80 at N and at every larger grid N | R1-10; met from N = 30 (P(R1) = 1.000, bound 0.9986) in the H1-only plasmode scenario at the smallest effect AUC 0.556; 30 is also the smallest N of the grid (30, 35, …, 300), so the criterion did not choose it. The test reacts to far smaller means: with an SD of 0.05 between the worlds a mean of 0.516 is supported |
| Bootstrap | B = 10,000, world-level, percentile | R1-10 |
| Seeds | see below | R1-10, salt decision |
| Versions | Python 3.14.2, NumPy 2.4.1 | the runner refuses others and records the platform and a canonical hash of each world and encoding |

**Binomial diagnostics of M (R1-14):** P(Binomial(64, p) ≥ 30) = 1.000 at p̂ = 1 and at p_L, 0.567 at p_L/2; the
critical rate p* = 0.563 (P = 0.95, exact binomial, bisection), p*/p_L = 0.597. M does not change, and no threshold is
derived from these numbers. The binomial model assumes independent attempts with a common eligibility probability.

**Seeds (R1-10 row 8 and the salt decision).**
- **Development history (no confirmatory seed may repeat one):** v0.3's and v0.5's development seeds (930000 upward,
  encoder + 10000), v0.5's density study (850000 and 860000 upward), v0.4's pre-study (980000 and 980500 upward), the
  v0.6 development modules (700000–759999: worlds 700000 + i, encoders 710000 + i, splits 720000 + i, the reserved
  permutation range 730000 + i, the structural test vectors 740000 + i, the report halves 750000 + i), the plasmode
  runs (calibration 760000 + i, power 770000 + i, experiments 780000), and the real seeds of v0.3 and v0.5 (range
  1,000,000 to 1,000,999,999). The complete list, compiled from the code before the freeze, is in §10 (2026-12-24); every one of
  its seeds lies below 1,001,000,000.
- **Confirmatory derivation (frozen before the salt is drawn; designer's text of draft 3):**
  - **Inputs.** core = the value of the field `core_sha256` in `prereg/v06/FREEZE_v0.6.json`, 64 lower-case hex
    characters, as written by `audit/freeze.py` (the SHA-256 of the sorted "path:hash" lines of the manifest's file
    table). salt = the 64-character lower-case hex text stored in `run/v06/SALT.json`. role ∈ {"world", "encoding",
    "split", "bootstrap"}. i = the index, a non-negative integer written in decimal without leading zeros.
  - **The role-index pairs (1,473 in all; the `perm` role added by the author, 2026-12-07, 2b-1 (a)):**

    | Role | Indices | Count | Used for |
    |---|---|---|---|
    | world | 0–63 | 64 | the world of attempt i |
    | encoding | 0–63 | 64 | the encoder context of attempt i |
    | split | 0–63 | 64 | the fold split of attempt i |
    | bootstrap | 0 | 1 | the single bootstrap stream |
    | perm | 20 i + p, i = 0–63, p = 0–19 | 1,280 | permutation p of T-2-S for attempt i (§3.3) |

    64 attempts × 3 per-attempt roles + 1 bootstrap stream = 193, then 64 attempts × 20 T-2-S permutations = 1,280:
    1,473 in all. All 1,473 are derived before the first attempt, whether or not every attempt is used. i is the raw
    attempt index, never the rank of a selected eligible world: a failed, rejected or ineligible attempt uses up its
    20 `perm` indices as well.
  - **Formula.** For a pair (role, i) and a suffix counter k ≥ 0: text = f"{core}|{salt}|{role}|{i}" if k = 0, and
    f"{core}|{salt}|{role}|{i}|{k}" if k ≥ 1; digest = SHA-256 of the UTF-8 bytes of text; h = the first 8 bytes of
    digest read as an unsigned big-endian integer; seed = 2,000,000,000 + (h mod 1,000,000,000). The range is
    2,000,000,000 to 2,999,999,999: disjoint by construction from every listed range (all development seeds are below
    1,000,000; v0.3's and v0.5's real seeds lie in 1,000,000 to 1,000,999,999) and below 2³².
  - **Uniqueness, one fixed order.** The pairs are processed in the order world 0, 1, …, 63; encoding 0, …, 63; split
    0, …, 63; bootstrap 0; then perm 0, 1, …, 1279 (after the first 193 pairs, so their seeds are unchanged). For each pair, k starts at 0; while the resulting seed equals a seed already accepted for an
    earlier pair, k increases by 1 and the seed is derived again; the first seed not yet accepted is accepted. A
    re-derived seed that again collides continues the same loop. Afterwards all 1,473 accepted seeds are checked to be
    pairwise distinct. The runner records every seed and its k. A failure of the check is an invalid run (§4); it is
    never a reason to draw a new salt.
  - What is guaranteed is a fixed derivation rule and distinct integer seeds; distinct seeds do not make the PRNG
    streams mathematically independent, and no such claim is made.
  - **Use of each role (one path each):** "world" → `audit.v05.worlds.generate_world_v05(seed, 4)`; "encoding" →
    `Context.from_world(world, seed)` followed by `audit.v06.drawing.encode_at(world, ctx, 1.0)` (together the path of
    `build_v05` with ω = 1); "split" → `numpy.random.Generator(numpy.random.PCG64(seed)).permutation(n)` inside
    `audit.v06.folds.split_relation_atoms_balanced`, n the number of relation atoms of the vocabulary; "bootstrap" → one
    call `numpy.random.Generator(numpy.random.PCG64(seed)).integers(0, N, size=(10000, N))`, row b being resample b;
    "perm" → the frozen v0.5 permutation function of `audit/v05/runner/variants.py`, unchanged, called with a seeder
    `sd("perm", 20 i + p)` that returns the seed of that pair from this table (PCG64, `permutation(8)`, v0.5's
    mapping); it is not a separate seed mechanism, and the seeder refuses any other role or index.
  - **The salt's two uses are distinct:** the integrity digest of §8 step 10 is the SHA-256 of the decoded 32 bytes; the
    seed derivation uses the 64-character lower-case hex text.
  - The 16 within-pair permutations need no seed.
  - **Tests (author, 2026-12-06):** the exact UTF-8 pre-image of SHA-256 is fixed character by character and tested
    with known inputs: the 64 hex characters of core, "|", the 64 hex characters of salt, "|", the role name, "|", the
    decimal index, and for k ≥ 1 "|" and the decimal k, with no other characters (no spaces, no newline, lower-case
    hex). core is the `core_sha256` of the frozen manifest, which represents the frozen file set before the salt
    exists; `run/v06/SALT.json` is outside the manifest. A test computes known seeds from fixed test values of core and
    salt and checks the formula, the byte order, the modulo, the offset and the collision loop.

**Power and the boundary (plasmode run 3, open outputs).** N_H1 = 30; the H1 boundary HB rejected at 0.0555 at N = 30
(§2, §4 block 8). N may be raised before the freeze, never after.

## 8. Run plan

1. ~~The plan, the development tools, the density review, the F study, the plasmode runs 1–3, the design decisions~~
   (`prereg/v06/PLAN_v0.6_A7b.md`, up to `3841efc`).
2. **This draft and the author's methodological review** (PLAN §8, step 2). Ambiguities are resolved in the text, never
   left to the code.
3. **The text–code mapping table:** for every normative item of this file, the function, inputs, outputs and the
   verification test; entered in an appendix of this file before coding.
4. **The confirmatory runner,** implemented by `kodlayici` from the approved text (new code only in `audit/v06/` and
   `tests/test_v06_*`); the truth-free contested-atom counts at F = 4 on the development worlds are computed and recorded
   (part 3c-1: `audit/v06/devcounts.py`, draws 0–99 at ω = 1.00, recorded in `prereg/v06/DEV_COUNTS_F4.json`; §9).
   If the code shows that the text is ambiguous or wrong, the text is corrected first, with the author's decision.
5. **Smoke test** on development worlds (700000 upward), `run_v06 dev` (A57): F1–F4, the structural definedness (OC, OR
   and D not empty in every evaluation fold) and the timing. No real correctness is computed: the development mode has no
   code path to the truth. It therefore shows neither the eligibility status nor whether an analysis that needs labels is
   defined. For these two the evidence before the freeze is the pair of synthetic rehearsals of part 3c-2 (§9, C), made with
   the same code of the attempts, the analysis and the report. What they do not show is listed there; a decision that does
   not occur in them is covered by the unit tests only. After a later change of this code the rule C3 of §9 applies to them
   (author, 2026-12-23, (a)).
6. **Blind review** of text and code together in the Independent session (author's sequence). A real protocol problem it
   finds is corrected first in this text, with the author's decision, and the code is then updated to the corrected
   text; the code's current behaviour never defines the protocol retroactively. The suite and the smoke test are run
   again after the repairs; a second review if the author or the first review asks for it.
7. **Gate certificate** (§6.3), on the code tree after the review's repairs; a later code change requires a new
   certificate. Prerequisite (author, 2026-12-21): part 3c-2 accepted, with its end-to-end synthetic rehearsal in C
   successful (§6.1). The rehearsal must still stand for the code of this step (§9, part 3c-2, C, "A later change of the
   code"). This pre-run qualification is not the run-specific PRR of step 13.
8. **Just before the freeze:** this file's status line becomes the frozen status line (as v0.5); `certify --verify`;
   the full test suite on the tree to be frozen, with the certificate and `PROVENANCE_v0.6.json` in place (every test must hold
   in this state and after the freeze too; 2026-12-23), the rehearsal of the freeze path among them (below); one read-only call
   of the chain check's `remote_snapshot` on the public repository, from a clone, since the inventory of its real refs has never
   been read by this code; the pre-freeze check (GATE_TOOL hashes, the Truth_Gate version lock and
   the certificate fields of §6.3, tracked files, status lines,
   reproduction of every truth-free development JSON in `prereg/v06/` apart from timing fields, except the void file and
   the pinned file, the v0.2, v0.3 and v0.5 manifests still verifying). The details of part 3c-1 are in §9: the four
   classification lists, with the void file that cannot be reproduced and the pinned file whose producing state was
   never committed (author, 2026-12-21), each fixed by its SHA-256 instead and never reproduced, and the full ignored
   paths.
   - **The rehearsal of the freeze path (2026-12-23, after the blind review).** `tests/test_v06_freeze_path.py` walks steps 9 and
     10 with real git in a temporary copy, with a local bare repository as the public one and a test salt: the manifest, the
     freeze record, the freeze commit, the clone check, the addendum, the salt commit and every pre-run check up to the start,
     where it stops. It also shows the refusals: a record with a second commit, a file added after the freeze, another URL. It
     generates no world and reads no label.
9. **The author's approval, then the freeze:** the manifest written and verified with coverage; the freeze record
   outside the manifest; committed, verified in a fresh clone, pushed with the author's OK; exactly one commit ever
   touches the manifest. Prerequisite, as for step 7: part 3c-2 accepted, with its rehearsal in C successful (§6.1) and
   still standing for the code of this step (§9, part 3c-2, C).
   - **The freeze record (2026-12-23, after the blind review)** is part of the freeze commit. It holds the core hash, the
     author's approval and, for each check of step 8, the command, its exit status and its last line. A commit cannot hold its
     own id, so the id and the date of the freeze commit come with the salt addendum (step 10), the only later change of this
     file. No commit of its own is made for them: the chain check would refuse it, and then the run. `clone_verify` checks that
     the record stands in the given commit with the core hash of the manifest and without an addendum, and that this commit is the
     one that touches the manifest.
   - **The documents of steps 9 and 10 are made from forms (2026-12-23, after the narrow check).** The freeze record, the digest
     addendum and the salt record are filled from forms that are fixed and rehearsed before the freeze. Scripts outside the manifest
     check them:
     1. The freeze commit, before its push: the list of evidence (§9) is in it, and the checks of step 8 stand in the record, each with
        exit status 0. No line of the record begins with one of the three row labels of the addendum, and the addendum's heading stands
        nowhere in it; `test` would refuse both, after the salt was drawn.
     2. The draw: before a random byte is asked for, the script of the Independent session has reserved its files and has checked on the
        public repository that `main` is the freeze commit, that the core hash is that of its manifest, and that its date lies before
        the time of the session's own clock. It prints only the digest.
     3. The addendum commit, before its push: it is the only commit since the freeze and changes only the freeze record, and its digest
        is the one that the Independent session sent. A local commit that fails is made again.
     4. The salt record, before the salt commit: bytes in the canonical form of step 10.7, with LF. With CRLF, git would store other
        bytes than those that were hashed, and `reproduce` would refuse every fresh clone. After this commit the chain check and the
        salt pre-check are called once by themselves, before `test`.
     The frozen code makes its own checks as before.
   - **Before the freeze these also hold (2026-12-23):** the public test service passes on Windows and on Linux in the pinned
     environment; the Independent session has rehearsed the draw script on a test repository.
10. **The salt (author's decision, 2026-12-06):**
    > Post-freeze salt generation. The v0.6 confirmatory seed procedure follows the v0.5 post-freeze procedure.
    > 1. The complete protocol and implementation are frozen in a public commit before salt generation.
    > 2. An independent session generates a single 32-byte cryptographically random salt using secrets.token_hex(32),
    >    only after the freeze commit is publicly available.
    > 3. The salt is recorded in run/v06/SALT.json and retained as a read-only, append-only run artifact. No redraw or
    >    seed selection is permitted.
    > 4. The SHA-256 digest of the decoded 32 salt bytes is recorded in an append-only addendum to the freeze record.
    >    The original freeze commit is not amended.
    > 5. Role-specific random streams (world, encoding, split, bootstrap) are derived deterministically using the
    >    prespecified, frozen role-derivation procedure.
    > 6. The salt and its digest are retained to permit independent verification and exact reproduction after
    >    confirmatory generation.
    >
    > No pre-freeze salt commitment is required. The salt does not exist until after public protocol freezing, so no
    > design participant can use it to generate or inspect confirmatory worlds before the design is frozen. Any
    > operational failure must not trigger a new salt draw. A new confirmatory generation with a different salt
    > requires a documented protocol revision, independent review, and a new freeze decision.

    (The decision names four roles. The fifth, `perm`, came with 2b-1 on 2026-12-07; §7 is the full list.)
    - **The public repository (2026-12-23, after the blind review)** is `https://github.com/Mukanto/Tesaron.git`. "Public" in this
      section means this address. The effective URL of the remote `origin` (`git ls-remote --get-url origin`) must be exactly
      this text (CHAIN_REMOTE_URL); a remote of another address cannot stand for it. The chain check's event in the run log
      records HEAD, the public `main` and the number of public refs that it saw.
    - The digest is `hashlib.sha256(bytes.fromhex(salt_hex)).hexdigest()`. The seed-derivation algorithm, the role
      names, the indexing, the byte encoding and the conversion to the PRNG are frozen before the salt is drawn.
    - The Independent session confirms that the freeze commit is on the public repository before it draws.
    - **The freeze-record addendum (author, U1, Q14):** the freeze record is `prereg/v06/FREEZE_RECORD.md` (outside
      the manifest, as v0.5's). The addendum is a section headed exactly "## Salt drawn (addendum)", appended in exactly
      one later commit, with exactly one row `| Salt digest (SHA-256 of the decoded 32 bytes) | `<64 hex>` |` inside that
      section, and (2026-12-23) exactly one row each `| Freeze commit | `<40 hex>` |` and `| Freeze commit date | `<ISO 8601>` |`
      with the id of the commit that touches the manifest and its committer date (`git show -s --format=%cI`). Checks: the
      section and the rows each occur exactly once (zero or more than one is invalid), and the rows
      lie inside the section; the id and the date are those of the freeze commit; the digest is 64 lower-case hex characters; it equals the SHA-256 of the 32 bytes decoded
      from the salt; exactly one commit changes FREEZE_RECORD.md after the freeze commit; the file's content at the
      freeze commit is a byte-for-byte prefix of the current file (compared on the raw bytes, with no normalization of
      line endings or Markdown); the freeze commit is never amended or rebased.
    - **`run/v06/SALT.json`, the schema (author, U2, Q13):** exactly these ten fields, v0.5's names:

      | Field | Type and meaning |
      |---|---|
      | `salt` | 64 lower-case hex characters, the 32 raw bytes drawn |
      | `freeze_commit` | the full 40-character lower-case hex commit id of the freeze commit (the single commit touching the manifest) |
      | `core_sha256` | 64 lower-case hex characters, equal to the manifest's `core_sha256` |
      | `drawn_by` | text naming the Independent session and its task id: it contains "Independent" and matches `\btask\s+[A-Za-z0-9_.-]+`, for example "Independent session, task tesaron_v06_salt" (a colon, a capital T or back quotes are refused) |
      | `drawn_utc` | ISO 8601 UTC time stamp of the draw |
      | `method` | exactly "python secrets.token_hex(32)" |
      | `remote_main_seen_before_draw` | the full 40-character lower-case hex commit id of the public `main` seen with `git ls-remote` before the draw (Q11; a commit id, not a boolean: draft 3's "true" was the designer's error) |
      | `remote_main_seen_utc` | ISO 8601 UTC time stamp at which that commit id was queried |
      | `independent_record_sha256` | 64 lower-case hex characters, the SHA-256 of `run/v06/SALT_RECORD.json` (the Independent session's read-only record, copied into the repository; designer's completion accepted by the author) |
      | `freeze_commit_is_ancestor` | a boolean, never trusted as stored: recomputed from the git history and compared |

      - **Checks (a pre-check before the test, A3b):** each field has its type; the repository's object format is
        SHA-1 (`git rev-parse --show-object-format` = sha1); `core_sha256` equals the manifest's; the freeze commit is
        the commit `remote_main_seen_before_draw` or one of its ancestors (`git merge-base --is-ancestor
        <freeze_commit> <remote_main_seen_before_draw>` succeeds), and `freeze_commit_is_ancestor` equals that
        recomputed result; `remote_main_seen_utc` is earlier than `drawn_utc`, and `drawn_utc` is later than the
        freeze commit's commit time; `method` is the exact string; `drawn_by` names the Independent session and its
        task id; `independent_record_sha256` equals the SHA-256 of the record file's bytes. A failure is a salt or
        run-validity failure (invalid run); no new salt is ever drawn.
      - **The record and SALT.json, field by field:** the record (v0.5's schema) holds `salt`, `freeze_commit`,
        `core_sha256`, `drawn_by`, `drawn_utc`, `method`, `remote_main_seen`, `remote_main_seen_utc` and
        `freeze_commit_is_ancestor`. The shared fields `salt`, `freeze_commit`, `core_sha256`, `drawn_by`, `drawn_utc`,
        `method`, `remote_main_seen_utc` and `freeze_commit_is_ancestor` must be identical in both files, and the
        record's `remote_main_seen` must equal SALT.json's `remote_main_seen_before_draw`. The comparison uses this
        list, never whatever keys happen to share a name. Values are compared recursively and type-exactly (author,
        N1): the types must be identical (a boolean never equals an integer, so `true` ≠ `1`; an integer never equals
        a float), objects need the same keys and arrays the same length, element by element.
      - **Confidentiality (author, Q13):** the raw salt is in `run/v06/SALT.json` (and the record); the public freeze
        record's addendum holds only the digest. The raw salt is not published before the confirmatory results are
        locked, since anyone could otherwise derive the seeds in advance; it is published after the run, for
        independent reproduction. (The order of commits and pushes stands below in this
        step.)
    - **The truth boundary of the confirmatory run (author, U3):** the reference labels and the true reliabilities are
      not files; they are the generated world's truth and parameters, reachable only through
      `audit.v06.sealed_labels.SealedLabels` and `tesaron.degrees.support_degrees_from_world`. **Seal and frozen encoder
      (author, 2026-12-06, the designer's correction approved):** The `seal.py` module is the sole reader of the sealed
      reference labels and true reliabilities. This is distinct from the frozen encoder's use of generating parameters:
      `Context.from_world` invokes `support_degrees_from_world` and places the world's generating reliabilities in the
      encoder context as support degrees, as in v0.5. The frozen encoder uses them only for the relation units of the
      shared encoding, which the v0.6 path never uses, since relation units are rebuilt from each arm's support.
      `Context.from_world` also sets the PCM's initial centers and η from the world's parameters (SPEC §4, revision
      S-2), which the shared class units use by design. This encoder-side use is permitted, but the resulting
      `ctx.support` field must not be consumed by the v0.6 estimator, feature, scoring, or evaluation path. The frozen
      v0.3 evaluator functions containing direct reads of `world.params.source_reliabilities` are not part of the v0.6
      execution path and must not be called during confirmatory validation. All such legacy accesses are enumerated
      in the frozen-dependency exception register and checked against their pinned file hashes. Only
      `audit/v06/confirm/runner.py` imports `seal.py`. `seal.py`
      runs the chain check and the SALT pre-check itself before any read and never trusts a value passed by its caller
      (no `chain_valid=True` argument); if a check fails, nothing is read. The development runner, the gate,
      `audit/v06/indep/`, `audit/v06/f3/` and every other module cannot import `seal.py`. A static scan forbids the
      import of `seal.py` outside `runner.py`, and the attributes and names that reach a world's truth or parameters
      (the attributes `truth`, `base_facts`, `support`, `true_atoms`, `base_classes`, `source_reliabilities`,
      `outliers`, `overlaps` and the name `support_degrees_from_world`, Q12) outside `sealed_labels.py` and `seal.py`;
      **the restriction on world-parameter access applies to the v0.6 validation path (author, P1 (b), 2026-12-06):**
      `audit/v06/confirm/`, `audit/v06/indep/` and their transitive imports (126 modules at the phase-1 closure, 81 of
      them frozen code outside `audit/v06`). Within this path the only permitted access to `world.params` is
      `world.params.n_sources` in `audit/v06/outer.py` (the structural number of sources). Every other `params` access in
      the path, frozen files included, must be listed in the frozen-dependency exception register, which names for each
      access its file and module, its function or class, the field read or the function called, its class (structural,
      encoder context or legacy v0.3 evaluator) and the file's pinned hash from the freeze manifest. The scan covers the
      whole closure, so a new or unlisted access fails even in a frozen file; the register is narrow, not a general allow
      list. The legacy v0.3 evaluator functions in the register must not be called in a v0.6 run (a runtime call
      monitor); changing the support degrees of the context made by `Context.from_world` must leave the class units, the
      S-12 estimates and every arm's scores unchanged (a runtime test). The restriction does not apply to the separately
      frozen plasmode implementation under `audit/v06/plasmode/`, whose `FrozenParams.params` fields belong to its own
      calibration objects; plasmode modules must not be imported by the validation path (static and runtime checks)
      (the development sealed runners `sealed_eligibility` and `plasmode.pool` keep their development exception for
      `SealedLabels`); a runtime test shows that `seal.py` reads nothing when the chain check fails. Development tests use
      synthetic label and reliability fixtures.
    - **The publication order of the salt (author, 2026-12-06; steps 2 and 3 changed 2026-12-23, K2 (a)).** The digest is public
      before the run and before the designer gets the raw salt; the raw salt
      stays private until the run's output is fixed. This keeps the salt decision: the salt is not committed before
      the freeze (no pre-freeze commitment); it is drawn after the freeze and bound by a public commitment before the
      run (a post-draw commitment).
      1. The freeze commit is published: the PREREG, the code and the manifest are frozen and the freeze commit is on
         `origin/main`.
      2. The Independent session draws the single salt (32 cryptographically random bytes), records the time, the
         method, its task id and the public `main` commit id seen before the draw, and keeps the raw salt and its record in its
         own task folder. It gives the designer only the SHA-256 of the decoded 32 bytes. No new salt is ever drawn.
      3. The digest addendum (this SHA-256, with the freeze commit's id and date) is added to `FREEZE_RECORD.md` in its own commit
         and pushed to the public `main`; the freeze commit is not changed. **The release:** the Independent session then reads
         the public repository itself, at the address above. It checks that `main` holds the freeze commit and that the
         addendum's digest is that of its salt, records the commit id and the time, and only then gives the raw salt with its
         record to the designer privately. The record of the release is published with the post-run audit.
      4. `run/v06/SALT.json` and `run/v06/SALT_RECORD.json` are committed in one local commit built on the addendum
         commit, and not pushed to any public remote.
      5. **The pre-run checks (author's safeguard A),** after a fresh `git fetch` of the public remote: the salt commit
         is the local HEAD in `test`, and an ancestor of it (or equal to it) in `reproduce`; the addendum commit is an ancestor of the salt commit; the
         freeze and addendum commits are contained in the current `origin/main`; the salt commit is reachable from none
         of the public remote's refs, branches, tags and pull-request refs alike; the working tree is clean, ignored
         paths included (author, N2; extended on 2026-12-07, see "Ignored paths" below). **The public refs are checked in this order (author, Q18, 2026-12-06):**
         1. `git ls-remote --refs <remote>` gives the first inventory (ref names and object ids). The check decides
            which public refs exist from this inventory only, never from the local copies.
         2. Every advertised ref is fetched into a separate local namespace (`refs/audit-v06/remote/`), emptied before
            the fetch.
         3. Each local copy must equal the advertised object id, and `origin/main` must equal the advertised
            `refs/heads/main`.
         4. Each ref is peeled to its commit (an annotated tag is peeled, never compared as a tag object). In mode
            `test`, `git merge-base --is-ancestor <salt commit> <commit>` must fail for every ref; in mode `reproduce`
            the salt commit must be an ancestor of the verified `main`.
         5. After the fetch the inventory is listed again; if it differs from the first inventory, the check fails.
         6. A ref that cannot be fetched, resolved or compared fails the check, and the run does not start.

         Pull-request refs (`refs/pull/*/head`, `refs/pull/*/merge`) are checked like every other ref: a rule against
         opening pull requests would not be sustainable, and ignoring existing refs would leave the confidentiality
         check incomplete.

         **Ignored paths (author, 2026-12-07; N2 option (a) with a narrowed exemption list).** The clean-tree check is
         not only about the files git tracks: it must also show that no hidden input is present that the confirmatory
         run could use. For example, a compiled file whose source is missing or has changed can escape git's ordinary
         clean-tree check. The author's normative text:
         > The pre-run repository-state audit must include ignored paths. Only the exact run-log file is exempt from
         > rejection. Existing `__pycache__` contents and all other ignored paths must be absent before the
         > confirmatory process starts. Unexpected ignored paths constitute a pre-run validation failure and may be
         > cleaned before repeating the pre-run checks with the same freeze and salt.
         - **The command:** `git status --porcelain=v1 -z --ignored=traditional --untracked-files=all`.
           - With `traditional` and `--untracked-files=all`, git lists the files inside ignored directories one by one.
             `matching` could show a matching directory without its contents.
           - `-z` keeps paths with spaces or line ends parseable.
           - The output must be empty apart from at most one entry, the ignored run log `!! run/v06/RUN_LOG.jsonl`
             (3a-1). Every other entry fails the check: a modified, staged, untracked or ignored path, including
             `__pycache__` contents, `.venv/`, `build/` and `run_dev/`. Whether git ignores a path through
             `.gitignore`, `.git/info/exclude` or `core.excludesFile` makes no difference.
         - **Bytecode:** existing `__pycache__` contents are removed before the run, and the pre-run checks are then
           repeated. The confirmatory process starts with bytecode writing disabled (`py -B`, or the equivalent
           `PYTHONDONTWRITEBYTECODE`). No compiled file left before the start can become an input, and none is written
           during the run.

           *Designer's completion:* the pre-run checks require `sys.dont_write_bytecode is True` and
           `sys.pycache_prefix is None`, since a cache prefix would read compiled files from outside the repository. A
           failure is a pre-run failure.

           **Made exact by the author (2026-12-07):** `-B` does not stop existing bytecode files from being read; it
           only stops new `.pyc` files from being written. The condition is `is None`, not "empty": an empty string is
           not `None`. While `pycache_prefix` is not `None`, compiled files can be read from and written to the
           alternative cache directory. The security chain is therefore, in this order:
           1. remove existing `__pycache__` contents;
           2. run the ignored-path check;
           3. start Python with `-B`;
           4. verify `sys.dont_write_bytecode` and `sys.pycache_prefix`;
           5. if any of these checks fails, the run does not start.
         - **Scope:** the rule applies to `test` and to `reproduce`. Following the author's preference, `reproduce`
           writes its own run log outside the repository, at a path the operator names (`--repro-log PATH`); a path
           inside the working tree is refused. The repository state stays clean, and no new git ignore exception is
           needed (designer's completion, accepted by the author).
           - **The author's additions (2026-12-07):** the path must not merely look outside the repository as text.
             - It is judged on its absolute, canonical form.
             - A return into the repository through a symbolic link or a Windows junction is refused.
             - The log must never write over an existing `RUN_LOG.jsonl`, `RECEIPT.json` or a manifest file.
           - **The mechanics (designer):**
             1. The parent directory must exist. It is resolved with symbolic links and junctions followed
                (`Path.resolve(strict=True)`), and the file name is joined to it. The name must not be `.` or `..` and
                must not contain a separator.
             2. No ancestor of the resolved parent, the parent itself included, may be the repository root, compared
                with `os.path.samefile` and not as text. This also catches an alias such as a `subst` drive.
             3. If the file already exists, it must be a regular file that is not a symbolic link or a reparse point
                and has a single hard link. It must not be the same file (`os.path.samefile`) as any file named
                `RUN_LOG.jsonl`, `RECEIPT.json` or `RUN_MANIFEST.json` under `run/v06/`, or as `run/v06/SALT.json`.
             4. The log is then appended to, never truncated.
             5. Any failure is a usage refusal before anything is computed.
         - **When it fails:** the check runs before confirmatory execution starts (step 12). The run does not start;
           the failure is recorded in the run log; the unexpected paths may be removed and the pre-run checks repeated
           under the same freeze and the same salt. This is not the rule for a failed confirmatory run (step 12),
           because execution has not started.
         - **Index flags and caches (author, 2026-12-07; option (a)).** The concern is stronger than git not showing a
           change: a local confirmatory run could use inputs that differ from the inputs this PREREG describes. Hashing
           the code files does not close this gap, because `run/v06/SALT.json` and `prereg/v06/FREEZE_RECORD.md` lie
           outside the manifest and are read from the working tree. Git's documentation confirms the behaviour:
           - assume-unchanged lets git assume that a file is unchanged and skip the check for changes; `git ls-files -v`
             shows it;
           - skip-worktree makes git leave a file alone and not count its absence as a change; `git ls-files -v` shows it
             as `S`.

           *Nothing else after the freeze (2026-12-23, after the blind review; both modes, `CHAIN_AFTER_FREEZE`).* The manifest
           shows that the frozen files are unchanged; it does not show that no file was added. A tracked package
           `audit/v06/auc/`, added after the freeze, passed every check and was imported in place of the frozen
           `audit/v06/auc.py`.
           - In `test`, the paths in which the freeze commit and HEAD differ (`git diff --name-only --no-renames -z`) are exactly
             `prereg/v06/FREEZE_RECORD.md`, `run/v06/SALT.json` and `run/v06/SALT_RECORD.json`. HEAD is the salt commit, which
             the run manifest names, so the manifest names the tree that ran.
           - In `reproduce`, every differing path is one of these three, lies under `run/v06/` or `prereg/v06/reviews/`, or ends in
             `.md`. None has an ending from which Python can load code: `.py`, `.pyw`, `.pyc`, `.pyd`, `.dll`, `.so`, `.pth`,
             `.zip`.

           *The module path (2026-12-23; both modes, `PYTHON_PATH`).* The command is started from the repository root with
           `py -B -s`. It refuses if `PYTHONPATH` or `PYTHONHOME` is set or if a user site folder is on `sys.path`: a module there
           could take the place of one of the standard library. The interpreter's own site-packages stay (§9, S6, U-1).

           The rules:
           1. **Index flags:** `git ls-files -v --full-name -z`, NUL-separated and parsed by machine, over every tracked
              path. A lower-case tag means assume-unchanged and the tag `S` means skip-worktree; either fails the
              pre-run check. No other unexpected index state is accepted silently. *(Designer's completion: the only
              permitted tag is `H`.)*
           2. **A status independent of caches:** the clean-tree status runs as `git -c core.fsmonitor=false -c
              core.untrackedCache=false status --porcelain=v1 -z --ignored=traditional --untracked-files=all`. Git's
              documentation says that changing `core.fsmonitor` and `core.untrackedCache` removes the corresponding
              mechanism from the index at the next index read, so the status does not rely on these caches.
           3. **A required test:** a file marked FSMonitor-valid beforehand (`git ls-files -f` shows the flag) is
              changed, and the check above must be shown to catch the change.
           4. **On a failure:** flags are never removed automatically and the run never continues. The pre-run check
              stops; after the user has corrected the index state, the pre-run checks may be repeated under the same
              freeze and salt.

           Both checks apply to `test` and to `reproduce`. Option (b), recording the gap as a limitation, was not
           accepted: catching the problem only at `reproduce` is weaker than guaranteeing that the local confirmatory
           run used the right inputs. *(Decided after the evidence of part 3a; implemented after the 3a commit, see
           Appendix A.12.)*
         - **The file-system audit (author, 2026-12-07; option (a)).** Git never lists a path that has a `.git`
           component. The designer found 1,150 directories `run_dev/tmp*/.git/objects` that neither the ignored-path
           check nor the inventory produced by git had seen (Appendix A.12). Part of the check must therefore run on the
           file system directly, and not on the repository state that git reports. The author's normative text:
           > The pre-run filesystem audit must reject every filesystem entry outside the root Git metadata directory
           > that is not an explicitly permitted run artifact or a tracked repository entry.

           The binding conditions:
           1. The canonical inventory of tracked paths is taken with `git ls-files -z`.
           2. The repository root is walked recursively on the file system.
           3. The root `.git` metadata directory is left out of the walk.
           4. The only permitted untracked file is `run/v06/RUN_LOG.jsonl`.
           5. An unexpected file or symbolic link fails the pre-run check.
           6. A file or directory named `.git` anywhere below the root is an error in itself. A `.git` file, used as
              the pointer of a nested repository or worktree, is rejected as well as a `.git` directory.
           7. Junctions and other reparse points are not followed; an unexpected link is rejected.

           The three checks complement one another; none replaces another:

           | Check | Blind spot it closes |
           |---|---|
           | `git status` (without the caches) | ordinary changes of the working tree |
           | `git ls-files -v` | assume-unchanged, skip-worktree |
           | the file-system audit | hidden objects that git does not list, and nested `.git` structures |

           *Designer's completions:*
           - **The root `.git`:** it must be a directory that is neither a link nor a reparse point; a `.git` file at the
             root (a linked worktree or a separate git directory) fails.
           - **Directories:** a directory is permitted only as an ancestor of a permitted file. An empty directory, or a
             directory that holds no permitted file, fails; this includes a `__pycache__` directory left empty after
             cleaning.
           - **Links:** the repository tracks no symbolic link (no entry of mode `120000`), so every symbolic link,
             junction and other reparse point in the walk fails.
           - **Other entries:** any other kind of entry fails.
           - **Path matching:** paths are compared exactly as the POSIX form of `git ls-files`.
           - **Scope:** the audit applies to `test` and to `reproduce`; a failure is a pre-run failure that may be
             corrected and repeated under the same freeze and salt.

           *(Decided after the 3a commit; implemented in the follow-up to Appendix A.12.)*
         - **Archives before the last cleaning (author, 2026-12-07).** Each archive of the real repository's
           unexpected paths is a separate operation with its own record (`ARCHIVE_MANIFEST.json`). Each record keeps:
           - the original relative paths and time stamps;
           - each file's size and SHA-256;
           - the comparison of source and copy.

           The archive stays outside the repository and outside every validation manifest. The source paths are removed
           only after the archive is verified, at the last N2 cleaning, and N2 is then run again in full.
      6. The confirmatory run: the salt and the role seeds cannot be changed; a failure or an operational problem is
         never a reason to draw a new salt.
         **What no check excludes (2026-12-23, after the blind review).** Both sessions run in one account, so a single draw is
         attested by their records and transcripts, not proven. From the release of the raw salt until the start, the designer could
         derive the seeds and compute the result in a private copy. The report names both (step 14).
      7. **The run package is fixed by a hash (author's safeguard B):** the runner writes a canonical run manifest that
         lists, with their SHA-256, every output file (the verdict, the descriptive tables, the run status and any
         failure report) together with the code commit run, the salt digest, the seed table (role, index, k, seed), the
         run configuration and the check records; the manifest is serialized as UTF-8 JSON with sorted keys, LF line
         ends, a fixed indentation of two spaces and the file entries sorted by path. Its SHA-256 goes to the
         Independent session, which records the time of receipt, before the raw salt is published; the receipt is
         `RECEIPT.json` (step 12, 3a-2). Then the salt commit and the results, with the run log and the receipt (step 12),
         are published in one public push (author's OK).
      8. `reproduce` requires the salt commit on the public `main`, the same platform (step 12, 3a-3), the published
         receipt and run log (step 12), recomputes the run manifest and its hash, which must equal the recorded one, and
         repeats the run byte for byte. It is started on the commit that published the results, whose id the audit of step 13
         records (2026-12-23): a later `main` can hold an agent's code under `run/`, which the rule of step 10.5 refuses.
      - **Safeguard C, the forensic record of a failed attempt (author, 2026-12-06, option (a)):** C is not a permission
        to retry; it preserves the failed attempt. The author withdrew the earlier wording "an operational retry with
        the same salt", which was inconsistent with step 12. See step 12.
11. **Test.** The runner refuses unless the manifest verifies, exactly one commit touches the manifest (the freeze commit,
    on `origin/main`), the frozen files are unmodified, nothing else was added or changed since (step 10.5), exactly one commit touches `run/v06/SALT.json` (the local salt
    commit of step 10.4, which passes the checks of step 10.5; merge commits count, so a merge that touches the file is
    a second commit and fails; author, Q16), and the salt's digest equals the public addendum's. It then derives and
    records the 1,473 seeds (§7). **Order within the run (author, 2026-12-06):**
    1. For each attempt i = 0, 1, …: generate the world and apply v0.3's validity check; a generation failure or a
       validity rejection counts against the 64 attempts.
    2. In every valid world, without access to the correctness labels: the fold split, the S-12 estimates, the scores,
       the universe and the groups of every arm; F1–F4 are completed on this world, whether or not it turns out eligible.
    3. Only then are the reference correctness labels of this world read and D2.4 eligibility evaluated; an ineligible
       world counts against the 64 attempts. The author's text (2026-12-22, B-K1): "The complete dictionary-wide truth map
       is read for every valid attempt and preserved in F3_INPUTS. Only entries corresponding to claims selected by the
       preregistered evaluation sets may affect PRR calculations. Other entries are retained for completeness and must
       not expand or alter the evaluation sets." The map is the label of the POS claim of every vocabulary atom, read
       through the same reader right after the labels of the folds and before eligibility; no analysis of the run uses
       it (§9, part 3c-2).
    4. The first 30 eligible worlds in attempt order are selected; generation stops after the 30th eligible world or
       after attempt 63. F8 checks the eligibility and the selection.
    5. On the selected worlds: F5, the H1 statistic and F7, then every descriptive analysis of §3.3 (or, with fewer than
       30 eligible worlds, the partial-sample report of §4, outcome 2).

    Everything is held in memory and written only at the end. The order of the writing and the rule for an incomplete
    package are in step 12, "Writing the run package". Immediately after the run, before any result is read,
    the SHA-256 of the canonical run manifest (step 10.7) goes to the Independent session; the `test` command prints
    only the output paths and that digest, and a separate `report` command prints the report after the digest is
    recorded (the receipt gate of step 12, 3a-2).
12. **Stop, crash and rerun (kept as v0.5's rule; author, 2026-12-06, option (a)).** A stop or a crash ends the run with
    no verdict; a code change after that is a new version with a new freeze and a new salt. The first complete run is
    the result, published as step 10.7 says (author's OK); a `reproduce` command in a fresh clone repeats it byte for
    byte. The author's normative text:
    > Failed and interrupted confirmatory runs. Once confirmatory execution has started, any stop, crash, or
    > interruption invalidates that attempt. No continuation, restart, or retry is permitted, even if no result file was
    > written. The attempt must be preserved as an immutable failure package, including all available partial outputs,
    > logs, structural counters, failure location, exit status, and canonical run-manifest hash. The manifest hash must
    > be communicated to the Independent session and its receipt recorded.
    >
    > No replacement salt may be drawn for the failed attempt. Any subsequent confirmatory attempt requires a separately
    > authorized run under a newly frozen protocol record and a newly drawn post-freeze salt with its own public digest
    > addendum. Any protocol or code change additionally requires the corresponding version increment and renewed
    > review. Failed attempts must never be deleted, overwritten, or omitted from the audit history.
    - Why not a narrow retry exception (author): "no result file was written" does not show that the runner generated no
      world, performed no computation, observed no intermediate result or gained no result information before the
      failure; a started confirmatory run that is interrupted is invalid, which is simpler and auditable.
    - **Before execution starts (author):** the `test` command's pre-run checks after the salt draw (the chain checks of
      step 10.5, the SALT pre-check) are not confirmatory execution. If a code or normative change is needed at that
      point, it cannot be made under the present freeze and salt chain: a new freeze is required.
    - **The start of confirmatory execution (designer's completion, accepted by the author on 2026-12-06):** execution starts at the
      moment the `test` command, having passed every pre-run check, records the start in its run log and derives the
      first seed for attempt 0; from that moment on the failure-package rule applies. A pre-run check that fails before
      that moment prints the invalid-run report of §4 (every counter "not yet evaluated"), computes nothing
      confirmatory and reads no label; if it was caused by a state of the repository that needs no code or protocol
      change (for example a working tree that is not clean, or a fetch not yet done), the checks may be run again with
      the same freeze and salt; every such failed check is still recorded in the run log. The report calls such a stop an invalid
      run, as §4 says; it is not a confirmatory attempt.
      - **The edge of the start (2026-12-23, after the blind review).** If the write of `started` fails or is interrupted, the log
        decides: if the line stands in it in full, the execution has started, the salt is used and the failure package follows
        (code CRASH_… or INTERRUPT); if not, it is a failed pre-run check.
      - **A write of the run log that fails** is tried again, three times in about ten seconds, since a virus scanner or a backup can
        hold the file for a moment. If the line already stands in the log, only the sync is repeated. A line that was written in
        part is never repaired: the write has then failed. After the last try the run ends as before.
    - **Writing the run package (author, 2026-12-22, option (a); the designer's completions accepted with this text).**
      - **The order:**
        1. The whole package and its manifest are built in memory. An exception or an interruption during this step is a
           crash or an interruption of the run like any other: the failure package follows, without `RESULTS.json` and
           `F3_INPUTS/`.
        2. The run directory is created; an existing one is refused. `RUN_MANIFEST.json` is written first and synced to
           the disk.
        3. The run log records the event `package_started` with the SHA-256 of the manifest, the kind of the package and
           the number of its files. If the log cannot take this event, the writing of a complete run stops here: the
           package is incomplete and no file with a result is written. A failure package is written on, since it holds no
           result and is evidence.
        4. The other files are written in path order, except `RUN_STATUS.json`, `RESULTS.json` and `REPORT.txt`. These
           three state the result; they are written last, in this order.
        5. The run log records `written`. Only then does `test` print the output paths and the digest.
      - **What does not change:** the bytes of every file of a complete package, the manifest and its hash, and what
        `test` prints.
      - **An incomplete package.** The writing is complete when the log holds, after `package_started`, the event
        `written` with the same manifest hash (for a failure package whose `package_started` the log could not take,
        `written` alone). A start without it is an incomplete package. The author's normative text
        above applies: the attempt is invalid, with no continuation, restart or retry. This holds whatever files exist,
        even if all of them do.
        - What was written stays as it is, read-only. Nothing is completed, rewritten, renamed or deleted, and no second
          package is written for the salt.
        - If the command can still act, it records `failure` with the code PACKAGE_WRITE, the manifest's hash, the type
          of the exception and the exit status: 130 for a keyboard interruption, 8 otherwise. A killed process or a power
          failure leaves no such event; the missing `written` shows it.
        - The manifest of an incomplete package describes the package that was to be written. A listed file that is
          missing or differs was not written in full. If the manifest itself is missing or cut short, the hash in the
          `failure` event stands for it. If that event is missing too, the attempt has no manifest hash, and its record
          says so.
        - Nothing in an incomplete package is a result. Its files are evidence of the failed attempt. They are not
          reported as a verdict and not used to choose or change anything in a later version. If a result in it became
          known to anyone, the next version discloses this among what was known before (as §2 does).
        - The receipt: the manifest's hash goes to the Independent session. In its own task folder that session records the
          five fields of the receipt record and a list of the files present, with their sizes and SHA-256. `RECEIPT.json`
          and `RECEIPT_RECORD.json` are not written. The helper refuses a package with a missing or changed file and a log
          without `written`.
      - **`report` requires `written`:** it refuses unless the run log holds a `written` event with the recomputed
        manifest hash after the start of the attempt, as `reproduce` already does. If a complete package was written but
        the log could not take the event, the run is not reported; `reproduce` would refuse it as well.
      - **What remains (a residual risk).** The writing is not atomic, and no such claim is made. A result file that was
        written in full before the interruption can be read. The order makes that window short and does not close it.
    - **The run log, the receipt and the platform (author, 2026-12-07; questions 3a-1, 3a-2 and 3a-3, option (a)
      each).** The common principle (author): the validation chain is kept as closed as possible and auditable
      afterwards. The run log keeps the history of events, the receipt keeps the delivery and integrity chain, and the
      platform field keeps the environmental boundary of reproduction.
      - **The run log (3a-1):** `run/v06/RUN_LOG.jsonl`, one JSON object per line, structural events only (A56).
        1. Its path is listed in `.gitignore`, and that entry is in the freeze commit.
        2. It is append-only: an existing log is never overwritten, truncated or cleared, under any condition.
        3. It stays outside the run manifest, so that its time stamps never change the manifest hash.
        4. Failed pre-run checks, the start record and the structural counters are kept in it.
        5. The final publication of a run, successful or failed, adds the log explicitly: the log is the record of the
           audit history, not only of successful runs.
        6. A failure package holds a copy of the log, listed with its hash in the failure manifest.

        *Designer's completions:* the pre-run checks of `test` confirm item 1 mechanically: the freeze commit's
        `.gitignore` holds the line `run/v06/RUN_LOG.jsonl`; `.gitignore` is unchanged between the freeze commit and
        HEAD; git reports the log path as ignored. A failure is a pre-run failure. Since the log is git-ignored, the
        publication adds it by name. Items 3 and 6 do not conflict: item 3 protects the byte-reproducible manifest of a
        complete run, while a failure package is preserved and never reproduced, so its manifest may cover the log's
        time stamps. `reproduce` reads the published log without writing to it. The log must be tracked and readable,
        with consecutive sequence numbers, exactly one `started` event for the salt digest, and a later `written` event
        naming the recorded manifest hash. `reproduce` writes its own events to a run log outside the repository
        (step 10.5, "Ignored paths"), and development mode never writes the run log.
      - **The receipt (3a-2):** `RECEIPT.json` in the run directory, with exactly the three fields `manifest_sha256`,
        `received_by` and `received_utc`. The receipt is part of the Independent session's receiving process, not a user
        command of its own: the four commands of A56 (`test`, `report`, `reproduce`, development mode) are unchanged,
        and there is no `receipt` command.
        1. The receipt stays outside the manifest.
        2. It holds exactly these three fields; a missing or an additional field is refused.
        3. `report` recomputes the manifest hash from the package's files.
        4. The recomputed hash must equal both the recorded manifest's hash and the receipt's value.
        5. If the hash of any file of the package has changed, the report is refused.
        6. If the verification fails, no report output is produced and the command ends with a failing exit status.

        The receipt is thus an integrity gate before reporting, not only a note of delivery.

        *Designer's completions:*
        - "The recorded manifest's hash" is the SHA-256 of the bytes of `RUN_MANIFEST.json`, since a manifest cannot
          hold its own hash.
        - "Recomputed from the package's files" means three steps:
          1. The file entries are rebuilt from the files present in the run directory, every file except
             `RUN_MANIFEST.json` and `RECEIPT.json`, so an unlisted file also fails.
          2. The manifest is serialized again in the canonical form (step 10.7) with its recorded non-file fields, and
             these bytes must equal `RUN_MANIFEST.json`.
          3. Their SHA-256 is the recomputed hash.
        - The receipt file itself is in that canonical form, which also refuses a duplicated key. `received_by` names
          the Independent session and its task id, and `received_utc` is an ISO 8601 UTC time stamp.
        - `reproduce` requires the published receipt and the same equalities.
      - **The run log at receipt (author, 2026-12-07; option (a); a new integrity guarantee).** The table of trust
        boundaries showed that in a successful run the run log was bound to no hash between the run and the
        publication. This closes that interval, and `RECEIPT.json` keeps its three fields.
        1. When it receives the manifest hash, the Independent session takes the actual bytes of the run log as they
           are at that moment.
        2. It computes their SHA-256 itself.
        3. It writes this hash into its own independent and durable receipt record, together with the manifest hash it
           belongs to. The record holds `run_log_sha256` and `run_log_byte_length`. These are not fields of
           `RECEIPT.json`; they are part of the Independent session's own audit record. The SHA-256 alone would not
           fix the length of the prefix.
        4. `RECEIPT.json` keeps exactly its three fields.
        5. At publication, the first `run_log_byte_length` bytes of the published log are taken and their SHA-256
           computed. The result must equal the recorded `run_log_sha256`, and the prefix must end on the boundary of a
           complete JSONL record.
        6. The part received earlier may not be changed, deleted or reordered.

        The part this hash protects is the log's content at the moment of receipt; lines appended later do not enter
        its guarantee automatically. Lines appended later are classified only as additional records and checked
        structurally. If the whole published log is also to be protected, a final hash is recorded at publication. In
        this way the guarantee of the first hash is not presented as larger than it is. *(Decided after the evidence
        of part 3a. The implementation follows the 3a commit, see Appendix A.12. That includes where the Independent
        session's record is kept, how the publication check is run, and whether a final hash is recorded.)*

        **The mechanics (author, 2026-12-07; option (a)).** The Independent session's receipt record has exactly five
        fields:

        | Field | Source and meaning |
        |---|---|
        | `manifest_sha256` | the hash of the canonical manifest received |
        | `run_log_sha256` | the hash of the run log's prefix at receipt |
        | `run_log_byte_length` | the length in bytes of the prefix that was hashed |
        | `received_by` | the Independent session and its task id |
        | `received_utc` | the time of receipt |

        `RECEIPT.json` keeps its three fields unchanged; the values of the three shared fields equal the five-field
        record's, type-exactly.

        The binding chain of verification:
        1. The Independent session creates the five-field record in its own task folder.
        2. It computes the SHA-256 and the byte length of the log's prefix itself.
        3. The record is copied byte for byte to `run/v06/RECEIPT_RECORD.json`.
        4. `report` and `reproduce` check that the shared fields of `RECEIPT.json` and the five-field record are equal.
        5. The hash of the log's prefix of the stated length is recomputed and must equal the record's.
        6. The prefix must end at the end of a complete JSONL line.
        7. Later lines may only be valid additional records; their sequence numbers and event structure are checked.

        `RECEIPT_RECORD.json` must be a tracked file of the published repository, so that it does not conflict with
        the file-system audit (§8 step 10.5).

        **The final hash (author, 2026-12-07):** the Independent session also keeps, in its post-run audit (step 13),
        a record holding at least the `manifest_sha256` concerned, the final SHA-256 of the published log and its final
        byte length. The two guarantees are kept apart:
        - the prefix hash at receipt protects the content the Independent session received;
        - the final hash binds the whole published log to the Independent session's last audit.

        `reproduce` checks the first guarantee and the structural validity of lines added later; the Independent
        session verifies the second in its own records.

        *Designer's completions:*
        - **Form and types:** the five-field record is in the canonical form of step 10.7. `manifest_sha256` and
          `run_log_sha256` are 64 lower-case hexadecimal characters; `run_log_byte_length` is an integer greater than
          zero (not a boolean); `received_by` is non-empty text; `received_utc` is an ISO 8601 UTC time stamp.
        - **When the record is copied:** the record is copied to `run/v06/RECEIPT_RECORD.json` at the moment
          `RECEIPT.json` is written, so that `report` can verify it before the publication. It is then published with
          the results. Both files are created once and made read-only.
        - **What `report` checks:** `report` performs steps 4 to 7 against `run/v06/RUN_LOG.jsonl`.
        - **What `reproduce` checks:** `reproduce` performs steps 4 to 7 as well, and requires both the record and
          the log to be tracked.
        - **Additional records:** a later line is valid if it is an event of the run log's event list with only the
          keys of its key list, and its sequence number continues the prefix's without a gap.
        - **The helper:** a library function, not a command, validates the record, writes `RECEIPT.json` from its
          three shared fields and copies the record's bytes. The four commands of A56 are unchanged. Before it creates a file it
          makes the checks of `report` on the run log (2026-12-23): the prefix of the stated length has the recorded hash and
          ends with a complete line, and `written` with the package's hash stands in it. Both files are created once, so a wrong
          record would otherwise make a sound run unreportable for ever.

        *(Implemented in the follow-up to Appendix A.12.)*
      - **The platform (3a-3):** the platform information stays in `ENVIRONMENT.json`, a file listed in the canonical
        manifest, so the manifest hash protects it. `reproduce` compares the recorded platform information with the
        current one exactly. If they differ, it refuses before any recomputation or comparison of results. The present
        plan reproduces on the same machine; reproduction on another platform needs a new decision. A reader therefore cannot run
        `reproduce`, and a system update on this machine ends it too. What a reader can do is recompute the results from
        `F3_INPUTS/` and, with the published salt and the pinned versions, generate the worlds again; the report says so
        (2026-12-23). Platform equality
        alone does not guarantee byte-identical reproduction; it only fixes that a platform difference is not accepted
        within the present verification. The platform information is produced deterministically, with each field
        defined, never as a free-text description.

        *Designer's definition of the fields (the author asked for an explicit definition; the source and the
        normalization of each field, revised on 2026-12-07 after the author's review):* `ENVIRONMENT.json` holds
        exactly these eleven fields and the object `runtime_environment` (below). Values are taken as the source
        returns them: no change of case, no trimming, no reformatting beyond the column "Normalization". The file is
        written in the canonical JSON form of step 10.7. The whole document is computed and validated once, among the
        pre-run checks of `test` and `reproduce`, before the start of execution. An error in it is a pre-run failure,
        never a crash after the start. The run package records exactly that document.

        | Field | Source | Normalization | Records |
        |---|---|---|---|
        | `os` | `sys.platform` | none | the operating system the interpreter was built for |
        | `os_version` | the attributes `major`, `minor`, `build` of `sys.getwindowsversion()` on Windows; `os.uname().release` elsewhere | Windows: the three integers in decimal, joined by `.`; elsewhere none | the operating-system build (not the monthly revision) |
        | `architecture` | `sysconfig.get_platform()` | none | the interpreter's platform tag, e.g. `win-amd64` |
        | `byteorder` | `sys.byteorder` | none | the byte order |
        | `simd_dispatch` | the list `found` under "SIMD Extensions" in `numpy.show_config(mode="dicts")` | the list in NumPy's order | the dispatch targets compiled into this NumPy build that the running CPU supports. This is NumPy's runtime selection above its baseline, **not the CPU's capability**: on the development machine it is `["X86_V3"]`, because this NumPy build dispatches only to `X86_V3`, although the CPU also supports `X86_V4` (AVX-512) |
        | `cpu_features` | the mapping `numpy._core._multiarray_umath.__cpu_features__` (every feature name with its boolean value) | an object of names and booleans, keys in sorted order (the canonical form); each key must be a string and each value exactly a boolean | the features detected on the running processor, as NumPy detects them at run time (a private attribute of the pinned NumPy 2.4.1, A60). It is recorded because OpenBLAS chooses its kernels by the CPU, not by NumPy's dispatch: on the development machine the OpenBLAS core is `SkylakeX` (AVX-512 kernels) while `simd_dispatch` is `["X86_V3"]` |
        | `python_implementation` | `sys.implementation.name` | none | e.g. `cpython` |
        | `python` | `sys.version_info` | `major`, `minor`, `micro` in decimal, joined by `.` | e.g. `3.14.2` |
        | `python_build` | `sys.version` | none (verbatim, whitespace included) | the exact interpreter build |
        | `numpy` | `numpy.__version__` | none | e.g. `2.4.1` |
        | `blas` | the strings `name` and `version` under "Build Dependencies" → "blas" in `numpy.show_config(mode="dicts")` | joined by one space | e.g. `scipy-openblas 0.3.30` |

        No field depends on a WMI query or an environment variable, which can return a value from another source. For
        that reason `platform.platform()`, `platform.machine()` and `platform.processor()` are not used, nor the
        `platform_version` attribute of `sys.getwindowsversion()`. A consequence of the strict choice: a change of the
        operating-system build, of the CPU features or of the interpreter build between the run and `reproduce` makes
        `reproduce` refuse.

        **The author's review of `simd_dispatch` and `cpu_features` (2026-12-07; the private API accepted with the
        exact version lock).** The two fields keep two meanings, and neither replaces the other:

        | Field | Meaning |
        |---|---|
        | `simd_dispatch` | the dispatch features that NumPy selects at run time from the targets its build supports |
        | `cpu_features` | the features detected on the running processor |

        NumPy's own `show_runtime()` obtains the same SIMD information from `__cpu_features__`, `__cpu_baseline__` and
        `__cpu_dispatch__`. The private attribute is accepted on three guarantees:
        1. the NumPy version is exactly `2.4.1`, checked again before the attribute is read;
        2. a missing attribute or a changed data structure is an error (a pre-run failure), never a silently produced
           alternative;
        3. the feature names and their boolean values are serialized in a deterministic order and in the canonical
           form.

        **`runtime_environment` (the author's addition, 2026-12-07; in the hash scope of the canonical manifest).**
        The OpenBLAS runtime is recorded so that a difference can be diagnosed, and so that `reproduce` refuses a
        different runtime before it starts. OpenBLAS's documentation states that these variables change how it runs.
        This object deliberately records the state of environment variables as such. It does not derive the platform
        identity from them, so the rule of the platform fields above stays intact.

        | Key | Source | Value |
        |---|---|---|
        | `variables` | `os.environ` for `OPENBLAS_NUM_THREADS`, `OPENBLAS_DEFAULT_NUM_THREADS`, `GOTO_NUM_THREADS`, `OMP_NUM_THREADS`, `OPENBLAS_CORETYPE` | an object with exactly these five keys. Each value is the variable's string, an empty string included, or `null` if the variable is not set |
        | `openblas_corename` | the function `scipy_openblas_get_corename64_` of the OpenBLAS library bundled with NumPy | the kernel core OpenBLAS runs with, as a string (development machine: `SkylakeX`) |
        | `openblas_config` | `scipy_openblas_get_config64_` of the same library | the build configuration string, verbatim |
        | `openblas_num_threads` | `scipy_openblas_get_num_threads64_` | the effective number of threads, an integer (development machine: 12) |
        | `openblas_parallel` | `scipy_openblas_get_parallel64_` | the threading model, an integer |

        *Designer's mechanics:*
        - The library is the single file matching `libscipy_openblas64_-*` in the `numpy.libs` directory beside the
          `numpy` package. It is the instance NumPy has already loaded, opened through `ctypes`.
        - No match, more than one match, or a missing function is an error (a pre-run failure), never a fallback.
        - `threadpoolctl` is not used: it is installed on the development machine, but it is not pinned in the
          repository's dependencies.
        - `reproduce` compares the whole of `ENVIRONMENT.json` (the eleven fields and `runtime_environment`)
          type-exactly (N1) before any recomputation, and refuses on any difference.
13. **Post-run recomputation and the blind post-run audit** in the Independent session (§6.1). This is the run-specific
    PRR; the report of step 14 is designated final and approved only after it is completed (§6.1). Its order (K4):
    1. the Independent session takes the SHA-256 of `RESULTS.json` and of `F3_INPUTS/MANIFEST.json` from the run
       manifest whose hash it received (step 12), and checks the run's `F3_INPUTS/` and the agent's copy against them
       (§6.1);
    2. `check_inputs.py` on the run's `F3_INPUTS/`, before any agent, and once more if it reports a failure (§6.1);
    3. the PRR agent, with the starting message of §6.1, and its format round; its inputs are checked again (§6.1), and its
       transcript and its `NOTES.md` are read;
    4. `compare.py` with the hash of 1 and the reports of 2; then, only for a disagreement, the resolution agent in the same
       way as in 3, and `compare.py` again with its folder;
    5. the settlement of the objections and of a presence that is not settled, if there are any (§6.1);
    6. **the final record,** written by the Independent session by this rule only, beside the last report of `compare.py`,
       which is not changed. *Confirmed* are the disagreements that this report confirms, the objections that the
       settlement confirms, and the confirmed input failures. *Withdrawn* are all blocks listed for these. The path named
       for the verdict and for each withdrawn block follows the rule of §4. *Open* is everything that is pending or not
       settled. The report of step 14 is final only if nothing is open, and it takes its notices from this record;
    7. every output, report, transcript, settlement and record is kept and named in the report of step 14. A transcript is
       published only after account and machine identifiers are removed; its SHA-256 before and after is recorded.
14. **Report:** the verdict with its fixed wording and the blocks of §4, with the replaced sentences of §9 ("The end of the
    reviews, and the known gaps"), the descriptive analyses of §3.3, and the limitations block. It also lists what is **attested by records, not proven** (2026-12-23, after the blind review): that the
    salt was drawn once; that nobody computed the result before the run; that no real AUC was looked at before the freeze; that
    the freeze was public before the draw (the times are those of local clocks); that a failed run would have been published; and
    that the agents named are all that were started.

## 9. Freeze

- **Files in the manifest:** this file; `SPEC.md`, `SPEC_v0.3.md`, `SPEC_v0.5.md`; `prereg/v06/PLAN_v0.6_A7b.md`;
  `tesaron/**` and `audit/**`; the `.json` files directly in `prereg/v06/` except the manifest (the development studies,
  the support audit and the plasmode outputs); `pyproject.toml` and `tests/**`.
- **Outside the manifest:** `README.md`, `LICENSE`, `.gitattributes`, `.gitignore` (its entry for the run log is
  checked against the freeze commit, §8 step 12), `requirements-lock.txt`, `docs/`, `.github/`, `LIMITATIONS.md` and the reports;
  the freeze record and its salt addendum; `prereg/v06/reviews/`, published with the freeze commit; `run/`; the records
  of earlier versions.
- **The list of evidence (2026-12-23, after the blind review):** `prereg/v06/reviews/EVIDENCE_v0.6.md`, in the freeze commit. It
  names, with its SHA-256, every piece of evidence of §10 that lies outside the repository: the reviewers' tasks and reports,
  the rehearsals, their packages and transcripts (before and after the removal of account identifiers), and the tools of U-1 and
  S6. The reference file of the format check stands beside it. The history of §10 since the last push rests on local dates; the
  list says so.
- **Manifest:** `prereg/v06/FREEZE_v0.6.json`, in the format and with the algorithm of v0.2's `audit/freeze.py` (by
  import). The v0.2, v0.3 and v0.5 manifests still verify after v0.6's freeze; the pre-freeze check confirms it.
- **Line endings:** LF everywhere; the freeze is verified in a fresh clone before the push.
- **Part 3c-1: the pre-freeze, freeze and development-count tools (author's decisions S3–S7 and technical conditions,
  2026-12-08).** Part 3c is split in two. Part 3c-1 (this item) is the integrity and reproducibility layer before the
  freeze. Part 3c-2 is the post-run recomputation, PRR (§6.1; not the in-run control F3, K1 of 2026-12-21). Part 3c-1
  depends on nothing in part 3c-2. Each part has its own implementation approval, review, closure and commit, and the two
  are never committed together. Part 3c-2's acceptance, with its synthetic rehearsal, comes before the gate certificate
  and the freeze (§6.1, §8 steps 7 and 9).
  - **The roles of the tools (technical condition 8.5):**
    - `audit/v06/prefreeze_check.py` (A58) checks the candidate working tree before the freeze.
      - Every check can be run alone.
      - Exit codes, as in v0.5: 0 if every check that ran holds, 1 if something differs, 2 on a usage or I/O error.
      - It never commits, fetches or uses the network.
      - It writes nothing into the repository, with one exception: its explicit subcommand `provenance --write`.
    - `audit/v06/freeze.py` (A59) writes and verifies `prereg/v06/FREEZE_v0.6.json` through the frozen `audit/freeze.py`
      (imported, not copied), with the paths of this section and a coverage option: the manifest must list exactly
      the files that the walk finds.
    - `audit/v06/clone_verify.py` (A59) checks a clone, not the working tree a second time.
      - It clones the repository at an explicitly given commit id, the freeze commit, into a fresh temporary
        directory.
      - It requires the clone's HEAD to equal that id.
      - It runs the clone's own verifiers: v0.6 with coverage, then v0.5, v0.3 and v0.2 plain.
      - It prints the `core_sha256` it verified.
      - It never writes into the repository and never uses the network.
    - `audit/v06/provenance.py` holds the machine-readable provenance table and generates `PROVENANCE_v0.6.json`
      deterministically. It has no other function.
    - `audit/v06/devcounts.py` produces the truth-free development counts (below).
  - **The checks of A58:**
    1. **The gate (technical condition 8.1).**
       - The file table of `audit/v06/gate/GATE_TOOL.json` must equal `audit.prefreeze_check.gate_file_hashes` of the
         current tree.
       - The table keeps that frozen definition unchanged. Files added in part 3c are covered by it like any other
         file, so the certificate is made after them (§8 step 7).
       - Part 3b's functions are called, never written again: `lock.check_checkout`; `lock.check_certificate_fields` on
         `audit/v06/gate/h1.cert.json`; and `lock.check_gate_tool_fields` with that certificate.
    2. **One file set and one version (technical condition 8.2).**
       - Before the freeze:
         - the git-tracked files under the paths of this section (listed with the caches off, as in §8 step 10.5) are
           exactly the files that `audit/v06/freeze.py` would hash;
         - for every path, the working file and the index blob have the same SHA-256.
       - Every such file has git mode 100644: a regular file, not executable. A symbolic link (120000), a gitlink
         (160000) or an executable entry (100755) is a problem, and so is a working path that is a link or a reparse
         point. On 2026-12-08 all 972 tracked files have mode 100644.
       - Untracked files inside these paths: an untracked file is a problem, whether git ignores it or not. The one
         exception is the `__pycache__` directories and the `.pyc` and `.pyo` files, which the frozen walk skips. The
         check lists them, so they do not become invisible. They lie outside the frozen bytes and so do not block the
         freeze, but the clean-tree checks of §8 step 10.5 still refuse them at the run.
       - After the freeze commit, `audit/v06/freeze.py verify --coverage` shows that the manifest lists the same set
         with the same hashes. `audit/v06/clone_verify.py` then shows the same in a fresh clone of that very commit.
       - The checks are tied to one version by the commit id and the `core_sha256`: the core printed by the clone
         verifier must equal the manifest's and that of the freeze record. Separate checks that each pass are not
         enough unless they are shown to check the same version.
    3. **The status line.**
       - Line 3 of this file must be exactly the frozen status line:

         > **Status: FROZEN.** The manifest is `prereg/v06/FREEZE_v0.6.json`; the freeze commit, its date and the core
         > hash are in `prereg/v06/FREEZE_RECORD.md`. The drafts and their changes are listed in §10.

       - Line 4 must be empty.
       - The first 12 lines must contain neither "not frozen", in any case, nor "DRAFT", in capitals.
       - v0.6 has no separate SPEC, so only this file is checked.
    4. **The reproduction of the truth-free development JSONs (S3 (a), technical condition 8.3).**
       - **The classification.** Every `.json` file directly in `prereg/v06/` (except the manifest and
         `PROVENANCE_v0.6.json`) is in exactly one of four lists: the reproduced files, the sealed files, the void file
         and the pinned file (the fourth list: author, 2026-12-21, approach B). A file in none of them, or in more than
         one, is a problem.
       - **The reproduced files:**

         | File | Command (`py -B -m …`) | Ignored paths |
         |---|---|---|
         | `DENSITY_STUDY_omega_r2.json` (the successor of the pinned file, below) | `audit.v06.dev_runner density --n 100` | `runtime_seconds` |
         | `DIAGNOSIS_blame.json` | `audit.v06.dev_runner diagnose --n 100` | `runtime_seconds` |
         | `FOLD_STUDY_train.json` | `audit.v06.dev_runner folds --n 100` | `runtime_seconds` |
         | `PAIRS_SUPPORT_AUDIT.json` | `audit.v06.dev_runner pairs --n 100` | `runtime_seconds` |
         | `DEV_COUNTS_F4.json` (from its approved run, below) | `audit.v06.devcounts --n 100` | `runtime_seconds` |

         - Each file is rerun in a fresh interpreter: `-B`, `PYTHONDONTWRITEBYTECODE=1`, the repository as the only
           added import path, the working directory and the output in a temporary directory outside the repository.
         - The comparison is recursive and type-exact, with no numerical tolerance. A missing or extra key, a
           different type or a different value is a difference.
         - Only the full JSON paths listed are ignored, never keys matched by a name pattern. For example,
           `aggregate.pair_distance.second` in `PAIRS_SUPPORT_AUDIT.json` is the gap to the second-best matching, not
           a time, and it is compared.
         - **Keeping the evidence (author, 2026-12-08, S6 decision 1 (a); the follow-up below).** With
           `--keep-dir PATH`, the reproduction keeps its evidence instead of deleting it:
           - **one file per command (author, 2026-12-08, R9 (a)):** the option is accepted only with exactly one
             reproduced file, named once with `--only FILE`. The count is that of the names as given, over all `--only`
             options (G-1: argparse keeps only the last `--only` list, so the count is taken apart from it). So the
             same file named twice, in one `--only` or in two, is a multiple selection. These are refused with exit
             code 2 before any check runs, any child process starts or any folder is made:
             - no `--only`;
             - several files, or a repeated name;
             - a name that is not one of the reproduced files, such as `A,B`, which the argument parser reads as one
               name (H-2).

             A command in this mode therefore never starts a second reproduction;
           - the selected file gets a new folder `PATH/<file name>/` (for example
             `PATH/DENSITY_STUDY_omega_r2.json/`). It is the rerun's working directory and holds the produced JSON, the
             rerun's stdout and its stderr as three separate files;
           - stdout and stderr go straight to their files while the rerun runs. In this mode only, the child's
             environment also holds `PYTHONUNBUFFERED=1`, so that its stdout is not held back in a buffer (author,
             2026-12-08, repair R3 of the independent finding F-1). The tool's own environment is not changed. A
             failed, timed-out or interrupted rerun therefore leaves what it had written. Nothing in the folder is
             deleted, also when the rerun fails or the comparison differs;
           - the target folder is checked before the rerun starts, with the mechanics of the development counts'
             output (below; the function `audit.v06.devcounts.output_problem`, loaded only when the option is used):
             `PATH` exists and is resolved with links followed, neither it nor any of its ancestors is the repository
             root by `os.path.samefile`, and an existing target is refused. The folder is created exclusively, and its
             files with exclusive creation. A folder that cannot be resolved, created or checked again just before its
             creation is an error: the command stops with exit code 2 (repair R4);
           - **failures and exit codes (author, 2026-12-08, F-3 (a): the present behaviour is kept):**

             | Case | Behaviour |
             |---|---|
             | an `OSError` or `ValueError`, caught | an error message, exit code 2 |
             | any other unexpected `Exception` | a traceback, exit code 1 |
             | an interruption (`KeyboardInterrupt`) | a traceback, and the interpreter's interrupt status (on Windows `0xC000013A`) |
             | a `SystemExit(n)` | no traceback, exit status `n` |
             | a rerun that differs from the committed file | exit code 1 |
             | a timeout | as before: a problem, exit code 1 |

             With `--keep-dir`, an exception stops the command. A line on stderr gives the absolute path of the folder
             that this run created, or says that it created none. After a success or a problem the same line is on
             stdout. A folder that was there before is never named as this run's evidence (repairs R7 and G-2, wording
             corrected after H-4). For S6, every non-zero exit code is a failure that stops the sequence;
           - **two provisions, kept apart (author, 2026-12-08, with R9):**
             1. **The keep mode:** a call runs one file only, so a next reproduction cannot start within it.
             2. **The S6 orchestration:** each file runs by its own command. If a command fails, the next command is
                not started automatically; a continuation is decided separately ("The S6 plan", below).

             Neither provision is a general stop guarantee of `prefreeze_check`. Without `--keep-dir`, a call with
             several files keeps its present behaviour: a timeout, a failed rerun or a difference is a problem, and the
             next file is still tried;
           - **processes (author, 2026-12-08, F-2 (a)):** a timeout or an interruption stops the direct child only. A
             process that the rerun itself started would outlive it. The tool gives no general guarantee of ending a
             process tree; S6 checks that no orphaned process of the rerun remains ("The S6 plan", below);
           - without `--keep-dir` the check behaves exactly as before: a temporary directory, deleted afterwards;
           - the comparison is the same in both cases.
       - **The sealed files, not reproduced and not read:** `FOLD_STUDY_eval_sealed.json`, `PLASMODE_sealed.json`,
         `PLASMODE_sealed_run2.json`, `PLASMODE_sealed_run3.json`. They came from sealed runners with real development
         labels, so they are not truth-free. They are in the manifest, and the check only requires them to be present.
       - **The void file:** `prereg/v06/DENSITY_STUDY_m_grid_void.json`.
         - It is outside the reproduction list, because it cannot be reproduced. The m-grid study was declared void
           on 2026-11-30 (PLAN, "Author's decision (2026-11-30): m = 12 is rejected"); its code was never committed
           and has no code path. The result was kept because it revealed the generator's silent saturation.
         - It is in the manifest as a normal file. The check requires it to be present and its SHA-256 to be
           `f831c5610c05620d557cdd5e978c68ae52365cb4c1f7320de58fdbd27e49dc60`, and never tries to reproduce it.
         - A file that cannot be reproduced is still not exempt from the integrity check: its content is fixed
           exactly.
       - **The pinned file (author, 2026-12-21, approach B):** `prereg/v06/DENSITY_STUDY_omega.json`.
         - It is the historical artefact of a valid development study, the ω study, whose result was a design input
           of the decision ω = 1 (§2). It is not void. No committed version of the code writes it byte for byte: the
           state of code that produced it was never committed (§10, "After S6").
         - It is kept with its name and its bytes and is never overwritten. The check requires it to be present and
           its SHA-256 to be `0639676eba68d1d733256041878486156007a2aa15b5edf6989ca9d5bbf37551`. It is never
           reproduced, under any option: it is not a reproduced file, so `--only DENSITY_STUDY_omega.json` is refused.
         - **Its successor** is `DENSITY_STUDY_omega_r2.json`, which the same study writes with the committed code.
           The check requires the successor to be one of the reproduced files and to be present in `prereg/v06/`.
           Its provenance is in §10: the first production is S6's 03a output, designated after its content was seen;
           the second is an independent production from a clean clone at `137a10e` on the same machine, equal apart
           from `runtime_seconds`.
         - The successor is compared like every reproduced file: `runtime_seconds` is the only ignored path, and
           `seeds.half_base` is compared.
    5. **The earlier manifests:** the v0.2, v0.3 and v0.5 manifests still verify (the plain verification of
       `audit/freeze.py`).
    6. **The provenance (S4 (a), technical condition 8.4).**
       - **The table.** `audit/v06/provenance.py` holds one record per function, with the fields `row_id` (the
         Appendix A row), `status` (`reuse` or `frozen`), `file` (relative path) and `function` (qualified name). A
         row of Appendix A that names three functions gives three records.
       - **The file.** `PROVENANCE_v0.6.json` is generated from the table deterministically. It is canonical JSON:
         UTF-8, sorted keys, LF, two-space indent, records sorted by `row_id` and `function`. Each record holds the
         four fields above and the SHA-256 of the file in the tree to be frozen, that is, as it will stand in the
         v0.6 manifest. A frozen record also holds the path of the latest earlier manifest (v0.5, v0.3 or v0.2) that
         lists the file, and that manifest's hash of it, which must be identical.
       - **Four checks:**
         - **Document consistency:** the set of (row id, status) pairs in the table equals, exactly, the set of the
           parenthesised `(reuse…)` and `(frozen…)` markers of the rows of Appendix A. A missing, extra or duplicated
           pair is a problem. The function names are kept only in the table.
         - **Code presence:** each function is defined exactly once in its file, found through the AST without
           importing the module, so the check stays passive.
         - **Regeneration:** the committed `PROVENANCE_v0.6.json` equals a fresh generation byte for byte. Only
           `provenance --write` writes it.
         - **The source of the frozen hashes:** the earlier manifests. `PROVENANCE_v0.6.json` is itself listed only in
           the v0.6 manifest, so no circular dependency arises.
         - **The row-exact rule for the tools of part 3c-1 (author, 2026-12-08, option (a)):** P(r) = D(r) for the
           rows A58 and A59. P(r) is the set of frozen functions recorded in the table for row r. D(r) is the set of
           frozen functions used directly by that row's tools: A58 is `prefreeze_check.py` and `provenance.py`, A59 is
           `freeze.py` and `clone_verify.py`.
           - **"Directly":** imported from a frozen module, or reached as an attribute of an imported frozen module,
             with import aliases resolved through the AST.
           - **Both directions:** a frozen function used but not recorded is a problem, and so is one recorded but not
             used.
           - **`devcounts.py`** uses no frozen function directly, and its empty set is tested.
           - **No recursion:** the rule covers direct uses only. The rest of the frozen files' integrity rests with the
             manifests.
           - **On 2026-12-08:** A58 has five frozen records (`gate_file_hashes`, `first_difference`, and
             `load_manifest`, `sha256_file` and `verify_manifest` of `audit.freeze`). A59 has seven (the six names
             taken from `audit.freeze` and `staged_blobs`).
       - **The record principle:** the table is implementation data, shown mechanically to agree with Appendix A. It is
         never a second normative source: the text governs the code, not the reverse.
  - **The development counts (S5 (a), technical condition 8.6; §3.3, §8 step 4, §6.3).**
    - **The command:** `py -B -m audit.v06.devcounts --n 100 --out OUTSIDE_PATH`.
      - The output goes outside the repository (author, 2026-12-08, S6 (a)), so that the tool never changes the
        candidate freeze tree. The canonical record stays `prereg/v06/DEV_COUNTS_F4.json`: its name and place do not
        change.
      - The tool refuses an output that lies inside the repository root. It uses the mechanics of `--repro-log` (§8
        step 12) for a new file:
        - the parent directory must exist and is resolved with links followed (`resolve(strict=True)`);
        - the name must be a plain file name;
        - neither the resolved parent nor any of its ancestors may be the repository root, compared with
          `os.path.samefile`, never as text;
        - an existing target is refused, because the tool never overwrites.

        This refuses a path that reaches the repository through a symbolic link, a junction or a `subst` drive, and in
        particular `prereg/v06/DEV_COUNTS_F4.json` itself.
      - It prints the SHA-256 of the file it wrote.
      - Bringing the file into `prereg/v06/` is a separate operation. It needs its own explicit approval and checks that
        the copy's SHA-256 equals the printed one. A commit approval does not by itself authorize the transfer: the
        transfer and the commit stay separate operations.
    - **The draws:**
      - Draws i = 0 to 99 of `audit.v06.seeds.dev_seeds`, at ω = 1.00. Each comes from
        `audit.v06.gate.common.world_record(i)`, the one composition of the development world path. The seed triple
        of each draw is recorded.
      - Draws 0–29 are the gate's worlds by construction: the same function with the same seeds. A test shows that
        the tool takes each world from that function with that index and from nothing else.
      - No world hash is compared: the canonical world hash covers the world's truth, and the tool stays truth-free.
    - **The output:**
      - Per draw and fold: the claims of OC, OR and D and the contested atoms of D|OC and D|OR, from
        `audit.v06.confirm.structure.fold_report` (reused; nothing is computed anew).
      - Per draw: the contested atoms pooled over the four folds, as §3.3 pools them.
      - Over the draws: the minimum, median and maximum, and the number of draws with no contested atom of each type.
      - **The gate summary over draws 0–29:**
        - the smallest number of claims of any component-fold, per draw and overall;
        - the number of component-folds with fewer than two claims;
        - whether every component-fold holds at least two.

        This is the check before the freeze that §6.3 asks for. A component-fold with fewer than two claims is a
        blocking finding for the author.
    - **Purity:**
      - **The output allowlist** covers both the keys and the types of the values: integers, the seed triples, the
        Python and NumPy versions, and `runtime_seconds`. There is no AUC, no label, no correctness value, and no claim,
        atom, row or source identity.
      - **The static scan:** the tool's import closure reaches none of `seal`, `sealed_labels`, `sealed_eligibility`,
        the runners or the plasmode.
      - **AUC code:** it is in the tool's closure, through the gate's judge and `confirm.arms`, but it is never
        called. A run-time test replaces the AUC functions, the judge, `h1_test` and the truth access with functions
        that raise, and the tool runs without a call.
      - The separation is therefore shown at the level of calls, not by the absence of the code from the closure.
  - **The real runs before the blind review (S6 (a)).** After the review of the 3c-1 implementation, the author gives
    one approval for three separate operations. Each has its own command, input, output and success condition, and no
    operation shares an output file or a temporary directory with another:

    | Operation | Command | Output | Success |
    |---|---|---|---|
    | the development counts (about 10 minutes) | `py -B -m audit.v06.devcounts --n 100 --out OUTSIDE_PATH` | one file outside the repository, with its printed SHA-256; brought into `prereg/v06/DEV_COUNTS_F4.json` only by a separate, explicitly approved transfer that checks the hash (never implied by a commit approval) | written, and every component-fold of draws 0–29 holds at least two claims |
    | the reproductions (about 2.8 hours) | `py -B -m audit.v06.prefreeze_check --reproduce --only FILE --keep-dir OUTSIDE_PATH`, one command for each of the four reproduced files already in `prereg/v06/` (`DEV_COUNTS_F4.json` is reproduced at §8 step 8, after its approved transfer) | one new folder per file outside the repository, kept also on failure (S6 decision 1 (a), author, 2026-12-08; it replaced "a temporary directory only") | each selected file equal apart from its listed paths |
    | the gate's dry run (§6.3) | `py -B -m audit.v06.gate.dryrun` | nothing written | the seven steps and A50's check pass |

    - **Rules:** no real reference label and no real AUC is used; the sealed files are not read; no manifest and no
      frozen file is changed.
    - **A deviation** is never passed as a success: the work returns to the design or implementation item it
      concerns.
    - **Scope of the approval:** it does not approve the certification run or the freeze.
    - **The S6 plan (author, 2026-12-08: decision 1 (a), decision 2, decision 3 (a)).**
      - **Order (decision 2):** the development counts, then the gate's dry run, then the four reproductions, one
        command per file, in the order `DENSITY_STUDY_omega.json`, `PAIRS_SUPPORT_AUDIT.json`, `DIAGNOSIS_blame.json`,
        `FOLD_STUDY_train.json`. The short structural checks come before the expensive reruns. (S6 ran in this order on
        2026-12-21; since then the first file is pinned and `--only` refuses it, and `DENSITY_STUDY_omega_r2.json` takes its place.)
      - **No chaining (decision 3 (a)):** each operation is started by its own command, never by a script that starts
        the next. Before the next one starts:
        - its exit code is checked;
        - its own success conditions are evaluated;
        - the snapshots of the repository taken before and after it are compared;
        - its outcome is entered in `S6_RECORD.json`.

        When all of this holds, the next operation follows under the same approval, without a new one.
      - **The stop rule:** at any deviation the sequence stops at once, and no later operation starts by itself. The
        outputs are kept and made read-only, and the cause is analysed. Only the author decides a rerun or a
        continuation.
      - **A component-fold with fewer than two claims** in the development counts (`all_at_least_two` = 0) stops the
        sequence as a blocking finding. It is never passed as a warning in the counts' report; the author decides on
        it with respect to §6.3.
      - **The snapshot**, taken before and after each operation: HEAD; the index (`git ls-files -s`); the status with
        ignored and untracked files, caches off, with `GIT_OPTIONAL_LOCKS=0`; the hash of this file; the hashes of the
        files in `prereg/v06/`; the number of byte-code files; the earlier manifests; and the HEAD and status of the
        truth-gate checkout.
        - The lock check runs `git status` in the truth-gate checkout, which may refresh the stat cache of its
          `.git/index`. Such a change is recorded separately, as metadata.
        - A change of the index entries, of a blob or of the working tree remains a deviation.
      - **The record:** `S6_RECORD.json`, kept outside the repository, holds the outcome of every operation. A failed
        or interrupted operation is recorded too, with the hashes of whatever partial outputs exist, so that the stop
        rule never loses evidence.
      - **The processes of a reproduction (author, 2026-12-08, F-2 (a)).** S6 gives no general guarantee of ending a
        process tree. It checks that no orphaned process remains on the present reproduction path.
        1. The direct child of each reproduction is identifiable. Its command line holds the reproduction's own
           evidence folder (through `--out PATH/<file name>/produced.json`). Its process id and creation time are
           recorded while it runs.
        2. At a normal completion, the end of that child is confirmed.
        3. After a timeout or an intervention by the user, no running process connected with the reproduction may
           remain.
        4. If this check fails, the deviation is recorded before the evidence folder is made read-only.
        5. The evidence folder is not marked as a completed archive until the process check has passed.
        6. **The order (added after the second independent review, G-4):** the folder's hashes are taken, and the
           folder is made read-only, only after the process check has passed. The reason: a surviving process keeps
           writing, and a read-only attribute does not stop a handle that is already open. If the check fails:
           - the deviation is recorded first;
           - the remaining processes of the reproduction are waited for or ended;
           - the check is repeated before any hash is taken.

        - **The identifier.** An orphaned grandchild cannot always be traced to a parent that no longer runs, so a
          parent-id check alone is not enough. The check uses identifiers of the reproduction itself:
          - the process ids with their creation times, which guard against a reused id. They are recorded for the
            direct child and for every process whose recorded parent is a recorded process, sampled while the run
            lasts, never inferred afterwards from a parent id alone;
          - the evidence folder in a process's command line. The child's command line holds the resolved folder, which
            can differ from `PATH` as typed (a junction, a `subst` drive, a relative path). So the folder is searched
            for in its resolved form, without regard to case;
          - the two stream files themselves. A process that still holds a handle inherited from the child, such as an
            orphaned descendant, makes an exclusive opening of `stdout.txt` or `stderr.txt` fail. "Exclusive" means a
            Windows `CreateFileW` with `dwShareMode = 0`. Python's `open()` is not exclusive in this sense, and POSIX
            has no equivalent.

          The check passes when no recorded process is alive, no process names the folder, and both stream files open
          exclusively. A descendant could escape if it is born and orphaned between two samples, and holds no handle
          to the stream files (never inherited, or closed). That residual case rests on the static evidence below.
        - **The static evidence (designer, 2026-12-08; corrected after the second independent review, G-3).**
          - The static import closure of `audit.v06.dev_runner` has 99 project modules.
          - Five of them call `subprocess`:
            - `audit.subproc` and `audit.v03.subproc`, through `run_hash`, the hash subprocesses of the v0.2 and v0.3
              checks;
            - `audit.run_v02`, `audit.v03.run_v03` and `audit.prefreeze_check`, for git.
          - Three more reach those calls: `audit.per_world`, `audit.v03.per_world` and `audit.v03.checks`.
          - **Who calls them (corrected after the third independent review, H-3).**
            - Within the closure, these calls are made or reached only by:
              - the v0.2 and v0.3 runners (`audit.run_v02`, `audit.v03.run_v03`);
              - their per-world and check modules (`audit.per_world`, `audit.v03.per_world`, `audit.v03.checks`);
              - the v0.2 pre-freeze check (`audit.prefreeze_check`).
            - Outside the closure, they are called by the smoke scripts, by the v0.3 and v0.5 pre-freeze checks and,
              for `staged_blobs`, by `audit.v06.freeze`.
            - None of them is called by the four reproduction commands.
          - No module of this closure uses `multiprocessing`, `concurrent.futures` or `Popen`. Elsewhere in the
            project they occur: `audit/v06/plasmode/pool.py` uses `multiprocessing` and `ProcessPoolExecutor`, and
            `audit/v03/prefreeze_check.py` uses `subprocess.Popen`. Neither file is in the closure.
          - So on the present path no process tree arises, as far as a reading of the calls shows. This is not a
            proof at run time.
          - **Recorded errors:** the first statement of this evidence had two errors:
            - it said that no module under `audit/` or `tesaron/` uses `multiprocessing` or `Popen`. The search behind
              it matched no file, so it showed nothing;
            - it counted `audit.checks` among the modules that call or reach `subprocess`, because the search matched
              the parameter name `subprocess_hashes`.

            The second independent review found both errors. The conclusion stands on the corrected count.
        - **Reopening:** if a mechanism that starts subprocesses is added to the reproduction path, F-2 is reopened,
          and a protection at the operating-system level, such as a Windows Job Object, is considered.
      - **The S6 harness (designer's proposal, 2026-12-13, revised after the author's review of the same day;
        approved by the author on 2026-12-13 at the level of content, with the binding implementation rules below).**
        - **What was approved:** the architecture, K1–K4 (a), PowerShell 5.1 for the command lines, and K5 within its
          limits.
        - **What the approval rests on:** the designer's account. It is not a line-by-line review of this text.
        - **What it does not grant:** the real S6 operations.

        The harness records, orders and compares. It never writes into, deletes or changes the evidence of an
        operation.
        - **Commands:** `s6 baseline`, `s6 launch OP`, `s6 close OP`, `s6 decide --file DECISION` and `s6 verify`.
          Each runs one step. None starts an operation other than the one named, and none starts the next.
        - **The tools (K1 (a)).**
          - They live outside the repository, in `E:\Claude Projects\Tesaron_s6_tools\`, with their tests.
          - `baseline` copies the sources and the tests, with their SHA-256, into the evidence area
            (`00_baseline\tools\`). Every later command runs from that copy, checks its files against those hashes
            before it does anything, and otherwise refuses. `verify` makes the same check; being read-only, it
            reports a difference as a problem and writes nothing (S-9, 2026-12-14).
          - **The archive root (S-3, 2026-12-14):** every command resolves the archive root once (for `baseline`, after
            creating it) and builds every path from the resolved form. The baseline records both the typed and the
            resolved form; a later command that changes the archive refuses without changing anything if its
            resolved root differs. `verify` only reports such a difference and goes on, since reading a moved or
            copied archive is a legitimate use. The child gets only resolved, absolute paths.
          - **The interpreter (S-10, 2026-12-14):** `baseline` and `launch` refuse unless the running interpreter is
            CPython 3.14.2 outside a virtual environment; `launch` also refuses unless it is the executable recorded
            at the baseline. A virtual environment's `python.exe` is a redirector that would start the real
            interpreter as a grandchild, outside the identities of "The launch".
          - Dependencies:
            - the Python standard library with `ctypes`. From kernel32: process and thread snapshots, process times,
              process and thread handles, `ResumeThread`, `TerminateProcess` and `CreateFileW`;
            - for command lines, Windows PowerShell 5.1 with `Get-CimInstance Win32_Process` ("Command lines",
              below).

            Their versions are recorded.
        - **Two areas of the archive** `E:\Claude Projects\Tesaron_arsiv\<date>_s6\`:
          - **The evidence area:**
            - its folders: `00_baseline\` and one folder per operation, from `01_devcounts\` and `02_dryrun\` to
              `03a_…`–`03d_…`. Each reproduction folder has `keep\` for `--keep-dir`;
            - its content: the outputs, stdout and stderr, the process samples and the snapshots;
            - its protection: when an operation is closed, each of its files gets the read-only attribute. On
              Windows that attribute protects files, not folders. The protection that counts is that the SHA-256 of
              every file is in the event log.
          - **The control area** `control\`:
            - `S6_EVENTS.jsonl`, to which events are only appended;
            - `S6_RECORD.json`, derived from it and rewritten, atomically, after each command;
            - `errors\`, for the error reports that cannot go into the log;
            - a lock file, held while a command runs.
        - **The event log (K2 (a)).**
          - **The format:** one event per line, as canonical JSON with the fields `seq`, `time_utc`, `op`, `kind`,
            `data` and `prev_sha256`. Canonical means:
            - UTF-8 without a BOM, and ASCII only;
            - sorted keys, no whitespace between tokens, and one LF at the end of the line;
            - no duplicate keys, no `NaN` or `Infinity`, and no floats at all. Durations are integer nanoseconds of
              the monotonic clock; times are UTC strings with microseconds.
          - **The chain:** `seq` starts at 1 and rises by one, with no gap and no repeat. `prev_sha256` is the SHA-256
            of the previous line's bytes, its LF included; for the first event it is 64 zeros.
          - **Appending:** each command verifies the whole chain before it appends. A line is appended, flushed and
            synced before the command goes on.
          - **A damaged log:** a broken chain, or a last line that lacks its LF or does not parse, makes every
            command refuse with exit code 2 without appending anything. Nothing is cut off or repaired.
            - Every command that changes the archive writes the error to `control\errors\` and to stderr. The same
              holds when such a command cannot append an event or write a file while it works: a report, exit code 2,
              no traceback (S-6, 2026-12-14). If `launch` can no longer write the log while its child runs, it ends
              the child and every recorded descendant that still lives, parents first, through the handles it holds
              or by identity checked again, since nothing more of its supervision could be recorded; the report
              lists each identity and the outcome. No other process is ended. A failed process snapshot is recorded
              as an observation problem, and supervision goes on.
            - `verify` is read-only and writes nothing into the archive: it does not change an event, does not
              write to `control\errors\`, and does not cut off or repair the log. It writes the explanation to stderr
              and exits with code 2 (author, 2026-12-14, question 4).
          - **What the chain does:** it makes a later change to the log detectable. It does not stop someone who
            changes the whole archive from computing a new chain. It is a log that its hashes make verifiable, not a
            protection against tampering.
          - **The record:** `S6_RECORD.json` (UTF-8, sorted keys, two-space indent, a final LF) is derived
            deterministically from the log. `verify` derives it again and compares the bytes.
          - **The files of the operations (T-3, 2026-12-14):** for every operation with a `hashed` event, whether or
            not its archive is complete, `verify` checks each file against its recorded SHA-256 (from `hashed`,
            `hashed_extra` and `snapshot_after`), and that it is read-only if a successful `readonly` was recorded
            after the event that recorded it (round eleven, Y-5; for an operation with `archive_complete`, every
            file is read-only).
        - **The launch, with no unrecorded window.**
          1. `launch` checks its preconditions (below), takes the snapshot before, and appends `launch_intent`.
          2. It creates the child suspended (`CREATE_SUSPENDED`), directly with the resolved `python.exe`, not
             through `py`.
          3. It reads the child's identity and command line and appends `launched`.
          4. Only then does it resume the child's thread.
          5. If `launched` cannot be written, the child is never resumed. It is terminated, and the failure is
             reported as for a damaged log.
          - **What `launch_intent` holds (binding rule A, author, 2026-12-13):**
            - its readable `time_utc` and the same moment as a 64-bit Windows FILETIME, in 100-nanosecond units;
            - the raw command-line string exactly as it is passed to `CreateProcessW` (not an argument list);
            - `lpApplicationName`, the working directory and the environment, in separate fields. How the
              environment is recorded is set in "The environment" below (author, 2026-12-14, question 3);
            - the launcher's own identity, the outer limit and the operation's `launch_id`.
          - **Resuming:** `ResumeThread` counts as successful only if the previous suspend count it returns is
            exactly 1. A count of 0, or one greater than 1, is not the expected transition: the launch is not
            successful, and the child is terminated.
          - **The `launch_id` (binding rule B, author, 2026-12-13):**
            - every launch gets a unique `launch_id` (a random 128-bit value, in hexadecimal);
            - it travels in the child's observable command line as the interpreter option `-X s6_launch_id=<id>`.
              CPython keeps such an option in `sys._xoptions`; it does not enter the target module's `sys.argv` and
              changes nothing that it computes;
            - the designer checked on 2026-12-13 that Python 3.14.2 accepts the option silently, also under
              `-W error`, with `-m`. A wrapper is not needed. If it ever were, a wrapper would remove the identifier
              before the target's argv, as the author allowed;
            - this is an interface of CPython: `sys._xoptions` belongs to CPython, not to the language. The harness
              relies on it for the pinned CPython 3.14.2 only (recorded at the author's request, 2026-12-14).

          Three cases of an unexpected end:
          - **The launcher ends unexpectedly:** the outer limit is no longer enforced. `close` never reads a missing
            `ended` as a success; the operation is at most "interrupted".
          - **It ends before `launch_intent` is durable (S-1, author, 2026-12-14, (a)).** The folder and
            `snapshot_before` may exist, but under rule C no child was created. `close OP` accepts this case only if
            OP is exactly the operation that `launch` would accept now. It records `launch_interrupted`, runs the
            process check (with no recorded identity, the folder searched in command lines, and the stream files
            probed only if they exist), hashes the files, makes them read-only (`readonly`), records the verdict
            "interrupted", stops the sequence, and records `archive_complete`, in this order. There is no snapshot
            after and no success condition: the operation never ran. If the process check still fails after the
            termination rule, the verdict is "deviation" and there is no `archive_complete`.
            - Like `launch_intent`, the start of this close (its `close_started`) and the event `launch_interrupted`
              consume the decision that allowed the launch: under a continuation, the operation continued past counts
              as skipped (T-1, 2026-12-14). Otherwise the next decision would name that operation again, whose folder
              exists, and no command could go on. The start of the close is enough, so that a close interrupted
              between `close_started` and `launch_interrupted` leaves no such dead end either (found by the designer
              while preparing the third review).
            - This case is not the same as an end WHILE `launch_intent` is written. A partial last line is a damaged
              log ("The event log"): every command refuses, nothing is repaired, and no recovery is tried.
          - **It ends between `launch_intent` and `launched`.** `close` recovers the child only if exactly one process
            meets all of these together:
            1. its command line holds the `launch_id` exactly;
            2. its raw command line equals the recorded one;
            3. its creation time, a FILETIME from `GetProcessTimes`, is later than the FILETIME of `launch_intent`.

            Such a process is recorded as (PID, creation time) in a distinct event, `recovered_suspended_child`.
            Under rule C it was never resumed: it has not run and cannot end by itself, so waiting for it serves
            nothing. As an explicit exception to the waiting of the termination rule (author, 2026-12-14,
            question 2 (a)), `close` at once:
            1. checks that identity again and ends only it with `TerminateProcess`, with no waiting period.
               `ResumeThread` is never called on it;
            2. confirms from the process table that the identity no longer lives;
            3. then runs the process check as usual.

            This launch is not successful. With no `ended`, its verdict is "interrupted". If the identity cannot be
            ended, or still lives, it stays a recorded identity: the process check fails and the usual path follows
            (a permanent deviation, the termination rule, the repeated check).

            If no process qualifies, or more than one does, nothing is ended on a guess: the recovery is recorded as
            an unresolved deviation, and the archive is not completed. The recovery is also unresolved, with nothing
            ended, if a process that matches cannot be opened or verified, or if a process with a null or empty
            command line was created after `launch_intent` and has the launcher as its parent: either could be the
            child (S-8, 2026-12-14).
        - **Process identity:**
          - a process is the pair (PID, creation time), the time from `GetProcessTimes`, because Windows reuses PIDs;
          - every edge of the recorded tree joins two such identities. A process is recorded as a descendant only if
            its parent PID belongs to a recorded identity that is alive at the sample and was created before it. A
            parent PID alone never makes an edge.
          - **A PID reused between the snapshot and the reading of the creation time (S-5, 2026-12-14):** a candidate
            created later than a FILETIME taken right after the snapshot is not the snapshot's process; and when its
            CIM row exists, its `ParentProcessId` must equal the recorded parent's PID. A candidate that fails either
            is rejected: it is never recorded as an identity and never ended.
          - **Handles held from discovery (S-2, author, 2026-12-14):** when `launch` discovers a descendant, it opens a
            handle to it (with `SYNCHRONIZE`), checks the creation time with `GetProcessTimes`, and holds the handle
            until the process is seen to have ended, or the command ends. A process object stays signalled after the
            process ends, so the handle tells whether that very process has ended; a PID opened again later could
            already be another process. `close`, a separate process, opens by identity (PID and creation time).
        - **Sampling:** a process snapshot (`CreateToolhelp32Snapshot`) every 2 s while the child runs.
          - Two-second process snapshots do not guarantee that every descendant is observed.
          - A process that starts and ends between two samples may be missed. It may leave descendants whose
            ancestry cannot be reconstructed from the recorded observations.
          - The process check therefore does not guarantee a complete process tree.
        - **Command lines (author, 2026-12-13, (a)):** read with `Get-CimInstance Win32_Process` in Windows
          PowerShell 5.1, a recorded external dependency.
          - **The call:**
            - the path and full version of `powershell.exe` are recorded;
            - it runs with `-NoProfile -NonInteractive`;
            - the query asks only for `ProcessId`, `ParentProcessId`, `CreationDate` and `CommandLine`
              (`-Property`, so that WMI selects only these fields; S-7, 2026-12-14);
            - the result comes back structured, as JSON in UTF-8, with `CreationDate` as a FILETIME integer. A table
              view is never parsed.
            - A row is joined to a process identity by its PID and by the creation time, to the microsecond, which is
              the precision of `CreationDate`.
          - **A failed query:** a non-zero exit, output that does not parse, or a missing field. The process check
            fails: "not determined" counts as failed.
          - **An empty `CommandLine`:** Microsoft defines the value as present "when applicable", so null or empty
            does not always mean that the query failed. The rule:
            - for a recorded identity of S6, or a candidate for recovery, it makes the process check fail;
            - for any other process, the value is recorded as null, never dropped silently. Such a process cannot
              name the folder, and it does not by itself make the check fail.
          - **A missing row for a recorded identity (S-2, author, 2026-12-14, (a) with conditions).** A short-lived
            descendant can be seen by one sample and end before its command line is read; the dry run's version lock,
            for one, runs several short `git` processes.

            | The state | The record and the result |
            |---|---|
            | no CIM row; a handle of the same identity shows that it has ended | `command_line: null`, `ended_before_read: true`; not a failure of the check |
            | the PID now belongs to another process (its creation time differs), or the PID is gone | the recorded process has ended (`ended_before_read: true`); the new process is never ended |
            | the process still lives, and its command line cannot be read | the check fails |
            | the handle cannot be opened, or the state cannot be determined | an unresolved observation; the check fails |
            | the whole CIM query fails | an observation error; that query never counts as a successful check |
        - **The stream files:** the check opens each stream file of the operation with `CreateFileW`, access
          `GENERIC_READ`, share mode 0 and `OPEN_EXISTING`.
          - Success: at that moment no other handle to the file is open.
          - `ERROR_SHARING_VIOLATION` (32): a handle is open, and the check fails.
          - Any other error, such as access denied or file not found: the observation failed, and the check fails.

          This checks how these files are shared; it is not an inventory of kernel handles.
        - **The order in `close`** (the order of the read-only step and the verdict changed by the author on
          2026-12-14, S-4 (a)):
          1. The process check, with the three identifiers of "The processes of a reproduction".
          2. If it passes at the first attempt, in this order:
             - the hashes of every file of the operation (`hashed`);
             - the snapshot after, and its difference from the snapshot before (`snapshot_after`). It comes before
               the success conditions, because the condition "the content snapshot unchanged" uses the difference;
             - the success conditions (`conditions`). The verdict is now computed in memory only, not recorded;
             - the read-only attribute, set idempotently (a file already read-only is fine, and every file is
               checked afterwards), then the event `readonly`, which records success or failure;
             - the event `verdict`. If the read-only step failed, it is "deviation", with the cause "an error while
               archiving (read-only)" at priority 1;
             - for a verdict other than "success", `sequence_stopped`, before `archive_complete`;
             - `archive_complete`, only if the read-only step succeeded and nothing else stands against it.

             - `close_ended`, last.

             So an interruption at any point before `close_ended` leaves a close that has not finished, handled
             below as an interrupted close; it can never produce an `archive_complete` afterwards.
          3. If it fails at the first attempt:
             - a permanent deviation is recorded first (`deviation_recorded`);
             - the termination rule applies;
             - if the repeated check passes, step 2 follows, but the verdict is "deviation";
             - if it fails again, no hash is taken, no read-only attribute is set and there is no
               `archive_complete`. The sequence is stopped and the author is told, because a process may still be
               writing.
        - **What the repeated check judges (S-2, author, 2026-12-14).**
          - The first check fails if any observation failed while the operation ran, a past failed query included;
            that failure is a permanent cause of a deviation and is never erased.
          - The repeated check, after the termination rule, judges only the present state, which the termination
            rule can change:
            - a new, successful, full CIM query, searched for the folder in every command line;
            - a process snapshot that the check takes itself, and no failed snapshot in the termination rule of the
              same command: the sample after the terminations is the only way to find descendants started just
              before a process was ended (T-2, 2026-12-14);
            - no recorded identity alive, by handle and identity;
            - the stream files free.

            (A live recorded identity whose command line cannot be read fails the sampling and the first check; in
            the repeated check no recorded identity may live at all.)
          - If a whole CIM query failed and the handle shows that the process has ended, both are recorded: the
            record gets `ended_before_read: true`, and the failed query stays an observation error that makes the
            first check fail.
          - A past observation failure therefore does not block archiving once a later, complete check shows that no
            process can still write. If that last CIM query also fails, or the process table cannot be read
            reliably, there is no `archive_complete`.
        - **A `close` after an interruption, and a repeated `close` (S-1, author, 2026-12-14, (a)).**
          - **The end of a close (T-5, 2026-12-14):** every close that finishes, on every path, records `close_ended`
            as its very last event, after `archive_complete` where there is one. A close is finished exactly when a
            `close_ended` follows its `close_started`. (Before, the end was read from `sequence_stopped`, which a
            close does not write again when the launcher had already stopped the sequence.)
            - A second or later close (an interrupted or a repeated close) that itself ended without `close_ended`
              is recorded: the next close notes it as `previous_close_interrupted` in its first event. Its own
              steps are idempotent, so nothing is lost (V-2, 2026-12-14).
            - The one exception: a close that ended between `archive_complete` and `close_ended` has archived
              everything. A later `close` refuses as for a closed archive, and notes `close_ended_missing` in its
              refusal; the missing `close_ended` only shows that the command ended after archiving (V-3,
              2026-12-14).
          - **The close was interrupted:** `close_started` exists without a later `close_ended`. The completion of
            the close cannot be assumed, so the new `close`:
            1. records `close_interrupted`;
            2. tries rule B again if the child was never launched and no recovery was resolved. If a child was
               recovered but its end was not confirmed, it is ended at once, as rule B requires, not under the
               waiting of the termination rule (U-3, 2026-12-14);
            3. runs the process check, the termination rule and the repeated check, as above;
            4. if the last check passes: hashes the files if they are not hashed yet; records in `hashed_extra` the
               SHA-256 of every file that no recorded hash covers, such as a `snapshot_after.json` written just
               before an interruption (T-3, 2026-12-14); and sets the read-only attribute idempotently, with the
               event `readonly`;
            5. records the verdict "deviation", with the cause "the close was interrupted" at priority 1, unless a
               verdict was recorded before; a verdict is never written twice;
            6. stops the sequence.

            There is never an `archive_complete` on this path, so a continuation is refused; only a rerun or a stop
            can be decided.
          - **A repeated close:** a close that ended (`close_ended`) without `archive_complete` (a repeated check
            that failed, an unresolved recovery, an error while archiving) can be run again. It records
            `close_repeated`, tries rule B again under the same condition (with the immediate end of a recovered
            child), and runs the process check, the termination rule and the repeated check. If the last check
            passes, it hashes the files if needed, records `hashed_extra` for any file not covered, and sets the
            read-only attribute. It writes no verdict and no `archive_complete`. Its only purpose is to
            re-establish that no process can still write, and to protect the evidence.
          - **A resumed evaluation (author, 2026-12-15, K2 (a); round ten).** A normal close whose evaluation of
            the 01 gate could not run (`gate_check_failed`) has recorded the hashes and the snapshot after, but no
            `conditions`, no verdict and no `archive_complete`; it has set the read-only attribute and ended with
            `close_ended`. The next `close` of that attempt:
            1. records `close_resumed`, which begins a close as `close_started` does: if it is interrupted, the
               close after it is an interrupted close, as above;
            2. runs the process check, the termination rule and the repeated check, as in a normal close;
            3. records `hashed_extra` for any file that no recorded hash covers;
            4. compares the repository with the attempt's snapshot before, the state of the launch ("The repository
               before an evaluation of the gate"; round eleven compared with the snapshot after, round twelve with
               the snapshot before); if it cannot, or if they differ, step 6 follows with no evaluation;
            5. evaluates the success conditions again, with the difference of the snapshots that the first close
               recorded. The snapshot after is not taken again, and no evidence is produced again. Before the
               result is recorded, the repository is compared with the snapshot before once more (rule 7 of "The
               repository before an evaluation of the gate"); a difference leads to step 6;
            6. if the mechanism fails again: `gate_check_failed`, the read-only attribute, `close_ended`, exit code
               1. It can be tried again;
            7. otherwise it ends as a normal close from the conditions on: `conditions`, the read-only attribute,
               the verdict, `sequence_stopped` when it applies, `archive_complete`.

            The same path follows a first close whose snapshot after differed from the snapshot before: the gate
            was not evaluated there, and (G) evaluates once the repository is back in the state of the launch, with
            a verdict that keeps the deviation of the first close. After a decision to stop, the resumed evaluation
            is not chosen: the `close` is a repeated close ("A stop while an evaluation is pending").
          - **A closed archive:** a `close` after `archive_complete` refuses.
          - **An operation that never had `launch_intent`:** its `close` also records `close_started`, so a second
            `close` of it follows the two paths above. For it, rule B is never tried (there was no intent) and there
            is no recorded identity: the process check searches the folder in command lines and probes the stream
            files only if they exist.
          - **The limit of recovery:** all of this needs a valid event chain. With a damaged log, for instance a
            partial line left while `launch_intent` or `close_interrupted` was written, every command refuses and
            reports ("The event log"); nothing is repaired, no recovery is tried, and the archive is not completed.
        - **The verdict (author, 2026-12-14, question 5).** When several causes meet in one operation, the first row
          that applies gives the one verdict:

          | Priority | Cause | Verdict |
          |---|---|---|
          | 1 | the process check failed at the first attempt (and, under the rules above, a recovery that stays unresolved, a failed launch, an error while archiving, or an interrupted close) | deviation |
          | 2 | no `ended`, or the outer limit reached | interrupted |
          | 3 | a success condition does not hold | deviation |
          | 4 | none of these | success |

          - Every cause that applies is recorded separately in the verdict's `reasons`, in this order, not only the
            one that gives the verdict.
          - A first process check that failed keeps the verdict at "deviation" even when the repeated check passes:
            a later clean-up does not undo what the first check found.
        - **The termination rule,** one rule for the outer limit and for a failed process check.
          1. The trigger is recorded: the outer limit of the child's run time reached in `launch`, or a failed process
             check in `close`.
          2. At most three rounds follow, each in two steps:
             - the rule waits up to 5 minutes on the monotonic clock, checking every 10 s, for the recorded processes
               to end by themselves;
             - it ends with `TerminateProcess` the recorded identities that remain (and a child recovered as in "The
               launch"), parents before their descendants. Then it samples again for new recorded descendants.
          3. The rounds stop as soon as no recorded process remains.
          4. Then `close` repeats the process check.

          The waiting is therefore at most 15 minutes in all. The time of the termination calls and of the checks is
          added to it. A process is never ended unless it is a recorded identity, or a child recovered under rule B.
        - **The outer limits (K4 (a)):**
          - they cover the child's run time, from its resumption to its end, on the monotonic clock: 2 hours for the
            development counts, 1 hour for the dry run, and 7 hours for each reproduction, above the tool's own
            6 hours;
          - they are administrative upper limits fixed in advance, not measured run times;
          - the work of `close` lies outside them. Its only waiting is the 5 minutes of the termination rule, and the
            short bounded wait (10 s) for a recovered suspended child to vanish after `TerminateProcess`.
        - **The environment (K3 (a)):**
          - the child's environment is a copy: the parent's environment without `PYTHONPATH`, `PYTHONSTARTUP` and
            `PYTHONHOME`, plus `PYTHONPATH` set to the repository, `PYTHONDONTWRITEBYTECODE=1` and
            `PYTHONUNBUFFERED=1`;
          - the harness's own environment is not changed, and the difference is recorded in `launch_intent`;
          - unbuffered output does not change what the operations compute, but it may change their timing. Timing
            enters no compared value: `runtime_seconds` is the one ignored path.
          - **How the environment is recorded (author, 2026-12-14, question 3 (a), with an allowlist of exact
            names):** the environment may hold secrets, also inherited from the session, and the archive may one
            day be shared. The child's environment itself does not change; only its record does.
            - `launch_intent` holds the names of all variables of the child's environment.
            - A value is in plain text only for:
              - the variables the harness sets (`PYTHONPATH`, `PYTHONDONTWRITEBYTECODE`, `PYTHONUNBUFFERED`), with
                the harness's own values;
              - a fixed list of exact names: `PYTHONHASHSEED`, `PYTHONUTF8`, `PYTHONIOENCODING`, `PYTHONWARNINGS`,
                `PYTHONOPTIMIZE`, `PYTHONSAFEPATH`, `PYTHONNOUSERSITE`, `PYTHONDEVMODE`, `PYTHONINTMAXSTRDIGITS`,
                `PYTHONMALLOC`, `PYTHON_GIL`, `PYTHON_JIT`, `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`,
                `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS`, `NUMBER_OF_PROCESSORS` and `PROCESSOR_ARCHITECTURE`.
                Their values are flags or numbers that can change how Python or the numerical libraries behave;
                they are not paths or identities (list chosen by the designer within the author's rule). A name
                matches only as a whole name, compared in upper case as Windows does; there are no prefixes and no
                patterns (the author rejected `PYTHON*`).
            - Every other value is recorded only as the SHA-256 of its bytes in UTF-8, unchanged: no trimming, no
              change of case, no normalisation (a value that is not valid Unicode, a lone surrogate, is encoded code
              unit by code unit, as Python's `surrogatepass` does, so that no value is refused or altered). This
              includes `PATH`, `TEMP`, `TMP` and `TRUTH_GATE_DIR`, which can reveal user names or private folders;
              each could be added to the list only by a separate decision.
            - A variable that the harness removes, and an inherited value that a variable set by the harness
              replaces, are recorded the same way, by SHA-256 only.
            - **The hash is a fingerprint, not a protection of privacy.** It shows whether two values are equal and
              whether a value changed. A value with few possible forms can be guessed from its hash.
            - The raw environment reaches no other place: not the command files, the event log, the record,
              `control\errors\`, or stdout and stderr.
        - **The snapshot** (taken before and after each operation).
          - **Content**, where any change is a deviation:
            - in the repository: the SHA-256 of every file outside `.git`, whether tracked, untracked or ignored;
              the bytes of `.git/index`; HEAD and the refs; `git ls-files -s`; the status, with ignored and untracked
              files, caches off and `GIT_OPTIONAL_LOCKS=0`; and the verification of the earlier manifests
              (115/177/225);
            - in the truth-gate checkout: the SHA-256 of every file outside `.git`; HEAD; `git ls-files -s`; the
              status; and the three identity checks of the tag.
          - **Metadata, recorded apart:** the bytes, size and time of the truth-gate checkout's `.git/index`. A change
            is allowed only during the dry run, whose version lock runs `git status` there. Elsewhere it is a
            deviation.
          - **Size, on 2026-12-13:** about 25,400 files and 50 MB in the repository outside `.git`, and about 6,100
            files and 135 MB in the checkout.
        - **Preconditions of `launch`:** each failure is refused with exit code 2 and the event `launch_refused`.
          With a damaged log the refusal is not appended ("The event log").
          - the baseline is missing;
          - the previous operation is not closed with "success" and `archive_complete`, unless a continuation
            allows the launch ("After a deviation");
          - the sequence is stopped;
          - the operation's folder exists;
          - the tools differ from their copy;
          - the interpreter is not the one of "The tools" (S-10);
          - under a rerun or a continuation: the last process check of the stopped operation's last attempt did not
            pass, or there was none (S-1, the author's limit, 2026-12-14). A decision alone does not start a new
            operation while a process of the old one might still write into its evidence. The way forward is to
            run `close` on the old operation again ("A repeated close"), until a check passes. Under a decision, the
            refusals are reported in this order: the blocking finding, then the conditions of a complete result in
            the order of their table ("After a deviation"), a missing `archive_complete` for a continuation, then
            this limit. The `close` of an operation whose launch ended before `launch_intent` is
            not subject to this limit: it starts no process;
          - the files of the archive differ from their recorded hashes (`evidence_changed`, below);
          - an evaluation of the 01 gate is pending (`gate_evaluation_pending`: "When the check itself cannot run").
          - **The integrity of the archive (author, 2026-12-15, K3; X-2 of the fifth review).** `launch`, `close`
            and `decide` each make, under the lock and before anything else of their own, the check of the evidence
            that `verify` makes for every operation: each file that `hashed`, `hashed_extra` or `snapshot_after`
            records still has its SHA-256; an operation with `archive_complete` has no file that the log does not
            list, and all its files are read-only. For an operation that is not closed, a recorded file must be
            read-only only if a `readonly` event with `ok: true` came after the event that recorded it (round
            eleven, Y-5 of the sixth review: a file recorded by `hashed_extra` after the last read-only step, and
            left writable by a close that stopped or was interrupted before its own read-only step, no longer
            blocks every command for good; its hash is still checked). Any difference, or a file that cannot be
            read, refuses the command (`evidence_changed`, exit code 2, the refusal event of the command). So a
            file changed between an interrupted close and its repetition is never evaluated, and no decision or
            launch rests on evidence that has changed. The harness repairs nothing.
          - **The order of the refusals of `launch` (U-3 of the fifth review; round ten).** When several apply,
            the first in this order is reported:
            1. `baseline_missing`, `tools_differ`, `evidence_changed`, `interpreter`, `unknown_operation`;
            2. `sequence_stopped` after a decision to stop;
            3. `gate_evaluation_pending`, for every operation;
            4. `s63_gate_blocked`, for an operation after 01;
            5. `sequence_stopped` while a decision is awaited;
            6. under a rerun: `not_authorized`, then the limit on reruns (`previous_processes_not_cleared`);
               under a continuation: the reasons of "After a deviation" in the order of their table,
               `not_authorized`, then the limit on reruns; with no decision: `sequence_complete`, then
               `previous_not_complete` or `not_next_operation`;
            7. `s63_gate_unknown`, for an operation after 01, last: only where the launch would otherwise be
               accepted;
            8. `folder_exists`, `snapshot_failed`.

            The gate is therefore never passed: when it is unknown, a launch after 01 is refused on every route,
            and the reason reported may be an earlier one in this order.
        - **After a deviation:** every launch is refused until `decide` records the author's decision, its text and
          SHA-256 included. The decision is a rerun in a new folder (`…_r2`), a continuation, or a stop.
          - **The decision file:** UTF-8 text whose first non-empty line is `DECISION: rerun NAME_rN`,
            `DECISION: continue` or `DECISION: stop`.
          - **A continuation (author, 2026-12-14, question 1 (a)).** Two things are kept apart:
            - the verdict of an operation (success, deviation or interrupted), which never changes;
            - the decision about the sequence: the author's permission to launch the next operation despite the
              recorded deviation.

            A continuation does not turn the verdict into a success. It only lets the next operation be launched;
            the stopped operation stays recorded with its verdict. `decide` refuses a continuation (exit code 2 and
            the event `decide_refused`):
            - if the stopped operation has no `archive_complete`, for instance because the repeated process check
              failed, or for any other reason. A process may then still be writing, and the sequence cannot go on;
              only a rerun or a stop can be chosen;
            - if any attempt of the stopped operation (`01`, `01_r2`, …) carries the blocking finding
              `S63_BLOCKING`, even when the last attempt deviated for another reason. A continuation never passes a
              normative block silently; lifting one needs a separate methodological decision, and the harness has
              no way to do it;
            - unless the stopped attempt has a complete result (author, 2026-12-14, U-1 (b), completed by V-1 (a)).
              The author separates two completions:
              - the archive is complete: no process can still write;
              - the operation is complete: it really ran and ended, and its result was recorded in full.

              A continuation needs both, so all of these must hold for the stopped attempt:

              | Condition | Refusal if it does not hold |
              |---|---|
              | a `resumed` event: the child ran | `operation_never_ran` |
              | an `ended` event | `operation_not_ended` |
              | that `ended` not caused by the outer limit | `outer_limit_reached` |
              | a complete `conditions` event: every item of the operation's kind is present | `conditions_incomplete` |
              | for 01, `all_at_least_two` evaluated: a validated evaluation ("The 01 gate"), whose value is the JSON integer 0 or 1 (`false` and `true` are not accepted) | `block_not_evaluated` |
              | `archive_complete` | `continue_needs_archive_complete` |

              A condition that failed is not a condition that was never evaluated. A dry run that ran, ended and
              failed a condition, with its result recorded in full, can be continued past by an explicit decision
              if nothing else stands against it. But if `01_devcounts` never ran, or ran without writing a readable
              `DEV_COUNTS_F4.json`, `all_at_least_two` is unknown. The absence of `S63_BLOCKING` would then not show
              that the block is absent; the condition was never evaluated, and the operation cannot be skipped. For
              such an operation only a rerun or a stop can be decided. This covers a launch that ended before
              `launch_intent`, a failed launch, a recovered child that was ended while still suspended, a child
              that reached the outer limit or lost its launcher, and an operation whose result was recorded only in
              part.

            `launch` checks these conditions again under a continuation and refuses if any fails.
        - **The 01 gate, a monotonic blocking condition (author, 2026-12-14, U-1 to U-3 of the fourth review).**
          `S63_BLOCKING` is not only the result of one attempt; it is a gate for the whole S6 sequence. Once it is
          established, no later event of the same sequence removes it. Only a separate and explicit methodological
          decision may authorise a new protocol; the harness offers no way to lift it.
          - **A validated evaluation.** For an attempt of 01, `all_at_least_two` counts as evaluated only if all of
            these hold:
            1. the SHA-256 of `DEV_COUNTS_F4.json`, computed independently, equals the one the tool printed;
            2. in a fresh process, the document passes the tool's own checks: canonical form, the allowlist of its
               keys and the types of its values;
            3. its gate agrees with its own raw counts: the tool's own computation of the gate, applied to the
               document's draws, gives the gate that the document records. The number of draws checked is also the
               expected one;
            4. the value is a JSON integer, exactly 0 or 1.

            An evaluated 0 is `S63_BLOCKING`; an evaluated 1 is clear. Anything else is not evaluated: a boolean,
            a float or text, and also a 0 or a 1 from a document that fails 1 to 3. A value from a document that
            cannot be trusted can never be used to pass the gate.
          - **The state of the gate,** derived from the event log over every attempt of 01:
            - **blocked:** an attempt has an evaluated 0, or carries `S63_BLOCKING`;
            - **unknown:** otherwise, an attempt that was launched has neither a validated evaluation nor the
              classification `no_result_recorded` (below), or no attempt has an evaluated 1;
            - **clear:** otherwise: no attempt is blocking or unresolved, and at least one attempt has an evaluated
              1.

            An attempt counts as launched if it has the event `launched` (author, 2026-12-15, K1 (b); X-1 of the
            fifth review). `resumed` is not enough: the harness may end after `ResumeThread` and before `resumed`
            is written, and the child then runs although the log does not say so. An attempt without `launched`
            never ran: by rule C the child is not resumed before `launched` is durable. Such an attempt is ignored.
          - **Every route past 01 needs a clear gate:**
            - a continuation past 01: refused as `blocking_finding` (blocked) or `block_not_evaluated` (unknown);
            - the launch of any operation after 01, by the ordinary path, under a continuation, or under a rerun of
              a later operation: refused (`s63_gate_blocked`, `s63_gate_unknown`), independently of any decision;
            - the success of a later attempt of 01: its verdict stays "success", but the operation is not accepted
              and the sequence is stopped, with the reason "S63_BLOCKING (an earlier attempt)" or "01 gate unknown
              (an earlier attempt)". A rerun can still be run, to diagnose or to confirm, but its success does not
              remove an earlier block. A stop is always possible.

            The author's reason: 01 is deterministic. A 1 after a 0 does not make the 0 invalid; it is an
            inconsistency that needs an explanation. A rerun cannot be used to erase or overrule an earlier finding.
          - **Recovering the evaluation of an earlier attempt (U-2).** An attempt of 01 that ran but whose result
            was not evaluated (its close stopped before the conditions, or was interrupted) is unknown. A later
            `close` of it can complete the evaluation from the archived evidence, in this order:
            1. the process check shows that no process can still write;
            2. the SHA-256 of `DEV_COUNTS_F4.json` is computed;
            3. it is compared with the SHA-256 the tool printed;
            4. the document is validated as above, in a fresh process;
            5. `all_at_least_two` is read from the validated document;
            6. the evaluation is recorded as the event `block_evaluation`, tied to that attempt.

            A 0 gives `S63_BLOCKING`; a 1 is evaluated. A missing or corrupt file, a hash that does not match, or
            a failed validation leaves the attempt unknown, and the gate stays closed. A passing failure of a close
            thus need not become a permanent dead end, but missing evidence is never read as a success. Since round
            ten, step 2 also compares the hash with the one the log recorded when the files were archived
            ("The bytes that are evaluated", below).
          - **An attempt with no recorded result: `no_result_recorded` (author, 2026-12-15, K1 (b)).** What can be
            shown is not that nothing was ever computed in memory. It is that no auditable result ever reached a
            durable record. An attempt is classified `no_result_recorded` only if all three conditions hold, in an
            evaluation that comes after the last process check of the same close has passed:
            1. the folder has no `DEV_COUNTS_F4.json`;
            2. the event log records no SHA-256 for that document, in any hash event or evaluation of the attempt;
            3. the captured stdout, captured in full, has neither the `sha256` line nor the line that reports the
               value of the gate.

            Further limits, each of which leaves the attempt unknown:
            - the process check of the close has not passed: the classification is not made at all;
            - the stdout is missing, cut off or not reliably captured. It counts as captured in full only if the
              harness created the file before the child (`launched` implies this), the log recorded its SHA-256
              when the files were hashed, and the bytes read now have that hash;
            - a partial document, a temporary file or any other output that cannot be trusted is present.

            **Two details set by the designer (round ten), both on the side of caution:**
            - condition 3 is applied in its strict form: the captured stdout must be empty, 0 bytes. The real tool
              writes nothing to stdout before the document exists: `run` prints the gate line only after
              `write_new`, `main` prints `wrote` and `sha256` after `run`, and the modules it imports print
              nothing. This form contains the author's rule, and it also catches a line that was cut in the
              middle;
            - "any other output" means any entry of the folder other than the harness's own five files
              (`snapshot_before.json`, `stdout.txt`, `stderr.txt`, `process_samples.jsonl` and
              `snapshot_after.json`), a subfolder included.

            **`no_result_recorded` does not open the gate.** Such an attempt adds nothing to the state of the gate.
            A new attempt of 01 can be run, but 02 cannot be launched until an attempt has a validated 1. A
            validated 0 in any attempt still makes `S63_BLOCKING` permanent. The classification allows a rerun
            without turning an unknown result into a clear one.

            **What remains (recorded as a residual risk).** The classification shows that no evidence was kept
            that could be checked. It does not prove that the file never existed at any moment. In the narrow
            case where the tool wrote the document and was ended before it printed anything, and an outside actor
            then deleted the document before the close, the attempt would be classified `no_result_recorded`.
            The author accepts this risk; it does not open the gate, since a validated 1 is still needed.
          - **When the check itself cannot run (author, 2026-12-15, K2 (a)).** Two failures are kept apart:
            - **the mechanism of the evaluation fails:** the fresh process cannot be started, gives no usable
              answer, exceeds its time, or an unexpected error of execution occurs. No result of the check exists,
              so the close cannot be completed, and it is tried again;
            - **the document fails its checks:** the check ran and found that the document gives no value of the
              gate that can be trusted. This is recorded as not evaluated, and the attempt is unknown. If the
              evidence no longer changes, the archive may be completed, but the gate does not open.

            When the mechanism fails:
            - the failure and the attempt to evaluate are recorded (`gate_check_failed` in a normal close, or a
              `block_evaluation` whose classification is `check_failed` in the other paths; a failure found before
              any evaluation, such as missing hashes or a repository that differs, is always `gate_check_failed`);
            - `archive_complete` is not written, and no verdict is written on this path. The evidence is neither
              changed nor produced again;
            - the next `close` repeats the evaluation stage of the same close ("A resumed evaluation", below);
            - until the evaluation is completed, every launch is refused (`gate_evaluation_pending`).

            The rule that a closed archive is never closed again still holds: a close that has not been completed
            is tried again, and a completed archive is never reopened. Z-1 of round nine is narrowed accordingly:
            an error of the mechanism is now a failure that is retried, not a final "not evaluated". An error that
            comes from the document's own bytes (for instance a document nested too deeply to be parsed) stays
            "not evaluated", since trying again would give the same result.
          - **The border between the two failures (author, 2026-12-16, S2 (a); Y-3 of the sixth review).** Before
            the fresh process reads the document, and outside any handling of errors, it checks the tool's
            interface. All of these must hold:
            1. the four names it needs exist: `canonical_bytes`, `validate`, `N_FOLDS` and `summarize`;
            2. `type(N_FOLDS) is int` (a boolean, a subclass of `int` in Python, does not pass), and `N_FOLDS`
               equals the number of folds fixed in §3.1 (F = 4), which the harness passes to the process;
            3. the three functions exist and can be called;
            4. their signatures accept the calls the check makes: `inspect.signature(...).bind(...)` with the
               arguments of those calls (one document for `canonical_bytes` and `validate`; the draws and the
               number of draws checked for `summarize`), not a mere count of parameters.

            | The case | Its class |
            |---|---|
            | the check of the interface fails | a failure of the mechanism |
            | a `MemoryError` at any stage, in the fresh process or in the harness | a failure of the mechanism |
            | the fresh process cannot start, does not answer, or exceeds its time | a failure of the mechanism |
            | an error while the document is parsed, or a check specific to the document fails | a failure of the document |
            | after a failure of the document | not evaluated: the attempt is unknown, and the gate does not open |

            The border is deliberate. Once the check of the interface has passed, an error raised while the
            document is processed is a failure of the document; a `MemoryError` is a failure of the mechanism
            wherever it arises. A document that really fails its checks is therefore never turned into an open
            gate by trying again. The risk the author accepts remains: a real module that passes the check of its
            interface could still behave unexpectedly inside. Only the read-only trial against the real
            repositories (U-1 of the fifth review, not approved) can rule that out.
          - **No evaluation without hashes (Y-4 of the sixth review, designer).** An attempt whose files have no
            recorded hash yet (a close stopped by an error while hashing) is not evaluated. A failure of the
            mechanism is recorded (`gate_check_failed`), so the attempt is pending, and the next `close`
            evaluates it after the files are hashed.
          - **The repository before an evaluation of the gate (Y-1 of the sixth review, author's condition,
            2026-12-16; its reference changed by the author on 2026-12-19, S1 (a), R7-1 of the seventh review).**
            The snapshot before, taken at the launch, is the trusted reference of the checker. The first close's
            own snapshot after never becomes a new reference: otherwise a change made between the launch and the
            close would be passed on to every later check as a lawful starting state. The rule:
            1. every comparison is made with the attempt's snapshot before;
            2. the first close (C) takes its snapshot after as before;
            3. if the content of the snapshot after differs from that of the snapshot before, the gate is not
               evaluated: `gate_check_failed` is recorded with the paths that differ, with no `conditions`, no
               verdict and no `archive_complete`, and the attempt is pending;
            4. every later evaluation (the resumed evaluation (G), an interrupted close (D), a repeated close (E),
               a close that stops after its process check, and every retry) first compares the content of the
               repository and of the truth-gate checkout with the snapshot before. The recorded file is read once
               and must have the SHA-256 that its event records; the new snapshot is taken in memory only and
               written nowhere. If the snapshot cannot be taken, or its content differs: `gate_check_failed`, with
               the paths that differ, and no new evaluation, no `block_evaluation`, no `conditions` and no other
               event that could open the gate;
            5. once the repository is back in the state of the launch, the next `close` can evaluate again;
            6. the verdict of the attempt keeps the deviation of its first close. A later evaluation that succeeds
               uses the difference of the snapshots that the first close recorded, so "the content snapshot
               unchanged" fails and the verdict is a deviation; the deviation is never erased afterwards;
            7. a second comparison after the evaluation (author, 2026-12-20, S2 (a); the window of the eighth
               review). Every evaluation of the gate, by the first close (C) and by every later close, compares the
               content of the repository and of the truth-gate checkout with the snapshot before AGAIN, after the
               fresh process has answered and before its result is recorded. The reference is always the first
               snapshot before. Neither the first close's snapshot after nor any later snapshot becomes a
               reference. If the snapshot cannot be taken, or its content differs, the answer of the fresh process
               is not used as a result of the gate, whatever it says:
               - `gate_check_failed` is recorded with the paths that differ, marked as found after the evaluation;
               - there is no `conditions`, no `block_evaluation`, no verdict from the conditions and no
                 `archive_complete`;
               - the attempt is pending; once the repository is back in the state of the launch, the next `close`
                 can evaluate again.

               The record of this failure stays in the log and is never erased. By the designer's reading, a
               change found only by this second comparison concerns the trust of the evaluation, not the conditions
               of the run: the verdict follows rule 6, from the difference that the first close recorded.

            Two facts are kept apart: whether the evaluation can be trusted (the checker is the one of the launch)
            and whether the attempt ran under its conditions (its first close found the repository unchanged). Once
            the repository is restored, the evaluation can be made; the deviation of the attempt remains. The
            checker of the fresh process is part of the repository. A lasting deviation of the repository is
            found by the second comparison before the result of the evaluation is recorded. Content that is
            changed and restored within the window of the evaluation is outside this check: the two comparisons
            do not make the evaluation atomic, and no such claim is made. This remains a residual risk (§10,
            eighth review).
          - **A stop while an evaluation is pending (author, 2026-12-16, S1 (a); Y-2 of the sixth review).** A
            sequence can be stopped without knowing the result of an experiment. The stop does not settle an
            unknown result; it only keeps anything more from being done in that sequence. While an attempt of 01
            is pending:
            - `decide` first checks the integrity of the archive;
            - `DECISION: stop` is accepted even when no decision is awaited. The harness then writes
              `sequence_stopped` for the pending attempt, then the decision, so that the sequence ends in the same
              state as after any other stop; every later launch is refused (`sequence_stopped`);
            - `DECISION: rerun` and `DECISION: continue` are refused (`gate_evaluation_pending`);
            - the pending evaluation is neither run nor counted as a success; this path writes no
              `archive_complete`; an unknown gate stays unknown.

            **After a stop (author, 2026-12-19, S2 (a); R7-2 and R7-3 of the seventh review).** A stop also stops
            the evaluation of the gate. After a decision to stop:
            - no kind of close evaluates the gate or changes it; the gate stays as the stop found it;
            - the resumed evaluation (G) is not chosen; a repeated close (E) and an interrupted close (D) evaluate
              nothing;
            - a first close (C) of an attempt of 01 records its hashes and its snapshot after, then, in place of
              the gate's check, a final record of its own (author, 2026-12-20, S1 (a); R8-1 of the eighth
              review): the event `gate_not_evaluated`, classification `not_evaluated_after_stop`, reason "no
              evaluation after a decision to stop". (Round twelve recorded `gate_check_failed` here; that made the
              attempt pending for good, and the message asked for a close that could never evaluate.) Then:
              - the attempt is not listed among the pending evaluations, and no new `close` is suggested;
              - the record says plainly that the close made no evaluation because of the stop;
              - the gate does not change: the attempt stays launched and unresolved, so an unknown gate stays
                unknown and a blocked gate stays blocked;
              - there is no `conditions`, no verdict from the conditions, no result of the gate and no
                `archive_complete`;
              - the hashes and the snapshot after are kept;
            - an attempt of 01 that was pending when the author decided to stop (author, 2026-12-20, round
              fourteen) is no longer pending: no close can evaluate it any more. The record derives this from
              the decision to stop. No new event is written, so no evaluation is shown as made:
              - its classification in `S6_RECORD.json` is `not_evaluated_after_stop`. It leaves the list
                `gate_evaluation_pending`, which is empty after a decision to stop;
              - no new `close` is suggested;
              - its events are neither changed nor removed. The record keeps its `gate_check_failed` records,
                which show that the attempt was waiting for an evaluation before the stop;
              - the gate does not change, as above.

              The stop meant here is the decision to stop (`DECISION: stop`), which cannot be undone. The event
              `sequence_stopped` that a deviation writes waits for a decision and is not such a stop: in a
              sequence stopped only by a deviation, a pending attempt stays pending, and `close` can still
              complete it;
            - the field `phase` of the record keeps the life cycle of an operation apart from the gate. An attempt
              of 01 has the phase `closed_not_evaluated_after_stop` (author, 2026-12-20, round fourteen), not
              `closing`, when all of these hold:
              - its classification is `not_evaluated_after_stop`;
              - it has no verdict and no `archive_complete`;
              - its last close has ended.

              The phase says that the close is over and that the gate was not evaluated. It does not mean
              `archive_complete`, and it does not mean that the gate was evaluated. A close that was
              interrupted keeps the phase `closing` until a later close ends it;
            - an interrupted close (D) still records its verdict "deviation" with the cause "the close was
              interrupted". It reports that the close was interrupted, and says nothing about the gate. The same
              holds, by the designer's reading, for a close that stops on a failure of its own (a process check that
              fails again, an error while archiving): the verdict records what happened to the close or the launch,
              and never a result of the conditions or of the gate.

            The verdict of an interrupted close and a change of the gate are two different things: recording that a
            close was interrupted is not an evaluation of the gate. No close after a stop can make the sequence go
            on: every launch is refused (`sequence_stopped`).
          - **The bytes that are evaluated (K3; X-2 of the fifth review).** Each file used by the evaluation, the
            document and the stdout, is read once. Its SHA-256 must equal the one the log recorded when the files
            were archived. Those same bytes are then passed to the fresh process on its standard input; the fresh
            process opens no file of the evidence, computes the SHA-256 of what it received, and reports it with
            its answer. The evaluation is valid only if all these hashes agree. A file that changes after the check
            therefore cannot mix with the bytes that were checked. A difference, or a document present but not
            recorded, counts as a failure of the mechanism (no result of the check). A recorded file that changed
            is found by the next command ("The integrity of the archive"). For a document that is present but not
            recorded, its SHA-256 is written into the record of the failure (Y-6 of the sixth review), so that the
            attempt can never later count as one with no recorded result.
            - The condition "the output is canonical and passes the tool's own validation in a fresh process" uses
              the same fresh process. Round ten removes the second fresh process of 01, so a failure of the
              mechanism is judged in one place (designer).
          - **One detail set by the designer (round nine), kept:** a successful attempt of 01 whose gate is not
            clear exits with code 1. Its verdict stays "success", but an operation that is not accepted does not
            exit with code 0. (The other detail of round nine, Z-1, is narrowed above.)
        - **Success conditions**, each recorded with its expected value, its observed value and whether it holds.
          - **For every operation:**
            - exit code 0;
            - the outer limit not reached;
            - the process check passed at the first attempt;
            - the content snapshot unchanged;
            - no `Traceback` in the captured stderr.
          - **How the output is read (2026-12-14):**
            - the stdout of 01 and 02 is read with the same narrow rule as that of 03 (below): strict UTF-8, and only
              CRLF or LF as a line end. A bare CR stays inside its line, so the line no longer matches; a decoding
              error makes a condition fail. No rule on a final line end is added for 01 and 02;
            - the independent checks in a fresh process (the tool's validation for 01, the comparison for 03) run
              with `-P`, so that neither their working directory nor their script's folder enters `sys.path`, and
              with a working directory outside the evidence (U-6). Since round ten the fresh process of 01 receives
              the document on its standard input and opens no file of the evidence ("The bytes that are
              evaluated");
            - **the environment of the fresh process (author, 2026-12-19, S3 (b)):** since round twelve every fresh
              process also runs with `-s`, so the user's site folder does not enter it. Uncontrolled entry of the
              user's site would weaken the repeatability of the evaluation's environment. **`-s` is not full
              isolation**, and it is not documented as such:
              - `-s` turns off the user's site folder only;
              - the effects of the system's site-packages and of a system `sitecustomize` are not removed by this
                decision;
              - the environment is inherited without `PYTHONPATH`, `PYTHONSTARTUP` and `PYTHONHOME`, with
                `PYTHONPATH` set to the repository; the other Python variables of the environment are not checked,
                so the environment of the fresh process cannot be counted as fixed as a whole;
              - the full verification of that environment belongs to the read-only trial (U-1 of the fifth review).
          - **01, the development counts:**
            - the SHA-256 printed after `sha256` equals that of the output, computed independently;
            - the output is canonical and passes the tool's own validation in a fresh process;
            - `n_draws` is 100, with the keys "0" to "99";
            - `python` is 3.14.2 and `numpy` 2.4.1;
            - `gate.draws_checked` is 30 and `component_folds_below_two` 0;
            - `all_at_least_two` is 1. A validated 0 ("The 01 gate") is the blocking finding `S63_BLOCKING`, which
              stops the sequence (round eleven, Y-7: the earlier text said "if it is 0").
              - Only a JSON integer counts (author, 2026-12-14, V-1): a validated 1 holds, and a validated 0 is the
                block. `true`, `false`, a float, null or any other value make the condition fail as not evaluated,
                without the finding.
              - The event log admits no floats ("The event log"), so a float found in an output is recorded in the
                condition as text, for instance `"float 1.0"`. A condition can therefore always be recorded, and
                its close cannot stop on such a value (round eight).
              - The finding is never lost. The verdict of any close of the operation carries the finding of its
                recorded `conditions`, an interrupted close's verdict included. An attempt counts as blocked if its
                verdict or its `conditions` carries `S63_BLOCKING`, or if it has a validated evaluation of 0 ("The
                01 gate"). A 0 read from a document that was not validated is not evaluated: it gives no finding,
                and the attempt is unknown (U-2 of the fifth review, round ten; the earlier text said "the integer
                0"). Once one attempt is blocked, no later attempt of the same operation, even one with 1, allows a
                continuation.
          - **02, the dry run:**
            - exactly `step 1: ok` to `step 7: ok`, with no `STOPPED` and no `A50:` line;
            - every non-empty line of stdout is a step line, a stream line or the closing line; any other line is a
              deviation (author, 2026-12-14, question 6: a strict reading of the output);
            - for plus, minus, null, the control and the paired minus, the keys and types of D1 in order: `score`
              float64, `label` int8, `world` int16, `fold` int8, `component` int8;
            - noise and zeros in the general form only.
          - **03a–03d, the reproductions (the exact output, author, 2026-12-14, question 6 (a)):**
            - the captured stdout holds exactly three logical lines, in this order, with no blank line and no fourth
              line:
              1. `reproduce: ok`;
              2. `the evidence of the reproduction is kept in <folder>`, where `<folder>` is exactly the expected
                 `keep\<file name>` folder (its full resolved path, compared as a string);
              3. `PRE-FREEZE CHECK OK`.

              This is the success contract of `prefreeze_check`: after a success the evidence line goes to stdout
              (repairs R7 and G-2).
            - **Logical lines:** the raw bytes are decoded as strict UTF-8. Exactly two line ends are valid: CRLF,
              Windows' text representation, which Python's `print` writes there, and LF. The normalisation is one
              narrow step: each CRLF is replaced by LF, and nothing else is changed. No general splitting, such as
              `splitlines()`, is used, since it would also count a bare CR and other characters as line ends. The
              text must then be exactly the three lines, each ended by a line end. A bare CR, any other separator,
              or a missing final line end fails. The raw bytes of stdout are kept unchanged, and their hash is the
              hash of those bytes; the normalisation serves the comparison only (author, 2026-12-14: both valid
              line ends named explicitly).
            - the captured stderr is completely empty. In a successful run the tool writes nothing there. Looking
              only for a `Traceback` would be too loose, and an unexpected warning can show a difference in the
              environment; it is recorded as a deviation, not accepted silently;
            - the folder `keep\<file name>` holds exactly the three files;
            - an independent comparison in a fresh process finds no difference outside `runtime_seconds`;
            - no `Traceback` in the kept stderr. That file is the child's own stderr and stays apart: it need not be
              empty, since an empty outer stderr does not require an empty child stderr.
        - **The lock and the durability of events (binding rule C, author, 2026-12-13):**
          - every command that changes the archive takes an exclusive lock at the level of the operating system on a
            lock file in the control area. The existence of a file is not a lock;
          - `launch` holds the lock while the child runs, until `ended` is written;
          - `CreateProcessW` is not called before `launch_intent` is durable, and `ResumeThread` is not called before
            `launched` is durable. An event is durable once it is written, flushed and synced (`fsync`); no step
            follows before that;
          - a command that cannot take the lock refuses, without starting a process and without changing anything in
            the archive.
        - **Coding (K5), approved by the author on 2026-12-13 within these limits.**
          - **Allowed:** the harness, its tests, fixture processes, the work of the archive and of the event log, the
            PowerShell/CIM layer of observation, and the Windows process interfaces through `ctypes`. All of it lives
            in `E:\Claude Projects\Tesaron_s6_tools\`.
          - **Not allowed:**
            - running the real development counts, dry run or reproductions;
            - starting the real S6 operations;
            - changing the repository or the truth-gate checkout;
            - a push, the transfer of `DEV_COUNTS_F4.json`, F3 or part 3c-2, the freeze, the salt and the
              certification.
          - **Fixture operations only:** modules that sleep, write, start a grandchild and hold a file handle. Each
            has its expected order of events and its expected verdict.
          - **Required negative tests, besides the positive ones:**

            | Test | Expected |
            |---|---|
            | the launcher is interrupted after `launch_intent`, before the child is created | no success; no unowned child |
            | the launcher is interrupted while the child is suspended, before `launched` | the child is recovered by its unique identity, and only the verified identity is ended, at once and without the waiting of the termination rule; the child never ran; the verdict is "interrupted" (2026-12-14) |
            | `ResumeThread` returns an unexpected suspend count | the launch is not successful |
            | two commands try to change the same archive at once | the operating-system lock lets only one through; the other refuses without a change |
            | the CIM query fails, or the command line of a recorded process comes back empty | the process check fails |
            | a PID is reused | no false parent–child edge is made |
            | writing the event log is interrupted (a partial last line) | `verify` repairs nothing; the next launch is refused |
            | `close` while a child and a grandchild still run | the archive is not completed |
            | the process check still fails after the three rounds | no hashes and no `archive_complete` |
            | the outer limit is reached | the termination rule; the verdict is "interrupted" |
            | an error while archiving | no `archive_complete`; the error is recorded |
            | a continuation after an operation without `archive_complete`, or when any attempt of it carries `S63_BLOCKING` (2026-12-14) | `decide` refuses; a rerun or a stop is still accepted |
            | an environment variable holding a secret value (2026-12-14) | the value appears nowhere in the archive or in the harness's output; its SHA-256 is in `launch_intent` |
            | several causes in one operation (2026-12-14) | the verdict of the first row that applies; every cause in `reasons` |
            | `launch` ends after the folder and `snapshot_before`, before `launch_intent` (S-1) | `close` records `launch_interrupted`; "interrupted", `archive_complete`, the sequence stopped |
            | `launch` ends while `launch_intent` is written: a partial last line (S-1) | every command refuses and reports; nothing repaired; no child |
            | `close` ends with a valid chain (before the hashes, before the snapshot, during the read-only step), then a second `close` (S-1, S-4) | `close_interrupted`; "deviation" (or the verdict already recorded); no `archive_complete`; the read-only step completed idempotently |
            | a second `close` while a recorded process still lives (S-1) | the termination rule; if the check still fails, the launch of a decided rerun is refused until a repeated `close` passes |
            | `close_interrupted` itself is written partly (S-1) | every command refuses and reports; nothing repaired |
            | a descendant ends before its command line is read, and its handle shows it ended (S-2) | `ended_before_read`; not a failure |
            | a CIM query fails while the operation runs, and the last check succeeds (S-2) | "deviation"; `archive_complete` |
            | the CIM query still fails at the last check (S-2) | no `archive_complete` |
            | the read-only step fails after some files (S-4) | `readonly` with its failure; "deviation"; no `archive_complete` |
            | a continuation, then the next launch ends before `launch_intent` (T-1) | `close` archives it; a continuation is refused (it never ran), a rerun goes on; no dead end |
            | the same, and the close is interrupted between `close_started` and `launch_interrupted` (T-1) | the decision is consumed all the same; the second `close` finishes it; a rerun goes on; no dead end |
            | `launch_interrupted` is written partly (T-1) | every command refuses and reports; nothing repaired |
            | a continuation after a failed launch, or after a recovered child that never ran (U-1) | refused; a rerun or a stop is accepted |
            | a continuation after a child that ran but has no `ended`, or reached the outer limit (V-1) | refused; a rerun or a stop is accepted |
            | a continuation after an operation with no `conditions` or an incomplete one (V-1) | refused |
            | a continuation after a 01 without `all_at_least_two`, or with a value that is not the integer 0 or 1 (V-1) | refused; a boolean gives no `S63_BLOCKING` |
            | a 01 with 0, or an earlier attempt blocked and a later one with 1 (V-1) | `S63_BLOCKING`; refused, also after the later attempt |
            | an S63 recorded only in the `conditions` of a close that was interrupted (V-1) | the verdict of the second close carries it; a later attempt cannot pass it |
            | an operation that ran, ended, has its result recorded in full, and deviated on another condition (V-1) | a continuation is accepted if nothing else stands against it |
            | 01: a validated 0 in the first attempt, a validated 1 in a later one that succeeds (U-1) | the gate stays blocked; the sequence is stopped; no route past 01 |
            | 01: an attempt that ran without its conditions, then a `close` that recovers the evaluation from a valid archived document (U-2) | `block_evaluation`; with 1 the gate can clear, with 0 it is blocked |
            | 01: a recovery document whose hash does not match, or that fails validation but holds 1 (U-2, U-3) | not evaluated; the gate stays unknown |
            | 01: a document with the boolean `false` (U-3) | not evaluated, not `S63_BLOCKING` |
            | 01: a gate that disagrees with the document's raw counts (U-3) | not evaluated |
            | 01: one attempt, validated 1, complete and successful (U-1) | the gate is clear; the next operation launches |
            | the gate blocked or unknown, then the launch of 02 by every route (U-1) | refused on every route |
            | a value of the dry run that the log cannot hold (W-3) | recorded as text; the conditions are complete; a continuation stays possible |
            | a repeated close interrupted, then a further close (V-2) | `previous_close_interrupted` |
            | a close ended between `archive_complete` and `close_ended`, then a further close (V-3) | refused as closed, with `close_ended_missing` |
            | a process snapshot fails in the termination rule (T-2) | the repeated check fails; no `archive_complete` |
            | `close` ends between writing `snapshot_after.json` and its event, then a second `close` (T-3) | `hashed_extra` covers the file; `verify` checks it |
            | `close` after the launcher already stopped the sequence (T-5) | `close_ended`; the next `close` is a repeated close, not an interrupted one |
            | `close` ends after a child was recovered, before its end was confirmed (U-3) | the second `close` ends it at once |
            | 01: the harness ends after `ResumeThread` and before `resumed`; the child writes a 0 (X-1, round ten) | the attempt counts as launched; its close evaluates it; `S63_BLOCKING` |
            | 01: no document, no recorded hash of it, and an empty captured stdout (K1, round ten) | `no_result_recorded`; a rerun can be run; 02 is refused until a validated 1 |
            | 01: no document, and the stdout holds only the `sha256` line, or only the gate line (K1) | not `no_result_recorded`; unknown |
            | 01: the stdout is missing or not in the recorded hashes (K1) | unknown |
            | 01: a partial document, or a temporary file next to no document (K1) | not `no_result_recorded`; unknown |
            | an interrupted close, then a recorded file of the evidence is changed, then `close`, `decide` or `launch` (X-2, round ten) | refused, `evidence_changed`; nothing evaluated |
            | 01: the document changes after its hash was checked and before the fresh process answers (round ten) | the evaluation uses only the checked bytes; the next command refuses, `evidence_changed` |
            | 01: the fresh process cannot start, gives no answer or exceeds its time, in a normal close (K2, round ten) | `gate_check_failed`; no verdict, no `archive_complete`; launches refused (`gate_evaluation_pending`); the next `close` evaluates again and can complete the archive |
            | 01: the check runs and the document fails it (K2) | not evaluated; the close ends as defined, with `archive_complete`; the gate stays unknown |
            | 01: the checker in the repository is changed between the first close and (G), (D) or (E) (Y-1, round eleven) | `gate_check_failed` with the paths; no evaluation, no `block_evaluation`, the gate does not open; after the repository is restored, `close` evaluates |
            | 01: the snapshot cannot be taken before an evaluation that is repeated (Y-1) | `gate_check_failed`; no evaluation; `close` can be run again |
            | 01: the tool lacks a name, `N_FOLDS` is not the integer 4 (or is a boolean), or a function does not accept the call (S2, round eleven) | a failure of the mechanism: `gate_check_failed`, pending, retried |
            | 01: a `MemoryError` while the document is processed (S2) | a failure of the mechanism, retried |
            | 01: a close stops after its process check with an error while hashing (Y-4) | no evaluation; `gate_check_failed`; the next `close` evaluates after hashing |
            | 01: a document appears after the hashes and is removed before the next `close` (Y-6) | its hash is in the record of the failure; never `no_result_recorded` |
            | a file recorded by `hashed_extra` after the last read-only step is left writable by an interrupted close (Y-5) | its hash is checked; the commands are not refused for its attribute |
            | `DECISION: stop` while an evaluation of 01 is pending (S1, round eleven) | accepted after the check of the archive: `sequence_stopped`, then the decision; every launch refused; no evaluation, no `archive_complete`; the gate stays as it was |
            | `DECISION: rerun` or `continue` while an evaluation of 01 is pending (S1) | refused, `gate_evaluation_pending` |
            | `close` of a pending attempt after a stop (S1) | a repeated close: no evaluation, no verdict, no `archive_complete`; the attempt stays `not_evaluated_after_stop`, and nothing is suggested (round fourteen) (an interrupted close still records "the close was interrupted": round twelve) |
            | an attempt of 01 pending when the author decides to stop (round fourteen) | `not_evaluated_after_stop` in the record, derived from the decision; not in `gate_evaluation_pending`; no new event; its `gate_check_failed` records kept; the gate unchanged; no `archive_complete` |
            | a pending attempt in a sequence stopped only by a deviation (no decision to stop) | still pending; `close` can complete it |
            | the field `phase` of such an attempt after a stop (round fourteen) | `closed_not_evaluated_after_stop` once its last close has ended; `closing` while a close is interrupted; never `closed` |
            | 01: the checker in the repository is changed between the launch and the first close (R7-1, round twelve) | the first close records `gate_check_failed` with the paths: no `conditions`, no verdict, no `archive_complete`; the gate does not open; once the repository is back in the state of the launch, (G) evaluates and the verdict keeps the deviation |
            | 01: the repository equals the first close's snapshot after but not the snapshot before, at (G), (D), (E) or a stopping close (R7-1) | `gate_check_failed`; no evaluation |
            | an attempt of 01 launched before a stop and never closed, then `close` (R7-3, round twelve; R8-1, round thirteen) | hashes and the snapshot after, then `gate_not_evaluated` (`not_evaluated_after_stop`, "no evaluation after a decision to stop"); not pending, no new `close` suggested; no `conditions`, no verdict from the conditions, no `archive_complete`; the gate unchanged; once the close has ended, the phase `closed_not_evaluated_after_stop` (round fourteen) |
            | 01: the repository changes between the comparison before an evaluation and the comparison after it, and the change lasts (S2 (a), round thirteen) | the answer of the fresh process is not used: `gate_check_failed` with the paths, marked as found after the evaluation; no `conditions`, no `block_evaluation`; pending; once the repository is restored, `close` evaluates again; the record of the failure stays |
            | 01: the snapshot cannot be taken after an evaluation (S2 (a)) | `gate_check_failed`; the answer is not used; `close` can be run again |
            | 01: content changed and restored within the window of one evaluation | not found; a residual risk, no claim of atomicity |
            | a close interrupted before a stop, then `close` after it (R7-2) | an interrupted close: the verdict "deviation" (the close was interrupted); no evaluation; the gate unchanged |
            | a fresh process (S3, round twelve) | run with `-P -s -B`; the user's site folder is not loaded |
          - **Operating conditions of the real runs (U-1, U-4, U-5, 2026-12-14):**
            - the commands run from a console window, so that the child shares it and no console of its own is
              created;
            - Ctrl+C is not pressed while an operation runs; it would reach the child as well. A child still
              suspended that it ends leaves a recovery that is unresolved, which fails safe;
            - the join of CIM rows by creation time goes through the local time zone. Turkey keeps no daylight saving
              time, so no hour repeats; elsewhere, a repeated hour could make the join fail, which also fails safe;
            - **no git command is run in the repository or in the truth-gate checkout while S6 runs** (author,
              2026-12-19, S3). The bytes of `.git/index` belong to the content snapshot; a `git status` after a
              change of a file's time can rewrite them, which makes the content condition fail and refuses every
              evaluation of the gate until they are restored.
          - **After the coding:** the designer's verification, and one targeted independent review. It covers the
            Windows process interfaces, the event chain, the windows of interruption and the archive's state
            machine.
  - **P1, both ways:**
    - no new tool reaches a forbidden module (a test for each tool);
    - the validation closures (`CLOSURE_FILES`, `GATE_CLOSURE_FILES`) contain none of the new tools, and part 3c-1
      leaves them unchanged (a test).

    In part 3c-2, the module that writes the F3 inputs is called by `run_v06.py`, so it enters the register and its
    real closure is recomputed.
  - **The file boundary of part 3c-1:**
    - new `audit/v06/prefreeze_check.py`, `freeze.py`, `clone_verify.py`, `devcounts.py` and `provenance.py`
      (`provenance.py` only for its table and the generation, no general provenance system);
    - tests `tests/test_v06_{prefreeze,freeze,provenance,devcounts}_*.py`.

    No existing file changes.
  - **Implementation conditions (author's evaluation, 2026-12-08).** These are conditions on implementing the accepted
    design, not new design decisions.
    - **Two populations, one path (1.1).**
      - The contested-atom counts cover draws 0–99, and the gate summary covers draws 0–29. Both take their worlds
        from `gate.common.world_record(i)`. That function accepts every development index (`dev_seeds` takes 0 to
        9999), and all 100 development draws are valid (§6.3).
      - The tool never falls back silently to 30 worlds. If it cannot produce all 100 draws, it stops with an error.
      - A test shows the same function with the same draw inputs, and that only truth-free structural outputs are used.
    - **AUC (1.2).**
      - The AUC code may lie in the dependency closure of the development counts, but no AUC computation runs in
        them.
      - This is shown by a run-time watch on the AUC entry points and by a static review of the call paths. An output
        without AUC fields would not be enough.
    - **The comparison (1.3).**
      - Ignored paths match the full path exactly. No field is left out by its name or by a similar name.
      - Types are checked everywhere except at an ignored path.
      - A missing or extra field is an error.
    - **The modes (1.4):** mode 100644 is checked mechanically on the candidate freeze tree, new files included. The
      observation of 2026-12-08 is not the check.
    - **Three equal contents (A).**
      - For every path p: H(W_p) = H(I_p) = H(M_p). Here W_p is the working file, I_p the git index blob, and M_p the
        hash in the freeze manifest.
      - The file mode is checked separately.
      - Before the manifest exists, `prefreeze_check` shows W = I. After it is written, `freeze.py verify` shows all
        three equalities and the mode for every path; the clone check of A59 follows.
    - **The truth boundary of the development counts (B):** both the output allowlist and the data access path are
      checked. A clean output alone does not show that nothing forbidden was read inside.
    - **No side effects (C), with the classes of writing (author, 2026-12-08):**
      - **Read-only:** `prefreeze_check`, `devcounts` (whose one output lies outside the repository), `clone_verify` and
        `freeze.py verify`. None of them writes into the repository.
      - **The one defined write:** `provenance --write`, which writes `prereg/v06/PROVENANCE_v0.6.json`.
      - **The controlled write of the manifest:** `freeze.py write` writes `prereg/v06/FREEZE_v0.6.json`. It may run only
        under the separate freeze authorization (§8 step 9).
        - The tool's flag `--authorized-freeze` is an explicit safety catch against an accidental write. It is not an
          authorization and does not identify a user (author's record note, 2026-12-08).
        - The real approval of the freeze stays external and separate.
      - **In part 3c-1:** the tests never write a manifest into the real repository. The writing behaviour of the freeze
        is tried on fixtures only.
      - The tests show that the working tree, the index and the untracked files of the real repository are unchanged
        before and after.
      - **Added afterwards (author, 2026-12-08, S6 decision 1 (a)):** with `--keep-dir`, `prefreeze_check` keeps the
        evidence of its reproductions in new folders outside the repository. It still writes nothing into the
        repository (the follow-up below).
- **The follow-up to part 3c-1: keeping the reproduction's evidence (author, 2026-12-08, S6 decision 1 (a)).**
  - **Why:** without it, a failed reproduction deletes the output that the comparison rested on, and the analysis of
    the failure loses its evidence. The reruns take hours.
  - **The design:** item 4 above, "Keeping the evidence".
  - **The file boundary:** `audit/v06/prefreeze_check.py` and `tests/test_v06_prefreeze_*.py`. No other existing file
    changes, apart from this file, which records the change (wording corrected after the independent finding F-8).
    The tests run on fixtures; no real reproduction is started.
  - **The author's acceptance conditions:**
    1. Without `--keep-dir`, the present behaviour is kept exactly.
    2. With it, the produced JSON, stdout and stderr are kept as separate files.
    3. The raw evidence obtained is kept also when the comparison fails or the rerun ends with an error code. Keeping
       the evidence serves above all the analysis of failures, not only of successes.
    4. The files lie under `PATH/<file>/`.
    5. A target folder is never overwritten: an existing target is an error.
    6. The path is checked with the safety properties of the development counts: outside the repository, the real
       parent resolved, the `samefile` comparisons.
    7. The tool writes into no file of the repository.
    8. The comparison is unchanged: type-exact, with no tolerance, `runtime_seconds` the only exception.
  - **The designer's completions (2026-12-08):**
    - **One implementation:** the path check is `audit.v06.devcounts.output_problem`, imported, not copied. The import
      closure of `prefreeze_check` therefore gains `audit.v06.devcounts`; P1 is tested again on the larger closure.
      After repair R5 the module is imported only when the option is used, as `certify` is for the gate check, so that
      a check without `--keep-dir` does not load it.
    - **Checked first:** every target folder is checked before the first rerun of the command starts, so that a
      refusal never comes after hours of computation.
    - **Written while running:** the rerun's stdout and stderr go straight to their files, not through memory, so an
      interrupted or timed-out rerun keeps what it had written. Repair R3 made this hold for stdout as well:
      without it, a Python child holds stdout back in a buffer that a hard stop discards.
    - **Provenance:** no new frozen function is used, so the records of A58 and A59 do not change. If one were needed,
      the work would stop, because `audit/v06/provenance.py` lies outside the file boundary.
  - **The authorization:** coding and fixture tests are approved. The commit needs its own approval after the tests
    and an independent review.
  - **After the independent review (author, 2026-12-08).** The first independent review accepted the change after
    repairs: one major finding (F-1) and eight minor ones (F-2 to F-9).
    - **F-1, major:** a Python child holds stdout that is redirected to a file in a buffer, so a hard stop at a timeout
      lost what it had not flushed, against the text above. The repair is R3.
    - **F-2, (a):** no operating-system mechanism for process trees (such as a Windows Job Object) is added for now.
      The process checks of S6 carry the limit ("The S6 plan"). If a mechanism that starts subprocesses is ever added
      to the reproduction path, F-2 is reopened, and protection at the operating-system level is considered.
    - **F-3, (a):** the present exit codes are kept, as in the table of item 4, and each class of failure is tested
      on its own.
    - **R4–R8 accepted:** R4, an error stops the command; R5, the import only when needed; R6, the end of stderr in a
      failure message decoded in both modes with the same encoding and line endings; R7, the path of the evidence on
      stderr at an exception; R8, the test for the absence of deletion covers the whole path of the option.
    - **R9, (a) (a separate decision of the author, 2026-12-08):** `--keep-dir` is accepted only with exactly one
      reproduced file (item 4). The reason: with R3–R8, a call with several files would still have gone on to the next
      file after a timeout, a failed rerun or a difference. That kept the old behaviour, but it was against the aim
      that the keep mode never start a next job by itself. R9 narrows what is allowed instead of adding a new stop
      logic. The classification of failures and the timeout stay as in F-3, and nothing changes without
      `--keep-dir`.
    - **A second, targeted independent review** checks only the repairs, R9 included, and these text corrections.
    - **The order before the commit:** the repairs and the text corrections; the second independent review; the full
      test suite on the final text and code; the integrity check of the five files; the author's commit decision.
- **Part 3c-2, B: the code of PRR (author, 2026-12-22: B-K1–B-K7).** The paths are exact; no wildcard.
  - **New files:**
    - `audit/v06/confirm/results.py` (the run's `RESULTS.json` object);
    - `audit/v06/confirm/f3_inputs.py` (the files of `F3_INPUTS/`);
    - `audit/v06/f3/compare.py` (the frozen comparison of §6.1);
    - `audit/v06/f3/check_inputs.py` (the independent input checker, B-K5);
    - `audit/v06/f3/requirements.lock` (the locked chain of the schema validator, B-K4);
    - tests `tests/test_v06_prr_b_results.py`, `tests/test_v06_prr_b_inputs.py`, `tests/test_v06_prr_b_package.py`,
      `tests/test_v06_prr_b_auc.py`, `tests/test_v06_prr_b_compare.py` and `tests/test_v06_prr_b_check_inputs.py`.
  - **Changed files:** `audit/v06/confirm/run_v06.py`, `audit/v06/confirm/attempts.py`,
    `audit/v06/confirm/primary.py`, `audit/v06/auc.py`, the register `audit/v06/confirm/frozen_register.py` and its
    boundary test `tests/test_v06_confirm_boundary.py`.
  - **Existing tests that may change, only as far as the approved changes require:** `tests/test_v06_confirm_run.py`,
    `tests/test_v06_confirm_run_e2e.py` and `tests/test_v06_confirm_attempts.py`. A need to change any other existing
    file stops the work and goes to the author.
  - **Unchanged:** `audit/v06/confirm/report.py` and the text of `REPORT.txt`; `audit/v06/folds.py`;
    `audit/v06/f3/INSTRUCTIONS_F3.md` and `audit/v06/f3/OUTPUT_SCHEMA.json` (A's contract); the gate code
    (`audit/v06/gate/`); the part 3c-1 tools; the 517 entries of the v0.2, v0.3 and v0.5 freeze manifests; this file,
    which the coder never edits. A frozen file stops the work.
  - **Implementation conditions (author, 2026-12-22):**
    - **The truth map (B-K1):** read as §8 step 11.3 says, kept in the attempt record, written as `truth` of every
      valid attempt file; a missing vocabulary atom is refused. No analysis of the run uses it. Only the labels of
      claims of the evaluation sets may affect PRR's calculations; the other entries never expand or alter them.
    - **The two random arrays (B-K2):**
      - The bootstrap: the index array that the analysis used is kept in the primary result and written as it is. A
        regenerated array is not accepted.
      - The split permutation: `folds.py` stays unchanged. The array is drawn again from the attempt's split seed,
        which rebuilds the whole PCG64 state, with the same call on the same input
        (`Generator(PCG64(seed)).permutation(n)`, n the number of relation atoms, sorted as in `folds.py`). The raw
        array is written to `F3_INPUTS/`. The assignment it gives must equal the one recorded during the run. The
        tests show that the array equals the one drawn inside `folds.split_relation_atoms_balanced`, that the order of
        the generator calls is unchanged and that the redraw is deterministic. The equality of the assignments alone
        is not enough. If these conditions cannot be met without changing `folds.py`, the coder stops and the file
        boundary goes back to the author.
    - **Intermediate values not kept (B-K3):** the same production functions are called again on the kept inputs;
      no computation is written again. A repeated call changes no generator state and no result of the run, and
      keeps the order of operations and the rounding. Consistency with the kept values is checked; a mismatch is an
      exception, which ends the run with the existing failure package: no new failure code and no new class of
      success. `audit/v06/auc.py` gains `pair_counts`: the wins, ties and other counts come from the same comparison
      loop as the AUC, with no second path; `tie_aware_auc` keeps its signature and its values for every caller.
    - **The schema validator (B-K4):** `jsonschema` 4.26.0 and its whole chain for Python 3.14.2 (`attrs` 25.4.0,
      `jsonschema-specifications` 2025.9.1, `referencing` 0.37.0, `rpds-py` 0.30.0; `typing-extensions` is required
      only below Python 3.13), with the versions and the package hashes in `requirements.lock`. `compare.py` refuses
      another version. The schema is read from the local file; no `$ref` is resolved over the network. Schema
      validation and the numeric comparison stay apart. An output of PRR that does not validate is an incomplete PRR,
      never a disagreement (Q-A2).
      The output meant is `PRR_RESULT.json` (see "A complete agent" in the correction round).
    - **The input checker (B-K5):** `check_inputs.py` is derived from the instructions §3.6, imports no module of the
      run, takes no computed result of the run as input, and checks the allowed and the forbidden fields of the inputs
      on its own.
    - **The tests (B-K6):** the three cross tests (one canonical object for `RESULTS.json` and `F3_INPUTS/`; no
      result or precomputed decision in the inputs; the classification of injected disagreements) are part of B. C is
      the end-to-end rehearsal of a fresh agent on synthetic data only. The tests of `compare.py` keep the three kinds
      of failure apart: a disagreement in a computation, an input failure and an incomplete PRR. The restart rules of
      Q-A2 hold in the tests as written: a restart is only for an incomplete PRR.
    - **The correction round (author, 2026-12-22, after the designer's verification; §10).** It changes
      `audit/v06/f3/compare.py` and `tests/test_v06_prr_b_compare.py` only. §6.1 and A's two files stay as they are.
      - **Two roles (question 1 (a)).** The PRR attempts (at most three, in the order they were started) and the
        resolution agent (at most one) are separate arguments of `compare.py`. The first complete attempt is the PRR; an
        attempt listed after it is refused. The resolution agent is the single second fresh agent of §6.1: it is
        accepted only when a complete PRR has a disagreement, it is not a restart, and it is not started again. If it
        gives no result, the disagreement is confirmed. One output folder never serves in two roles. A disagreement for
        which no resolution agent is given yet is pending: neither resolved nor confirmed, and nothing is withdrawn
        for it until then.
      - **The field check (question 2 (a)).** A failure of the check of the allowed and the forbidden fields by
        `check_inputs.py` is an input failure of the file concerned once it is verified. The Independent session repeats
        the check by applying the same rule itself; the failure is verified when the repetition finds the same violation
        in the same file of the same inputs (the same SHA-256 of `MANIFEST.json`). Its blocks are then withdrawn by the
        fixed map (`x-prr-input-blocks`), the verdict included where the map lists it. A failure not repeated yet is
        pending; one that the repetition does not find is reported as unconfirmed, with both findings kept; neither
        withdraws anything. A file outside the format has no entry in the map: it is reported as an input failure and
        withdraws nothing.
      - **A failed check of the instructions §3.6 that no PRR agent reported (author, 2026-12-22 (a)).** If
        `check_inputs.py` finds such a failure, the same rule holds: it is recorded with its file and its violation, the
        Independent session repeats the check on the same fixed inputs, and the same violation found again in the same
        file is an input failure with the consequences of the fixed map. That the agent did not report it does not undo a
        verified input failure. A failure that an agent reported is confirmed as §6.1 says when `check_inputs.py` finds
        the same check failed for the same attempt and the same file; the agent's own wording of the reason is recorded
        and not compared. Only the file the tool names decides the blocks. A finding of the tool that no agent's entry
        matches in this way follows the rule of this item.
      - **A complete agent (author, 2026-12-22 (a)).** An agent has completed when its `PRR_RESULT.json` validates against
        the output schema (§6.1: "the first agent whose result validates is the PRR"). `INPUT_CHECKS.json` is a separate
        audit record. If it is missing or invalid, the attempt is still complete, no new PRR agent is started for it, the
        disagreement of the first completed PRR stays, and it is no input failure by itself. It is recorded, and the agent
        counts as having reported no input failure. The same holds for the resolution agent. A missing record is not
        evidence that the inputs are sound: the input check is complete only through a valid report of `check_inputs.py`.
      - **An input check that could not be made (question 2 (a)).** A tool that cannot be run, stops with an error or
        leaves no valid report shows no input failure. The rule of an incomplete PRR applies: nothing is withdrawn on this
        ground, and the PRR is not complete until the check is. Only the input check is made again, with the same frozen
        tool on the same inputs; after a complete PRR no further PRR agent is started (question 1).
      - **The notice for that case (author, 2026-12-22 (b)).** No notice is added and §4 is not changed. The report prints
        the fixed "Not independently recomputed after the run." with the real reason, for example "Input validation could
        not be completed because the independent input checker was unavailable." The case is never recorded as a failure
        of three agents: the clause "by three agents" of notice 5 belongs to Q-A2 and is not printed here. The last
        sentence of notice 5 stays.
      - **The presence of `BOOTSTRAP.json` (question 3 (a)).** `compare.py` compares the presence of the file in the
        checked folder with the selection that the PRR recomputed itself (present iff `n_required` worlds are selected,
        instructions §3.6). No computed result of the run is used. A mismatch is an input failure of `BOOTSTRAP.json` and
        withdraws its blocks by the fixed map. Where the need for the file is not established (no complete PRR, a
        disagreement still pending, a resolution agent whose own selection gives the other answer, or an input check of
        other inputs), no failure is claimed and nothing is withdrawn.
      - **The test hooks (question 4 (a)).** A `Hooks` object built by hand in a test may leave the truth map unread. The
        production path reads it for every valid attempt, with no condition and no option to skip it, and a record without
        a map gives no PRR inputs. The package test on real development worlds keeps showing that the map is read and that
        a missing or an extra atom is refused. `tests/test_v06_confirm_further.py` and `tests/test_v06_confirm_seal.py`
        stay outside the boundary.
    - **Acceptance:** the eleven criteria of the designer's scope, with the author's binding conditions (§10, B-K1–B-K7).
      The effect on the running time is reported; with no limit fixed in advance it is not a gate on its own.
- **Part 3c-2, C: the synthetic end-to-end rehearsal (author, 2026-12-22: C1–C3, option (a) each; K3 and the timing rule
  of §6.1).** It shows before the freeze that a fresh agent, with the frozen instructions only, reproduces every number
  that the run's side writes. It uses synthetic correctness. No AUC, statistic or decision of it is a result of Tesaron,
  and it does not stand for the run-specific PRR (§6.1).
  - **The data.** Development worlds only (§7). The correctness of an atom is a fixed function of a text that names the
    world's seed and the atom; it depends on no real truth, report, score or degree. A few attempts are given another
    status by construction, since the development draws have none of it. No reference label, sealed file, salt or test
    world is used. The function, the constructed attempts and the seeds are fixed in the commit of the driver, before
    any agent starts, and are not changed after a result is seen. This text does not state them, because the agent reads
    this file; §10 records them when no further rehearsal is expected, at the latest before the gate certificate. Which
    decision H1 gives there is no criterion.
  - **Two rehearsals (C1 (a)),** each with its own fresh agent: one of the size of the real run (`n_required` selected
    worlds), and one in which fewer worlds are selected (outcome 2), whose fields the first never has.
  - **The production.** The driver `audit/v06/prr_rehearsal.py` runs the production code of the attempts, the analysis,
    `RESULTS.json`, `F3_INPUTS/`, the manifest and the package writing. Only the labels, the true-reliability arm, the
    seeds, the constructed attempts and the identity fields of the chain are replaced. It builds its own synthetic access
    and never calls `grant`. The production validity check reads the truth of a world, for |H| only; right after it the
    driver removes the truth and the reliabilities from the world, so that any later read stops the production. A test
    shows this. The driver imports none of `seal`, `runner`, `sealed_labels` and `sealed_eligibility`, no production
    module imports it, and it refuses to write inside the repository. Each package is
    produced twice, and the two must be byte-identical. The outputs stay outside the repository, in a folder marked
    synthetic, and are never presented as a real `RESULTS.json` or `F3_INPUTS/` (K3).
  - **The agent.** The procedure of §6.1, in the Independent session. Its task folder holds the instructions, the schema,
    this file and the inputs, read-only and with their SHA-256 recorded, and nothing else. The agent is told that the data
    are synthetic. It is not told the function, the constructed attempts, the expected results or the run's side.
  - **Success (C2 (a)).** For each rehearsal, all of these hold:
    1. the two productions are byte-identical, and the planned statuses occurred;
    2. `check_inputs.py` reports no failure and no forbidden field;
    3. the first complete agent's `PRR_RESULT.json` validates, and `compare.py` finds no disagreement (exit status 0);
    4. the agent's `INPUT_CHECKS.json` is valid, holds an entry for every check, and every check in it is true. If it is
       missing or invalid, the PRR is still complete (the correction round of B), but this part was not shown, and the author
       decides;
    5. on a copy of `RESULTS.json` with two values changed on purpose, one of class H1 and one descriptive,
       `compare.py` finds both. The script is given the copy's own SHA-256, because the copy is not in the run manifest,
       and the input check report. A changed value also contradicts the rest of the copy, so the exit status is 5; the
       two listed fields and their classes decide, not the status;
    6. the transcript shows that the agent read only its task folder and used only the standard library.
  - **A disagreement,** other than the two of condition 5. The single resolution agent of §6.1 is started, to find on
    which side the error lies. The rehearsal is not successful in either case, also when the agent erred. The cause is
    recorded. A new rehearsal needs the author's decision; agents are never started one after another until a comparison
    is clean. An incomplete PRR follows Q-A2: at most two further agents with the same material.
  - **A later change of the code (C3 (a)).** The driver produces both packages again. The rehearsal stands if
    `INSTRUCTIONS_F3.md`, `OUTPUT_SCHEMA.json`, `compare.py`, `check_inputs.py` and `requirements.lock` are unchanged and
    every file of `F3_INPUTS/` and `RESULTS.json` are byte-identical in both packages, and if no rule of §3, §4 or §6.1 that
    the instructions use has changed (the agent reads these sections). Otherwise it is repeated. A change of wording there
    is recorded and put to the author. This is checked before the gate certificate and again before the freeze (§8 steps 7 and 9).
  - **Files:** new `audit/v06/prr_rehearsal.py` and `tests/test_v06_prr_c_rehearsal.py`. Every other file is unchanged; a
    need to change one stops the work and goes to the author.
  - **What it does not show:** the chain, the salt, the seal and the reading of real labels; the branch `f6_ok` false
    (only B's tests cover it); a decision other than the one that occurs; another machine; a zero variance; a
    discordance of the bootstrap; no selected world, or only one; a selected world without a contested atom of one of
    the two types; an ineligible world that fails in OR or D; class units that are absent, not computed or have μ⁻ > 0.
    The reviewer K4 tested the last group for the run's code by a program of its own. The two rehearsals share part of
    their worlds, so they are not two independent samples.
- **Part 3c-2, the repair round after the independent review K4 (author, 2026-12-22: 1 (a), 2 (a), 3 (a) and the stop
  rule; §10).** Where it differs from B's conditions above, it holds.
  - **Files.** Changed: `audit/v06/f3/INSTRUCTIONS_F3.md` and `audit/v06/f3/OUTPUT_SCHEMA.json` (by the designer, with
    the author's approval of the text), `audit/v06/f3/compare.py`, `audit/v06/f3/check_inputs.py`, `audit/v06/ttest.py`
    (by the coder), and the tests `tests/test_v06_prr_b_compare.py`, `tests/test_v06_prr_b_check_inputs.py`,
    `tests/test_v06_plasmode_ttest.py` and `tests/test_v06_confirm_h1.py`. Only as far as these changes require:
    `tests/test_v06_prr_b_results.py` and `tests/test_v06_prr_c_rehearsal.py`. `audit/v06/prr_rehearsal.py`: only the H1
    value that its changed copy alters in the second rehearsal, and a changed fraction is written in lowest terms. A need
    to change another file stops the work and goes to the author.
  - **`compare.py`:**
    - **The run's file.** A new required argument `--run-sha256` holds the SHA-256 of `RESULTS.json` from the run
      manifest. The script refuses (exit status 3, no report) a run file that is missing, cannot be read, does not
      validate or has another hash.
    - **Forms.** After the schema, an agent's `PRR_RESULT.json` and the run's file are checked for the forms of §6.1:
      every fraction in lowest terms, every double equal to the `repr` of its value (only `h1.crit` is written as its
      `float.hex`, which the schema fixes), every count a JSON integer. An error makes the document not valid. In the
      resolution agent's result alone, a string that the schema declares a fraction or a double and that reads as a number
      is written in the right form (a fraction in lowest terms, also a zero such as "0/5"; a double as its `repr`), and a
      whole JSON number as an integer; if the document then validates, it counts, and the report lists what was put right.
      A p outside [0, 1] stays a disagreement, if the schema accepts its form.
    - **The blocks.** If the run's outcome is outcome 2, a node's `x-prr-blocks-outcome-2` is used where it exists, else
      `x-prr-blocks`. The class follows from the list that is used.
    - **Resolution and objections.** With a complete resolution agent, each disagreement of the PRR is judged in its own
      respect: for a list of another length only the length; for another type only the type, and the value too if the
      run's is a single value; for a missing field its presence and its type, and the value too if it is a single value.
      Every other difference of the resolution agent from the run, at every path that is not a confirmed disagreement,
      is an objection, with the three values, the blocks and the class. An objection withdraws nothing. `pending` then
      holds "objection". So a disagreement withdraws a block only if the resolution agent, too, differs from the run in
      a field of that block or gives no value for it.
    - **Input check reports.** A report counts only if its `manifest_sha256` is the `inputs_manifest_sha256` of the
      run's file and it is complete: `fields` has exactly one entry for `MANIFEST.json`, for `RUN.json` and for every
      attempt file of the `attempts` in the run's file (others may follow); `checks` has `manifest`, `attempt_files` and
      `bootstrap`, and the five checks for every attempt that the run's file lists as eligible or ineligible. For
      `BOOTSTRAP.json` the report states in `bootstrap_present` (true or false) whether the folder holds the file; `fields`
      has exactly one entry for it if true and none if false, else the report is not complete. The rule of question 3
      rests on this statement. A report that does not count is recorded with the reason, gives no failure and
      leaves the input check incomplete. An error of an agent in its own list of attempts does not touch this measure.
    - **An agent's `INPUT_CHECKS.json`** counts only if its `manifest_sha256` is that of the agent's own result and that
      of the run's file, and it is complete in the same sense. Otherwise it is recorded as "foreign" or "incomplete", with
      the consequences of an invalid record.
    - **Contradictions.** The fixed list, checked in the run's file: the numbers of attempts, of selected worlds and the
      status counts fit the lists; `stop_rule_holds` is true; the outcome is outcome 2 iff fewer than `n_required`
      worlds are selected, else "supported" iff `reject`; `h1.n` is `n_required`, `df` is n − 1, the mean is the exact
      mean of the worlds' M_L, `degenerate` holds iff the variance is 0, and `t_squared` is null iff degenerate; the
      mirror status is "PASS", or "NOT_EVALUABLE" with no selected world; with `n_required` selected worlds the
      bootstrap and the intervals exist and the discordance follows from the bound and `reject`; every identity of the
      means that is not null is true. A failed one is listed, and `pending` holds "run_consistency". The list is short on
      purpose: an error that the run and the agent share passes if it breaks none of these identities.
    - **The report** also names, for the verdict and for every withdrawn block, the first confirmed path by the rule of
      §4 (the root properties in the order of the schema's `required` list, then list positions as numbers and names by
      code point); it shows values without a cut up to 2,000 characters; and it records the SHA-256 of the lock file. It
      is written also when an agent's text holds a character that UTF-8 cannot carry (as its JSON escape).
      The exit statuses keep their meaning: 5 for anything pending.
  - **`check_inputs.py`:**
    - a folder without `RUN.json`, also when the manifest does not list it, and an entry of the folder that is not a
      regular file, are failures of the `manifest` check that name it; an absent `RUN.json` also gets a failed entry in
      `fields`;
    - every constant of `RUN.json` must equal the protocol's, `t_crit` = "0x1.b2f9fd22b609ap+0" included;
    - the field check looks at every value at every depth: a rule's id is a string, and no class unit names a relation
      atom or an atom twice. A class unit outside the vocabulary is no failure (instructions, section 5.1);
    - a malformed value never stops the tool: a check that it makes impossible is a failed check with the reason. An
      attempt file whose status cannot be read (listed but absent, no regular file, no JSON, no object, an unknown
      `stage_status`) has a failed entry in `fields` and fails its five checks.
  - **`ttest.py`:** `t_cdf` uses the complementary form for |t| ≤ 1 and t² ≤ df: with y = t²/(df + t²), ½ ± ½·I_y(½,
    df/2). For every other t the code stays as it is. `t_crit_95(29)` keeps its value bit for bit, and p for df = 29 is
    within 10⁻¹⁴ of a reference computed with at least 40 digits, on a fixed grid from |t| = 10⁻¹² to 6, both signs. The
    threshold, the decision and the recorded studies do not change.
  - **Tests.** Every example of K4 and of the external model (§10) that was reproduced becomes a test. The two result
    files of the rehearsals of 2026-12-22 stay valid, and the script finds no contradiction in them.
  - **Afterwards, each with the author's approval:** the full test run; the commit; both packages produced twice; both
    rehearsals repeated with new agents by the rules of C, with the same function, attempts and seeds; a check of the
    changed places only, by a fresh agent of the Independent session. The rehearsals of 2026-12-22 were successful and
    stay on record; they are repeated because the material changed (C3), not because of their result.
  - **The stop rule (author, 2026-12-22).** After this round a further one is opened only for a defect through which a
    wrong number passes or a right one is withdrawn. Any other finding is recorded as a limitation.
  - **The last repairs, after the check of the changed places (author, 2026-12-22).** That check found one such defect and
    two more that need wrong files (§10). The bullets above state the repaired rules. Changed: `INSTRUCTIONS_F3.md`,
    `compare.py`, `check_inputs.py`, `tests/test_v06_prr_b_compare.py` and `tests/test_v06_prr_b_check_inputs.py`, with
    `tests/test_v06_prr_c_rehearsal.py` only as far as these require; a need to change another file stops the work and
    goes to the author. A test with random pairs of damaged results of both agents shows the last sentence of
    "Resolution and objections", and that no difference of the second agent stays unlisted. Afterwards: the full test run,
    the commit, the packages and both rehearsals again (C3), and a confirmation by the reviewer of that check, for its own
    findings only. The next review is that of §8 step 6.
  - **The closing rules (author, 2026-12-23, (c)).** What was still open after the reviewer's confirmation is closed by
    the procedure (§4, §6.1 and §8 step 13), not by code. No file of `audit/v06/f3/` changes. Where these rules differ from
    a bullet above, they hold.
    - **The format check.** `compare.py --run REFERENCE --run-sha256 ⟨its SHA-256⟩ --prr-attempt ⟨a folder with a copy of
      the agent's PRR_RESULT.json only⟩ --out ⟨report⟩`. REFERENCE is a valid synthetic result file, the `RESULTS.json` of
      the small rehearsal (SHA-256 8314df72abede3e29c63067cf5ecb200f9188dbe0b3bc0c216ba5dfd3a7554de), never the run's file.
      Only `prr_attempts[0].prr_result` of the report is read: `valid`, `json_error` and `schema_errors`. With `valid` true
      there is no error of form. Otherwise each error is one line, its path, a colon and its message, unchanged. The rest
      of this report compares the agent with synthetic data and is read by nobody.
    - **The message of the format round:**

      > The format check of your output\PRR_RESULT.json found errors. The check reads only the form of the file, against
      > OUTPUT_SCHEMA.json and section 4 of the instructions. It says nothing about whether a number is right. Its list, one
      > line per error, path and message:
      >
      > ⟨the lines⟩
      >
      > A path can name a whole object; the error is then in one or more of its fields. The check may find further errors
      > after these are corrected.
      > - First copy the file as it is to output\PRR_RESULT_⟨round⟩.json. Then correct output\PRR_RESULT.json.
      > - Correct only the form: write the same value in the form that the schema and section 4 demand. Do not change a
      >   value. If a field is missing, write the value that you computed for it.
      > - The rules of your task folder stay the same.
      > - Finish with one short message: done or not done, and the paths of the fields you corrected. State no numbers.

    - **Known gaps, kept (author, 2026-12-23).** (a) In outcome 2, if both agents give the list `worlds` the same wrong
      length, or the same wrong `attempt` in it, the outcome sentence is withdrawn though both have the selection right.
      (b) A second agent that gives no result at all, or no valid one after three corrections, leaves the first agent's
      disagreement standing (§6.1), which can withdraw a right number; the notice says that it was left unresolved. (c) The
      list of contradictions reads the flag of an identity and does not compute it; an error that the run and the agent
      share can pass. In (a) and (b) the report says less than it could, never something wrong.
    - **Three more, kept after the final blind review (author, 2026-12-23).** (d) If the run's own `RESULTS.json` does not
      validate, `compare.py` ends without a report; the PRR is then incomplete, and the notice of §4 gives this reason. (e) The
      format check names at most 50 errors a round, so one systematic slip in more than 150 places cannot be listed in full in
      three rounds. The message tells the agent that there can be more of the same kind; if it corrects only the listed ones, a
      finished computation counts as incomplete. (f) The second report about a forbidden field comes from the same deterministic
      tool, so it guards against a slip of the operator, not against an error of the tool. In all three a right result can be
      withheld; no wrong number passes. A repair would change the frozen contract of the agents and repeat both rehearsals.
    - **The next review is that of §8 step 6.** It covers these rules too.
- **The repairs after the final blind review (author, 2026-12-23: K1 (a), K2 (a), K3 (a) and the list of §10).** Their rules stand in
  the sections above, marked with this date. This item fixes the scope of the code.
  - **Changed files:** in `audit/v06/confirm/`: `chain.py`, `salt.py`, `run_v06.py`, `runlog.py`, `package.py`, `runner.py`,
    `attempts.py`, `pipeline.py`, `primary.py`, `further.py`, `structure.py`, `report.py`, `fidelity.py` and, only if the
    contested atoms need it, `results.py`; `t2.py`, only the rows of the reading table and its heading's test (added on
    2026-12-23, after the coder's stop); `audit/v06/indep/folds.py`; `audit/v06/gate/lock.py`; `audit/v06/clone_verify.py`;
    `audit/v06/prr_rehearsal.py`, only as far as the start information has new fields; the opening comments of
    `audit/v06/folds.py` and `audit/v06/sealed_labels.py`, without a change of code.
  - **New files:** `audit/v06/highest_scored.py`, `tests/test_v06_highest_scored.py` and `tests/test_v06_freeze_path.py`. Existing
    tests change only where a rule of this date changes what they expect, or where they expect the state before the certificate
    or the freeze (three tests of `tests/test_v06_provenance_table.py` and `tests/test_v06_freeze_tool.py`).
  - **Not changed:** the five files of the PRR contract (C3), the test, its threshold, the arms, the worlds, the seeds and every
    frozen file. `F3_INPUTS/` and `RESULTS.json` of both rehearsal packages must come out byte-identical; otherwise the work
    stops. A need to change another file stops the work and goes to the author.
  - **`highest_scored.py`** follows §3.3, V1. It uses the standard library only and reads `RESULTS.json` and `F3_INPUTS/` of a
    published package. It first computes every component AUC of arm L again and refuses if one differs.
  - **Afterwards, each with the author's approval:** the full test run; the commit; both packages produced again (C3); the smoke
    test; a check of the changed places only, by a fresh agent of the Independent session.
  - **The wording of §3, §4 and §6.1** that changed on this date touches no rule that the agents' instructions use (C3): the printed
    sentences, the reading table, the notices, F1, what F1–F8 take as given, and the sentence of P1 about a field that is
    missing, which now says what the script has always done.
- **The end of the reviews, and the known gaps (author, 2026-12-24).** The narrow check of the repairs and two readings by an external
  model (§10) showed no path to a wrong H1; this is what these readers found, not a proof. The code stays as it is at `b6765c8`.
  Reviews are over before step 7. They are opened again only for a concrete example that makes a result wrong, spends the salt or
  loses a sound run, prevents a publication that this file demands, or makes a binding statement of this file false. Known and kept:
  - **The run log.** A line that a full disk, a power failure or a killed process left in part, or without its line feed, is not
    repaired. Before the start, no further `test` may then be possible, and a new freeze is needed. A program that holds the log or
    the package for longer than the tries last can end a sound run, or can make a recorded start look like a failed check; the next
    `test` refuses, and the attempt is an incomplete one (§8 step 12). Only one `test` is started at a time, with other programs closed.
  - **`written` and an error.** If `written` stands in the log in full although the command ended with an error after it, the log
    decides, also over a `failure` line that follows it: the package is complete, and its hash is the SHA-256 of `RUN_MANIFEST.json`.
  - **The draw of the salt (added with the last check, 2026-12-24).** A stop in the instant between the draw and the write of its record loses the salt. The file then holds the
    mark of an unfinished draw. No other salt is drawn, and a new freeze is needed.
  - **The receipt helper** cannot be called again after a stop between its two files. A missing file is then copied from the Independent
    session's record; one that was written in part is set aside, and this is recorded. `report` checks both files. The helper accepts
    a recorded prefix that ends before `written`, and the readers of the log do not ask for `package_started`; the Independent session
    looks for both in the prefix before it writes its record.
  - **The highest-scored analysis** (§3.3) is run on the results commit, directly after the checks of `report` have passed there, and
    writes outside the package. It does not check the manifest itself: equal AUCs alone do not show that no score was changed.
  - **K1 (§3.3)** goes before the rule of §4 on score disagreements where only E_min or E_max is concerned; the notice then names the
    exception's type only. In the S arm the same event ends the run as a crash. The rehearsal driver does not record a formatting
    error of the withheld sections.
  - **Sentences of the run's own report.** `REPORT.txt` never changes. The final report (§8 step 14) uses these sentences in place of
    the fixed ones, and says so, wherever the block concerned is printed and not withdrawn (§6.1):
    1. In the limitations block: "The 5% level of the H1 test is nominal. It assumes that the t distribution describes the standardized mean of 30 world
       values when their expectation is 0.50; this has not been established for the system's own scores." The run's report speaks of "the
       mean of 30 world values".
    2. Beside the identity of the means: "The identity was checked on the unrounded values; the rounded numbers need not add up."
    3. If F6 failed, in block 7: "Arm E gives every source the same degree, so its AUC_OR is 0.50 by construction. Its level is printed
       so that the level of L is not read alone."
    4. In outcome 4, if the unrounded mean is 0.556 or more, in place of the second sentence: "The observed mean is not below the size
       the design was planned for (a macro-AUC of 0.556), so this is no finding against that size."
    5. If the notice of K1 is printed, "blocks 1 to 9" means everything that stands before the notice.
    6. An attempt without a complete run package has no final report. Its account says, after a crash or an interruption, that the line
       "Failed check" names a stop and not a check.

## 10. Changes, drafts and repairs

**Changes from v0.5:**

| Change | Source |
|---|---|
| The primary test is H1, a superiority test of the within-component macro-AUC against 0.50; T-2 is secondary | D1, D2, R1-6, R1-8 |
| Held-out evaluation: four-fold atom-cluster cross-fitting instead of in-sample degrees | D3, the F study |
| An unthresholded common claim universe with three components | D2.2, D2.3, R1-5 |
| ω = 1.00: every generated row in `D_derive` | D4, the density review |
| Arms: learned, matched within-pair shuffled, equal, in-sample, true reference | PLAN §4; the matched-pair decisions |
| N = 30 eligible worlds from at most 64 attempts | D5 |
| The reversal twin becomes a mirror identity | the verdict mapping |
| Seeds in a new range by role from the post-freeze salt | R1-10, the salt decision |

**Changes from the plan** (PLAN text that this file reads differently; designer's list for the author):

| Plan | This file | Why |
|---|---|---|
| D3, R1-2, R1-5, R1-6, R1-8, R1-17: "two folds", "both passes", "M_w = (M_w,A + M_w,B)/2" | four folds, every evaluation pass, M_w the mean of four fold values | F = 4 (2026-12-01) |
| D3: R4 premises together with probability 0.25 per pass, 0.50 in at least one | 1/16 per given fold, 1/4 for some fold | F = 4 (designer's update) |
| D2.5, R1-10 (first version): a fixed number P of random permutations | the 16 within-pair permutations, enumerated | the conditional H3 and the mask decision |
| D5.3, R1-8: "N is still chosen by the joint power of H1 and H3"; "P(R1 ∩ R3) ≥ 0.80" | the H1-only requirement, P(R1) | after plasmode run 3 |
| D3 and §7: the equal-reliability null family before the freeze | retired as a gate; not run | after plasmode run 3 |
| R1-9 first version: "the reversal twin must fail" | the mirror identity | the verdict mapping |
| §7 of the plan: "development and confirmatory ranges fixed and disjoint" | a concrete range and formula (§7) | R1-10, designer's proposal |
| the run-3 decision's mandatory H3 sentence ("… cannot be separated from information arising from the opportunity/coverage structure …") | the author's text of 2026-12-06 (§4, block 6) | the author's review of draft 1: K0 shows that the historical criterion can be met at κ = 0, not which part of the real contrast is opportunity-borne |

**Drafts:**

| Draft | Date | Change |
|---|---|---|
| 1 | 2026-12-06 | first draft, from the plan's decisions up to `3841efc` and the sequencing decision |
| 2 | 2026-12-06 | the author's methodological review of draft 1 (below) |

**The author's review of draft 1 (2026-12-06):**

| Point | Decision | Change in draft 2 |
|---|---|---|
| no `SPEC_v0.6.md` | accepted | none |
| F1–F7, post-run recomputation | accepted, with an addition | F8: an independent check of eligibility and of the selection of the first 30 eligible worlds (§6.1) |
| the gate (§6.3) | not accepted as drafted: the controls' construction and pass/fail rules were underdetermined | §6.3 rewritten: a truth-free path, fixed worlds (draw indices 0–29), the midrank definition, graded synthetic labels with a symmetric eligibility repair, a null world, a two-component control, the pass rule = Truth_Gate's FALSIFIABLE, the one-component property reported outside the certificate |
| the seed formula and range | accepted on condition | one exact PRNG path per role, the `core_sha256` field, the index format, a uniqueness check of the 193 seeds with a prespecified collision path, the salt's two uses kept apart (§7) |
| number formats | accepted | §4 |
| "It indicates that …" | accepted | the review parenthesis removed from §4, block 9 |
| R1-15 | accepted, with an exact computation | the author's pooling rule (§3.3); also reported in the partial-sample case (§4) |
| I-1–I-9 | accepted | §5 |
| A. the run order | eligibility needs the labels, so it cannot precede F1–F4 | the author's order (§8 step 11, §6.1, §3.1): generation and validity; the truth-free pipeline and F1–F4 on every valid world; then the labels and eligibility; the first 30 eligible in attempt order; F5, H1 and the descriptive analyses |
| B. zero variance in the t-statistic | undefined in draft 1 | an explicit rule in the test function (§3.2), for H1, its recomputations and the gate |
| E. the order of review and gate | inverted in draft 1 | smoke test → blind review → repairs and re-test → gate certificate → final freeze checks (§8) |
| F. two K0 sentences stronger than K0 shows | §1 and §4 block 6 | §1's reason and block 6 reworded (the author's text for block 6 replaces the run-3 sentence) |
| G. R1-15 in the partial-sample report | unspecified | included; "not computable" with zero evaluable worlds (§4) |

**The author's review of draft 2 (2026-12-06):**

| Point | Decision | Change in draft 3 |
|---|---|---|
| the zero-variance rule | accepted | §3.2 states that t = 0, p = 0.5 at M̄ = 0.50 is a prespecified convention for the degenerate 0/0 case, that s_M = 0 is detected exactly, that one function serves H1, its recomputations and the gate, and that the report says whether the case occurred |
| the gate's parameters and 100 samples | accepted with corrections | §6.3: Truth_Gate's exact rules (one-sided Wilson, a = 0.05/(2·5) = 0.005, z = 2.5758, SL spelled out, the thresholds at n = 100: at least 70 HOLDS for plus, at most 10 for the other streams); what the rules show and do not show; the risk of a chance failure recomputed (draft 2's "a few in a thousand" was wrong); the midrank, the repair, the independence of the samples, the words "H1 rejected", HOLDS and pass kept apart; the one-component branch outside the certificate |
| the seed path and the collision rule | accepted on condition | §7: the role-index table (193), the exact formula (field, bytes, digest part, byte order, modulo, offset), one fixed order for the collision loop, the final check, no claim of independent streams, no alternative API |
| the new H3 text | accepted | §4 block 6; the sentence "It indicates that …" read only about the K0 setup |

**Drafts (continued):**

| Draft | Date | Change |
|---|---|---|
| 3 | 2026-12-06 | the author's review of draft 2 (above) |

**The author's review of draft 3 (2026-12-06):** the zero-variance convention, the gate's parameters with the corrected
risk table (checked independently by the author), the 193 seeds with the deterministic collision rule, and the H3/K0
text are accepted; no new methodological change. Additions for the mapping stage, entered above: the version lock of
Truth_Gate v0.5.1 (§6.3), the automatic checks of the certificate fields and the threshold tests (§6.3), and the test
of the seed pre-image (§7). Next: the text–code mapping table (§8, step 3), in which the Truth_Gate version, the
certificate fields and the seed pre-image are matched one to one.

**Appendix A, the text–code mapping table (2026-12-06):** draft A1 (60 rows and six text items T1–T6 found while
mapping); the author's review: T1–T4 and T6 accepted and written into §3.2–§3.4; T5 held back until it had a complete
algorithm; the row count (A39b a separate item), the three code statuses with a provenance record, the independence
boundary of `audit/v06/indep/` and the test rule required; draft A2 entered them with the boundary-case table A.9; T5
decided with the author's text (§3.3) and mapped as A31, descriptive and separate from the baseline E arm and from H1.
The author approved the commit on these conditions.

**Questions from the coder's phase 1, decided by the author (2026-12-06):** U1 the freeze-record addendum (§8.10); U2 the
ten SALT.json fields, all checked by a pre-check (§8.10, A3b); U3 one confirmatory truth module `confirm/seal.py`,
imported only by `confirm/runner.py`, re-checking the chain itself (§8.10, A10, A10b, A15); U4 the summary statistics
with inclusive Tukey hinges (§4); U5 the printing of p and of infinite or degenerate t (§3.2, §4); U6 fail-fast on a
correctness-check failure, never on a normal attempt outcome (§4); U7 the printed counters and "not yet evaluated" (§4);
U8 the zero-variance status lines (§4); U9 the in-sample estimates in F2 (§6.1); Q3 the pinned binary64 threshold
(§3.2); Q5 "exceeds 0.50" means > 0.50 (no change). Then Q11 (`remote_main_seen_before_draw` is a commit id, with the
SHA-1 format and the ancestry check; draft 3's "true" was the designer's error), Q12 (the forbidden attributes as in the
development boundary test, and `params` only as `world.params.n_sources` in `outer.py`), Q13 (the ten-field schema, the
explicit cross-file field list, the confidentiality of the raw salt), Q14 (the addendum in one commit, the freeze-time
content a byte-for-byte prefix, the row exactly once inside its section) and Q15 ("fold: not applicable" only for
checks not tied to a fold) were decided by the author. The publication order of the salt that Q13 implies was then
decided by the author (§8.10: the digest public before the run, the raw salt private until the run package is fixed,
with the safeguards A, B and C), and option (a) for a failed or interrupted run (§8 step 12: no retry; the failed attempt
kept as an immutable failure package; any later attempt only under a new freeze and a new salt); the start of
confirmatory execution is a designer's completion, accepted by the author (§8 step 12). At the phase-1 closure review
(2026-12-06) the author decided Q16 (a) (merge commits count in the one-commit rule of `run/v06/SALT.json`; a linear
history with the salt commit before the addendum commit fails with the order code, a merge with the one-commit code;
§8 step 11), Q18 (a) (every advertised public ref, pull-request refs included, is fetched into a separate namespace,
verified against the first inventory, peeled and checked, and the inventory listed again; §8.10 step 5) and accepted
N1 (the type-exact recursive comparison of the record and SALT.json), N2 (`git status --porcelain
--untracked-files=all`) and N3 (one explicit order test). Q17 needed no change. For P1 the author chose option (b):
the restriction on `params` access applies to the validation path rather than to every module of `audit/v06`, and
the separately frozen plasmode, whose `FrozenParams.params` are its own calibration parameters, is outside it and
may not be imported by the validation path. The designer then found that the transitive imports reach frozen code
outside `audit/v06` (9 lines with `params` accesses, among them reads of `world.params.source_reliabilities` in the
v0.3 evaluator, and the call of `support_degrees_from_world` inside `Context.from_world`); the author again chose (b):
the whole closure is scanned, the existing frozen accesses are pinned in a narrow, hash-bound exception register, and
runtime tests check that the context's support degrees do not reach the estimates or the scores and that the legacy
v0.3 evaluator is never called (§8.10). The class name "encoder context" corrects the designer-reported fact behind
the author's "generation-side" class (the true reliabilities enter the frozen encoder's context, not the generation of
the source data); the author approved the corrected sentence, entered in §8.10 (the truth boundary) and A15. The status of the implementation, the test evidence and its limits at the phase-1 closure are recorded in Appendix A.10. In phase 2a the author decided Q1 (a) (an F6 failure withholds the H3 block and the S-dependent H2 quantities, keeps ΔH2 and its interval, the run stays valid, with the notice of §6.1), Q2 (a) (two world-level H2 intervals, none per component) and Q3 (a) (no H2 interval in the partial-sample report). In phase 2b (2026-12-07) the author decided 2b-1 (a) (the `perm` seed role, 1,280 pairs after the first 193, 1,473 in all, the raw attempt index, the frozen v0.5 permutation function with a table seeder), 2b-2 (a) (the cross-fitted T-2 as four descriptive fold rows with the frozen v0.5 Wilson bound, never pooled, no decision), 2b-3 (a) (the pooled AUC for arm L only), 2b-4 (b) (the masks reported for the five arms L, S, E, IN and TRUE), 2b-5 (a) (no bootstrap interval on the ≥ 5/≥ 5 subset) and 2b-6 (a) (the further descriptive analyses and the interpretation section after block 9, with the no-row sentences); for the assignment-sensitive mask (A35) under 2b-4 the author then chose (a): one mask per world-fold, built from L's degrees under the S arm's 16 permutations and used unchanged in all five arms (§3.3). The phase-2 implementation status, its test evidence and its limits are recorded in Appendix A.11. In phase 3a (2026-12-07) the author decided 3a-1 (a) (the run log in `run/v06/RUN_LOG.jsonl`, git-ignored by an entry in the freeze commit, append-only, outside the manifest, added explicitly to the final publication of a successful or a failed run, a hashed copy in a failure package), 3a-2 (a) (`RECEIPT.json` with exactly three fields as an integrity gate before `report`; no separate command) and 3a-3 (a) (the platform information inside the hashed `ENVIRONMENT.json`; `reproduce` refuses on a platform difference before comparing results; another platform needs a new decision) (§8 step 12). The designer's completions are marked there: the mechanical check of the `.gitignore` entry, the reading of the published log by `reproduce`, the meaning of "recomputed from the package's files", the canonical form of the receipt and the ten defined platform fields. On the same day the author accepted these completions and extended N2 with option (a) and a narrowed exemption list (§8 step 10.5, "Ignored paths"). The clean-tree check includes ignored paths. Only the exact run-log file is exempt; the designer's proposed exemption for `__pycache__` was rejected. Compiled files are removed before the run, and the run starts with bytecode writing disabled. `reproduce` writes its own log outside the repository. A failure is a pre-run failure, repeatable under the same freeze and salt. At the author's request the platform fields were given an explicit source and normalization each. `simd` became `simd_dispatch`, which is NumPy's runtime selection and not the CPU's capability, and `cpu_features` was added (eleven fields). The author then approved the 3a design completions as a whole (2026-12-07), with five changes:
- `sys.pycache_prefix is None` is an exact condition, and the five-step bytecode chain is fixed (since `-B` stops writing, not reading).
- `--repro-log` is judged on the canonical path, with no return into the repository through a link or a junction, and never over a protected file.
- The private `cpu_features` is accepted under the exact NumPy version, with no silent fallback and a canonical serialization of names and booleans.
- `runtime_environment` was added: the five OpenBLAS and OpenMP variables with their values or unset state, the running OpenBLAS core, its configuration and its number of threads. It is in the manifest's hash scope, and `reproduce` refuses before starting on a difference.
- No automatic cleaning of the real repository's ignored paths: they are inventoried and their contents reviewed, what is needed is archived outside the repository, the rest is removed under control, and N2 is run again (§8 step 10.5).

After the designer's verification the author accepted the closure of part 3a (Appendix A.12) and decided three questions, each with option (a):
- the index flags and caches (§8 step 10.5);
- the run log at receipt, recording `run_log_sha256` and `run_log_byte_length` in the Independent session's own record while `RECEIPT.json` keeps three fields (§8 step 12);
- a separate local commit for part 3a.

The author also decided that the 13 files under `run_dev/` are archived raw outside the repository now, and that the `.pyc` files are cleaned at the last N2 cleaning.

After the 3a commit the author decided three more questions, each with option (a), and accepted the designer's order of work:
- the file-system audit as a third clean-tree check beside the status and the index flags, with a `.git` file or directory anywhere below the root rejected (§8 step 10.5);
- the raw archive of the 1,150 incomplete git object stores under `run_dev/`, as an operation separate from the 13-file archive, with the sources removed only at the last N2 cleaning (§8 step 10.5);
- the mechanics of the run log at receipt (§8 step 12): the Independent session's five-field record, copied byte for byte to the tracked `run/v06/RECEIPT_RECORD.json` and checked by `report` and `reproduce`, and the final hash of the published log kept in the Independent session's post-run audit.

The order of work: one implementation specification, then the designer's independent review, then a separate approval for a follow-up commit. The 3a commit is never amended. Part 3b needs its own design and methodological approval.

The design of part 3b (the gate, A49–A55) was reviewed by the author on 2026-12-07 and its architecture accepted (§6.3, "The design of part 3b"). The author's decisions:
- the structural dry run before the certificate (question 1, option (a)), not a quick run;
- the text corrections T-a (how the minus stream is paired) and T-b (the stream name in the seed);
- A54 in `audit/v06/gate/lock.py` (question 3, option (a));
- the gate in the P1 closure scan and register (question 4, option (a)).

The designer's completions D1–D7 were accepted, with the author's refinements:
- the exact keys, types, insertion order and group coverage (D1);
- the generator of each stream and sample, the draw order and the normative `if`/`elif` repair with an invariance test (D2);
- structural FAILS kept apart from an unexpected exception (D3);
- the tests of the score reversal (D4);
- immutable stored structures (D5);
- the outside report recorded with its meaning (D6);
- the full 40-character tag commit (D7).

The author added a methodological note: the two-component control need not fail by construction, and K4 decides. These are methodological decisions only; they do not authorize implementing part 3b, a commit, a push, part 3c, the freeze, the salt or the run.

**Corrected afterwards (2026-12-07): the identity of Truth_Gate v0.5.1.** The version lock of 2026-12-06 (§6.3; in the committed text since `a45f581`, draft 3), A54 and D7 called `f45d5c6078e93f895f2488497ede110f5b506709` the tag's commit. It is the SHA of the annotated tag object: `git cat-file -t v0.5.1` prints `tag`. The tag points to the commit `0aed4249f9023a449ee7efc86d17c090777f5eac`, which is the 0.5.1 release commit, as the README states. D7 as written would have compared the peeled commit with the tag object's SHA, and so would have refused a correct checkout: the error blocked, it did not pass anything silently. No code had used the value. v0.5's `GATE_TOOL.json` records the tag name and the checkout commit, so it is not affected. The designer found the error while writing the implementation specification. The author chose option (a): both identities are recorded and checked separately, by three normative checks (§6.3 D7, A54): the object type `tag`, which refuses a lightweight tag; the tag object's SHA; and the peeled commit. If any check fails, the lock stays closed. On 2026-12-07, in the local kapi-oss checkout (HEAD `41967f5`), `truth_gate/`, `kapi/` and `protocol/` are identical to the tag and clean. The committed text keeps the old wording in history. It is corrected here, never rewritten in a commit.

**The completions of the 3b implementation specification (author, 2026-12-07)** are accepted as recorded in §6.3 ("Completions of the implementation specification"), with the author's two safeguards: the closure is accepted by its agreement with the register, not by a module count; and the direct calls use the existing canonical functions without rewriting or imitating their semantics. A test must show that `confirm.access` is never used to reach truth data. The author also corrected the record of the approvals: the earlier marking of the 3b implementation as approved was an error. The decision on the tag identity and the completions does not authorize coding, a commit or a push. The order of review is: the corrected PREREG decisions recorded; the coder's implementation report with the start and end Git state; the designer's independent review; the run of the 36 test modules and its review; a separate commit decision.

**The 3b implementation approved (author, 2026-12-07).**

*Coding.* After the correction above, the author explicitly authorized the 3b implementation, under the corrected PREREG (option 1(a)).

*The coder's earlier work.* The coder had been working under the earlier marking. The designer stopped it when the correction was read. Its work in progress stays in place: 14 new files and the two register files. It has not been reviewed, tested or accepted. The coder first records the working tree as the starting state and inventories it, then continues.

*The world path.* It gets one implementation, `audit/v06/confirm/worldpath.py`, with `attempts.py` re-exporting its objects (option 2(a); §6.3, "One implementation of the world path").

*The file boundary.* It is widened to six paths: §6.3, "The authorised file boundary".

*The dependency boundary.* The decisions of A50 are confirmed. The gate does not import `confirm.attempts`. The "runner" class covers both packages. `confirm.access` may stay in the closure, but must not read truth, and a test shows this. `certify.py` does not import the v0.2 base. The 109 modules are an observed result, not a threshold. The closure is judged by the agreement of the real import and run-time dependencies with the register.

*What is and is not approved.*
- **Approved:** the seven-step dry run is coded and its behaviour tested on fixtures, as is the probe contract.
- **Not approved:** the dry run on the 30 real development worlds. Testing the mechanism and running the real worlds through it are different operations.
- **Planned:** the 36-module regression run, after the designer's review.
- **Need a separate approval:** a commit.
- **Remain unapproved:** a push, part 3c, the freeze, the salt and the real certification run.

**The design of part 3c (author's review, 2026-12-08).**

*Accepted.* The author accepted the architecture of the designer's proposal: part 3c-1 is the integrity and reproducibility layer before the freeze, and part 3c-2 is the independent recomputation F3. The author also accepted the three text completions, extended as follows:
- the frozen status line;
- the root `audit/v06/` in "Where new code lives";
- P1 checked both ways.

*The decisions.* S1 (a), S2 (b), S3 (a), S4 (a), S5 (a), S6 (a), S7 (a), with the technical conditions 8.1–8.6. The provisions of part 3c-1 (S3–S7 and the conditions) are written in §9 and in Appendix A's A58, A59 and "Where new code lives". Pointers are added in §8 step 4 and in §6.3.

*Part 3c-2.* Its decisions, S1 (a) and S2 (b), are kept in the decision register. Their provisions enter this text with the F3 instructions, after part 3c-1 (S7 (a)):
- `RESULTS.json` and `F3_INPUTS/`, from one canonical report-data object;
- the scope of F3, field by field with JSON paths;
- the extension of the "Not covered" list of §6.1;
- the number formats and order of operations of binary64.

*The order of work.*
1. Part 3c-1's provisions are recorded.
2. Its implementation authorization is decided separately.
3. Its implementation, review and closure follow.
4. The F3 instructions are drafted and put to the author.
5. Part 3c-2's implementation and closure follow, its boundary with the changes to `run_v06.py` approved separately.

*Not approved.* These decisions authorize no coding, no real run, no commit, no push and no freeze.

**The implementation of part 3c-1 approved (author, 2026-12-08).**

*Conditions and choices accepted.* After the evaluation, the author accepted the designer's completions:
- the gate's `world_record` for both populations;
- AUC conditionally: present in the closure, never called, and never claimed absent;
- the single ignored path `runtime_seconds`;
- mode 100644 as a mechanical condition.

The author also accepted the implementation conditions 1.1–1.4 and A–C, and chose S6 (a) for the output of the development counts: it goes outside the repository; the tool refuses a canonical target inside the repository (links and junctions included) and prints the SHA-256 of the file. Bringing the file into `prereg/v06/DEV_COUNTS_F4.json` is a separate operation with its own approval and a hash check, never implied by a commit approval.

*The classes of writing in condition C.*
- Read-only: `prefreeze_check`, `devcounts`, `clone_verify`, `freeze.py verify`.
- The one defined write: `provenance --write`.
- The manifest is written only under the separate freeze authorization.
- The tests of part 3c-1 write no manifest into the real repository.

*The authorization.* The author explicitly authorized coding part 3c-1 and its fixture tests within the five new tools and their tests (§9, "The file boundary of part 3c-1"). Still not approved:
- a change to an existing file;
- part 3c-2 and F3;
- the real development counts, the reproductions and the real dry run of the gate;
- a commit or a push;
- the freeze, the salt and the certification run.

**The S6 plan and the follow-up to part 3c-1 (author, 2026-12-08).** The author accepted the S6 plan (§9, "The S6 plan") with three decisions:
- decision 1 (a): a `--keep-dir` option for the reproductions;
- decision 2: the order counts, dry run, reproductions;
- decision 3 (a): after a success, the next operation follows under the same approval; any deviation is a hard stop; nothing is chained automatically.

The author added three conditions:
- `all_at_least_two` = 0 is a blocking finding, never a warning;
- a refresh of the stat cache in the truth-gate checkout's `.git/index` is recorded apart from a change of content;
- `S6_RECORD.json` keeps the partial outputs of failed or interrupted operations.

*The authorization.* Coding `--keep-dir` and its fixture tests within `audit/v06/prefreeze_check.py` and `tests/test_v06_prefreeze_*.py` (§9, "The follow-up to part 3c-1"). Still not approved:
- the commit of that change;
- the real development counts, the real dry run of the gate and the four reproductions;
- the transfer of `DEV_COUNTS_F4.json`;
- a push;
- F3 and part 3c-2;
- the freeze, the salt and the certification run.

**The independent review of `--keep-dir` and the repairs (author, 2026-12-08).** At the author's choice (b), the change was reviewed independently before any commit (task `tesaron_v06_keepdir_review1`). The verdict: accept after repairs, with one major finding (F-1) and eight minor ones. The author decided:
- F-2 (a): the limit on process trees is carried by the process checks of S6, with no operating-system mechanism for now;
- F-3 (a): the present exit codes are kept and tested class by class;
- the repairs R3–R8 are accepted;
- a second independent review checks the repairs only (a);
- in a separate decision, R9 (a): `--keep-dir` takes exactly one reproduced file, counted as given, and anything else is refused with exit code 2 before any child process or folder. The stop provisions of the keep mode and of the S6 orchestration are written apart, so the text gives no general stop guarantee of `prefreeze_check`;
- the corrected basis of F-2, which leaves the decision unchanged: some modules of the static closure call `subprocess` or reach such calls, they are not called on the reproduction path as far as a reading of the calls shows, and this is not a proof at run time. As corrected after the second independent review (G-3): five modules call `subprocess` and three more reach them. The first statement wrongly counted nine, and wrongly said that no project module uses `multiprocessing` or `Popen`.

The details are in §9, "The follow-up to part 3c-1", "After the independent review", and in "The S6 plan". *The authorization:* the repairs R3–R8 and R9 within the same four files of code and tests, the text corrections in this file, and the second independent review. Still not approved:
- the commit, which waits for the independent reviews, the full test suite and the integrity check;
- a push;
- the real S6 operations;
- the transfer of `DEV_COUNTS_F4.json`;
- F3 and part 3c-2;
- the freeze, the salt and the certification run.

**The second independent review (2026-12-08; task `tesaron_v06_keepdir_review2`).** The verdict: accept after repairs.
- R3–R8 and R9 are carried out and tested, and the behaviour without `--keep-dir` is unchanged.
- Of the first review's findings, F-1, F-4, F-5, F-6, F-7, F-8 and F-9 are fixed. F-2 and F-3 were partly fixed until the corrections below.
- **G-1 (major):** a repeated `--only` escaped the count of R9, because argparse replaces the list at each `--only`. The repair counts every name over all `--only` options, for the keep check only.
- **G-2:** the evidence line named a folder even when this run had made none. The repair names only a folder made by this run.
- **G-3 to G-5 (text):** the static evidence of F-2, the order and the exact means of the process check, and the statuses of an interruption and of `SystemExit`.
- **G-6:** the scan for deletion is widened.

The designer treated G-1, G-2 and G-6 as the completion of the approved R9, R7 and R8, and corrected the text.

**The third independent review (author, 2026-12-13, (a); task `tesaron_v06_keepdir_review3`).** The author asked for it because G-1 had been major and the safety boundary of R9 had changed afterwards. Its scope was narrow: G-1, G-2 and G-6 in the code and G-3 to G-5 in the text, with no reopening of accepted findings and no general review of the architecture.
- **The verdict:** accept after repairs, with six minor findings.
  - G-2 and G-4 are accepted; G-1, G-3, G-5 and G-6 are partly accepted.
  - The G-1 count is correct and refused before anything else, and the behaviour without `--keep-dir` is unchanged.
- **The repairs:**
  - **H-1:** the scan for deletion also reads the methods of classes and the comparison functions, and it excludes the one temporary directory of the mode without `--keep-dir` by its place, not by its text.
  - **H-2:** a name that is not a reproduced file, such as `A,B`, is refused before any check in the keep mode. Before the repair, all the checks ran before the refusal when `--reproduce` was not given.
  - **H-5:** the code's documentation of the exit statuses matches the table of §9.
  - **H-3, H-4 and H-6 (text):**
    - H-3, the callers in the static evidence;
    - H-4, the sentence on the evidence line;
    - H-6, the order of these entries.
- **The designer's handling:** H-1, H-2 and H-5 are treated as the completion of the approved R8, R9 and F-3, and H-3, H-4 and H-6 as text corrections.
- **A deviation of the review:** before making its copies, the reviewer ran `git status`, `git log` and `git remote` once in the read-only input clone, against its instructions. The `git status` rewrote that clone's `.git/index` with identical content: the bytes equal the task manifest, the index entries are unchanged, and nothing was staged against `cbe707d`. Only the file's time and its read-only attribute changed, and the designer restored the attribute. The reviewer also compared two task files with `git diff --no-index`, which only reads. No other input changed: all 15095 files equal the manifest.
- **The commit now waits for:** the full test suite on the final text and code; the integrity check; the author's commit decision.

**The S6 harness: the designer's proposal and the author's review (2026-12-13).** The designer proposed a harness for S6: separate `launch` and `close` commands, a hash-chained event log, snapshots, process checks and a mechanical stop rule. It came with five decisions. The author recommended (a) for K1 to K4: the tools outside the repository, the hash-chained log with a derived record, `PYTHONUNBUFFERED=1` for the children, and outer limits. The author counted none of them as approved yet. K5, the coding, waits until six gaps are closed in the text:
- A, the identity of a process: PID and creation time, also on every edge of the tree, and an explicit means of reading command lines, where a failed observation counts as failed;
- B, a general statement of what two-second sampling can miss;
- C, the window between creating the child and recording it: creation in a suspended state, and an interrupted launcher;
- D, the snapshot: the content of every file outside `.git`, and the bytes of `.git/index`;
- E, the evidence area apart from the control area, and no appending to a broken log;
- F, the order of archiving after a failed process check, one termination rule, monotonic durations, and the exact meaning of the check with share mode 0.

The designer wrote the revised proposal into §9 ("The S6 harness").

**The S6 harness approved (author, 2026-12-13).**
- **Approved, at the level of content and on the designer's account, not as a line-by-line review of the text:** the architecture of §9, K1 to K4 (a), and the command lines through PowerShell 5.1 (`Get-CimInstance Win32_Process`).
- **K5 is approved within limits:** the tools and fixture tests in `E:\Claude Projects\Tesaron_s6_tools\`.
- **The author added binding rules,** now in §9:
  - the call to PowerShell: path, version, `-NoProfile -NonInteractive`, only the needed fields, structured output, and an empty command line made to fail only for recorded identities and recovery candidates;
  - A: `launch_intent` with a FILETIME, the raw command line, the application name, the working directory and the environment, and `ResumeThread` successful only at a previous suspend count of 1;
  - B: a unique `launch_id` in the observable command line, and recovery only of exactly one candidate that matches on the identifier, the raw command line and the FILETIME. Otherwise an unresolved deviation, with nothing ended on a guess. The designer chose the interpreter option `-X s6_launch_id=<id>`, tested on 3.14.2, so no wrapper is needed;
  - C: an exclusive lock at the operating-system level, held by `launch` while the child runs, and events made durable before `CreateProcessW` and before `ResumeThread`;
  - the termination rule: at most three rounds of at most 5 minutes each, so at most 15 minutes of waiting;
  - the table of required negative tests.
- **After the coding:** the designer's verification, and one targeted independent review of the Windows process interfaces, the recovery window, the event chain and the lock. It is not a real S6 run.
- **Still not approved:** the real S6 operations, the transfer of `DEV_COUNTS_F4.json`, a push, F3 and part 3c-2, the freeze, the salt and the certification run.

**The S6 harness coded, first round (2026-12-13).** The coder wrote the harness in `E:\Claude Projects\Tesaron_s6_tools\`: 32 Python files: 21 in the package `s6`, 6 in `fixtures` and 5 in `tests`, package markers included.
- **The designer's verification:**
  - the files' hashes equal the coder's report;
  - the designer's own run: 128 tests, all passed, none skipped, 350 s;
  - before and after the run, the repository and the truth-gate checkout were unchanged: the status, `git ls-files`, and the bytes of `.git/index`; in the checkout also HEAD and the time of `.git/index`;
  - no fixture process and no temporary folder was left behind;
  - a reading of the code against §9: the launch, `close`, rule B, the termination rule, the PowerShell call and the lock.
- **Not verified:** nothing ran against the real repositories. The reading of the real manifests (115/177/225), the identity of the tag, the tool's own validation of the development counts, and the parsing of the real dry-run and pre-freeze outputs were tried on fixtures only. The real durations (5 minutes, 7 hours) were tried shortened.
- The coder left six open questions.

**The S6 harness: the author's decisions on the six questions (2026-12-14).**
1. **A continuation:** (a). It is accepted only if the stopped operation has `archive_complete`. It never changes the verdict. A continuation past `S63_BLOCKING` is refused; lifting a normative block is a separate methodological decision (the author's addition).
2. **A recovered suspended child:** (a). It is ended at once, as an explicit exception to the waiting of the termination rule, in the author's order: one verified candidate, a distinct event, only the verified identity ended, its end confirmed from the process table. The launch counts as "interrupted". With no candidate or several, nothing is ended and the archive is not completed.
3. **The environment:** (a), narrowed. All names are recorded; plain values only for the variables the harness sets and an allowlist of exact names. The author rejected the prefix `PYTHON*`, and asked that `PATH`, `TEMP`, `TMP` and `TRUTH_GATE_DIR` be hashed by default. The other values are recorded by SHA-256 over their unchanged UTF-8 bytes. The hash is defined as a fingerprint for equality and change, not as a protection of privacy, since a value with few possible forms can be guessed. The list of exact names was chosen by the designer within this rule (§9, "The environment").
4. **`verify`:** accepted. It stays read-only: stderr and exit code 2, nothing written into the archive. "Every command" was narrowed to "every command that changes the archive".
5. **The priority of the verdict:** accepted, with every cause recorded separately. A first process check that failed stays a deviation even if the repeated check passes.
6. **The strictness of the conditions:** approved in principle, a strict reading of the whole output. The dry-run rule and the manifests in the content snapshot are accepted.
   - The exact rule for the stdout of 03 waits for the author. The author understood that the evidence line goes to stderr. Under repairs R7 and G-2 (§9, "Keeping the evidence"), it goes to stderr only after an exception. After a success or a problem it goes to stdout. The 03 conditions stay as approved on 2026-12-13 until the author decides.
- **The interface `-X s6_launch_id`:** accepted. The author asked that its dependence on CPython be recorded (§9, rule B).
- **Recorded errors (the designer):** when proposing question 5, the designer said that the record already kept every cause. It did not fully: when a cause of priority 1 applied, "no `ended`", "the outer limit" and "the launch failed" appeared only indirectly, as the names of failed conditions. The second round of coding records them explicitly.
- **Next:** the coder's second round, then the designer's verification and the targeted independent review. Still not approved: a read-only trial against the real repositories in a separate scratch archive (to be decided separately), the real S6 operations, the transfer of `DEV_COUNTS_F4.json`, a push, F3 and part 3c-2, the freeze, the salt and the certification.

**The S6 harness: the second and third rounds of coding (2026-12-14).**
- **The second round** applied decisions 1 to 5 and the note on `-X`. Nine files changed. The 03 conditions were left as they were.
  - New events: `recovered_suspended_child`, `suspended_child_terminated` and `suspended_child_gone`. The event `recovered` was removed.
  - New parameter: `suspended_kill_wait_s`, 10 s.
  - The coder's four questions needed no decision of the author:
    - the same name in another case is the same variable on Windows, so its value is plain;
    - a `PYTHONPATH` that is both removed and set is fingerprinted in both fields;
    - the fields of the new event;
    - "the launch failed" is listed together with "no `ended`".
- **A gap found by the designer:** `S63_BLOCKING` was looked for only in the stopped attempt. A block could therefore be passed in four steps:
  1. `01` closes with `S63_BLOCKING`;
  2. a rerun `01_r2` is decided;
  3. `01_r2` deviates for another reason, with `archive_complete`;
  4. a continuation is accepted.

  The third round closed this gap: a continuation is refused if any attempt of the stopped operation carries the finding (§9, "A continuation"). Three files changed.
- **The designer's verification of the final code:**
  - the hashes of all 32 files equal the coder's report;
  - the code was read against the decisions;
  - the designer's own runs: 140 tests, all passed, in 389 s after the second round; 144 tests, all passed, none skipped, in 408 s after the third;
  - before and after each run, the repository (status, HEAD, `git ls-files -s`, the bytes of `.git/index`) and the truth-gate checkout (HEAD, `git ls-files -s`, the bytes and the time of `.git/index`) were unchanged;
  - no process, no temporary folder and no `.pyc` was left behind.
- **Not verified:** nothing ran against the real repositories; the same limits as in the first round.
- **Waiting:** the author's decision on the stdout of 03, then the targeted independent review on the final code.

**The S6 harness: the output contract of 03 (author, 2026-12-14, question 6 (a)).** The author approved option (a), with three reasons:
1. it matches the success contract of `prefreeze_check`, whose evidence line goes to stdout after a success;
2. the main process is not expected to write to stderr in a successful run, so looking only for a `Traceback` would be too loose;
3. an unexpected warning or extra output can show a difference in the environment, and is recorded as a deviation rather than accepted silently.

Four details of the application, now in §9:
- the evidence line names exactly the expected `keep\<file name>` folder;
- no extra blank line and no fourth line;
- logical lines are compared after the line ends of the operating system's text representation are normalised, while the raw bytes of stdout are kept unchanged for the hash;
- the child's kept stderr stays apart, with its `Traceback` check; it need not be empty.

The author asked that the contract be shown by positive and negative fixture tests. The author also confirmed that a continuation is refused when any attempt of the same operation carries `S63_BLOCKING`, so that a rerun cannot become a way to lift an earlier block. Next: the fourth round of coding, the designer's verification, then the targeted independent review on the final code. This decision grants no authority for a read-only trial against the real repositories or for a real S6 run.

**The fourth round of coding (2026-12-14).** Three files changed: `s6/conditions.py`, `fixtures/fxrepro.py` and `tests/test_flows.py`.
- **The conditions:** the three checks of presence were replaced by `stdout_exactly_the_three_lines` and `captured_stderr_empty`.
- **The fixture:** it can write each variant of the output.
- **The tests, through the fixture flow:**
  - positive: CRLF and LF line ends; text without a `Traceback` in the child's kept stderr;
  - negative: a fourth line, a blank line at the end and between lines, another order, another folder, a path that differs only in case, a missing final line end, a bare CR, invalid UTF-8, and a warning on the captured stderr.

  Each negative case fails through its own condition only, and the raw stdout file and its recorded hash stay unchanged. Cases that the fixture cannot produce, such as a byte-order mark, were tested on prepared bytes.
- **The designer's verification:**
  - the hashes of all 32 files equal the coder's report;
  - the code was read against the contract;
  - a run from a separate copy, with the temporary folder inside the copy, as an independent reviewer would run it: 148 tests, all passed, none skipped, in 492 s;
  - before and after the run, the repository and the truth-gate checkout were unchanged, and no process, temporary file or `.pyc` was left behind.
- **Corrected afterwards (2026-12-14, at the author's request):** the §9 text named only CRLF as a line end of the 03 output. The code also accepts LF, as the designer's instruction to the coder asked, and its positive tests cover both. §9 now names both valid line ends, and states that the normalisation is the one narrow replacement of CRLF by LF, not a general splitting. The code compares in exactly this way (`s6/conditions.py`, `stdout_three_lines`). The excerpt given to the independent reviewer was made before this correction.
- **Noted for the round of repairs after the review:** the stdout of 01 and 02 is still read with `splitlines()` after a decoding that replaces invalid bytes. A bare CR can therefore pass in some forms in the dry run, for example at the end of a step line. An invalid byte becomes a replacement character and is caught only indirectly, when the line no longer matches an expected form. The designer proposes to read them with the same narrow rule as 03, under the strict reading already approved for 02.

**The targeted independent review of the S6 harness (2026-12-14; task `tesaron_v06_s6harness_review1`).**
- **The task:** a new opus agent in the Independent session. It got a copy of the final code and two subsections of §9 ("The processes of a reproduction" and "The S6 harness"), but not the records of §10. It covered five areas: the Windows process interfaces, the windows of interruption, the event chain, the lock and the archive's state machine. The content of the success conditions was outside its scope.
- **The designer's checks of the task:**
  - the inputs: all 34 are unchanged and still read-only, as the manifest shows;
  - the transcript: 82 tool calls, and every Python call by the allowed full path, version 3.14.2. PowerShell was called by the full path of Windows PowerShell 5.1, and `git` only for `--version`;
  - no access to `E:\Claude Projects\`. The reviewer left out the six tests that use the production configuration or resolve paths there, and ran the other 142, all passed;
  - the agent stopped once at a usage limit and was resumed.
- **The judgment:** accept after repairs. The reviewer found that areas A to E hold otherwise: the Windows interfaces, rule B, durability, the handling of a damaged log, the read-only `verify`, the lock, the decisions and the record of the environment.
- **The findings,** each checked by the designer in the code. None is a false positive.

  | Id | Reviewer's severity | Designer's class | What |
  |---|---|---|---|
  | S-1 | blocking | real defect, and a gap in the tests | an interrupted `close` (after `close_started`, before `sequence_stopped`) leaves no command able to go on: `close` refuses, and `decide` needs a stopped sequence. The same dead end follows a `launch` that ends after the folder and `snapshot_before` and before `launch_intent`. The test hooks for an interrupted `close` exist but no test uses them |
  | S-2 | major | real defect, and an ambiguous rule | a descendant seen by one sample that ends before its command line is read becomes a permanent problem: every later process check fails, the repeated one included, so the archive can never be completed. The dry run's version lock runs about six short `git` processes, so 02 is exposed by timing alone |
  | S-3 | major | real defect (code against text) | the archive root is not resolved: the child gets the typed path, while the check looks for the resolved one |
  | S-4 | minor | ambiguous rule (the order of `close` against the priority of the verdict) | the verdict is written before the read-only step, so an error there leaves "success" recorded, though without `archive_complete` |
  | S-5 | minor | real defect, rare | an edge joins a PID from the snapshot with the creation time read later; a PID reused in between can be recorded as a descendant |
  | S-6 | minor | real defect (code against text) | some failures to write the log end a command with a traceback, with no report in `control\errors\` |
  | S-7 | minor | real defect (code against text) | the CIM query does not limit itself to the four fields (`-Property` missing) |
  | S-8 | minor | real defect (code against text) | in rule B, a matching row that cannot be opened, or a candidate with an empty command line, is silently not a candidate |
  | S-9 | minor | real defect (code against text, K1) | `verify` does not check the tools against the copy of the baseline |
  | S-10 | minor | missing guard | `launch` does not check that the interpreter is the pinned CPython 3.14.2 recorded at the baseline, and not a virtual-environment redirector |
  | S-11 | minor | documentation | a docstring names a test file that does not exist |

- **Open points of the reviewer:**
  - U-1: time zones with daylight saving; the join then fails safe;
  - U-2: the rule behind S-2, for the author;
  - U-3: how often S-2 hits the real dry run. The designer checked: about six `git` calls;
  - U-4: a launcher without a console;
  - U-5: Ctrl+C reaches the child too;
  - U-6, outside the scope: the independent checks run with the evidence folder as their working directory, so that folder is on `sys.path`.
- **Next:** the author's decisions on S-1, S-2 (U-2) and S-4, then one round of repairs with targeted tests, the designer's verification, and the author's decision on a narrow second review.

**The author's decisions on the review (2026-12-14).**
- **S-1: (a).** The two interruptions are handled apart:
  - an end before `launch_intent` is durable: no child can exist, so `close` completes the operation as "interrupted";
  - an end after `close` started: the completion of that close cannot be assumed. The new `close` records the interruption, re-establishes the safety of the processes, records a deviation and never writes `archive_complete`.

  The author added two limits:
  - a decided rerun does not start a new operation while the last process check of the old one has not passed;
  - automatic recovery needs a valid event chain. A partial line, written while `launch_intent` or `close_interrupted` was being appended, is a damaged log: nothing is repaired and nothing is resumed.

  Tests that really use the hooks of interruption are required.
- **S-2: (a), with conditions.**
  - The states of a missing row are fixed in a table (§9, "Command lines").
  - A handle is opened at discovery, checked with `GetProcessTimes`, and held.
  - A past observation failure stays a cause of a deviation. The archive can be completed only after a later, complete and successful process check, with a new full CIM query, shows that no process can still write. A failed CIM query never stands in for a successful check.
- **S-4: (a), with the order of events made explicit.** The read-only step and its event `readonly` come before `verdict`; the verdict is computed in memory before that, but not recorded. A failure of the read-only step is recorded, gives "deviation", and stops `archive_complete`. The step is idempotent, and its partial completion is tested.
- **A narrow second independent review: (a).**
  - Its scope: S-1, S-2, S-4 and how they interact.
  - The author named nine scenarios for it.
  - Areas found sound in the first review are not reviewed again.
  - The author's reason was not the number of findings. It was that one blocking and two major findings change the state machine: when an archive counts as complete.
- **The other repairs:** S-3, S-5, S-7 to S-11 and U-6 are approved as the designer described them. The wording of S-6 keeps the author's earlier decision: the report in `control\errors\` is for commands that change the archive, and `verify` stays read-only. The narrow reading of the output of 01 and 02 is in the same round.
- **Recorded errors (the designer):** when proposing S-4 (a), the designer wrote "the order of events does not change". That was wrong: setting the read-only attribute before recording the verdict moves the event `readonly` before `verdict`. The author pointed this out; §9 now gives the new order of events. The author's proposed order also listed the conditions before the snapshot difference. The snapshot stays first, because the condition "the content snapshot unchanged" uses that difference; the order that the author asked for, `readonly`, then `verdict`, then `archive_complete`, is unaffected.
- **Six questions of the coder, answered by the designer within these decisions (2026-12-14).** The coder stopped before coding, because six points of the designer's specification were open or could be read two ways. The answers close gaps and add no new rule of method:
  1. the `close` of an operation that never had `launch_intent` records `close_started`, so a second `close` of it is not a dead end;
  2. for a verdict other than "success", `sequence_stopped` comes before `archive_complete`. An interruption between them then leads to a repeated close, never to an archive that is complete while the sequence is not stopped;
  3. the order of the refusals under a decision; the `close` of an operation whose launch ended before `launch_intent` is not subject to the limit on reruns, since it starts no process; an operation with no process check does not pass that limit;
  4. the repeated check no longer lists "a readable command line for every live identity", which could never apply there;
  5. `verify` reports a different archive root but does not refuse;
  6. a failed query together with a handle that shows the end: both are recorded.
- **The fifth round of coding (2026-12-14):** the repairs R1 to R13, in two parts (R1 to R3 first, then R4 to R13), and a small extension of S-6 asked by the designer.
  - **The extension:** when the log can no longer be written during supervision, the launcher ends the child and also every recorded descendant still alive, parents first, by identity checked again. Before, it ended only the child, and the orphans could still have written into the evidence.
  - **Files:** 34 Python files. Two test modules are new: `tests/test_recovery.py` for the scenarios of S-1, S-2 and S-4, and `tests/test_hardening.py` for the other repairs.
  - **New events:** `launch_interrupted`, `close_interrupted` and `close_repeated`. The event `readonly` now records `ok`, and `process_check` records `final`.
  - **The tests:** each of the author's nine scenarios is a test that uses the real hooks of interruption or the fixtures. So are a partial line written while `close_interrupted` is appended, and a junction made with `mklink /J` as the archive root.
  - **The designer's verification:**
    - the hashes of all 34 files equal the coder's report;
    - the code of R1 to R13 and of the extension was read against the decisions and the six answers;
    - a run from a separate copy, with the temporary folder inside the copy, as a reviewer would run it: 206 tests, all passed, none skipped, in 643 s;
    - before and after the run, the repository and the truth-gate checkout were unchanged, and no process, temporary file or `.pyc` was left behind.
  - **Not verified:** a real reuse of a PID (simulated with replaced values on real processes); a full disk (injected errors); the real repositories and the real durations.
- **What this does not grant:** when the second review ends, the harness will have been tested and its design verified. Its integration with the real repositories will not have been. A read-only trial against the real repositories, the real S6, a commit, a push, the transfer of `DEV_COUNTS_F4.json`, F3, the freeze, the salt and the certification each need a separate approval.

**The second, narrow independent review (2026-12-14; task `tesaron_v06_s6harness_review2`).**
- **The task.** A new opus agent of the Independent session reviewed S-1, S-2, S-4 and how they interact, with the author's nine scenarios. It had:
  - the repaired code and the code of the first review, with the diff between them;
  - the repaired excerpt of §9;
  - the first review's outputs.

  It did not have the records of §10.
- **The designer's checks of the task:**
  - all 71 inputs are unchanged and read-only;
  - the transcript has 74 tool calls. Every Python call used the allowed full path, directly or through a variable that held it, version 3.14.2. The reviewer's own two PowerShell calls were read-only `Get-CimInstance` queries;
  - there was no `git` call, no process was ended, and nothing under `E:\Claude Projects\` was read or run. Six production tests were left out, and 200 tests passed;
  - the agent stopped once at a usage limit, after REVIEW2.md and before REVIEW2.json, and was resumed. The two outputs name the same findings.
- **The judgment:** accept after repairs.
  - S-2, S-4 and the interaction hold.
  - S-1 partly holds.
  - All nine scenarios hold, except that scenario 1 under a continuation leads to T-1.
- **The findings,** each confirmed by the designer in the code. None is a false positive.

  | Id | Severity | Designer's class | What |
  |---|---|---|---|
  | T-1 | major | real defect | after a continuation, a launch that ends before `launch_intent` leaves the decision unconsumed. The next decision names the skipped operation again, whose folder exists: a dead end of the kind S-1 was to remove |
  | T-2 | minor | real defect (code against text) | the repeated check ignored a failed process snapshot of the termination rule in the same command |
  | T-3 | minor | real defect | a `snapshot_after.json` written just before an interruption is covered by no hash, and `verify` checked only complete archives |
  | T-4 | minor | real defect (the record only) | in three edge cases a cause was missing from `reasons`; the verdicts were right |
  | T-5 | minor | real defect (the record only) | the end of a close was read from `sequence_stopped`, which is not written twice. After a stop by the launcher, a later finished close was then recorded as interrupted |

- **Open points:**
  - U-1: case B gives `archive_complete`, so a continuation past an operation that never ran is accepted. The text allows it; the question goes to the author;
  - U-2: the wording of the case-B sentence did not give the order of the events. It was corrected in §9;
  - U-3: an interruption between the recovery of a suspended child and the confirmation of its end left that child to the waiting of the termination rule, not the immediate end that the author decided. This is a path that the implementation missed, and it is in the repairs;
  - U-4: the real durations and the real `git` processes of the dry run were not run;
  - U-5: what "the process table cannot be read reliably" covers. It is settled by the repair of T-2.
- **The repairs (the sixth round, now coded):** T-1 to T-5 and U-3, within the decisions already taken. §9 now has:
  - `close_ended`;
  - `hashed_extra`;
  - the scope of `verify`;
  - the process snapshot of the repeated check;
  - the consumption of a decision by `launch_interrupted`;
  - the immediate end of a recovered child in a second close.
- **Corrected afterwards (2026-12-14):** answer 2 of the six answers to the coder says that an interruption between `sequence_stopped` and `archive_complete` "leads to a repeated close". Since T-5, a close is finished only when it records `close_ended`. Such an interruption therefore leaves an interrupted close, handled as one. Neither path can write `archive_complete`, and the verdict does not change. The test of that case was adjusted to the new definition.
- **The sixth round of coding (2026-12-14).** It repaired T-1 to T-5 and U-3.
  - **Files:** 35 Python files; the new test module is `tests/test_round6.py`.
  - **New events:** `close_ended` {mode, archive_complete} and `hashed_extra` {files, n_files}.
  - **Two choices of the coder,** within the rules:
    - `hashed_extra` is written only when some file is not covered;
    - `verify` reports a file missing from the log only for complete archives, and checks the recorded files of every operation that has hashes.
  - **The designer's verification:**
    - the hashes of all 35 files equal the coder's report;
    - the code of T-1, T-2 and T-5 was read against §9;
    - a run from a separate copy, with the temporary folder inside the copy, as a reviewer would run it: 223 tests, all passed, none skipped, in 730 s;
    - before and after the run, the repository and the truth-gate checkout were unchanged, apart from the designer's own edit of this file during the run; no process, temporary file or `.pyc` was left behind.
  - **Not verified:** U-3 in a repeated close has no test of its own; it shares the code path with the interrupted close. The real repositories and the real durations remain untested.
- **Waiting for the author:** U-1 (a continuation past an operation that never ran) and whether a third independent review is needed.

**The author's decisions (2026-12-14).**
- **U-1: (b).** A continuation is refused after an operation that never ran; only a rerun or a stop is accepted.
  - The author's reason: a complete archive shows that no process can still write. The verdict "interrupted" shows that the operation could not be executed. Together they give no authority to continue.
  - If `01_devcounts` never ran, the absence of `S63_BLOCKING` does not show that the block is absent: the condition was never evaluated.
  - The existing continuation after an operation that ran and deviated stays.
  - **The designer's application:** "never ran" means that the child was never resumed (no `resumed`). This covers the author's case, a launch that ended before `launch_intent`, and also a failed launch and a recovered child ended while still suspended, for the same reason. If the author wants the first case only, the rule narrows.
- **A third independent review: (b),** limited to T-1 and T-5 and how they interact. The author's reason was not the number of reviews: T-1, found in the second review, was an error of the state of execution, and its repair touches the same state machine of the close as T-5. Four scenarios:
  1. a continuation is recorded, and the new operation ends before `launch_intent`; the next command must not offer the same decision again;
  2. an interruption while `launch_interrupted` is written. With a valid log, recovery must be possible; with a damaged log, nothing is repaired automatically;
  3. an interruption before `close_ended`. The next `close` must see the earlier close as interrupted;
  4. an interruption after `close_ended`. The next command must not count the finished close as interrupted.

  The other repairs of rounds five and six are not reopened.
- **The author's classification of round six:** verified by the designer; the targeted independent review is pending. The tests passing do not stand in for an independent check, because T-1 was a real major finding.
- **A gap found by the designer while preparing the third review (round seven):** a case-B close interrupted cleanly between `close_started` and `launch_interrupted` would have left the decision unconsumed, the same kind of dead end as T-1. The start of such a close now consumes the decision too (§9). This is the situation of the author's scenario 2.
- **Not granted by these decisions:** a commit of this file, a read-only trial against the real repositories, the real S6. Each needs its own approval.
- **The seventh round of coding (2026-12-14):** V-1, the refusal of a continuation after an operation that never ran (reason `operation_never_ran`), and V-2, the consumption of the decision at the start of a case-B close.
  - **Files and tests:** 36 Python files; the new test module is `tests/test_round7.py`. Two earlier tests now expect the new refusal: the continuation after a case-B close, and after a launch whose child was never resumed. The partial-line test covers `launch`, `close`, `decide` and `verify`; `verify` writes no report.
  - **A slip of the coder:** during an intermediate run, one of its own new tests left two fixture processes and two temporary folders behind. The coder removed them and corrected the test; the final run left nothing.
  - **The designer's verification:**
    - the hashes of all 36 files equal the coder's report;
    - the code of V-1 and V-2 was read against §9;
    - a run from a separate copy, as a reviewer would run it: 235 tests, all passed, none skipped, in 787 s;
    - before and after the run, the repository and the truth-gate checkout were unchanged, and nothing was left behind. No leftover process or temporary folder of the coder's slip remained on the system either.
- **Next:** the third, narrow independent review (T-1 with V-1 and V-2, and T-5).

**The third, narrow independent review (2026-12-14; task `tesaron_v06_s6harness_review3`).**
- **The task.** A new opus agent of the Independent session reviewed T-1 (with the two changes of round seven), T-5 and how they interact, with the author's four scenarios. It had:
  - the code;
  - the code of the second review, with the diff;
  - the excerpt of §9;
  - the second review's outputs.
- **The designer's checks of the task:**
  - the inputs: all 75 are unchanged and read-only;
  - Python: 65 tool calls in the transcript, and every Python call used the allowed full path, version 3.14.2;
  - PowerShell, a deviation: the reviewer called `powershell.exe` three times by its bare name, through PATH. All three calls were read-only: two `Get-CimInstance` queries, and one `Get-Item` on a file of the task folder. On this machine PATH holds a single `powershell.exe`, Windows PowerShell 5.1.26100 in `System32\WindowsPowerShell\v1.0`, as `which -a` and `where.exe` show. The reviewer's own PATH was not observed directly;
  - `git` was called only for `--version`. No process was ended, and nothing under `E:\Claude Projects\` was touched;
  - six production tests were left out; the rest passed. The agent did not stop.
- **The judgment:** accept after repairs.
  - T-5 and the interaction hold;
  - T-1 partly holds;
  - all four scenarios hold;
  - no dead end was found.
- **The findings,** each confirmed by the designer in the code. None is a false positive.

  | Id | Severity | Designer's class | What |
  |---|---|---|---|
  | V-1 | major | real defect against the author's reason | the code reads "the operation is complete" as "the child was resumed". That its result was recorded is checked nowhere. A `01_devcounts` that runs but writes no `DEV_COUNTS_F4.json` (an error, the outer limit, a lost launcher) gives no item `all_at_least_two`. Its archive can be completed, and a continuation is then accepted: `S63_BLOCKING` was never evaluated, and its absence passes as no block. The designer applied U-1 (b) as "no `resumed`" and missed the second half of the author's reason |
  | V-2 | minor | the record only | an interrupted repeated close is not marked: the next close is again a repeated close, and nothing records that the earlier one did not finish. No action is lost |
  | V-3 | minor | the text only | a close ended between `archive_complete` and `close_ended` counts as interrupted by the wording of §9, but the code refuses any close after `archive_complete`, which is the safe choice. The text needs an exception |

- **Open points:**
  - whether "its result was recorded" is a condition of its own: this is V-1, for the author;
  - how `S6_RECORD.json` shows an interrupted close;
  - not tried: a kill at an arbitrary instant inside a write, the real durations, the real operations.

**The author's decisions on the third review (2026-12-14).**
- **V-1: (a), in the code.** A continuation needs a complete result.
  - `resumed` proves only that the child began; it does not prove that the result can be judged and was recorded.
  - The conditions, together: `archive_complete`; `resumed`; an `ended` not caused by the outer limit; a complete `conditions`; and no `S63_BLOCKING` in any attempt.
  - For 01, `all_at_least_two` must have been evaluated, as the JSON integer 0 or 1 exactly; booleans are not accepted. A 0 is `S63_BLOCKING`, which no later attempt can pass with a continuation.
  - The author's distinction: a condition that failed is not a condition that was never evaluated. A dry run that ran, ended and failed a condition, with its result recorded in full, can be continued past by an explicit decision. A 01 that gave no evaluable `all_at_least_two` cannot be skipped.
  - This completes the earlier principle that the safety of the archive and the completion of the operation are separate.
- **A fourth independent review: (b),** limited to V-1.
  - The author's reason: the refusal now decides whether an experimental block can be skipped.
  - Its scope is the author's table of nine cases. The last case, an operation that ran and has its result recorded in full but deviated on another condition, must still allow a continuation. The review must show that the valid path was not closed by mistake, not only the refusals.
  - Earlier findings are not reopened.
- **The deviation of the third reviewer** (`powershell.exe` called by its bare name) stays recorded as a deviation of the audit with known bounds, not as one that is closed. Its use was read-only, and the machine has a single PowerShell 5.1. But the reviewer's own PATH was not seen, so the identity of the executable it ran is not proven independently. It does not invalidate the technical findings.
- **The author's classification:** round seven passed the designer's verification; the repair of V-1 and the fourth, narrow review are pending. If that review also accepts, the harness reaches a strong close for its design and its fixture tests. That is not a validation against the real repositories, nor of the real S6 operations.
- **Two further gaps found by the designer while preparing the repair (round eight):**
  - a boolean `false` for `all_at_least_two` produced `S63_BLOCKING`, because `False != 0` is false in Python. The finding now requires the integer 0, and a boolean counts as not evaluated;
  - the verdict of an interrupted close wrote no finding. An S63 recorded only in the `conditions` of the first close could therefore have been missed by the check across attempts. Such verdicts now carry the recorded finding, and the check also reads the `conditions` and the observed value.
- **Not granted:** a commit of this file, a read-only trial against the real repositories, the real S6, a push, the transfer of `DEV_COUNTS_F4.json`, F3, the freeze, the salt and the certification.
- **The eighth round of coding (2026-12-14):** W-1, the complete result for a continuation (V-1); W-2, the block only for the integer 0 and never lost; W-3 and W-4, the two notes in the record (V-2, V-3).
  - **Files:** 37 Python files; the new test module is `tests/test_round8.py`.
  - **New fixture switches:** `fxdevcounts` can write `all_at_least_two` as a boolean, a float, text, null or not at all, or write no output; `fxdryrun` can print an extra line.
  - **The tests:** each row of the author's table runs twice, once for a rerun and once for a stop, and both are accepted in every refused case. The last row, a dry run that deviated on an unexpected line, accepts a continuation.
  - **Four earlier tests** now expect `conditions_incomplete` instead of `continue_needs_archive_complete`, because that refusal comes first.
  - **Two choices of the coder,** within the rules:
    - a float is recorded as text in a condition;
    - a missing `all_at_least_two` is refused as `conditions_incomplete`, since that check comes before `block_not_evaluated`.
  - **The designer's verification:**
    - the hashes of all 37 files equal the coder's report;
    - the code of `continue_problem` and of the check for the block was read against §9;
    - a run from a separate copy, as a reviewer would run it: 262 tests, all passed, none skipped, in 1091 s;
    - before and after the run, the repository and the truth-gate checkout were unchanged, apart from the designer's own edit of this file during the run; nothing was left behind.
- **Next:** the fourth, narrow independent review (V-1).

**The fourth, narrow independent review (2026-12-14; task `tesaron_v06_s6harness_review4`).**
- **The designer's checks of the task:**
  - all 78 inputs are unchanged and read-only;
  - the transcript has 104 tool calls. Every executable was called by its full path, as the instructions now required: Python 12 times (3.14.2), and Windows PowerShell 5.1 twice. No executable was called by a bare name, there was no `git` call, and no process was ended;
  - outside the folder, only the agent's own background-output file appears;
  - six production tests were left out, and the other 256 passed;
  - the agent stopped once at a usage limit before writing anything, and was resumed; it ran the review from the start.
  - The deviation of the third review did not recur.
- **The judgment:** accept after repairs.
  - The repair of V-1 holds: a continuation needs a complete result, only the integer 0 is the block, the finding survives an interrupted close, the refusals come in the text's order, a rerun and a stop stay open, and the valid path of a continuation is open (eight probes, for 01, the dry run and the reproductions).
  - The two repairs of the record do not affect V-1.
- **The findings,** each confirmed by the designer in the code. None is a false positive.

  | Id | Severity | Designer's class | What |
  |---|---|---|---|
  | W-1 | major (as the reviewer reads the rule) | a route past the block that the rule does not name | the block is consulted only for a continuation. After `S63_BLOCKING`, a rerun with 1 that closes with success makes the operation accepted, and the next operation is launched on the ordinary path, with no decision about the block. Whether a clean rerun may lift the block is for the author (U-1) |
  | W-2 | minor | the absence of evidence, in an earlier attempt | an earlier attempt of 01 that ran but whose close stopped before the conditions (two failed process checks, an error while archiving) has no recorded evaluation. Its archived output might hold 0, but no check reads it, so it does not count as blocked |
  | W-3 | minor | real defect, fails safe | a stream value of the dry run that the log cannot hold (a non-text key, a set, bytes) leaves no `conditions` event, so such a dry run could never be continued past |

- **Open points:**
  - U-1: does a successful rerun lift `S63_BLOCKING`? (W-1);
  - U-2: does an earlier attempt without an evaluation count as possibly blocked? (W-2);
  - U-3: for 01, does an `all_at_least_two` of 1 count as evaluated when it comes from a document that fails the tool's own validation, or whose printed SHA-256 differs? The code allows a continuation there, as the table's wording permits;
  - U-4: the real operations and durations were not run; interruptions were made at the fixed hooks only.

**The author's decisions on the fourth review (2026-12-14), all (a).**
- **U-1: a successful rerun does not remove `S63_BLOCKING`.** Once recorded, the block is permanent within the same S6 sequence, a monotonic blocking condition (§9, "The 01 gate").
  - The author's reason has three parts. A first result of 0 has established the normative block. Since 01 is deterministic, a later 1 does not invalidate it but is an inconsistency to be explained. A rerun cannot be used to erase or overrule an earlier finding.
  - The block is checked on every route of progress past 01, not only at a continuation: a continuation, the close of a successful rerun, the launch of the next operation, and any other decision or recovery.
  - A rerun may still be run, to diagnose or to confirm, and a stop is always possible. Only a separate, explicit methodological decision may authorise a new protocol; the harness offers no way to lift the block.
- **U-2: an earlier attempt of 01 that ran but was not evaluated is unknown,** and the sequence does not go past 01 until that is resolved. A `close` can recover the evaluation from the archived document, in the author's six steps (§9). A missing or corrupt document, a hash that does not match, or a failed validation leaves it unknown.
- **U-3: the block is evaluated only from a document validated in full.** Its four requirements are in §9:
  - the hash;
  - the canonical form and the schema;
  - the tool's own validator;
  - a JSON integer, and consistency with the document's own counts.

  The author's table: a validated integer 0 gives `S63_BLOCKING`; a validated integer 1 is evaluated with no block; a boolean, a float or text, and any failure of the hash or of the document's validation, give `block_not_evaluated`.
- **A fifth independent review: (a),** on the whole 01 gate. Its scope is the author's table of six areas:
  - earlier attempts;
  - a continuation;
  - a successful rerun;
  - an unevaluated earlier attempt;
  - the reliability of the document;
  - the next launch.

  It has eight required scenarios. The reviewer must also show that no other code path lets a successful rerun lift the block, by reading how the block is derived from the event chain and from every attempt, not only `decide` or `launch`. Earlier reviews are not repeated. If no new blocking or major finding arises within this scope, the author does not propose a sixth round.
- **The author's assessment:** these decisions turn `S63_BLOCKING` from the result of one attempt into a permanent methodological gate of the S6 sequence. They keep apart an operation never evaluated and a block that was established. Approved for the text and the tests; not approved: a commit of this file, a read-only trial against the real repositories, the real S6, a push, the transfer of `DEV_COUNTS_F4.json`, F3, the freeze, the salt and the certification.
- **The designer's application (round nine):**
  - "consistency with the document's own counts" is checked by recomputing the gate with the tool's own function from the document's raw counts, in a fresh process. The tool's validator checks only the keys and the types;
  - W-3, the values the log cannot hold, is repaired at the designer's level.

**The ninth round of coding (2026-12-14), and its follow-up 9b.**
- **Round nine** applied X-1 to X-4:
  - X-1, the validated evaluation of the gate (`conditions.evaluate_gate`);
  - X-2, its recovery by a later `close`, recorded as `block_evaluation`;
  - X-3, the state of the gate on every route (`state.gate_state`);
  - X-4, W-3.
  - **Files:** 39 Python files. The new test module is `tests/test_round9.py`. The new fixture `fixtures/fxstandin.py` is a stand-in, in the fixture repository, for the tool's own canonical form, validation and gate computation. The validations in a fresh process now always run in a real fresh interpreter.
  - **The coder's choices,** within the rules:
    - `s63_gate_blocked` comes before the refusal for a pending decision and before `blocking_finding` under a continuation. `decide` still refuses with `blocking_finding`;
    - an integer 0 in a document that was not validated is no longer a block but "not evaluated", as U-3 requires. A test of round eight that counted three sources of the block was changed to match;
    - the fixture's `--all-two 0` now writes a consistent document.
  - **Seven earlier tests** were changed to expect the new refusals and items.
  - **The designer's verification:**
    - the hashes of all 39 files equal the coder's report;
    - the code was read against §9, "The 01 gate";
    - a run from a separate copy gave 284 tests, all passed, none skipped, in 1368 s.
- **A defect found by the designer in round nine (Z-1).** `evaluate_gate` was not total. A document nested very deeply (a depth of 100000 was tried) makes the JSON parser raise `RecursionError`, which the evaluation did not catch.
  - The close recorded an `archive_error` and stopped. Its stop then evaluated the gate again and raised the same error, so the close ended with a traceback and without `close_ended`.
  - Every later close, (D) or (E), failed at the same point, before the read-only step. The evidence could never be protected.
  - The gate itself stayed unknown, so nothing could pass 01. The defect concerned robustness, not the integrity of the gate.
- **Round 9b:**
  - Z-1: any failure of the evaluation is recorded as "not evaluated", with its error; an interrupt is not caught;
  - Z-2 and Z-3, two choices of the designer (§9, "Two details set by the designer"):
    - Z-2: a successful attempt of 01 whose gate is not clear exits with code 1;
    - Z-3: the recomputation of the gate no longer assumes four folds when the tool does not name them.
  - **Files:** 40 Python files. The new test module is `tests/test_round9b.py`. The fixture switch `--deep-document` writes such a document and prints its true digest.
  - **The designer's verification:**
    - the hashes of all 40 files equal the coder's report;
    - the diff was read;
    - a run from a separate copy gave 291 tests, all passed, none skipped, in 1299 s;
    - before and after both runs, the repository and the truth-gate checkout were unchanged, apart from the designer's own edits of this file;
    - nothing was left behind.
- **Corrected afterwards (2026-12-14):** the sentence that ends the author's decision on the output contract of 03 ("The author also confirmed that a continuation is refused …") had been carried, through several later edits, to the end of the last line of this section. It was found at the end of the open points of the fourth review and has been moved back to its place. Its wording is unchanged.
- **A consequence put to the author, not yet answered:** under U-2 as written, an attempt of 01 that ran but left no `DEV_COUNTS_F4.json` (a power cut, a memory error, the outer limit) stays unknown for good. The sequence can then never go past 01, and only a methodological decision can begin a new one. The designer's recommendation is to keep this.
- **Next:** the fifth, narrow independent review, on the code of round 9b.

**The fifth, narrow independent review (2026-12-14 and 2026-12-15; task `tesaron_v06_s6harness_review5`).**
- **The designer's checks of the task:**
  - all 82 inputs are unchanged and read-only, with no `__pycache__` outside `out`;
  - the transcript has 72 tool calls, all inside the task folder:
    - every executable was called by its full path: Python 3.14.2 in every run, and Windows PowerShell 5.1 once, for a read-only process query;
    - no executable was called by a bare name, there was no `git` call, and no process was ended;
    - "Claude Projects" appears only as text, in a docstring and in the report;
  - six production tests were left out, and the other 285 passed, in 1357 s. The reviewer added 16 probes of its own, which all passed;
  - the agent stopped once at a usage limit and was resumed.
    - The coordinator reported that it stopped while starting its probes. In fact the probes had run and `REVIEW5.md` had been written (21:21 UTC on 2026-12-14); only `REVIEW5.json` was written after the resumption (15:46 UTC on 2026-12-15).
    - The two files agree.
- **The judgment:** accept after the listed repairs.
  - Five of the six areas hold, and the unevaluated earlier attempt holds in part.
  - A recorded block cannot be lifted. W-1 of the fourth review is closed, and W-2 is closed for the routes the text names. All eight scenarios behave as required, and the valid path stays open.
- **The findings,** each confirmed by the designer in the code. None is a false positive, and none is blocking or major.

  | Id | Severity | Designer's class | What |
  |---|---|---|---|
  | X-1 | minor | real defect: the designer's definition of "ran" was too narrow; it also raises a question for the author | `ResumeThread` returns (`launcher.py:265`) before `resumed` is durable (`:272`). If the launcher dies in between, the child runs on, but the log has `launched` and no `resumed`. The gate and the recovery ignore such an attempt. If its close stops before the conditions, a validated 0 in its archive is never read, and a later rerun with 1 clears the gate. Shown by a probe |
  | X-2 | minor | real defect, a hardening | a recovery evaluates the files as they are now, and does not compare them with the hashes already in the log. The fresh process also reads the document a second time. Two files changed consistently between an interrupted close and its repetition would be evaluated; `verify` detects that, but `launch`, `close` and `decide` do not consult it. Shown by a probe |
  | X-3 | minor | a contract that is not settled: the designer's Z-1 against U-2's "need not become a permanent dead end" | when the check of the gate cannot run at all in a close that completes the archive (the fresh process does not start, or times out), the attempt stays unknown for good. No close is allowed after `archive_complete` (`closer.py:262-265`), so no recovery can reach it. Fails safe |
  | U-1 | unclear | not a defect; outside what the review could test | `FRESH_GATE` was run only with the designer's stand-in. The designer compared it with the real `audit/v06/devcounts.py` by reading only: `N_FOLDS`, the signature and shapes of `summarize`, `GROUPS` as text keys, plain integers, `canonical_bytes` and `validate` all match. A run against the real module belongs to the read-only trial, which is not approved |
  | U-2 | unclear | a real defect of the text | §9, "01, the development counts", still says that an attempt is blocked if its observed `all_at_least_two` is the integer 0. The gate section and the code count only a validated 0. Three docstrings say the same old thing |
  | U-3 | unclear | the text is imprecise | the launch after 01 is refused on every route, but with the gate unknown, an earlier refusal (`sequence_stopped`, `block_not_evaluated`) can give the reason before `s63_gate_unknown` |
  | U-4 | unclear | the same question as X-1 | what "ran" means |
  | U-5 | limits | recorded | the real operations and durations were not run; a kill at an arbitrary moment was not tried |

- **Recorded errors (the designer):**
  - X-1 comes from the designer's own wording of the gate's states: "an attempt that ran (it has `resumed`)". A child can run without a durable `resumed`.
  - When the designer put the consequence of U-2 to the author, the designer said that option (b), "no document means no result", would need rules on stdout as well, because the tool prints the value of the gate and a 0 might have appeared there before the file existed. That was wrong. The tool validates the document, writes it, and only then prints the gate line, and after that the `wrote` and `sha256` lines (`devcounts.py`, `run` and `main`). A gate value can therefore not have been shown without the document existing.
- **Open points for the author:**
  - what counts as an attempt of 01 for the gate (X-1, U-4, and the open question on U-2);
  - the way out of X-3;
  - whether the repairs at the designer's level (X-2; the text of U-2 and U-3; the docstrings) may be made in a tenth round with targeted tests and the designer's verification. The author's rule is no sixth review when no new blocking or major finding arises.

**The author's decisions on the fifth review (2026-12-15).** All three were taken as the designer offered them, with additions by the author. They are written into §9 ("The 01 gate", "A resumed evaluation", "Preconditions of `launch`" and the table of failures).
- **K1, an attempt of 01 with no result: (b).** The author narrowed the earlier strict rule in the light of the real order of the tool's output.
  - Every attempt with `launched` counts. Such an attempt is called `no_result_recorded`, not "no result": what can be shown is that no auditable result reached a durable record, not that nothing was computed in memory.
  - The three conditions: no `DEV_COUNTS_F4.json` after the last process check; no SHA-256 of it in the event log; neither the `sha256` line nor the gate line in the stdout, captured in full.
  - Further limits, each of which leaves the attempt unknown: a process check that is not complete; a stdout that is missing, cut off or not reliably captured; a partial document, a temporary file or any output that cannot be trusted. If one condition fails, the attempt is unknown.
  - **`no_result_recorded` does not open the gate.** It adds nothing to the state of the gate. A new attempt of 01 can be run, but 02 needs a validated 1, and a validated 0 in any attempt keeps `S63_BLOCKING`. The three states stay as they were: blocked, unknown, clear.
  - The deletion of the document by an outside actor stays in §9 as a residual risk. The classification shows that no evidence that could be checked was kept; it does not prove that the file never existed.
- **K2, a check that cannot run: (a).** When the fresh process cannot be started, gives no answer, times out, or an unexpected error of execution occurs:
  - the failure and the attempt are recorded, and `archive_complete` is not written;
  - the evidence is neither changed nor produced again;
  - the next `close` tries the evaluation stage of the same close again, and no other operation can be launched until it is done.

  This keeps the rule that a closed archive is never closed again: a close that has not been completed is tried again, and a completed archive is not reopened. The author keeps two failures apart:
  - the mechanism of the evaluation does not work: there is no result of the check, so the close cannot be completed, and it is tried again;
  - the document fails its checks: the check ran and found that the document gives no value of the gate that can be trusted. This can be recorded as unknown; if the evidence no longer changes, the archive may be completed, but the gate does not open.
- **K3, the tenth round and a sixth independent review: (b).** The tenth round may be coded, but a narrow sixth independent review must follow it. The author's reason: X-2 looks like a small hardening, but it keeps `launch`, `close` and `decide` from overlooking a file changed in an interrupted archive, and the integrity of the document on which the gate rests depends on it. The scope of the review:

  | Area | What the review is to examine |
  |---|---|
  | X-2, the integrity of the archive | the recorded hashes are checked before `launch`, `close` and `decide` |
  | the hash and the bytes read | the bytes whose hash the fresh process computes are the bytes it evaluates; no gap between the check and the use (TOCTOU) |
  | K1, an attempt with no recorded result | the three conditions are required together; `no_result_recorded` does not open the gate |
  | K2, a repeated close | when the check cannot run, no `archive_complete` arises, and the repetition is safe |
  | U-2 | the three docstrings and the PREREG count only a validated integer 0 as a block |
  | U-3 | `s63_gate_unknown` and the refusals with a higher priority are ordered correctly |

  The review does not reopen the areas accepted in the first five rounds. It examines only the changes of the tenth round and their direct interactions.
- **The tests the author requires for the tenth round:**
  1. all three conditions hold: `no_result_recorded`; a new attempt of 01 is possible, and 02 is refused;
  2. the stdout holds only the `sha256` line: the classification is refused;
  3. the stdout holds only the gate line: the classification is refused;
  4. the information on the stdout capture is missing: the attempt stays unknown;
  5. a partial or invalid document is present: no `no_result_recorded`;
  6. in an interrupted close an archived document was changed: `close` and `decide` do not accept it;
  7. a file changes after the hash check: the evaluation does not mix the checked old bytes with the changed new file;
  8. the subprocess of the evaluation cannot start: no `archive_complete`, and a second `close` can evaluate again;
  9. the check runs and finds the document invalid: the gate stays unknown, but the defined terminal behaviour of the close applies. This test must show that the two kinds of failure of K2 are not mixed.
- **The author's summary:** a result that was never recorded does not mean that the block was evaluated and passed. S6 may recognise an attempt with no result as a state that allows a rerun; it can never open the gate by itself.
- **No approval** is given by these decisions for the commit of the PREREG, the read-only trial against the real repositories, the real S6 run, a push, the transfer of DEV_COUNTS, F3, or the freeze, salt and certificate.
- **The designer's choices for the tenth round,** written into §9 and to be shown to the author:
  - condition 3 of K1 is applied in its strict form: the captured stdout must be empty. The real tool prints nothing to stdout before the document exists, so this form contains the author's rule and also catches a line cut in the middle;
  - "any other output" is any entry of the folder other than the harness's own five files, a subfolder included;
  - the repeated evaluation is a new kind of close, the resumed evaluation (G). It begins with `close_resumed`, uses the difference of the snapshots that the first close recorded, and is followed by an interrupted close if it is itself interrupted;
  - the fresh process of 01 receives the document on its standard input and opens no file of the evidence. The second fresh process of 01 (the separate validation) is removed, so that a failure of the mechanism is judged in one place;
  - the check of the evidence before `launch`, `close` and `decide` is the per-operation check of `verify` unchanged, read-only attributes and unlisted files of closed operations included; it refuses with `evidence_changed`;
  - `gate_evaluation_pending` refuses the launch of every operation, right after a decision to stop;
  - Z-1 of round nine is narrowed: an error of the mechanism is retried, while an error that comes from the document's own bytes stays "not evaluated".
- **Recorded error (the designer), found by the coder before any code was written:** the first wording of "any other output" listed only four files of the harness. The launcher also writes `process_samples.jsonl` into the folder of every operation whose child was resumed. With four files, `no_result_recorded` could almost never arise: a child that failed with a message on stderr, or one that was ended, would have stayed unknown. The list now has the five files; the author's rule ("a partial document, a temporary file or any output that cannot be trusted") is unchanged.
- **Next:** the tenth round of coding, the designer's verification with a full run of the tests from a separate copy, then the sixth, narrow independent review.

**The tenth round of coding (2026-12-15), and its follow-up 10b.**
- **Before any code was written, the coder stopped on two points:**
  - the list of the harness's own files (the designer's error recorded above);
  - a `stdout.txt` that the log recorded but that is missing on disk. The coder proposed to count it as "not captured" (unknown). The designer chose one rule for the document and the stdout alike: a file that the log recorded and that cannot be read with its recorded hash is a failure of the mechanism. The archive changed after it was hashed, and the next command refuses it. Only a stdout that is not in the recorded hashes at all leaves the attempt unknown.
- **What was coded,** following §9:
  - the classification of each evaluation of the gate: `evaluated`, `no_result_recorded`, `unevaluated` or `check_failed`;
  - the counting of attempts by `launched`;
  - the resumed evaluation (G), with `close_resumed` and `gate_check_failed`;
  - the refusal `gate_evaluation_pending`;
  - the check of the evidence before `launch`, `close` and `decide` (`evidence_changed`). It is the per-operation part of `verify`, moved unchanged into a module of its own; `verify` calls the same function;
  - the one fresh process of 01, which receives the document on its standard input;
  - the test hook `after_resume`;
  - the classification per attempt in the derived record;
  - the docstrings of U-2 and the order of U-3.
- **Three small deviations from the designer's specification,** accepted:
  - the list of pending attempts is kept in the `sequence` part of the record;
  - an extra function returns the verified bytes with the record;
  - the observed value of the condition "canonical and valid in a fresh process" lists whether the check ran, its result, the agreement of the hashes and the errors.
- **Earlier tests that were changed,** each because a decision changed:
  - attempts are now counted by `launched`;
  - the second fresh process of 01 is gone;
  - a failure of the mechanism is now `check_failed`.
- **The designer's review of the code: one finding, repaired in 10b.** The fresh process looked up the tool's names (`canonical_bytes`, `validate`, `N_FOLDS`, `summarize`) inside its `try` blocks. A missing name was therefore reported as a document that fails its checks: the attempt became unknown for good, while the check had in fact not run. In 10b the four names are resolved first, outside any `try`, so a missing name ends the process with an error and counts as `check_failed`. The test of Z-3 was changed accordingly, and a new test shows the retry and the completion of the archive.
- **Tests:** a new module, with the author's nine tests and the designer's tests:
  - X-1 through the hook `after_resume`;
  - the order of the refusals;
  - an interrupted (G), and two failed checks in a row;
  - the stdin of the fresh process;
  - a document nested too deeply, which is a failure of the document;
  - `DECISION: stop` with changed evidence;
  - a rerun after `no_result_recorded` with a validated 1 and with a validated 0.
- **The designer's verification:**
  - the hashes of all 42 files agree with the coder's lists, and 26 files are unchanged since 9b;
  - the code was read against §9;
  - the coder's full runs passed: 326 tests in round 10 and 327 in 10b;
  - the designer's own full run from a separate copy passed 327 tests, none skipped, in 1414 s;
  - Tesaron and kapi-oss were the same before and after, apart from the designer's edits of this file;
  - nothing was left behind: no temporary folder, no byte code, no process.
- **A property recorded for the review:** if the document changes during a normal close, after its hash was checked and before the archive is completed, the evaluation uses only the checked bytes, as the author required, and the archive is still completed. Every later command finds the change and refuses (`evidence_changed`).
- **Not verified:**
  - the real repositories and the real durations;
  - the branch of (G) with no recorded snapshot after, which no natural sequence produces;
  - a real timeout of the fresh process, which the tests replace by a process that cannot start.
- **Next:** the sixth, narrow independent review.

**The sixth, narrow independent review (2026-12-15; task `tesaron_v06_s6harness_review6`).**
- **The designer's checks of the task:**
  - all 87 inputs are unchanged and read-only; there is no extra file and no `__pycache__` outside `out`;
  - the transcript of agent `ac6387656a598009f` (a new opus agent) has 74 tool calls, all inside the task folder:
    - Python was always called by its full path with `-B` (3.14.2), and Windows PowerShell 5.1 once by its full path, for a read-only process query;
    - no process was ended;
    - one call ran `which git; git --version` by the bare name. It is a query of the version that touches no repository; it departs from the letter of the instructions (git only on the tests' temporary repositories) and has no effect on the result;
    - "Claude Projects" appears only as text: a search pattern and a sentence of the report;
  - the reviewer left out six production tests, as before. The suite and its own probes passed;
  - the agent stopped once at a usage limit, before it had written any output, and was resumed.
- **The judgment:** accept after the listed repairs.
  - Four of the six areas hold: the integrity of the archive, the hash and the bytes read, K1, and U-3. K2 and U-2 hold in part.
  - All nine scenarios behave as required; scenario 9 holds in part because of Y-3.
  - For the new close and the new refusal, the reviewer showed the routes to `archive_complete`, a clear gate and an accepted 01, with one exception (Y-1).
- **The findings,** each confirmed by the designer in the code. None is a false positive, and none is blocking or major.

  | Id | Severity | Designer's class | What |
  |---|---|---|---|
  | Y-1 | minor | real defect, of the designer's design of (G) | (G) uses the difference of the snapshots that the first close recorded and does not look at the repository again. A checker changed in the repository between the first close and (G) is used without any record: a document whose own counts give 0 was evaluated 1, and after a continuation 02 was launched. The same holds, the designer adds, for the recovering evaluations of (D), (E) and of a close that stops |
  | Y-2 | minor | a conflict between text and code; the author is asked | while an evaluation is pending, `decide` refuses even a stop (`no_decision_pending`), since the path of `gate_check_failed` creates no awaited decision. The text says "A stop is always possible". If the mechanism fails for good, the archive can then record nothing final |
  | Y-3 | minor | a contract that is not settled (the border of K2); the author is asked | 10b drew the border by place, not by cause: only a name that cannot be resolved counts as the mechanism. A function of the tool with another signature (TypeError), an internal error of the tool, or a passing MemoryError while the document is processed gives a final "not evaluated", and the attempt is unknown for good |
  | Y-4 | minor | real defect, of the designer's design | a close that stops after its process check but before the hashes (an error while hashing) evaluates the gate with no recorded hash. An attempt with no result then becomes a final "not evaluated", where it would have been `no_result_recorded` |
  | Y-5 | minor | real defect: an interaction of the new check of the archive with the order of hashes and read-only | a file covered by `hashed_extra` after the first close's read-only step stays writable if (G) stops, or if (D), (E) or (G) is interrupted, before its own read-only step. Every later command then refuses for good (`evidence_changed`, "not read-only"), although no recorded content changed |
  | Y-6 | minor | real defect, a hardening | a document present but not recorded is a failure of the mechanism, but its hash is not kept. If it is removed before (G), the attempt becomes `no_result_recorded`, although the log shows that a document was there. §9 also says wrongly that the next command finds it (an operation that is not closed is checked only for its recorded files) |
  | Y-7 | minor | real defect of the text (U-2) | three sentences of §9 still count a 0 by its type alone: "If it is 0, the blocking finding …", "1 holds, and 0 is the block" and the row of the continuation table |

  - **Unclear, recorded:**
    - U-1 of the fifth review still stands: `FRESH_GATE` has never run against the real `audit.v06.devcounts`, which belongs to the read-only trial (not approved). Since round ten, a difference of interface would make every attempt pending (with Y-2, a dead end), and another signature would leave it unknown for good (Y-3);
    - in (G), a failed first check adds the cause "the process check failed at the first attempt", while the condition of that name is taken from the first close. The two can disagree, on the side of caution;
    - the limits of the review: interruptions only through the harness's hooks and mocks; no kill at an arbitrary moment; the real timeout of 3600 s simulated.
- **Open points for the author:** Y-2 (a stop while an evaluation is pending), Y-3 (the border of the two failures of K2), and whether the repairs at the designer's level (Y-1, Y-4 to Y-7) may be made in an eleventh round. By the author's rule there is no seventh review, since no new blocking or major finding arose.

**The author's decisions on the sixth review (2026-12-16): S1 (a), S2 (a) with precisions, S3 (b).** They are written into §9 ("The border between the two failures", "No evaluation without hashes", "The repository before an evaluation that is repeated", "A stop while an evaluation is pending", "A resumed evaluation", "The integrity of the archive" and the table of failures).
- **S1 (a), a stop while an evaluation is pending.** `DECISION: stop` can be recorded; this keeps the principle of §9 that a stop is always possible. The rules:
  - `decide` first checks the integrity of the archive;
  - a stop is accepted even when no decision is awaited;
  - a rerun and a continuation are refused while an evaluation is pending (`gate_evaluation_pending`);
  - once the stop is recorded, the sequence is stopped and every later launch is refused;
  - the pending evaluation is neither run nor counted as a success;
  - this path writes no `archive_complete`, and an unknown gate stays unknown.

  The author's distinction: a sequence can be stopped without knowing the result of an experiment. A stop does not settle an unknown result; it only keeps anything more from being done in that sequence.
- **S2 (a), the border between a failure of the mechanism and a failure of the document,** with the author's precisions:
  - the check comes before the document is read, and all of its conditions must hold: the four names exist; `type(N_FOLDS) is int` and its value is the one fixed in the pre-registration (a boolean is a subclass of `int`, so `isinstance` alone is not enough); the three functions exist and can be called; their signatures accept the real calls, checked with `inspect.signature(...).bind(...)` rather than by counting parameters;
  - a failed check of the interface, a `MemoryError` at any stage, and a fresh process that cannot start, does not answer or exceeds its time are failures of the mechanism. An error while the document is parsed, or a check specific to the document, is a failure of the document, after which the attempt is unknown and the gate does not open;
  - on a failure of the mechanism no `archive_complete` is written and the next `close` can try again; a document that really fails its checks is not turned into an open gate by trying again;
  - the accepted residual risk remains: a real module that passes the check of its interface may still behave unexpectedly inside, and only the read-only trial (U-1) can rule that out. It is still a separate need.
- **S3 (b), a narrow seventh independent review after the eleventh round,** on Y-1 and Y-2 only. The author's reason is the weight of Y-1: the sixth review showed that, through an evaluation made inconsistent with the earlier records, a document whose counts give 0 could be read as 1 and 02 could be launched. That is a direct passage of the methodological gate, and the repair applies to several paths of closing and recovering, so local tests alone are not enough. The scope:

  | Area | The evidence expected |
  |---|---|
  | Y-1, the check of the repository before an evaluation that is repeated | the comparison with the last recorded snapshot on every path: (G), (D), (E), an interrupted close and a retry |
  | a failure of the snapshot | when the snapshot cannot be taken, or differs, no evaluation is made and the gate does not open |
  | Y-2, a stop while an evaluation is pending | the stop is recorded after the check of the evidence; nothing claims an evaluation or a completed archive |
  | the interaction | a stop and a `close` or `decide`, in either order, leave the gate and the state of the sequence consistent |

  The author binds Y-1 to this: when the comparison of the snapshot fails, a failure of the mechanism is recorded, and no new evaluation, no `block_evaluation` and no other event that could open the gate is written; once the repository is back in its recorded state, `close` can be tried again. The review does not reopen the areas accepted in the first six rounds.
- **The conditions of closing the eleventh round:** after the coding and the designer's verification, a full run of the tests. Targeted tests must show:
  - every path of evaluation with a difference of the snapshot is refused;
  - a document with no recorded hash is not evaluated;
  - when the subprocess of the evaluation cannot start, the close is not completed;
  - a stop can be recorded while an evaluation is pending;
  - after the stop, no route of launch stays open.
- **No approval** is given for the commit of the PREREG, the read-only trial against the real repositories, the real S6 run, a push, the transfer of DEV_COUNTS, F3, or the freeze, salt and certificate.
- **The designer's choices for the eleventh round,** written into §9:
  - after a stop, no `close` evaluates the gate again: the resumed evaluation is not chosen, and a later `close` acts as a repeated close (the author's "the pending evaluation is neither run nor counted as a success", read on the side of caution);
  - the harness writes `sequence_stopped` for the pending attempt before the decision. The sequence then ends in the same state as after any other stop, which is how the designer reads the author's "`sequence_stopped` is written";
  - the reference of the comparison is the attempt's last recorded snapshot (after, else before). It covers the repository and the truth-gate checkout, content only, as the condition "the content snapshot unchanged" does;
  - a failure found before any evaluation (missing hashes, a repository that differs, a snapshot that cannot be taken) is always `gate_check_failed`, in every path;
  - a `MemoryError` in the harness's own reading of the document is also a failure of the mechanism.
- **Next:** the eleventh round of coding, the designer's verification with a full run from a separate copy, then the narrow seventh independent review.

**The eleventh round of coding (2026-12-16).**
- **What was coded,** following §9, with no deviation from the designer's specification:
  - **S2:** the check of the tool's interface in the fresh process, before the document is read and outside any handling of errors, with the expected number of folds passed by the harness; a `MemoryError` re-raised in both checks of the fresh process and treated as a failure of the mechanism in the harness's own two parses;
  - **Y-1:** the comparison of the repository with the attempt's last recorded snapshot, in (G) before the conditions and in every evaluation of (D), (E) and a stopping close. It records `gate_check_failed` with the problem and makes no evaluation;
  - **Y-4:** no evaluation without hashes;
  - **Y-5:** the read-only rule, through the `seq` of every successful read-only step;
  - **Y-6:** the hash of a document present but not recorded is kept;
  - **S1:** a stop accepted while an evaluation is pending; rerun and continuation refused; (G) never chosen after a stop, and no evaluation by any close after it.
- **Earlier tests that were changed, and why:**
  - the test of 10b had broken the stand-in inside the repository, which Y-1 now rightly refuses in (G). The broken tool is now a copy outside the repository, given to the fresh process by the tests' hook;
  - two tests follow the new arguments and the first line of the fresh program;
  - the test of a close stopped by an error of the snapshot lets the snapshot fail only once, since Y-1 takes a second snapshot for its comparison;
  - the unit test of Z-1 gives its attempt a `hashed` event (Y-4);
  - one list of allowed imports was extended.
- **Tests:** a new module of 22 tests covers the author's five conditions of closing:
  - every path of evaluation with a difference of the snapshot is refused: (G), (D), (E), a close that stops after its process check, and the retry after the repository is restored;
  - a document with no recorded hash is not evaluated;
  - the case where the subprocess cannot start is test 8 of round ten, which stays;
  - a stop can be recorded while an evaluation is pending, with and without an awaited decision;
  - after the stop, every operation of the table is refused, also with decisions appended afterwards, and a `close` evaluates nothing.

  The module also covers the designer's tests:
  - the interface (seven cases), the two places of a `MemoryError`, and real failures of the document;
  - Y-5 and Y-6;
  - a `decide` interrupted between its two events;
  - a stop after a completed resumed evaluation.
- **The designer's verification:**
  - the hashes of all 43 files agree with the coder's list; 32 files are unchanged since 10b;
  - the changed code was read against §9;
  - the coder's full run passed 349 tests;
  - the designer's own run from a separate copy passed 349 tests, none skipped, in 1657 s;
  - Tesaron and kapi-oss were the same before and after, apart from the designer's edits of this file;
  - nothing was left behind.
- **Not verified:**
  - the real repositories, the real module and the real durations. How `inspect.signature` behaves on the real module belongs to the read-only trial (U-1);
  - the branch of (G) with no recorded snapshot after.
- **Next:** the narrow seventh independent review, on Y-1, Y-2 and their interaction.

**The seventh, narrow independent review (2026-12-16; task `tesaron_v06_s6harness_review7`).**
- **The designer's checks of the task:**
  - all 90 inputs are unchanged and read-only; there is no extra file and no `__pycache__` outside `out`;
  - the transcript of agent `a3238503c24fa2b2f` (a new opus agent) has 258 tool calls, and every path they touch is inside the task folder:
    - Python was always called by its full path with `-B`;
    - no Python, PowerShell or git was called by its bare name, and no process was ended;
    - the agent itself reported two departures, both read-only. Git Bash's `ls`, `find`, `wc`, `cat` and `head` were called by their bare names; these are not among the executables the rules name. One Python call tested only whether four possible paths of `git.exe` outside the task folder exist. The tests' own `support.py` finds git with `shutil.which`, as in every earlier review;
  - the reviewer left out the six production tests, as before; 343 tests passed in 1801 s, and its 28 probe runs passed.
- **The judgment:** accept after the listed repairs, R7-1 before the real runs.
  - The comparison of Y-1 is in place on every path the author named, and a snapshot that fails is handled as decided.
  - The stop of Y-2 works as decided, and no launch is possible after it.
  - The areas: Y-1 holds in part (R7-1); the failure of the snapshot holds; Y-2 holds; the interaction holds in part (R7-2, R7-3).
- **The findings,** each confirmed by the designer in the code:

  | Id | Severity | Designer's class | What |
  |---|---|---|---|
  | R7-1 | major | a real passage of the gate through the wording of the author's Y-1 condition and the designer's choice of its reference; the author is asked | the checker on which the run rests is the one of the snapshot before. The first close (C) evaluates the gate with the repository as it is when `close` runs, compares nothing, and its snapshot after becomes the reference of every later comparison. A checker changed between the launch and the first close is therefore used by (C), and accepted again by (G), (D) and (E). Its only trace is the condition "the content snapshot unchanged". That makes the verdict a deviation, but neither the gate nor a continuation looks at it: the gate read clear, a continuation was accepted, and 02 was launched. Shown by three probes |
  | R7-2 | minor | the designer's text said too much | a close interrupted before a stop and finished after it is an interrupted close (D), which records the verdict "deviation" ("the close was interrupted"). Nothing is evaluated, the gate does not change, and no launch opens. But §9 said that after a stop a later `close` acts as a repeated close, with no verdict |
  | R7-3 | minor | a gap between the designer's text and the code | an attempt of 01 launched before a stop and never closed (reachable when `ResumeThread` returned an unexpected count, so that the launcher wrote `launch_failed` and `sequence_stopped`) is closed after the stop by a first close (C). (C) evaluates the gate and can move the recorded gate from unknown to clear. No launch opens, but §9 says that after a stop no `close` evaluates the gate |

  - **Unclear, recorded:**
    - the fresh process runs with the inherited environment and without `-I`, `-s` or `-E`, so the site-packages, a `sitecustomize` or the user's site are run but not compared between closes. §9 limits Y-1 to the repository and the checkout; whether this belongs to Y-1 is the author's decision;
    - the seconds between the comparison and the fresh process (the designer accepted this for (C));
    - the bytes of `.git/index` count as content. A `git status` after a change of a file's time can rewrite them, and (G) then refuses until they are restored. On the real repository this may not always be possible; it fails safe, with a stop as the only way out;
    - the limits: interruptions only through the hooks and mocks; no kill at an arbitrary moment.
- **Open points for the author:** R7-1 (the reference of the comparison, and whether the first close may evaluate with a changed repository), the behaviour of a close after a stop (R7-2, R7-3), the environment outside the repository, and whether a further narrow review follows the repairs, since R7-1 is major.

**The author's decisions on the seventh review (2026-12-19): S1 (a), S2 (a), S3 (b) with a limit, S4 (a).** v0.6 goes on along its normal course. The decisions are written into §9 ("The repository before an evaluation of the gate", "A stop while an evaluation is pending", "A resumed evaluation", "How the output is read", the operating conditions and the table of failures).
- **S1 (a), R7-1: the snapshot before is the reference.** The snapshot before, taken at the launch, is the trusted reference of the checker. That the first close's own snapshot after becomes a new reference is not acceptable: a change made between the launch and the close would otherwise be passed on to the later checks as a lawful starting state. The rule:
  1. every comparison is made with the snapshot before;
  2. the first close takes its snapshot after;
  3. if the contents of the two differ, no evaluation is made;
  4. the paths that changed are added to the record `gate_check_failed`;
  5. once the repository is back in its starting state, the next `close` can try the evaluation again;
  6. the verdict of the first close keeps the deviation of the content; a later successful evaluation does not erase it in retrospect.

  The author keeps two facts apart: whether the evaluation can be trusted, and whether the attempt kept to the conditions of its run. Once the repository is restored the evaluation can be made, but the deviation of the first attempt does not go away.
- **S2 (a), R7-2 and R7-3: a close after a stop.** A stop must also stop the evaluation of the gate:
  - the first close (C) may record the hashes and the snapshot after;
  - it records `gate_check_failed` in place of the check of the gate;
  - it writes no `archive_complete` and no ordinary verdict;
  - a close interrupted before the stop (D) may write its verdict of an interrupted close. That reports that the close was interrupted, and is not a result about the gate;
  - after a stop, no kind of close can evaluate or change the gate.

  The verdict of R7-2 and the change of the gate of R7-3 are to be kept apart: recording that a close was interrupted does not mean evaluating the gate.
- **S3 (b), the environment of the fresh process: `-s`, with a limit.** A user's site folder entering the process without control weakens the repeatability of the environment of the evaluation; `-s` narrows that surface. But `-s` gives no full isolation, and the PREREG must say so:
  - `-s` turns off the user's site folder;
  - the effects of the system's site-packages and of a system `sitecustomize` are not counted as removed by this decision;
  - without a check of `PYTHONPATH` and the related Python variables, the environment of the fresh process is not counted as fixed as a whole;
  - the full verification of this environment belongs to the trial U-1.

  `-s` is a good hardening, but it is not to be documented as stronger than it is, as an isolated environment of execution. The author also approves the rule that no git command is run in the repository or the truth-gate checkout during S6; with the bytes of `.git/index` part of the content snapshot, it is operationally consistent.
- **S4 (a), the twelfth round and an eighth review.** S1 to S3 are applied in the twelfth round. Then: targeted tests; the designer verifies the code, and that the tests really exercise the stated scenarios; a full run of the tests from a separate copy; and the eighth independent review, on R7-1 and the behaviour of a close after a stop only. The author asks the review to verify independently two claims:
  - a checker that differs from the snapshot before, taken at the launch, cannot open the gate through any close or evaluation that is repeated;
  - after `sequence_stopped` (a decision to stop), no path of closing can change the gate or let the sequence go on again.

  The areas accepted in the first seven rounds are not reopened.
- **No approval** is given for the commit of the PREREG, the read-only trial against the real repositories, the real S6 run, a push, the transfer of DEV_COUNTS, F3, or the freeze, salt and certificate.
- **The designer's readings for the twelfth round:**
  - after a stop, a close that stops on a failure of its own (a process check that fails again, an error while archiving) still records its verdict of that failure, as the interrupted close does. It concerns the close or the launch, never the conditions or the gate;
  - `-s` applies to every fresh process of the harness, the comparison of 03 included (it needs no user's site);
  - with the snapshot before as the reference, a first close whose snapshot after differs ends as one whose check could not run, so the existing resumed evaluation (G) carries the retry.
- **Next:** the twelfth round of coding, the designer's verification with a full run from a separate copy, then the narrow eighth independent review.

**The twelfth round of coding (2026-12-19).**
- **What was coded,** following §9:
  - **S1:** the comparison of the repository always with the snapshot before. The first close of 01 records `gate_check_failed`, with the changed paths and before any evaluation, when its snapshot after differs in content from the snapshot before;
  - **S2:** after a decision to stop, the first close of 01 records its hashes and snapshot after, then `gate_check_failed` ("no evaluation after a decision to stop"). An interrupted close keeps its verdict and evaluates nothing;
  - **S3:** every fresh process runs with `-P -s -B`. The docstrings say that this is not isolation.
- **Two departures from the designer's specification,** both accepted:
  - the specification expected the attack document (it claims 1 while its own counts give 0), once the repository was restored, to block the gate. That was the designer's error: a document inconsistent with its own counts is not evaluated, and only a validated 0 is a block. The coder showed the attack document never opening the gate, and showed the block with a plain document whose value is 0;
  - after a stop, the first close makes its attempt pending through its own `gate_check_failed`, so the list of pending attempts changes there. The gate, the gate of the record and the acceptance do not change, and every launch stays refused.
- **Earlier tests that were changed:** the argv of the fresh process (`-s` moves the other arguments by one place), and one list of allowed imports.
- **Tests:** a new module of 18 tests:
  - claim 1: a change between the launch and the first close; (G) with the change still there; the repository restored, with a document whose value is 0 (blocked), a document whose value is 1 (clear, with the verdict keeping the deviation) and the attack document (never clear); the decisive case of R7-1, a repository equal to the first close's snapshot after but not to the snapshot before, at (G), (D), (E) and a close that stops; the seventh review's probe of (G);
  - claim 2: R7-3, an attempt whose launch failed before the stop and that is closed after it; R7-2, a resumed close interrupted before the stop and finished after it; every kind of close after a stop, with the gate, the record and the acceptance unchanged and every operation refused;
  - S3: the arguments, `sys.flags.no_user_site` in a real fresh process, and the documentation.
- **The designer's verification:**
  - the hashes of all 44 files agree with the coder's list; 37 files are unchanged since round eleven;
  - the changed code was read against §9, and the place of the two new checks of the first close is after the snapshot after and before any evaluation;
  - the tests exercise the scenarios they name;
  - the coder's full run passed 367 tests; the designer's own run from a separate copy passed 367, none skipped, in 1670 s;
  - Tesaron and kapi-oss were the same before and after, apart from the designer's edits of this file;
  - nothing was left behind.
- **Not verified:** the real repositories and the real module; the effects of the system's site-packages, which the decision leaves out; the branch of (G) with no recorded snapshot after.
- **Next:** the narrow eighth independent review, on the author's two claims.

**The eighth, narrow independent review (2026-12-20; task `tesaron_v06_s6harness_review8`).**
- **The task:** a new opus agent in the Independent session (agent `a06828cdbea4e5577`). It got 92 read-only inputs:
  - the round-twelve code;
  - the review-7 code, for comparison;
  - the seventh review;
  - an excerpt of §9 without §10;
  - the diff of the repairs.

  Its scope was the author's two claims, four areas and five scenarios. For the first time, the instructions forbade looking at anything outside the task folder, even to test whether a file exists.
- **The designer's checks of the procedure:**
  - the manifest: all 92 inputs unchanged and read-only, no extra file, no `__pycache__` outside `out\`;
  - the transcript has 96 tool calls:
    - Python was called 12 times by the allowed full path, always with `-B`, and Windows PowerShell 5.1 once by its full path, for a read-only process query. No executable was called by a bare name;
    - no Read, Write or Edit outside the task folder, apart from one Read of the output file of the agent's own background command (a file of the tool, not of the project);
    - no relative path leaves the folder, and no path under `E:\Claude Projects\` appears;
  - one edit of its own copy: in `out\scratch\tools\tests\support.py`, `GIT = shutil.which("git")` became the fixed full path `C:\Program Files\Git\cmd\git.exe`, taken from the seventh review's appendix. This removes the lookup through PATH that the seventh review had reported. The harness code was not edited, and git ran only on the tests' temporary repositories (and once for `--version`).
- **What the reviewer ran:**
  - the suite on a copy: 361 tests, no failure, no error, 1725 s. The six tests of the production configuration were left out, as by the earlier reviewers; 367 − 6 = 361;
  - 22 probes of its own, all passing on the round-twelve code;
  - to show that the probes discriminate, the probes and `test_round12` on a copy of the review-7 code: five probes fail exactly where R7-1 and R7-3 lay, and 13 of the 18 tests of `test_round12` fail.
- **The judgment:** accept. Both claims hold on every path named, the decisive case of R7-1 included; R8-1 is recommended but not required.

  | Area | Verdict |
  |---|---|
  | Claim 1, the reference of the checker | holds, apart from the window inside one close (below) |
  | The deviation of the first close | holds |
  | Claim 2, a close after a stop | holds (R8-1) |
  | The interaction | holds |

  All five scenarios hold.

  | Id | Severity | Designer's class | What |
  |---|---|---|---|
  | R8-1 | minor | a consequence of a departure the designer accepted in round twelve; the record and the message say something that is not so | after a stop, the first close (C) of an attempt of 01 records `gate_check_failed` with `after_stop`. That makes the attempt pending in the state and in `S6_RECORD.json` (`gate_evaluation_pending`, classification `pending`), and the message tells the operator to run `close` again. After a stop, no close can ever evaluate it. The gate does not move, `final_stop` is tested before the pending list in `check_launch` and `decide`, and nothing opens |

  The designer verified it in the code: `closer.py` (the check after a stop in (C), and `_gate_check_failed_exit`), `state.gate_pending` and `record.derive_record`.
- **Unclear, recorded:**
  - **The window inside one close.** Between the comparison and the fresh process, in (C) and in (G), (D), (E) and `stop()`, nothing compares again. A probe changed the checker inside this window, and (C) recorded the value 1 and a clear gate from a document whose own counts give 0. The seventh review had listed this window, and the designer accepted it for (C).
    - The designer confirmed in the code that no comparison follows the fresh process: `conclude` and `_evaluate_block`.
    - The designer's error: the round-twelve sentence in §9, "no evaluation of the gate ever uses a checker other than the one of the launch", said too much. It is corrected afterwards in §9 ("apart from one window").
    - The reviewer's cheap closure: take the snapshot again after the fresh process answers and before the record is written; on a difference, record `gate_check_failed` instead of the result.
  - **The boundary of "the checker".** The comparison covers the content of the repository and of the checkout. It does not cover:
    - the interpreter and the environment (S3);
    - the target of a link outside the repository;
    - a change between two attempts. Each attempt's reference is its own snapshot before; nothing compares a rerun's snapshot before with the first attempt's, and the baseline pins the tools and the interpreter, not the repository.

    Whether claim 1 is meant per attempt, as the code makes it, is for the author.
  - **The cost of a harmless change.** Since round twelve, any change of content between the launch and the first close of 01 (a stray file, `.git/index` rewritten) makes the attempt pending. While it is pending, a rerun is refused, so if the state of the launch cannot be restored, only a stop remains. This fails safe. Whether another way out is wanted (for example, a decision that abandons the attempt as unevaluated and allows a rerun without opening the gate) is for the author.
  - **The limits:** interruptions only through the hooks and mocks; no kill at an arbitrary moment.
- **Open points for the author:**
  - R8-1;
  - the window inside one close;
  - and, for later, the boundary between attempts and the way out after a harmless change.

  No further review is proposed: there is no blocking or major finding.

**The author's decisions on the eighth review (2026-12-20): S1 (a), S2 (a), S3.** They are written into §9 ("The repository before an evaluation of the gate", rule 7 and the paragraph after it; "A resumed evaluation", step 5; "After a stop"; the table of failures).
- **S1 (a), R8-1: a final class of its own.** The problem is not the behaviour of the gate; the record suggests an action that cannot happen. If an attempt still looks as if its evaluation were waiting after `sequence_stopped`, two wrong meanings follow:
  - the system is shown as able to evaluate;
  - the operator is told to close again, although the stop keeps that close from evaluating.

  The first close (C) after a stop therefore records a final class of its own, `not_evaluated_after_stop`, with these consequences:
  - the attempt is not listed among the pending evaluations;
  - no new close is suggested;
  - the record says plainly that the close made no evaluation because of the stop;
  - the gate does not change;
  - no `archive_complete` and no gate verdict;
  - the hash and snapshot records decided earlier are kept.

  This makes the event log represent the real state machine, not only the message.
- **S2 (a), the window inside one close: a second comparison.** The reviewer showed a real path through which the gate could open, not a theoretical race. The rule:
  1. the first snapshot before stays the reference;
  2. the fresh process of the evaluation runs and answers;
  3. before the result is recorded, the repository is compared again with the first snapshot before;
  4. if the content differs, the answer of the checker is not used as a result of the gate;
  5. `gate_check_failed` is recorded with the paths that changed;
  6. once the repository is back in the state of the launch, the evaluation can be tried again; the first deviation is not erased from the history.

  Two details stay explicit in the normative text:
  - the second comparison is always made with the first snapshot before. The first close's snapshot after, or any later snapshot, never becomes a new reference;
  - no claim of full atomicity is made. A file changed after the fresh process has read the checker and restored before the last comparison may not be found. This is the residual risk to keep.

  The claim of the PREREG stays within this bound: a lasting deviation of the repository is found by the second comparison before the result of the evaluation is recorded; content changed and restored within the window of the evaluation is outside this check.
- **S3, the next step: a thirteenth round, with a targeted verification; no ninth independent review.** The round is limited to these two repairs. The verification should show:

  | Scenario | Expected |
  |---|---|
  | the first close of 01 after a stop | `not_evaluated_after_stop`; nothing pending |
  | another kind of close after a stop | the gate does not change; the sequence does not go on |
  | a lasting change of the repository during the evaluation | `gate_check_failed`; the result of the gate is not accepted |
  | a close again after the repository is restored | a new evaluation can be made; the earlier deviation stays in the record |
  | the repository unchanged throughout the evaluation | the normal result is recorded |

  Then, in order:
  1. the hashes of the code and the changed files;
  2. targeted regression tests;
  3. the designer's review and verification of the code;
  4. a full run of the tests from a separate copy;
  5. checks that the repositories are unchanged, and that no process and no temporary file is left;
  6. the reviewer's own R7-1 and R7-3 probes, run again on the new code.

  The author does not propose a ninth full independent review at this point:
  - the two main claims of the eighth review were accepted;
  - R8-1 is minor and narrow;
  - the window is no longer presented as a hidden guarantee: it is narrowed by the second comparison, and the residual risk is recorded.

  The reviewer's own probes passing on the new code is a sufficient intermediate check for this narrow change. If they fail, this judgment is reopened.
- **A methodological point (author):** S1 improves the accuracy of the record; S2 improves the trust in the content of the checker under which the evaluation is made. They are not to be treated as the same class of failure, and the audit chain of Tesaron keeps that distinction.
- **No approval** is given by the thirteenth round for the commit of the PREREG, the read-only trial against the real repositories, the real S6 run, or any other step not approved before.
- **The designer's readings for the thirteenth round:**
  - the record of S1 is a new event `gate_not_evaluated`, with the classification `not_evaluated_after_stop`. It is not a `gate_check_failed`, because nothing failed: the evaluation was not attempted;
  - a change found only by the second comparison concerns the trust of the evaluation, not the conditions of the run. The verdict follows rule 6, from the difference that the first close recorded; the `gate_check_failed` of the second comparison stays in the log;
  - the second comparison discards any answer of the fresh process: a validated value, `no_result_recorded` and `unevaluated` alike;
  - an attempt that was already pending before a stop stays listed as pending after it, as now. It is the same class as R8-1, but the author limited the round to the two repairs, so it is put to the author separately.

**The thirteenth round of coding (2026-12-20).**
- **What was coded,** following §9 and limited to the two repairs:
  - **S1:** after a decision to stop, the first close of 01 records the event `gate_not_evaluated` (`not_evaluated_after_stop`, reason "no evaluation after a decision to stop", `after_stop`, no errors), then the read-only step and `close_ended`, exit code 1. The message suggests nothing. The class is final and resolves nothing: the attempt is not pending, and the gate does not change;
  - **S2:** a second comparison with the first snapshot before, in the only two places where the gate is evaluated:
    - `conclude`, the tail of (C) and (G), after the conditions are evaluated;
    - `_evaluate_block`, used by (D), (E) and a close that stops, after the evaluation.

    In both places it comes before anything is recorded. A problem discards the answer, whatever it is, and only `gate_check_failed` is written, marked `found: "after_evaluation"`. Without a problem, the recorded gate record carries `repository_rechecked: true`. The docstrings say that the two comparisons do not make the evaluation atomic.
- **The coder's choices, accepted:**
  - the new events are kept in a list of their own and joined with the other gate records in log order;
  - the records of the first comparison are marked `found: "before_evaluation"`;
  - the trace of the second comparison is in the gate record of the event that records the result.
- **One addition beyond the specification, accepted:** the record `S6_RECORD.json` did not show `gate_check_failed` events at all. The coder added a list `gate_check_failures` to the gate block of each attempt of 01, so that, as §9 asks, the failure stays in the record. This changes the bytes of the record of every attempt of 01; `verify` derives the record with the same code.
- **Earlier tests that were changed,** each because of a decision:
  - one test of round eleven: the first close now calls the comparison once, after the evaluation;
  - two tests of round twelve: after a stop, the first close records `gate_not_evaluated` and the attempt is not pending;
  - one list of allowed imports.
- **Tests:** a new module of 15 tests covers the author's five scenarios:
  - after a stop: the first close of 01; a later close; another kind of close; `verify` with the new event;
  - a lasting change of the checker during the evaluation, at (C), (G), (D), (E) and a close that stops, with documents whose value is 1 and 0;
  - the evaluation after a restore, with the earlier failure still in the log and the record;
  - the repository unchanged throughout;
  - a snapshot that cannot be taken after the evaluation;
  - the documented limit: content changed and restored within the window is not found;
  - the order: the second snapshot comes after the answer of the fresh process.
- **The designer's verification:**
  - the hashes of all 45 files agree with the coder's list; only the eight files reported changed since round twelve;
  - the changed code was read against §9 and the specification;
  - the tests exercise the scenarios they name: the fresh process really runs, and the checker is changed after it answers;
  - the full run from a separate copy passed 381 tests, none skipped, in 1862 s;
  - Tesaron and kapi-oss were the same before and after the run;
  - no process, no temporary folder and no `.pyc` was left.
- **The reviewer's own probes on the new code** (the eighth review's 22 probes, unchanged):
  - 18 pass;
  - four depend on the old event name and cannot pass as written:
    - three look for `gate_check_failed` after a stop;
    - one interrupts the close by failing the write of that event;
    - the window probe looks for a verdict, which now does not exist.

  The designer adapted these four by changing only the event name, and added the expected outcome of round thirteen. All four pass:
  - **the window probe:** the checker is changed before the fresh process, and the fresh process answers 1. The second comparison finds the change (`audit/v06/devcounts.py`) and records `gate_check_failed` with `found: "after_evaluation"`. There is no `conditions`, no verdict and no `archive_complete`; the gate stays unknown, and 02 is refused. Round twelve recorded the value 1 and a clear gate there. After the checker is restored, (G) evaluates with the checker of the launch: this document is inconsistent with its own counts, so it is not evaluated, and the gate stays unknown;
  - **after a stop:** `not_evaluated_after_stop`; the pending list is empty before and after; the gate and the record's gate are unchanged; every launch and every decision is refused; a later repeated close changes nothing and suggests nothing; `verify` passes;
  - **a close interrupted after a stop, then (D):** no gate event, and nothing changes.

  The probes therefore succeed on the new code, and by the author's rule the judgment is not reopened.
- **Seen in passing, the same class as R8-1, outside the round:** the field `phase` of the record shows `closing` for an attempt whose first close came after a stop, and it stays so, because no later close writes a verdict. Round twelve showed the same. It is put to the author together with the pending attempt from before a stop.
- **Not verified:** the real repositories and the real module; content changed and restored within the window (a residual risk by decision); the effects of the system's site-packages.
- **Open points for the author:**
  - after a stop, the labels of the record: an attempt pending before the stop stays "pending", and an attempt whose first close came after the stop stays in the phase `closing`;
  - for later: the checker between attempts, and a way out after a harmless change.

### The author's decision on the labels after a stop (2026-12-20): (a), a fourteenth round

The author chose (a): a small fourteenth round that removes both inconsistencies of the record together. No ninth independent review. The author's reason is the same as for R8-1: if the stop cannot be undone, the derived record must not keep up the expectation of an operation that can no longer happen. In the author's words, the stop is not only a flag that blocks future operations; it also makes the operational state of the attempts that were waiting before it terminal.

- **An attempt pending before the stop.** After the stop:
  - every pending evaluation becomes terminal and is shown as `not_evaluated_after_stop`;
  - it leaves the list of pending evaluations;
  - no new close or evaluation is suggested;
  - the earlier events of the attempt are neither changed nor removed. The fact that it was waiting is kept; only its present operational state changes.

  The author prefers that this be derived in `S6_RECORD.json` from the stop, and not written as a new evaluation event, so that no evaluation that never happened is shown as made.
- **The phase after the first close.** `phase` must show a terminal, inactive state:
  - a fitting terminal value of the existing schema if there is one;
  - otherwise a separate terminal value that says the close ended without an evaluation.

  The value must not mean `archive_complete` or a completed evaluation of the gate. The life cycle of the operation and the evaluation of the gate stay apart.
- **Scope.** Only the projection of the record and the display of state change. The author's table:

  | Case | Expected |
  |---|---|
  | an attempt pending before the stop | terminal, not evaluated |
  | the pending list after the stop | empty |
  | the first close of 01 after the stop | `gate_not_evaluated` kept |
  | `phase` after the first close | terminal, no longer `closing` |
  | the gate | unchanged |
  | `archive_complete` | not produced |
  | a new launch | refused |
  | `verify` | passes |

  Two checks to be tested on their own:
  1. every attempt pending before the stop goes to the right terminal state;
  2. the state stays stable when the record is derived again and again, or when `verify` runs.

  The full run of the tests and the checks of the repositories are made as in the thirteenth round.
- **No ninth review**, because:
  - the principle of record accuracy accepted for R8-1 is applied consistently;
  - the algorithm of the gate's evaluation does not change;
  - the rules for starting and ending processes do not change;
  - the advance of the sequence does not change;
  - no new claim of safety or method arises.

  If the scope goes beyond this, the question is reconsidered.
- **Not touched:** the checker between attempts, and a way out other than a stop after a harmless change of the repository.
- **The limits of authority stay as they were:** no commit of the PREREG, no read-only trial against the real repositories, no real S6, and none of the other steps not yet approved.

### The designer's readings for the fourteenth round (2026-12-20)

- **The stop meant is the decision to stop.** The author writes "`sequence_stopped`" for the stop that cannot be undone. In the harness that is the decision `DECISION: stop` (`final_stop`, whose refusal code is `sequence_stopped`). The log also has an event `sequence_stopped`, which a deviation writes. That event waits for a decision (a rerun, a continuation or a stop) and can be followed by more work. It is not the trigger: in a sequence stopped only by a deviation, a pending attempt stays pending, and `close` (G) can still complete it. A test guards this.
- **A new phase value.** The existing value `closed_incomplete` is not used: in the schema it means that a verdict exists, and here there is none, so a reader would look for a verdict that is not there. The new value is `closed_not_evaluated_after_stop`.
- **The phase needs an ended close.** The new phase is given only when the last close of the attempt has ended. A close that was interrupted keeps `closing` until a later close ends it, so the life cycle and the gate stay apart even here.
- **No new field.** The record needs no new field to tell the two ways an attempt becomes `not_evaluated_after_stop`:
  - the first close after a stop has a `gate_not_evaluated` event in `not_evaluated`;
  - an attempt pending before the stop has an empty `not_evaluated` and keeps its `gate_check_failed` records.
- **One source.** The pending list of the state is also empty after a decision to stop, not only the record's. `check_launch` and `decide` test the decision to stop before the pending list, so no behaviour changes; a test shows that the reasons of refusal stay `sequence_stopped`.
- **The gate cannot move.** The derived class is not a final record of the gate: the attempt stays unresolved, and the gate stays unknown or blocked exactly as before the stop. A test shows that a validated 1 on one attempt with another pending stays "unknown" after the stop, never "clear".
- **No real archive exists.** An `S6_RECORD.json` written by the code of round thirteen with such an attempt would no longer equal the derived one. Since no S6 has been run, no archive is affected.

### The fourteenth round of coding (2026-12-20)

- **What was coded:** only the projection of the record and the display of state.
  - **`state.py`:**
    - `gate_classification(attempt, final_stop)` gives `not_evaluated_after_stop`, in place of "pending", for an attempt that is pending by the log after a decision to stop;
    - `pending_attempts` is empty after a decision to stop;
    - `gate_pending` is unchanged: it stays the fact of the log;
    - `gate_final_classes`, `gate_records`, `gate_resolved` and `gate_state` are unchanged.
  - **`record.py`:**
    - the classification is computed once per operation and given both to the field `classification` and to `_phase`;
    - the new phase `closed_not_evaluated_after_stop` comes after `closed` and `closed_incomplete` and before `closing`.
  - **`closer.py`:** text only (its docstring).
  - No event, no refusal, no message and no rule of the sequence changed.
- **Changed old tests (two, both in `test_round11`):** a pending attempt after `DECISION: stop` was expected in the pending list; now the list is empty. One of them also checks that the attempt is `not_evaluated_after_stop` and that `gate_pending` is still true. `test_core` only allows the new module's import of `test_round13`. No old test asserted the phase `closing` after a stop.
- **Verification by the designer:**
  - **Hashes:** the 46 files have the hashes the coder listed. Only the five changed files and the new module differ from round thirteen.
  - **Code:** the difference was read against the specification and §9.
  - **Tests:** the new module (13 tests) covers every row of the author's table and the author's two checks, as these tests:
    - **one pending attempt:** before the stop "pending", listed, `closing`. `decide` appends exactly `sequence_stopped` and `decision`, as before. After the stop:
      - `not_evaluated_after_stop`, and the list is empty;
      - the new phase;
      - the gate is equal to its value before the stop ("unknown");
      - no verdict, no `archive_complete`;
      - the `gate_check_failed` record is kept, and `not_evaluated` is empty;
    - **every pending attempt** (two, together with attempts that have a validated value, `no_result_recorded`, `unevaluated`, and one first closed after the stop): both pending attempts become terminal, and the others keep their classification;
    - **the gate:** a validated 1 with a pending attempt stays "unknown" after the stop, never "clear"; a validated 0 stays "blocked";
    - **the first close after a stop:** the new phase, and the `gate_not_evaluated` event kept;
    - **interrupted closes:**
      - a close of that kind interrupted before `close_ended` keeps `closing`; (D) then gives `closed_incomplete` and writes no event of the gate;
      - a pending attempt whose resumed close was interrupted before the stop: `closing`, then `closed_incomplete` after (D);
    - **a repeated close after the stop:** changes nothing and suggests nothing;
    - **the trigger:** `decide` ended between `sequence_stopped` and `decision` leaves the attempt pending and listed;
    - **refusals:** every launch and every decision after the stop is refused with `sequence_stopped`;
    - **stability:**
      - the record derived twice gives the same bytes;
      - the file on disk equals the derived bytes;
      - `verify` twice gives the same passing result, after the stop and after a repeated close.

    Tests 2 and 3, the second guard of test 8 and the test of the phase use built event lists; the others run the real commands.
  - **Full run from a separate copy:** 394 tests, OK, 1928.6 s, none skipped.
  - **Clean state:** Tesaron (only the PREREG modified, HEAD `c4244065…`) and kapi-oss (HEAD `41967f5e…`) were the same before and after. No process, no temporary folder and no `.pyc` was left.
  - **The eighth review's probes, as an extra check:** the 22 probes on the new code give the same result as in round thirteen. 18 pass. The same four that depend on the old event name fail; the designer's adapted copies of them pass.
- **Seen in passing, outside the round (text only):** the docstring of `commands.py` still describes the pending check as "an attempt that `gate_pending` says so". After a decision to stop, `decide` refuses everything before that check, so nothing behaves differently. A `launch_failed` attempt that is never closed keeps the phase `launch_failed` and no classification after a stop. That is correct.
- **Not verified:** the real repositories and the real module.

### The author's acceptance of the fourteenth round (2026-12-21)

- **Decision:** on the reported verification evidence the author accepts the fourteenth round as complete. No ninth Independent review is opened; the round's changes are accepted within the verification above.
- **Readings the author endorsed:**
  - the trigger is `final_stop` (`DECISION: stop`), not the event `sequence_stopped` (a stop by a deviation that awaits a decision and can be undone) nor the refusal code `sequence_stopped` (the reason later actions are refused). The test of a `decide` ended between the two events stays;
  - `not_evaluated_after_stop` is derived from the stop decision, with no new event; the historical evidence is kept and only the operational state changes. The order of the gate is kept: a validated 0 stays "blocked", and a validated 1 cannot make the gate "clear" while an attempt is unresolved;
  - `closed_not_evaluated_after_stop`, not `closed_incomplete`: "the close completed, the gate was not evaluated" and "the close did not complete" are kept apart, so the life cycle of an operation and the result of an evaluation do not mix.
- **The eighth review's probes, stated exactly (author's request):** 18 passed unchanged. The four that depend on the old event name did not pass unchanged; only their copies with the event name updated by the designer passed.
- **The docstring of `commands.py` (documentation debt, not a behavioural defect).** The author's rule: if the text reaches the help a user sees on the command line, it is fixed before a real S6 is used; if it is only an internal docstring, it waits for the next related maintenance round, and it does not by itself open a round. The designer checked which it is: the text is in the module docstring (lines 1–26 of `s6/commands.py`); the command-line help is the fixed `description` of `s6/cli.py` line 57, the subcommands have no help text, and no file under `s6/` uses `__doc__`. It is an internal docstring: it waits for the next related maintenance round.
- **Closing point:** the author takes this as a closing point. The twelfth round addressed the trust in the evaluation, the thirteenth the correctness of the record after a stop, the fourteenth the correct display of the state of an operation: three layers of control, not repeated patches of one problem.
- **Unchanged:** the PREREG is not committed; nothing is done on the real repositories or a real S6. The two deferred points (the checker between attempts; a way out other than a stop after a harmless change of a repository) are not reopened. Commit and real runs remain separate decisions.
- **The author's confirmation and the order of what follows (2026-12-21):** the closing record is consistent. The docstring of `commands.py` needs no fix before a real S6; the probes keep the wording above; the acceptance of the close authorises nothing that follows. This is kept as the closing point of the preparation of S6, with no new design round. The order the author intends, each step a separate decision:
  1. the commit of the PREREG;
  2. after the commit, the read-only trial against the real repositories (U-1), as a separate verification stage;
  3. a real S6 only after the results of U-1 are reviewed, and only with its own authorisation.

  Push, the transfer of DEV_COUNTS, F3, and freeze, salt and certificate stay out of scope. No step above is authorised by this record.

### The commit of this file (2026-12-21, recorded afterwards)

- With the author's approval, this file was committed locally as `f82e116a627a3ca287e9fc8fc1ab5dbe28b948b1`, with the subject "Tesaron v0.6: the S6 harness, design and decision record (PREREG sections 9 and 10)". Its parent is `c4244065`.
- The commit holds exactly this one file: +1983/−0, mode 100644. Checked before the commit:
  - the staged blob and, afterwards, the committed blob have the SHA-256 of the working file, `c533294836fc080a3d3875eea41e37dbeedf045c793206a654fefba6ec838272`;
  - no frozen path changed: 115, 177 and 225 entries, byte-identical, and this file is in none of the manifests;
  - no CR, and `git diff --check` is clean.
- It was not pushed: `origin/main` remained `a309790`, six local commits behind.
- This record was not written into the file right after the commit, so that the working tree stayed clean for U-1. It enters with the next approved commit.

### U-1, the read-only trial against the real repositories (2026-12-21)

- **The plan** (the designer's; the full text with its criteria is in the wiki, `analyses/tesaron-v06-u1-plan-2026-12-21`). Its purpose: before S6, to close the points that only the real environment can show, without running any operation of S6 and without changing a byte of content in either repository. Six points, each left open earlier in this section:
  - **D1:** `FRESH_GATE` against the real `audit.v06.devcounts`. The check of the interface, then the harness's own classification (`evaluate_gate_verified`) of five synthetic documents.
  - **D2:** the environment of the fresh process (`-P -s -B`).
  - **D3FILES:** the tag's identity and both HEADs, read from the `.git` files without git.
  - **D3GIT:** the harness's own snapshot (`snapshot.take`), as S6 takes it.
  - **D4:** `s6 baseline` and `s6 verify` in a separate trial archive.
  - **D5:** CIM and the identity of a process, on a path with a space.
  - **D6:** the output contracts, by reading the code only.
- **The author's decisions (2026-12-21):**
  - **K1 (a):** the real dry run (02) is not part of U-1. The author's reasons:
    - running 02 even once would be an operation of S6 outside the sequence of S6;
    - even a change of the time and size of `.git/index` conflicts with D3;
    - a safe stop on a mismatch of format is enough.
  - **The plan was approved for coding only,** with these conditions:
    - **the wording of D4:** no operation 01, 02 or 03 runs, and no `launch`, `close` or `decide`; only `baseline` (which writes only into the trial archive) and `verify` (read-only) run, in a separate trial archive;
    - **the driver's boundary of writing:**
      - the 46 files of the harness are not changed;
      - an existing trial folder is never deleted or overwritten;
      - the driver writes only into its own new folder;
      - after an error, no evidence is cleaned up automatically;
    - **the tag's identity:** it is read without git, from the `.git` data.
  - **The run was approved for all six stages, D3GIT included,** with binding conditions:
    - the harness's snapshot runs as in S6;
    - the tag's identity and the HEADs are read both with git and without it, and both readings match the pinned values;
    - two consecutive snapshots are equal;
    - the git-free state before and after is equal: HEAD, the bytes and times of `.git/index`, the refs, and the hash of the working tree;
    - git about the state of a repository comes only from the harness's snapshot; the `git --version` of D4 only reads a version;
    - any change found is not reverted or repaired: the evidence is kept, U-1 closes as failed, and S6 does not follow.
  - **Three classes of result:**
    - **success:** every pre-written criterion holds;
    - **finding:** a deviation of safety, integrity or expected behaviour; S6 does not follow;
    - **not concluded:** for example, the builder of the synthetic documents does not fit the real module. This alone is no defect of the harness; it needs a fix and a separately approved rerun.
- **Implementation notes by the designer:**
  - D3 has two parts: D3FILES, without git, and D3GIT.
  - The state before and after is taken without git.
  - In D1 the harness reads the document under a name set only in the driver's memory (`SYNTHETIC_u1_document.json`), so that no file named `DEV_COUNTS_F4.json` ever exists. The synthetic documents are built in a fresh process by the real module's own `document()` and `canonical_bytes()`; no world is built.
- **The driver:** the package `E:\Claude Projects\Tesaron_s6_tools\u1\`, 8 source files and 6 test files. It is outside the folders of the tools copy (`integrity.SOURCE_DIRS`).
- **The designer's verification of the driver:**
  - **Hashes:** the 46 harness files are those of round fourteen; the 14 new files have the hashes the coder listed.
  - **Reading:**
    - the driver writes only new files into the new folder;
    - a target that exists, or one inside the repository or the checkout, is refused;
    - git runs only in D3GIT and in the version query of `baseline`;
    - D5 uses the harness's own matching of the folder and its join by creation time.
  - **Import closure:** the static closure of `audit.v06.devcounts` (118 project modules) has no module-level call that reads or writes a file or starts a process.
  - **Tests:** 98 tests from a separate copy, OK (164 s), on fixture repositories only. Tesaron and kapi-oss were the same before and after.
  - **D6, by reading:**
    - **01:** the real stdout has exactly one line `sha256 <hex>` (lower case), which is what the harness needs.
    - **02:** the step lines, the last line, the stream lines, the seven stream names, the order of the five keys and the dtypes match `parse_dryrun`. The h1 study has no premise and no relational pair, and one control.
    - **03:** with `--reproduce --only F --keep-dir`, the stdout is the three expected lines, and the folder is written with `resolve()` as the harness expects it.
    - Every line is ASCII as long as the archive's path is ASCII; the harness reads stdout as strict UTF-8.
- **The run (2026-12-21, 23:21:29–23:24:12 UTC on 2026-12-20, that is 02:21–02:24 local time):**
  - **How:** a visible terminal tab, `python -B -m u1 --out "E:\Claude Projects\Tesaron_arsiv\2026-12-21_u1_trial" --stages "D1,D2,D3FILES,D3GIT,D4,D5"`, from `E:\Claude Projects\Tesaron_s6_tools`.
  - **Outcome:** exit code 0; every criterion of every stage and of STATE holds; no finding to report.
  - **Evidence:** 80 files, all read-only. `RESULTS_U1.json` SHA-256 `f9764b5f5520eb6509e6a58ae4c1b6db7a40bf7bba7e84e915ee76e53674d49d`; `RUN_INFO.json` `99eeee58c730d1824f002b1e76ab24bd60be8dba545de52e18bd2559f67e63ef`.
  - **Driver and harness during the run:** the hashes of both were the same at its start and its end.
  - **D1:** the builder exited with 0 and its self-check held. The five records:

    | Variant | Record |
    |---|---|
    | gate1 | "evaluated", 1 |
    | gate0 | "evaluated", 0, `S63_BLOCKING` |
    | gate1_inconsistent | "unevaluated", `gate_consistent` false |
    | noncanonical | "unevaluated", "ValueError: not canonical" |
    | nfolds5 | "check_failed", "interface: N_FOLDS is not the integer 5" |

    No file named `DEV_COUNTS_F4.json` exists in the trial folder.
  - **D2:**
    - Python 3.14.2 and numpy 2.4.1, from the system site-packages;
    - `no_user_site` 1, `safe_path` True, `dont_write_bytecode` 1;
    - `sys.path` begins with the repository and holds neither the working directory nor `''`;
    - no `sitecustomize` and no `usercustomize`;
    - the only `PYTHON*` variables are `PYTHONPATH` (the repository) and `PYTHONDONTWRITEBYTECODE`.
  - **D3FILES:**
    - the tag `v0.5.1` is a loose ref to the object `f45d5c6…`, of type `tag`, with no peeled line;
    - the object's SHA-1 was verified, and it tags the commit `0aed424…`;
    - the HEADs are `f82e116…` and `41967f5…`.
  - **D3GIT:**
    - two snapshots of about 15 s each, with no change of content and none of metadata;
    - the manifests: 115, 177 and 225 entries, readable, `n_bad` 0, core hash correct;
    - every tag check `ok`; the repository's status has only ignored entries (166);
    - the index metadata equals the state before, and both readings of the identity agree;
    - Tesaron: 25,448 files, 51.4 MB, 153 byte-code files (old, ignored, unchanged). kapi-oss: 6,098 files, 129.2 MB, 31 byte-code files.
  - **D4:**
    - `baseline` and `verify` both exited with 0;
    - the archive holds only the `baseline` event;
    - the event records Python 3.14.2 (CPython, the pinned path), Windows PowerShell 5.1.26100.10248 and git 2.56.1.windows.2.
  - **D5:**
    - CIM gave one row, with the command line, for the sleeper;
    - the folder with a space was found by the harness's matching;
    - the creation times joined (`…725` and `…720`, the same microsecond);
    - the sleeper ended by itself, and no process with that identity was alive afterwards.
  - **STATE:** HEAD, `.git/index`, the refs and the working tree of both repositories were equal before and after.
  - **The designer's own checks without git:**
    - the HEAD files, the branch refs, the bytes, size and time of `.git/index`, and `packed-refs` were the same before and after;
    - no Python process, no `%TEMP%\s6t_*` and no `__pycache__` was left;
    - the trial's `tmp` folder is empty.
- **An observation outside the criteria (a recorded fact, not a finding):** the system site-packages holds four `.pth` files. Three of them run code at the start of every interpreter, including every fresh process and every child of S6:
  - `pywin32.pth` (`import pywin32_bootstrap`);
  - `distutils-precedence.pth` (setuptools' shim for `distutils`);
  - `a1_coverage.pth` (it starts `coverage` only if `COVERAGE_PROCESS_START` or `COVERAGE_PROCESS_CONFIG` is set).

  This is the effect of the system site-packages that the author already named as not removed by `-s` (S3 (b), 2026-12-19). U-1 now lists it: D2 records about 150 distributions in the system site-packages. None of the criteria concerned it, and no step depends on it.
- **The result class: success.** Every pre-written criterion holds.
- **Not verified by U-1:**
  - the real operations, their durations, and the parsing of their real outputs at run time (D6 is a reading only);
  - a real tree of processes and a real `close`;
  - content changed and restored within the window of one evaluation (an accepted residual risk).
- **Next, each a separate decision of the author:**
  - the commit of this record;
  - the real S6.

  No push, no transfer of DEV_COUNTS, no F3 and no freeze, salt or certificate.

### The author's acceptance of U-1 and the commit of its record (2026-12-21, recorded afterwards)

- **The author's acceptance:** U-1 is a success by its pre-written criteria.
  - The `.pth` files are no finding. They are the concrete record of the limit of isolation that `-s` does not remove, and they are to be kept in mind when the results of S6 are read.
  - No new design round and no new independent review.
  - The order the author set: first the commit of the U-1 record as a separate commit, then a separate decision on the real S6.
- **The commit:** with the author's approval, this file was committed locally as `137a10e3ffe545754c097998273f729f1ad5ea1f`, with the subject "Tesaron v0.6: U-1 read-only trial record (PREREG section 10)". Its parent is `f82e116`; `f82e116` was not changed.
  - The commit holds exactly this one file: +126/−0. The staged and the committed blob have the SHA-256 of the working file, `6935b1cd13fb97bcaebdb0b3cedae58930f94fdcb18792034ecc59720cfc8a7d`.
  - No frozen path changed (115, 177 and 225 entries, byte-identical); no CR; `git diff --check` is clean.
  - It was not pushed: `origin/main` remained `a309790`, seven local commits behind.
- Like the record of `f82e116`, this record was not written right after the commit, so that the working tree stayed clean for S6. It enters with the next approved commit.

### The real S6 (2026-12-20 23:49 UTC to 2026-12-21 03:55 UTC)

- **The author's approval (2026-12-21):** the full chain, run by the designer from a visible terminal tab.
  - The next operation may start only if every check of the previous one holds. Any deviation stops the chain.
  - The value `all_at_least_two` appears for the first time inside the real S6. The evidence of the preparation and the evidence of the experiment are therefore kept apart: the synthetic gate values of U-1 are in `Tesaron_arsiv\2026-12-21_u1_trial`, the real S6 is in `Tesaron_arsiv\2026-12-21_s6`.
- **The designer's checks before the start, without git:**
  - the harness's files are those of round fourteen;
  - the HEADs are `137a10e` (Tesaron) and `41967f5` (kapi-oss); the files of `prereg/v06/` are in place.
- **How:** `s6 baseline`, then each operation by its own `launch` and its own `close`, from `…\2026-12-21_s6\00_baseline\tools`. No Ctrl+C, and no git command in either repository while the archive was open.
- **The operations** (times UTC; the conditions are those of the harness's record):

  | Operation | Launched – ended | Duration | Exit code | Verdict | Conditions |
  |---|---|---|---|---|---|
  | 01_devcounts | 23:50:16 – 00:03:49 | 812 s | 0 | success | 17 of 17 |
  | 02_dryrun | 00:05:06 – 00:09:00 | 234 s | 0 | success | 18 of 18 |
  | 03a_DENSITY_STUDY_omega | 00:09:57 – 00:18:25 | 508 s | 1 | **deviation** | 8 of 11 |
  | 03b_PAIRS_SUPPORT_AUDIT | 00:37:22 – 00:49:06 | 704 s | 0 | success | 11 of 11 |
  | 03c_DIAGNOSIS_blame | 00:50:54 – 02:05:53 | 4499 s | 0 | success | 11 of 11 |
  | 03d_FOLD_STUDY_train | 02:08:06 – 03:53:22 | 6315 s | 0 | success | 11 of 11 |

- **01, the development counts (the result of the experiment):**
  - `all_at_least_two` is 1, and the harness's fresh evaluation verified it. `overall_min_claims` is 35; `component_folds_below_two` is 0. The gate is clear.
  - `DEV_COUNTS_F4.json` has the SHA-256 `e1c6b67aeaf03d382df48105f9c6182c6c55c4b1e4aaf1918af9dbbe086d6942`. It stays in the archive. Its transfer to `prereg/v06/` needs the author's separate approval.
- **02, the dry run:** every check held, and the `.git/index` of kapi-oss did not change.
- **03a, the deviation:**
  - The reproduction ended with "PRE-FREEZE CHECK FAILED" and exit code 1. Three conditions do not hold: `exit_code_0`, `stdout_exactly_the_three_lines`, `independent_comparison_no_difference`. Every other condition held: the content of both repositories was unchanged, the process check passed, stderr was empty.
  - The independent comparison found exactly one difference outside `runtime_seconds`: `$.seeds.half_base: only in the second`. The rerun holds `seeds.half_base: 750000`; the committed file does not.
  - **The designer's reading of the cause** (an interpretation from the available evidence, not a proven root cause): the shared seed note `SEED_NOTE` of `audit/v06/dev_runner.py` holds `"half_base": SEEDS.HALF_BASE`. The committed `DENSITY_STUDY_omega.json` (file time 2026-11-30 22:21 local) does not hold the key; the other three committed files of 03 hold it. The fields of the study's results (`per_omega`, `chosen_omega` and the others) are identical. During S6 this rested on the file times and the code only: no git ran while the archive was open. The git history was read after the chain; that reading is recorded separately.
  - The comparison has no tolerance by the pre-registration, so the verdict "deviation" is right. The sequence stopped (event 43) and waited for the author's decision.
- **The author's decision after 03a: continue** (event 46). The decision file is `Tesaron_arsiv\2026-12-21_s6_decisions\DECISION_1_after_03a.txt`, SHA-256 `4a5eb0a10966aa5cd97cb85b715be4525de3a41d23fae02825e3e4bda55f7f24`; its first line is `DECISION: continue`, followed by the author's words. Its binding conditions:
  - 01 and 02 are kept as successes; 03a is kept as a deviation;
  - the "PRE-FREEZE CHECK FAILED" of 03a is never turned into a success;
  - the expected file and the criterion of comparison are not changed;
  - the field `half_base` in the output of 03a is never deleted;
  - 03b starts by its own command; 03c only if 03b succeeds; 03d only if 03c succeeds;
  - every new reproduction passes its own checks of integrity, process, stdout/stderr and pre-freeze;
  - any new deviation stops the sequence again and waits for a new decision;
  - the whole S6 chain may not be called an unconditional success; the root cause of 03a is a separate design decision.

  The designer did not offer an exception for `half_base` in the comparison: added after the result, it would change a criterion after seeing an outcome.
- **03b, 03c and 03d:** each succeeded by its own checks. The independent comparison found "0 difference(s) outside runtime_seconds" in each.
- **After the chain:**
  - `s6 verify`: "91 events, chain ok, 0 problem(s)".
  - The record: accepted `01_devcounts`, `02_dryrun`, `03b_PAIRS_SUPPORT_AUDIT`, `03c_DIAGNOSIS_blame`, `03d_FOLD_STUDY_train`; skipped `03a_DENSITY_STUDY_omega`; gate clear; no evaluation pending; no next operation; no pending decision; no final stop.
  - At this point, `control\S6_EVENTS.jsonl` has the SHA-256 `89b0fbf48bab181701ab62b662d021a8d99873927c69bd41fff682971918d966` and `control\S6_RECORD.json` has `25e4f60b73789a8973095a954a857ebc6ff1fc8bed610ac5a208155fa8123a21`.
  - The archive holds 93 files. The 90 files of the operations' folders are read-only; the lock, the event log and the record in `control\` stay writable by the harness's design.
- **The designer's own checks afterwards, without git:**
  - in both repositories, HEAD, the branch ref, and the bytes, size and time of `.git/index` equal the state before the start;
  - no Python process was left;
  - no `__pycache__` entry is newer than the baseline: the newest is from 2026-12-07 in Tesaron and from 2026-11-18 in kapi-oss.
- **The result, as the author asked it to be reported:**
  - 01: success;
  - 02: success;
  - 03a: pre-freeze deviation, kept as such;
  - 03b, 03c, 03d: success, each by its own checks.

  The S6 chain as a whole is **not** an unconditional success.
- **To keep in mind when the results are read:** the `.pth` files of the system site-packages run at the start of every interpreter, also in every child of S6 (see U-1).
- **Not verified:** the cause of 03a. It is an interpretation, not a proven root cause; during S6 it rested on the file times and the code.
- **Next, each a separate decision of the author:**
  - the commit of this record;
  - the design decision on the root cause of 03a;
  - the transfer of `DEV_COUNTS_F4.json` to `prereg/v06/`.

  No push, no F3 and no freeze, salt or certificate.

### After S6: the author's assessment, the commit of the S6 record, and the git history of 03a (2026-12-21)

- **The author's assessment of S6:**
  - five operations succeeded and one deviated; the chain as a whole is not an unconditional success, and the evidence does not let it be called a failure as a whole either;
  - `all_at_least_two = 1` was verified in the real experiment, and the gate of 01 is open;
  - 03b, 03c and 03d equal their committed files apart from `runtime_seconds`, so the difference of 03a did not spread to the other reproductions;
  - even if the difference of `half_base` looks harmless for the results, it fails the normative comparison, so keeping the record of the deviation is right;
  - `s6 verify` (91 events, 0 problems) supports the integrity of the record chain. It does not mean that every experimental result succeeded: the two layers of verification are kept apart.
- **The author's recommendations on the three open points:**
  - **The commit of the S6 record:** approved, after a final check that only this file changed, with the expected counts of added and removed lines, and that the staged set is exactly this file. The explanation of the timing of 03a is to be worded as an interpretation from the available evidence, not as a proven root cause.
  - **The root cause of 03a:** first a read-only reading of the git history; no hasty change of code or of a reference file. It should establish when `SEED_NOTE` and `half_base` were added, the history of `dev_runner.py`, the state of code and data that produced the reference file of 03a, and the versions that produced the other three. This separates two questions: how the difference arose technically, and how the PREREG design is to handle such mismatches between a reference and a version in future. An exception for `half_base` added afterwards is not a correct solution.
  - **The transfer of `DEV_COUNTS_F4.json`:** positive, but only with a separate approval. The original file in the archive is kept, it is copied into `prereg/v06/`, and full SHA-256 equality is checked. The evidence in the archive is neither moved nor produced again.
- **The commit:** the wording of the two sentences on the cause of 03a was changed in place (the count of lines stayed the same), then this file was committed locally as `b83d373145a9bc4e7970640d232338f60948b92d`, with the subject "Tesaron v0.6: the real S6 record and the U-1 acceptance (PREREG section 10)". Its parent is `137a10e`.
  - Checked before the commit: the working tree held only this file, modified; +78/−0; the staged set was exactly this file, mode 100644; the staged and the committed blob have the SHA-256 of the working file, `7284542c23a166c482e34a1c41ae547d28b734867317174047106fb4d1695194`; `git diff --check` is clean and the file holds no CR; the 517 entries of the v0.2, v0.3 and v0.5 manifests (115, 177 and 225) are byte-identical, and this file is in none of them.
  - It was not pushed: `origin/main` remained `a309790`, eight local commits behind.
- **The git history of 03a (the designer's read-only reading, after the chain; `git log` and `git show` only).** What it shows:
  - `audit/v06/seeds.py` (with `HALF_BASE = 750000`), `audit/v06/dev_runner.py` (with `"half_base"` in `SEED_NOTE`), `DENSITY_STUDY_omega.json`, `DIAGNOSIS_blame.json` and `FOLD_STUDY_train.json` were all first committed together, in `749bbfe` (2026-12-01 02:17 +0300, "development tools and the density review up to F = 4").
  - `dev_runner.py` was changed once more, in `f21b03f` (2026-12-01 20:03 +0300), which also added `PAIRS_SUPPORT_AUDIT.json`.
  - `half_seed` (from `HALF_BASE`) is used only by `audit/v06/diagnosis.py`, the halving study. The density study does not use it; the key enters its output only through the shared seed note, which every study of both committed versions writes as `"seeds": dict(SEED_NOTE)`. This is consistent with the identical result fields.
  - The other three reference files were reproduced by S6 from `137a10e`, equal apart from `runtime_seconds`.
- **What is established, what is not, and what stays open:**
  - **Established** (from the git objects): both committed versions of `dev_runner.py` write `"half_base"` into the output of every study, and of the four committed reference files only `DENSITY_STUDY_omega.json` lacks the key. Hence no committed version of the code writes the committed `DENSITY_STUDY_omega.json` byte for byte, apart from timing, and the state that produced it is not among the committed ones. The file records no code hash and no commit.
  - **Not established:** exactly which working tree, code, data and environment, produced the file.
  - **A hypothesis:** `HALF_BASE` and its entry in `SEED_NOTE` were added in the working tree while the diagnosis study was built, after the density study had run and before the first commit. The file times (`DENSITY_STUDY_omega.json` 2026-11-30 22:21 local, `DIAGNOSIS_blame.json` 23:37) fit it, but file times are no proof.
  - **An open decision:** how §8 step 8 treats this file. Step 8 reproduces every truth-free development JSON in `prereg/v06/` just before the freeze; with the code and the reference file as they are, `DENSITY_STUDY_omega.json` would differ there again. The way to the freeze waits for this decision.
- **The author's reading (2026-12-21):** the finding changes the nature of 03a. The DENSITY reference is not a reference artefact that was versioned and verified together with the code that produced it. 03a is therefore two records that do not cancel each other:
  - a failed reproduction in S6, which stays a deviation;
  - a finding on the provenance of a reference file.

  The experimental history is not cleaned up; the reliability of the chain of references can be improved without it. The order the author set: this record first, as its own local commit; then the transfer of `DEV_COUNTS_F4.json`; then the normative status of the DENSITY reference (a confirmatory reference, or a reference for development and reproduction); then the design decision on §8 step 8. No freeze without that decision.
- **Next, each a separate decision of the author:**
  - the transfer of `DEV_COUNTS_F4.json`: a copy from the archive, with the SHA-256 checked against the record of S6; no stage and no commit;
  - the normative status of the DENSITY reference, then the design decision on 03a.

  This record gives no authority for a push, F3 or part 3c-2, or the freeze, salt or certificate.

### The transfer of the development counts and the status of the DENSITY reference (2026-12-21)

- **The commit of the record above (recorded afterwards):** with the author's approval, this file was committed locally as `172cfa5b177b311fc93abdda9f9f948f4e040203`, with the subject "Tesaron v0.6: after S6, the git history of 03a's reference (PREREG section 10)". Its parent is `b83d373`; +36/−0; the staged and the committed blob have the SHA-256 of the working file, `f4948eff999dc7c45729fae99b8d1362523e6d09d0b406a2300960d6450b43ef`; no CR, `git diff --check` clean; the 517 frozen entries byte-identical. Not pushed: `origin/main` remained `a309790`, nine local commits behind.
- **The transfer of `DEV_COUNTS_F4.json` (the author's explicit approval, 2026-12-21).** The approval covers the copy only; the commit of the file needs a separate approval. Six steps, all held:
  1. the target `prereg/v06/DEV_COUNTS_F4.json` did not exist;
  2. the source `Tesaron_arsiv\2026-12-21_s6\01_devcounts\DEV_COUNTS_F4.json` had the SHA-256 `e1c6b67aeaf03d382df48105f9c6182c6c55c4b1e4aaf1918af9dbbe086d6942`, the value of the S6 record and of the stdout of 01;
  3. the bytes were copied into a new file, created exclusively (103,338 bytes);
  4. the target has the same SHA-256;
  5. the source was unchanged afterwards: hash, size, time and mode;
  6. nothing was staged or committed. The file is untracked in the working tree.
- **The normative status of `DENSITY_STUDY_omega.json` (the author's decision, 2026-12-21):** it is a reference for development and reproduction, not a confirmatory reference. The author's reasons:
  - §2 places it among the truth-free development studies;
  - it holds no real label and no AUC;
  - the confirmatory results come from the prospective test worlds fixed after the freeze;
  - being an input to design decisions does not make it confirmatory evidence.
- **A duty of record (the author):** the role of the density study in the decision ω = 1 stays recorded as a design input from the development phase. It is never presented afterwards as a confirmatory result.
- **Approach B, to be designed:** the old reference is kept and never overwritten; a new reference version with recorded provenance is made; the deviation of 03a in S6 stays unchanged. The decision on the status does not approve any change of the file classification or of the policy of production: each change of code needs its own approval.
- **The designer's draft of B** is in the wiki (`analyses/tesaron-v06-density-r2-design-2026-12-21`) and waits for the author's approval. Its points: a fourth list `PINNED` for the old file (its SHA-256 `0639676eba68d1d733256041878486156007a2aa15b5edf6989ca9d5bbf37551`, never reproduced, its successor named); the new file `DENSITY_STUDY_omega_r2.json` in `REPRODUCED`; the production of S6's 03a (`fdd8d184273bd5b98c32c5d63cae5e18992264da81b8f39cc817605609197a46`) as the first production; one independent second production from a fresh clone at `137a10e`, compared by two comparators, with no retry; then the change of `prefreeze_check` and its tests, the transfer and the commits, each approved separately.

### Approach B approved; the second production of r2 (2026-12-21)

- **The author's approval of B and of its three choices:**
  - the new reference is named `DENSITY_STUDY_omega_r2.json`;
  - the old reference goes into a new class `PINNED`, not into `VOID`. Its name and bytes are kept, its SHA-256 `0639676e…7551` is pinned, it is never reproduced, and its relation to the new reference is recorded. The author's reason: the old file does not come from an invalid study; it is a historical artefact of a valid development study whose origin of production cannot be rebuilt;
  - S6's 03a output counts as the first production of r2. It is tied to the source commit `137a10e`, the check of the process identity, the hash-chained event log, the independent comparison and the read-only archive.
- **A nuance of record (the author):** S6's output was designated the first production of r2 **after its content had been seen**. This is a design decision, acceptable for a development reference. It is never presented as a blind or pre-specified production.
- **The author's explicit approval of one second production,** with these limits:
  - a new clone fixed at `137a10e`;
  - the source repository stays read-only and unchanged before and after the clone;
  - no ignored file, cache or earlier output enters the clone;
  - S6's recorded command and environment are used;
  - `dev_runner density --n 100` runs once, with no retry;
  - the evidence is kept in a new archive folder;
  - the acceptance needs equality from both comparators, `s6.jsoncmp` and the `compare_documents` of §8 step 8, under the existing rule. No exception besides `runtime_seconds`; in particular `half_base` is not left out;
  - any mismatch, failing exit code or unverifiable condition makes the production a failure: r2 is not made, nothing is rerun, and the decision returns to the author.
- **A precision of record (the author):** being on the same machine and operating system, this is not a replication on another machine or environment. It is an independent reproduction attempt with a separate clean clone and a separate production process.
- **The run** (evidence and its own record: `Tesaron_arsiv\2026-12-21_density_r2\`, `RECORD.md` SHA-256 `406f7d8e7510a2d485dbedb4d08e92eb83e20ac9c350ac16a0a95f034f5c2c60`; 11 evidence files, all read-only):
  - **The clone:** `git clone --no-hardlinks --no-checkout` of the local repository, then a detached checkout of `137a10e`. Before the run its status with ignored files was empty and it held no `__pycache__`; the same after.
  - **The production:** a small launcher (`run_r2_launcher.py`) calls the clone's own `prefreeze_check.run_in_fresh_interpreter`, the function that made 03a's production, with `audit.v06.dev_runner density --n 100`.
    - The environment: the inherited one without `PYTHONPATH`, `PYTHONSTARTUP` and `PYTHONHOME` (none was set), plus `PYTHONPATH` = the clone, `PYTHONDONTWRITEBYTECODE=1` and `PYTHONUNBUFFERED=1`. The names the harness records in plain had the values of 03a's `launch_intent`.
    - 07:07:50–07:15:08 UTC, exit code 0, stdout empty, no traceback; Python 3.14.2 and numpy 2.4.1.
  - **The comparisons:** the first production (SHA-256 `fdd8d184…7a46`, as S6 recorded it) against the second (`32f858be27c551031bdde628c2f1b1d23847a83f8b0e4311e3a0e964f914904b`):
    - `s6.jsoncmp`, from the S6 archive's own tools copy: exit code 0, "0 difference(s) outside runtime_seconds";
    - the clone's `compare_documents` with `(("runtime_seconds",),)` only: no difference.

    `seeds.half_base` is 750000 in both files and was compared.
  - **The result: the second production equals the first apart from `runtime_seconds`** (507.3 s and 436.6 s). The condition of B holds.
  - **Unchanged afterwards:** the source repository (HEADs and both `.git/index` files, checked without git), the S6 archive (event log and record), no `__pycache__`, and no Python process left.
- **The classification of `DEV_COUNTS_F4.json` (the author's requirement):** the transferred file is in exactly one list, `REPRODUCED`, today and under B. `classification_problems` on the real `prereg/v06/` returns no problem. The coding round of B keeps this, with a test.
- **Still waiting, each a separate approval:** the coding round of B and its tests; the changes of §8 and §9; the transfer of r2 into `prereg/v06/`; the commits. No push, no F3 or part 3c-2, and no freeze, salt or certificate.

### The coding round of B (2026-12-21)

- **The author's acceptance of the second production:** the pre-set technical condition of B holds. It is recorded as a successful independent reproduction on the same machine, not as a replication on another machine.
- **The author's approval of the coding round, in three stages:**
  - **A, the text first:** §9 check 4 (four lists; the old DENSITY reference pinned; the new `DENSITY_STUDY_omega_r2.json` reproduced); §8 step 8 and row A58 of Appendix A; in §2, the decision ω = 1 kept as a design input from the development phase. This text is the coder's normative specification. Done: §2, §8 step 8, §9 check 4 and row A58 now say so.
  - **B, then the code:** `audit/v06/prefreeze_check.py` and the tests it needs. Binding conditions:
    1. the SHA-256 of the old DENSITY file stays `0639676e…7551`;
    2. the pinned file is never reproduced, under any condition;
    3. the new r2 file never overwrites the old file;
    4. every JSON is in exactly one class;
    5. a test fixes `DEV_COUNTS_F4.json` in the reproduced class;
    6. `half_base` stays compared;
    7. no new exception of comparison besides `runtime_seconds`.

    If the coder sees a need to go beyond the files or functions fixed beforehand, it stops; no scope is added of its own accord.
  - **C, the verification:** the full list of changed files with their hashes; a reading of the changes of this text; the full test run from a separate copy; positive and negative tests of the four classes; a check that the real repository has no unexpected change.
- **Outside this approval:** the transfer of r2 into `prereg/v06/` (both productions stay in their archives, read-only), every commit, a push, F3 or part 3c-2, and the freeze, salt or certificate.
- **The author's methodological note:** the distinction between reproduced and pinned files lets Tesaron classify its reference artefacts by their historical provenance, so that a development artefact that cannot be reproduced but is historically valid does not silently disappear.
- **Until the transfer of r2:** on the real repository the check reports that the successor `DENSITY_STUDY_omega_r2.json` is missing. That is expected and is no defect of the code.
- **The code and the tests (the coder, then the designer's verification, 2026-12-21):**
  - **Changed files** (SHA-256 after):
    - `audit/v06/prefreeze_check.py` `356cc32db8b20129e8952d03c1dc81368fda85b060e1eb10dc4b2da502fe0f0a`;
    - `tests/test_v06_prefreeze_checks.py` `515d3eec62201f9e27327f19a4279cf617ed450e36019b81e671a24aca6b2db7`;
    - `tests/test_v06_prefreeze_fixture.py` `07b44da6eeb0a38f17ce655e6c5845cdbb8ade97d03563be49f3c783b1770247`;
    - `tests/test_v06_prefreeze_keepdir.py` `4636c3be9a924d677d4127bf31bcfcd8a8c3109e7220d3c284acb97bb5209107`;
    - `tests/test_v06_prefreeze_boundary.py` `89a8cc31b11618e2e0ab3634132e578f1d774c8b4de4a62d6ed13826df09dc07`;
    - `tests/test_v06_freeze_tool.py` `9feaf7c536a6b1460a5f1b20dcfc80c7d6df121eef7ac2e7cb5973fffd32520c`;
    - new: `tests/test_v06_prefreeze_pinned.py` `be791d32c1f67131e1dd21d33b61124544e55979f7331d801e503347b41b5990`.

    Unchanged: `audit/v06/provenance.py`, `tests/test_v06_confirm_chain.py`, and every file of `prereg/v06/`.
  - **The code** (read by the designer in the diff):
    - the density row of `REPRODUCED` is named `DENSITY_STUDY_omega_r2.json`; its module, arguments and ignored paths are unchanged;
    - `PINNED` holds the old file, its full SHA-256 and its successor;
    - `classification_problems` uses four lists;
    - `check_reproduce` checks the pinned file's presence and hash, and its successor's membership and presence. It only hashes the pinned file, never parses or reproduces it;
    - the module docstring and the comments describe the four lists;
    - no new function. `compare_documents`, `strip_paths`, `IGNORED_RUNTIME`, `main` and the keep-dir logic are unchanged.
  - **One pinned hash changed on purpose:** the test that pins the `ast.dump` hashes of five functions as of `cbe707d` now pins the new hash of `classification_problems` (`bd7f4ee8…999c`), with a comment giving the reason. `compare_documents`, `strip_paths` and the others keep their old hashes.
  - **The tests of the seven conditions** (`test_v06_prefreeze_pinned`, 33 tests): the exact `PINNED`; the old name never passed to the starter and refused by `--only`, with and without `--keep-dir` (exit 2, no folder); every file of the study folder unchanged after a full check; no name in two of the four lists, and the fixture's positive case and negatives (a JSON in no list, the pinned name also in another list, the pinned file missing or with one byte changed, the successor missing or not reproduced); `DEV_COUNTS_F4.json` once in `REPRODUCED` and nowhere else; `half_base` compared (a difference only there is found; present in one file only is a difference); only `runtime_seconds` ignored, by every reproduced row.
  - **The full run** from a separate copy of the working tree (the four sealed files replaced by empty placeholders, so that they were not read; `run_dev/` and byte code left out; `-B`, `PYTHONDONTWRITEBYTECODE=1`): 2,718 tests in 2,830 s, 5 skipped, **2 failures**. Both are in `tests/test_v06_devcounts_tool.py`, a file this round did not touch:
    - `test_an_output_inside_the_repository_is_refused_with_exit_2_before_any_world`;
    - `test_the_canonical_record_itself_is_refused_in_the_fixture_and_in_the_real_repository`.

    Both fail only at `assertFalse((ROOT / "prereg/v06/DEV_COUNTS_F4.json").exists())`. Their earlier assertions hold: the tool refuses that output with exit code 2, as "outside the repository". The approved transfer made the file exist, so absence no longer stands for "the tool did not write it". In the copy without the transferred file, both pass (2 tests, OK). The cause is the transfer, not B.
  - **The real repository after the round:** HEAD `172cfa5` and `.git/index` as before; only the listed files changed, plus the untracked `DEV_COUNTS_F4.json` from the transfer; no new byte code; no CR; `git diff --check` clean; no Python process left.
- **The fix of the two stale tests (the author's explicit approval, 2026-12-21, option (a)):**
  - The failure is no defect of B's code. `DEV_COUNTS_F4.json`, absent before, was brought into the repository by a separate, approved operation, and the tests' old assumption no longer held.
  - **The change:** only the two assertions `assertFalse(... DEV_COUNTS_F4.json ... .exists())` in `tests/test_v06_devcounts_tool.py`. Each test now records the target's state before the call ("absent", or the SHA-256 of its bytes), determines it again afterwards, and requires the two to be equal. A creation, a deletion and a change of content are therefore caught. Their other checks are kept: exit code 2, "outside the repository", `real_state()` before and after.
  - **The limit, in the author's words, also as a comment in the test:** the check proves that the tool made no lasting change to the file. On its own it does not prove that the file was never rewritten with the same bytes.
  - **Boundaries kept:** no production code, no change of `prefreeze_check.py` or of this file by the fix, no other test; the AST hash already accepted was not reopened.
  - **The file:** SHA-256 `7e3f78f34d5c3007897502676d51035502d8472443d5010e5d5fb78a9bfaaa3c` before, `1aebecc7475f2c49c7620e90fa411b592f96819f522c2676de6aa18d0a7bdc2c` after. The designer read the diff: two local functions `state`, two states taken before, two `assertEqual`, two comments.
  - **The verification:** the whole module `test_v06_devcounts_tool`, from the designer's separate copy holding the transferred file: 50 tests, OK, none skipped. The coder's own run gave the same. `DEV_COUNTS_F4.json` still has the SHA-256 `e1c6b67a…6942`. HEAD and `.git/index` are as before; no byte code; no CR; `git diff --check` clean.
  - **Two records, kept apart:**
    - the full run (before this fix) gave 2,716 passing tests, 5 skipped and the 2 failures above;
    - the new versions of the two tests were verified separately, in the module run.

    No full run has been made since the fix, so this is not reported as 2,718 tests passing in one run.
- **Not authorised by this approval:** a commit, the transfer of r2, a push, the freeze.

### The transfer of r2 and the check of the real classification (2026-12-21)

- **The author's explicit approval:** the transfer of r2 by the six steps, with the full 64-character SHA-256 of the archive's record, not an abbreviation. The old DENSITY file stays pinned and is never overwritten. Then two checks: the classification of the real `prereg/v06/`, and a new full test run.
- **The transfer (six steps, all held):**
  0. The S6 event log's "hashed" event of 03a records `fdd8d184273bd5b98c32c5d63cae5e18992264da81b8f39cc817605609197a46` for `keep/DENSITY_STUDY_omega.json/produced.json`.
  1. The target `prereg/v06/DENSITY_STUDY_omega_r2.json` did not exist.
  2. The source, `Tesaron_arsiv\2026-12-21_s6\03a_DENSITY_STUDY_omega\keep\DENSITY_STUDY_omega.json\produced.json`, has that full SHA-256.
  3. Its bytes were copied into a new file, created exclusively (3,826 bytes).
  4. The target has the same full SHA-256.
  5. The source was unchanged afterwards: hash, size, time and mode.
  6. Nothing was staged or committed; the file is untracked.

  The old `DENSITY_STUDY_omega.json` had its pinned SHA-256 `0639676e…7551` before and after.
- **The check of the real classification** (`prefreeze_check` from the real repository, `-B -I`; no reproduction: `check_reproduce` with an empty selection and a starter that fails if it is ever called):
  - `classification_problems` returned no problem;
  - the sealed, void and pinned checks returned no problem: the pinned file has its SHA-256, and its successor is present and reproduced;
  - every JSON is in exactly one list: `DENSITY_STUDY_omega.json` pinned; `DENSITY_STUDY_omega_r2.json`, `DEV_COUNTS_F4.json`, `DIAGNOSIS_blame.json`, `FOLD_STUDY_train.json` and `PAIRS_SUPPORT_AUDIT.json` reproduced; the four sealed files sealed; `DENSITY_STUDY_m_grid_void.json` void;
  - `DEV_COUNTS_F4.json` is once in the reproduced list and nowhere else;
  - the eight files of `prereg/v06/` other than the sealed ones had the same names and SHA-256 before and after. The sealed files were never opened: only their presence is checked.
- **The new full run** (2026-12-21, 09:01:56–09:48:32 UTC): a fresh copy of the working tree, holding the current code, the current tests, `DENSITY_STUDY_omega_r2.json` and `DEV_COUNTS_F4.json`. As before, the four sealed files were empty placeholders, `run_dev/` and byte code were left out, and the run used `-B` and `PYTHONDONTWRITEBYTECODE=1`.
  - **Result: 2,718 tests, OK, 5 skipped, no failure, no error.** It covers B's new tests and the two corrected tests together.
  - Every code, test and data file of the copy equalled the working tree's. Only this file differed: the copy lacks the 20 lines of the record just above, which were added after the copy was made. No line of §9, of the table the tests read, or of the markers of Appendix A is among them.
  - **The three results, kept apart:**
    - the earlier full run: 2,716 passing, 5 skipped, 2 failures;
    - the corrected module: 50 passing;
    - this full run: 2,718, all passing apart from the 5 skipped.
  - **The real repository afterwards:** HEAD `172cfa5` and `.git/index` as before; the pinned file `0639676e…`, r2 `fdd8d184…` and `DEV_COUNTS_F4.json` `e1c6b67a…`; no byte code; no Python process. The working tree holds only the expected changes: eight modified files and three new ones (the new test file, r2, `DEV_COUNTS_F4.json`).
- **What this supports, and what it does not:** a strong basis for the technical acceptance of B's code and of the r2 reference. It is no approval of a commit or of the freeze. The commit boundaries of the code and tests, the data files and this text are decided next, together.

### The commit of approach B (2026-12-21, recorded afterwards)

- **The author's decision: one commit of eleven files** (option (a)). The code, the tests, the normative text of this file and the reference data depend on each other. The code expects four lists; the text defines the new name, the pinned class and the rules of the check; the data complete the classification of the real folder. Two commits would have left a first commit that reports a missing successor and that no full run had verified. The atomic unit lets a later reviewer find the working code, the text that defines it and the reference data at one point of git.
- **The commit:** `a67bcc355c22ad64a0ac5a4acc08035a2f340b94`, with the subject "Tesaron v0.6: approach B, the pinned DENSITY reference and its reproducible successor". Its parent is `172cfa5`.
  - **Eleven files.** Eight changed: `audit/v06/prefreeze_check.py`, `prereg/PREREG_v0.6.md`, `tests/test_v06_devcounts_tool.py`, `tests/test_v06_freeze_tool.py`, `tests/test_v06_prefreeze_boundary.py`, `tests/test_v06_prefreeze_checks.py`, `tests/test_v06_prefreeze_fixture.py`, `tests/test_v06_prefreeze_keepdir.py`. Three new: `prereg/v06/DENSITY_STUDY_omega_r2.json`, `prereg/v06/DEV_COUNTS_F4.json`, `tests/test_v06_prefreeze_pinned.py`.
- **The nine checks before the commit, all held:**
  1. the staged set was exactly the eleven files;
  2. all eleven had mode 100644;
  3. every staged blob equalled its working file byte for byte;
  4. r2 had `fdd8d184273bd5b98c32c5d63cae5e18992264da81b8f39cc817605609197a46`;
  5. `DEV_COUNTS_F4.json` had `e1c6b67aeaf03d382df48105f9c6182c6c55c4b1e4aaf1918af9dbbe086d6942`, the full value of the S6 event log;
  6. the old `DENSITY_STUDY_omega.json` was not staged, and its index entry equalled HEAD's;
  7. its pinned SHA-256 `0639676eba68d1d733256041878486156007a2aa15b5edf6989ca9d5bbf37551` was unchanged;
  8. the 517 frozen entries (115, 177 and 225) were byte-identical, and none of the eleven paths is in a manifest;
  9. `git diff --cached --check` was clean.

  No file of the commit holds a CR. The repository's `.gitattributes` (`* text=auto eol=lf`) therefore changes no byte.
- **The full test run on this tree:** 2,718 tests, OK, 5 skipped, no failure (the run of the record above). The tree tested differed from the commit only in the last 20 lines of the record of the transfer, written after the copy; none of them is in §9, in the table the tests read, or among the markers of Appendix A.
- **After the commit:** every committed blob equals its working file; the working tree was clean. It was not pushed: `origin/main` remained `a309790`, ten local commits behind.
- This record was written afterwards, with the author's separate approval, and is committed on its own. It changes none of the verifications of `a67bcc3`, neither the experimental ones nor those of the code: it only completes the history of decisions and checks. No push, no F3 or part 3c-2, and no freeze, salt or certificate.

### The acceptance of B and the scope of part 3c-2 (2026-12-21)

- **The commit of the record above (recorded afterwards):** with the author's approval, this file was committed locally as `7334302523323bb9f5e6523012dde8d9b8a3a096`, with the subject "Tesaron v0.6: the record of commit a67bcc3 (PREREG section 10)". Its parent is `a67bcc3`.
  - Checked before the commit: only this file was staged, +21/−0, mode 100644; the staged blob had the SHA-256 of the working file, `726fb9d8881dc03c1c4e5dc7d71c4872da6c9d04309df81d101d1b7d9f67cb44`; `git diff --check` was clean; the 517 frozen entries were byte-identical.
  - Not pushed: `origin/main` remained `a309790`, eleven local commits behind.
- **The author's acceptance of B:** technically accepted and closed, and not to be reopened. The author's reasons:
  - the old DENSITY reference is kept unchanged as pinned;
  - r2 was verified by two productions and two comparators;
  - `DEV_COUNTS_F4.json` is classified correctly;
  - the real classification is clean, and each of the eleven JSON files is in exactly one class;
  - the last full run gave 2,718 tests, 5 skipped, 0 failures;
  - code, tests, reference data and the normative text are fixed in one commit.

  The pinned class is an architectural gain: a historical artefact that cannot be reproduced can be kept without declaring it void. There is no reason or need to push now.
- **Whether the tests consume §10 (the author's question):** they do not.
  - **By reading:** the tests that read this file use §9 alone, Appendix A alone, or the first match of a phrase (which lies in §9). The one test that walks every line collects only table rows of the form of the §9 table of reproduced files, and no line of §10 has that form. The `assertNotIn` assertions of the report tests apply to the generated report text, not to this file.
  - **By a run:** the eleven test modules that read this file ran on the committed text (HEAD `7334302`): 582 tests, OK, 3 skipped.
  - A full run is therefore not repeated for an addition to the history alone.
- **The scope of part 3c-2: the author's decisions K1–K4** (the designer's scope evaluation is in the wiki, `analyses/tesaron-v06-part3c2-scope-2026-12-21`):
  - **K1, the name:** the post-run recomputation is called the **post-run recomputation (PRR)**.
    - F3 stays the name of the in-run independent comparison of the claim scores in the table of §6.1 (A42).
    - PRR is the recomputation after the run in the Independent session (A48). It is a separate stage of verification, not a new name for F3.
    - The file names `INSTRUCTIONS_F3.md` and `OUTPUT_SCHEMA.json` do not change.
  - **K2, the order:**
    1. the record of `7334302` enters the next change of this file (this one);
    2. part A is drafted: the provisions of §6.1 on PRR, a draft of `INSTRUCTIONS_F3.md` and a draft of `OUTPUT_SCHEMA.json`;
    3. A is put to the author for review and approval;
    4. part B (code) needs its own authorization;
    5. part C (tests and the rehearsal) needs its own authorization.

    Drafting A is authorized. That does not make the drafts normative or committable. B and C are not authorized.
  - **K3, the rehearsal data:** a synthetic correctness function, as in v0.5, rather than hand-built fixtures only. PRR is not a check of a JSON format: the independent computation, the AUCs, the agreement with the schema and the comparison chain must be shown to work together. Three binding limits:
    1. the synthetic correctness function is used on development worlds only;
    2. an AUC computed from synthetic labels is no experimental result of Tesaron; it only shows that PRR's mechanism works in a world of synthetic correctness;
    3. synthetic results are never mixed with confirmatory ones: no prospective test world, no real reference label and no experimental result is used.

    The outputs of the rehearsal are kept apart from the canonical artefacts of the experiment and are never presented as a real `RESULTS.json` or `F3_INPUTS/`.
  - **K4, the independent review:** a separate, narrow Independent review at the closure of part 3c-2. Its scope:
    - the instructions carry the provisions of this file correctly;
    - the JSON schema agrees with the instructions;
    - `RESULTS.json` and `F3_INPUTS/` are produced from the canonical object as S1 (a) requires;
    - the doubles are kept as strings;
    - the field-wise scope agrees with S2 (b);
    - the independent agent agrees with the instructions and the schema;
    - the comparison script is exact and deterministic;
    - the synthetic end-to-end rehearsal is kept apart from real results.

    It does not reopen B. It does not replace the final blind review of §8 step 6: one is the technical acceptance of part 3c-2, the other the integrated audit before the freeze.
- **The author's principle for A:** the instructions keep S1, S2 and S7 apart:
  - S1: one canonical object, and the doubles as strings;
  - S2: the field-wise scope with an explicit mapping to JSON paths;
  - S7: the F3 instructions are the first work.

  The instructions tell the agent not only what to recompute but also what not to compute. The schema is a machine-checkable contract, not left to an interpretation of the instructions. The aim: PRR is a reproducible chain of evidence that can be audited independently, not a calculation script only.
- **Not authorised:** the code and tests of part 3c-2, any run, any commit, a push, and the freeze, salt or certificate.

### The author's decisions P1–P6 for the PRR drafts, and draft A (2026-12-21)

- **The basis:** a read-only inventory of the fields and the inputs. Every claim cites a file and line; the designer re-read the claims that matter in the code.
- **The author's decisions** (P5 corrected; the others as proposed):
  - **P1, p:** an absolute tolerance of 10⁻¹², for p only. Both values are finite and in [0, 1]; NaN and infinities are not accepted; never a relative tolerance. t, the SDs and every rational are compared exactly. The reason: the decision is made by the rational statistic and the pinned rule, never by p, and §3.2 allows an upper-tail function mathematically equal to 1 − F.
  - **P2, the scope in outcomes 3 and 4:** every block of §4 with a computed value: block 3, the bootstrap discordance, H3 and H2. Excluded: the "Further descriptive analyses", the structure reports, the contested atoms outside outcome 2, and the Interpretation row (it depends on T-2). The E arm's common degree is the binary64 value (x[3] + x[4])/2, the addition first, then the division; no rewriting that changes the order of operations.
  - **P3, the random streams:** the raw split permutations and the bootstrap index array are inputs. PRR does not reproduce them and uses neither NumPy nor PCG64. The step from a seed to an array is on the "Not covered" list. The agent does not accept the arrays blindly: the schema and the instructions define their sizes, element types, index ranges, the permutation condition, the length of a bootstrap row (resampling with replacement) and their provenance and hash.
  - **P4, the inputs:** the PCM fit, the statuses `generation_failed` and `invalid` with their reasons, the `D_derive` rows, the reference truth and the two raw arrays are inputs. Never given: eligible or ineligible, the numbers of eligible worlds, AUCs, fold macros, M_w, the statistic and the decision fields. The labels are an input of eligibility, so PRR uses the raw truth, but eligibility is recomputed, never copied. Two trust boundaries: the provenance of the inherited inputs, and the results recomputed from them; the instructions state both.
  - **P5, corrected by the author:** the bootstrap lower bound is descriptive. A confirmed disagreement in it withdraws the bound and block 5, and the H1 verdict stands: "a descriptive field whose disagreement would stop the H1 verdict would no longer be only descriptive". An incomplete PRR (an integrity or execution failure) is a different case and is not confused with a descriptive disagreement. `f6_ok` is taken from the in-run F6 and never recomputed; PRR never presents F6 as verified by itself.
  - **P6, the H1 path:** the attempt- and fold-level intermediate values are in class H1: S-12, the universe and the common claim set, the component and group counts, the correct and wrong counts, the AUC numerators, the fold macros, M_w, eligibility and its failures. A confirmed disagreement in any of them withdraws the verdict. Rationals are integer numerators and denominators, doubles strings; no rounded intermediate value is used.
- **The author's requirement for the architecture of A:**
  - §6.1 is the normative frame: scope, classes, tolerance, the input boundary and the resolution;
  - the instructions are the ordered procedure: the field mapping, the order of operations of the E arm, and what is not covered;
  - the schema holds the machine-checkable fields, types, requirements, the H1/descriptive classes and the conditional H3 rules. It checks the instructions' output and does not repeat them.
- **The author's source note:** a constraint in the designer's §6c that the decision text does not repeat is compared before the drafts are approved. The designer's comparison found none missing. One point is kept for the author: with `f6_ok` false, the draft follows this file's F6 rule (Q1 (a)), which also withholds the S-dependent quantities of the H2 block, not the H3 block only.
- **Draft A (designer, 2026-12-21):** written outside the repository, in `E:\Claude Projects\Tesaron_taslak\prr_A_2026-12-21\`:
  - `PREREG_6.1_PRR_draft.md`: the text that would replace the last two bullets of §6.1, and five fixed notices for §4;
  - `INSTRUCTIONS_F3.md`;
  - `OUTPUT_SCHEMA.json`;
  - `README.md`.

  The definitions in the instructions were checked one by one against `audit/v06/indep/`. The schema passes the draft-07 meta-validation and 20 of 20 form tests on synthetic documents. Two questions are open for the author:
  - **Q-A1:** does a confirmed H1 disagreement also withdraw the descriptive blocks computed from the same values?
  - **Q-A2:** an input failure against an incomplete PRR.

  Nothing is normative before the author's approval.
- **Not authorised:** B (code), C (tests and rehearsal), any run, any commit, a push, and the freeze, salt or certificate.

### The author's decisions Q-A1 and Q-A2, and the approval of A (2026-12-21)

- **Q-A1 (a):** a confirmed disagreement in an H1 field also withdraws the descriptive blocks computed from it.
  - Example: if a fold's universe disagrees, and blocks 3, 6 and 7 are computed from that universe, the H1 verdict is withdrawn and blocks 3, 6 and 7 with it. The descriptive blocks that do not use that universe stand.
  - What matters is the computational dependency, not the class label. The schema's block lists are therefore complete, direct and indirect dependencies included.
  - The asymmetry stays: an H1 disagreement can withdraw dependent descriptive blocks; a descriptive disagreement never withdraws the H1 verdict.
  - The author's reason: this keeps the different epistemic status of the H1 and descriptive fields, and prevents the publication of results produced from inconsistent data.
- **Q-A2 (a):** the two cases are handled apart.
  - **An input failure:**
    - The Independent session repeats the input checks itself. If the failure is confirmed, the problem belongs to the run's input chain.
    - The dependencies of the affected fields are determined, and the dependent blocks are withdrawn. If an H1 input or the eligibility computation is affected, the H1 verdict is withdrawn too.
    - The whole report is not declared invalid automatically before the reach of the input failure is shown.
  - **An incomplete PRR:**
    - If the first agent does not complete, at most two fresh agents may be tried. Each uses the same frozen instructions, schema and inputs.
    - The instructions and the schema are not changed between the attempts, and no result is chosen among the agents.
    - If none of the three completes, the notice reads: "Not independently recomputed after the run." No result is withdrawn on the ground of the incompleteness alone, because no disagreement in a computation was found.
  - **The author's operational limit:** "PRR tamamlanmadan gate certification ve freeze aşamasına geçilemez" (PRR must be complete before the gate certification and the freeze). The report may be published with an explicit audit status that PRR is not complete. It can never be presented as a final report whose independent recomputation was completed and accepted. "This keeps the mandatory audit gate without declaring the scientific result invalid."
- **The other design readings, accepted:**
  - `RESULTS.json` carries only the schema's object, and the excluded analyses stay in `REPORT.txt`.
  - `INPUT_CHECKS.json` is kept apart, and the input checks do not enter the field-by-field comparison.
  - The schema does not contain any recomputed value in advance.
  - With `f6_ok` false, the Q1 (a) rule of this file is followed: the S-dependent quantities of H2 are withheld with the H3 block.
- **The approval of A (the author's words, "A TASLAKLARI ONAYLANDI"):**
  - Once Q-A1 and Q-A2 are worked into the texts, the author allows three things: the transfer of the draft's content to §6.1 as approved normative text; the placing of `INSTRUCTIONS_F3.md` under `audit/v06/f3/`; and the placing of `OUTPUT_SCHEMA.json` in the same directory.
  - The README is kept as a design record. The approval covers the text and the placing of the files only.
  - B and C are not started.
- **The author's methodological assessment:** PRR now keeps three kinds of failure apart: a computational disagreement, a failure of input integrity, and an incomplete independent computation. Each has its own consequence. "A result that cannot be verified is not a result shown to be wrong. But passing to the freeze before the mandatory audit is complete is not acceptable either."
- **Done (designer, 2026-12-21; nothing committed):**
  - The PRR bullets of §6.1 replace the two earlier bullets, with Q-A1 and Q-A2 worked in.
  - §4 gains "Post-run recomputation notices": five fixed notices, of which notice 5 begins with the author's sentence.
  - `audit/v06/f3/INSTRUCTIONS_F3.md` (SHA-256 `33f9a0b67103d7e90836ba46fa7c677369000c7cbdd645ccfdd5727658030f33`).
  - `audit/v06/f3/OUTPUT_SCHEMA.json` (SHA-256 `93c610836a93809d647c2554049b7688208ae3c9ec8a77d2ed9603e4604dc419`).
  - The changes from the reviewed draft:
    - the dependency wording;
    - block lists on `worlds` and `partial`, so every property of the root object carries one;
    - block 4 added to `h1.mean` and `h1.t`, because block 4 states 1 − a and −t;
    - the fixed map from an input file to its blocks (`x-prr-input-blocks`) and the `file` field of an input check;
    - the restart rules;
    - the approval headers.
  - The schema passes the draft-07 meta-validation, the 20 form tests and three new checks: every root property is annotated, the 39 annotations use only the blocks of the legend, and so does the input map. The reviewed drafts are kept unchanged outside the repository (`Tesaron_taslak/prr_A_2026-12-21/reviewed_draft/`).
  - A full test run from a separate copy of the working tree (sealed files as empty placeholders), with the new §6.1, the §4 notices and the two files, before this record was written: 2,718 tests, OK, 5 skipped, 0 failures (2026-12-21, 11:43–12:22 UTC). The real repository is unchanged apart from these edits.
- **One sentence not yet worked in (designer's question to the author):** the operational limit "PRR must be complete before the gate certification and the freeze".
  - In §8 the gate certificate (step 7) and the freeze (step 9) come before the run (step 11), and the real PRR (step 13) comes after the run. Written as it stands, the sentence would make the order impossible.
  - The part about the report is in §6.1. The timing of the limit waits for the author's reading.
- **Not authorised:** B (code), C (tests and rehearsal), any run, any commit, a push, and the freeze, salt or certificate.

### The author's decision on the timing of the PRR limit (2026-12-21): (a) and (b) together

- **The decision:** both readings, (a) before the freeze and (b) after the run, are accepted. The two conditions belong to
  different stages, and the text keeps them apart explicitly. Otherwise "PRR complete" could confuse the synthetic
  rehearsal with the independent recomputation after the real run.
- **The author's normative text for §6.1, worked in word for word:**
  - "Before gate certification and freeze, the PRR implementation must have passed 3c-2 acceptance, including a successful end-to-end synthetic rehearsal in C by a fresh independent agent and a comparison yielding zero discrepancies. This pre-run qualification does not constitute completion of the run-specific PRR."
  - The post-run limit stays in the same section: "The run-specific PRR must be completed before the report can be designated final and approved. If PRR cannot be completed after the permitted attempts, the report must carry the notice “Not independently recomputed after the run” and must not be designated final and approved."
- **§8, as the author asked:** step 7 (the gate certificate) and step 9 (the freeze) name the acceptance of part 3c-2 and the successful rehearsal in C as explicit prerequisites. The real post-run PRR stays at step 13.
- **The two guarantees (the author's words):**
  1. Before the freeze, the independent recomputation is shown to work on synthetic data.
  2. Before the final report, the results of the real run are recomputed independently.
- **Q-A2 is unchanged:** an incomplete PRR does not withdraw results automatically.
- **Done (designer, 2026-12-21; nothing committed):**
  - §6.1: a new bullet "Two qualifications at two stages, kept apart", with the author's two passages in quotation marks. Its single quotes around the notice stand for the author's double quotes inside the quotation. The designer added the references that bind the terms to earlier decisions: 3c-2 acceptance is the author's acceptance after the narrow Independent review (K4); C is part 3c-2's tests and rehearsal; the rehearsal follows K3.
  - §8: a prerequisite sentence at steps 7 and 9; at step 13, the sentence that it is the run-specific PRR and that the report of step 14 is designated final and approved only after it is completed.
  - §9, the split of part 3c: the sentence "Part 3c-2 is the post-run recomputation F3" still used the old name. It now reads "the post-run recomputation, PRR (§6.1; not the in-run control F3, K1 of 2026-12-21)", and "Part 3c-1 depends on nothing in F3" became "nothing in part 3c-2". A cross-reference to the new prerequisite follows. This applies K1 ("PRR is not a new name of F3, and the distinction must be clear in PREREG"); the transfer of A had missed this line. The other mentions of F3 before §10 are the in-run control or the file names `F3_INPUTS/` and `INSTRUCTIONS_F3.md`, which K1 keeps, with one exception left unchanged: the list of what the coding approval of the S6 harness (K5, 2026-12-13) did not allow names "F3 or part 3c-2". It is a dated record of that approval's limits, written before K1, and it is not rewritten.
  - The question left open in the previous record ("One sentence not yet worked in") is answered by this record.
  - Tests with the final text of §6.1, §8 and §9: the seven test modules that read this file, run from a separate copy: 366 tests, OK, 3 skipped. No full run was made with the final text. The full run of 2,718 tests in the previous record was made with A's text before these edits. The two runs are kept apart and neither stands for the other. The author did not require a full run before the commit of A (2026-12-21), because the last edits are text only and every module that reads this file passed.
- **The commit of A:** approved by the author afterwards (2026-12-21) as one local commit of this file and the two files of `audit/v06/f3/`, after four checks: the staged set, the SHA-256 of the files and blobs, the 517 frozen entries, and `git diff HEAD --check` with a last review of this file's diff. Its hash and parent are recorded in the next approved change of this file.
- **Not authorised:** B (code), C (tests and rehearsal), any run, a push, and the freeze, salt or certificate.

### The commit of A, the scope of B and the author's decisions B-K1–B-K7 (2026-12-21 to 2026-12-22)

- **The commit of A (recorded afterwards):** `e26689d2433f29ef513cb290c6d6043d58ccff81`, parent `7334302523323bb9f5e6523012dde8d9b8a3a096`; three files, +1144/−14 (this file +288/−14, and `audit/v06/f3/INSTRUCTIONS_F3.md` and `audit/v06/f3/OUTPUT_SCHEMA.json`). The four checks the author set held:
  1. The staged set was exactly the three files, each 100644.
  2. The two files had the expected SHA-256 (`33f9a0b67103d7e90836ba46fa7c677369000c7cbdd645ccfdd5727658030f33`, `93c610836a93809d647c2554049b7688208ae3c9ec8a77d2ed9603e4604dc419`), and every staged blob was byte-identical to its file.
  3. The 517 frozen entries were unchanged, and none of them was in the commit.
  4. `git diff HEAD --check` and `git diff --cached --check` were clean. The last review of this file's diff found changes only in §4, §6.1, §8 steps 7, 9 and 13, the part 3c-2 line of §9 and the §10 records.

  After the commit the working tree was clean. Not pushed: `origin/main` stays `a309790`, and the local branch is 12 commits ahead.
- **The scope of B (designer, 2026-12-21).** Reading the run's code showed five gaps between what PRR's inputs and `RESULTS.json` need and what the run keeps:
  - the truth map of the vocabulary is not read; only the labels of the universes' claims and of T-2's claims are;
  - the split permutation is drawn inside `folds.split_relation_atoms_balanced` and dropped, and only the assignment is kept;
  - the bootstrap index array is not kept in the primary result;
  - several intermediate values are computed but not kept: the fold-level AUCs and macros, the mirror's fold-level values, the E arm's fold AUCs, S-12's per-source values and t²;
  - the wins and ties of an AUC are never returned by `tie_aware_auc`.

  The designer put seven decision points to the author.
- **The author's decisions (2026-12-22).** The design of B is acceptable. "What matters is not only that PRR produces the right numbers, but that it can be checked independently from which real run data they were produced."

  | Decision | Ruling | Condition |
  |---|---|---|
  | B-K1 | accepted | the complete truth map is kept |
  | B-K2 | accepted with conditions | both raw arrays enter the F3 inputs |
  | B-K3 | accepted | the production functions and the order of operations are kept |
  | B-K4 | accepted | the whole dependency chain is locked |
  | B-K5 | accepted | an independent input checker |
  | B-K6 | accepted | the three cross tests stay in B |
  | B-K7 | accepted with a correction | the file boundary gains two files |

  - **B-K1:** the author's sentence is in §8 step 11.3. "This does not change A's contract. It keeps an input that A requires from being lost on the run's side."
    - The designer checked it against A's instructions. They use the truth only for the labels of the claims of U_f (instructions §6.2) and of the contested atoms, which are claims of U_f (§13). So the sentence changes no contract of A.
  - **B-K2:**
    - The bootstrap index array actually used is kept; a regenerated one is not accepted.
    - The split permutation may be drawn again without changing `folds.py`, under five conditions: the full RNG state rebuilt; the same PCG64 state, input order and call; the raw array written to `F3_INPUTS/`; its assignment equal to the recorded one; tests of the call order and the determinism.
    - "The equality of the assignments alone does not prove that the raw arrays are the same." If the conditions cannot be met without changing `folds.py`, the coder stops.
  - **B-K3:** the repeated calls change no generator state and no result of the run, and keep the order of operations and the rounding. `pair_counts` takes its counts from the same comparison loop as the AUC, and the existing callers keep their API. A mismatch ends the run with the existing failure package, with no new failure code or class of success.
  - **B-K4:** in the author's reading of the PyPI record, jsonschema 4.26.0 was released on 7 January 2026, requires Python 3.10 or later and supports Draft 7. The whole chain is locked with package hashes. The other conditions:
    - the schema is read from the local file, and no `$ref` is resolved over the network;
    - validation and the numeric comparison stay apart;
    - an invalid PRR output is an incomplete PRR, not a disagreement (Q-A2).
  - **B-K5:** `check_inputs.py` is derived from §3.6 of the instructions and imports no module of the run. It takes no computed result of the run, and it checks the allowed and the forbidden fields on its own: "a layer of control other than the run code checking itself."
  - **B-K6:** the three cross tests stay in B, and C is the rehearsal only. The author added: "The second agent must not turn into a mechanism that selects results to remove a numerical disagreement of the first agent. A restart applies only under Q-A2's conditions of incompleteness. If a computation disagrees although the schema is valid, the disagreement must be kept." The designer put the relation of this sentence to §6.1's resolution rule to the author (below).
  - **B-K7:** `audit/v06/f3/check_inputs.py` and `audit/v06/f3/requirements.lock` are added. The paths of the tests and the register are named one by one before coding; "no wildcard scope."
- **The binding acceptance conditions (author's table):**
  - the truth map of every atom is in the F3 inputs, and a missing atom is refused;
  - the real raw permutation is in the F3 inputs; the assignment alone is not enough;
  - the bootstrap index array used is kept directly;
  - the intermediate values are shown consistent with the outputs of the existing production functions;
  - the wins and ties of an AUC come from the same path of computation;
  - `check_inputs.py` is independent of the run's modules;
  - the whole dependency chain and the package hashes are fixed;
  - an invalid PRR output and a disagreement in a computation are kept apart;
  - the new successful packages are reproducible byte for byte.

  The running time is reported but is no gate on its own. The tests of criterion 8 keep a disagreement in a computation, an input failure and an incomplete PRR apart, with Q-A2's restart rules as written.
- **The author's methodological boundary:** "B's most important success will not be that the run's result becomes recomputable, but that it can show that the inputs given to the recomputation really come from the run." Three distinctions are kept:
  - the run's data and the results PRR derives;
  - the random arrays actually used and arrays made afterwards;
  - a disagreement in a computation and an independent computation that could not be completed.

  "If one of them blurs, a high number of tests does not make up for it."
- **The authorisation:** B's coding and B's tests may start after two prerequisites. First, the designer works the decisions and the B-K1 sentence into this file, with the §9 file boundary and the Appendix A records. Second, the file list is fixed with its real paths before coding. Both are done in this change: §8 step 11.3, §9 "Part 3c-2, B", and the rows A9, A10 and A48. The coder does not touch this file, and A's two files stay an unchanging contract. C is not started.
- **Two questions to the author (designer, 2026-12-22):**
  1. **The second agent of B-K6 and §6.1.** §6.1, approved in A, sends a disagreement in a computed field to one second fresh agent with the same inputs. If that agent agrees with the run on the field, "the first agent erred and nothing is withdrawn". The author's sentence can be read in two ways:
     - (a) it confirms §6.1: the second agent is §6.1's single, pre-fixed resolution step, not a restart; and the first agent's disagreement is kept in the record whatever the second agent finds;
     - (b) it replaces §6.1's rule: a schema-valid disagreement is confirmed without a second agent. This would change A's text.

     Until the author answers, `compare.py` implements §6.1 as written, with the resolution in a single function, and every agent's output and disagreement is kept in its report.
  2. **A failed field check of `check_inputs.py`.** The tool checks more than the agent's §3.6 checks: the allowed and the forbidden fields. §6.1 does not say what follows when only this check fails. The designer's proposal: such a failure is an input failure of the file concerned, withdrawn by the same fixed map (`x-prr-input-blocks`). The tool's code does not depend on the answer.
- **Not authorised:** C, any run, a commit, a push, and the freeze, salt or certificate.

### The designer's verification of B's code (2026-12-22)

- **The boundary.** The coder changed 19 of the 20 files of §9 "Part 3c-2, B" (count corrected on 2026-12-22; this record first said "exactly the 20 files" and "9 changed"): 11 new, 8 changed (`auc.py`, `attempts.py`, `primary.py`, `run_v06.py`, `frozen_register.py`, and three of the existing tests: `test_v06_confirm_boundary.py`, `test_v06_confirm_run.py`, `test_v06_confirm_run_e2e.py`). `test_v06_confirm_attempts.py` is unchanged. This file, the two A files, `folds.py`, `report.py`, `values.py` and `pipeline.py` keep their hashes from before the coding; the index is unchanged and HEAD is still `e26689d`. None of the 517 frozen entries changed, and none of the new files is in a manifest.
- **The lock.** The designer read the five wheel digests from the PyPI JSON pages on its own; all five equal `requirements.lock`. The lock names one wheel per distribution, the one installed here (`rpds-py` for cp314 win_amd64 only).
- **What the reading of the code shows.**
  - B-K2: the split array is drawn again with the very call of `folds.split_relation_atoms_balanced` (same sorted relation atoms, `Generator(PCG64(seed)).permutation(n)`), on a generator of its own; the assignment it gives is compared with the recorded one, and a mismatch refuses the inputs. The bootstrap array is the object `analyze` computed once and used. The tests check the raw array against a spy inside the split function, the order of the generator calls, the untouched global state, and that no bootstrap array is drawn again.
  - B-K1: the map is read after the four fold labels and before eligibility, through the same reader; a missing or extra atom is refused. The production hooks read it; a hand-built `Hooks` reads none (as `t2_statements`), so `test_v06_confirm_further.py` and `test_v06_confirm_seal.py` stay outside the boundary. A record without a map has no PRR inputs.
  - B-K3: the counts of an AUC come from `pair_counts`, the one comparison loop `tie_aware_auc` is now built on; `results.py` selects the lists by the rule of `values.component_aucs` and checks the rebuilt AUC against the production one. A mismatch is `CRASH_PrrMismatch` in the existing failure package (exit 8); `reproduce` that cannot build the files exits 7 (the existing `EXIT_REPRO`). No new code or class.
  - In `test_v06_confirm_run.py` and `test_v06_confirm_run_e2e.py` the builder of the new files is replaced by one that returns nothing, because their fake runners give hand-built results without world records; no assertion of these modules changed. The real builder is tested in `test_v06_prr_b_package.py` on real development worlds with synthetic labels.
- **A deviation from §6.1 found in `compare.py` (designer, 2026-12-22).** The agents are given in one list and their roles follow from the order: the first complete agent is the PRR and the next complete one is the second agent. A probe with a stubbed validator showed three cases:
  - A: the PRR disagrees and the second agent of §6.1 gives no result; a third, complete agent that agrees with the run is then taken as the second agent and the disagreement becomes `first_agent_erred`. §6.1 says the disagreement is confirmed. This is the selection among agents that B-K6 rules out.
  - B: after the second agent gives no result, `second_agent_needed` stays true, which invites case A.
  - C: if the first two agents are incomplete and the third disagrees, the list is full (at most three) and §6.1's second agent cannot be given.

  The fix lies inside the boundary (`compare.py` and its test). Its form depends on the author's answer to question 1 above; until then it is not made.
- **The full test run.** A fresh copy of the working tree (sealed files as empty placeholders, no bytecode), 2026-12-21T22:51:12Z to 23:42:05Z: 2853 tests, OK, 5 skipped, none failed (2718 before B, and the 135 of the six new modules). Afterwards the real repository is as before the run: the same status, no new bytecode, no process left.
- **Not authorised:** C, any run, a commit, a push, and the freeze, salt or certificate.

### The author's four decisions and the correction round of B (2026-12-22)

- **Question 1: (a).** §6.1 stays as it is; the second-agent sentence of B-K6 confirms it and does not replace it. There are two roles:
  - the PRR agents: if the first cannot complete PRR, at most two new agents are tried (Q-A2). They only replace a PRR that could not be completed. The first completed PRR is the independent computation the comparison rests on;
  - the resolution agent: one agent, fixed in advance, used only when the first completed PRR finds a disagreement. It is not a retry of PRR. If it cannot complete, the first PRR's disagreement counts as confirmed, and it is not tried again.

  A third complete agent cannot be relabelled as the resolution agent afterwards. The author: "We cannot remove the disagreement of a completed PRR by choosing the most suitable result among agents that come later. That would turn independent verification itself into a vote."
- **Question 2: (a).** A verified failure of the check of the allowed and the forbidden fields is an input failure of the file concerned. The file is recorded, the Independent session repeats the check by applying the same rule itself, and a verified failure withdraws the blocks of the fixed map, the H1 verdict included if H1 inputs are affected. A `check_inputs.py` that cannot be run or stops with an error is not an input failure by itself; the procedure of the incomplete PRR applies.
- **Question 3: (a).** `compare.py` compares the presence of the bootstrap file with the selection that the PRR agent recomputed independently. The run's computed result is not used. "A case that cannot be verified is not shown as a verified input failure."
- **Question 4: (a).** Test hooks that do not read the truth map are accepted. They change nothing in the duty of the production path to read it for every valid attempt.
- **The normative text** of the four decisions is in §9, "Part 3c-2, B", "The correction round". §6.1, `INSTRUCTIONS_F3.md` and `OUTPUT_SCHEMA.json` are not changed.
- **The designer's readings in that text** (they fill in what the decisions leave open):
  - a disagreement without a resolution agent is "pending", with its own exit status, so that a report made before the resolution step is not read as a confirmed withdrawal;
  - the repetition of the field check is a second report of the same form, made by the Independent session on the same inputs;
  - after a failure of the input-check tool, only the tool is run again. Starting a new PRR agent for it would break question 1;
  - the presence rule holds in both directions, as in the instructions §3.6 ("present iff").
- **The author accepted the four readings (2026-12-22)** and decided two points outside the four questions, which the designer had raised:
  - **A §3.6 failure that only the tool finds: (a).** The rule of question 2 holds here too: record the finding with its file and violation, repeat the check on the same fixed inputs, and accept an input failure if the same violation is verified in the same file. An agent that did not report the failure does not make a verified one invalid. If the second check does not verify it, nothing is withdrawn, and the first finding and the difference stay in the record.
  - **The notice when the input check could not be made at all: (b).** No new notice. The existing one, "Not independently recomputed after the run.", is used, and its reason shows the real cause. Three agents that cannot complete is a reason under Q-A2; an input checker that cannot be run is another reason, and it must not be recorded as three agents having failed. The §4 text does not change, so A is not opened again. The designer's reading: notice 5 also says "could not be completed by three agents", so for this case that clause is left out and the real reason stands in its place.
  - The author: "A tool finding a failure does not mean that the failure is verified; but the inputs cannot be declared sound because the independent verification tool could not run."
- **The verification of the round found two points in `compare.py` (designer, 2026-12-22).** The three role cases A, B and C of the record above now follow §6.1.
  - *A fault, inside the round:* an agent's failed check was matched with the tool's report without the file, and the blocks also came from the file the agent named. If the agent reported a `manifest` failure for one attempt file and the tool found one for `BOOTSTRAP.json` only, the verdict was withdrawn on a finding that nobody had verified. The match now needs the same check, attempt and file.
  - *A question to the author:* the code took an agent as complete only if both `PRR_RESULT.json` and `INPUT_CHECKS.json` validated. A valid PRR with a disagreement and no `INPUT_CHECKS.json` could then be replaced by a new attempt, and its disagreement left the report; a resolution agent with a valid result and no `INPUT_CHECKS.json` counted as having given none.
- **The author's decision (2026-12-22): (a).** Only `PRR_RESULT.json` decides whether an agent has completed. A missing or invalid `INPUT_CHECKS.json` does not make the attempt incomplete, is no reason for a new PRR agent, does not remove the disagreement of the first completed PRR and is not a verified input failure by itself; it is recorded on its own. The author keeps two cases apart: a missing `INPUT_CHECKS.json` is a gap in the agent's reporting; a `check_inputs.py` that cannot be run leaves the input check open, and only the tool is run again. The file match must rest on the same file and the same violation. "That a computation is complete and that the input check report of that computation is complete are not the same thing."
- **A full run before these last changes (2026-12-22T01:01:37Z to 01:14:05Z)** in six parallel copies, one process per test module: 2886 tests, 3 failed, 5 skipped. The three failures are `FsMonitorTests` of `test_v06_confirm_chain.py`. Their cause is the designer's run script: it passed `GIT_OPTIONAL_LOCKS=0` to the test processes, and git then does not refresh the index these tests rely on. The same three tests fail with the variable and pass without it in copies of the same tree. This run is not acceptance evidence. The variable is no longer passed to the tests.
- **The authorisation:** one correction round. The coder gets four tasks only: separate the roles in `compare.py`; adapt and extend the comparison tests; implement questions 2 and 3; run the targeted tests and the full run again. The file boundary is not extended; a need for another file stops the work. B's final acceptance comes after the author has seen the correction and its test evidence.
- **The earlier full run** (2853 tests, OK, 5 skipped) stays in the record, but it is not the acceptance evidence of B, because `compare.py` had the wrong agent roles. The run after the correction is recorded on its own.
- **Limits that stay open:** no real run of 30 worlds was made; result 3 was not verified in its full scope; documents built from copies of two real worlds do not replace an end-to-end rehearsal at real size; C's synthetic rehearsal has not been done.
- **Not authorised:** C, any run, a commit, a push, and the freeze, salt or certificate.

### The designer's verification of B after the correction round (2026-12-22)

- **The boundary.** Since the verification above only `audit/v06/f3/compare.py` (SHA-256 `a995653de4f9df3453376b88dc351374276fc7d08b9868f6345a63f048fa9b9b`), `tests/test_v06_prr_b_compare.py` (`a6304f8afa2fbc5c8b868f3e0d74ae3f37e7c1d612023d4a76a830198cbf3d66`) and this file changed. The other files of B, A's two files, the index, HEAD (`e26689d`) and the 517 frozen entries are the same. B still consists of 19 changed files inside the 20 of §9.
- **Who coded.** The first part of the round by the coder of B; the file match and the complete-agent rule by a new coder without the earlier context, from a self-contained specification (author's instruction).
- **The designer's own probe** (a stubbed validator, 44 cases): the role cases A, B and C, the file match, the complete-agent rule, the field check, the tool-only failures, the presence of `BOOTSTRAP.json` and the tool failure all behave as §6.1 and §9 say. Among them: a valid PRR with a disagreement and no `INPUT_CHECKS.json` stays the PRR and a later attempt is refused; a resolution agent without `INPUT_CHECKS.json` resolves; a tool finding for another file no longer confirms the agent's.
- **Mutants.** The coder reports 19 on the final code: 18 caught, one equivalent (the agent's and the tool's file give the same blocks once they must match). The designer repeated four on its own (both files needed for completeness; an attempt after a complete PRR; pending counted as confirmed; the match without the file): all four caught, the unbroken code passes.
- **The full test run (the acceptance evidence offered for B).** 2026-12-22T02:00:44Z to 02:12:31Z, six parallel copies of the working tree (sealed files as empty placeholders), one process per test module, without `GIT_OPTIONAL_LOCKS`: 2908 tests, the number unittest discovery counts, none failed, 5 skipped. The tested files are byte for byte those of the working tree; only this record was added afterwards. Afterwards the real repository is as before: the same status, no new bytecode, no process left.
- **Two properties to know.**
  - If an agent and the repeat report find the same failure and the first report does not, the agent's item is listed as unconfirmed, nothing is withdrawn, and the repeat's own finding is not listed on its own. Both reports are kept with their SHA-256. The tool is deterministic, so two reports on unchanged inputs do not differ in this way.
  - Two different folders with a copied output cannot be told apart by the script; that each folder is the output of its own fresh agent is a matter of the Independent session's record.
- **Limits that stay open:** those of the correction round above (no real run of 30 worlds, result 3 not verified in its full scope, no end-to-end rehearsal at real size, C not done). The validator chain is locked for this platform only (cp314, win_amd64).
- **Open:** the author's final acceptance of B. Not authorised: C, any run, a commit, a push, and the freeze, salt or certificate.

### The acceptance and the commit of B (2026-12-22)

- **The author's acceptance:** "B'yi kabul ediyorum, 20 dosyalık tek yerel commit'i onaylıyorum" (I accept B, and I approve the single local commit of 20 files).
- **The commit:** `c793b114e881b12e05132130becdab65b1933170`, parent `e26689d2433f29ef513cb290c6d6043d58ccff81`: 20 files (11 new, 9 changed), the 19 files of B and this file. Not pushed.
- **Checks before it, all held:** exactly the 20 approved files staged, all of mode 100644; every staged blob equal to its working file; no sealed file and no file of `run/` staged; the 517 frozen entries unchanged; `git diff --cached --check` clean. The 19 files of B were byte-identical to those of the full run of 2,908 tests. This file differed from that run by the 13 lines of the verification record only; the 8 modules that read it had passed on its final text.
- **After it:** a clean working tree, and every committed blob equal to its file.

### The writing of the run package (2026-12-22)

- **The point.** `package.write_package` (part 3a) wrote the files in path order and the manifest last. The designer stopped the writing midway, with the production function on synthetic files outside the repository. `REPORT.txt` and `RESULTS.json` stayed readable, and no manifest and no hash existed, although §8 step 12 asks for the manifest hash of a failed attempt. A keyboard interruption during the writing left no failure event. `report` refused such a package already. It is not a defect of B.
- **Where it came from.** An external model reviewed public v0.5 material as an adversarial reviewer (the author's arrangement of 2026-12-22; requested model `gpt-6.3-astra` through the Codex CLI, whose record does not name the answering model). One of its v0.5 findings led to the same question here. No v0.6 content was sent to it. The designer reproduced the point before putting it to the author.
- **The author's decision:** (a): the text and a small change of the code, before C.
- **The author's approval of the text (2026-12-22):** with the designer's four completions: `report` requires `written`; the Independent session records an incomplete package in its own folder; the writing of a complete run stops when the log cannot take `package_started`; a result of an incomplete package that became known is disclosed in the next version.
- **The text:** §8 steps 11 and 12 ("Writing the run package") and A56.
- **The code.** A new coder changed `audit/v06/confirm/package.py`, `run_v06.py` and `runlog.py`, added `tests/test_v06_confirm_package_write.py` (20 tests) and adapted one helper line of `tests/test_v06_confirm_run.py` (a spy that passes a new keyword on). No other file changed; the 517 frozen entries, A's two files, `report.py` and the register are the same.
- **The designer's verification.**
  - A probe written from the text before the code was seen: 499 checks, all held. It stops the writing at every file, with an `OSError`, a `KeyboardInterrupt` and a `MemoryError`, with and without a half-written file, and covers the log failures, the interruptions while the package is built and before `written`, and `report`.
  - Mutants: the coder's 22 and the designer's 8 were all caught by the new test module.
  - The coder compared the old modules (commit `c793b11`) with the new ones on the same fixtures: the bytes of every file, the manifest hash, the printed lines and the exit status are identical for a complete and for a failure package; the values are pinned in the tests.
  - The full test run: 2026-12-22T05:19:57Z to 05:31:26Z, six parallel copies of the working tree (sealed files as empty placeholders): 2928 tests, the number that `discover` counts (2908 before, and the 20 new ones), none failed, 5 skipped. The tested code and tests are byte-identical to the working tree.
- **Two corrections of the text after the code (to be approved with the commit).** The approved text said that the receipt helper refuses an incomplete package. It does so only for a missing or changed file, since it does not read the log; the sentence now says what the Independent session does instead. The definition of a complete writing now names the case of a failure package whose `package_started` could not be logged.
- **Properties to know.**
  - If the log cannot take `written`, the package counts as incomplete: `test` prints nothing and ends with status 8, also for a failure package.
  - An interruption inside the logging of `written`, after the line is on the disk, leaves both `written` and `failure` in the log. By the definition the package is complete, and `report` accepts it.
  - A keyboard interruption in the few statements between the guarded blocks, or a second one while a failure is being logged, can still leave the command without a `failure` event. The missing `written` shows it.
  - Whether the synced manifest survives a real power failure was not tested.
- **A deviation of the coder.** One command without `-B` left eight bytecode files under `audit/v06/`, six of them new (155 in all, 149 before). They are ignored by git and were not removed; the last N2 cleaning (§8 step 10.5) covers them.

### The commit of the package writing (2026-12-22, recorded afterwards)

- **The author's approval:** "6 dosyalık commit'i, dört metin önerini ve küçük düzeltmeleri onaylıyorum" (I approve the commit of 6 files, your four text proposals and the small corrections). It includes the two corrections of the approved text named above.
- **The commit:** `7a43e4c65e31bb28087126c5bc1dc7b8ef86fc26`, parent `c793b114e881b12e05132130becdab65b1933170`: 6 files (1 new, 5 changed). Not pushed.
- **Checks before it, all held:** exactly the 6 approved files staged, all of mode 100644; every staged blob equal to its working file; the 5 code and test files byte-identical to those of the full run of 2,928 tests, and this file to the text of the 399 tests; the 517 frozen entries unchanged; `git diff --cached --check` clean. **After it:** a clean working tree.

### Four changes of the interpretation texts, V1 to V4 (2026-12-22)

- **What they are.** Changes of what the texts say. H1's statistic, threshold, N, eligibility and verdict rule, the arms, the gate, `RESULTS.json`, `F3_INPUTS/` and A's two files do not change. No result of v0.6 was known to anyone.
- **Where they came from.** An external model (requested `gpt-6.3-astra`, the arrangement recorded above) reviewed the chain from the theory to the published sentences of v0.5. The designer mapped its findings to v0.6 and put V1 to V3 to the author. The author then asked for that model's view without the designer's recommendations. For this, excerpts of this file (§1, §2, §3.1, §3.3, §4, §5) were sent to it, with the author's permission; it was the first text of this file that it saw. Shortly before, it had reviewed the draft plan of v0.7, which names v0.6's score and components, the condition that v0.6 is finished first, and the running time of the counting tool on 100 worlds; it holds no result. Its answer proposed the table of V1 and found V4.
- **V1, the highest scores.** A macro-AUC above 0.50 does not exclude errors among the highest-scored claims (30 lowest and 10 highest of 100 claims wrong: AUC 0.75). The scope text of §1 says so, and §3.3 defines a small descriptive analysis before the run, computed after it.
- **V2, the meaning of A-7(b).** The author's definition of 2026-11-30 has two parts, and this file did not say that H1 tests the first. §1 quotes it, and the expected-result text of §2 names both parts. "Answered in v0.2–v0.4" for reading (a) now states the three outcomes. Neither the designer's question to the author nor the material sent to the external model had mentioned this definition; the designer found it while checking the answer.
- **V3, the estimator.** S-12 also reacts to two directly opposing reports without any rule. §2 holds the counts, §3.1 describes it, and the limitations block says that v0.6 does not separate the two kinds of conflict. The estimator does not change.
- **V4, "rejection of H1".** The report would have printed "H1 is supported" next to "rejection of H1 may be expected". H1 is the claim, so the second phrase said the opposite of what it meant. The author's text of 2026-11-30 was right ("H0 rejected"); the phrase came in with the text of 2026-12-01. The printed texts now say "supported" or "H0 rejected", also in the H1 × T-2 table and in the limitations block; §3.2 explains the shorthand that stays elsewhere.
- **Small corrections.** §2 said that the architecture orders correctness "for any assignment of degrees to sources". On toy data (the maximum over the reporters, eight sources) the reversed assignment gave an AUC of 0.31 to 0.47, so the text now says what the review showed. In §5, I-3 named T-2-L as if it isolated the 0.50 floor. The limitations block called the whole T-2 analysis in-sample, although the cross-fitted T-2 exists.
- **Not followed.** The external model also proposed to drop "a meaningful finding" from the sentence for an unsupported H1. The designer advised against it and the author did not change it: at the smallest effect of the design (AUC 0.556) the simulated power at N = 30 was 1.000 (Wilson lower bound 0.9986), and the text already says that non-rejection alone does not show absence.
- **The scope of the code:** `audit/v06/confirm/report.py` and `audit/v06/confirm/t2.py` (texts only), and the tests that compare them with this file: `tests/test_v06_confirm_report.py`, `tests/test_v06_confirm_t2.py`, `tests/test_v06_confirm_further.py`.
- **The code of V1 to V4.** A new coder changed the five files named above and no other. In `report.py` and `t2.py` only strings changed. One heading that this file does not hold changed as well, for the reason given for the limitations block: "T-2 (secondary, in-sample, descriptive; never merged with H1)" is now "T-2 (secondary, descriptive; never merged with H1)". The console line of `gate/certify.py` that counts "H1 rejected" keeps the shorthand of §3.2.
- **The tests.** Five new ones: the order of the printed paragraphs is that of this file; the H1 × T-2 table of this file has exactly the four rows of the code; each of the four combinations marks its own row; no complete report of outcomes 2, 3 and 4 speaks of H1 as rejected, and the search finds the old sentences. One existing assertion was narrowed: a report of outcome 2 must not name T-2-L, except in the limitations block, which now does.
- **The designer's verification.** Ten reports of all outcomes with a printed scope or reading table were printed from hand-made fixtures with the code of `7a43e4c` and with the new code. They differ only in the approved lines, and every changed line stands in this file word by word, except the heading named above. The syntax trees of the two modules are equal apart from strings. The coder's eight mutants were all caught.
- **The full test run:** 2026-12-22T06:12:31Z to 2026-12-22T06:23:43Z, six parallel copies of the working tree (sealed files as empty placeholders): 2933 tests, the number that `discover` counts (2928 before, and the 5 new ones), none failed, 5 skipped. The working tree also held the corrections of four public documents (`README.md`, `LIMITATIONS.md`, `REPORT_v0.4.md`, `REPORT_v0.5.md`), which the author approved separately and which are not part of this change; no test reads them. This record was added after the run.

### Part 3c-2, C: the plan and the author's decisions (2026-12-22)

- **C1 (a):** two rehearsals with two fresh agents. **C2 (a):** a disagreement means that the rehearsal is not successful, also when the agent erred; a new one needs the author's decision. **C3 (a):** after a later change of the code the packages are produced again, and the rehearsal stands only if the frozen material is unchanged and the outputs are byte-identical.
- **The order:** the writing of the run package first (above); then the driver and its tests, committed before any agent starts; the production; the agents; the comparison; the narrow Independent review (K4); the author's acceptance of part 3c-2.
- **The commits before this text:** `1e793041cd8ec699fe196be4d2898cee1ede4ecb` (V1 to V4, 6 files, parent `7a43e4c`) and `fdc6127dfa092329af423b3a960ee0b67bc4cb54` (the corrections of `README.md`, `LIMITATIONS.md`, `REPORT_v0.4.md` and `REPORT_v0.5.md`, 4 files, parent `1e79304`), both approved with "İki yerel commit'i onaylıyorum" (I approve the two local commits). Before them the tree held exactly the ten approved files, equal to the tested copy; every staged blob equalled its file; the 517 frozen entries were unchanged. After them the tree was clean. The 52 modules that name this file ran on its committed text: 1504 tests, none failed, 5 skipped. Not pushed.
- **Separate approvals:** the driver's code, the production of the data, and the start of the agents.
- **The approval of the text and of the driver's code (author, 2026-12-22):** "C metnini ve kodunu onaylıyorum, uyarı da girsin" (I approve C's text and code, and let the caution go in). It does not cover the production of the data, the start of the agents or a commit.
- **A sentence made exact after the approval (to be approved with the commit).** The approved text said that a read of a world's real truth stops the driver. The production validity check reads it once, for |H|. The text now says that the driver removes the truth and the reliabilities from the world right after that check, and that any later read stops the production.
- **The code.** A new coder wrote `audit/v06/prr_rehearsal.py` and `tests/test_v06_prr_c_rehearsal.py` (42 tests); no other file changed for it. The commands: `produce`, `verify`, `task` (the agent's folder) and `tamper` (the two changed values). After the designer's reading, three gaps were closed in the same round: `verify` accepted the same folder twice; it did not compare the commit and the driver of the two productions; `task` could hand the agent a text of another commit than the one that made the inputs.
- **The designer's verification.** A check written from the text and the specification before the code was seen, on a small plan (two selected worlds): the plans and the seeds are the fixed ones; the truth maps and 2,435 claim labels equal the designer's own computation; every constructed attempt has its planned status; nothing sealed is loaded; `check_inputs.py` finds nothing at that size; `compare.py` finds exactly the two changed values. The encoding context still holds the real reliabilities, as in the real run; with them shut as well, the production ran to its end, so nothing reads them after the validity check. On the real repository the command refused a changed tree and a folder inside the repository, and wrote nothing. The coder's 30 mutants were all caught (the first 23 before the three gaps were closed).
- **Not done:** the two rehearsals were not produced. Whether they meet the conditions of §9, and how long a production takes, is known only then. What this file must not tell the agent (the constructed attempts, the function, the expected results) is added here after the rehearsal.

### A caution with the probability of T-2-S (2026-12-22)

- The corrections of `REPORT_v0.5.md` (its §10, C2) say that the probability 0.0158 is not a randomization test. The report of v0.6 prints a probability by the same formula, (H_w + 1)/21, without saying so. The author approved one sentence (quoted above): §3.3, item 2, and one more line in the report. No number changes.
- The code: one constant and one line in `audit/v06/confirm/report.py`, one test in `tests/test_v06_confirm_further.py`. Printed with the old and the new code, the ten fixture reports of the round before differ in this line only, directly after the probability.
- **The full test run** for this and for the driver of C: 2026-12-22T07:21:28Z to 2026-12-22T07:33:02Z, six parallel copies of the working tree (sealed files as empty placeholders): 2976 tests, the number that `discover` counts (2933 before; 42 of the driver and 1 of this line are new), none failed, 5 skipped. The records above were added after it.

### The commit of C's driver (2026-12-22, recorded afterwards)

- **The author's approval:** "Commit'i ve prova verisinin üretilmesini onaylıyorum" (I approve the commit and the production of the rehearsal data). It includes the sentence made exact after the approval of the text.
- **The commit:** `f38d550e5a3f36d7e97f2caf02ee544f4df81b65`, parent `fdc6127dfa092329af423b3a960ee0b67bc4cb54`: 5 files (2 new, 3 changed). Not pushed. After it the tree was clean and the 517 frozen entries were unchanged.

### Part 3c-2, C: the two rehearsals (2026-12-22)

- **The production.** Each package was produced twice from `f38d550`, in four processes at the same time. Both pairs are byte-identical, and every planned status occurred. The large one took 1,329 and 1,327 seconds, the small one 540 and 542.
- **The author's approval of the agents:** "Mesajı ve ajanların başlatılmasını onaylıyorum; Astra provadan sonra aynı hesabı bağımsız yapsın" (I approve the message and the start of the agents; let Astra make the same computation independently after the rehearsal).
- **The agents.** Two new opus agents of the Independent session, one after the other: `a642eede3cf25c007` (the small rehearsal) and `a0df3fb16e9df0f6b` (the large one). Each got the approved message word for word. A plug-in of the machine added its general tool text to it, which names a search in earlier sessions; it holds nothing of the project, and neither agent used it.
- **The result: both rehearsals are successful by the six conditions of §9.**
  - `check_inputs.py`, run by the Independent session: no failure and no forbidden field in either.
  - The first agent's result validates in both, and `compare.py` finds no disagreement. A second comparison of the designer over every value: all 74,634 of the small one are equal; of the 151,490 of the large one only p differs, by about 1e-15 (tolerance 1e-12, P1).
  - Every check in the agents' `INPUT_CHECKS.json` is true. On the changed copies `compare.py` finds exactly the two changed values.
  - The transcripts: both agents read only their task folder and used only the standard library.
- **A deviation without effect.** Section 1 of the instructions lists the allowed modules. The agents also used three standard modules that it does not list: `glob` in a first look at the inputs, and `re` and `sys` in the large rehearsal's program.
- **What it does not show** is in §9. No value of these packages is a result of Tesaron.

### An independent recomputation by another model family (2026-12-22)

- **What it is.** Separate evidence, not a condition of C. The external model named above (requested `gpt-6.3-astra`) got the instructions, the schema and §3, §4 and §6.1 of this file, but no data, no result and no code. It cannot run anything; it returned one program and a list of doubtful places. The rule for differences was written before its answer was opened.
- **The result.** The program was read and then run here unchanged on both inputs. `compare.py` finds no disagreement; every value is equal except p of the large one, again by about 1e-15.
- **What it shows.** The instructions are enough for a model of another family to reach the same numbers. They were written on the designer's side, so it does not show that they ask for the right thing.
- **Its list has 46 points.** Two are errors of our texts, and neither changes a number:
  - §3.1 said that an R4 inference needs both premise atoms in the fold. That holds for reported premises only. In the 188 evaluation passes of the two rehearsals, 6,929 of the 8,367 R4 instances have a premise atom outside the fold, and 5,104 of the 43,578 claims need such an instance (counted without labels). The code and the instructions were right; the sentence is corrected (author's approval with this record).
  - Section 4 of `INSTRUCTIONS_F3.md` refers to section 7.2 for p; it is section 8.2, which defines p. The file is unchanged: a change would repeat both rehearsals (C3). Whether to correct it, together with the list of modules, is decided after K4.
  - The other points concern inputs that break the format or that the generator does not produce, or places where the text fixes one reading and the model chose it.
- **C3.** The correction of §3.1 is a change of wording. No rule that the instructions use changes, so the rehearsals stand.

### Part C accepted, and the commit of its record (2026-12-22, recorded afterwards)

- **The author:** "C'yi kabul ediyorum, PREREG kaydını ve commit'ini onaylıyorum, talimat K4'ten sonra" (I accept C, I approve the PREREG record and its commit, the instructions after K4).
- **The commit:** `c4e5c9ee6e0fcbcd54638ff0a3682a7151924eb4`, parent `f38d550`: this file only. Not pushed. The 60 modules that name this file ran on its text: 1819 tests, none failed, 5 skipped.

### K4: the narrow independent review of part 3c-2 (2026-12-22)

- **The approval:** "K4'ün görev metnini ve başlatılmasını onaylıyorum" (I approve the task text of K4 and its start).
- **The task.** One new opus agent of the Independent session (`a57032f4dfa13b6c7`), with the eight areas of K4, a copy of the needed files of `c4e5c9e`, and the rehearsals' packages, outputs, transcripts and reports. Two passages of this section were left out of its copy, because they name flaws that another reviewer had found; the task text said so. It first wrote its own program for two worlds from §3, §4 and `SPEC_v0.5.md`, before it opened the instructions; the transcript shows this order.
- **Its verdict: accept with repairs.** No blocking finding, 3 major, 6 minor, 8 notes. Its own program, extended to every field, gives every value of both result files except p, which differs by about 1e-15.
- **The major findings,** all reproduced by the designer:
  - **F-1:** near t = 0 the run's p is wrong by more than the tolerance (5.8e-12 at t = 8.98e-6). An exact PRR would then withdraw a correct verdict. If the true effect were zero, the chance would be about 2 in 10,000. The designer added that the instructions' own example formula has the same error.
  - **F-2:** the block lists did not follow the rule of dependency: `outcome` withdrew everything, the lists of `h1` were incomplete, and in outcome 2 the script and the text disagreed.
  - **F-3:** a disagreement of the resolution agent in a field where the first agent agrees with the run was not reported.
- **The minor findings and the notes** are repaired in the same round or listed in §9 as not shown. Of the two flaws left out of its copy, it found the narrow list of modules and not the wrong section number. It is no proof that no error of wording is left.

### An external opinion on K4's findings (2026-12-22)

- **The author asked for it:** "Astra'nın görüşünü al ve değerlendir" (get Astra's opinion and assess it). The external model (requested `gpt-6.3-astra`) got the findings, the texts and the three scripts, but neither the reviewer's repairs nor the designer's recommendations. It cannot run code.
- **It came to the same three courses** and added the demand that the way to settle an objection be fixed in advance. It corrected the designer's block list in two places: `df` feeds p only, and nothing is computed from `outcome`.
- **It gave eleven further examples; the designer ran all of them.** Nine show real defects that K4 and the designer had missed: a report about other inputs could withdraw a correct verdict; an empty report passed as a complete input check; with a missing bootstrap file no valid result could be written; an agent's check record was not tied to its own result; a run file that is not a result document led to a confirmed disagreement without a withdrawal; other forms of a right number passed the schema; both sides could agree on a contradiction; the field check did not look at a rule's id; the checker stopped on malformed values. All are in the repair round.
- **Not followed:** its example of a list whose length the second agent confirms while an element differs (by the approved rule the field is the list, and the second agent does not agree with the run on it); its split of block 5 (the bound is printed in the verdict sentence only); its grade "blocking" for three of the examples (they need a wrong file by hand or a damaged package).

### The decisions after K4 (author, 2026-12-22)

- "Üçünde de (a), durma kuralını da onaylıyorum, düzeltme metnini hazırla" (all three (a), I also approve the stop rule, prepare the correction text).
  - **1 (a):** one repair round for all findings, and both rehearsals repeated with new agents.
  - **2 (a):** a withdrawal follows the computational dependency everywhere. This changes the approved sentence about outcome 2: an error after the selection no longer withdraws the outcome sentence and the counts.
  - **3 (a):** an objection of the second agent withdraws nothing by itself; it is settled by the rule of §6.1, and the report is not final while one is open.
  - **The stop rule** of §9.
- **The strongest objection on record (the external model's):** an error in one value can be a sign of a general fault of the software, and then a withdrawal by dependency alone is too narrow. The validity rules and the in-run controls are the answer to such a fault, not the withdrawal list.

### The repair round: text and code (2026-12-22)

- **Approvals (author).** "Düzeltme metnini ve kodlamayı onaylıyorum" (I approve the correction text and the coding). "(a)'yı ve iki cümleyi onaylıyorum, kodlama sürsün" ((a) and the two sentences: the first change of the driver). "(a), metni, şemayı ve sürücüdeki sadeleştirmeyi onaylıyorum, kodlama tamamlansın" ((a), the text, the schema and the reduction in the driver).
- **Added by the designer after the first approval,** while the specification was written, and shown to the author before the commit: "With no complete PRR, or one about other inputs, only the hash is judged"; "an absent `RUN.json` also gets a failed entry in `fields`" (§9).
- **The coder stopped twice** at a file outside the list, `audit/v06/prr_rehearsal.py`, both times rightly; the designer had missed both conflicts. In outcome 2 the value of class H1 that the changed copy altered had become descriptive (2 (a)). And the driver wrote a changed fraction without reducing it, so that the new rule of forms refused the copy. Two small changes of the driver followed. Its function, attempts, seeds and plans are unchanged.
- **The external model, asked by the author on the second conflict** (the text of the rules, the two scripts, the schema and the part of the driver that changes the copy; no function, no data). It chose the reduction, which the designer had chosen and not told. Its examples were run on the packages of the two rehearsals. Four showed that the new code or schema did not meet the approved text: an objection to the length of a list was lost if the PRR differed inside the list; in outcome 2 the fold number of a selected world still withdrew the outcome sentence; a report without its entry for `BOOTSTRAP.json` was read as an absent file; an agent's record about other inputs could confirm a failure. A fifth concerned the text: the two planted disagreements of condition 5 fell under the rule for a real one. All five are repaired.
  - **Not followed:** its grade "blocking" for the first and the third (they need a rare coincidence or a report altered by hand); a gap of 2·10⁻²⁹ between the double 1e-12 and the exact 10⁻¹².
  - **Recorded as a limitation (§9):** an error that the run and the agent share passes if it breaks none of the listed identities.
- **The designer's check.** Every change of the code was read. A program written from the text before the code was seen holds the examples of K4 and of the external model and the changed copies of both plans, on the packages of 2026-12-22: 105 checks, all as expected. The checker's reports on the two sound packages equal the old ones except for the format name and the new statement `bootstrap_present`. Both comparisons stay without a disagreement and without a contradiction. The coder's 43 mutants were all caught.
- **Tests.** The full run on the final code, in six separate copies: 3,046 tests, none failed, 6 skipped (one more than before: a test that needs the right to create a link). This record was added after that run; the modules that name this file were run again with it before the commit. The earlier run on the first version of this code had one failure, the test of the driver that the second conflict explains (3,034 tests). No other earlier expectation changed except those that follow from the approved rules.
- **Not done yet, each with the author's approval:** the two packages again, the two rehearsals with new agents, the check of the changed places.

### The commit of the repair round (2026-12-22, recorded afterwards)

- **The author's approval:** "Önerilerine katılıyorum" (I agree with your proposals), to the record above, the two short additions and one local commit of 13 files.
- **The commit:** `68336cfb3a7669c33e25d8e96ce645261b8ef41a`, parent `c4e5c9ee6e0fcbcd54638ff0a3682a7151924eb4`: 13 files. Not pushed. Before it the 60 modules that name this file ran again with the record: 1,867 tests, none failed, 5 skipped. After it the tree was clean and the 517 frozen entries were unchanged.

### Part 3c-2, C: both rehearsals again after the repair round (2026-12-22)

- **The author's approval:** "Paketlerin üretimini ve iki prova ajanını zincir olarak onaylıyorum" (I approve the production of the packages and the two rehearsal agents as a chain). They were repeated because the material had changed (C3), not because of a result.
- **The production** from `68336cf`: each package twice, both pairs byte-identical. Against the first production the inputs are the same. The one changed result is `h1.p` of the large package, by 8·10⁻¹⁶: the repaired formula.
- **The agents:** two new opus agents of the Independent session, first `a9a7280e55242e046` (the small rehearsal), then `a1207c7325f4f13d0` (the large one).
- **The result: both are successful by the six conditions of §9.** All 74,634 values of the small one and all 151,490 of the large one are equal, p bit for bit. The input checks (83 and 158) all pass, on the tool's side and on the agents'. On the changed copies `compare.py` lists exactly the two changed values and the one contradiction that follows from them.
- **A deviation without effect:** the agent of the large rehearsal used the standard module `copy`, which section 1 of the instructions did not list, in a test script only.
- **An error of the designer:** the first script that compared the small rehearsal had two slips of writing. It was repaired and run again; its first output is kept.

### The check of the changed places (2026-12-22)

- **The author's approval:** "Dar denetimin görev metnini ve başlatılmasını onaylıyorum" (I approve the task text of the narrow check and its start).
- **The task:** one new opus agent of the Independent session (`a0472d12029182079`), with the diff of the repair round, the texts, the code, the tests and both rehearsals. The passages of this section that name flaws found by others were left out of its copy, and the task said so. It wrote its own list of expectations before it opened the code.
- **Its verdict: accept with repairs.** One finding of class A (a wrong number passes or a right one is withdrawn), two of class B (the same, but only with wrong files), eight of class C. It found no path on which a wrong number passes unnoticed. p, the critical value, the block lists and the refusals are as the text demands, and both rehearsals meet the six conditions.
- **A-1.** The first agent has a list of another length (for example one selected world too few). The second agent has the run's length and errs in one unrelated descriptive value inside the list. The script compared the whole list, said "confirmed" and withdrew every block and a right verdict.
- **B-1, B-2.** An agent whose copy of the inputs lacks a file, or that worked on other inputs, was read as evidence about the run.
- **C.** A wrong section number that was left in the instructions (7.3 for 8.3); an error in the first agent's own list of attempts made a sound input report unusable; an error of form of the second agent counted as a confirmation; two gaps in the printed notices; the list of modules, which again was not followed; a hash that was taken and not used; an attempt file that is listed but absent.
- **The designer reproduced** A-1, B-1, B-2 and every finding of class C that concerns the code. All references to sections in the instructions were read: 7.3 was the only wrong one.
- **The designer's mistake.** The external model had shown the core of A-1 in its opinion on K4 (above, "Not followed": the list whose length the second agent confirms). The designer rejected it because the behaviour matched the approved rule. The rule itself was at fault. The author: "Onaylı kurallarda mutlaka hatalar yapmışızdır. Bu konuda çok katı olmana gerek yok" (we have certainly made mistakes in approved rules; you need not be very strict about this).
- **The findings of the external model that were not followed were read again.** One more is taken: the tolerance of p is now the exact 10⁻¹², as P1 says. Two stay as they are:
  - its split of block 5: the bound is printed in the verdict sentence only, and it stays in `RESULTS.json` if that sentence is withdrawn;
  - the phrase "a meaningful finding" for an unsupported H1 (V1 to V4, above).

### The last repairs (2026-12-22)

- **The author's approval:** "(a), son onarımın metnini ve kodlamasını onaylıyorum" ((a), I approve the text and the coding of the last repairs). Not chosen: (b), to record the findings as limitations.
- **Added by the designer after the approval,** shown to the author before the commit: `h1.crit` is the one double that is not written as its `repr`; a missing field is judged by its type too (§9); which strings are put right in the second agent's result (§9: those that read as a number, a zero such as "0/5" included); the exact tolerance of p in the code.
- **A second mistake of the designer, found before the commit.** The first version of that addition put a result right only if the schema accepted it. A right zero written "0/5", which the schema refuses, would then have confirmed the first agent's error and withdrawn a right verdict. The approved wording was wider, and the text follows it again.
- **The code.** A new coder changed `compare.py`, `check_inputs.py` and their two test files, and no other file; `tests/test_v06_prr_c_rehearsal.py` did not have to change. Beside the approved rules it closed three small gaps of the tools: a position was read through a text as if it were a list; a very long name in a manifest would have stopped the checker; a fraction written with a decimal exponent above 10,000 is not read, because it would never end. The report's format is now "tesaron-v0.6-prr-compare-4". The checker's report on a sound folder is unchanged.
- **Expectations of earlier tests that changed,** each because the text changed: a difference inside a list whose length only was disputed is now an objection; without a complete PRR a report must be complete too; "2/4" and "0/5" no longer make the second agent's result unusable.
- **The designer's check.** Every change was read. Programs written from the text before the code was seen: the 105 checks of the repair round again, 30 more for these repairs, and 799 random pairs of damaged results on the two packages; all as expected. The random test of the suite computes its expectation by a walk of its own. The coder's 47 mutants were all caught.
- **Tests.** The full run on the final code, in six separate copies: 2026-12-22T20:21:59Z to 2026-12-22T20:39:23Z, 3,068 tests, the number that `discover` counts (3,046 before), none failed, 6 skipped. This record was added after that run; the modules that name this file were run again with it before the commit.
- **Known and kept.** If the second agent gives no usable result at all, the first agent's disagreement counts as confirmed (§6.1, the author's decision of 2026-12-22 and the rule of v0.5). This can withdraw a right number. It is a convention on the cautious side: the report then says less, never something wrong.
- **Not done yet, each with the author's approval:** the commit, the two packages again, the two rehearsals with new agents, the confirmation by the reviewer for its own findings.

### The commit of the last repairs (2026-12-23, recorded afterwards)

- **The author's approval:** "Commit'i, paketlerin üretimini ve iki provayı zincir olarak onaylıyorum" (I approve the commit, the production of the packages and the two rehearsals as a chain).
- **The commit:** `897054e994107f5b8a8948fa890df688a14e2f24`, parent `68336cfb3a7669c33e25d8e96ce645261b8ef41a`: 6 files. Not pushed. After it the tree was clean and the 517 frozen entries were unchanged.
- **The modules that name this file, with the record:** 60 modules, 1,887 tests, 5 skipped, 1 failed. The failed test changes `OMP_NUM_THREADS` and expects the change to be noticed; the designer had set that very variable to 1 for this run, to limit the load of the machine. Without the setting the whole module (124 tests, 2 skipped) passed. The author was told before the approval. No thread variable is set in later runs or productions: a run records its environment.

### Part 3c-2, C: both rehearsals again after the last repairs (2026-12-23)

- **Why:** the instructions, `compare.py` and `check_inputs.py` had changed (C3), not because of a result.
- **The production** from `897054e`, two processes at a time: each package twice, both pairs byte-identical. The inputs and `RESULTS.json` of both packages, and their run manifests, are the same as in the second production.
- **The agents:** two new opus agents of the Independent session, first `a0827139a6c92a029` (the small rehearsal), then `aa6e491b8ffbdcfa2` (the large one). The new rule of §6.1 was followed: the Independent session compared the agent's inputs with the run's before the agent started and after it had finished, each time without a difference.
- **The result: both are successful by the six conditions of §9.** All 74,634 values of the small one and all 151,490 of the large one are equal, p included; no disagreement, no objection. The input checks (83 and 158) all pass, on the tool's side and on the agents'. On the changed copies `compare.py` lists exactly the two changed values, and refuses the copy under the hash of the run manifest.
- **The transcripts:** both agents read only their task folder (of this file sections 3, 4 and 6 up to 6.3) and imported only allowed modules of the standard library. Neither found anything unclear in the instructions.

### The reviewer's confirmation (2026-12-23)

- **The author's approval of the task:** "Denetçinin teyit görevini ve başlatılmasını onaylıyorum" (I approve the reviewer's confirmation task and its start). The author left it to the designer whether to use the external model for it; the designer kept the reviewer, because the task is to run the reviewer's own examples and the external model cannot run code.
- **An exception to the station's rule.** The Independent session starts a fresh agent for every task and never reuses one. It stopped at this request, because §9 gives the confirmation to the reviewer of the narrow check. The designer had not named that rule when asking for the approval. The author allowed it in that session, for this task only: "Evet, bu seferlik" (yes, this one time).
- **The task:** the reviewer `a0472d12029182079`, resumed, with its own report and programs, the files before and after, the diff and the new packages. What the designer and the external model say about its findings was left out of its copy of this section, and the task said so. It wrote its list of expectations before it opened the new code.
- **Its answer: all 11 findings are closed.** Eight are repaired, three in another way than it had proposed. No way was found in which a wrong number passes: 1,915 random pairs of damaged results and 588 runs with an error of the run itself, no violation.
- **Three new findings of class C:** N-1, notice 6 said "where the first agrees with the run" also where the first agent has no value; N-2, "checks every file of its `inputs/`" could be read so that a lost file is missed; N-3, a right zero written "-0.0" by the second agent is not put right, so that the first agent's error stands.

### An external opinion before the acceptance, and the closing by the procedure (2026-12-23)

- **The request:** "Bu konuda Astra'nın görüşünü al" (get Astra's opinion on this). Requested `gpt-6.3-astra`, effort high; one call, no tool use, no warning. The event stream does not name the answering model. The designer's proposal (N-3 as a known gap, then the acceptance) and the reviewer's grades were withheld, and the brief said so.
- **Its opinion: withhold the acceptance and repair once more.** The designer ran its examples with the real tools on copies of the packages; all behaved as it had said. The main ones:
  - a second agent that writes the critical value as a decimal gives no result, and a right verdict is withdrawn. The same holds for "-0.0" in p, which some ways of computing a very small tail give. The designer had said that "-0.0" needs a t of exactly 0; this was wrong;
  - the presence of `BOOTSTRAP.json` was judged from the first report alone; and with two agents that differ on the need for it the script ended with exit status 0;
  - the check for forbidden content came after the agent; the final record after the settlement of objections was not defined;
  - in outcome 2 the list `worlds` can withdraw the outcome sentence.
- **Not followed:** the grade "blocking" for a count such as 29.0000000000000001 and for the undecided need, since no number of the report is wrong there; and one more separate review before the acceptance, since §8 step 6 follows.
- **The author's course.** First "(a), son turun metnini hazırla" ((a), one last round of code); then, before any text was written: "a dedim ama içime pek sindiğini söyleyemem doğrusu" (I said (a), but I cannot say that I am at ease with it). The designer then offered (c): the code stays closed and the procedure closes the gaps. The author: "Önce sına duruma göre c konusunda karar verelim" (test it first, then we decide on (c)).
- **The test of (c),** with eight criteria written before it, on the unchanged tools: no false alarm on the six results of the rehearsal agents; 13 errors of form and a missing field all found; no number of another file in the messages; the corrected file gives the right result; the rule of the final record gives the results written down before. One criterion failed as written: for an error inside `h1` the message names only the object. Hence up to three corrections instead of one. The test also found an error in the designer's rule for the two reports, which is corrected.
- **A trial with one new agent** ("küçük ajan denemesini onaylıyorum", I approve the small agent trial): `a54e6718b8dc30599` got a right synthetic file with five errors of form, of which the list showed only two lines. After one round the file passed the check and was equal to the right file in every field and type. Four criteria had been written before; all held. It does not show that an agent corrects a file that it wrote itself.
- **The rehearsals stand (C3).** The instructions, the schema, `compare.py`, `check_inputs.py` and the lock are unchanged. The new rules concern what the Independent session does and what the report prints; the agent's computation uses none of them. The format round was no part of the six rehearsals, whose results all had the right form.
- **The author's approval and the acceptance of part 3c-2 (2026-12-23):** "Metni, kaydı ve commit'ini onaylıyorum, 3c-2'yi kabul ediyorum" (I approve the text, the record and its commit, and I accept 3c-2). It covers one local commit of this file.
- **What the acceptance does not cover** is listed in §9, C, "What it does not show", and in the known gaps of the closing rules. Open: the steps of §8 from 5 on, each with its own approval.

### The commit of the closing of part 3c-2 (2026-12-23, recorded afterwards)

- **The commit:** `71557083cd2f3087e6c665ce6a12079d48f6aeea`, parent `897054e994107f5b8a8948fa890df688a14e2f24`: this file only. Not pushed. Before it the 60 modules that name this file ran on its text: 1,887 tests, none failed, 5 skipped. After it the tree was clean and the 517 frozen entries were unchanged.

### The smoke test (§8 step 5, 2026-12-23)

- **The author's approval:** "Smoke testi onaylıyorum" (I approve the smoke test).
- **The run:** `run_v06 dev --n 4` on `7155708`, once, 11:32:23Z to 11:33:34Z, with the criteria written before it. Exit status 0. Four valid worlds in four draws; F1, F2, F3 and F4 pass in all four; no violation of the score invariant; OC, OR and D not empty in all four folds of all four worlds; 8.8 to 25.5 seconds for a world, beside two processes of other work. The document passed the allowlist and holds no key of a result. The repository, `run/` and `run_dev/` were unchanged.
- **A difference between the text and the mode.** Step 5 also named the eligibility status and the definedness of every analysis. A mode without labels cannot show them, and A57 never said that it does. The author: "Aslında b'ye daha yakınım ama güvenilirlik daha önemli. Bu yüzden metni düzeltmeyi seçiyorum" (I am actually closer to (b), but reliability matters more; so I choose to correct the text). (b) was a path with synthetic labels in the development mode; it would have opened the code and weakened the rule that this mode has no path to labels.
- By step 6 the smoke test is run again after the repairs of the blind review.

### The plan of the final blind review (§8 step 6, 2026-12-23)

- **The author's approval:** "Paketi, commit'i ve üç incelemenin başlatılmasını zincir olarak onaylıyorum" (I approve the package, the commit and the start of the three reviews as a chain).
- **Two new agents of the Independent session,** with separate scopes, because text and code are too large for one: A, from the question to the printed sentence (sections 1 to 5 and 7); B, the run, the gate, the freeze and the recomputation (sections 6, 8 and 9). Neither knows of the other's results.
- **The external model** (one call, text only) as an additional reader of sections 1 to 5 and 7 with the code of the verdict. It does not stand for this review.
- **Their copies:** the commit of this record, without the four sealed files. This section and Appendix A.8 and A.10 to A.16 lie apart, because they name findings of others; a reviewer opens them only after its own findings are saved, which the transcript shows.
- **Afterwards:** the designer runs the example of every finding and brings one list to the author. No repair starts without the author's approval.

### The commit of the plan of the final blind review (2026-12-23, recorded afterwards)

- **Commit** `fb07b4abca618c5bf4d20530734f16f5f252d1dc`, local, parent `71557083cd2f3087e6c665ce6a12079d48f6aeea`, only this file. The 60 test modules that name this file ran before it in separate copies: 1,887 tests, none failed, 5 skipped. No push.

### The final blind review and the author's decisions (§8 step 6, 2026-12-23)

- **The reviews.** Both reviewers read the commit above. Each saved its expectations before it opened code, and its findings before it opened this section; the transcripts show it. Their folders were unchanged afterwards. Reviewer B was stopped once by a usage limit and finished as the same agent.
  - **A** (`tesaron_v06_final_A`, sections 1 to 5 and 7): "ready after the listed repairs"; 0 blocking, 5 major, 15 minor.
  - **B** (`tesaron_v06_final_B`, sections 6, 8 and 9): "ready after the listed repairs"; 0 blocking, 6 major, 12 minor.
  - **The external model** (requested `gpt-6.3-astra`, effort high; one call, text only, no tool): the narrow mathematical claim is implemented as stated, and the printed words say more than it. The event stream does not name the answering model.
  - None of the three found a path on which the code computes a wrong H1 or lets it be chosen after a result.
- **The designer's check.** The reviewers' programs for the findings used here gave the same output in a separate copy. B-01, B-02 and B-06, which B had examined without git, were confirmed with real git in temporary repositories. The numbers of the external model's examples were computed with `h1_test` and agree. At the border of the two scopes the designer compared the numbers printed in blocks 1 to 7 of the reports of both rehearsal packages with `RESULTS.json`; all agree.
- **Repaired in this text and in the code of §9:** B-01 (a file added after the freeze passed the chain check and was imported in place of a frozen module), B-02 (the freeze record could not hold the id that the status line promises, and v0.5's way made the run impossible), B-06 (three tests fail in the state in which §8 step 8 wants the whole suite), A-04 (an error of a descriptive analysis took a decided verdict away), A-01 and A-20 with the external model (the two verdict sentences), A-02, A-03, A-05, A-10 to A-12, A-15, B-03 to B-05, B-07 to B-10, B-14, B-15.
- **Settled in the text only:** A-06 to A-09, A-13 (with a new frozen script), A-14, A-16 to A-19, B-11, B-12 (its first part by the new test of the freeze path), B-13 (b), (e) and (f), B-16 to B-18.
- **Kept as known gaps (§9):** B-13 (a), (c) and (d).
- **Not followed, with the reason:**
  - B-05's stronger repair, two more streams in the gate: the statistic is checked by F5 and by the PRR.
  - The external model's finding that an invalid reference would be blocking: in these worlds the reference is the generator's own assignment of truth. The counter it asks about, contested atoms with no correct side, is defensive and 0 with real labels.
  - The external model's objection to the 5% level as a reason to change the test: its example, a law of the world values with a rejection rate of 0.37 at the boundary, is right but is not the generator's. The test stays; a sentence in the limitations names the assumption.
- **The author's decisions (2026-12-23):** "Önerilerinin hepsini onaylıyorum, onarım metnini hazırla" (I approve all your proposals, prepare the repair text).
  - **K1 (a):** an error in the further descriptive analyses withholds that section, and the verdict stands. Not chosen: to keep H2 and H3 out of the way as well, which changes the schema and repeats both rehearsals; to keep the code and only say that a descriptive error ends the run.
  - **K2 (a):** the Independent session gives the raw salt only after it has seen the digest on the public repository. This changes the order that the author had decided on 2026-12-06. Not chosen: to keep the order and name the risk.
  - **K3 (a):** both verdict sentences are narrowed. The designer had first proposed to keep the words "a meaningful finding" in the second one and changed this after the examples.
- **The approval of this text:** "Onarım metnini ve kodlamayı onaylıyorum" (2026-12-23: I approve the repair text and the coding). The author was told where the text goes beyond the approved list: the frozen script of V1, the fixed consequence for changed inputs, the three choices after `NOTES.md`, the start from the salt commit only, and the words "more often than the reverse". Not covered by this approval: the commit, the two packages, the smoke test and the check of the changed places.

### The commit of the repairs and what followed it (2026-12-23, recorded afterwards)

- **The commit:** `b6765c8cf1b11aa618352488edde5155eca84482` (parent `fb07b4a`), 47 files, local only. The coder stopped once: the reading table stood in `t2.py`, which the approved list did not name; the omission was the designer's, and the author added the file ("t2.py'nin listeye eklenmesini onaylıyorum": I approve that t2.py is added to the list).
- **The check before it:** the designer's 17 criteria, written before the code was seen, with real git and own cases. Full run on these files: 3138 tests, none failed, 6 skipped. Two earlier full runs are not evidence: in the first, tests read the variable PYTHONPATH of the machine, and six test files were repaired; in the second, a variable that the designer had set (PYTHONIOENCODING) made three tests fail.
- **After it, with the author's approval** ("Commit'i, paketlerin üretimini ve smoke testi zincir olarak onaylıyorum": I approve the commit, the production of the packages and the smoke test as a chain): both synthetic packages were produced twice again. `RESULTS.json`, `F3_INPUTS/`, `WORLDS.json` and `ENVIRONMENT.json` are byte-identical to the earlier round, so the agents' rehearsals were not repeated (C3). The smoke test passed, `F1` to `F4` in all four worlds.

### The narrow check of the repairs (2026-12-23)

- **The task:** `tesaron_v06_final_r`, one fresh agent of the Independent session, the difference between `fb07b4a` and `b6765c8` only (author: "Dar denetimin görev metnini ve başlatılmasını onaylıyorum": I approve the task text of the narrow check and its start). The folder was unchanged afterwards. The transcript shows that the expectations were saved before the code was opened, and the findings before this section was.
- **The judgment:** accept with repairs; 2 findings of class A, 8 of class B, 6 of class C. No path that computes a wrong verdict; no wrong file, repository or commit got into a run; no test was weakened. The designer ran the programs behind the findings in a separate copy, with the same results.
- **A-1, opened by the repair of B-02:** a freeze record with a row that begins `| Freeze commit |`, as v0.3's and v0.5's had it, passed the clone check and then made every start fail after the salt was drawn.

### The external model's reading, and the end of the reviews (2026-12-23)

- **The question** (author: "Onaylayacağım ama önce Astra'nın da görüşünü al": I will approve, but first get the opinion of the external model). It received the 16 findings without the reviewer's grades and judgment, parts of the text and the code, the designer's draft as "one draft", and three ways to go on; it was told that the designer's preference was withheld. The rule for reading its answer was written before. It ran nothing; the designer ran its examples on `b6765c8`.
- **Its judgment:** repair within fixed limits, then one narrow review; no certificate in the present state. It showed no path to a wrong H1.
- **New, confirmed by running:** a salt record written with CRLF line ends passes every check of `test` here, and every fresh clone then refuses `reproduce` for good (`SALT_RECORD_HASH`). An addendum commit with one more file is refused only by `test`, after its push and the draw (a well-formed but wrong digest is noticed after the push too; this follows from the text and was not run). A `started` line that lacks only its line feed counts as a start for one function and not for another, and the next append damages the log. The receipt helper cannot be called again after a stop between its two files. The readers accept a log without `package_started`. The printed identity can read "0.001 = 0.000 + 0.000". An output of the highest-scored analysis inside the package makes the package fail its check.
- **Confirmed to hold:** a synthetic package published with this machine's setting `core.autocrlf=true` has the same bytes in a fresh clone (73 files).
- **Not followed:** a code of its own for a score disagreement in E_min or E_max; a statement in the failure package that its copy of the log could not be read (a started log is never empty); further checks inside the highest-scored script; a list of states for the operator.
- **What followed.** The designer had written a repair of eleven items in seven files. The author questioned whether the reviews would end in this way. The designer withdrew the repair: each repair can open a new gap, as that of B-02 had done, and none of the findings concerned the computation of H1. In its place came the forms and their rehearsal, without a change of the code (§8 step 9, §9). This departs from the external model's advice, which was to repair the code and to review once more.
- **The first rehearsal of the forms** held: ten faulty documents were refused, and the clean path passed to a fresh clone.
- **The second reading by the external model** (author: "Astra da görüş bildirsin. Sırf ben istedim diye aceleyle yanlış karar vermeyelim": let the external model give its opinion too; let us not decide wrongly in haste only because I asked for it). It was asked about a push before the freeze and about going on without a change of the code; the designer's preference and the model's earlier advice were withheld. It ran nothing.
  - **On the push:** in favour, after a check of what is published. A defect that shows only on the public test service can still be repaired before the freeze.
  - **On the scripts:** the designer's draw script asked for the salt before it had checked its folder and its inputs. A missing folder would have lost the salt; a wrong core hash or a day without its zero would have made the record useless. The designer confirmed this by running it. The rehearsal had missed it, since it had not used the script's command line. The script was written anew; its inputs are checked and its files reserved before the draw.
  - **On the code:** it preferred corrections of printed sentences in `report.py`, and named what would make it accept unchanged code: the hazards outside the code removed, and the corrected sentences authorized for the final report. The second is done here (§8 step 14, §9); of the first, what can be checked beforehand is checked (§8 step 9), and what remains is named in §9.
  - **On the draft of this text:** one sentence claimed too much and the list of gaps was too short; both were corrected.
- **The second rehearsal:** criteria written before; the committed tree, real git with `core.autocrlf=true`, no world and no label. The clean path passed, with a salt drawn through the command line. All 31 faulty cases were refused, and in none of the refusals of the draw script was a random byte asked for.
- **The public repository** was read once with the frozen code from a clone made for this (`remote_snapshot`, and the address): 10 refs, every one resolves to a commit.
- **The author's decision (2026-12-24):** "Metni, nihai rapordaki düzeltmeleri, commit'i ve testler temizse push'u zincir olarak onaylıyorum" (I approve the text, the corrections in the final report, the commit and, if the tests are clean, the push as a chain). The author also asked for one more check by the external model before the push, and that GPT-6.3 Astra is named as a contributor.
- **The last check by the external model, before the push (2026-12-24).** It got the texts to be published, the messages of the commits and the new scripts. Its answer: publish after corrections of wording, freeze not yet. Corrected at once: false or incomplete sentences in this file, `README.md`, `LIMITATIONS.md` and `docs/decisions.md`, three of them on how v0.5 learns its source degrees; the statements on the contributors were made exact. Its points on the two scripts outside the repository are settled before the freeze and rehearsed again.
- **The push before the freeze.** No rule of this file had ever forbidden it; the designer had tied the push to the freeze without a need. The last push before this one was on 2026-12-07.

### After the push: the tests on Linux, and the state before the gate certificate (2026-12-24)

- **The push:** `8b4c7074bc4919a0af2598b3fa45746a38128038` (parent `b6765c8`, four documents), 24 commits, `a309790..8b4c707`, no force. A fresh clone holds the same four documents, and the manifests of v0.2, v0.3 and v0.5 verify in it.
- **`README.md`:** `4cd294674dff6c7ed6323328d18884c00e90f9f2`. On `main`, the check of v0.5's freeze with `--coverage` printed FREEZE BROKEN, because v0.6 has added files that v0.5's manifest does not list; no frozen file of v0.5 had changed. The command is now given without that option.
- **The public test service, first run (`51445907180`, on `8b4c707`):** in the pinned environment, 3138 tests on each system. Windows: none failed. Linux: 7 failures and 4 errors.
  - All eleven came from habits of four test files that hold on Windows only. A file made writable with mode 0200 cannot be read on Linux (6 tests); `os.rmdir` does not remove a symbolic link (2); git on Linux runs a hook only if it is executable (3).
  - The repair: `612efab7245ad5de347c2b1077111275a8aeb2e7`, eight places in `tests/test_v06_confirm_chain.py`, `tests/test_v06_confirm_run.py`, `tests/test_v06_devcounts_tool.py` and `tests/test_v06_prefreeze_checks.py`. No expectation of a test and no product file changed.
  - Before its push the repair was tested on a Linux of the designer's machine (Ubuntu 24.04, the test service's build of Python 3.14.2, the pinned packages; the author's proposal). Without the repair, exactly the same eleven tests failed there. With it, the full suite: Linux 3138 tests, none failed, 3 skipped (each for Windows only); Windows 3138, none failed, 6 skipped.
  - The author's approval: "İndirmeleri, Linux kurulumunu, onarımı, commit'i ve temizse push'u zincir olarak onaylıyorum" (I approve the downloads, the Linux installation, the repair, the commit and, if clean, the push as a chain).
- **The second run (`51470460451`, on `612efab`):** in the pinned environment none failed on either system (3138 tests each; 3 skipped on Linux, 1 on Windows). The condition of §8 step 9 holds for the code and the tests of this commit, and has to be shown again after a change of either. The six jobs with other versions of Python and NumPy fail, as the workflow expects.
- **The synthetic data of the rehearsals (§9, part 3c-2, C),** recorded now because no further rehearsal is expected. They are fixed in `audit/v06/prr_rehearsal.py` and were never changed. No number that they give is a result of Tesaron.
  - **The truth:** in the world with seed s, an atom is true iff the first byte of the SHA-256 of `prr-rehearsal|⟨s⟩|⟨atom⟩` is even. A claim (POS, atom) is correct iff the atom is true, a claim (NEG, atom) iff it is not. In an attempt planned as ineligible every class atom is true.
  - **The source reliabilities** of the true-reliability arm: 0.55 + 0.40 · b/255, with b the first byte of the SHA-256 of `prr-rehearsal|⟨s⟩|source|⟨source⟩`.
  - **The seeds:** attempt i uses the world, encoding and split seeds of development draw i; the bootstrap seed is 739999, and permutation j has the seed 730000 + j.
  - **The large rehearsal (plan A):** attempt 2 is a failed generation, attempt 5 is rejected (`H_lt_10`), attempt 9 is ineligible; 30 worlds are selected.
  - **The small rehearsal (plan B, outcome 2):** of 64 attempts, those with i mod 4 = 2 are failed generations; those with i mod 4 = 1 are rejected (`H_lt_10`), those with i mod 4 = 3 too (`pcm_degenerate`); 8 and 24 are ineligible; 14 worlds are selected.
- **The check of C3 before the certificate:** the rehearsals stand.
  - The last rehearsals with agents were on `897054e`. `INSTRUCTIONS_F3.md`, `OUTPUT_SCHEMA.json`, `compare.py`, `check_inputs.py` and `requirements.lock` are the same bytes at `612efab`.
  - After the last change of code (`b6765c8`) both packages were produced again, with every file of `F3_INPUTS/` and `RESULTS.json` byte-identical. No file of `audit/` or `tesaron/` has changed since.
  - The wording of §3, §4 and §6.1 has changed since `897054e`: what the in-sample arm is compared with; the names of the functions that carry the verdict; an error in a descriptive analysis; the words "atom-passes"; one count (833 for 832); what the report prints; the sentences, notices and limitations of §4; F1's row and what F1–F8 take as given; and the procedure around the agents (the format round, the two agreeing reports, the register, the handling of an objection). The designer found among them no rule by which an agent computes a field.
- **The author's decision:** "Kaydı, provayı, sertifikayı, commit'leri ve temizse push'ları zincir olarak onaylıyorum" (I approve the record, the dry run, the certificate, the commits and, if clean, the pushes as a chain; 2026-12-24).

### The gate certificate (step 7 of §8, 2026-12-24)

- **The order:** the record above was committed and pushed first (`57ac643076bb7f497ab7765253474ef224146f88`, parent `612efab`), with the 60 test modules that read this file (1930 tests, none failed). The designer had written the criteria, the rule for stopping and an own check of the certificate, and fixed them by their SHA-256, before a certificate existed. The dry run, the certificate and the verification ran once each, on that commit with a clean tree.
- **The structural dry run** was repeated, because `auc.py`, `folds.py`, `ttest.py` and `gate/lock.py` had changed since the one of S6: all seven steps ok, 5 minutes, no file written.
- **The certificate** `audit/v06/gate/h1.cert.json`: **FALSIFIABLE**, no flags; body SHA-256 `c60aa3274c770b3d7b87d7b7aba7916ca43535d63ed6a714c1b610f9a79b898f`; 100 samples per stream, base seed 20261105, m = 5, a = 0.005; Truth_Gate v0.5.1 from the kapi-oss checkout at `41967f5`. The verification computed the study again and got the same body SHA-256 (`verify_exit` 0). By the rule of §6.3 the gate passes.

  | Stream | HOLDS of 100 | Required |
  |---|---|---|
  | world `plus` | 100 | at least 70 |
  | world `minus` | 0 | at most 10 |
  | world `null` | 5 | at most 10 |
  | control `two_components_reversed` | 0 | at most 10 |
  | probe `noise` | 0 | at most 10 |
  | probe `zeros` | 0 | at most 10 |

- **Outside the certificate:** with the scores of OC alone reversed, H1 was rejected in 100 of 100 samples. This was expected (§6.3): H1 requires the mean of the three components to exceed 0.50, not each of them.
- **`audit/v06/gate/GATE_TOOL.json`** holds the SHA-256 of the 275 files of `audit/` and `tesaron/`, the certificate among them. A later change of one of these files requires a new certificate (§8 step 7).
- **The checks:** the designer's own check (verdict, parameters, counts, Wilson bounds computed again, file table, exactly two new files) and the gate part of the pre-freeze check (`prefreeze_check.check_gate`) found no problem. The index of kapi-oss did not change.
- **What it shows and what it does not** is in §6.3. The labels are synthetic. The certificate says that the decision rule can hold and can fail, and follows the direction of the scores. It says nothing about the system's real performance, and 5 of 100 in the null world is no calibration of the 5% level.
- **Before the commit of this record** the full suite runs on Linux and on Windows with the certificate in place; the message of the commit gives the result.

### Before the freeze (step 8 of §8, 2026-12-24)

- **The commit of the certificate:** `fb03d7bd59da2c3393a6c8c19fd7e03bbc4f001b` (parent `57ac643`), with the record above. Full suite before it, with the certificate in place: Linux 3138 tests, none failed, 3 skipped; Windows 3138, none failed, 6 skipped. The public test service on it: run 51498309702, the pinned environment (named "v0.5 environment") green on Windows and on Linux; the six jobs with the newest NumPy, which are for information only, failed, and their failures were not examined one by one.
- **The complete list of development and earlier seeds (§7),** compiled from the code: every integer constant of at least 10,000 in `audit/` and `tesaron/`, with the offsets and the hash formulas that use them.

  | Range | Use |
  |---|---|
  | 700000–759999 | the v0.6 development modules: worlds, encodings, splits, permutations, test vectors, report halves, each base + i with i < 10000; the bootstrap seed 739999 of the synthetic rehearsals lies in it |
  | 760000 + i, 770000 + i, 780000 | the plasmode: calibration, power, experiments, always with a spawn key |
  | 850000 + i, 860000 + i | v0.5's density study: worlds, encodings |
  | 900000–900999 | v0.2's development mode, its gate and its draw study; the smoke test of `tesaron/` |
  | 930000–979999 | v0.3's development sets, gate and design studies with their encoder, auxiliary, permutation and n2 seeds; v0.5's development mode |
  | 980000–999999 | v0.4's pre-study |
  | 1,000,000–1,000,999,999 | the salted seeds of the real runs of v0.2, v0.3 and v0.5 |
  | 1729, 2718, 3141 | the sampling generators of three design studies of v0.2 and v0.3 |
  | 20261105 | the base seed of the gates (Truth_Gate's default), always with a stream name |

  Every one lies below 1,001,000,000, and every confirmatory seed at or above 2,000,000,000 (§7), so none can repeat. §7 had named neither v0.2's seeds nor the last two rows; the conclusion does not change.
- **The gate summary of the development counts (§6.3),** the other check that falls due before the freeze: no component-fold of the 30 worlds has fewer than two claims (`DEV_COUNTS_F4.json`, `all_at_least_two`; S6 step 01).
- **C3 before the freeze:** no file of `audit/` or `tesaron/` has changed since `b6765c8` but the two of the gate, and none of the five contract files; the rehearsals still stand.
- **The author's decision:** "Testler temizse son kontrolleri zincir olarak onaylıyorum" (If the tests are clean, I approve the final checks as a chain; 2026-12-24). It covers the checks of step 8 and the rehearsal of the salt draw. It covers no commit, no push, no freeze, no salt and no run. The results of the checks go into `prereg/v06/FREEZE_RECORD.md`.
- **One correction after these checks:** the line on the code at the head of this file named only Sonnet 5.5. By the transcripts, the coder ran as Sonnet 5.5 up to the first correction round of part 3c-2, B, and as Sonnet 5.6 after it (from 2026-12-22, 01:03 UTC); the line now names both. On 2026-12-01 the main session (Claude Opus 5.5) also edited three modules of the sealed plasmode (`calibrate.py`, `output.py`, `runner.py`) and their tests itself. Nothing else in this file changed but this entry. With the final text the full suite on Windows and every part of the pre-freeze check but the reproduction, which does not read this file, ran again without a failure. The author approved the correction together with the freeze; the words are in `prereg/v06/FREEZE_RECORD.md`.

## Appendix A. Text–code mapping table (PLAN §8, step 3; draft A2, 2026-12-06)

For every normative item of this file: the function that implements it, its inputs and outputs, and the test that
verifies it. **66 normative rows:** A1–A62 and four separate items A3b (the SALT pre-check), A10b (the only importer
of the seal), A39b (the structural reports) and A39c (the highest-scored claims); none is a sub-item of the row before it. A31 (T5, decided 2026-12-06) maps the two descriptive sensitivity arms E_min and E_max, which are separate from
the baseline E arm (A13) and from H1 (A22). Module and function
names of *new* rows are proposals; the behaviour is fixed by the cited section, not by the name.

**Code status, three mutually exclusive values:**
- *reuse*: an existing function of `audit/v06`, called unchanged;
- *frozen*: the implementation of an earlier version, fixed by that version's commit and its manifest's file hash;
- *new*: written for v0.6 for the first time, by `kodlayici`, from this text.
- **Provenance record:** for every *reuse* and *frozen* row, the pre-freeze check (A58) writes
  `prereg/v06/PROVENANCE_v0.6.json` (inside the manifest, §9) with the source file, the function, the SHA-256 of the file as it will
  stand in the v0.6 manifest, and, for *frozen* rows, the hash of the same file in the earlier manifest
  (`prereg/v05/FREEZE_v0.5.json` or the v0.3 or v0.2 manifest), which must be identical. "We use the old code" is not a
  reproduction record without these entries.

**Where new code lives:** `audit/v06/confirm/` (the confirmatory runner), `audit/v06/indep/` (the independent
implementations of §6.1), `audit/v06/gate/` (the Truth_Gate study) and `audit/v06/f3/` (the post-run recomputation),
with tests in `tests/test_v06_confirm_*.py`, `tests/test_v06_indep_*.py`, `tests/test_v06_gate_*.py` and
`tests/test_v06_prr_*.py`. In addition, the root `audit/v06/` holds the tools of part 3c-1 (author, 2026-12-08; §9):
the pre-freeze check (A58), the freeze and clone tools (A59), the provenance table and the development counts. Their
tests are `tests/test_v06_{prefreeze,freeze,provenance,devcounts}_*.py`. Frozen files are never changed.

**The independence boundary of `audit/v06/indep/`:**
- It imports none of `tesaron.decoder`, `tesaron.encoder`, `tesaron.belnap`, nor any production module whose result it
  verifies: `audit.v06.confirm`, `audit.v06.scores`, `audit.v06.universe`, `audit.v06.groups`, `audit.v06.auc`,
  `audit.v06.estimate`, `audit.v06.pairs`, `audit.v06.folds`, `audit.v06.units`, `audit.v06.ttest`,
  `audit.v05.statements`, `audit.v05.estimator` and `audit.v04.diagnosis`.
- It may use the standard library, NumPy, the data types of `tesaron` (atoms, enums, rule and degree classes, used as
  data, never their algorithms) and `audit/indep` (v0.3's brute-force closure and PCM loop, a different algorithm from
  the production paths). It reads the blind inputs (reports, class units, rules, vocabulary, labels) as plain data and
  computes every result it compares with its own code; no algorithm under test is shared through a common helper.
- A static test scans the import graph of `audit/v06/indep/` and fails on any forbidden module.

**The test rule:** every test has an expected value computed by hand or by an independent oracle (`audit/v06/indep/`
or a tabulated reference value); a test that only checks that a function runs or returns something, or that runs a
production function against itself, is not a verification. The boundary cases of A.9 are each covered by such a test.

### A.1 Worlds, attempts, seeds and the chain (§3.1, §7, §8)

| Id | § | Item | Function (status) | Inputs → outputs | Verification test |
|---|---|---|---|---|---|
| A1 | §7 | the 1,473 seeds (193 + the 1,280 `perm` pairs, 2b-1), formula, order, collision loop | `confirm.seeds.derive_all(core, salt)` (new) | core (64 hex), salt (64 hex) → list of (role, i, k, seed) in the canonical order | the exact pre-image string character by character; known seeds for fixed test values of core and salt; the range 2·10⁹ … 2,999,999,999; a forced collision (patched hash) resolved by k = 1, 2 in the fixed order; a second collision continues the loop; all 193 distinct; the bootstrap pair is (bootstrap, 0) |
| A2 | §8.10 | the salt's integrity digest | `confirm.salt.digest(salt_hex)` (new) | 64 lower-case hex → SHA-256 hex of the decoded 32 bytes | upper-case or wrong-length input refused; a known vector; the digest differs from the SHA-256 of the hex text |
| A3 | §8.10–§8.11 | the chain checks before the truth, with the publication order | `confirm.chain.check(repo, mode)` (new; modelled on frozen `audit.v05.runner.chain`), mode `test` or `reproduce` | the repository → pass or an invalid-run code | manifest verifies; exactly one commit touches the manifest, on `origin/main`; the frozen files unmodified and nothing else added or changed since; the URL of `origin`; mode `test`: after a fresh fetch, the freeze and addendum commits in `origin/main`, the addendum commit an ancestor of the salt commit, the salt commit an ancestor of HEAD, the salt commit reachable from no public remote ref (the first `git ls-remote --refs` inventory, every ref fetched into `refs/audit-v06/remote/`, each copy equal to the advertised id, each ref peeled to its commit, the inventory listed again; Q18), a clean working tree, ignored paths included (`git status --porcelain=v1 -z --ignored=traditional --untracked-files=all`; the only permitted entry is the ignored run log `!! run/v06/RUN_LOG.jsonl`; N2 extended by the author on 2026-12-07; in both modes), each other entry tested to fail (an ignored `__pycache__/*.pyc`, a file hidden by `.git/info/exclude` or `core.excludesFile`, a path with a space or a line end); decided on 2026-12-07 and implemented after the 3a commit: no index flag (`git ls-files -v --full-name -z`, only the tag `H`) and the status run with `core.fsmonitor` and `core.untrackedCache` off, with an FSMonitor-valid test; mode `reproduce`: the salt commit on the verified public `main`; merge commits count in the one-commit rule (Q16); the addendum's digest equals A2; each failure gives its own code, each tested on a hand-built repository: a salt commit reachable from a side branch, a lightweight or annotated tag, `refs/pull/*/head` or `refs/pull/*/merge` fails mode `test`; a changed inventory, a failed fetch, a copy differing from the advertised id and an unresolvable ref each fail with their own code; a linear history with the salt commit before the addendum commit gives exactly the order code (N3); a merge or a second commit touching SALT.json gives the one-commit code; an untracked file fails even with `status.showUntrackedFiles=no` |
| A3b | §8.10 | the freeze-record addendum and the ten SALT.json fields (U1, U2, Q11, Q13, Q14) | `confirm.salt.precheck(repo)` (new) | the repository, SALT.json, SALT_RECORD.json, FREEZE_RECORD.md → pass or an invalid-run code | each condition fails on its own hand-built repository or file: a missing or duplicated section or row, a row outside the section, an upper-case digest, the digest of the hex text, two commits changing the record after the freeze, a changed byte in the freeze-time prefix (CRLF vs LF included), a wrong type of each of the ten fields, a boolean `remote_main_seen_before_draw`, a freeze commit that is not an ancestor of the remote main commit (`git merge-base --is-ancestor`), a stored ancestry boolean that disagrees with git, a record hash mismatch, a record whose shared field differs (each of the eight shared fields, and `remote_main_seen` against `remote_main_seen_before_draw`; compared type-exactly and recursively, so `1` against `true` fails, N1), a draw time before the query time or the freeze commit time, a different method string, a non-SHA-1 object format |
| A4 | §3.1 | world generation | `audit.v05.worlds.generate_world_v05(seed, 4)` (frozen) | world seed → world, or WorldGenerationError | an attempt with a failing generator counts against M (A9 test) |
| A5 | §3.1 | encoder context at ω = 1 | `Context.from_world(world, seed)` (frozen) and `audit.v06.drawing.encode_at(world, ctx, 1.0)` (reuse) | world, encoding seed → (ctx, encoding) | sampling_ratio 1 and derive_fraction 1 in the context; `D_validate` empty; equals the development path for a development seed |
| A6 | §3.1 | world validity | `audit.v05.worlds.check_valid_v05(world, ctx, enc)` (frozen) | → (valid, reason, \|H\|) | a rejection counts against M (A9 test) |
| A7 | §3.1 | the per-world inputs (`D_derive` reports, shared class units, rules, vocabulary, sources) | `audit.v06.outer.inputs_of(world, ctx, enc)` (reuse) | → WorldInputs | no other field of the world is read before the chain checks and A10 (guard test, as v0.5's sentinel) |
| A8 | §3.1 | the fold split, F = 4 | `audit.v06.folds.split_relation_atoms_balanced(vocab, seed, 4)`, `fold_reports_balanced` (reuse) | vocabulary, split seed → {atom: fold}; four report tuples | F1 (A40); atom counts differ by at most one; the assignment does not depend on the reports; the permutation call is exactly `Generator(PCG64(seed)).permutation(n)` |
| A9 | §3.1, §8.11, §4 | the attempt loop, the selection and fail-fast (U6) | `confirm.attempts.run_attempts(seeds, truth_reader)` (new) | the seeds → per attempt: status (generation failure, invalid, ineligible, eligible) and, for valid worlds, the truth-free records; the first 30 eligible in attempt order | the order of §8.11 steps 1–4; F1–F4 on every valid world before its labels are read (spy); stops after the 30th eligible world or attempt 63; failures, rejections and ineligible worlds count against 64 and never trigger fail-fast; a failed F1–F4 at attempt i stops the run with no further label read and no later check run; F8 (A47); every valid world's truth map is read in the same read, right after its folds' labels and before eligibility, kept in the attempt record and used by no analysis (B-K1, §8 step 11.3, §9 part 3c-2) |
| A10 | §3.1, §8.10 | the reference correctness labels (U3) | `confirm.seal` (new), the only confirmatory caller of `audit.v06.sealed_labels.SealedLabels.claim_labels` (reuse) | world, claims → {claim: correct} | `seal` runs A3 and A3b itself before any read and accepts no validity flag from its caller; a failed check reads nothing (spy); labels of a world only after its F1–F4; no development path reaches it; the truth map of A9 goes through the same reader (B-K1) |
| A10b | §8.10 | the only importer of the seal (U3) | `confirm.runner` (new) | the run's entry point → the seal's reads | a static scan: `audit.v06.confirm.seal` is imported only by `audit.v06.confirm.runner`; the development runner, the gate, `indep/` and `f3/` import neither; the `params` scan (only `world.params.n_sources` in `audit/v06/outer.py`; any other `params` access in `audit/v06` fails); the attribute and name scan of §8.10 (extending `tests/test_v06_boundary.py` and `tests/test_v06_plasmode_boundary.py`, whose label-importer set becomes {`sealed_eligibility`, `plasmode.pool`, `confirm.seal`}) |
| A11 | §3.1 | eligibility (D2.4, R1-17) | `confirm.eligibility.world_eligible(groups_by_fold, labels_by_fold)` (new; the rule of frozen `sealed_eligibility.fold_failures`) | → eligible, and the failing components per fold | at least one correct and one wrong claim per component in all four folds; hand-built worlds failing in each component and fold; F8 |

### A.2 Arms, scores, universe, groups, AUC (§3.1)

| Id | § | Item | Function (status) | Inputs → outputs | Verification test |
|---|---|---|---|---|---|
| A12 | §3.1 | L arm: S-12 on the training folds −f | `audit.v06.estimate.learn_support(train_reports, class_units, rules, vocab, sources)` (reuse) | the reports of the three other folds → {source: d_s}, estimator record | F2 (A41); class facts with μ⁺ ≥ 0.7 only; d_s = (n_s − c_s + 1)/(n_s + 2) |
| A13 | §3.1 | baseline E arm: c = median of the eight training estimates of the pass | `audit.v06.estimate.equal_c(support)` (reuse) | L's support of the pass → c | the median of 8 values is the mean of the two middle values; c > 0; E_min and E_max never enter the baseline E arm or H1 (A31) |
| A14 | §3.1 | in-sample arm | `learn_support` on the evaluation fold's own reports (reuse) | → {source: d_s} | the input is the evaluation fold only |
| A15 | §3.1, §8.10 | true-reliability arm (U3) | `tesaron.degrees.support_degrees_from_world(world)` (frozen), read for the arm only through `confirm.seal` and passed to `confirm.arms`; the frozen `Context.from_world` also calls it to put the generating reliabilities in the encoder context (encoder-side use, listed in the frozen-dependency exception register `confirm.frozen_register`, P1) | world → {source: reliability} | as A10; tests use synthetic reliability fixtures; the closure-wide scan matches every reference to `support_degrees_from_world` and every `params` access against the hash-pinned register; changing the support degrees of the context made by `Context.from_world` leaves the class units, `inputs_of`, the S-12 estimates and every arm's scores unchanged while the shared relation units change; a code-object call monitor shows that `evaluate_world_v03` and `run_v03.blind_input` are never called in a v0.6 run |
| A16 | §3.1 | relation units of an arm | `audit.v06.units.relation_units(reports, support, vocab)` (reuse) | → {atom: MeaningUnit}, μ = max of d_s over the reporting sources | a two-reporter atom takes the larger degree |
| A17 | §3.1 | initial facts and scores (two computations) | `audit.v06.scores.initial_facts`, `audit.v06.scores.claim_scores` (reuse: the cut sweep, asserted equal to the max–min fixpoint) | units → {claim: score > 0} | the assertion; F3 (A42) against an independent fixpoint over the brute-force closure |
| A18 | §3.1 | the common universe and the zero-score invariant | `audit.v06.universe.evaluate_pass(class_units, eval_reports, arm_supports, rules, vocab)` (reuse) | → {arm: {claim: score}}; InvariantViolation | equal claim sets in every arm; a zero score raises; F4 (A43) |
| A19 | §3.1 | the groups OC, OR, D | `audit.v06.groups.assign_groups(universe, class_units, eval_reports)` (reuse) | → {claim: group} | F4: mutually exclusive and exhaustive; unchanged when the degrees change |
| A20 | §3.1 | tie-aware AUC, macro-AUC | `audit.v06.auc.tie_aware_auc`, `audit.v06.auc.macro_auc` (reuse; exact Fractions) | scores by correctness → Fraction or None | hand-built ties; None for an empty side; no renormalization |
| A21 | §3.1 | fold and world values | `confirm.values.world_value(fold_macros)` (new) | four Fractions → their exact mean | exact arithmetic; refuses a missing fold value |

### A.3 The verdict statistic (§3.2, §4)

| Id | § | Item | Function (status) | Inputs → outputs | Verification test |
|---|---|---|---|---|---|
| A22 | §3.2 | H1 t-test with the zero-variance convention and the pinned threshold (Q3) | `confirm.h1.h1_test(values)` (new; it does **not** reuse `audit.v06.ttest.t_test_one_sided`, which rejects on t > crit and detects zero spread in floats) | 30 exact Fractions → t, df, p, reject, degenerate flag | s_M = 0 decided on the Fractions; the three degenerate cases (+∞, p 0, reject; −∞, p 1, no; 0, p 0.5, no); reject iff t ≥ `audit.v06.ttest.t_crit_95(29)` exactly; a value set with t equal to the critical value (constructed) rejects; p from the unrounded t (A.8, T2), by the complementary form for |t| ≤ 1 (§9, the repair round after K4); `t_crit_95(29)` and `t_cdf` checked against independent tabulated values (1.699127 at 0.95, df 29, and known quantiles); the runner uses the pinned constant `0x1.b2f9fd22b609ap+0` and a test checks that it equals `t_crit_95(29)`; no threshold is generated at run time |
| A23 | §3.2 | the mirror identity | `confirm.mirror.check(scores, labels, h1)` (new) | → pass or invalid-run code | per component, fold and world AUC^rev = 1 − AUC exactly; t^rev = −t including ±∞ and 0; F7 (A46); the partial-sample variant on AUCs only, "not evaluable" with zero worlds |
| A24 | §3.2, §3.4 | bootstrap: H1's secondary lower bound and H2's intervals | `confirm.bootstrap.resamples(seed, N)`, `confirm.bootstrap.lower_bound(values, resamples)`, `confirm.bootstrap.interval(values, resamples)` (new) | the bootstrap seed, N → a (10000, N) index array; values → b_[500]; (b_[250], b_[9750]) | exactly one call `Generator(PCG64(seed)).integers(0, N, size=(10000, N))`; the order statistics of §3.4 checked on a hand-built replicate list (no interpolation); the paired arms use the same rows; zero variance gives the common value |
| A25 | §4 | the outcome and its precedence | `confirm.verdict.outcome(...)` (new) | the validity results, n_eligible, h1 → one of invalid, not enough eligible worlds, supported, not supported | each outcome reached by a hand-built input; the precedence invalid > not enough > supported/not supported |
| A26 | §4 | the fixed sentences and the blocks; U4, U5, U7, U8 | `confirm.report.lines(outcome, results)` (new) | → the printed report | every fixed sentence verbatim (compared with this file's text); the blocks per outcome (R1-7 text only with a valid verdict; the "not evaluated in this run" heading; R1-15 in the partial sample; no AUC, difference, t, p or bootstrap value in an invalid-run report); the formatting rules and U5's p and t printing; U4's summaries (inclusive hinges; N = 0 not computable, N = 1 no SD); U7's counters with "not yet evaluated"; U8's zero-variance lines; the discordance sentence in both directions and only then; after block 9 (2b-6) the sections "Further descriptive analyses (§3.3)" and "Interpretation" (outcomes 3 and 4), the reading table verbatim with the applicable row marked, and the no-row sentences, each case (H1 without verdict, T-2 without decision, both, no covering row) its own fixture |

### A.4 Descriptive analyses (§3.3)

| Id | § | Item | Function (status) | Inputs → outputs | Verification test |
|---|---|---|---|---|---|
| A27 | §3.3 | the H3 key features per world-fold | `audit.v06.pairs.opportunity_reports`, `source_counts`, `access_profile` (with `r1_accessibility`, `coverage_counts`) (reuse) | training reports −f, evaluation reports, class units → M_s, n_s, r_s^OC, k_s^OR, k_s^D | as in `tests/test_v06_pairs.py`; F6 (A45) |
| A28 | §3.3 | the pairing and the 16 permutations | `audit.v06.pairs.pair_sources`, `audit.v06.pairs.within_pair_permutations` (reuse) | the features → matching; (16, 8) permutation array, the identity first | exact distances; canonical first-minimal matching; F6 |
| A29 | §3.3 | the S arm and Δ_H3 | `confirm.h3.permutation_scores(...)`, `confirm.h3.world_h3(...)`, `confirm.h3.analyze(...)` (new) | L's support, the permutations, the fold inputs → 16 macro-AUCs per fold, their exact mean, Δ_H3,w; mean, SD, median, Q1–Q3 over worlds | each permutation applied to the whole fold; scores recomputed per permutation (A17); never one AUC of averaged degrees; no bootstrap interval; F6 (all 16 AUCs and the aggregate; the sign fixture) |
| A30 | §3.3 | H2 and its decomposition | `confirm.h2.decomposition(...)` (new) | world AUCs of L, S, E → ΔH2, ΔH3, ΔHet per world and component | the identity ΔH2 = ΔH3 + ΔHet exactly per world; bootstrap intervals per A.8, T4: exactly two, world level, none in outcome 2; with F6 passing every planned H3 and H2 quantity is published; with F6 failing the H3 block and ΔH3, ΔHeterogeneity and its interval are withheld with the §6.1 notice, ΔH2 and its interval stay and the run stays valid |
| A31 | §3.3 | **T5, descriptive only, separate from the baseline E arm and from H1:** the sensitivity arms E_min and E_max | `confirm.sensitivity_arms.extremes(...)`, `evaluate_world(...)` and `analyze(...)` (new) | per world and transition r the eight L-arm training estimates D_{w,r} → c^min, c^max; every source at that common value; scores and AUCs on the same universe and labels → M_w(E_min), M_w(E_max), ΔH2 and ΔHet with each; mean, SD, median, Q1–Q3 and the number of evaluable worlds | **local set test:** on a fixture of eight estimates, min, median and max computed correctly and the same common value given to all eight sources in E_min and in E_max; **transition separation test:** two passes of one world with different estimate sets each use their own min and max, never the other pass's; c^min ≤ c ≤ c^max checked, but no ordering of M_w(E_min), M_w(E), M_w(E_max) or of their AUCs is asserted; the outputs carry no p-value, interval, threshold or decision, and no field of the verdict or of H1 reads them |
| A32 | §3.3 | other arms (in-sample, true) | `confirm.arms.summaries(...)` (new) | → world values and component AUCs | computed on the same worlds |
| A33 | §3.3 | pooled AUC | `confirm.descriptive.pooled_auc(...)` (new, with `tie_aware_auc`) | all claims of a fold → AUC; mean of four folds per world | equals the macro-AUC when one component holds every claim (hand-built); arm L only (2b-3) |
| A34 | §3.3 | source-path-sensitive subset | `confirm.masks.source_path(...)` (new) | s_all1 (every source degree 1) and s_class (class evidence only) → mask; subset AUCs in L, S, E | truth-free; the same mask in every arm; undefined components stated; reported for the five arms L, S, E, IN and TRUE (2b-4) |
| A35 | §3.3 | assignment-sensitive subset | `confirm.masks.assignment(...)` (new) | the 16 permutation scores → M_A(f) = [max > min] | ε = 0 by direct comparison; equal-degree swap leaves the mask 0 (hand-built); built without labels; one mask per world-fold from L's degrees under the 16 permutations of the S arm, passed unchanged (the same object) to the five arms L, S, E, IN and TRUE, never recomputed from an arm's own degrees (A35 (a)); an implementation with arm-specific masks fails the test |
| A36 | §3.3 | R1-15 contested atoms, L only | `confirm.contested.world_proportion(...)` (new) | per fold the contested atoms of type D\|OC and D\|OR, L scores, labels → per world and type: pooled proportion and denominator | the author's pooling rule (never a mean of fold proportions); ties count 0.5; undefined without atoms; summaries over evaluable worlds; L only |
| A37 | §3.3 | ≥ 5/≥ 5 sensitivity | `confirm.sensitivity.five_five(...)` (new; uses A22) | per world, component and fold the correct and wrong counts → the subset; statistics recomputed | the subset is chosen without scores; no p-value printed (A.8, T6); no bootstrap interval of any kind on the subset, no new p-value or verdict (2b-5) |
| A38 | §3.3 | safety-wall sensitivity | `audit.v06.estimate.s12_closure` (reuse) and `confirm.masks.safety_wall(...)` (new) | training reports −f, class units → the excluded atoms (both polarities); recomputed AUCs | class facts with μ⁺ ≥ 0.7 only; the same mask in every arm; reported for the five arms L, S, E, IN and TRUE (2b-4) |
| A39 | §3.3 | T-2 secondary | frozen `audit.v05.runner.arms.band_outcome`, `wilson_row`, `undefined_as_fails_row`, `flat_profile_probability`, `poisson_binomial`, `tail_at_least` (frozen); `confirm.t2.run(...)` (new wrapper: in-sample degrees on the whole `D_derive` at ω = 1, T-2-S with 20 permutations, the cross-fitted T-2) | → the T-2 rows and the reading table | the frozen functions are imported, never copied; H_min(N_d) as in §3.3; the reading table printed verbatim; T-2-S uses the frozen `audit/v05/runner/variants.py` permutation, unchanged, with a seeder that returns the table's `perm` seed for index 20 i + p (i the raw attempt index) and refuses any other role or index (2b-1); the cross-fitted T-2: four fold rows (HOLDS, FAILS, undefined, evaluable, the Wilson lower bound over defined world-folds with the frozen v0.5 level and formula), never pooled, no decision, each with the status "descriptive; not a T-2 decision; not compared with v0.5" (2b-2) |
| A39b | §3.3 | structural reports | `confirm.structure.world_report(...)` (new; modelled on `audit.v06.structural.world_structure`) | → counts only | the allowlist of §3.3; after the run the aggregate correct and wrong counts |
| A39c | §3.3 | the highest-scored claims (V1) | none in the run; `audit/v06/highest_scored.py` (new; frozen, run after the publication) | the published run package → the four values per world, fold and component, and their summaries | not reported unless the script reproduces every published component AUC of arm L exactly |

### A.5 Fidelity controls (§6.1)

| Id | § | Item | Function (status) | Verification |
|---|---|---|---|---|
| A40 | F1 | fold split | `indep.folds` (new) | identical assignment on every valid world |
| A41 | F2 | S-12 per training fold, M_s | `indep.s12` (new; brute force over `audit/indep` closure) | exactly equal n_s, c_s, d_s, implicated rows, M_s |
| A42 | F3 | scores | `indep.scores` (new) | exactly equal on every claim, arm and fold |
| A43 | F4 | universe and groups, the two R1-5 tests | `indep.universe`, `indep.groups` (new) | exactly equal; both tests pass |
| A44 | F5 | AUCs, world values, t | `indep.auc` (new; integer numerators and denominators) | exact; t to 1e-12 |
| A45 | F6 | H3 estimator: features, distances, matching, 16 AUCs, aggregate; the sign fixture | `indep.h3` (new) and `tests/test_v06_indep_h3_fixture.py` | all equal; Δ_identity > 0 and Δ_reverse < 0 on the hand-built fixture |
| A46 | F7 | mirror identity | arithmetic in `confirm.mirror` against `indep.auc` | exact |
| A47 | F8 | eligibility and the selection of the first 30 | `indep.selection` (new) | identical per attempt and identical selection |
| A48 | §6.1 | post-run recomputation | `audit/v06/f3/INSTRUCTIONS_F3.md`, `audit/v06/f3/OUTPUT_SCHEMA.json` and `audit/v06/f3/compare.py` (new); the run's side: `audit/v06/confirm/results.py` (`RESULTS.json`) and `audit/v06/confirm/f3_inputs.py` (`F3_INPUTS/`), called by `run_v06.py` (new, part 3c-2 B); `audit/v06/f3/check_inputs.py` and `audit/v06/f3/requirements.lock` (new, B-K4, B-K5) | field classes "H1" and "descriptive"; exact comparison; the resolution rule; the conditions of §9, part 3c-2 B, and of the repair round after K4 |

### A.6 The gate (§6.3)

| Id | Item | Function (status) | Verification test |
|---|---|---|---|
| A49 | the study file and its helper | `audit/v06/gate/h1_study.py`, `audit/v06/gate/common.py`, `audit/v06/gate/certify.py` (new; v0.5's pattern) | worlds = development draw indices 0–29; structures memoised, immutable and unchanged after many samples (D5); per sample only labels vary; the five keys in their order and types (D1); the structural dry run in a fresh process: one sample of each stream and the paired minus sample, Truth_Gate's data contract checked, no criterion called, no certificate written (§6.3, question 1) |
| A50 | the truth-free path | — | the gate modules cannot import `audit.v06.sealed_labels` or reach a world's truth (static and runtime test); Truth_Gate's leak guard armed; `audit/v06/gate/` in the P1 closure scan and register: nothing reachable from `h1_study.py` and `certify.py` reaches `seal`, `sealed_labels`, `sealed_eligibility`, `runner` (both `audit.v06.confirm.runner` and the frozen `audit.v05.runner`) or the plasmode (question 4); `audit.v06.confirm.attempts` not imported; `confirm.access` in the closure but never used to build or request a truth access (test); acceptance by the agreement of the real closure with the register, not by a module count (§6.3, "Completions of the implementation specification") |
| A51 | midrank u, the label rules, the repair | `gate.common.midrank`, `gate.common.plus_labels`, `gate.common.null_labels`, `gate.common.repair` (new) | u = (2L + E)/(2n) per component-fold on hand-built ties; w(u) = 2/5 (1 − u) and 3/10 compared exactly (`Fraction(draw) < w(u)`); the draw order world, fold, OC/OR/D, canonical claim order, then the repair with `if`/`elif` (D2); the repair chooses uniformly without regard to the score (a distribution test and an invariance test: other scores, the same generator state, the same claim chosen); a component-fold with fewer than two claims is refused |
| A52 | the judge | `gate.common.judge_h1` (new; calls A22) | HOLDS iff H1 rejected; FAILS for malformed input, by the validation list of D3; an unexpected exception reaches Truth_Gate as a hard UNDEFINED, never `False`; never `None` |
| A53 | streams | plus, minus (derived; changed key: scores), null, control `two_components_reversed`, outside report `one_component_reversed` | minus changes only the scores; the control reverses OR and D only; the outside branch is not declared to Truth_Gate; the control on fixtures in a balanced and an OC-dominant scenario (it need not fail by construction; K4 decides); `1 − s` keeps the reversed order and [0, 1], and a new tie can arise (D4) |
| A54 | version lock and certificate fields | `audit/v06/gate/lock.py` (new, part 3b; called by `audit/v06/prefreeze_check.py` in part 3c, never the reverse) | `git diff --quiet v0.5.1 -- truth_gate/` in the kapi-oss checkout; `m_comparisons` 5, `alpha_per_bound` 0.005, samples 100, base seed 20261105, power 0.80, size 0.05, tool version 0.5.1; with the frozen check of `truth_gate/`, `kapi/` and `protocol/`, and the tag's two identities checked separately (D7, corrected 2026-12-07): `git cat-file -t refs/tags/v0.5.1` = `tag` (no lightweight tag), the tag object `git rev-parse --verify refs/tags/v0.5.1` = `f45d5c6078e93f895f2488497ede110f5b506709`, and the peeled commit `git rev-parse --verify "refs/tags/v0.5.1^{commit}"` = `0aed4249f9023a449ee7efc86d17c090777f5eac`; any failure keeps the lock closed (a test for each of the three, on a lightweight, a re-created and a moved tag) |
| A55 | thresholds | `tests/test_v06_gate_thresholds.py` (new) | with the tag's `wilson_bounds` at a = 0.005: upper(69) < 0.80 ≤ upper(70); lower(10) ≤ 0.05 < lower(11) |

### A.7 Run, freeze and redaction (§8, §9)

| Id | Item | Function (status) | Verification test |
|---|---|---|---|
| A56 | the commands `test`, `report`, `reproduce`, development mode; the run package; the failure package (§8.12) | `audit/v06/confirm/run_v06.py` (new; modelled on frozen `audit.v05.runner.run_v05`) | `test` prints only the output paths and the SHA-256 of the canonical run manifest (§8.10.7: every output file's hash, the code commit, the salt digest, the seed table, the configuration, the check records; UTF-8 JSON, sorted keys, LF, two-space indent, entries sorted by path); a changed byte in any listed file changes the manifest hash (test); nothing written before the end; the manifest is written first and its hash logged (`package_started`), the files that state the result last, `written` at the end; a start without `written` is an incomplete package, an invalid attempt that `report` and `reproduce` refuse (§8 step 12, "Writing the run package"); an invalid, stopped or interrupted run after the start of execution leaves an immutable failure package (partial outputs, logs, counters, failure location, exit status, manifest hash), never deleted or overwritten, and the command refuses to continue or restart that attempt; a pre-run check failure before the start computes nothing and is logged; `reproduce` recomputes the manifest hash and repeats the run byte for byte; development mode has no truth path; the run log `run/v06/RUN_LOG.jsonl` (git-ignored by the freeze commit's `.gitignore`, checked before the start; append-only; outside the manifest of a complete run; a hashed copy in a failure package; read, never written, by `reproduce`), the receipt `RECEIPT.json` (exactly three fields, canonical form; `report` and `reproduce` rebuild the manifest from the files present and require its hash to equal the receipt's, else no output and a failing exit status) and `ENVIRONMENT.json` (the eleven fields and `runtime_environment` of §8 step 12, computed and validated before the start; `cpu_features` from NumPy's private attribute only under the exact version 2.4.1, no fallback; `reproduce` refuses on any difference before recomputing); `reproduce` writes its own run log outside the repository (`--repro-log`, judged on the canonical path, no return through a link or junction, never over a protected file); `test` and `reproduce` refuse unless `sys.dont_write_bytecode is True` and `sys.pycache_prefix is None` (§8 step 10.5) (§8 step 12, 3a-1 to 3a-3); decided on 2026-12-07 and implemented after the 3a commit: the prefix check of the published log against `run_log_sha256` and `run_log_byte_length` from the Independent session's receipt record |
| A57 | smoke test | `run_v06 dev` (new) | prints definedness, F1–F4 pass or fail and timing only; the allowlist (`audit.v06.allowlist`) refuses any AUC key |
| A58 | pre-freeze check | `audit/v06/prefreeze_check.py` and `audit/v06/provenance.py` (new; modelled on frozen `audit.v05.runner.prefreeze_check`), with the frozen functions they use directly: `audit.prefreeze_check.gate_file_hashes`, `audit.v03.prefreeze_check.first_difference`, `audit.freeze.load_manifest`, `audit.freeze.sha256_file` and `audit.freeze.verify_manifest` (frozen, by import; author, 2026-12-08, the row-exact rule of §9) | GATE_TOOL hashes; A54; the provenance file of Appendix A (every *frozen* file's hash equal to its earlier manifest's); tracked files equal staged blobs; the status lines; every truth-free development JSON in `prereg/v06/` reproduces apart from timing fields; the v0.2, v0.3 and v0.5 manifests verify; as fixed for part 3c-1 in §9 (author, 2026-12-08): the gate through part 3b's `lock` functions, never written again; one file set (tracked = walked, working = index, mode 100644 only, untracked files reported, byte code listed); the frozen status line; the four classification lists (five reproduced files with their full ignored paths, compared type-exactly with no tolerance; four sealed files not read; the one void file with its pinned SHA-256; the one pinned file with its pinned SHA-256 and its reproduced successor, never reproduced itself: author, 2026-12-21, approach B); the provenance table of `audit/v06/provenance.py` (one record per function, exact agreement with the (row, status) markers of this appendix, presence by AST, byte-equal regeneration, written only by `provenance --write`); writes nothing else into the repository; with `--keep-dir PATH` (author, 2026-12-08, S6 decision 1 (a)) it keeps each reproduction's produced JSON, stdout and stderr in a new folder outside the repository, also on failure |
| A59 | the manifest | `audit/freeze.py` and `audit.prefreeze_check.staged_blobs` (frozen, by import; the row-exact rule of §9), through `audit/v06/freeze.py` and `audit/v06/clone_verify.py` (new, part 3c-1) | verified with coverage in a fresh clone of the explicitly given freeze commit, whose HEAD must equal it; the core hash printed by the clone verifier equals the manifest's and the freeze record's; v0.5, v0.3 and v0.2 verify in the same clone (§9) |
| A60 | versions | `confirm.run_v06` (new) | refuses Python ≠ 3.14.2 or NumPy ≠ 2.4.1; records the platform and canonical hashes of worlds and encodings |
| A61 | §9, part 3c-2, C | the synthetic rehearsal of PRR | `audit/v06/prr_rehearsal.py` (new; not part of the run) | the development seeds, the synthetic correctness and the constructed attempts → a run package outside the repository, by the production code | two productions byte-identical; the planned statuses occurred; a read of the real truth after the validity check stops it; none of the sealed modules is imported |
| A62 | §8 steps 8 to 10 | the rehearsal of the freeze path | `tests/test_v06_freeze_path.py` (new) | a temporary copy, a local bare repository as the public one, a test salt → every step up to the start | the clean path passes; refused: a second commit on the freeze record, a file added after the freeze, another URL, a wrong id or date in the addendum |

### A.8 Text items found while mapping

Decided by the author on 2026-12-06 and written into the normative text:
- **T1, the bootstrap lower bound:** L_0.95 = sort(b_1, …, b_10000)_[500], 1-based, no interpolation; world-level
  resampling with the paired arms carried together (§3.4).
- **T2, the p-value:** p = 1 − F_t,29(t) from the unrounded t (an upper-tail function equal to 1 − F may be used, with a
  test against independent known values); printed with four decimals and as "< 0.0001" below; the decision uses
  t ≥ t_crit only; p = 0, 1 and 0.5 at t = +∞, −∞ and 0 (§3.2).
- **T3, ≥ and the historical >:** v0.6 rejects at t ≥ t_crit with the exact critical value, equality included.
  "Historical plasmode outputs retain the decisions produced by the legacy strict > implementation. The v0.6
  confirmatory implementation uses the prespecified ≥ rule. No historical output is retrospectively relabelled." (The
  plasmode outputs store rejection counts, not t values, so no claim is made that no boundary equality occurred in
  them.)
- **T4, H2's intervals:** CI_0.95 = (b_[250], b_[9750]), two-sided 95% percentile intervals, no interpolation, for ΔH2
  and ΔHeterogeneity only, labelled descriptive (§3.4); world level only, two intervals, none per component and none in
  the partial-sample report (author, 2026-12-06, Q2 (a), Q3 (a)).
- **T6, the ≥ 5/≥ 5 subset:** N, M̄, s_M and t with N ≥ 2 (the zero-variance convention included); "not computable"
  with N < 2; no p-value, no critical-value comparison, no rejection decision, no verdict (§3.3).

- **T5, the E arm's extreme-estimate sensitivity (decided 2026-12-06, option (a), with the author's clarification):** the
  designer's algorithm, read from R1-1, frozen with the author's text in §3.3: per world and per prespecified
  training/evaluation transition, the eight L-arm training estimates D_{w,r}; c^min = min, c^max = max, never pooled
  across transitions or worlds; E_min and E_max give the common value to all eight sources; the same universe, claims,
  labels, scoring and AUC definitions; M_w, ΔH2 and ΔHeterogeneity with the existing definitions and directions;
  descriptive only. The baseline E arm (the median) is unchanged. Tests: the local set test and the transition
  separation test (A31); c^min ≤ c ≤ c^max, with no monotonic response of M_w or of the AUCs assumed.

### A.9 Boundary cases and their oracles

| Boundary case | Expected result (oracle) | Rows |
|---|---|---|
| the 30th eligible world reached exactly at some attempt | that attempt is the last generated; the selection is attempts with eligible status in order, 30 of them (hand-built status sequence; `indep.selection`) | A9, A47 |
| 64 attempts without 30 eligible worlds | outcome "not enough eligible worlds"; the counts by reason; the partial-sample report (hand-built sequence with 29 eligible) | A9, A25, A26, A47 |
| generation failures and validity rejections inside the 64 | counted against M, never replaced (hand-built sequence) | A9, A47 |
| tied scores in the AUC | AUC by hand on small examples with ties across and within classes; `indep.auc` | A20, A44 |
| tied scores in the midrank u | u by hand on component-folds with tie groups of different sizes | A51 |
| zero variance | the three cases of §3.2 on hand-built world values; the mirror pairs (+∞, −∞), (0, 0) | A22, A23, A46 |
| t exactly at the critical value | rejection (constructed values) | A22 |
| the 16 within-pair permutations | each of the 16 AUCs and their mean against `indep.h3` on a small hand-built fold; the identity first; no de-duplication of equal degree vectors | A28, A29, A45 |
| the H3 sign fixture | Δ_identity > 0 and Δ_reverse < 0 (hand-built) | A45 |
| a world with zero contested atoms of a type | that world's proportion undefined, not imputed; the evaluable-world count excludes it; with no evaluable world "not computable" | A36 |
| equal-degree swap in the assignment mask | M_A = 0 for a claim affected only by the swapped pair | A35 |
| a seed collision | a patched hash forcing one and then two consecutive collisions: k = 1, 2 in the fixed order, recorded; all 1,473 distinct | A1 |
| the salt digest | a known vector over the decoded bytes, distinct from the hash of the hex text | A2 |
| the gate thresholds | upper(69) < 0.80 ≤ upper(70); lower(10) ≤ 0.05 < lower(11) with the tag's function | A55 |
| E_min and E_max: the local set | min, median, max of eight hand-built estimates; one common value for all eight sources | A13, A31 |
| E_min and E_max: transitions kept apart | two passes with different estimate sets use their own extremes | A31 |
| the chain check fails before any attempt | an invalid run; every counter "not yet evaluated"; the seal reads nothing | A3, A10, A26 |
| F1–F4 fail at attempt i | the run stops; no label of attempt i or later is read; no later check runs; counters up to i, attempt i's eligibility "not yet evaluated" | A9, A26 |
| summaries at N = 0, 1, 2 and 30 | not computable; single value with SD undefined; hinges by hand; Q1 = x_(8), Q3 = x_(23) at N = 30 | A26, A29, A36 |
| the ≥ 5/≥ 5 subset with N < 2 | "Zero-variance status: not evaluable (N < 2)."; s_M and t not computable | A37 |

### A.10 Implementation status at the phase-1 closure (2026-12-06)

- **Implemented and tested in phase 1:** A1–A26 (worlds, attempts, seeds, the chain check with the publication order
  of the salt, the SALT pre-check, the seal and its only importer, the arms, scores, universe, groups, AUC, world
  values, H1, the mirror identity, the bootstrap, the outcome and the report lines), A40–A44, A46 and A47 (F1–F5, F7,
  F8), with the author's decisions U1–U9, Q3, Q11–Q18, N1–N3 and P1 (the frozen-dependency exception register
  `confirm.frozen_register`, §8.10, A15). Every function name proposed in these rows exists under that name. A
  conformance fix made at the closure: an exception raised by a frozen helper inside the chain check or the SALT
  pre-check is turned into the code of that step, so that no uncoded exception escapes (A3: each failure gives its own
  code).
- **Phase 2:** A27–A39b (the H3 key features, the pairing and the 16 permutations, the S arm and Δ_H3, H2, the
  sensitivity arms E_min and E_max, the descriptive analyses, the masks, T2, the structural reports) and A45 (F6), with
  the H3 and H2 report blocks.
- **Phase 3:** A48–A60 (the post-run recomputation F3, the gate A49–A55, the commands with the canonical run manifest and
  the failure package, the smoke test, the pre-freeze check with `prereg/v06/PROVENANCE_v0.6.json` (A58; not a phase-1
  item, author 2026-12-06), the manifest and the version lock).
- **Test evidence:** the designer's re-run of the 17 phase-1 test modules: 396 tests, all passed (confirm: seeds,
  chain, salt, seal, h1, bootstrap, values, summary, report, attempts, arms, boundary; indep: boundary, core, fidelity;
  `tests/test_v06_boundary.py`, `tests/test_v06_plasmode_boundary.py`).
- **Limits of this evidence:** the tests use synthetic label and reliability fixtures, and local bare repositories in
  place of the public remote. The real `SealedLabels` and the real behaviour of GitHub (its pull-request refs included)
  are not yet verified; no real label or real AUC was computed.
- **Frozen files:** the 225 files of `prereg/v05/FREEZE_v0.5.json` and the 115 files of `prereg/FREEZE_v0.2.json` are
  byte-identical (SHA-256) to their manifest entries. Against commit `9aa26bb` only this file and two v0.6 development
  tests (`tests/test_v06_boundary.py`, `tests/test_v06_plasmode_boundary.py`) changed; everything else is new, under
  `audit/v06/confirm/`, `audit/v06/indep/` and `tests/test_v06_confirm_*.py`, `tests/test_v06_indep_*.py`.
- **Version trace:** committed as `789dace60b7ed67f6308dc457cd86201a180792d` and pushed to `origin/main` with the
  author's approval (2026-12-06); local and remote `main` were identical after the push.

### A.11 Implementation status at the phase-2 closure (2026-12-07)

- **Implemented and tested in phase 2:** A27–A39b and A45 (F6), with blocks 6 and 7, outcome 2's descriptive report,
  the section "Further descriptive analyses (§3.3)" and the section "Interpretation" (§4), under the author's decisions
  Q1–Q3 (phase 2a), 2b-1 to 2b-6 and A35 (a) (phase 2b). Conformance fixes made in phase 2: H3 and H2 can no longer be
  skipped silently (the analysis refuses records that are not full world records, and the report refuses a valid
  outcome without H3 or H2 data unless F6 withheld them); a broken H2 identity is an invalid run with its own code.
- **Phase-1 files changed to plug phase 2 in:** `confirm/arms.py`, `attempts.py`, `fidelity.py`, `frozen_register.py`,
  `primary.py`, `report.py`, `runner.py`, `seeds.py` (the `perm` role, 2b-1) and the docstring of `indep/__init__.py`.
  The phase-1 test methods rose from 396 at commit `789dace` to 401; two seed tests were renamed for the 1,473 seeds,
  each with its updated counterpart, and no other phase-1 test was removed.
- **The closure inventory of the validation path (P1):** 127 files at the phase-1 closure, 143 now: 12 new v0.6 modules
  and four frozen v0.5 files (`audit/v05/t2.py`, `audit/v05/runner/__init__.py`, `audit/v05/runner/arms.py`,
  `audit/v05/runner/variants.py`), all listed in `prereg/v05/FREEZE_v0.5.json` with equal hashes; no `params` access or
  reference to `support_degrees_from_world` outside the register.
- **Test evidence:** the designer's run of 34 test modules: 698 tests, all passed (the 17 phase-1 modules with 401
  tests; phase 2a with 96, `tests/test_v06_pairs.py` included; phase 2b with 114; and 87 tests of the four frozen v0.5
  test modules that cover the reused T-2 functions).
- **Limits of this evidence:** synthetic label and reliability fixtures and local bare repositories; the real
  `SealedLabels`, real labels and the real behaviour of GitHub are not yet verified; no real label or real AUC was
  computed. The full analysis took about 80 seconds for two worlds, so roughly 20 minutes is expected for 30 worlds
  (an estimate, not a measurement).
- **Frozen files:** the 225 files of `prereg/v05/FREEZE_v0.5.json` and the 115 of `prereg/FREEZE_v0.2.json` are
  byte-identical to their manifest entries; against commit `789dace` no file under the frozen paths changed.
- **Phase 3 remains:** A48–A60 (the post-run recomputation, the gate, the commands with the canonical run manifest and the
  failure package, the smoke test, the pre-freeze check with `PROVENANCE_v0.6.json`, the manifest, the version lock) and
  the truth-free development counts of contested atoms at F = 4 (§3.3).
- **Version trace:** committed as `a3097901156a1c61c398a2a0cab840fb208b48cc` and pushed to `origin/main` with the
  author's approval (2026-12-07; 41 files); local and remote `main` were identical after the push. A commit cannot carry
  its own id, so this line enters with the next approved commit.

### A.12 Implementation status at the closure of part 3a (2026-12-07)

The author accepted the closure of part 3a on 2026-12-07 and approved a separate local commit containing this
record. The approval does not cover a push, parts 3b and 3c, the freeze, the salt or the confirmatory run.

- **Implemented and tested in part 3a:** A56, A57 and A60, under the author's decisions 3a-1 to 3a-3 (a) and their
  completions (§8 steps 10.5 and 12).
  - A56: the commands `test`, `report` and `reproduce`; the canonical run manifest; the immutable failure package;
    the receipt as an integrity gate; the run log.
  - A57: development mode with its allowlist.
  - A60: the version lock.
  - The completions: the clean-tree check over ignored paths, with only the run log exempt; the bytecode chain; the
    reproduce log outside the repository; the eleven platform fields and `runtime_environment`, computed before the
    start.
- **New files:**
  - code: `audit/v06/confirm/run_v06.py`, `runlog.py`, `package.py`, `dev_v06.py`;
  - tests: `tests/test_v06_confirm_run.py`, `tests/test_v06_confirm_run_e2e.py`;
  - `.gitignore` gained the line `run/v06/RUN_LOG.jsonl` (3a-1).
- **Phase-1 files changed:**
  - `confirm/attempts.py` and `runner.py`: the callbacks for the start, the seeds and the progress, and the hashes of
    each world and encoding;
  - `chain.py`: the clean-tree check over ignored paths (N2);
  - `frozen_register.py`;
  - tests `test_v06_confirm_boundary.py` and `test_v06_confirm_chain.py`.

  The test methods of the 17 phase-1 modules rose from 401 to 417 (16 added, none removed).
- **The closure inventory of the validation path (P1):** 148 files (143 at the phase-2 closure). No `params` access
  and no reference to `support_degrees_from_world` lies outside the register.
- **Test evidence:**
  - The designer's run of 36 test modules gave 832 tests: 828 passed, 1 failed and 3 were skipped. The split by part:
    417 in the phase-1 modules, 96 in phase 2a, 114 in phase 2b, 118 in part 3a, and 87 in the four frozen v0.5 test
    modules.
  - The one failure was in a test oracle, not in the code: the oracle hard-coded the module prefix `tests.` and so
    depended on the way the tests are called. After the fix, the five modules that refer to the runner module were
    run again and passed: `test_v06_confirm_run`, `test_v06_confirm_run_e2e` and `test_v06_confirm_boundary` in both
    ways of calling, 152 tests; then `test_v06_confirm_chain` and `test_v06_confirm_seal`, 91 tests (one skipped).
  - The three skips, with their reasons:
    - a file name containing a line end cannot exist on Windows; the parser is tested on synthetic NUL-separated
      output instead;
    - two symbolic-link cases could not be created without the privilege, on Windows error 1314; the code path was
      read, not executed.
  - The Windows junction and hard-link cases ran.
- **Limits of this evidence:**
  - only synthetic fixtures, synthetic worlds, local repositories and stand-in truth readers were used;
  - the real `SealedLabels`, real labels and the real behaviour of GitHub are not verified;
  - `test` was never run on the real repository;
  - `reproduce` was not tried on another platform.
- **Frozen files:** the 115 files of `prereg/FREEZE_v0.2.json`, the 177 of `prereg/v03/FREEZE_v0.3.json` and the 225
  of `prereg/v05/FREEZE_v0.5.json` are byte-identical to their manifest entries. Against commit `a309790`, only files
  under `audit/v06/confirm/` and `tests/test_v06_*` changed among the frozen paths.
- **Decided after the evidence of part 3a; implemented after this commit:**
  - the index flags and caches (§8 step 10.5);
  - the run log at receipt, with `run_log_sha256` and `run_log_byte_length` in the Independent session's own record
    (§8 step 12).

  The code in this commit does not yet implement them.
- **The real repository's ignored paths (author's decision, 2026-12-07):**
  - Archived: the four Truth_Gate logs and the nine development outputs under `run_dev/` were copied raw to an archive
    directory outside the repository. The copy kept their relative paths and their time stamps, and recorded each
    file's size and SHA-256; source and copy are equal. The archive record belongs to no git repository and to no
    validation manifest. Nothing was deleted.
  - To be cleaned later: the 152 `.pyc` files, at the last N2 cleaning before the real run.
- **Open finding (designer, 2026-12-07; reported to the author):** git never lists a path with a `.git` component.
  - `run_dev/` holds 1,150 directories `tmp*/.git/objects`, dated 2026-11-22 to 2026-12-01, with 24,296 files
    (about 2.8 MB). The ignored-path check did not see them, and neither did the inventory that git produced.
  - The files of `run_dev/` outside those directories number exactly 13.
  - The author decides whether the clean-tree check is completed by a walk of the file system, and what happens to
    these directories.
- **Phase 3 remains:**
  - the implementation of the two decisions above;
  - 3b: the gate A49–A55, code and tests only; the certification of §6.3 runs after the repairs of the blind review;
  - 3c: A48 (F3), A58 (the pre-freeze check with `PROVENANCE_v0.6.json`), A59, and the truth-free development counts
    of §3.3.
- **Version trace:** a commit cannot carry its own id, so the id of the 3a commit enters with the next approved commit.

### A.13 Implementation status of the follow-up to part 3a (2026-12-07)

This record covers the integrity layer decided after the 3a commit. The 3a commit and its record A.12 are left
unchanged.

- **Version trace of part 3a:** committed locally as `097ef23c42f273810e0567e084c903734016a253` with the author's
  approval (2026-12-07; 14 files). It was not pushed: `origin/main` remained `a309790`.
- **Implemented and tested (§8 step 10.5 and step 12):**
  - the index flags and caches: only the tag `H` is permitted, and the status and listings run with `core.fsmonitor`
    and `core.untrackedCache` off;
  - the file-system audit, as a third clean-tree check after the status (code `CHAIN_FS_AUDIT`, in both modes);
  - the run log at receipt:
    - the five-field record in the canonical form;
    - the library helper that writes `RECEIPT.json` and copies the record to `run/v06/RECEIPT_RECORD.json`;
    - the checks of `report` and `reproduce`: the shared fields, the prefix hash, the line boundary and the
      additional records. `reproduce` also requires the record and the log to be tracked.
  - The final hash of the published log is the Independent session's own record and needs no code.
- **Files changed:** `audit/v06/confirm/chain.py`, `package.py`, `run_v06.py`, `runlog.py`; tests
  `test_v06_confirm_chain.py`, `test_v06_confirm_run.py`, `test_v06_confirm_run_e2e.py`. No new module; the closure
  inventory of the validation path (P1) stays at 148 files.
- **Test evidence:**
  - The designer's run of the same 36 modules gave 881 tests: all passed, 4 skipped. `test_v06_confirm_chain` rose
    from 77 to 107 tests and `test_v06_confirm_run` from 105 to 124; the counts of the other modules are unchanged.
  - The test the author required ran and passed. In it, `git ls-files -f` shows the FSMonitor-valid mark; the
    default `git status` misses the change; the chain check catches it in both modes. It was run with Git for
    Windows 2.56.1 and a `sh` hook.
  - The four skips, with their reasons:
    - a file name containing a line end cannot exist on Windows;
    - three symbolic-link cases could not be created without the privilege, on Windows error 1314.
  - The junction, hard-link, nested `.git`, `.git` file, root `.git` file, unmerged-entry, assume-unchanged and
    skip-worktree cases ran.
- **Limits of this evidence:**
  - the limits of A.12 still apply;
  - the FSMonitor case was tried with one git version and one hook;
  - the alternate data streams of NTFS are listed neither by git nor by `os.scandir`, so the file-system audit does
    not see them. A Python import reads only a file's main stream.
- **Frozen files:** 115, 177 and 225 entries, byte-identical. Against `097ef23`, only the eight files of this
  follow-up changed (the seven above and this file).
- **The designer's answers to the coder's questions:**
  - A blank line in the run log fails the prefix check, because `RunLog.append` never writes one.
  - A run directory outside the repository fails in `reproduce` (fail-closed).
  - A failed prefix check is reported under the code `RECEIPT_RECORD`, since it is the receipt's guarantee; the
    structural check of the published log keeps its code `RUN_LOG_PUBLISHED`.
  - The audit names the first unexpected entry, for example `run_dev` before a nested `.git` inside it, and fails
    either way.
- **The archive of the 1,150 object stores:**
  - It is a separate operation from the 13-file archive, with its own `ARCHIVE_MANIFEST.json`, outside the
    repository: 24,296 files and 2,455,944 bytes.
  - Each file's size, SHA-256 and time stamp are equal in source and copy, and so are the directories' time stamps.
    The archive holds exactly these files.
  - The sources are kept until the last N2 cleaning.
  - A correction to A.12: its "about 2.8 MB" was the size of the whole of `run_dev/`; the object stores alone hold
    about 2.46 MB.
- **Remaining:** parts 3b and 3c, each needing the author's approval.
- **Version trace:** the id of this follow-up commit enters with the next approved commit.
  - **Recorded afterwards:** the follow-up was committed locally as `51cca0fbf547abc75236fec378f68bd195b8e783` with
    the author's approval (2026-12-07; exactly 8 files; parent `097ef23`). It was not pushed: `origin/main` remained
    `a309790`. This line enters with the next approved commit.

### A.14 Implementation status of part 3b, the gate (2026-12-08)

This record covers the gate's code and tests (A49–A55) as approved by the author on 2026-12-07 (§6.3, "The design of
part 3b" and "Completions of the implementation specification"; §10). No certification run, no dry run on the real
worlds, no freeze and nothing of part 3c took place.

- **Implemented and tested:**
  - `audit/v06/gate/common.py`:
    - the midrank u, the plus and null labels and the repair (D2);
    - the five-key samples (D1), the minus sample, the control and the outside branch (A53, D4);
    - the immutable stored structures (D5);
    - the judge with the seven-point validation (D3).
  - `audit/v06/gate/h1_study.py`: one criterion, the plus, minus and null worlds, the control, 100 samples and base
    seed 20261105.
  - `audit/v06/gate/certify.py`: `h1` and `h1 --verify`, and the GATE_TOOL.json writer (D6). It does not import the
    v0.2 base driver.
  - `audit/v06/gate/lock.py` (A54, D7):
    - the frozen check of `truth_gate/`, `kapi/` and `protocol/`;
    - the three identity checks of the tag;
    - the certificate fields;
    - every GATE_TOOL.json field, one problem per field.
  - `audit/v06/gate/dryrun.py`: the seven steps of the structural dry run, then the `sys.modules` check of A50.
  - `audit/v06/confirm/worldpath.py`: the one implementation of `_generate`, `_encode` and `EncodingScopeError`.
    `attempts.py` re-exports these objects.
- **Files:** 16 new and 4 changed.
  - New: `audit/v06/confirm/worldpath.py`; the six files of `audit/v06/gate/` (`__init__.py`, `certify.py`,
    `common.py`, `dryrun.py`, `h1_study.py`, `lock.py`); nine test modules `tests/test_v06_gate_{boundary,common,dryrun,judge,lock,streams,thresholds,tool,worldpath}.py`.
  - Changed:
    - `audit/v06/confirm/attempts.py`: the mechanical refactor;
    - `audit/v06/confirm/frozen_register.py` and `tests/test_v06_confirm_boundary.py`: the register;
    - this file.
  - `attempts.py` is in none of the freeze manifests; this was checked before it was changed.
- **P1 and A50:**
  - The closure inventory of the validation path grew from 148 to 154 files: five files of the gate and
    `worldpath.py`.
  - The closure of the gate's two roots is recorded file by file in the register (`GATE_CLOSURE_FILES`). The test
    requires the real closure to equal that list: the acceptance is this agreement, not a count. The observed size
    was 107 files.
  - The closure reaches no forbidden module: neither `seal`, `sealed_labels` nor `sealed_eligibility`, neither
    `confirm/runner.py` nor the `audit/v05/runner/` package, and not the plasmode. It does not contain
    `confirm.attempts` or `confirm.t2`.
  - No `.params` access and no reference to `support_degrees_from_world` were added.
  - `dryrun.py` is a command outside the closure. A test shows it adds only itself.
  - `confirm.access` is in the closure. No gate module names it. With its functions replaced by functions that raise,
    the gate builds its structures and draws every sample without a call.
  - A fresh process loads no forbidden module.
- **The one implementation of the world path:** the test is object identity, not equal results.
  - `attempts._generate`, `attempts._encode` and `attempts.EncodingScopeError` are (`is`) the objects of
    `worldpath.py`, and the default hooks and the gate use the same objects.
  - An AST scan of `confirm/` and `gate/` finds one definition of each.
  - `worldpath.py` imports neither `attempts.py` nor a gate module.
- **The tag identity:** in the local kapi-oss checkout (HEAD `41967f5`), `git cat-file -t refs/tags/v0.5.1` printed
  `tag`, the tag object was `f45d5c6078e93f895f2488497ede110f5b506709` and the peeled commit was
  `0aed4249f9023a449ee7efc86d17c090777f5eac`. The trees were identical to the tag and clean, and the full lock passed.
  The tests also cover a lightweight tag, a tag re-created on the same commit and a moved tag, each refused.
- **The judge's two outcomes (D3), kept apart as the author required:**
  - Through Truth_Gate v0.5.1's real `evaluate_detailed`, a malformed sample and the noise and zeros probes give FAILS
    with no error.
  - An exception injected into `h1_test` or into `component_aucs` gives a hard UNDEFINED, not FAILS.
  - The judge returns a plain `bool` on every fixture path, never `None`.
- **The designer's review:** it found the code consistent with this text and asked for two repairs, both made:
  - R1: the version lock checks every GATE_TOOL.json field of D6, one problem per field: the flags, the verdict
    against the certificate, the outside report, the file table, `tag_check` and `python`;
  - R2: the count of the gate's closure was replaced by the recorded file list.
- **Test evidence:**
  - The designer's run of the 36 modules of A.13 and the nine gate modules gave 1075 tests: all passed, 4 skipped.
  - The gate modules hold 194 tests and none is skipped: common 39, judge 23, streams 13, lock 48, tool 13,
    dryrun 17, boundary 19, thresholds 6, worldpath 16.
  - The four skips are those of A.13: a file name with a line end, and three symbolic-link cases without the
    privilege.
  - The counts of the other modules are unchanged.
- **Limits of this evidence:**
  - The real study path was not run. The thirty development worlds were not built in any test, the dry run was
    tested on a fixture study only, and `real_structures()` has not run under the leak guard. Whether it opens a
    file or imports late under the guard will first be seen in the approved dry run.
  - The driver's `cli.main` path was tried only with a fixture study. The fixture certificate need not be
    FALSIFIABLE.
  - One platform only.
- **A disclosure:** before the author's explicit approval, in the window that the author later corrected (§10), the
  coder followed the designer's first specification. That specification asked for an equivalence test against
  `attempts` and so implied generating a world. Under it, the coder built development draw 0 once under the leak
  guard in a scratch script outside the repository: the guard log was empty and the build took about 4 s. An early
  test also generated draw 0 twice. Both were truth-free: no label was read. Both were removed, and the object
  identity test replaced the equivalence test.
- **Byte code:** some earlier tests start a Python subprocess without `-B`. These are
  `test_v06_confirm_boundary.py` and `test_v06_confirm_run.py` (both from before part 3b). They write `.pyc` files for
  changed modules into the git-ignored `__pycache__` directories; after the full run these were `attempts` and
  `worldpath` under `audit/v06/confirm/`. The last N2 cleaning removes them, on the author's word.
- **Frozen files:** 115, 177 and 225 entries, byte-identical. No frozen path differs from `51cca0f`.
- **Remaining:** each of these needs the author's approval:
  - the commit of part 3b;
  - the dry run on the 30 real development worlds;
  - part 3c;
  - then the smoke test, the blind review and its repairs, the certification, the freeze, the salt and the run.
- **Version trace:** the id of the 3b commit enters with the next approved commit.
  - **Recorded afterwards:** part 3b was committed locally as `84bbc09bd4bb48e63b0b913f705e88c8e9cfd6dc` with the
    author's approval (2026-12-08). The commit holds exactly 20 files (16 new, 4 changed), +3948/−36, and its parent
    is `51cca0f`. Before the commit, these were checked:
    - HEAD was `51cca0f`;
    - the staged set was exactly the 20 files;
    - no `.pyc`, `run/v06`, `run_repro` or `.git/tesaron-v06` entry was staged;
    - no frozen path changed: 115, 177 and 225 entries, byte-identical;
    - no staged file holds a CR.

    It was not pushed: `origin/main` remained `a309790`. The `.pyc` cleaning stays a separate N2 step. This line
    enters with the next approved commit.

### A.15 Implementation status of part 3c-1, the pre-freeze, freeze and development-count tools (2026-12-08)

This record covers the five tools of part 3c-1 and their fixture tests, as authorized by the author on 2026-12-08 (§9,
"Part 3c-1"; §10). No real development count, no reproduction, no dry run of the gate, no freeze and nothing of part
3c-2 took place.

- **Implemented:**
  - `audit/v06/prefreeze_check.py` (A58): the six checks, which can be run one by one, with `--only` for the
    reproduction. The subcommand `provenance --write` is the one write into the repository. Exit codes 0, 1 or 2.
  - `audit/v06/freeze.py` (A59):
    - `manifest_files` over the paths of §9;
    - `verify`, with H(W) = H(I) = H(M) and mode 100644 for every path; with `--coverage`, the manifest set equals the
      walked set and the tracked set;
    - `write`, which refuses without `--authorized-freeze` and never overwrites. The flag is a safety catch against an
      accidental write, not an authorization or a user's identity; the freeze approval stays external (§9);
    - git called with the caches off and without optional locks.
  - `audit/v06/clone_verify.py` (A59):
    - a local clone over the `file` protocol, without hard links, in a temporary directory;
    - the given 40-character commit, which the clone's HEAD must equal;
    - the clone's own verifiers, with `-B` and the clone as the only import path: v0.6 with coverage, then v0.5, v0.3
      and v0.2;
    - the core hash printed and compared with `--expect-core`.
  - `audit/v06/provenance.py`: the table and the deterministic generation only.
  - `audit/v06/devcounts.py`:
    - the worlds of draws 0–99, each taken only from `gate.common.world_record(i)`;
    - from `confirm.structure.fold_report`, only `n_claims` and `contested_atoms`;
    - the gate summary over draws 0–29;
    - the output outside the repository, judged by the mechanics of `--repro-log` for a new file, with its SHA-256
      printed;
    - the command accepts only `--n 100`.
- **Reused, not copied:**
  - from `audit.freeze`: `write_manifest`, `verify_manifest`, `load_manifest`, `sha256_file`, `core_hash` and
    `_expand`;
  - `audit.prefreeze_check.gate_file_hashes` and `staged_blobs`;
  - `audit.v03.prefreeze_check.first_difference`, which is type-exact: different types are a difference;
  - part 3b's `lock.check_checkout`, `check_certificate_fields` and `check_gate_tool_fields`, and `certify.checkout_root`;
  - `gate.common.world_record` and `confirm.structure.fold_report`;
  - `audit.v06.allowlist.validate`.

  One mechanism runs in parallel: the output-path guard of `devcounts` follows `run_v06.repro_log_problem`. Importing
  that function would have brought the runner's side into the tool's closure, and moving it to a shared module would
  have changed `run_v06.py`, which was not authorized.
- **Files:** 13 new.
  - The tools: `audit/v06/{prefreeze_check,freeze,clone_verify,devcounts,provenance}.py`.
  - The tests: `tests/test_v06_{freeze_tool,freeze_clone,provenance_table,prefreeze_checks,prefreeze_boundary,devcounts_tool,devcounts_purity}.py`
    and the helper `tests/test_v06_prefreeze_fixture.py`, which holds no test.
  - Besides them only this file changed. No existing file changed, and the validation inventories (`CLOSURE_FILES` 154,
    `GATE_CLOSURE_FILES` 107) are unchanged.
- **The provenance table:**
  - 45 records for the 22 (row, status) markers of the rows of this appendix, in exact agreement: none missing, extra
    or duplicated. The markers are counted in the table rows only, never in the prose of the records.
  - Every function is defined exactly once, found through the AST.
  - The hashes of the frozen records equal those of the latest earlier manifest.
  - **Designer's readings:**
    - A27's `(reuse)` covers the two functions in parentheses, so A27 has five records.
    - A15 adds no record for `Context.from_world`: it carries no marker there and is A5's.
    - A59 names no function of its own. By the row-exact rule of §9, its frozen records are the functions that
      `audit/v06/freeze.py` and `audit/v06/clone_verify.py` use directly.
  - **The row-exact rule (author, 2026-12-08, option (a); §9):** P(r) = D(r) for A58 and A59, in both directions.
    - A58 has five frozen records: `gate_file_hashes`, `first_difference`, and `load_manifest`, `sha256_file` and
      `verify_manifest` of `audit.freeze`.
    - A59 has seven: `_expand`, `core_hash`, `load_manifest`, `sha256_file`, `verify_manifest` and `write_manifest`
      of `audit.freeze`, and `staged_blobs`.
    - `devcounts.py`'s set is empty, and this is tested.
    - The designer's independent AST scan, with the aliases resolved, gave the same sets in both directions.
- **The output of the development counts, with the encodings forced by the integer-only allowlist:**
  - `median_twice` is the sum of the two middle values, which stays exact.
  - `all_at_least_two` is 1 or 0.
  - `omega_percent` is 100.
  - Draws and folds are objects keyed by their index.
  - `runtime_seconds` is the one float and the one ignored path.
- **The designer's review** found the tools consistent with this text and asked for repairs, all made:
  - R1: A59's records follow the mechanical rule above.
  - R2: three permanent tests compared the working tree with HEAD. They were removed, because that comparison
    belongs to the review and would break at a legitimate change in part 3c-2. The invariants of the closures and the
    register remain.
  - R3, after the author's decision (b) and then (a) on the frozen helpers: the provenance table follows the row-exact
    rule, and the test of R1 became the general P(r) = D(r) test with the empty set of `devcounts`.
- **Test evidence:**
  - The designer's run of 52 modules (the 45 of A.14 and the seven new ones), after R3, gave 1335 tests: all passed,
    5 skipped. The run before R3 gave 1326.
  - The new modules hold 260 tests: `freeze_tool` 33, `freeze_clone` 21, `provenance_table` 48, `prefreeze_checks` 78,
    `prefreeze_boundary` 14, `devcounts_tool` 50, `devcounts_purity` 16.
  - The skips are the four of A.13 and one new one: a file symbolic link cannot be created without the privilege. The
    same condition is tested with a real junction and with a patched reparse attribute.
  - The counts of the earlier modules are unchanged.
- **The purity of the development counts:**
  - **Static:** the closure reaches none of `seal`, `sealed_labels`, `sealed_eligibility`, `confirm/runner.py`,
    `audit/v05/runner/` or the plasmode, and the source names no AUC, judge or access name.
  - **AUC code is in the closure,** through `gate.common`, `confirm.values`, `confirm.h1`, `confirm.arms` and
    `audit.v06.auc`, and is not reported absent.
  - **At run time:** the AUC entry points, `confirm.values`, `h1_test`, `judge_h1` and the truth access were replaced
    by functions that raise. The tool ran 100 fixture draws with no call. Separate tests show that the replacements do
    fire, and that an AUC call by the tool would be caught.
  - **In a fresh process:** no forbidden module is loaded.
- **No side effects:**
  - Every writing test ran in a fixture repository.
  - On the real repository, the before-and-after comparisons hold: HEAD, the index digest (972 entries), the status
    with ignored files, and the listings of `audit/v06`, `prereg/v06` and `tests`. `prereg/v06/` still holds its ten
    files.
  - `freeze write` without the flag returned 2. `devcounts` refused `prereg/v06/DEV_COUNTS_F4.json`. In both cases no
    world was built and nothing was written.
- **Read-only state of the real repository, as expected before the certification:**
  - `--gate` reports the missing GATE_TOOL.json; the version lock passed on the real kapi-oss checkout.
  - `--status` reports the draft status line.
  - `--tracked` reports the new files as untracked until they are committed.
  - `--earlier` passes.
  - `--provenance` reports only the missing `PROVENANCE_v0.6.json`.
  - `--reproduce` was not run.
- **Limits of this evidence:**
  - no real run took place: the counts, the reproductions and the dry run;
  - `clone_verify` was tried on fixture repositories only;
  - the file-symlink case is skipped on this machine;
  - one platform only.
- **The frozen helpers, resolved by the author's decision:** the designer observed that the tools also call frozen
  helpers that were not rows of this appendix: `audit.prefreeze_check.gate_file_hashes` and `staged_blobs`, and
  `audit.v03.prefreeze_check.first_difference`.
  - The author chose function-level records (option (b)) and then the row-exact rule (option (a)).
  - The reason: the manifest shows which code is frozen. Provenance shows which function is used under which
    normative row. Neither replaces the other.
  - A58 and A59 now carry the markers, and the records follow the rule.
- **Frozen files:** 115, 177 and 225 entries, byte-identical. No frozen path differs from `84bbc09`.
- **Remaining:** each of these needs the author's approval:
  - the closure and commit of part 3c-1;
  - the three real runs of S6;
  - the transfer of the development counts into `prereg/v06/`;
  - the F3 instructions and part 3c-2;
  - then the smoke test, the blind review, the certification and the freeze.
- **Version trace:** the id of the 3c-1 commit enters with the next approved commit.
  - **Recorded afterwards:** part 3c-1 was committed locally as `cbe707d80d2d656695eee9da10b215f4b7f1fd63` with the
    author's approval (2026-12-08). The commit holds exactly 14 files (13 new, 1 changed), +4531/−6, and its parent is
    `84bbc09`. Before the commit, these were checked:
    - HEAD was `84bbc09`;
    - the staged set was exactly the 14 files;
    - every staged blob, and afterwards every committed blob, equals the SHA-256 recorded before the approval;
    - no `.pyc`, run, manifest, provenance or development-count file was staged;
    - no frozen path changed: 115, 177 and 225 entries, byte-identical;
    - no staged file holds a CR.

    The earlier commits are unchanged. It was not pushed: `origin/main` remained `a309790`, four local commits
    behind. This line enters with the next approved commit.

### A.16 Implementation status of the follow-up to part 3c-1: keeping the reproduction's evidence (2026-12-08 to 2026-12-13)

This record covers the option `--keep-dir` of the pre-freeze check, its fixture tests, and the repairs after three
independent reviews. All of it was authorized by the author (§9, "The follow-up to part 3c-1" and "After the
independent review"; §10). No real reproduction, no development count and no dry run of the gate took place.

- **Implemented, in `audit/v06/prefreeze_check.py` (A58):**
  - **The option:** `--keep-dir PATH`, valid only when the reproduction check runs.
  - **One file per command (R9, G-1, H-2).** The names are counted over all `--only` options, an abbreviation
    included, by the action `_OnlyAction` (`only_given`). The last list still wins without `--keep-dir`. These are
    refused with exit code 2 before any check, any child process and any folder:
    - no `--only`;
    - several names, or a repeated name;
    - a name that is not a reproduced file.
  - **The path:**
    - The path check is `audit.v06.devcounts.output_problem`, loaded only when the option is used, through
      `_output_problem` (R5).
    - The target is checked in `main` before any check, in `check_reproduce` before the rerun, and once more just
      before `os.mkdir`, which never overwrites.
    - A folder that cannot be resolved, created or checked again is an error: exit code 2, and the command stops (R4).
  - **The evidence:**
    - The folder holds `produced.json`, `stdout.txt` and `stderr.txt`, and it is the rerun's working directory.
    - The child writes its stdout and stderr straight into the two files, which are opened with exclusive creation.
    - The child's environment, a copy, also holds `PYTHONUNBUFFERED=1` (R3), so a timed-out child keeps what it had
      written to stdout.
    - Nothing is deleted in this mode.
  - **Failures and exit codes, as in the table of §9 (F-3, G-5):**
    - a caught `OSError` or `ValueError`: exit code 2;
    - another `Exception`: a traceback and status 1;
    - a `KeyboardInterrupt`: a traceback and the interrupt status;
    - `SystemExit(n)`: status n;
    - a difference or a timeout: a problem, exit code 1.

    An exception stops the command.
  - **The line on the evidence (R7, G-2).** It names only the folder that this run created, or says that it created
    none. It goes to stdout after a success or a problem, and to stderr after an exception.
  - **The end of stderr in a failure message** is decoded in both modes with the same encoding and line endings
    (R6).
  - **Without `--keep-dir`, nothing changes:**
    - a temporary directory, deleted afterwards;
    - the same messages, through the helper `_judge` that both modes use;
    - the same exceptions.

    `check_reproduce` and `run_checks` gained only keyword parameters.
- **Unchanged:**
  - the code: `compare_documents`, `strip_paths`, the three classification lists, `TIMEOUT`, the other five checks
    and `write_provenance`;
  - the tests pin the AST digests of `compare_documents` and `strip_paths`, taken from `cbe707d`;
  - no new frozen function is used: A58 keeps its five provenance records, and the row-exact test holds;
  - the validation inventories (`CLOSURE_FILES` 154, `GATE_CLOSURE_FILES` 107).
- **P1:**
  - **Statically:** the closure of `prefreeze_check` holds `audit.v06.devcounts`, because `import_closure` also reads
    imports inside functions. It reaches no forbidden module.
  - **At run time:** importing the tool loads neither `audit.v06.devcounts` nor `audit.v06.gate.common`. In fresh
    processes, both paths, with `--keep-dir` and without it, load no forbidden module.
- **The places where the tool writes,** an exact set in the tests:
  - `write_provenance` (`open`), the one write into the repository;
  - outside the repository, `_rerun_and_keep` (`os.mkdir`) and `run_in_fresh_interpreter` (`open` with `"xb"`).

  The test for the absence of deletion reads every function and class method on the keep path, `compare_documents`
  and `strip_paths` included. It counts every reference to a forbidden name, not only calls. It excludes the one
  temporary directory of the mode without `--keep-dir` by its place. Self-tests show that it catches an addition to
  each scanned function (R8, G-6, H-1).
- **Files:**
  - changed: `audit/v06/prefreeze_check.py`;
  - changed: `tests/test_v06_prefreeze_boundary.py`, for the import inventory, the write sites, P1 on both paths and
    a read-only test on the real repository;
  - changed: `tests/test_v06_prefreeze_checks.py`, for one expectation: `run_checks` passes `keep_dir`;
  - new: `tests/test_v06_prefreeze_keepdir.py`;
  - and this file.
- **The reviews and repairs:**
  - **The designer's review of the first version.**
    - R1: an unexpected exception is no longer recorded as a problem with the next file tried.
    - R2: the absolute path is printed.
  - **The first independent review** (task `tesaron_v06_keepdir_review1`). The verdict was "accept after repairs",
    with F-1 major and F-2 to F-9 minor.
    - The author decided F-2 (a), F-3 (a), the repairs R3–R8, a second review, and, separately, R9 (a).
  - **The second independent review** (`tesaron_v06_keepdir_review2`). The verdict was "accept after repairs".
    - R3–R8 and R9 are carried out, and F-1 and F-4 to F-9 are fixed.
    - G-1 was major; G-2 to G-6 were minor.
    - G-1, G-2 and G-6 were repaired as the completion of R9, R7 and R8; G-3 to G-5 corrected the text.
  - **The third independent review** (`tesaron_v06_keepdir_review3`, the author's choice (a)). The verdict was
    "accept after repairs", with six minor findings.
    - G-2 and G-4 are accepted; G-1, G-3, G-5 and G-6 are partly accepted.
    - H-1, H-2 and H-5 were repaired as the completion of R8, R9 and F-3; H-3, H-4 and H-6 corrected the text.
    - No fourth review was held, because all six findings were minor.
  - **For each review:**
    - the inputs were read-only, and every input equalled its SHA-256 manifest afterwards;
    - the reviewer's transcript was checked: no path outside the task folder, and writes only in `out/`;
    - the third reviewer ran `git status`, `git log` and `git remote` once in the input clone, against its
      instructions. Only the time and the read-only attribute of `.git/index` changed (§10).
  - **The designer's errors, found by the reviews and corrected:**
    - the first statement of the static evidence for F-2 (§9, "Recorded errors");
    - the first description of R1, "exit code 2 for every exception", which held only for `OSError` and
      `ValueError` (F-3, G-5).
- **Test evidence:** the designer's runs of 53 modules on the final code: the 52 of A.15 and `test_v06_prefreeze_keepdir`.
  - The run before this record was written gave 1477 tests: all passed, 5 skipped, the five of A.15. The run after it
    is recorded with the commit.
  - Against A.15: `prefreeze_keepdir` has 138 tests (new) and `prefreeze_boundary` 18 (was 14); the other counts
    are unchanged (1335 + 4 + 138 = 1477).
  - The earlier full runs are not closure evidence, because they were made before later repairs or text: an
    unfinished run stopped when the author paused the work, and a run of 1405 tests after R1 and R2.
- **No side effects:**
  - Every writing test ran in a fixture repository or a temporary folder.
  - On the real repository, these were unchanged before and after the full runs:
    - HEAD `cbe707d` and the index digest;
    - the status with ignored and untracked files;
    - the 153 byte-code files that were there before;
    - the ten files of `prereg/v06/`.
- **Frozen files:** 115, 177 and 225 entries, byte-identical. No frozen path differs from `cbe707d`.
- **Limits of this evidence:**
  - no real reproduction took place;
  - the file-symlink case is skipped on this machine;
  - a `subst` drive was not tried, and its refusal rests on the `samefile` comparison of the shared function;
  - the absence of a process tree on the reproduction path is a static reading of the calls, not a proof at run
    time. The process checks of S6 carry it at run time;
  - one platform only.
- **Remaining:** each needs the author's approval:
  - the commit of this follow-up;
  - the final check of the S6 record layout and of its process checks;
  - the batch approval of the real S6 operations;
  - the transfer of the development counts;
  - F3 and part 3c-2;
  - the freeze, the salt and the certification.
- **Version trace:** the id of this follow-up's commit enters with the next approved commit.
  - **Recorded afterwards:** the follow-up was committed locally as `c4244065d268c945ea34272d7970e781c6ede8b7` with the
    author's approval (2026-12-13), with the subject "Tesaron v0.6: retain pre-freeze reproduction evidence". The
    commit holds exactly five files (four changed, one new), +2453/−34, and its parent is `cbe707d`. Before the commit,
    these were checked:
    - the staged set was exactly the five files, each with mode 100644;
    - every staged blob, and afterwards every committed blob, equals the SHA-256 presented for the approval;
    - no frozen path changed: 115, 177 and 225 entries, byte-identical;
    - no file of the set holds a CR.

    The earlier commits are unchanged. It was not pushed: `origin/main` remained `a309790`, five local commits
    behind. The approval was for the local commit only. That the tests of `--keep-dir` pass does not mean that a real
    reproduction or S6 has succeeded. This line enters with the next approved commit.
