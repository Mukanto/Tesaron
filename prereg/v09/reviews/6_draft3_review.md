## Overall judgment

I would run the study, retain the single claim and keep the nominal level of 0.04. Its value is now principally prospective verification of a selected method. The more scientifically informative results will probably be the descriptive comparisons.

I found two matters that should be settled before the gate is coded, and six further findings. The mathematical correction F itself survives this review.

This is a review of the supplied texts. I distinguish deductions from possible implementation failures below.

## Findings

### R1 — Blocking — Some binding gate conditions have no defined outcome

**Place:** A §6, B §6, E2 §§6 and 8.3.

**Mechanism.** Four decisions remain unspecified.

- N7 tests two statistics. The limit of 38 might apply to each marginal rejection count or to the number of experiments in which both pass.
- The four-standard-error condition does not specify its denominator or how eligibility enters it.
- N1 and N3 request raw Δ over all proposed pairs. Δ is undefined when an AUC is undefined. The same problem affects the D identity in the single experiment.
- N6 reverses ranks without defining the treatment of equal true reliabilities. Distinct personal reliabilities do not guarantee distinct published-report reliabilities.

The last issue follows directly from the reliability formula. A copier with \(r_s=0.600\), \(r_o=0.930\), \(n_s=132\) and \(c=1/2\) has \(\rho_s=0.650\). Another source can have exactly that reliability. Reversing eight positions can split this tie and break the required identity.

**Example.** N7 produces 42 C2 passes, 35 C4 passes and 29 joint passes. One reader freezes the design and another rejects it.

**Consequence.** The first gate could require a decision after its results are known. A correct implementation could also fail an identity.

**Smallest repair.** Add to B §6:

> The limits apply separately to each tested statistic, including C2 and C4 of N7 separately. The joint rejection count in N7 is reported. For each statistic, pool its defined pair values across the 500 experiments and use their sample standard deviation divided by the square root of their number as the standard error. A zero standard error satisfies the mean condition only at a zero mean. An N7 experiment with fewer than 990 eligible pairs prevents the freeze. No experiment is replaced.
>
> Raw G in N1 and N3 uses every proposed pair. Every reported Δ and AUC uses the pairs on which it is defined, with their number given. The D identity compares claims, labels and scores on every pair and AUC wherever defined.
>
> In N6 reverse the order of the distinct values of ρ, assigning the same reversed value to all sources tied in ρ.

The last rule guarantees the sign reversal needed for G, including ties.

### R2 — Blocking — The numerical authority is incompletely specified for independent recomputation

**Place:** B §§4, 6, 8.7 and 9; C §2; D §2; E1 numerics.

**Mechanism.** The staged comparison in §6 is sensible and substantially resolves the earlier rounding finding. Two details remain.

First, C requires products in “the order of the checks.” E1 defines a collection of checks without specifying their enumeration. The ordered product is a new numerical dependency introduced by F.

Second, §8.7 permits a discrepancy of \(10^{-8}\) in independently computed degrees and explicitly substitutes published degrees for scoring when an order or tie changes. It does not explicitly substitute them for G in that circumstance. Section 9, meanwhile, treats differences between computations as stops.

**Example.** The published degrees are 0.700000001 and 0.700000002. The independent calculation reverses them within tolerance. If their realized accuracy difference is 0.10, the resulting change in G has magnitude \(0.20/28\), approximately 0.00714. Both degree calculations meet the tolerance.

**Consequence.** Independently reconstructing the tables and independently evaluating the published result can yield different C2 values under a literal reading. The selection run's minimum separation is reassuring empirical evidence, without establishing a lower bound for the study.

**Smallest repair.** Preserve the existing selection implementation. State its actual enumeration and arithmetic order before freezing it. Add to B §§6 and 8:

> The recorded computation uses the check enumeration and operation order specified in ⟨frozen enumeration specification⟩, identical to those of the selection implementation. The ordered check identifiers for each class fact are recoverable from the published tables.
>
> In both the second computation and the independent recomputation, the degree tolerance applies only to the comparison of learned values. After that comparison all calculations of G, scores, M, Δ, C2 and C4 use the recorded degrees. Every change of order or tie within tolerance is reported. Exact reference fractions have no tolerance. A discrepancy expressly allowed here or in §8 does not constitute a stop under §9.

Include the v0.8 estimator text among the materials explicitly given to the independent agent. It supplies part of the governing numerical definition.

### R3 — Major — The gate has no binding positive test of the new mechanism in operation

**Place:** A §6 and §9, B §6, C §3.

**Mechanism.** An implementation that silently returns S-14F for every S-16F call can satisfy the present binding controls.

- N1 has expected G zero for any A-only estimator under its stated independence conditions.
- N3 does not exercise the estimator.
- N7, T and N6 replace its degrees.
- The all-weights-one identity succeeds automatically.
- The other identities can all hold.

The independent computation and selection replay are valuable protections against this fault. The gate itself still lacks a direct positive check of the combined correction and weighting.

**Example.** The weight calculation is correct and recorded correctly, but the final iteration receives an array of ones. The current gate need never discover it.

**Consequence.** The gate can certify the wrong method as far as its estimator-specific binding conditions are concerned.

**Smallest repair.** Extend the already planned hand example. Make the following a binding first-step identity:

> Take the two holding checks of §3 of the S-16F specification. Add six agreements and one disagreement between s0 and s1 on seven other atoms. For this update test supply anchor values 3/4 and 1/2 for s0 and s1, and start the iteration at 3/4. Then a = 1/2, k = 2/3 and v = 1/2. The first new values of s0, s1, s2 and the class parameter are respectively 207/280, 177/245, 13/21 and 53/84. Require agreement within 10⁻¹⁴ before degree rounding.

These values follow from the supplied formulas. The six agreements contribute \(27/10\) to each affected numerator, and the disagreement contributes \(1/2\).

Use this fixture in addition to the actual end-to-end hand example. The supplied anchor deliberately distinguishes the anchor from the iteration's starting values.

### R4 — Major — The printed success sentence asserts more than the two tests establish

**Place:** B §§1, 4, 5 and Appendix A.

**Mechanism.** Three differences matter.

1. The tested alternative is strictly above half. Equality belongs to the null.
2. C4 establishes a positive contrast with half the reference mean. An unconditional assertion that the assignment improved M requires a nonnegative reference mean or separate evidence about the estimator mean.
3. G measures a weighted ordering. Its size depends on the accuracy differences of the sources, not simply how often their order is correct.

**Example.** Suppose mean reference Δ is −0.020 and mean estimator Δ is −0.005. C4 has mean +0.005 and can pass with sufficient precision. The assignment has nevertheless reduced M relative to the permutation average.

I expect positive reference means here. The counterexample concerns the logical content of the frozen printing rule.

**Consequence.** The printed conclusion could be stronger than the formal verdict. The issue also affects the English claim in §1.

**Smallest repair.** Replace the bold claim in B §1 with:

> **Claim.** In the specified copying worlds, over eligible pairs, the mean accuracy-weighted ordering gain G of S-16F and its mean contribution Δ to ordering claims in B each exceed one half of the corresponding mean obtained with the true reliabilities.

Keep the present tests and verdict logic. Exact Turkish replacements are given under Question 6.

### R5 — Major — Two descriptive interpretations attribute gains too specifically

**Place:** A §§4 and 6, B §§1, 4 and 5, C §5.

**Mechanism.** S-16F minus S-14RF measures the addition of **both** weighted agreements and fully weighted disagreements. S-16F minus S-14F isolates the effect of changing the agreement weights within these algorithms.

There is a separate overinterpretation of Δ_P in A §6. The near equality of the two ratios does not establish that giving partners similar degrees contributed nothing to the ordinary Δ. Both numerator and denominator change.

**Example.** Ordinary gains of 0.0635 and 0.100 give a ratio of 0.635. Restricted gains of 0.05088 and 0.080 give 0.636. The ratios are virtually unchanged despite a substantial change in the estimator's gain. This is an illustrative construction, not a claim about the selection records.

**Consequence.** Readers could attribute the incremental gain to affirmative agreements alone or mistakenly regard the structural explanation as excluded.

**Smallest repair.**

Replace the descriptions of the two comparisons in A §4 with:

> S-16F − S-14RF: uyuşmaları hafifleterek, uyuşmazlıkları tam sayarak aynı atomdaki denetimleri eklemenin payı  
> S-16F − S-14F: uyuşmalara verilen ağırlığı azaltmanın payı

Replace the categorical inference in A §6 with:

> Seçim çiftlerinde, kaynak çiftlerini birlikte tutan dağıtımlara geçildiğinde S-16F’nin referansa oranı ve yarıya karşı test değeri çok az değişti. Bu karşılaştırma, olağan Δ’nın ne kadarının çift yapısından geldiğini tek başına belirlemez.

In B §5 use:

> S-16F minus S-14RF measures the addition of same-atom checks with discounted agreements and full disagreements. S-16F minus S-14F measures the change from full to discounted agreement weights.

Put **both** paired differences with intervals next to the verdict, as envisioned in C §5. Also give the two raw Δ_P means. These quantities already belong to the planned calculations.

### R6 — Major — The development history understates the distinction between first implementation, repeated examination and formal selection

**Place:** B introductory material and §2, C introductory material and §5, D introductory material, F.

**Mechanism.** A reader can reconstruct that S-16F was discovered before the selection run. The statements “before its code,” “computed once” and “published exactly as they were before the pairs they speak about were computed” nevertheless invite a stronger reading.

S-16F already had numerical results on 1,500 pairs before the last specification. The exploration records were subsequently examined for remedies and the block permutation diagnostic. The selection records were examined for forecasting, sensitivity and other characteristics. C explicitly calls this the third result-informed improvement. B does not.

**Example.** A reader could infer that the S-16F specification predates its first implementation and that the exploration was inspected only once.

**Consequence.** The development evidence can look more prospective than it was. I see no corresponding evidence of contamination of the future study pairs.

**Smallest repair.** Replace the historical assertion in B's introductory material with:

> The earlier estimator specification preceded the formal exploration. The S-16F specification and its selection rule preceded the selection implementation and the 1,000 selection pairs. S-16F had already been developed and evaluated on the exploration and contest pairs. The original specifications are preserved with their dates and original wording.

Add to B §2:

> This was the third improvement of an estimator after inspection of results. The exploration, contest and selection used respectively 1,000, 500 and 1,000 development pairs. Existing records were examined again for method development and diagnostics, including the paired-permutation calculation, start sensitivity and forecasts. “Computed once” refers to the scheduled generation under the applicable rule. It does not imply a single inspection or analysis. The number of exploratory analyses is ⟨give the documented count, or state that it was not recorded⟩.

Mention the earlier toy work in one sentence. Retain the failed candidate and the 2.993 comparison. Both are informative historical disclosures.

### R7 — Major — The nominal level and the illustrative resampling results are occasionally presented as established operating characteristics

**Place:** A §§1 and 3, B §§2, 4 and 7.

**Mechanism.** The level argument for requiring both rejections is correct. The simulations do not establish the actual marginal level of this procedure for the composite null.

The model in §7 shifts recorded contrasts while preserving their empirical distributional shape and dependence. It describes a particular hypothetical population. The shifted values need not correspond to an attainable estimator in these worlds.

The report of 4.5% against a nominal 4% is also large relative to the Monte Carlo uncertainty of 200,000 independent resamples. It merits a reproducibility check of the centering and calculation.

**Example.** Equally valid systems at the same mean ratio can have different skewness, variances and dependence between C2 and C4. Their joint rejection probabilities can differ considerably.

**Consequence.** The words “actual level” and “about 4.5% applies” overstate what has been established.

**Smallest repair.** Replace A §1's second bullet with:

> **Seçim kayıtlarına dayalı düzey benzetimi:** Çift değerlerinin ortalamaları yarı sınırına taşınarak yapılan 200.000 yeniden örneklemede C2 %4,5, C4 %4,4, ikisi birlikte %3,3 oranında geçti. Bunlar bu benzetimin sonuçlarıdır; testin bütün sıfır hipotezlerindeki gerçek düzeyini belirlemez.

Replace the penultimate sentence of B §4's level paragraph with:

> In the same shifted empirical model, if one measure is at its boundary and the other passes almost certainly, the joint rejection probability approaches the marginal rejection probability of the boundary measure.

In §7 specify that the centering constants are calculated **once from the original selection records**, before resampling, if that is what was done. Give the formula for the separate second-draw forecast in §2.7.

I would keep 0.04 nominal. The evidence does not justify calibrating a new critical value on these same records.

### R8 — Minor — Start sensitivity and the zero-agreement case need exact definitions

**Place:** A §6, B §§2, 4 and 6, C §§2 and 5, D §2.

**Mechanism.** The reference to S-16 supplies the intended \(h\geq1\) condition, but B's leading definition allows division by zero when \(h=0\).

For sensitivity, the text leaves open whether the changed start applies to the anchor, the final iteration or both, whether the class parameter changes, and whether a random start is one common draw or nine independent draws. A reports two random trials while B schedules one.

Different terminal degrees under the stopping rule establish dependence on initialization. Alone they do not establish convergence to distinct mathematical solutions.

**Example.** Changing the anchor's start can change the weights. Changing only the subsequent iteration leaves those weights fixed. The two diagnostics answer different questions.

**Consequence.** The descriptive result cannot presently be reconstructed uniquely. The primary estimator's fixed start remains clear.

**Smallest repair.** Add to B §4:

> Compute an agreement weight only for a source pair with h ≥ 1. When h = 0 all its same-atom checks are disagreements and have weight 1.

For §6 I would choose:

> In the sensitivity calculation change the common initial value of all nine parameters in both the anchor and final iterations. Use 0.55, 0.95 and two independent common uniform draws from [0.55, 0.95] per pair, with the streams fixed in the gate code. Compare the eight final rounded degrees with the ordinary result. Count a pair if their maximum absolute difference exceeds 10⁻⁶. Report step-limit occurrences separately for each start.

That is a proposed convention. If the existing 160-pair diagnostic used another convention, describe it accurately and preferably preserve it.

Replace “its iteration can have more than one solution” with:

> Its reported degrees can depend on the starting values even with the same data and stopping rule.

---

## Answers to the seven questions

### 1. Is the study worth running?

**Yes. I would retain the one claim, the half threshold, N and nominal 0.04.** I would elevate the two comparisons in R5 to the same visual prominence as the verdict, without adding rejection rules.

The fresh study measures how much of the development performance survives a prospective commitment. That is worthwhile following repeated development, even when the anticipated verdict is unsurprising.

The strongest objection is that the public headline may concern the least informative result. A substantial defect in discounting could leave the headline unchanged. The study cannot confer confirmatory status on the incremental benefit of discounting.

The cost of my choice is the full study expenditure for little expected information about the binary verdict, plus foregoing a confirmatory statement about the mechanism in this version. The additional reporting costs very little.

### 2. Does S-16F hold together?

Yes, subject to R2 and R8.

The class-factor likelihood and the conditional error expression are mutually consistent. The one-check reduction agrees algebraically with S-14. The two-check example in C is consistent with the formulas. The weighting and fixed-anchor construction agree with S-16.

The joint treatment of occurrences corrects a specific dependence assumption. Dependence between distinct class facts remains unmodelled, as disclosed.

There is also a useful mathematical observation. Starting every parameter at exactly \(1/2\) leaves every parameter at \(1/2\). Thus initialization has substantive meaning in this family. The claim concerns the algorithm starting at \(3/4\). It establishes nothing about a uniquely determined reliability vector, optimal starting values or a unique likelihood solution.

### 3. Is the gate adequate?

With R1 and R3, I would retain it. My assessment of the individual conditions follows.

| Condition | Can correct code fail? | Can important errors pass? | Recommendation |
|---|---|---|---|
| N1 raw G | Yes, sampling variation | Yes, almost any A-only estimator has the required mean | Keep |
| N3 raw G | Yes | Yes, does not exercise F | Keep as a coverage and evaluation control |
| N7 C2 and C4 | Yes | Yes, bypasses learning | Keep with separate limits |
| T | Yes, no deterministic guarantee of rejection | Yes, bypasses learning | Keep as a gross positive control |
| N6 | Yes, ties under current text and sampling variation in its tests | Yes | Repair ties and keep |
| Equal degrees | Only numerical or definition errors, including unavailable Δ | Yes | Keep |
| Fixed-degree D identity | Undefined AUC possible | Yes | Keep with defined-domain qualification |
| S-14RF invariant | No under the specified construction | Yes, a constant estimator passes | Keep |
| All weights one | Correct implementations should agree under identical arithmetic | Yes, ignored weights pass | Keep and add R3 |
| One check per fact | Algebraically exact, floating evaluation may differ | Yes, a missing F correction passes | Keep on specified fixtures with numerical tolerance |
| Raw Δ diagnostics | No binding failure | Structural effects can exist legitimately | Keep descriptive |
| Sensitivity and step limits | No binding failure | Numerical problems can otherwise be hidden | Keep descriptive with R8 |

N3's justification in A should be corrected. Coverage influences \(\rho\) through its denominator. The zero expectation follows from equal conditional **means** over the randomized personal reliabilities and partners. Replace its reason with:

> Rapor sayısı verildiğinde kaynakların beklenen doğruluk payları eşittir.

The limit of 38 is a reasonable coarse screen. It supplies little assurance of calibration near 0.04. I would retain it and the four-standard-error rule with R1's definitions.

I would also restrict step-limit reporting to conditions where the relevant estimator is actually run. Executing S-16F on all N3 and N7 pairs solely to populate that diagnostic would serve little purpose.

### 4. What remains free after seeing the data?

The selection decision, sample size, primary contrasts, critical-value rule, fixed start and study scheduling are substantially closed.

R1 and R2 identify the consequential remaining ambiguities. R8 affects descriptive reproducibility. Also pin the exact numerical definition of a “degree below a low class membership,” including which membership and which world. Define the equal-degree arm's common value explicitly, since M can depend on it.

The frozen records should include the ordered learned degrees, exact reference fractions and eligibility alongside the underlying tables. With the proposed authority rule, two readers should obtain identical C2 and C4 from those records.

### 5. Which factual statements exceed their support?

R4–R8 cover the material ones.

I would additionally replace the opening of B §1 with:

> In v0.7 and v0.8 the personal reporting errors were independent under the generator. In v0.9 copying can produce agreement even when a source contributes no independent report on that atom.

In B §3 replace the claim that copying reaches learning through agreements alone with:

> Copying can affect learning through the outcomes of same-atom checks. In B it directly changes reported claims and can affect derived scores through the learned degrees.

The history now discloses the principal development stages. It still does not tell the reader how many times existing results were examined. R6 addresses that without pretending an undocumented count is known.

**Suspicion requiring verification:** the 1,800-value statement in B §6 needs a definition of what constitutes one value. The enumerated quantities do not make that count self-explanatory. I cannot establish from the supplied text that the reported count is wrong.

### 6. Appendix A — exact Turkish repairs

I would retain the introductory descriptions of the worlds, information given and concealed, and the class-fact correction. The following are the sentences I would change.

**Success — agreement weighting. Meaning.**

The current wording omits smoothing. An observed fraction of 26/40 exceeds 5/8, while 26/42 does not. In that example there is no discount.

> İki kaynağın uyuşmaları, uyuşma sayısının ortak bildirim sayısının iki fazlasına oranı kural denetimlerinden kestirilen uyuşma olasılığını aştığında daha düşük ağırlıkla sayıldı. Uyuşmazlıklar tam ağırlıkla sayıldı. Bir sınıf olgusu, girdiği bütün kural denetimlerinde birlikte doğru ya da yanlış kabul edildi.

**Success — recognition. Meaning and precision.**

> İkinci dünyada her kaynak ikilisi için, yüksek derece verilen kaynağın doğru rapor payından düşük derece verileninkini çıkardık. Eşit derecelerde farkı sıfır saydık. Değerlendirmeye uygun dünya çiftlerinde, bu 28 farkın ortalamasıyla ölçülen başarının beklenen değerinin, gerçek güvenilirliklerle elde edilen karşılığının yarısını aştığı desteklendi. Gerçek güvenilirlik, kopyalar dahil bütün raporların beklenen doğruluk payıdır.

**Success — contribution. Meaning and precision.**

> İkinci dünyadaki ifade sıralamasını, doğrudan bildirilen işaretli ilişki ifadeleri ile yalnız çıkarımla elde edilen işaretli ilişki ifadelerinin AUC değerlerine eşit ağırlık vererek ölçtük. Derecelerin öğrenildikleri kaynaklara verilmesiyle elde edilen değerden, aynı derecelerin kaynaklara bütün olası dağıtımlarında elde edilen değerlerin ortalamasını çıkardık. Değerlendirmeye uygun dünya çiftlerinde bu farkın beklenen değerinin, gerçek güvenilirliklerle aynı biçimde hesaplanan karşılığının yarısını aştığı desteklendi.

This avoids presupposing a positive reference contribution.

**Success — prior expectation and rules-only comparison. Precision.**

> Bu sonuç geliştirme çiftlerindeki bulgulara dayanılarak bekleniyordu. Yalnız kural denetimlerini kullanan S-14RF de seçim çiftlerinde iki ölçüde yarı eşiğini aşmıştı. Bu hüküm, aynı atomdaki bildirimleri kullanmanın ya da uyuşmaların ağırlığını azaltmanın ayrıca katkı sağladığını göstermez.

**Failure — whole paragraph. Meaning and precision.**

> İddia desteklenmedi. Tanımlanan kopyalamalı dünyalarda, S-16F ile öğrenilen derecelerin değerlendirmeye uygun dünya çiftlerindeki beklenen başarısının, hem kaynakların doğruluk paylarını sıralamada hem de ikinci dünyadaki ifade sıralamasına katkıda, gerçek güvenilirliklerle elde edilen karşılığının yarısını aştığı bu koşuda iki ölçü için birden gösterilemedi. Bu sonuç, etkinin bulunmadığını ya da ölçülerden herhangi birinde beklenen başarının yarının altında kaldığını göstermez.

The final sentence covers the case where one test passes and the other misses its critical value narrowly.

**No verdict — form only.**

> Doğrulayıcı hüküm verilmedi. Ön kayıtta hüküm verebilmek için belirlenen koşullardan en az biri karşılanmadı. Nedeni ve tamamlanan hesaplar aşağıda yer alıyor. Bu durum, iddianın desteklenmediği sonucundan ayrıdır.

Use the same distinction between strict exceedance and equality in the English translations.

### 7. What can be deleted without loss?

- The assertion in A §6 that partner similarity cannot explain the performance, after replacing it with the narrower Δ_P observation.
- The separate second-draw forecast in B §2.7, unless the exact procedure is supplied and its additional purpose explained. The ordinary selection bootstrap and §7 already convey the expected power.
- The repeated explanation of the agreement-weight derivation in B §4. The formula and a short reference to D suffice.
- The S-16F minus S-14R, S-15C and S-14 contrasts as separate interval-bearing headline comparisons. Retain their arm-level results for continuity. S-16F minus S-16 remains historically useful.
- The unqualified count of 1,800 values unless its counting convention is given.

I would retain the personal-reliability arm, matched copying-off worlds, S-14RF, S-14F, Δ_P and the adverse observations about estimates below one half. Each addresses a distinct interpretation that the primary verdict leaves open.

**Ready for coding after the named repairs.**
