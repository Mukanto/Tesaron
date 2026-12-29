# Tesaron v0.9 — adversarial design review

The central experiment is defensible. I would keep the two primary contrasts, the nominal one-sided level of 0.04 and the requirement that both pass. I would change the interpretation of Δ, two of the negative controls, and the rules for resolving numerical differences before implementing the gate.

Everything below follows from the supplied texts or from mathematical reasoning about them. I have performed no computation. Where a conclusion depends on material omitted from the note, I say so.

**Qualification concerning the owner's decisions.** Half of the performance of ρ is a relative benchmark. In particular, ρ need not be the best possible scoring vector for D. A pass would establish performance against the chosen reference in this generator. It would establish neither half of the attainable improvement nor half of the information available about reliability. Keep the personal-reliability arm.

---

# Findings

## F1 — Blocking — The proposed correction for Δ estimates the wrong quantity

**Place.** A §§4–5, B §4 line 210, §5 line 221, §6 N1-Δ, C §6.

**Mechanism.** There are at least three effects here.

1. The two members of a matched pair can receive similar degrees.
2. Persistent copying habits affect both the estimated degrees in A and the composition of signed statements in B.
3. With unequal personal reliabilities, copying also changes the reliability of the published reports and the relationship between agreement and correctness.

The all-assignment baseline destroys the alignment of degrees with all three. N1 retains the first two under a different reliability distribution and eliminates the third. Its expected Δ is therefore neither an estimate nor a bound on an additive nuisance term in the study's Δ.

There is also no reason to assume that the corresponding effect on Δ(ρ) is zero in the study. The relevant nuisance contrast would concern both terms of C4.

**Example.** Two equally reliable sources that frequently copy produce many single signed statements scored by the larger of their degrees. An estimator that recognizes these pairs can change OR AUC without distinguishing their marginal accuracies. With unequal reliabilities, the correctness of those same single statements depends on which member is the original. The effect can change magnitude or sign.

Subtracting a positive N1 mean from every study pair additionally treats an estimated control mean as a known constant.

**Consequence.** The proposed sensitivity line could appear to certify that C4 survives removal of the unearned contribution when it has removed no identified such contribution.

**Smallest repair.** Retain the original C4. Publish N1-Δ as a diagnostic. Remove its subtraction and its interpretation as a measured component of the study result.

I would add one descriptive comparison using the permutations already evaluated. Let \(\mathcal P\) contain the \(4!2^4=384\) assignments that send whole matched source pairs to whole matched source pairs, allowing either orientation. Define

\[
\Delta_P(d)=M(d)-\frac1{384}\sum_{\pi\in\mathcal P}M(\pi d).
\]

Report the contrast \(\Delta_P(S16)-\tfrac12\Delta_P(\rho)\) alongside C4, with the same descriptive interval. This requires no additional worlds.

Replace B §4's final paragraph and §5's subtraction bullet with:

> Matching and copying habits persist between A and B. Consequently, Δ can reward information about the composition of statements even when all marginal source reliabilities are equal. N1 measures this possibility under equal personal reliabilities. Its mean is neither an estimate nor a bound on this contribution in the study.
>
> As a descriptive sensitivity analysis, we also compute Δ using the 384 assignments that preserve matched pairs as blocks, including all within-pair exchanges. We report the resulting contrast against half of the corresponding reference value. This comparison preserves the grouping of degrees. It does not preserve their alignment with particular copying habits or identify a pure reliability effect. Neither diagnostic changes the verdict.

**Strongest objection to my choice.** Block permutation removes some legitimate information and retains some structural information. In particular, it still moves degrees between active and inactive pairs. The resulting comparison cannot isolate reliability learning. I prefer it because its intervention is precisely defined and operates on the actual study observations. If even that additional diagnostic is considered too costly, report N1 alone with the corrected interpretation.

---

## F2 — Blocking — Two gates assert an exact null that eligibility can disturb

**Place.** A §5, B §§4 and 6, E §§6 and 8.3.

**Mechanism.** There is an important distinction between the distribution of proposed pairs and that of eligible pairs.

For all proposed pairs, conditional independence gives

\[
E[a_s(B)\mid R,M,N,H,A]=\rho_s.
\]

This establishes the N1 raw-G null immediately. It also establishes the count-only raw-G null in N3 after averaging over personal reliability assignments and copying habits.

Eligibility conditions on some of the very B errors used in \(a_s\). E §8.3 proves that eligibility is independent of coverage and copying habits given personal reliabilities. It does **not** prove that the realized accuracy residual of a source has conditional mean zero.

For N3 the distinction is particularly concrete. Put \(n_{(k)}\) in increasing order and let \(B_0\) be the expected total centered number of correct core reports conditional on eligibility. The contribution from this selection to the expected count-only G is

\[
\frac{B_0}{8\cdot28}
\sum_{k=1}^{8}\frac{2k-9}{n_{(k)}}.
\]

The sum is strictly negative. Randomly assigning the counts does not cancel this term.

**Example.** Excluding a world in which every C head is correct and no R inference supplies a correct D statement preferentially removes positive accuracy residuals. A given residual changes the accuracy of a source with 131 reports more than that of a source with 139 reports.

For N1, exact cancellation after eligibility would require an additional argument concerning the symmetry of the core incidence pattern, the conditional residuals and the learned ranks. The supplied eligibility proof does not furnish it.

N7 is different. For a uniform permutation of a fixed degree vector, conditional on every eligible pair,

\[
E_\pi G(\pi\rho)=0,\qquad E_\pi\Delta(\pi\rho)=0.
\]

The fair mixture therefore gives exactly zero for both contrasts, even after eligibility selection.

**Consequence.** The expected size of the error in the N1/N3 zero assertions is probably negligible. That is a conjecture about magnitude. The error in calling the null exact is mathematical.

**Smallest repair.** G requires no mixed AUC component. Use all proposed pairs for the two raw-G controls.

> N1 and N3 raw G use all 1,000 proposed pairs in each experiment, including pairs ineligible for AUC evaluation. Their true means on this population are zero. N1 and N3 raw Δ and both N7 contrasts use the eligible pairs. N7 has exactly zero conditional mean for both contrasts on every eligible pair.

Keep the eligibility rule unchanged for the actual study.

---

## F3 — Blocking — The two computational routes do not yet define a unique acceptance decision

**Place.** A §§6–7, B §§6, 8 and 9, C §§2 and 4, D numerics.

**Mechanism.** The tolerance for learned degrees and the exactness requirement for G and Δ do not compose automatically.

A difference smaller than \(10^{-8}\) can change the ordering of two degrees rounded to \(10^{-9}\). G and Δ depend on ranks and ties. Agreement of the degrees within tolerance therefore does not imply exact agreement of the measures.

The text explicitly shares the first route's rounded anchor. It never says whether the second scoring route receives the first route's final degrees.

There is a second ambiguity. Step 7 accepts differences confined to M and its parts, whereas §9 stops on unresolved differences and §6 requires exact scores. The scope of each comparison needs to be explicit.

**Example.** One implementation gives two sources degrees 0.710000001 and 0.710000002. The other gives both 0.710000002. The tolerance succeeds. G changes whenever the sources have different realized accuracies. Two readers could reasonably accept or reject the run.

**Consequence.** A correct run could stop, or a discrepancy that changes a primary contrast could be excused by the degree tolerance.

**Smallest repair.** Use a staged comparison, extending the anchor convention already adopted.

> The recorded anchor and final degrees are those of the first route, using the numerics of the governing estimator specification. The second route independently computes its anchor and final degrees. Each component of each rounded vector must differ from the corresponding first-route component by at most \(10^{-8}\) in absolute value. After each comparison the recorded vector is supplied to both downstream routes. On identical input degrees, both scoring routes must agree exactly on the scores, G, Δ and the pair contrasts.
>
> The independent recomputation in §8.7 compares its independently estimated degrees under the same tolerance and recomputes the exact scoring results using the published degrees. Any change of ranks or ties in its independently estimated vector is also reported. The exception for differences in M and its parts applies only to §8.7. It never excuses a difference in eligibility, G, Δ, either contrast or the verdict. The two official runs remain subject to byte equality.

Add an explicit coverage table saying which requirements apply to each estimator, each copying version, gate experiments and study pairs.

The consequence of this repair is that the two routes test different stages independently. They do not demonstrate independently reproduced end-to-end rankings. The report should say this.

---

## F4 — Major — Several gate requirements test anticipated scientific results instead of implementation correctness

**Place.** A §5, B §6.

The following is my assessment of every named condition.

| Condition | Can fail with correct code? | Can pass with an important error? | Recommendation |
|---|---|---|---|
| N1 G | Yes, by sampling variation | Yes, systematic errors that do not correlate with marginal accuracy can survive | Keep, with F2 |
| N1 Δ | Yes, a genuine structural effect may exceed the limit | Yes, opposing errors may cancel | Diagnostic, remove veto |
| N7 C2/C4 | Yes, by sampling variation or actual finite-sample size distortion | Yes, permutation centering can survive substantial scoring errors | Keep |
| N3 G | Yes, particularly under the current exact-null interpretation | Yes, a leakage path unrelated to counts can survive | Keep, with F2 |
| N3 Δ | Yes, persistent coverage can legitimately affect statement composition | Yes, mean cancellation | Diagnostic, remove veto |
| T | Yes, in principle, through an unfavorable sample | Yes, many errors leave the reference comfortably positive | Keep as a smoke test |
| N6 | Yes, Δ of reversed ranks need not equal negative Δ | Yes, even a constant-output implementation can fail both tests | Strengthen with an exact G identity |
| P3 | Yes, both competitors are legitimate estimators | Yes, an error favoring S-16 helps it pass | Remove as a veto |
| P4 | Yes, the scientific effect need not be positive in both measures | Yes, an error that damages copying-on evaluation helps it pass | Remove as a veto |
| Generator diagnostics | Statistical diagnostics can fail by chance | Yes, finite diagnostics and two implementations can share misconceptions | Keep, with explicit inherited thresholds |
| N2, N5, B1, P1 | Cannot determine from the supplied definitions | Cannot determine | Incorporate their exact frozen specifications |

**Example.** A bug systematically depressing S-14's copying-on score could improve the gate results for both P3 and P4. Conversely, a correct improvement in S-14's implementation could prevent the study from proceeding.

**Consequence.** The current gate rewards some errors and makes the existence of the confirmatory study depend partly on reproducing desirable descriptive findings.

**Smallest repair.**

> N1-Δ, N3-Δ, P3 and P4 are reported diagnostics. Their results do not determine whether the gate passes. For both Δ diagnostics, 0.0012 is a prespecified scale for drawing attention to the result.

Add the following exact checks in the existing experiment.

> Rank reversal must give \(G(d^{rev})=-G(d)\). Equal degrees must give G = Δ = 0. For every fixed degree vector, the copying-on and copying-off versions must agree on D membership, D labels, D scores and D AUC. The S-14R degrees must agree between versions. With all agreement weights set to one, S-16 must reproduce S-14 exactly.

The last two checks target the new causal paths more directly than either positive comparison.

---

## F5 — Major — The gate is not yet a reproducible experiment

**Place.** A §5, B §§6 and 9, E §10.

**Mechanism.** Several choices affect the gate's acceptance probability or its reproducibility.

- N7 does not specify the unit of the coin draw, whether the permutation includes the identity, or how the two tests share the draw.
- N6 does not define reversal. Reversing the array of source names and reversing reliability ranks are different operations.
- The count-only arm has no numerical degree definition. Its ranks suffice for G, but the scores can interact with class memberships.
- The pooled standard error, treatment of dropped pairs, experiment failures and zero variances are unspecified.
- The gate's seeds, namespaces and independence between experiments are unspecified.
- The inherited control list is not identical across A, B and E. A explicitly names N2. E names the old N3. B and Appendix B replace N3 and describe the other inherited controls only informally.
- “The author decides” leaves open whether a failed gate can be waived.

**Example.** Drawing one coin per experiment makes N7 alternate between very informative and essentially uninformative experiments. Its unconditional pair mean is still at the boundary. Its experiment-level false-pass frequency could be close to one half.

**Consequence.** Two correct implementations could produce fundamentally different gate results.

**Smallest repair.** Add the following before the gate table.

> All gate seeds, experiment indices, stream names, conditions and shared samples are fixed in the gate manifest before its first run. Experiments use disjoint pair draws except where sharing is specified. N7 draws a fresh independent fair coin for each pair. On tails it draws a uniform permutation of all eight source indices, including the identity. Both measures use the same resulting vector. N6 assigns the largest reliability to the source with the smallest reliability, and so on, with ties resolved by increasing source index.
>
> For the report-count arm use \(d_s=n_s/(n_s+1)\), in exact fractions. Equal degrees are \(3/4\). Personal degrees are \(R_s/1000\). All controls use the same test and eligibility rules as the study except for the explicit raw-G exceptions. A pooled standard error is the sample standard deviation of all included pair values divided by the square root of their number. A condition lacking the required valid experiments fails the gate.
>
> A failed binding condition prevents the freeze of this design. The failure and its investigation are published. A design change requires a newly identified gate specification and a complete new gate. The unchanged frozen controls are N2, N5, B1 and P1, identified by their original file and section. The v0.9 N3 replaces the former N3.

The count transformation above is my proposed convention. Any fixed, strictly increasing map wholly inside the gap between the class-membership ranges is acceptable. Verify that gap explicitly.

**On the limits.** The stated Wilson interpretation of 38/500 is correct. I would retain 38 and four standard errors as coarse implementation screens. They are weak evidence for calibration at 0.04. They should never be described as establishing it. Also, 0.0012 is approximately 1% of the exploration reference, not exactly 1%, and the N1 reference Δ is zero.

---

## F6 — Major — The primary quantities are incompletely bound to their inherited definitions

**Place.** B governing texts, §§3–4, §§8–9, Appendix B.

**Mechanism.** The new pre-registration refers to v0.8 scoring conventions, while the governing-text list names the v0.7 world specification and the new estimator and world documents. The actual inherited evaluation specification is not explicitly incorporated. The fresh recomputation agent is not explicitly given it either.

The following details matter for reconstructing a pair from its tables.

- The construction and scoring of signed OR and D claims, including duplicate aggregation, derivation aggregation and score ties.
- The treatment of class memberships, their exact numeric representation and the admission rule for class facts.
- Whether the learned vector consists exclusively of A's eight final rounded source degrees.
- Whether \(a_s\) counts report rows, including both rows behind a collapsed statement.
- Whether assignments are permutations of labeled positions, with multiplicity even when degrees tie.
- Whether rounding of intermediate quantities is allowed.
- Which of the primary, matched and gate populations each record represents.
- The exact representation of \(c\), critical values and published rational quantities.

Some are determined by C, D and E. I cannot establish that the remaining inherited specifications are complete from the sections supplied.

**Example.** Taking the maximum degree over the two identical signed reports is prescribed in E. Counting those reports twice when computing the OR AUC would produce another C4, even though both versions could be described informally as evaluating reported claims.

**Consequence.** The study may be reproducible from its own frozen code while remaining underdetermined for a reader supplied only with the material enumerated in §8.7.

**Smallest repair.**

> The governing texts also include the frozen v0.7 and v0.8 specifications for class fitting, claim construction, scoring, AUC, permutation evaluation and numerical representation, identified by file, section and hash in the manifest. These are supplied to the independent recomputation. The precedence order is this pre-registration, its listed amendments, the v0.9 specifications and the incorporated earlier specifications.
>
> All learned degrees are the eight final rounded degrees obtained from A. Accuracy counts published report rows in B. Signed claims are constructed and scored under the incorporated evaluation specification. The permutation baseline averages over all 40,320 permutations of labeled source positions, with multiplicity. Primary quantities and contrasts are retained as reduced exact fractions. Copying probabilities use the exact fraction \(K/L\) of the world specification.

Also freeze the record schema and a worked example containing a duplicate signed statement, a disagreement, a degree tie and a derived claim.

The exact critical-value table, output labels, inherited file references and schedule are legitimate freeze placeholders. They must be resolved before the study freeze. Gate-critical values and inherited gate definitions must be resolved before the gate.

---

## F7 — Major — The likelihood interpretation and the printed claim overstate what is tested

**Place.** B §§1, 3–5, Appendix A, C §2.

**Mechanism.** The formula for the conditional probability of independence is correct under the assumed model when its inputs are the true independent agreement probability and the true agreement frequency.

S-16 instead uses an estimated anchor, two imaginary disagreements and clipping. Its weight is a model-based plug-in estimate. Calling it *the probability* that an agreement was not copied overstates its interpretation.

In addition, the literal printed claim says that the degrees improved ordering. The tests establish evidence for two differences from half of a reference. A negative reference mean can make a negative estimator mean pass. An empirical positive reference mean alone does not establish a positive population reference with certainty.

**Example.** If both personal reliabilities are \(3/4\), no copying occurs and the sources agree on all 40 reports, S-16 discounts the agreements heavily despite every one having arisen independently. This event is unlikely but entirely compatible with the model.

A second example is a reference Δ of −0.02 and an estimator Δ of −0.005. C4 has positive mean despite deterioration in the ordering measure.

**Consequence.** Readers may infer accurate identification of copied evidence, absolute improvement, or a more demanding generalization test than the design supplies.

**Smallest repair.** Replace B §4 line 188.

> Under the copying model used to generate these worlds, the probability of agreement is \(c+(1-c)a\) when \(a\) is the true independent agreement probability. S-16 substitutes the rule-based estimate of \(a\) and the smoothed agreement fraction \(h/(m+2)\), and clips the inferred copying probability below at zero. Its weight is the resulting plug-in estimate of the conditional probability that an agreement arose without copying. No weight is computed for a source pair with no agreements.

Add to B §1.

> The estimator was designed for the same pairwise copying mechanism used by the generator. Its rule-based anchor is protected from copying by construction. The matching is visible from report coverage, and the matching and copying habits persist across worlds. The study tests finite-sample performance under these favorable conditions.

Use the revised printed sentences in Q6 below.

---

## F8 — Major — Forecasts and level diagnostics need narrower interpretations

**Place.** A §§1–2, B §2 items 7–9, §4, §7.

**Mechanism.** The two primary tests form an intersection-union test. The null is the union of the events that either population contrast is nonpositive. Its size is bounded by the marginal sizes when the corresponding marginal tests are valid.

The 3.4% joint rejection frequency concerns the point at which **both** means were shifted to zero. It does not establish the worst-case size over the null. If one contrast is strongly positive and the other is on its boundary, joint rejection can approach the marginal rejection frequency.

The exploration resampling also conditions on the selected empirical distribution. Adding a constant to the contrasts preserves the explored dispersion and dependence. Actual systems with other performance ratios need not have either property.

**Example.** A system whose G contrast is precisely zero and whose Δ contrast is overwhelmingly positive could pass at approximately the marginal 4.4% in that empirical resampling model. The 3.4% figure is irrelevant to this configuration.

**Consequence.** A reader could mistake the bootstrap exercise for calibration of the composite null, or interpret the quoted 99% forecast as a selection-adjusted replication probability.

**Smallest repair.** Keep 0.04. Replace the rationale with:

> Each component uses the nominal one-sided level 0.04, retained from the earlier versions. The claim requires rejection of both component null hypotheses. No division of this level between the components is needed. In a location-shift resampling exercise based on the selected development records, each component passed about 4.4% of the time at its boundary, and both passed about 3.4% of the time when both were at their boundaries. These results do not establish the size of the test over its composite null.

Rename §7:

> **Illustrative sensitivity to assumed effect sizes**

Replace “Share of the truth” with “Assumed ratio to the reference mean in each measure.”

For the two forecast probabilities, either provide the precise second-stage resampling algorithm, sample sizes and seeds, or retain only the clearly defined forecast. The phrase “counting the uncertainty of the exploration itself” does not specify a calculation.

In §2 item 8, change “Without copying it is clearly worse” to “On the matched copying-off development pairs its mean G ratio was lower.” In item 9, specify the estimator, copying version and world from which the degrees came.

---

## F9 — Major — The expected numerical difference is described with an unsupported necessity claim

**Place.** B §8 final substantive paragraph, C bounds, D class fit.

**Mechanism.** The bound \(1/133\le q_s\le132/133\) follows from nonnegative weights, at most 131 memberships and the pseudocounts, before final rounding.

The statement that the lower bound can be reached when all 131 checks are violated is not established by that argument. A violation does not assign error probability one to every member. In fact, the update depends on all other degrees. The same issue affects the claim that only an all-violated source can have a degree below a low membership.

The v0.8 cancellation argument also requires a scoring-order argument, rather than numerical separation alone. The new degree range no longer guarantees that separation at its low end.

**Example.** In D's hand example, the violated three-report check assigns each member \(w=5/14\) at the first step. Counting every violation as a full error would give a different lower-bound argument.

**Consequence.** The text makes a rare numerical event appear mathematically ruled out except under a particular condition. A future discrepancy could be dismissed on that basis.

**Smallest repair.**

> Before final rounding, the update bounds each S-16 source degree between \(1/133\) and \(132/133\). The lower bound does not guarantee separation from every low class membership. The minimum observed development degree was 0.091. We check and report the actual ordering and ties between the recorded source degrees and low and high class memberships for every evaluated world and arm. An independent difference in M or a component AUC is accepted only under the exact comparison requirements of §8.7. Any difference in eligibility, G, Δ, either primary contrast or the verdict is disqualifying unless an error confined to the independent recomputation is documented and corrected.

Remove the all-131-violated assertion from C through an explicit Appendix B amendment. Preserve the original historical document.

---

## F10 — Minor — The descriptive report and parts of the freeze procedure still permit choices after inspection

**Place.** A §§3–4 and 7, B §5, §8, Appendix A.

**Mechanism.** Several quantities have names without complete definitions. These mostly affect the report, although ambiguities concerning the freeze and interruptions can affect whether a verdict exists.

**Example.** The mean agreement weight can be averaged equally over matched source pairs, over observed agreements, or over world pairs. These estimands differ. A ratio lower bound can also be calculated by dividing marginal confidence limits or by inverting a paired test. They generally disagree.

**Consequence.** Two careful analysts can produce different descriptive conclusions from identical records.

**Smallest repair.** Add a short reporting specification before the gate code is written.

| Item | Definition to freeze |
|---|---|
| Intervals | Two-sided 95% t intervals over eligible pair values, using paired differences for comparisons |
| Ratios | Ratio of eligible-pair means within the stated population and copying version, using its applicable reference |
| Undefined ratios | Print undefined when the denominator is zero. Flag negative reference means explicitly |
| OR and D contributions | Each component's corresponding contrast multiplied by \(1/2\), so the two sum exactly to C4 |
| Rival comparisons | Specify copying-on, copying-off or both, and whether the reference margin is absent |
| Copying-off comparisons | Same eligible pairs, applicable reference recomputed for each version |
| Copying bins | Original generating probabilities, with both boundary values in the middle bin |
| Weights | One contribution per matched source pair with \(h>0\), equally weighted. Report the number excluded for \(h=0\) |
| Weight diagnostics | Define independent-pair discount frequency, four copying-probability bands and whether these are study or exploration summaries |
| Low-degree counts | Specify estimator, version, world, threshold, and whether counts refer to sources or pairs |
| Step counts | Separate anchor and final iteration counts, including limit hits |
| Raw p values | One-sided Student t survival probabilities with the stated degrees of freedom, with display precision fixed |
| Ratio lower bounds | Explicit inversion of the paired contrast test, including treatment of nonmonotonic acceptance sets, absent bounds and grid endpoints |

I would delete the ratio lower-bound grid entirely unless there is a prior reason to retain it. If retained, define the lower confidence set by inversion and take its appropriate endpoint. Searching for the largest passing grid value without checking the shape of the set can be misleading.

For the freeze, specify the ordered manifest serialization, hash exclusions to avoid self-reference, the exact excluded-seed list and its namespace, atomic completion of a pair record, and how a partially written record is distinguished from a completed inconsistent record. Specify that a gate failure cannot be waived under the existing version.

A §4 promises study reporting of diagnostics that B §5 only partly lists. A §5 describes subtraction without the positive-only qualification found in B. A §7's cross-processor exception is broader in wording than the precise exception B should adopt under F3. Resolve these differences in favor of the amended B.

---

# Answers to the seven questions

## 1. What should happen to the unearned part of Δ?

**Keep the primary verdict unchanged. Replace the proposed subtraction with the diagnostic in F1.**

The reasoning establishes a possible alternative source of Δ. It does not establish that the equal-reliability effect is an additive component of unequal-reliability performance.

N1 is useful precisely because it makes the alternative mechanism observable. Its value belongs beside the verdict. I would also report the 384-assignment sensitivity comparison on the actual study pairs.

The strongest objection is that the latter changes the baseline and still leaves some structural information available. Accordingly, it must remain descriptive.

## 2. Is the gate appropriate?

See F2, F4 and F5.

| Null statement | Assessment |
|---|---|
| N1 raw G, all proposed pairs | Exactly zero |
| N1 raw G, eligible pairs | Requires an additional symmetry proof |
| N7 C2 and C4, eligible pairs | Exactly zero under independent per-pair uniform mixing |
| N3 raw G, all proposed pairs | Exactly zero |
| N3 raw G, eligible pairs | Generally nonzero because eligibility selects accuracy residuals and denominators differ |
| N1 and N3 raw Δ | Neither has an established exact zero null |

The N3 issue is more than a generic warning about conditioning. With the incidence counts given here, there are 112 C heads and 168 R triples. Excluding worlds without a correct D statement forces all C heads to be correct and excludes R events containing a wrong head with a correct inference. This produces a positive total centered accuracy residual in that excluded group. Excluding worlds without a wrong D statement is much rarer under the stated high personal reliabilities. The former selection consequently dominates. Its effect on G is extremely small, but the unequal denominators prevent automatic cancellation.

I would make the raw-G change regardless of whether a stronger N1 symmetry proof is available. It removes a needless dependence on eligibility.

The missing gate conditions are the exact matched-world and estimator identities in F4. The superfluous binding conditions are P3, P4 and the two raw-Δ limits.

## 3. What remains free after the data are seen?

The principal unresolved choices are listed in F3, F5, F6 and F10.

The most serious are the treatment of near-tied independently computed degrees, the inherited evaluation specification, the gate failure rule and the experiment-level randomization of N7.

There is an important distinction between recomputing from recorded contrasts and reconstructing from tables. Given exact eligible-pair contrasts and the pinned critical values, two readers should obtain the same primary test decisions. The present material does not yet guarantee that two readers reconstruct those same contrasts from the tables or make the same decision about accepting a numerical discrepancy.

A, B, C and E should also distinguish explicitly between historical definitions and current amendments. Appendix B is the right place for this.

## 4. How much of a pass is built into the worlds?

A substantial advantage is built in. A pass itself is not mathematically guaranteed.

The estimator has the correct functional model for the source of excess agreement. It receives a clean anchor, exactly identifiable overlapping source pairs, repeated observations, stable habits and a second world from the same generating mechanism. Copying cannot corrupt the rule checks.

The remaining challenge is real. There are only 40 common atoms per pair, the anchor is estimated, the estimator lacks direction information, and legitimate agreement is frequently discounted. The development ratios and the performance of S-14R indicate that much of the threshold is already attainable from the protected rule evidence.

The existing text discloses most of this separately. F7 brings the advantages together where readers encounter the claim. I would additionally print the development S-14R ratios beside the expected result.

## 5. Which factual claims go too far?

The necessary corrections are in F7–F9.

- **§2.** The forecasts are conditional model exercises. The second forecast needs a reproducible definition. The copying-off disadvantage is an observed development result.
- **§4.** The weight is an estimated conditional probability under the assumed model. The equal-reliability Δ effect is unidentified in the study. The 3.4% result describes one null configuration.
- **§7.** The table illustrates sensitivity under a location-shift construction. It does not determine the probability of failure for arbitrary systems with the listed ratios or supply post-failure confidence limits.
- **§8.** The update bounds are justified. The asserted necessary pattern of violations is not. Acceptance should depend on actual comparisons.

I would also change B §1's “A source that copies always agrees and adds nothing” to:

> On a report that is copied, agreement is guaranteed and supplies no independent corroboration.

A copier sometimes reports independently.

## 6. Exact Turkish wording for Appendix A

I recommend replacing the complete sentences below. The revised wording deliberately states what was tested and preserves the distinction between statistical support and a numerical identity.

### If the claim holds

> **İddia desteklendi.** Tanımlanan sentetik dünyalarda sekiz kaynak dört çift oluşturuyordu. Bu çiftlerin ikisinde bir kaynak, ötekiyle ortak bildirdiği her ifade için, kendisine özgü sabit bir olasılıkla ötekinin bildirimini kopyalıyordu. Kopyalar kural denetimlerine girmiyordu.
>
> S-16, bu kopyalama biçimine göre tasarlanmıştı. Kaynak dereceleri, sınıf prototipleri ve özellik gürültüsünün ölçeği verilerek, doğruluk etiketleri ve gerçek güvenilirlikler kullanılmadan birinci dünyada öğrenildi. Hangi kaynakların kopyaladığı, kopyalamanın yönü ve olasılığı yönteme verilmedi. İki kaynağın uyuşmasına verilen ağırlık, düzeltilmiş uyuşma sıklığı kural denetimlerinden kestirilen beklentiyi aştığında azaltıldı.
>
> Değerlendirmeye uygun dünya çiftlerinde, aynı kaynaklar, kaynak eşleşmeleri ve kopyalama alışkanlıkları ikinci dünyada da sürdü. Gerçek güvenilirlik, kopyalar dahil bütün raporların beklenen doğruluk payı olarak tanımlandı.
>
> İki ayrı tek yönlü sınama, öğrenilen derecelerin ortalama G değerinin gerçek güvenilirliklerin ortalama G değerinin yarısını aştığı ve ortalama Δ değerinin de gerçek güvenilirliklerin ortalama Δ değerinin yarısını aştığı ortak iddiasını destekledi.
>
> G, kaynakların ikinci dünyadaki doğruluk oranlarına göre sıralanmasını, doğruluk oranları arasındaki farkları da hesaba katarak ölçer. Δ, doğrudan bildirilen ve türetilen ifadelerin kendi içlerindeki sıralama başarılarının eşit ağırlıklı ortalaması ile aynı derecelerin kaynaklara bütün olası dağıtımlarında elde edilen ortalama arasındaki farktır.
>
> Kaynak eşleşmelerinin ve kopyalama alışkanlıklarının iki dünyada da sürmesi, kaynakların gerçek güvenilirlikleri eşit olduğunda bile Δ değerini etkileyebilir. Sonuç, daha önceki keşif koşusundan bekleniyordu.

### If the claim does not hold

> **İddia desteklenmedi.** Tanımlanan sentetik dünyalarda, kopyalar kural denetimlerine girmiyordu. Bu kopyalama biçimine göre tasarlanmış S-16'nın öğrenmiş olduğu derecelerin ortalama G ve Δ değerlerinin, gerçek güvenilirliklerin karşılık gelen ortalama değerlerinin yarısını iki ölçüde birden aştığı bu koşuda gösterilemedi. Gerçek güvenilirlik, kopyalar dahil bütün raporların beklenen doğruluk payı olarak tanımlandı. Bu sonuç, etkinin bulunmadığını ya da iki ölçüde de yarı eşiğinin altında kalındığını göstermez.

For a standalone failure report, also print the definitions of G and Δ from the success text.

### If there is no verdict

This branch is missing from Appendix A.

> **Doğrulayıcı hüküm verilmedi.** Ön kayıtta belirtilen hüküm verme koşullarından en az biri sağlanmadı. Bunun nedeni ve tamamlanan hesapların sonuçları aşağıda bildirilmektedir. Bu durum, iddianın sınamalarda desteklenmemesinden ayrıdır.

### Beside the verdict

Replace the subtraction line with:

> Bütün kişisel güvenilirliklerin eşit olduğu denetim dünyalarında S-16'nın ortalama Δ değeri ⟨değer⟩ bulundu. Bu değer, asıl çalışmada güvenilirlik farklarından bağımsız olarak elde edilen katkının büyüklüğünü belirlemez ve hüküm hesabına girmez.

If the block-preserving sensitivity analysis is adopted:

> Kaynak eşleşmelerini koruyan 384 dağıtım karşılaştırma temeli olarak alındığında, S-16'nın ortalama Δ değeri ile gerçek güvenilirliklerin karşılık gelen ortalama Δ değerinin yarısı arasındaki fark ⟨değer⟩ bulundu. Bu ek karşılaştırma hükmü değiştirmez.

### Nature of the repairs

| Repair | Effect |
|---|---|
| Copying probability per statement | Meaning. A copier need not realize a positive number of copies |
| Design knowledge versus supplied copying information | Meaning |
| Smoothed agreement frequency and estimated expectation | Meaning |
| Persistence of source matching | Meaning |
| Strictly exceeding the half-reference contrast | Meaning |
| Explicit definitions of G and Δ | Meaning and clarity |
| Removal of unconditional absolute-improvement language | Meaning |
| Failure of either component suffices | Meaning |
| Separate no-verdict branch | Meaning |
| Shorter sentences and Turkish terminology | Form |

Regenerate the English translations from the revised Turkish. The present translations inherit the substantive problems of the original.

## 7. What can be deleted without loss?

In descending order of usefulness:

1. The subtraction of the N1-Δ mean from C4.
2. The binding requirements for P3 and P4. Keep the comparisons if desired.
3. The ratio lower-bound grid, unless its inversion is fully specified.
4. The second forecast probability if its calculation cannot be reproduced.
5. The assertion about all 131 checks being violated.
6. The repeated numerical rationale for choosing 0.04 in Part A.
7. The implication that the personal-reliability arm will demonstrate the superiority of a particular reference. State that it measures the difference.

I would retain S-17, S-14R, the personal-reliability arm, copying-off evaluation, the discount-frequency diagnostics and both components of C4. These are particularly valuable for interpreting an expected pass.

---

The three repairs I would complete before writing any gate code are F1, F2 and F3. F4–F6 determine what the gate actually certifies and should be settled before its first execution. The remaining changes belong in the frozen specification and printed report.

**Ready for coding after the named repairs.**
