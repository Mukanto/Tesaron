**Overall assessment:** The statistical design is substantially sound. The most serious remaining problems concern the authority to repair the computation after the schedule exists, the reproducibility of S-14, and what the published verdict will actually say. I would make the following repairs before freezing.

I have reviewed the supplied text only. I have neither inspected the implementation nor verified the historical results. Where the text leaves a question for the implementation, I distinguish that from evidence of an implementation error.

## Findings

### F1 — blocking — §§8–9 — Repair authority after the schedule exists

**Mechanism.** The permission to repair before disclosure conflicts with the unconditional stops. Disclosure is defined through results involving learned degrees. It is possible to see considerable information about the study without seeing such a result. There is also no explicit consequence for a failed replacement gate.

**Example.** A discrepancy between the two generators is discovered before any learned degree is displayed. One reader stops the study under §9. Another repairs the generator, retains the seeds and proceeds under the next paragraph. Both can cite the text.

**Consequence.** The availability of a confirmatory verdict can depend on a decision made after observing the study inputs. Retaining the seeds alone does not remove this freedom.

**Smallest repair.** Replace the two paragraphs on repair and disclosure with:

> **Repairs.** Before the salt is drawn, a correction requires a new public freeze and a passed gate if any file loaded by the gate changed. From the draw onward, the frozen computation and the schedule cannot be changed. A listed stop takes precedence over the interruption rule. A necessary correction to the frozen computation, or an unresolved independent check, leaves no confirmatory verdict. An error confined to the independent recomputation may be corrected and documented.

This deliberately closes the repair window earlier. It preserves the provision for genuine technical interruptions.

### F2 — blocking — Part B, S-14 — The numerical algorithm is not completely specified

**Mechanism.** Four choices remain.

- Whether the smoothing constant 1 is inside `fsum` or added to its rounded result.
- Whether a class fact occurring in several checks contributes once or once per occurrence.
- How the final binary64 value is rounded to an exact multiple of \(10^{-9}\), including halfway cases.
- Whether the convergence test includes the class parameter. The natural reading says yes, but this should be explicit.

`math.fsum` is also described too strongly. Its name is a useful specification. A universal guarantee of correct rounding across platforms is stronger than Python provides.

**Example.** The exact binary64 number \(513/1024\) lies halfway between two successive nanounits. Rounding upward and rounding to nearest-even give different degrees. A resulting source tie can change D2 and D4. I do not know whether this particular ambiguity occurs in the study.

**Consequence.** Independent implementations can disagree even when they implement the same mathematical estimator. The stopping boundary can amplify a small numerical difference.

**Smallest repair.** Replace the numerical opening of Part B with the following, matching the chosen convention to the actual frozen implementation before adoption:

> Use binary64, round-to-nearest ties-to-even, without reassociation. Count one membership per occurrence in a check, including repeated uses of a class fact. Compute each new parameter as `(math.fsum(1.0 - w for each occurrence) + 1.0) / (n + 2)`. Test the maximum absolute change of all nine unrounded parameters. Round each final source parameter, interpreted as its exact binary64 value, to the nearest multiple of \(10^{-9}\), ties to even, and retain that fraction.

If the implementation uses a different rounding operation, specify that operation instead. This is a proposed convention, not a claim about the code.

### F3 — major — §§3–4, §6, Parts B and C — The boundary between inherited and new definitions

**Mechanism.** Several definitions are recoverable by inference but are insufficiently explicit for the independent recomputation.

- Part C gives the C-arrangement score table, but the supplied sections do not explicitly give the aggregation of duplicate direct reports or the general R-arrangement scoring formula.
- Part C requires fixed summation order for the fit, whereas Part B delegates reductions to a numerical library.
- Part A's statement about exact fractions overlooks the internal arithmetic of S-14 and the conversion of degrees to statement scores.
- The second computation is required to agree exactly, with an exception whose scope needs stating.
- Ineligible pairs cannot supply all the quantities otherwise required of every pair.

**Example.** Two agreeing direct reports have degrees 0.6 and 0.8. Taking their maximum gives 0.8. Keeping one report's score can change the OR AUC. The intended maximum is strongly suggested by Part C, but an independent implementer should not need to infer it.

**Consequence.** Different pair values or different decisions to stop are possible from the supplied texts.

**Smallest repair.** Replace the numerical paragraph of §4 and the introductory sentence of the computation table in §6:

> In B, convert degrees to nearest binary64, take the minimum over the premises of each derivation and the maximum over all direct and derived supports of each signed claim. Pool both polarities within each AUC. G compares exact degrees. Apart from the class fit, S-14 iteration and statement scores, test arithmetic is rational. Part B governs the numerical class fit.
>
> The two computations must agree exactly on every defined quantity required by the table, except that corresponding final S-14 source degrees may differ by at most \(10^{-8}\). Ineligible pairs require agreement on eligibility and on the checks applicable before exclusion.

Also identify the admission check in §9 by its frozen file and function. Its rejection conditions are otherwise invisible here.

### F4 — major — §8, Part B — The expected difference has a stronger justification than the draft gives

**Mechanism.** The draft presents the exploration's observed degree range as reassurance and gives two approximate memberships as though they were fixed constants. Part B makes an unconditional assertion about cancellation. The supplied specification supports a more useful mathematical argument.

Every source has at most 119 reports, and every checked report occurs once. Both estimators therefore have at most 119 contributions per source. Since \(0\leq1-w\leq1\), their smoothed degrees lie between \(1/121\) and \(120/121\), apart from negligible numerical rounding. Part C gives a far membership below

\[
\frac{1}{1+8(3.99)^2}<0.0078<1/121,
\]

and a near membership above \(0.9992>120/121\). The true reliabilities are also strictly inside this gap.

**Example.** A previously unseen S-14 degree of 0.03 would fall outside the exploration range but would still satisfy the argument. Conversely, a disagreement affecting an ordinary direct claim cannot be excused by citing the membership issue.

**Consequence.** The cancellation is defensible for the confirmatory estimators. The permission to explain away an AUC difference is presently less precise than the argument permits.

**Smallest repair.** Replace the expected-difference paragraph and Part B's final class-fit sentence with:

> The class-fit reductions can differ in their last digits across numerical libraries. For S-13 and S-14, at most 119 contributions and smoothing bound every degree between \(1/121\) and \(120/121\), up to rounding. All far memberships are below 0.0078 and all near memberships above 0.9992. Thus only comparisons among far-scored claims can change, independently of the degree assignment, and their contribution cancels in Δ. Accept and report a recomputation difference only if confined to these comparisons, with identical eligibility, G, Δ and tests.

Keep the byte-for-byte requirement for the two official runs unchanged.

### F5 — major — §§1, 4–5, Appendix A — The main claim and its printed meaning

**Mechanism.** Four distinctions are blurred.

1. S-13 is a smoothed share.
2. Equality belongs to the null. The test seeks evidence of exceeding the threshold.
3. G is a signed accuracy-gap statistic. Δ is a permutation-relative gain in the mean of two AUCs.
4. A positive contrast against half a reference value is not generally a ratio or an absolute improvement.

**Example.** If the mean Δ of the reference were −0.02 and that of S-13 were −0.005, the mean C4 would be positive despite a negative contribution. The draft's statement that positivity of the reference is necessary is also too strong. A zero reference suffices for the corresponding implication about the observed means.

**Consequence.** The printed success sentence invites an interpretation about ordinary ranking accuracy and absolute improvement that the tests do not establish.

**Smallest repair.** Replace the main claim in §1 with:

> **Main claim.** Over eligible pairs, the mean G and mean Δ of S-13 each exceed half the corresponding mean obtained with the true reliabilities.

Replace the C4 qualification in §5 with:

> C2 and C4 test differences from half the reference means. A positive such difference implies a positive corresponding mean when the reference mean is nonnegative. Report both reference means and their intervals.

For Appendix A, use a common lead-in to the printed outcomes:

> Tanımlanan sentetik dünyalarda, sınıf prototipleri ve özellik gürültüsünün ölçeği verilerek kaynak dereceleri A’da doğruluk etiketleri ve gerçek güvenilirlikler kullanılmadan öğrenildi. Aynı kaynaklar, güvenilirlikleri sabit tutulup bağımsız üretilen B’de değerlendirildi. G, kaynakların doğruluk oranları arasındaki farkları derece sıralamasına göre işaretleyerek ortalar. Δ, doğrudan bildirilen ve yalnızca türetilen ilişki ifadeleri için hesaplanan iki AUC’nin ortalamasının, aynı derecelerin kaynaklara tüm atamalarındaki ortalamasından farkıdır. Karşılaştırmalar değerlendirmeye uygun çiftler üzerinden yapılmıştır.

**Main success:**

> Ana iddia desteklendi. Tutan denetimlerin düzeltilmiş payına dayanan S-13’ün hem G hem de Δ ortalamasının, gerçek güvenilirliklerle elde edilen karşılık gelen ortalamanın yarısını aştığına ilişkin kanıt bulundu. Etkinin yönü dünya tasarımından, büyüklüğü önceki keşiften bekleniyordu.

**Main failure:**

> Ana iddia desteklenmedi. Tutan denetimlerin düzeltilmiş payına dayanan S-13’ün, gerçek güvenilirliklerle elde edilen ortalamaların yarısını hem G hem de Δ için aştığı bu koşuda gösterilemedi. Bu sonuç, etkinin olmadığını göstermez.

The metric definitions, smoothing and threshold language change the **meaning**. Moving shared information into a common lead-in changes only the **form**. The final failure qualification needs no substantive change.

### F6 — major — §5 and Appendix A — The second claim and the four readings

**Mechanism.** S-14 uses its own current parameter as well as its partners' parameters. It does not receive partner reliabilities. Nor does it divide a fixed quantity of doubt among the participants.

**Example.** In the worked violated triple, the three wrongness weights sum to \(15/14\). In a satisfied triple they sum to \(1/2\). Neither is an allocation of a fixed unit of blame.

**Consequence.** The printed wording risks suggesting access to true reliabilities or a different algorithm. The third table row should also specify both measures and the absence of a threshold test for S-14.

**Smallest repair.** Replace the second claim in §1 with:

> **Second claim.** S-14, which estimates each participant's error weight from the check outcome and the current parameters of all participants, has higher mean G and higher mean Δ than S-13.

**Second success:**

> İkinci iddia desteklendi. Denetimin sonucunu ve katılanların güncel parametrelerini kullanarak hata ağırlıklarını hesaplayan S-14’ün hem G hem de Δ ortalamasının S-13’ünkinden yüksek olduğuna ilişkin kanıt bulundu.

**Second failure:**

> İkinci iddia desteklenmedi. S-14’ün hem G hem de Δ ortalamasının S-13’ünkinden yüksek olduğu bu koşuda gösterilemedi. Bu sonuç, fark olmadığını göstermez.

Both estimator descriptions change the **meaning**. The explicit evidence language improves the **form** of the statistical conclusion.

Use these readings for §5, with the common scope from F5.

| Outcome | Exact Turkish reading | Change |
|---|---|---|
| Both pass | Her iki iddia da desteklendi. | Form |
| Main only | Ana iddia desteklendi. S-14’ün iki ölçüde birden S-13’ten üstün olduğu gösterilemedi. | Form |
| Second only | Ana iddia desteklenmedi. S-14’ün iki ölçüde de S-13’ten üstün olduğu desteklendi. S-14 için yarı eşiği sınanmadı. | Meaning clarified |
| Neither | İki iddiadan hiçbiri desteklenmedi. | Form |

The common qualification for all four rows should be:

> S-14’ün yarı eşiğine ilişkin sonuçları betimseldir. Δ’ya ilişkin bir sonuç, iki AUC bileşeninin de aynı yönde değiştiğini göstermez.

**Meaning clarified.** In particular, the D tests alone do not establish S-14's position relative to half.

### F7 — major — §§4 and 6 — What N1 and N8 establish

**Mechanism.** N8 compares two independent applications of the **same** estimator. Conditional exchangeability of A1 and A2 makes its contrast symmetric around zero. The actual second claim compares two different estimators on the same A. Equality of their expected performances would not imply this symmetry.

N1 does exercise the actual D contrasts. Equal reliability makes both reference statistics zero. However, equal reliability alone does not establish that every learned assignment has zero expected Δ. That conclusion needs an appropriate symmetry of the reporting design and evaluation, including eligibility.

**Example.** Under equal reliability, an estimator could systematically assign a higher degree to a source occupying a particular reporting role. If that role also affects the gain from max-min aggregation in B, a permutation baseline need not remove the association. I have no evidence that this occurs here.

**Consequence.** The gate supports several useful null checks. It does not establish calibration at the informative-source boundary of the actual second claim.

**Smallest repair.** Replace the paragraph following the gate tables with:

> N1 exercises the actual D contrasts and the two-claim decision rule with equally reliable sources. N8 tests zero differences between exchangeable repetitions of each estimator with informative sources. It does not test equality of S-13 and S-14 in that setting. Neither control establishes calibration over the composite nulls.

Retain the independent recount sentence.

The allocation of levels itself is sound. Under valid marginal tests, the two intersection claims have strong familywise error control at 0.05. If both nulls hold, the bound is \(0.04+0.01\). If only the second holds, its rejection is contained in rejection at 0.05. No independence assumption between the tests is needed.

### F8 — major — §§1–3 — The explanation of the earlier result and the assumptions

**Mechanism.** S-12 necessarily gives a higher degree than S-13 to a source with unchecked reports, under the stated structure. That does not establish overestimation relative to its true reliability. The correction's observed improvement on reused pairs is also weaker than a demonstrated general explanation of the previous failure.

Part A additionally extends conditional independence of report errors to the assumptions of both estimators. S-13 is a count. S-14 uses an independence model within checks. Class evidence is reused and can be wrong in groups.

**Example.** A source rated 0.70 by S-12 and 0.65 by S-13 can have reliability 0.90. Its S-12 degree is inflated relative to S-13 while still underestimating the reliability.

**Consequence.** The motivation currently suggests a stronger causal diagnosis and closer agreement between model and generator than the evidence warrants.

**Smallest repair.** Replace the final two sentences of §1's first paragraph with:

> In every world two sources had 16 unchecked reports each. Counting these as clean raised their degrees relative to omitting them. On the published pairs, omitting them improved G (§2).

Replace §3's final assumptions sentence with:

> Report errors are independent conditional on the reliabilities. S-14 uses an independence model within each check. Class errors can be shared across checks, and the design favours learning from agreement.

Replace §1's final bold passage with:

> This study tests a correction selected from earlier results on fresh pairs drawn under a pre-specified design. A pass would confirm its performance against the specified threshold in this generator. Improvement over S-12 is descriptive.

The last sentence is particularly important. There is no confirmatory S-13 versus S-12 test.

### F9 — major — §§2 and 7 — Forecasts and the interpretation of failure

**Mechanism.** The forecasts are empirical resampling results following selection. The second resampling of the centre is insufficiently described to justify the broad phrase “counting the uncertainty of the exploration itself.” Section 7 does not specify exactly which quantities were shifted or whether the four contrasts were jointly resampled.

The statement about a failure being unsurprising throughout 0.50–0.53 is a judgment, not a result of the table. At 0.53 the simulated failure frequency is about 14%.

**Example.** Shifting the learned statistic by a constant and shifting it by a multiple of each pair's reference value can produce the same ratio of means with different variance. They yield different power estimates.

**Consequence.** Readers can mistake a selected, model-dependent forecast for an unconditional probability of replication, or interpret a failed test as an informal upper confidence bound.

**Smallest repair.** In §2 retain the empirical forecasts but replace their qualification with:

> These are resampling forecasts conditional on the selected exploration records. The second calculation also resamples the centre. Neither calculation adjusts for selection or uncertainty about the generator.

In §7, if constant shifts were actually used, replace the opening with:

> For each measure, add a constant to every exploration contrast so that its mean equals \((h-1/2)\) times the corresponding reference mean. Resample paired contrasts jointly with replacement, retaining their empirical spread and dependence.

Replace the closing interpretation with:

> Equality is in the null. Under these resampling assumptions the main claim failed in about 46%, 14% and 2% of experiments at shares of 0.52, 0.53 and 0.54 respectively. These frequencies are not confidence limits for a failed study. Percentages are rounded.

Confirm the shift description against the historical calculation. Part D does not settle it.

### F10 — minor — Part B and §6 — Unsupported statements about convergence and independent checks

**Mechanism.** Slow movement after three million iterations does not establish subgeometric convergence or that the stopping criterion is never reached. Indeed, convergence of the iterates implies that their successive differences eventually become smaller than any fixed positive tolerance.

The worked example similarly conflates an approximate stopping result with an exact fixed point and gives an unsupported general explanation in terms of three checks. Section 6 also says that only the hand-made example checks the shared computations, despite describing an independent program on 20 pairs without specifying its coverage.

**Example.** An iteration may require four million steps before satisfying the tolerance. Its observed behaviour at three million would be consistent with the evidence reported here.

**Consequence.** These assertions invite justified objections without contributing to the justification of the cap.

**Smallest repair.** Replace the convergence discussion with:

> Some hand-made examples still changed by at least \(10^{-12}\) after 3,000,000 steps. The 50,000-step cap bounds the computation and defines the estimate in such cases.

Replace the worked example's conclusion with:

> The stopping rule is met after 99 steps. All reported source degrees round to 1/2, whereas S-13 gives s0 a degree of 3/5.

In §6:

> The two computations share the class fit, labels and final differences. The hand-made example checks these separately.

State the coverage of the 20-pair program only to the extent documented.

---

## Answers to the six questions

### 1. What remains free after seeing the data?

The material freedoms are the classification of an error as repairable or terminal, the timing and scope of disclosure, the consequences of a failed replacement gate, the distinction between interruption and stop, and the acceptance of an independent discrepancy as explained. F1 and F4 address them.

F2–F3 concern independent reconstruction. They do not give the official implementation freedom to choose an estimator after the freeze if its code is genuinely frozen.

I find no outcome-dependent choice of sample size, estimator, threshold, test direction or level in the stated decision rule.

### 2. Could careful readers disagree?

Yes, principally through F1–F4. For S-14 I would need to settle the summation convention, repeated class occurrences, convergence comparison and final integer rounding. The check enumeration, simultaneous updates, parity formulas, initialization and treatment of the cap are otherwise sufficiently clear.

Exact verdict reconstruction also requires the pinned critical values. Their rounded examples are insufficient near a boundary. The governing code already supplies this dependency. The descriptive interval and ratio-bound procedures likewise require the frozen files.

### 3. Which factual claims exceed their support?

F7–F10 cover the substantive cases. The strongest overstatements concern rating sources too highly, independence, the generality of the forecasts, and the asserted behaviour of slow iterations.

N8 is a useful control of an informative, paired, exchangeable null. It does not reproduce the informative null of the actual comparison between S-14 and S-13.

### 4. Does each outcome sentence say exactly what its test shows?

No. F5–F6 give the Turkish replacements and classify the changes. The most important corrections concern smoothing, strict exceedance, the meaning of Δ, and S-14's use of estimated parameters. The existing negative qualifications about failure are sound.

The English translations should be regenerated from the repaired Turkish text.

### 5. Is the added value of an expected pass clear enough?

Almost. The draft is unusually candid about prior exploration and selection. It still needs the distinction in F8.

A pass would provide fresh, pre-specified evidence that the selected estimator exceeds the retained benchmark under this generator. The second pass would establish an additional average advantage under the same conditions. Neither establishes that omitting unchecked reports generally cures the earlier failure, that the method transfers to dependent sources, or that the observed degrees are calibrated probabilities.

### 6. What is missing, and what can be deleted?

Add the precise numerical and discrepancy conventions, identify the admission check, and document the resampling transformation. For gate reproducibility, the supporting evidence should also identify the common reliability used in N1 and the exact inversion used in N6.

Delete the unsupported convergence explanation, the generic statement that the study searches for nothing unknown, the approximate membership constants and exploration extrema used to justify cancellation, and the speculative interpretation of three checks in the worked example. The common Appendix A lead-in removes repetition. These substitutions should keep the net growth close to the requested limit.

**Ready after the named repairs.**
