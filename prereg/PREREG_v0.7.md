# Pre-registration: Tesaron v0.7

**Status: FROZEN**, with the code in `v07/`, by the manifest `prereg/v07/FREEZE_v0.7.json`; see `prereg/v07/FREEZE_RECORD.md`. Approved by the author on 2026-12-27.

- **Author:** Hazar Şimşek (theory and decisions). Design and text: Claude (Opus 5.6). Code: a coding agent (Sonnet 5.6), audited by the designer. World specification and adversarial reviews: GPT-6.3 Astra (OpenAI).
- **Relation to earlier versions:** v0.2 to v0.6 are closed; their files, verdicts and readings stand. The system (`tesaron/`, estimator S-12, decoder) is unchanged. New are the question, the worlds, the evaluation and the salt.
- **Governing texts:** this file; for the exact definitions the world specification `prereg/v07/WORLD_SPEC.md` (generator, class fit, closure, learned degrees, scores in B, ties: its §§2–6); and three frozen files of the code: the critical values (`evaluation/critical.py`), the definitions of the printed results (`evaluation/tables.py`, `evaluation/texts.json`) and the encodings of the schedule (`araclar/kosu.py`); their paths are relative to `v07/`. S-12 of `SPEC_v0.5.md` stays the general definition of the estimator. Where they differ, this file holds. The plan, the design and the reviews with their answers are published as background.

## 1. Question and claims

v0.6 showed that the system's scores order claims better than chance. Repeated after the run with equal, shuffled and inverted source degrees, the same test passed as well, so it said little about what the system learns about its sources. v0.7 asks that question directly.

**Main claim.** Source degrees learned in one world without truth labels predict how accurate the same sources are in an independent world, and help to order the claims there, on average over the eligible pairs **at least half as well as the true reliabilities do**.

**Separate claim K.** Switching on the rules (and with them the class evidence) during learning improves the prediction of source accuracy.

The direction of the main effect is expected from the design of the worlds: sources are better than chance and err independently. Its size is what is tested. This is why the comparison is "at least half of what the truth would give", not "more than zero".

The exact sentences that are printed are in Appendix A (Turkish, with a translation).

## 2. What is known before the run

1. **v0.6, computed after its run:** macro-AUC 0.686 with learned degrees, 0.656 with the same degrees shuffled, 0.725 with the true reliabilities. The rough ratio is 0.030 / 0.069 ≈ 0.43, slightly below one half. Measure, worlds and split differ from v0.7. The author fixed the threshold at one half before seeing this ratio and kept it after seeing it.
2. **The size of the reference on these worlds:** with the true reliabilities as degrees the mean of G is 0.1500 and the mean of Δ is 0.1201 (500,000 pairs of the gate; no learned degree involved).
3. **What has not been seen:** the team reports that no value computed from learned degrees together with truth on a normal world was looked at or kept. The tests of the code compute such values for diagnostic pairs (20 in the usual suite, 100 in the full one) inside a sealed object and report only whether two ways of computing agree. The seal protects against accident, not against intent.
4. The gate, the calibration of the generator and the sensitivity table (§7) used other name spaces than the study. Two development seeds are excluded from the study for ever.

## 3. Worlds and system

**Unit: a pair of worlds (A, B).** Eight sources, 16 entities, two classes, five relations, eight rules with two premises each, 840 reports per world (91 to 119 per source). Setting g = 2, J = 40, chosen on 2026-12-25 from label-free measures by a rule written beforehand.

- For every pair eight reliabilities are drawn anew, one from each of eight strata between 0.58 and 0.97, and assigned to the source names at random. Given the reliabilities, A and B are generated independently.
- The whole structure of the reports is made before truth and does not depend on the reliabilities. How often an atom is reported says nothing about whether it is true. Given the reliabilities, report errors are independent. There is no copying.
- The class evidence can be wrong, for whole groups of four entities at once, and a correct report can be blamed for a conflict.

**What the system receives:** the reports, the feature rows, the rules, the class prototypes and the scale of the feature noise. It never receives truth labels or reliabilities. The prototypes are information about the world, and the printed sentence says so.

The generator follows a specification written by a model that did not see the earlier generator. A second generator, written by the designer from the same text, must give the same eight tables byte for byte for every pair of the study.

## 4. Quantities and tests

| Symbol | Definition |
|---|---|
| a(s) | share of correct reports among all reports of source s in B |
| G(d) | mean over the 28 source pairs of sign(d_i − d_j)·(a_i − a_j); equal degrees contribute 0 |
| M(d) | mean of two AUCs in B, ties one half: OR (relation claims reported directly with that sign) and D (all other relation claims that are derived). Class claims do not enter |
| Δ(d) | M(d) minus the mean of M over all 8! = 40,320 assignments of the same eight degrees to the sources |
| L, 0, r | degrees learned on A with rules; without rules; the true reliabilities used as degrees |

A learned degree is (n − c + 1) / (n + 2): n is the number of reports of the source in A, c the number of them without which the set of conflicts would change (S-12).

Accuracy a and n count reports. The AUCs count distinct signed claims of B's closure, correct ones as positive. The true reliabilities are the drawn thousandths. "Without rules" changes learning on A only; B is always scored with rules. Memberships and scores are compared as binary64 numbers, everything else is an exact fraction. General max–min scoring decides wherever a shortcut's conditions do not hold. An unusable class fit in either world stops the study; the specification's fallback does not apply.

| Test | Value of a pair | One-sided level |
|---|---|---|
| **C2** recognition | G(L) − ½·G(r) | 0.04 |
| **C4** contribution | Δ(L) − ½·Δ(r) | 0.04 |
| **K** rules | G(L) − G(0) | 0.05 if the main claim holds, otherwise 0.01 |

- **N = 1,000 scheduled pairs, fixed.** All three tests use the same n eligible pairs, the mean m and the sample variance s² with divisor n − 1. A test passes if and only if s² > 0, m > 0 and n·m² ≥ c²·s², in exact fractions; c is the pinned one-sided critical value of Student's t for n − 1 = 989 … 999 degrees of freedom (at 999, rounded: 1.7525, 1.6464, 2.3301 for 0.04, 0.05, 0.01).
- **The main claim holds only if C2 and C4 both pass.** K never changes the main verdict. The three raw p values are printed with every verdict; with zero variance p is undefined.
- The total error of 0.05 is nominal: the division over the tests is exact, the t-test itself is approximate for these distributions. §6 estimates it under selected conditions.
- **Eligibility:** B has at least one correct and one wrong claim in OR and in D. An ineligible pair is dropped without replacement and counted. None of the 1,000,000 normal pairs of the gate and of §7 was ineligible. With more than ten dropped pairs there is no verdict.

## 5. What each outcome means

| C2 and C4 | K | Reading |
|---|---|---|
| both pass | passes | The main claim and K are supported, in these worlds and with the given information |
| both pass | fails | The main claim is supported. That the rules, and the class evidence with them, improve G is not shown |
| one or both fail | passes at 0.01 | The main claim is not supported. That the rules, and the class evidence with them, improve G is supported |
| one or both fail | fails | Neither is supported |

- A test that fails does not show that there is no effect. §7 gives pass frequencies for one artificial family of degrees.
- C4 is a mean of two components and can pass through OR alone. The parts of OR and D are printed next to the verdict. Likewise C4 alone implies an improvement only if the mean of Δ(r) is positive (0.120 in §2); that mean is printed with its interval.
- Descriptive results never change a verdict. All of them are published, as `evaluation/tables.py` and `evaluation/texts.json` define them (arms, components, averaging, missing values, intervals, rounding): raw G and Δ with intervals; the ratios of means with their lower bounds; M against 0.50; the arms with equal degrees, with the report count alone, without rules and without class facts; AUCs of OC, OR (positive, negative, single source), D (weak, other) and all claims pooled.

**Not claimed, whatever the outcome:** that consistency with rules shows reliability; that the system reasons in general; that it learns from contradictions (the design does not separate causes); that it beats simple methods (in these worlds a program that only counts the violated arrangements of three fixed kinds, without general inference, gives the same degrees); that all claims together are ordered better; that degrees are probabilities; anything about real sources, natural language or finance.

## 6. Controls

**The gate (2026-12-27, passed).** Experiments of 1,000 pairs, 500 per condition unless stated. The values come from the fast of the two ways of computing; the first two pairs of every pool were also computed the other way, with the same result. At most 38 false passes in 500 were allowed (one-sided 95% Wilson upper limit below 0.10).

| Condition | Expected | Found |
|---|---|---|
| All sources equally reliable, learned degrees (N1) | no effect | C2 15, C4 19, K 6; main claim or K 12 |
| True reliabilities shuffled (N2) | raw G and Δ zero on average | 21, 18 |
| Degrees from the report count alone (N3) | raw G and Δ zero on average | 27, 22 |
| Mixture in which rules cannot help (N5) | K zero on average | 21 |
| Exactly half of the truth (N7) | C2 and C4 at the boundary | 18, 18; both 14 |
| True reliabilities (T) | C2 and C4 pass | both pass (1 experiment) |
| True reliabilities inverted (N6) | C2 and C4 fail | both fail (1 experiment) |
| Broken generator that leaks through the count (B1) | C2 and C4 of the count arm pass | both pass (1 experiment) |
| Simple world of the first draft (P1) | raw G and K pass | both pass (1 experiment) |

**Wrong systems.** Equal, shuffled and inverted degrees all passed the test of v0.6. Here equal degrees give exactly zero G and Δ. Shuffled degrees (N2) and degrees from the report count alone (N3) passed the raw tests in 3.6% to 5.4% of the experiments, at a nominal level of 4%. Inverted true reliabilities failed C2 and C4 (N6).

**The computation.** Every pair of the study is computed in two ways, which must agree exactly: degrees, scores, AUCs, and for the first 50 pairs the means over all assignments. Learning is repeated in a separate process that receives A's system input alone. A hand-made example with 47 reports, calculated by a program that imports nothing of the project, gives the same C2, C4 and K. The external reviewer read the code and reported no error in the calculation. Reviews and agreement between two ways cannot show that there is none.

**Known limits of the controls.** The two ways share the class fit, the labels and the final differences; only the hand-made example checks those. The arm without class facts is computed in both ways for the first 100 pairs only. The gate is a coarse filter and does not prove the level.

## 7. How much a failed test tells

Artificial degrees with a known share X: with probability X a pair gets the true reliabilities as degrees, otherwise the same values in a random order, drawn uniformly from all 40,320 for each pair. 500 experiments of 1,000 pairs. No learned degree was used.

| X | C2 passes | C4 passes | both pass (main claim) | SD of C2 / mean G(r) | SD of C4 / mean Δ(r) |
|---|---|---|---|---|---|
| 0.40 | 0.0% | 0.0% | 0.0% | 0.582 | 0.589 |
| 0.50 | 3.2% | 3.8% | 3.2% | 0.577 | 0.583 |
| 0.55 | 84.6% | 83.4% | 82.2% | 0.568 | 0.574 |
| 0.60 | 100.0% | 100.0% | 100.0% | 0.555 | 0.560 |
| 0.65 | 100.0% | 100.0% | 100.0% | 0.536 | 0.541 |
| 0.70 | 100.0% | 100.0% | 100.0% | 0.511 | 0.517 |
| 0.80 | 100.0% | 100.0% | 100.0% | 0.442 | 0.448 |
| 1.00 | 100.0% | 100.0% | 100.0% | 0.061 | 0.088 |

The mean of G(r) was 0.1500 and the mean of Δ(r) 0.1202; no pair was dropped. **A system that reaches exactly one half belongs to the null hypothesis and normally fails:** under this mixture the main claim passed in 16 of 500 experiments at X = 0.50, in 411 at 0.55 and in all 500 from 0.60 on. These frequencies describe this mixture only. Learned degrees may vary more from pair to pair; the table neither gives their power nor excludes a particular share after a failed test.

## 8. The run

1. **Freeze.** The code goes unchanged into the repository under `v07/`, with this file and a manifest: SHA-256 of every file of `worldgen/`, `evaluation/`, `second/` and the driver, and of all 246 modules of `audit/` and `tesaron/` that it may import. The core hash is the SHA-256 of the sorted lines "path:sha256" of these two groups. The manifest also lists this file and the world specification. The freeze is a public commit with green tests.
2. **Salt.** Only after that commit is public, an independent session draws `secrets.token_hex(32)` once. No second draw for any reason.
3. **Schedule.** Pair seed i = the first 16 bytes, big-endian, of SHA-256 of `TESARON-V07-STUDY|{core}|{salt}|pair|{i}`, i = 0 … 999 in decimal without padding, core and salt as 64 lower-case hexadecimal characters, all in UTF-8. The driver refuses a doubled seed and the two development seeds 990000001 and 990000002; then there is no run.
4. **Commitment.** Before the first pair is computed, the freeze record publishes the SHA-256 of the salt (of its 64 characters, without a line end) and of `PLAN.json`, which holds the salt, all seeds and all code hashes.
5. **Run.** Python 3.14.2, NumPy 2.4.1, no byte code in the code folders. No value is shown while it runs.
6. **Repetition.** The whole run is computed a second time from the same plan, into a second folder; both are kept. **The verdict counts only if every record and both result files are the same byte for byte.** Any difference stops the study.
7. **Independent recomputation, before publication.** A fresh agent receives this file, the world specification, the critical values, the records and the tables, but no other code. It writes its own program and recomputes the three tests from the records of all pairs, and C2, C4 and K of the pairs 0, 50, …, 950 from their tables (for an ineligible pair only the eligibility). Its program, its findings and the resolution of every difference are published.
8. **Publication** of the salt, the plan, the records, the tables, the checks and the report, whatever the outcome, within seven days of the first computed pair. This holds for an unfinished run as well. If no run follows the freeze, that is stated publicly.

**What an outsider cannot check:** the published files allow the computation and the commitments to be verified. That the salt was drawn once, that nothing was looked at beforehand, that no attempt was left out and that the sessions were separate remain statements of the team.

## 9. Stops and deviations

- **The run stops without a verdict** if a class fit is unusable, two ways of computing differ, a pair is refused by the admission check, or a record is doubled or inconsistent in itself. The reason is published.
- **A technical interruption is not a stop.** Only missing pairs are computed, from the same seeds; finished records stay as they are. The interruption is reported.
- **Repair before disclosure.** As long as no result of the study that involves learned degrees has been disclosed, an error in the code may be repaired, with a published explanation, a new manifest, the seeds of the first schedule and a new gate if a file it loads has changed. Disclosure means that any person or agent has seen a pair value, a summary or a pass or fail.
- **After disclosure** no change may touch a record, a test or a decision. If such a change turns out to be necessary, or a check of §8 stays unresolved, there is no confirmatory verdict. An error in the recomputing program itself may be corrected; the frozen computation stays.
- Every deviation from this file is listed in the report with its effect.

## 10. Decisions of the author

| Date | Decision |
|---|---|
| 2026-12-22 | Plan; narrow printed sentence; the true effect stays hidden during development; the specification is written by Astra |
| 2026-12-25 | Five changes after the finding on H1; worlds of draft 2; criterion "at least half"; the threshold kept after the ratio 0.43 was known; setting g = 2, J = 40 by the label-free rule |
| 2026-12-27 | Evaluation design, N = 1,000, printed sentences; the gate; three wordings of the design after the code review; threshold kept with the table of §7 in view; the texts of Appendix A, salt, recomputation, publication and repair rules |
| 2026-12-27 | This file and its freeze |

Rejected findings of the external reviews, with reasons, are published in `prereg/v07/`.

## Appendix A. Printed texts

**If the main claim holds (approved 2026-12-27):**
> Tanımlanan sentetik dünya çiftlerinin değerlendirmeye uygun olanlarında, sınıf prototipleri ve özellik gürültüsünün ölçeği verilmiş olarak, kaynak dereceleri birinci dünyada doğruluk etiketi ve gerçek güvenilirlik kullanılmadan öğrenildi. Bu dereceler, aynı kaynakların bağımsız üretilen ikinci dünyadaki doğruluk oranlarını sıralamada, gerçek güvenilirliklerin ortalama başarısının en az yarısını gösterdi. Dereceleri öğrenildikleri kaynaklara vermek, bileşen içi sıralama ölçütünü (doğrudan bildirilen ilişki ifadeleri ile aynı işaretle bildirilmemiş olanların AUC'lerinin eşit ağırlıklı ortalaması), aynı derecelerin bütün olası dağıtımlarının ortalamasına göre iyileştirdi; bu iyileşme, gerçek güvenilirliklerin kendi dağıtımlarına göre sağladığının ortalamada en az yarısıydı. Etkinin yönü bu dünyaların tasarımından bekleniyordu; sınanan, büyüklüğüdür.

*Translation:* In the eligible pairs of the defined synthetic worlds, with the class prototypes and the scale of the feature noise given, source degrees were learned in the first world without truth labels or true reliabilities. In ordering the same sources by their accuracy in an independently generated second world, these degrees achieved on average at least half of what the true reliabilities achieve. Giving the degrees to the sources they were learned for improved the ordering within components (the equally weighted mean of the AUCs of directly reported relation claims and of those not reported with the same sign) compared with the mean over all possible assignments of the same degrees; on average this improvement was at least half of the one that the true reliabilities give over their own assignments. The direction of the effect was expected from the design of these worlds; its size is what was tested.

**If the main claim does not hold (approved 2026-12-27):**
> Ana iddia desteklenmedi: öğrenilen derecelerin, gerçek güvenilirliklerin sağladığının ortalamada en az yarısını iki ölçüde birden sağladığı bu koşuda gösterilemedi. Bu sonuç, etkinin olmadığını göstermez.

**If K holds (approved 2026-12-27):**
> Bu kestiricide, öğrenme sırasında kuralların ve onlarla birlikte sınıf kanıtının devreye alınması, kaynakların ikinci dünyadaki doğruluk oranlarını sıralama başarısını ortalamada artırdı.

**If K does not hold (approved 2026-12-27):**
> Öğrenme sırasında kuralların ve onlarla birlikte sınıf kanıtının devreye alınmasının, kaynakların ikinci dünyadaki doğruluk oranlarını sıralama başarısını ortalamada artırdığı bu koşuda gösterilemedi. Bu sonuç, etkinin olmadığını göstermez.

**Lines next to the verdict:**
> C4 ortalamasına katkılar: OR {…}, D {…}. Her katkı, o bileşende öğrenilen derecelerin iyileştirmesi ile gerçek güvenilirliklerin iyileştirmesinin yarısı arasındaki farkın yarısıdır.
> Bileşen AUC'sinin, aynı derecelerin bütün dağıtımlarındaki ortalamasından farkı (uygun çiftler üzerinden ortalama): öğrenilen derecelerde OR {…}, D {…}; gerçek güvenilirliklerde OR {…}, D {…}.
> Öğrenilen derecelerle, AUC'nin tanımlı olduğu uygun çiftler üzerinden ortalama AUC: OR'un olumlu ifadeleri {…} ({…} çift), OR'un olumsuz ifadeleri {…} ({…} çift), D {…}. Rastgele sıralamada beklenen AUC 0,50'dir.
> G için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, arama aralığı −10 ile 10, adım 0,0001, aşağı yuvarlanmış): {…}. (Δ için aynı biçimde.)

If a bound does not exist or lies outside the range, the reason is printed instead. The remaining labels are in `evaluation/texts.json`, which is frozen with the code.
