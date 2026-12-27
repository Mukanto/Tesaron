**Recommendation: repair before freezing.** The central statistical design is coherent. The largest remaining risks concern what constitutes the one authorized run, whether an unsuccessful verification can be repaired into a confirmatory result, and whether the printed claims follow from the actual tests.

I reviewed the supplied text only. I distinguish omissions in Part A from matters that might already be settled in sections of the specification or code that were not supplied.

**Owner's decisions.** I would retain the criterion, threshold, N and levels. The important qualification is that a true share of exactly one half lies on the null boundary. Even a system achieving exactly the stated minimum will ordinarily fail. The sensitivity table should make that explicit.

## Findings

### F01 — Blocking — §§8–9, repairs and finality

**Mechanism.** The rule against a confirmatory verdict after seeing learned results applies specifically to a repaired run following a stop. It does not clearly cover a discrepancy during independent recomputation, an error discovered after successful repetition, a failed repeated gate, or an amendment classified as a deviation. “Seen” has no operational definition.

**Example.** Both runs agree and C4 narrowly fails. The independent agent identifies a plausible interpretation under which it passes. The implementation is corrected, the original schedule retained, and the discrepancy reported as resolved. The text does not unambiguously prohibit a confirmatory verdict in this case.

**Consequence.** Resolution of a genuine error can become an opportunity to select the result.

**Replace the last two bullets of §9 with:**

> A repair before any study result involving learned degrees has been disclosed is permitted only with a published explanation, a new manifest, the original schedule and a passing gate if any file loaded by the gate changed. Disclosure includes pair values, summaries and pass/fail information, to any person or agent. After disclosure, any change affecting a study record, test or decision, or any unresolved verification failure, precludes a confirmatory verdict. All deviations and their effects are published.

Distinguish corrections to an independent checker that establish agreement with the unchanged frozen computation from corrections to that computation itself.

### F02 — Blocking — §4, decision arithmetic and governing texts

**Mechanism.** Part C supplies requirements absent from the governing Part A. These include critical values for reduced samples, equality at the cutoff, and numerical conventions. The three displayed critical values may be rounded descriptions or decision constants. Part C is background under line 9.

**Example.** One pair is ineligible. One reader uses the displayed 999-df cutoff, another uses a newly calculated 998-df cutoff, and a third uses the implementation's pinned constant. Their decisions can differ. A zero-variance test also has no ordinary t-test p value despite the unconditional printing requirement.

**Consequence.** An independent reader cannot reconstruct every permitted verdict from the governing text and records.

**Replace lines 60–61 with:**

> N = 1,000 scheduled pairs. All tests use the same n eligible pairs and sample variance s² with divisor n−1. A test passes iff s² > 0, the mean m > 0 and n·m² ≥ c²·s², using exact fractions and the frozen critical-value table for df = n−1 (989–999), published with this file. The main claim passes iff both C2 and C4 pass. K never changes it. Print all three unadjusted upper-tail t probabilities with a verdict, marking zero-variance probabilities undefined.

Publish the actual decision constants, including their full pinned precision. Delete the three abbreviated constants from the normative sentence.

### F03 — Blocking — §§2, 8, salt and schedule

**Mechanism.** One draw is required, but the exact commitment and schedule are incompletely specified. Missing details include salt bytes versus hexadecimal text, core-hash serialization, index formatting and the treatment of excluded or duplicate seeds. Part D F02 promises a public plan commitment. Part A commits only the salt digest.

**Example.** The same 32 random bytes permit hashing the raw bytes or their 64-character hexadecimal representation. Likewise, a terminal newline changes the core hash. Several schedules can therefore be derived from one honest draw without drawing again.

**Consequence.** The purportedly unique experiment is insufficiently bound before results become available.

**Replace §8.2–3 with:**

> After the public freeze, one independent session draws `secrets.token_hex(32)` once. Before any study computation publish the salt commitment and the SHA-256 commitments of the complete plan and ordered seed list. The frozen driver defines the exact byte encodings, core-hash serialization and seed derivation given below. Publish those definitions with the manifest. A duplicate or excluded seed stops the study without a verdict. No redraw or alternative schedule is permitted.

Retain the existing seed formula. Identify the two excluded seeds in the freeze record. The driver reference avoids inventing encodings that might disagree with the existing implementation.

### F04 — Major — §§8–9, repetition, recomputation and publication

**Mechanism.** The independent check refers to already published records before publication. There is no explicit first-attempt preservation requirement, treatment of a missing selected pair's statistics, or publication obligation covering an abandoned run. “Within 7 days of the run” has no unequivocal starting event.

**Example.** A repeated file differs. The second computation is classified as interrupted and repeated until identical. Alternatively, a stopped study publishes its reason but neither its salt nor its completed records.

**Consequence.** A reader cannot distinguish a successful independent verification from selective retention of attempts.

**Replace §8.5–7 and §9's interruption bullet with:**

> Preserve both attempts. Only missing work after a documented technical interruption may be resumed from its original seeds. Any difference between completed records or result files stops the study.
>
> Before publication a fresh agent receives the governing texts, critical constants, records and tables without the implementation. It verifies all three decisions and reconstructs indices 0, 50, …, 950, verifying eligibility alone where a pair was dropped. Publish its program, findings and resolution of every discrepancy.
>
> Within seven days of the first study computation publish the salt, plan, records, tables, verification results and report, including incomplete attempts and reasons for any absence of a verdict.

For a freeze followed by no start, record that fact publicly as well. The note currently imposes no starting deadline.

### F05 — Major — §§3–4, Part B §§3.9, 4.3, Part C §2

**Mechanism.** Several conventions needed to reproduce a pair are scattered or implicit.

- The scoring unit must be a distinct signed claim. Report accuracy instead counts reports.
- The reliability representation used for scoring must be distinguished from the integer threshold used in generation.
- The simplified C scoring table assumes that the near membership does not cap the input degree. Part C explicitly provides a general-scoring fallback.
- Part B permits continuing without usable class evidence. Part A requires a stop.
- The displayed Part B excerpt does not establish the complete PCM summation order, final membership evaluation or collapse criterion. These may be in the omitted §2.6.
- The A-only scope of the rules ablation and the exact arithmetic conventions should be normative.

**Example.** Two E reporters agree. Counting two OR observations rather than one changes the AUC. If an input degree exceeds the near membership, the simplified C table and ordinary max-min scoring can also disagree.

**Consequence.** Independent implementations can produce different M and C4 values. Differences in learning can affect all three tests.

**Insert after line 52:**

> Count reports for a and n, distinct signed closure claims for AUC, with correctness as the positive class. Use r = R/1000. The rules ablation changes A alone. Degrees and all statistics are exact fractions, with binary64 membership and claim-score comparisons as specified. General max-min scoring governs every assignment whenever the shortcut's strict separation conditions fail. An unusable fit in either world stops the study, overriding the specification's fallback.

Confirm that the referenced §2.6 actually fixes the remaining PCM details. I cannot establish their absence from the full specification.

### F06 — Major — §§1, 5, Appendix A, interpretation of the tests

**Mechanism.** The main tests establish positive mean contrasts. Absolute improvement requires a positive reference. Part D F07 correctly identifies the logical issue but incorrectly treats a large simulation as proof of impossibility. K measures a difference in G, with no half-reference criterion. The third row of §5 introduces one anyway.

**Example.** Arithmetically, a mean learned Δ of −0.01 and reference Δ of −0.04 give a positive C4 contrast. This illustrates the logical gap, not a prediction that such a study sample is plausible. K can also be positive while both arms have negative G.

**Consequence.** The printed verdict can assert a direction or magnitude that the corresponding test does not independently establish.

**Replace the main claim in §1 with:**

> In eligible pairs, both learned-degree measures exceed half their respective true-reliability references on average. The measures are source ordering G and the improvement Δ over reassignment.

**Replace the four readings of §5 with the following Turkish equivalents:**

| C2 and C4 | K | Reading |
|---|---|---|
| Both pass | Passes | Ana iddia ve K, tanımlanan dünyalarda ve verilen bilgiler altında desteklendi. |
| Both pass | Fails | Ana iddia desteklendi. Kuralların ve onlarla birlikte sınıf kanıtının G’yi artırdığı gösterilemedi. |
| One or both fail | Passes at 0.01 | Ana iddia desteklenmedi. Kuralların ve onlarla birlikte sınıf kanıtının G’yi artırdığı desteklendi. |
| One or both fail | Fails | Ne ana iddia ne de K desteklendi. |

**Appendix A, main success.** Retain the first sentence. Replace the remaining sentences with:

> Öğrenilen derecelerle elde edilen kaynak sıralama ölçüsü G, gerçek güvenilirliklerle elde edilen G’nin yarısını ortalamada aştı. Aynı sonuç, derecelerin kaynaklara bütün olası dağıtımlarının ortalamasına göre hesaplanan sıralama farkı Δ için de elde edildi. Δ’nın dayandığı ölçü, doğrudan o işaretle bildirilen ilişki ifadeleri ile o işaretle bildirilmeyip türetilen ilişki ifadelerinin AUC’lerinin eşit ağırlıklı ortalamasıdır. Etkinin yönü bu dünyaların tasarımından bekleniyordu. Sınanan, büyüklüğüdür.

**Main failure:**

> Ana iddia desteklenmedi. Öğrenilen derecelerin G ve Δ ölçülerinin her ikisinde de gerçek güvenilirliklerle elde edilen değerin ortalamada en az yarısına ulaştığı bu koşuda gösterilemedi. Bu sonuç, etkinin olmadığını göstermez.

**K success:**

> Bu kestiricide, öğrenme sırasında kuralların ve onlarla birlikte sınıf kanıtının devreye alınması, ikinci dünyadaki kaynak doğruluk oranlarını sıralama ölçüsü G’yi uygun çiftler üzerinde ortalamada artırdı.

**K failure:**

> Bu kestiricide, öğrenme sırasında kuralların ve onlarla birlikte sınıf kanıtının devreye alınmasının, ikinci dünyadaki kaynak doğruluk oranlarını sıralama ölçüsü G’yi uygun çiftler üzerinde ortalamada artırdığı bu koşuda gösterilemedi. Bu sonuç, etkinin olmadığını göstermez.

Update the English translation to match. There is no need for an additional confirmatory test.

### F07 — Major — §5, Appendix A, descriptive reporting

**Mechanism.** The descriptive list does not freeze interval methods, aggregation, missing-component denominators, the several ablations, or the bound search. Part D F09 accepts a disclosure that remains missing. The lower bound can be censored by the search range. Part C's conditions for reporting it are absent.

**Example.** An analyst reports a pooled AUC instead of the mean pair AUC, chooses the more attractive interval, or prints −10 as a valid lower bound when the actual crossing lies below −10.

**Consequence.** The formal verdict survives, but its presentation can be selected after inspection.

**Replace the opening of line 76 with:**

> Publish every listed descriptive result using the frozen report definitions, including arm inputs, component membership, aggregation, missing-value rules, interval methods and precision. Publish those definitions at freeze. None changes a verdict.

**Appendix A, replace lines 166–169 with:**

> C4 ortalamasına katkılar: OR {…}, D {…}. Her katkı, ilgili bileşende öğrenilen derecelerin ortalama sıralama farkından gerçek güvenilirliklerin ortalama sıralama farkının yarısı çıkarılarak elde edilen değerin yarısıdır.
>
> Bileşen AUC’sinin aynı derecelerin bütün dağıtımlarındaki ortalamasından farkı, uygun çiftler üzerinden ortalama: öğrenilen derecelerde OR {…}, D {…}, gerçek güvenilirliklerde OR {…}, D {…}.
>
> Öğrenilen derecelerle, ilgili AUC’nin tanımlı olduğu uygun çiftler üzerinden ortalama AUC: OR’un olumlu işaretli ifadeleri {…} ({…} çift), olumsuz işaretli ifadeleri {…} ({…} çift), D {…} ({…} çift). Rastgele sıralamada beklenen AUC 0,50’dir.
>
> G için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, arama aralığı [−10, 10], adım 0,0001, aşağı yuvarlanmış): {…}. Δ için aynı biçim kullanılır.

Add the following to the reporting definition:

> Apply both existence conditions of design §3 separately to G and Δ. Report failures with reasons and crossings outside the search range as censored.

The step of 0.0001 is a proposed specification consistent with four-decimal downward rounding. Verify it against the implementation before adoption.

### F08 — Major — §6, interpretation of the gate

**Mechanism.** “Complete evaluation code” conflicts with Part C §7's description of the fast path. N2 and N3 test raw quantities, not the registered half-reference contrasts. The controls have nonzero rejection counts. Neither those counts nor N6 establish universal failure of a wrong system. The Wilson confidence convention is missing.

**Example.** N3 records 27 raw G rejections in 500 experiments. A reader of “the report count alone ... fail[s]” could reasonably understand that none passed, or that the main claim was tested directly.

**Consequence.** The gate appears to establish stronger discrimination and implementation coverage than it actually demonstrates.

**Replace the opening of §6 with:**

> The gate used 500 experiments of 1,000 pairs per condition, principally through the fast path, with the first two pairs of each condition also checked through the primary path. The acceptance limit was 38 false passes per 500.

If intended, append “one-sided 95% Wilson upper limit below 0.10.” That convention yields the stated cutoff. An ordinary two-sided 95% Wilson interval does not.

**Replace line 96 with:**

> Equal degrees give identically zero G and Δ. N2 and N3 measured rejection frequencies for raw G and Δ. N6 checked the registered contrasts with inverted reliabilities. These controls met their specified acceptance criteria.

In the table, replace “zero” with “zero in expectation” where appropriate. Give actual counts or an explicit denominator for T, N6, B1 and P1. Label N1's “any claim” as the union of the main verdict and K.

Replace “§6 measures it” in line 62 with “§6 estimates rejection frequencies under selected controls.”

### F09 — Major — §§5, 7, sensitivity

**Mechanism.** The mixture specifies much more than a mean share. It specifies variability and dependence between the two measures. The table estimates pass frequencies at selected mixture settings. It supplies neither an inversion for the learned system nor a guarantee over the continuum above 0.60.

**Example.** Two estimators can both achieve a mean share of 0.60 while having different variances and different probabilities of joint rejection. One can fail considerably more often than the displayed mixture.

**Consequence.** A failed study may be interpreted as evidence excluding a learned effect of 0.60, which the table cannot establish.

**Replace line 74 with:**

> Failure does not establish absence of an effect. §7 gives pass frequencies for one artificial family of degrees.

**Replace the last three sentences of line 117 and line 119 with:**

> Under this mixture the main test passed in 16/500 experiments at X = 0.50, 411/500 at 0.55 and 500/500 at each larger setting tested. Equality with the threshold belongs to the null. These frequencies describe this mixture only. They neither estimate the learned system's power nor exclude a particular learned share after failure.

Specify that the shuffle is uniform over all assignments, independently for each pair, including the identity.

### F10 — Minor — §§1–3, 5–6, scope of factual assertions

**Mechanism.** Several assertions omit their conditioning or verification limits. The worlds share a design as well as reliabilities. Report errors are independent conditional on reliabilities. Class flips are shared within blocks. A statement about what nobody has seen cannot be established by a seal. A direct disagreement counter alone does not describe the rule-enabled estimator.

**Example.** Two reports from the same source have correlated correctness marginally over its random reliability. Two entities in the same block share the class flip. An outsider cannot establish historical blindness from the published diagnostic implementation.

**Consequence.** Readers may infer stronger independence, baseline equivalence and auditability than the design provides.

**Make these sentence substitutions:**

- §1 — “The registered ordering test of v0.6 passed with learned, equal, shuffled and inverted degrees.”
- §2.3 — “The study team reports that before freeze no learned-degree result against truth on a normal world was inspected or retained. The diagnostic checks disclose agreement only.”
- §3 — “Conditional on the assigned reliabilities and fixed design, A and B are generated independently. Report correctness trials are conditionally independent. Feature errors include shared block flips.”
- §5 — “A local counter of the specified C, R and E conflicts, with the same smoothing, reproduces these degrees.”
- §6 — “The external review reported no remaining calculation error in the reviewed implementation. Review and agreement checks cannot establish the absence of errors.”

The historical timing of the threshold decision should remain attributed to the author's decision record.

## Answers to the six questions

**1. What remains free after seeing data?**

F01–F04 and F07 cover the consequential choices. They include choosing an interpretation of the committed schedule, distinguishing interruption from stop, retaining attempts, classifying discoveries as repairs or deviations, deciding whether independent disagreements are resolved, handling incomplete publication, and selecting descriptive methods. The text already prohibits redraws, replacement of ineligible pairs, changing N to improve results, and rescuing a failed verdict descriptively.

**2. Can careful readers disagree?**

Yes. F02 covers verdict arithmetic. F05 covers pair computation. F07 covers descriptive quantities. The most important governing-text mistake is treating Part C as background while relying on several of its provisions to make Part A executable. I found no disagreement between A and C in the three algebraic contrast definitions themselves.

**3. Which factual claims go too far?**

F06 and F08–F10. The principal issues are absolute improvement inferred from a relative contrast, universal statements about wrong systems, complete-path coverage of the gate, sensitivity extrapolation, unconditional independence and historical blindness. The reported v0.6 ratio is appropriately described as rough. Its arithmetic is consistent with the displayed numbers.

**4. Do the printed sentences match their tests?**

The positive main sentence and the third outcome row require substantive correction. K's sentences are substantially sound once their metric and scope are explicit. The negative sentences correctly avoid interpreting failure as absence. The component contribution formula is mathematically correct. Its aggregation and the bound disclosure need clarification. Exact Turkish replacements are in F06–F07.

**5. What can an outsider not verify?**

An outsider cannot establish uniqueness or randomness of the salt draw, absence of unpublished previews or abandoned runs, historical blindness, actual process isolation, independence of authors or sessions, or completeness of the reported development history. Public commitments and reproduction can establish consistency with the published experiment. The note acknowledges only part of this distinction.

Add one sentence to §8:

> Public artifacts permit verification of the declared computation and commitments. Historical blindness, uniqueness of the draw, absence of private trials and independence of sessions remain attestations.

**6. What is missing, and what can be deleted?**

The missing reader-facing artifacts are the critical-value table, exact schedule serialization, excluded-seed identifiers, frozen descriptive definitions and an explicit publication inventory. These can be references to existing frozen artifacts, keeping the note short.

Delete the redundant “Wrong systems” narrative after correcting the gate table, the approximate runtime, the process-count detail unless it affects reproducibility, and the implementation history about adding a driver option. Move review provenance and development detail to the existing background materials. Close every angle-bracket field and freeze `texts.json` with the rest.

The repairs can largely replace existing prose. They should require little additional narrative beyond the decision arithmetic, verification rule and auditability sentence.

**Ready after the named repairs.**
