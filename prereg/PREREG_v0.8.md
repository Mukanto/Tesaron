# Pre-registration: Tesaron v0.8

**Status: FROZEN**, with the code in `v08/`, by the manifest `prereg/v08/FREEZE_v0.8.json`; see `prereg/v08/FREEZE_RECORD.md`. Approved by the author on 2026-12-28.

- **Author:** Hazar Şimşek (theory and decisions). Design and text: Claude (Opus 5.6). Code: coding agents (Sonnet 5.6), audited by the designer. World specification and adversarial review: GPT-6.3 Astra (OpenAI).
- **Relation to earlier versions:** v0.2 to v0.7 are closed; their files, verdicts and readings stand. The worlds, the measures, the test and the threshold are those of v0.7. New are two estimators of the source degrees, the second claim, the pairs and the salt.
- **Governing texts:** this file; the estimators in `prereg/v08/ESTIMATORS.md`; the worlds, the class fit, the closure, the scores in B and the ties in `prereg/v07/WORLD_SPEC.md` (§§2–6); and four frozen files of the code: the critical values (`v07/evaluation/critical.py`), the printed results (`v08/claims/tables.py`, `v08/claims/texts.json`) and the schedule (`v08/studyrun/schedule.py`). Where they differ, this file holds. The roadmap, the exploration plan, the design and the review with its answers are published as background.

## 1. Question and claims

v0.7 asked whether source degrees learned without truth labels are at least half as useful as the true reliabilities. That was not shown: the ratios were 0.481 and 0.473. Its published records then showed one reason. The estimator S-12 counts every report whose removal does not change the conflicts as clean, also a report that no rule and no second report ever checked. In every world two of the eight sources had 16 such reports each, and counting them as clean raised the degrees of these sources. On the published pairs, leaving them out improved G (§2).

v0.8 asks whether the half is reached when only checked reports count.

**Main claim.** Degrees that are the smoothed share of the checks of a source that hold (estimator S-13, the plain count) predict how accurate the same sources are in an independent world, and help to order the claims there, on average over the eligible pairs **at least half as well as the true reliabilities do**. In the terms of §4: the mean of G and the mean of Δ each exceed half of the mean that the true reliabilities give.

**Second claim.** The estimator S-14, the weighted count, computes for every check how likely each member is wrong, from the outcome of the check and from its own current estimates for all members. It has a higher mean of G and a higher mean of Δ than S-13.

The direction of the main effect is expected from the design of the worlds: sources are better than chance and err independently. Its size is expected from an exploration (§2). **The study tests a correction that was selected from earlier results, on fresh pairs drawn under a design fixed beforehand. A pass would confirm its performance against the threshold in this generator, not more.** That S-13 improves on S-12 is descriptive; no test of this study asks it.

The exact sentences that are printed are in Appendix A (Turkish, with a translation).

## 2. What is known before the run

1. **v0.7:** with S-12 the ratio of the means was 0.481 for G and 0.473 for Δ; the main claim was not supported.
2. **How S-13 was found:** from the published records of v0.7. Leaving the unchecked reports out raised the ratio for G over the same 1,000 pairs from 0.481 to 0.540. A first look at 20 pairs had shown 0.61, which was too high.
3. **The exploration (2026-12-28):** 1,000 new development pairs in a name space of their own. The definitions, the measures and the rule for what follows were written before it. Its first start stopped after 720 pairs, because S-14 needed more than the 10,000 steps allowed at that time. The limit was raised before any value had been looked at, and all pairs were computed again; the 720 finished pairs gave the same values.

| Estimator | G / G(r) | Δ / Δ(r) | t of C2 | t of C4 |
|---|---|---|---|---|
| S-12 | 0.482 | 0.476 | −1.73 | −2.22 |
| **S-13** | **0.542** | **0.540** | 4.21 | 3.83 |
| **S-14** | **0.593** | **0.592** | 9.33 | 8.97 |

 C2 and C4 are taken here with the estimator of the row in the place of S-13. S-14 minus S-13: t = 5.01 for G and 5.07 for Δ. The rule let a claim enter this file only if the exploration spoke for it, so these numbers lean towards success.

4. **What we expect:** if the means of the exploration were exact, the main claim would pass in about 98% of such studies and the second in more than 99%. Counting the uncertainty of the exploration itself, about 92% and 99%. These are resampling forecasts, conditional on the selected exploration records; the second also resamples the centre. Neither adjusts for the selection or for uncertainty about the generator.
5. **The threshold** was fixed at one half before v0.7. The author kept it for v0.8 when the ratio 0.540 of point 2 was known, before the exploration.
6. **Weak spots seen in the exploration:** at least one source got a degree below 1/2 in 443 (S-13) and 402 (S-14) of the 1,000 pairs, although every true reliability is at least 0.58.
7. No world of the name space `study` has been made with the schedule of v0.8. The two development seeds 990000001 and 990000002 were used to try the path of the run; they and the 1,000 seeds of v0.7 are excluded.

## 3. Worlds and system

**Unit: a pair of worlds (A, B)**, exactly as in v0.7. Eight sources, 16 entities, two classes, five relations, eight rules with two premises each, 840 reports per world (91 to 119 per source), setting g = 2, J = 40.

- For every pair eight reliabilities are drawn anew, one from each of eight strata between 0.58 and 0.97, and assigned to the source names at random. Given the reliabilities, A and B are generated independently.
- The whole structure of the reports is made before truth and does not depend on the reliabilities. Given the reliabilities, report errors are independent. There is no copying.
- The class evidence can be wrong, for whole groups of four entities at once.

**What the system receives:** the reports, the feature rows, the rules, the class prototypes and the scale of the feature noise. It never receives truth labels or reliabilities. The prototypes are information about the world, and the printed sentence says so.

S-14 uses a model in which the errors within a check are independent. For reports that is true here by construction; errors of the class facts can be shared by several checks. The design favours learning from agreement. A second generator, written by the designer from the same specification, must give the same eight tables byte for byte for every pair of the study.

## 4. Quantities and tests

**Checks.** A check is a pair of reports on the same relation atom, which holds if they agree, or one statement for each atom of a grounded exclusive-or rule, which holds if the three can be true together. An admitted class fact (membership at least 0.7) is a statement as well. A report that stands in no check says nothing about its source.

- **S-13:** d = (H + 1) / (T + 2), with T the number of checks of the source and H the number of those that hold: the share, smoothed. An exact fraction.
- **S-14:** one parameter per source and one for all class facts, all starting at 3/4. Every step computes from the current parameters how likely each member of each check is wrong and takes new means, with the same +1 and +2. It stops after the first step in which nothing changes by 10⁻¹² or more, at the latest after 50,000 steps, and uses the values of that last step, rounded to 10⁻⁹. Formulas and a worked example: `ESTIMATORS.md`.

| Symbol | Definition |
|---|---|
| a(s) | share of correct reports among all reports of source s in B |
| G(d) | mean over the 28 source pairs of sign(d_i − d_j)·(a_i − a_j); equal degrees contribute 0 |
| M(d) | mean of two AUCs in B, ties one half: OR (relation claims reported directly with that sign) and D (all other relation claims that are derived). Class claims do not enter |
| Δ(d) | M(d) minus the mean of M over all 8! = 40,320 assignments of the same eight degrees to the sources |
| r | the true reliabilities used as degrees (the drawn thousandths) |

Accuracy counts reports. The AUCs count distinct signed claims of B's closure, correct ones as positive. In B every degree is converted to the nearest binary64 number; the score of a signed claim is the maximum over all its direct and derived supports of the minimum over the premises of each. G compares the exact degrees. Apart from the class fit, the steps of S-14 and these scores, all arithmetic of the tests is in exact fractions. An unusable class fit in either world stops the study.

| Test | Value of a pair | One-sided level |
|---|---|---|
| **C2** recognition | G(S-13) − ½·G(r) | 0.04 |
| **C4** contribution | Δ(S-13) − ½·Δ(r) | 0.04 |
| **D2** recognition | G(S-14) − G(S-13) | 0.05 if the main claim holds, otherwise 0.01 |
| **D4** contribution | Δ(S-14) − Δ(S-13) | the same as D2 |

- **N = 1,000 scheduled pairs, fixed.** All tests use the same n eligible pairs, the mean m and the sample variance s² with divisor n − 1. A test passes if and only if s² > 0, m > 0 and n·m² ≥ c²·s², in exact fractions; c is the pinned one-sided critical value of Student's t for n − 1 = 989 … 999 degrees of freedom (at 999, rounded: 1.7525, 1.6464, 2.3301 for 0.04, 0.05, 0.01).
- **The main claim holds only if C2 and C4 both pass, the second claim only if D2 and D4 both pass.** The second claim never changes the main verdict. The four raw p values are printed with every verdict; with zero variance p is undefined.
- The total error of 0.05 is nominal: the division over the claims is exact, the t-test itself is approximate for these distributions. §6 estimates it under selected conditions.
- **Eligibility:** B has at least one correct and one wrong claim in OR and in D. An ineligible pair is dropped without replacement and counted. None of the 1,001,000 pairs of the gate was ineligible. With more than ten dropped pairs there is no verdict.

## 5. What each outcome means

| C2 and C4 | D2 and D4 | Reading |
|---|---|---|
| both pass | both pass | Both claims are supported, in these worlds and with the given information |
| both pass | one or both fail | The main claim is supported. That weighting beats the plain count on both measures is not shown |
| one or both fail | both pass at 0.01 | The main claim is not supported. That weighting beats the plain count on both measures is supported. Whether S-14 exceeds the half was not tested |
| one or both fail | one or both fail | Neither is supported |

- A test that fails does not show that there is no effect; §7 says how much it tells.
- C2 and C4 test the difference from half of the reference mean. A positive difference implies a positive mean of the estimator if the reference mean is not negative (0.151 for G and 0.121 for Δ in the exploration); both reference means are printed with their intervals.
- C4 and D4 are means of two components and can pass through one of them alone. The parts of OR and D are printed next to the verdict.
- **Whether S-14 reaches the half is descriptive.** It is printed and is no claim, whatever it shows.
- Descriptive results never change a verdict. All of them are published, as `v08/claims/tables.py` and `v08/claims/texts.json` define them: G, M and Δ with intervals for S-13, S-14, r, S-12, the report count alone and equal degrees; the ratios of means of the three estimators; the AUCs of OR and D; S-13 minus S-12; the steps of S-14 and the number of pairs that ended at its limit; the number of pairs with a degree below 1/2.

**Not claimed, whatever the outcome:** that consistency with rules shows reliability; that the system reasons in general or learns from contradictions; that it beats simple methods (S-13 is one: in these worlds it counts violated arrangements of three fixed kinds); that S-14 is the best way of weighting; that either works when sources copy from each other; that all claims together are ordered better; that degrees are probabilities; anything about real sources, natural language or finance.

## 6. Controls

**The gate (2026-12-28, passed; `prereg/v08/evidence/GATE.md`).** 500 experiments of 1,000 pairs per condition unless stated. The values come from the fast of the two ways of computing; the first two pairs of every pool were also computed the other way, with the same result. At most 38 false passes in 500 were allowed (one-sided 95% Wilson upper limit below 0.10), and the mean over all 500,000 pairs had to lie within four standard errors of zero.

| Condition | Test | Level | False passes of 500 | Mean / standard error |
|---|---|---|---|---|
| **N1:** all sources equally reliable | raw G and Δ of S-13 | 0.04 | 19, 28 | −0.32, −0.48 |
| | raw G and Δ of S-14 | 0.04 | 22, 23 | 0.70, 1.05 |
| | D2, D4 | 0.05 | 30, 33 | 1.26, 1.85 |
| | second claim; main or second claim | as in §4 | 1; 11 | |
| **N8:** two independent worlds A for the same sources and the same B | S-14 on one minus S-14 on the other, G and Δ; both | 0.05 | 12, 17; 10 | −0.85, −0.70 |
| | the same for S-13 | 0.05 | 22, 20; 15 | −0.57, −1.00 |

| Single experiment, normal pairs | Expected | Found |
|---|---|---|
| **T:** true reliabilities in the place of S-13 | C2 and C4 pass | both pass |
| **N6:** true reliabilities inverted | C2 and C4 fail | both fail |
| **P2:** S-13 minus S-12 | passes for G and Δ | both pass |

N1 exercises the actual pair values D2 and D4 and the decision rule for both claims, with all reliabilities equal to 0.775. Every mean is exactly zero there, because the structure of B is drawn anew and treats all source names alike. N8 has informative sources, but compares two exchangeable repetitions of the same estimator; the study compares two estimators on the same A, and a case in which these are equally good with informative sources was not available. Neither control establishes the level for every situation in which a claim is false. N6 gives the eight true values to the sources in reverse order. The designer counted all decisions again from the raw records with a program that uses no code of the project; all agree.

**What carries over from v0.7.** The evaluation calls the frozen `worldgen/` and `evaluation/` of v0.7 unchanged. Its gate covered shuffled degrees, degrees from the report count alone, degrees with exactly half of the truth, a generator that leaks through the count, and a simple world (`prereg/v07/evidence/GATE.md`).

**The computation.** Every pair of the study is computed in two ways. They must agree exactly on every quantity of the table, except that the final degrees of S-14 may differ by at most 10⁻⁸. For an ineligible pair they must agree on the degrees and on the claims of B, from which the eligibility follows.

| | First way (recorded) | Second way |
|---|---|---|
| Checks | from the rules, by a truth table | by a direct search over the statements |
| S-13 | the count | from the reports that S-12 blames |
| S-14 | the formula | sums over the patterns of errors |
| Scores, G, Δ | the two ways of v0.7 | |

- The second way for S-13 holds only if every checked report stands in one check, the reports of a check come from different sources, and every report that S-12 blames stands in a check. That is so in these worlds by construction; the code verifies it for every pair and stops otherwise.
- For the first 50 pairs the means over all assignments are also enumerated, and S-12 is also computed from its general definition.
- Learning is repeated in a separate process that receives A's system input alone.
- A hand-made example, calculated by a program that imports nothing of the project, gives the same degrees, C2, C4, D2 and D4.
- A second program of the designer gave the same degrees, G and Δ for S-12, S-13, S-14 and r in 20 exploration pairs. Its checks and its S-14 are its own; its worlds come from the second generator, its class fit, closure and scores from the program of the agent that recomputed v0.7. The final code gives all 1,000 exploration pairs again.

**Known limits of the controls.** The two ways share the class fit, the labels and the final differences; these are checked by the hand-made example and, for the 20 pairs, by the second program. S-14 can end at its step limit: 33 of 1,500,000 estimates of the gate did. Such a pair stays in the study and is counted. The gate is a coarse filter and does not prove the level.

## 7. How much a failed test tells

For each measure a constant was added to the exploration values of C2 and C4 so that their mean is (h − ½) times the reference mean, with h the share in the table. Then 20,000 experiments of 1,000 pairs were drawn with replacement, C2 and C4 of a pair together. This keeps the observed spread and dependence.

| Share of the truth | C2 passes | C4 passes | both pass (main claim) |
|---|---|---|---|
| 0.50 | 4% | 4% | 3% |
| 0.51 | 23% | 22% | 19% |
| 0.52 | 60% | 57% | 54% |
| 0.53 | 89% | 87% | 86% |
| 0.54 | 99% | 98% | 98% |
| 0.55 | 100% | 100% | 100% |

**A system that reaches exactly one half belongs to the null hypothesis and normally fails.** Under these assumptions the main claim failed in about 46%, 14% and 2% of the experiments at shares of 0.52, 0.53 and 0.54. These are not confidence limits after a failed study. All percentages are rounded.

## 8. The run

1. **Freeze.** The code goes into the repository under `v08/`, with this file, the estimators and a manifest: SHA-256 of every file of `v08/`, of the packages `worldgen/`, `evaluation/` and `second/` and the driver of v0.7, and of all modules of `audit/` and `tesaron/`. The core hash is taken over all of these. The files that the gate loaded are unchanged since the gate. The freeze is a public commit with green tests. Before it, the instruction for repeating the run was tried from another copy of the repository, on Windows and on Ubuntu 24.04 of the same machine: with an invented salt it gave the same `PLAN.json`, and for seven rehearsal pairs the same records, byte for byte.
2. **Salt.** Only after that commit is public, an independent session draws `secrets.token_hex(32)` once. No second draw for any reason.
3. **Schedule.** Pair seed i = the first 16 bytes, big-endian, of SHA-256 of `TESARON-V08-STUDY|{core}|{salt}|pair|{i}`, i = 0 … 999 in decimal without padding, core and salt as 64 lower-case hexadecimal characters, all in UTF-8. The driver refuses a doubled seed and the 1,002 excluded seeds (§2); then there is no run.
4. **Commitment.** Before the first pair is computed, the freeze record publishes the SHA-256 of the salt (of its 64 characters, without a line end) and of `PLAN.json`, which holds the salt, all seeds and all code hashes. The salt is never given to a program as an argument; programs read it from a file.
5. **Run.** Python 3.14.2, NumPy 2.4.1, no byte code in the code folders. No value is shown while it runs.
6. **Repetition.** The whole run is computed a second time from the same plan, into a second folder; both are kept. **The verdict counts only if every record and both result files are the same byte for byte.** Any difference stops the study.
7. **Independent recomputation, before publication.** A fresh agent receives this file, the estimators, the world specification, the critical values, the records and the tables, but no other code and no word about the outcome. It writes its own program and recomputes the four tests from the records of all pairs, and C2, C4, D2 and D4 of the pairs 0, 50, …, 950 from their tables (for an ineligible pair only the eligibility). Its program, its findings and the resolution of every difference are published.
8. **Publication** of the salt, the plan, the records, the tables, the checks and the report, whatever the outcome, within seven days of the first computed pair. This holds for an unfinished run as well. If no run follows the freeze, that is stated publicly.

**A difference that is expected in step 7.** The sums of the class fit can differ in their last digit between libraries and processors; in v0.7 this changed the descriptive M of eight pairs. It cannot reach a test. A source has at most 119 reports, each in at most one check, so the +1 and +2 keep every degree of S-13 and S-14 between 1/121 and 120/121, and the true reliabilities lie between 0.58 and 0.97. All low memberships are below 0.0078 and all high ones above 0.9992; both follow from the bound on the centers in `WORLD_SPEC.md` §2.6. Only the order among claims that have a low membership as their score can change, and it changes in the same way under every assignment of the degrees, so it cancels in Δ. Such a difference is accepted and reported only if it is confined to these claims and the eligibility, G, Δ and all tests are identical. For the degrees of S-14 the recomputation may differ by 10⁻⁸, as the two ways may. The two official runs must be the same byte for byte in any case.

**What an outsider cannot check:** the published files allow the computation and the commitments to be verified. That the salt was drawn once, that nothing was looked at beforehand, that no attempt was left out and that the sessions were separate remain statements of the team.

## 9. Stops and deviations

- **The run stops without a verdict** if a class fit is unusable, two ways of computing or the two generators differ, a condition of §6 for S-13 does not hold, a pair is refused by the admission check (`check_pair` in `v07/worldgen/verify.py`), or a record is doubled or inconsistent in itself. The reason is published. An S-14 estimate that ends at the step limit is not a stop.
- **A technical interruption is not a stop.** This covers a power cut, a closed session, a lack of memory and a process that could not be started. Only missing pairs are computed, from the same seeds; finished records stay as they are. The interruption is reported.
- **Repairs.** Before the salt is drawn, a correction of the code needs a new public freeze, and a new passed gate if a file that the gate loads has changed. **From the draw onward the frozen computation and the schedule cannot be changed.** A stop takes precedence over the rule on interruptions. If the frozen computation would have to be corrected, or if a check of §8 stays unresolved, there is no confirmatory verdict; what was computed is published, and the question needs a new version with its own pre-registration and salt. An error confined to the independent recomputation may be corrected and is documented. (v0.7 allowed repairs until a result had been seen. That left it open whether an error ends the study or is repaired.)
- Every deviation from this file is listed in the report with its effect.

## 10. Decisions of the author

| Date | Decision |
|---|---|
| 2026-12-28 | A report that nothing checked does not count for its source; the threshold stays at one half, with the ratio 0.540 of the published pairs known; copying sources are left to v0.9 |
| 2026-12-28 | The exploration with its rules; design and definitions; coding; the gate |
| 2026-12-28 | Two separate claims. The external reviewer had proposed one joint claim; it was kept apart so that the question of v0.7 gets its own answer |
| 2026-12-28 | After the external review: the stricter rule on repairs in §9 and the printed texts of Appendix A |
| 2026-12-28 | This file and its freeze |

The external review and the answer to each of its findings are published in `prereg/v08/reviews/`.

## Appendix A. Printed texts

**If the main claim holds:**
> Ana iddia desteklendi. Tanımlanan sentetik dünya çiftlerinin değerlendirmeye uygun olanlarında, sınıf prototipleri ve özellik gürültüsünün ölçeği verilmiş olarak, kaynak dereceleri birinci dünyada doğruluk etiketi ve gerçek güvenilirlik kullanılmadan, kaynağın katıldığı denetimlerden tutanların yumuşatılmış payı olarak öğrenildi. Bu dereceler, aynı kaynakların bağımsız üretilen ikinci dünyadaki doğruluk oranlarını sıralamada, gerçek güvenilirliklerin ortalama başarısının en az yarısını gösterdi. Dereceleri öğrenildikleri kaynaklara vermek, bileşen içi sıralama ölçütünü (doğrudan bildirilen ilişki ifadeleri ile aynı işaretle bildirilmemiş olanların AUC'lerinin eşit ağırlıklı ortalaması), aynı derecelerin bütün olası dağıtımlarının ortalamasına göre iyileştirdi; bu iyileşme, gerçek güvenilirliklerin kendi dağıtımlarına göre sağladığının ortalamada en az yarısıydı. Etkinin yönü bu dünyaların tasarımından, büyüklüğü önceki keşiften bekleniyordu.

*Translation:* The main claim is supported. In the eligible pairs of the defined synthetic worlds, with the class prototypes and the scale of the feature noise given, source degrees were learned in the first world without truth labels or true reliabilities, as the smoothed share of the checks of a source that hold. In ordering the same sources by their accuracy in an independently generated second world, these degrees achieved on average at least half of what the true reliabilities achieve. Giving the degrees to the sources they were learned for improved the ordering within components (the equally weighted mean of the AUCs of directly reported relation claims and of those not reported with the same sign) compared with the mean over all possible assignments of the same degrees; on average this improvement was at least half of the one that the true reliabilities give over their own assignments. The direction of the effect was expected from the design of these worlds, its size from an earlier exploration.

**If the main claim does not hold:**
> Ana iddia desteklenmedi: tutan denetimlerin yumuşatılmış payıyla öğrenilen derecelerin, gerçek güvenilirliklerin sağladığının ortalamada en az yarısını iki ölçüde birden sağladığı bu koşuda gösterilemedi. Bu sonuç, etkinin olmadığını göstermez.

*Translation:* The main claim is not supported: this run did not show that degrees learned as the smoothed share of the checks that hold give, on average and on both measures at once, at least half of what the true reliabilities give. This result does not show that there is no effect.

**If the second claim holds:**
> İkinci iddia desteklendi. Denetimlerdeki hata olasılıklarını, kaynaklar için kendi tahmin ettiği güvenilirliklerle hesaplayan kestirici, tutan denetimleri sayan basit kestiriciden iki ölçüde de ortalamada daha iyiydi. Bu kestiricinin yarı eşiğini aşıp aşmadığı sınanmadı.

*Translation:* The second claim is supported. The estimator that computes the probabilities of error in the checks with the reliabilities it estimates itself for the sources was better on average, on both measures, than the plain estimator that counts the checks that hold. Whether it exceeds the threshold of one half was not tested.

**If the second claim does not hold:**
> İkinci iddia desteklenmedi: denetimlerdeki hata olasılıklarını tahmin edilen güvenilirliklerle hesaplayan kestiricinin basit sayımdan iki ölçüde birden daha iyi olduğu bu koşuda gösterilemedi. Bu sonuç, fark olmadığını göstermez.

*Translation:* The second claim is not supported: this run did not show that the estimator that computes the probabilities of error in the checks with estimated reliabilities is better than the plain count on both measures at once. This result does not show that there is no difference.

**Next to the verdict** stand the tests that did not pass, the four raw p values, the levels used, the numbers of eligible and dropped pairs, the means of G and Δ for S-13, S-14 and r and of the four pair values with two-sided 95% intervals, the shares of OR and D in C4 and D4, and the descriptive lower bounds of the ratios of means for S-13 (α = 0.04, searched from −10 to 10 in steps of 0.0001, rounded down). If a bound does not exist or lies outside the range, the reason is printed instead. The labels are in `v08/claims/texts.json`, which is frozen with the code.
