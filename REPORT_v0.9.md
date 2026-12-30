# Tesaron v0.9: report

**Status: final, approved by the author on 2026-12-30** ("Rapor taslak 2'yi ve metinleri onaylıyorum; testler temizse yayın zincirini uygula": I approve draft 2 of the report and the texts; if the tests are clean, carry out the publication). The verdict and the numbers are those of the run. All records and both result files repeated byte for byte. The independent recomputation gave the same values: the two tests from all 1,000 records, and the inputs of the tests from the tables of 20 pairs (§7). The history of the run, the comparisons of files, the contents of the package, the review of the agent's transcript and the instructions for repeating the run are the team's own account; what the recomputing agent found itself is named as such in §7.

- **Author:** Hazar Şimşek (theory and decisions). Design, verification and this report: Claude (Opus 5.6, main session). Code: coding agents (Sonnet 5.6), audited by the designer. World supplement and adversarial reviews: GPT-6.3 Astra (OpenAI), which also read a draft of this report once. Salt and start of the recomputing agent: the separate "Independent" session.
- **Pre-registration:** [`prereg/PREREG_v0.9.md`](prereg/PREREG_v0.9.md) with the estimator in [`prereg/v09/ESTIMATOR_S16F.md`](prereg/v09/ESTIMATOR_S16F.md), frozen in commit `962b74a` on 2026-12-29; [freeze record](prereg/v09/FREEZE_RECORD.md) with the digests of the salt and of the plan.
- **Files of the run:** [`run/v09/`](run/v09/).
- **Relation to earlier versions:** v0.2 to v0.8 are closed and their verdicts stand. Measures, test, threshold and level are those of v0.7 and v0.8; sources that copy, the schedule of reports, the estimator and the pairs are new.

## 1. The result in short

**The claim is supported: S-16F passed both tests in 1,000 new pairs of synthetic worlds in which some sources copy others.**

- **Claim.** S-16F was designed for copying within fixed pairs of sources. It received the rules, the class prototypes and the scale of the noise, but no truth labels, no reliabilities and nothing that says who copies. Copies could never enter a rule check. In the second world both expected measures exceeded half of their true-reliability references (one-sided tests, nominal level 0.04). The observed ratios of the means were **0.627** for ordering the sources by accuracy and **0.624** for the gain in the mean AUC of relation claims over all assignments of the degrees.
- **Descriptive comparisons.** The rule checks alone (S-14RF) gave 0.587 and 0.582. With the same treatment of class facts and agreements counted in full (S-14F) the ratios were 0.538 and 0.538; S-14 of v0.8 gave 0.487 and 0.484. Only S-16F has a verdict.
- **Expected.** S-16F was found and selected on development pairs of the same generator, where it had 0.633 and 0.635. The new pairs confirm that both measures exceed the threshold in this generator. Whether that holds elsewhere is open.
- **Scope.** Copies inside the rule checks were explored during development and are left to v0.10 for confirmation.

## 2. What was tested

A pair of synthetic worlds (A, B) has the same eight sources with the same personal reliabilities (0.58 to 0.97). They form four pairs at random; the two members of a pair report the same 40 relation atoms in each world. In two of the four pairs one member copies: on every common atom it repeats the other's sign with its own probability c, uniform between 0 and 1. A and B share the sources, their personal reliabilities, the pairs, the report counts and the copying probabilities; given these, everything else is drawn independently. The system learns a degree for every source from A. In B two things are measured:

| Symbol | Meaning |
|---|---|
| ρ | true reliability: the expected share of correct reports among all reports of a source, copies included |
| G(d) | mean signed accuracy advantage over the 28 pairs of sources in B: positive when d ranks the more accurate source higher, zero for equal degrees |
| M(d) | equally weighted mean of two AUCs in B: OR, relation claims reported with that sign, and D, all other derived relation claims |
| Δ(d) | M(d) minus its mean over all 40,320 assignments of the same degrees to the sources |

| Degrees | Agreement of two sources on a common atom | A class fact that stands in 14 rule checks |
|---|---|---|
| S-14 (v0.8) | counts in full | may be wrong anew in each check |
| S-14RF | not used, rule checks alone | right or wrong in all its checks at once |
| S-14F | counts in full | right or wrong in all its checks at once |
| **S-16F** | counts less, the more often the two agree beyond what their degrees from the rule checks (S-14RF) let us expect; disagreements count in full | right or wrong in all its checks at once |

| Test | Value of a pair, with copying | One-sided level |
|---|---|---|
| C2 | G(S-16F) − ½·G(ρ) | 0.04 |
| C4 | Δ(S-16F) − ½·Δ(ρ) | 0.04 |

The claim holds only if both pass. The threshold of one half dates from before v0.7. The definitions are in PREREG §§3–4.

## 3. Verdict

1,000 pairs were scheduled; all were eligible and none was dropped. The printed sentence, in the wording approved before the run:

> İddia desteklendi. Tanımlanan sentetik dünyalarda sekiz kaynak dört çift oluşturuyordu; iki çiftte bir kaynak, ötekiyle ortak bildirdiği her ifadede, kendine özgü sabit bir olasılıkla onun bildirimini kopyalıyordu. Kopyalar kural denetimlerine girmiyordu; çiftler ve kopyalama alışkanlıkları iki dünyada da aynıydı. Kaynak dereceleri birinci dünyada, sınıf prototipleri ve özellik gürültüsünün ölçeği verilmiş olarak, doğruluk etiketi ve gerçek güvenilirlik kullanılmadan S-16F ile öğrenildi. Yöntem bu kopyalama biçimi düşünülerek tasarlandı; kimin, hangi yönde ve ne sıklıkla kopyaladığı ona verilmedi. İki kaynağın küçük örnek için düzeltilmiş uyuşma oranı, kural denetimlerinden kestirilen beklentiyi aştığında uyuşmaları daha az, uyuşmazlıkları tam sayıldı; bir sınıf olgusu, girdiği bütün kural denetimlerinde birlikte doğru ya da yanlış kabul edildi. Değerlendirmeye uygun çiftlerde iki ölçünün de beklenen değerinin, gerçek güvenilirliklerle (kopyalar dahil bütün raporların beklenen doğruluk payıyla) elde edilenin yarısını aştığı desteklendi. Birinci ölçü, derecelerin aynı kaynakları ikinci dünyadaki doğruluk oranlarına göre sıralama başarısıdır: 28 kaynak ikilisinde, yüksek dereceli kaynağın doğruluk oranından düşük dereceli olanınkinin farkının ortalaması. İkinci ölçü, dereceleri öğrenildikleri kaynaklara vermenin ikinci dünyadaki ifade sıralamasına katkısıdır: doğrudan bildirilen ve yalnız çıkarımla elde edilen ilişki ifadelerinin AUC ortalamasının, aynı derecelerin kaynaklara bütün olası dağıtımlarındaki ortalamasından farkı. Bu sonuç önceki geliştirme çiftlerinden bekleniyordu. Yalnız kural denetimlerini kullanan S-14RF de o çiftlerde iki ölçüde yarıyı aşmıştı; bu hüküm, ortak bildirilen ifadeleri karşılaştırmanın ya da uyuşmaları hafifletmenin ayrıca katkı sağladığını göstermez.

*Translation:* The claim is supported. In the defined synthetic worlds eight sources formed four pairs; in two of them one source copied the other's report, with a fixed probability of its own, on every statement that both report. Copies did not enter the rule checks; pairs and copying habits were the same in both worlds. Source degrees were learned in the first world with S-16F, with the class prototypes and the scale of the feature noise given, without truth labels or true reliabilities. The method was designed with this way of copying in mind; it was not told who copies, in which direction or how often. Where the rate of agreement of two sources, corrected for small samples, exceeded the expectation estimated from the rule checks, their agreements counted less and their disagreements fully; a class fact was taken to be right or wrong in all the rule checks it enters. In the eligible pairs it is supported that the expected value of both measures exceeds one half of what is obtained with the true reliabilities (the expected share of correct reports among all reports, copies included). The first measure is how well the degrees order the same sources by their accuracy in the second world: over the 28 pairs of sources, the mean of the accuracy of the source with the higher degree minus that of the source with the lower one. The second is what giving the degrees to the sources they were learned for contributes to the ordering of statements in the second world: the mean AUC of directly reported relation claims and of those obtained by inference only, minus its mean over all possible assignments of the same degrees to the sources. This result was expected from earlier development pairs. S-14RF, which uses the rule checks alone, had also exceeded one half in both measures on those pairs; this verdict does not show that comparing commonly reported statements, or discounting agreements, adds anything.

Intervals are two-sided 95% t intervals, for differences over the paired values, with the ends rounded outwards.

| Test | Mean | Two-sided 95% interval | t(999) | Critical value | p (one-sided, raw) | Passes |
|---|---|---|---|---|---|---|
| C2 | 0.018218 | [0.015534; 0.020902] | 13.322 | 1.7525 (0.04) | 1.1 · 10⁻³⁷ | yes |
| C4 | 0.014542 | [0.012255; 0.016830] | 12.479 | 1.7525 (0.04) | 1.3 · 10⁻³³ | yes |

| | S-16F [95% interval] | True reliabilities (ρ) [95% interval] | Ratio of the means | Lower bound of the ratio (descriptive, α = 0.04) |
|---|---|---|---|---|
| G | 0.089704 [0.086925; 0.092482] | 0.142972 [0.141910; 0.144033] | **0.627** | 0.6107 |
| Δ | 0.073094 [0.070682; 0.075506] | 0.117103 [0.115871; 0.118336] | **0.624** | 0.6067 |

**Named beforehand to stand next to the verdict, without one of their own:**

| Quantity | G | Δ |
|---|---|---|
| S-16F minus S-14RF: what the checks on common atoms add, agreements at a discount and disagreements in full | 0.005801 [0.004509; 0.007094] | 0.004895 [0.003768; 0.006022] |
| S-16F minus S-14F: the change from full to discounted agreements | 0.012723 [0.009910; 0.015536] | 0.010107 [0.007871; 0.012344] |

- **Contributions to C4:** OR 0.011529, D 0.003013. About four fifths come from claims that were reported directly.
- **Δ can reward knowing the pairs.** If only the 384 assignments are used that keep partners together, Δ is 0.073133 for S-16F and 0.117077 for ρ, and the contrast with one half is 0.014595 [0.012318; 0.016872]. Degrees still move between pairs with and without a copier. With equally reliable sources the gate had found a mean Δ of 0.00088 ± 0.00003 (standard error). Neither number measures or bounds what knowing the pairs contributes here.

## 4. What the result shows and what it does not

- **The half is exceeded clearly,** but more than a third of what the true reliabilities give is still missing.
- **The rule checks alone reach 0.587 and 0.582.** The design keeps copies out of them, so this is no evidence of robustness against copying in general.
- **Counting each class fact once** raised the ratios of the rules-only estimator from 0.497 and 0.494 (S-14R) to 0.587 and 0.582.
- **Discounting agreements matters where agreements are used.** With full agreements (S-14F) the ratios are 0.538 and 0.538. In the three ranges of §5 the gap is larger where more is copied.
- **It has a price.** Without copying, S-14F is better: 0.711 and 0.700 against 0.651 and 0.649 for S-16F, a difference in G of 0.008888 [0.007230; 0.010547]. In the worlds with copying it also discounted agreements in 47% of the 2,000 source pairs without a copier.
- **Copying still harms S-16F:** G is lower by 0.007359 [0.006029; 0.008689] and Δ by 0.004498 [0.003433; 0.005563] than in the same pairs without copying.
- **Individual degrees can fall below 0.5.** In 359 of the 1,000 pairs at least one source got such a degree, although every true reliability is at least 0.58.

**Not claimed** (the full list is in PREREG §5): that S-16F is better than any other estimator; that comparing common atoms or discounting agreements is what makes it pass; that it is the right choice when nobody copies; that it finds out who copies from whom; that it works when copies enter the rule checks, when copying forms chains or groups, when habits change, or when sources share mistakes without copying; that consistency with rules shows reliability; that degrees are probabilities; anything about real sources, natural language or finance.

## 5. Descriptive results

None of these numbers carries a verdict. All tables are in `run/v09/` as `REPORT.txt` (Turkish) and `RESULT.json`.

**Ratios of the means to the true reliabilities, G / Δ,** all estimators that the pre-registration names:

| Estimator | Agreements | Class fact | With copying | Without copying, same pairs |
|---|---|---|---|---|
| S-13 | always, plain count | – | 0.492 / 0.477 | 0.614 / 0.575 |
| S-14 | always | per check | 0.487 / 0.484 | 0.663 / 0.649 |
| S-14R | never | per check | 0.497 / 0.494 | 0.495 / 0.492 |
| S-15C | not above one common cutoff | per check | 0.541 / 0.540 | 0.617 / 0.611 |
| S-15 | not above a cutoff from the rules | per check | 0.534 / 0.531 | 0.587 / 0.583 |
| S-16 | at a discount taken from the rules | per check | 0.554 / 0.553 | 0.575 / 0.573 |
| S-17 | at a discount without the rules as anchor | per check | 0.569 / 0.559 | 0.620 / 0.607 |
| S-14F | always | once | 0.538 / 0.538 | 0.711 / 0.700 |
| S-14RF | never | once | 0.587 / 0.582 | 0.587 / 0.582 |
| **S-16F** | at a discount taken from the rules | once | **0.627 / 0.624** | 0.651 / 0.649 |

**By the sum of the two copying probabilities** (0 to 2), ratios G / Δ:

| Sum | Pairs | S-14 | S-14F | S-14RF | S-16F |
|---|---|---|---|---|---|
| below 2/3 | 247 | 0.617 / 0.602 | 0.663 / 0.652 | 0.594 / 0.594 | 0.646 / 0.643 |
| 2/3 to 4/3 | 538 | 0.474 / 0.473 | 0.529 / 0.531 | 0.588 / 0.583 | 0.625 / 0.622 |
| above 4/3 | 215 | 0.361 / 0.376 | 0.410 / 0.421 | 0.574 / 0.567 | 0.611 / 0.609 |

| Quantity, mean over the pairs, with copying | S-16F | S-14RF | S-14F | S-14 | Report count alone | Equal degrees | ρ |
|---|---|---|---|---|---|---|---|
| G | 0.0897 | 0.0839 | 0.0770 | 0.0696 | −0.0003 | 0 | 0.1430 |
| Δ | 0.0731 | 0.0682 | 0.0630 | 0.0567 | 0.0005 | 0 | 0.1171 |
| M | 0.6439 | 0.6390 | 0.6338 | 0.6275 | 0.5713 | 0.5584 | 0.6879 |
| AUC of OR | 0.6403 | 0.6326 | 0.6234 | 0.6136 | 0.5265 | 0.5000 | 0.7085 |
| AUC of D | 0.6475 | 0.6453 | 0.6441 | 0.6413 | 0.6160 | 0.6169 | 0.6672 |

- **D starts high.** Its AUC is 0.6169 with equal degrees and 0.6475 with S-16F.
- **The weight of an agreement in the worlds with copying,** averaged over source pairs, was 0.49 where one copies (below 1 in 86% of these pairs) and 0.86 where none does (below 1 in 47%).
- **Report count alone.** The 95% intervals for G and Δ both include zero.
- **S-16F met its stopping rule in every pair.** The median number of steps was 340, the largest 3,076.

## 6. How the run was protected

Times are UTC, on 2026-12-30 unless stated.

| Step | Record |
|---|---|
| Before the freeze | exploration, contest and selection run with rules written beforehand; gate passed; two ways of computing and two generators; reviews by GPT-6.3 Astra; rehearsal of the whole run ([freeze record](prereg/v09/FREEZE_RECORD.md)) |
| Freeze | commit `962b74a`, public on 2026-12-29 at 14:09:50; core hash `24164749…5c142ce0`; all fourteen jobs of its public tests green by 15:37:10 |
| Clock | compared with public servers before the draw and before the run; right to within about one second |
| Salt | one draw by the Independent session, 01:32:05, after it had read the public tests itself; digest public in `8f13fd1`, 01:32:33; released to the designer after the session had read the digest in the public repository, 01:32:55 |
| Plan | `PLAN.json`, 01:33:16; digest public in `d2a26b4`, 01:33:27. The 1,000 seeds agree with a separate computation from the salt |
| Run | 01:33:50 to 03:30:59, seven processes, no interruption, all exit statuses 0 |
| Repetition | 03:30:59 to 05:24:11, from the same plan into a second folder. All 1,000 records, `RESULT.json`, `REPORT.txt` and `PLAN.json` are the same byte for byte; only `LISTING.json` differs, which also lists the files with the running times and the mark of a repetition |
| First look at a result | after both runs and their comparison, about 05:25 |
| Recount by the designer | C2 and C4 from the raw records with a program that uses no code of the study: the same means and t values. Twelve pairs (3, 64, 111, 257, 340, 402, 518, 633, 749, 871, 906, 998) computed from their seeds with the designer's own generator and estimators: 1,716 values, no difference |
| Independent recomputation | §7 |

## 7. The independent recomputation

A fresh agent (Claude Opus 5.6), started by the Independent session, received the pre-registration, the three estimator texts, the two world texts, the critical values, the tables of the 20 pairs 0, 50, …, 950 and all 1,000 records. It received no program, no result file and no word about the outcome; the pre-registration itself says what had been expected. It wrote its own programs, finished and hashed the 20 pairs before it opened a record, and then computed the two tests. Its files were compared with the run by a program that had been tried on rehearsal data.

| Compared | Result |
|---|---|
| The two tests from all 1,000 records: n, means and variances as exact fractions, t, p, level, decisions, the claim | the same |
| 20 pairs from their tables: eligibility, ρ, degrees of S-14RF and S-16F, number of steps, accuracies, G, M and Δ of S-14RF, S-16F and ρ, C2, C4 | the same in all 20 |

- **The degrees agree exactly,** although 10⁻⁸ was allowed. Computing G, Δ, C2 and C4 again with the published degrees therefore changed nothing.
- **M agrees as well.** The difference in its last digits that PREREG §8 allows did not occur in these pairs. The designer's own program, which sums the class fit in another order, does show it, in 14 of 20 rehearsal pairs, with everything else the same.
- **Its conduct.** The Independent session searched its transcript: no read outside its folder, no network, no git, no other agent. No record was opened before the 20 pairs were finished. Two departures are in §8.
- **One gap in the texts.** They do not say in one sentence that the class membership of an entity is taken at the mean of its feature rows. The agent inferred it from a bound in the world specification, wrote this down before it saw a record, and its values agree.

**Not covered:** for the other 980 pairs the agent had no tables, so their degrees, accuracies and Δ were only checked for consistency; the descriptive estimators other than S-14RF were not recomputed; nor were the worlds without copying; the generator was not examined; the seeds could not be checked, because the salt was not in its folder (the designer checked them, §6).

## 8. Deviations and incidents

1. **Criteria of the comparison written after the outcome was known.** The frozen protocol names the quantities to recompute, the tolerance for the degrees and the permitted difference in M. Which values must agree exactly was written down only after the designer had seen the result; in v0.8 this had been done before the run. The comparison is therefore partly retrospective. The agent received no outcome, and its values agree exactly.
2. **An amendment before the freeze.** Two sentences of the pre-registration were changed after the author's approval: the exception for the two excluded development seeds. The freeze record says so.
3. **Two departures from the agent's instructions,** which go beyond the frozen protocol. The Independent session's review of the transcript found that an early listing had walked through the folder of the records, contrary to the wording of the agent's notes; no name and no content was shown. After the 20 pairs were finished, the agent displayed the beginning of the first record's part without copying; it reports using none of it. Neither exposed a value of a record before the 20 pairs were finished.

No incident is known to have affected a record, a test or a decision.

## 9. Limitations

- **One generator, and an estimator made for it.** S-16F was designed with this way of copying in mind, and exploration, selection and this run use the same generator. It was the third improvement of an estimator after results had been seen. Fresh pairs protect against chance, not against a choice that fits only these worlds.
- **Copies stay out of the rule checks.** This is the weakest point of the design: the anchor of S-16F is clean by construction.
- One setting, one way of copying in fixed pairs of two, habits that do not change, no chains or groups, no shared mistakes without copying. Transfer to real sources was not tested.
- The system receives the true rules, the class prototypes and the scale of the noise. It is not told that the class facts of four entities can be wrong together, and it treats them as independent.
- The degrees depend on the start of the iteration in some pairs; the claim is about this algorithm with its fixed start (PREREG §2).
- The level 0.04 is nominal. In a resampling model of the development pairs the single tests passed in 4.5% and 4.4% of the studies at exactly one half (PREREG §4).
- The two ways of computing check successive steps. They share the class fit, the labels and the final differences, and they go on with the recorded anchor and degrees after comparing them (PREREG §6).
- System, evaluation, recomputation and report come from one model family (Claude), the world supplement and the reviews from another (GPT).
- Another processor or numerical library can change the printed M and the AUC of D in their last digits, and then the files are not the same byte for byte (report of v0.8, §7). Eligibility, G, Δ, C2 and C4 must agree.
- That the salt was drawn once, that nothing was looked at beforehand, that no attempt was left out and that the sessions were separate are statements of the team, supported by records on one machine; an outsider cannot check them.

## 10. Checking it yourself

`run/v09/` holds the salt, the plan, the 1,000 records, the results, the tables of the pairs 0, 50, …, 950, the programs, results and notes of the recomputing agent, its instructions, the comparison with its criteria, and the designer's checks. The SHA-256 of the 64 characters of the salt and of `PLAN.json` must equal the digests that stood in the freeze record before the run.

To compute pairs again, use Python 3.14.2 and NumPy 2.4.1 and write the 64 characters of the salt into a file. Then, in the folder `v09/`:

```
export PYTHONDONTWRITEBYTECODE=1
python -B run_study.py prepare --salt SALT.txt --out OWN_RUN
python -B run_study.py part --out OWN_RUN --pairs 0:5
```

`OWN_RUN/PLAN.json` must be the same byte for byte as the published one. The records should be, too, apart from the difference in M and the AUC of D named in §9. Before the freeze, Windows and Ubuntu 24.04 on the machine of the run gave the same plan and the same records for seven rehearsal pairs. A pair took about 48 seconds on average with seven processes side by side, the slowest three minutes. In PowerShell the variable is set with `$env:PYTHONDONTWRITEBYTECODE = "1"`.
