# Tesaron v0.8: report

**Status: final, approved by the author on 2026-12-28** ("Taslak 2'yi ve metinleri onaylıyorum, testler temizse yayın zincirini uygula": I approve draft 2 and the texts; if the tests are clean, carry out the publication). The verdict and the numbers are those of the run. All records and both result files repeated byte for byte. The independent recomputation gave the same values: the four tests from all 1,000 records, and the inputs of the tests from the tables of 20 pairs (§7). The history of the work, the contents of the package and the trials of repeating it are the team's own account.

- **Author:** Hazar Şimşek (theory and decisions). Design, verification and this report: Claude (Opus 5.6, main session). Code: coding agents (Sonnet 5.6), audited by the designer. World specification and adversarial reviews: GPT-6.3 Astra (OpenAI), which also read a draft of this report once. Salt and start of the recomputing agent: the separate "Independent" session.
- **Pre-registration:** [`prereg/PREREG_v0.8.md`](prereg/PREREG_v0.8.md) with the estimators in [`prereg/v08/ESTIMATORS.md`](prereg/v08/ESTIMATORS.md), frozen in commit `744daae` on 2026-12-28; [freeze record](prereg/v08/FREEZE_RECORD.md) with the digests of the salt and of the plan.
- **Files of the run:** [`run/v08/`](run/v08/).
- **Relation to earlier versions:** v0.2 to v0.7 are closed and their verdicts stand. Worlds, measures, test and threshold are those of v0.7; the estimators and the pairs are new.

## 1. The result in short

**Both claims are supported in 1,000 new pairs of synthetic worlds.**

- **Main claim.** Without truth labels or true reliabilities, the estimator S-13 learned a degree for every source in the first world: the smoothed share of its checks that hold. In the second world these degrees exceeded half of what the true reliabilities give, on both measures (one-sided tests at 0.04). The observed ratios of the means are **0.548** for ordering the sources by accuracy and **0.545** for the gain in the mean AUC of relation claims over all reassignments of each method's own degrees.
- **Second claim.** The estimator S-14, which weights the checks by its own estimates, has higher means than S-13 on both measures (one-sided tests at 0.05). Its ratios are 0.599 and 0.596. Whether it exceeds the half was not tested.
- **Given to the system:** the rules, the class prototypes and the scale of the feature noise. Report errors are independent given the reliabilities.
- **Selection.** S-13 was selected from the published results of v0.7, and only claims that a later exploration favoured entered the pre-registration. The new pairs confirm the registered comparisons within the same generator. Whether they hold elsewhere is open.

## 2. What was tested

A pair of synthetic worlds (A, B) has the same eight sources with the same reliabilities; given these, A and B are generated independently. The system learns a degree for every source from A, without truth labels and without the reliabilities. In B two things are measured:

| Symbol | Meaning |
|---|---|
| G(d) | mean signed accuracy advantage over the 28 source pairs in B: positive when d ranks the more accurate source higher, zero for equal degrees |
| M(d) | equally weighted mean of two AUCs in B: OR, relation claims reported with that sign, and D, all other derived relation claims |
| Δ(d) | M(d) minus its mean over all 40,320 assignments of the same degrees to the sources |

| Degrees | How they arise |
|---|---|
| S-13, plain count | (checks that hold + 1) / (checks + 2). A check is a pair of reports on the same relation atom, or three statements bound by an exclusive-or rule. A report that stands in no check does not count |
| S-14, weighted count | the same checks; the probability that a member of a check is wrong is computed from its outcome and the current parameters of the sources and of the class facts. It stops when no parameter changes by 10⁻¹² or more, at the latest after 50,000 steps |
| S-12 | the estimator of v0.7, descriptive here. It counts a report that nothing checked as clean |
| r | the true reliabilities used as degrees |

| Test | Value of a pair | One-sided level |
|---|---|---|
| C2 | G(S-13) − ½·G(r) | 0.04 |
| C4 | Δ(S-13) − ½·Δ(r) | 0.04 |
| D2 | G(S-14) − G(S-13) | 0.05 if the main claim holds, otherwise 0.01 |
| D4 | Δ(S-14) − Δ(S-13) | the same as D2 |

The main claim holds only if C2 and C4 both pass, the second only if D2 and D4 both pass. The threshold of one half dates from before v0.7. The author kept it before the exploration, knowing that S-13 had reached 0.540 for G on the published pairs of v0.7. The definitions are in PREREG §§3–4.

## 3. Verdict

1,000 pairs were scheduled; all were eligible and none was dropped. The printed sentences, in the wording approved before the run:

> Ana iddia desteklendi. Tanımlanan sentetik dünya çiftlerinin değerlendirmeye uygun olanlarında, sınıf prototipleri ve özellik gürültüsünün ölçeği verilmiş olarak, kaynak dereceleri birinci dünyada doğruluk etiketi ve gerçek güvenilirlik kullanılmadan, kaynağın katıldığı denetimlerden tutanların yumuşatılmış payı olarak öğrenildi. Bu dereceler, aynı kaynakların bağımsız üretilen ikinci dünyadaki doğruluk oranlarını sıralamada, gerçek güvenilirliklerin ortalama başarısının en az yarısını gösterdi. Dereceleri öğrenildikleri kaynaklara vermek, bileşen içi sıralama ölçütünü (doğrudan bildirilen ilişki ifadeleri ile aynı işaretle bildirilmemiş olanların AUC'lerinin eşit ağırlıklı ortalaması), aynı derecelerin bütün olası dağıtımlarının ortalamasına göre iyileştirdi; bu iyileşme, gerçek güvenilirliklerin kendi dağıtımlarına göre sağladığının ortalamada en az yarısıydı. Etkinin yönü bu dünyaların tasarımından, büyüklüğü önceki keşiften bekleniyordu.
>
> İkinci iddia desteklendi. Denetimlerdeki hata olasılıklarını, kaynaklar için kendi tahmin ettiği güvenilirliklerle hesaplayan kestirici, tutan denetimleri sayan basit kestiriciden iki ölçüde de ortalamada daha iyiydi. Bu kestiricinin yarı eşiğini aşıp aşmadığı sınanmadı.

*Translation:* The main claim is supported. In the eligible pairs of the defined synthetic worlds, with the class prototypes and the scale of the feature noise given, source degrees were learned in the first world without truth labels or true reliabilities, as the smoothed share of the checks of a source that hold. In ordering the same sources by their accuracy in an independently generated second world, these degrees achieved on average at least half of what the true reliabilities achieve. Giving the degrees to the sources they were learned for improved the ordering within components (the equally weighted mean of the AUCs of directly reported relation claims and of those not reported with the same sign) compared with the mean over all possible assignments of the same degrees; on average this improvement was at least half of the one that the true reliabilities give over their own assignments. The direction of the effect was expected from the design of these worlds, its size from an earlier exploration. — The second claim is supported. The estimator that computes the probabilities of error in the checks with the reliabilities it estimates itself for the sources was better on average, on both measures, than the plain estimator that counts the checks that hold. Whether it exceeds the threshold of one half was not tested.

| Test | Mean | Two-sided 95% interval | t(999) | Critical value | p (one-sided, raw) | Passes |
|---|---|---|---|---|---|---|
| C2 | 0.007248 | [0.004284; 0.010212] | 4.799 | 1.7525 (0.04) | 9.2 · 10⁻⁷ | yes |
| C4 | 0.005460 | [0.003016; 0.007904] | 4.385 | 1.7525 (0.04) | 6.4 · 10⁻⁶ | yes |
| D2 | 0.007614 | [0.004745; 0.010484] | 5.208 | 1.6464 (0.05) | 1.2 · 10⁻⁷ | yes |
| D4 | 0.006101 | [0.003766; 0.008435] | 5.130 | 1.6464 (0.05) | 1.7 · 10⁻⁷ | yes |

| | S-13 [95% interval] | S-14 [95% interval] | True reliabilities (r) [95% interval] |
|---|---|---|---|
| G | 0.082170 [0.079126; 0.085214] | 0.089784 [0.086747; 0.092822] | 0.149844 [0.148670; 0.151019] |
| Δ | 0.065644 [0.063114; 0.068175] | 0.071745 [0.069220; 0.074270] | 0.120368 [0.119082; 0.121655] |

| Ratio of the means to r | S-12 | S-13 | Lower bound for S-13 (descriptive, α = 0.04) | S-14 |
|---|---|---|---|---|
| G | 0.487 | **0.548** | 0.5307 | 0.599 |
| Δ | 0.485 | **0.545** | 0.5272 | 0.596 |

**Contributions of the two components:** to C4, OR 0.004208 and D 0.001253; to D4, OR 0.004654 and D 0.001447. In both, about three quarters come from claims that were reported directly.

## 4. What the result shows and what it does not

- **The half is exceeded, but not by much.** About 45% of what the true reliabilities give is still missing.
- **The result was expected.** The exploration on 1,000 other pairs gave 0.542 (G) and 0.540 (Δ) for S-13, 0.593 and 0.592 for S-14. Because it decided which claims were registered, these numbers lean towards success.
- **What changed since v0.7.** The estimator of v0.7 stays below half on the new pairs too. Descriptively, S-13 exceeds it by 0.0092 [0.0071; 0.0112] in G and 0.0072 [0.0055; 0.0089] in Δ. No test was registered for this difference.
- **The second claim compares two estimators in one kind of world.** S-14 assumes that the errors within a check are independent. For reports this holds here by construction. How it does where sources copy from each other or err together is not known.
- **The direction was expected from the design.** Sources are better than chance and err independently, so agreement carries information about them. What was open was the size.
- **Individual degrees can fall below chance.** In 466 (S-13) and 396 (S-14) of the 1,000 pairs at least one source got a degree below 1/2, although every true reliability is at least 0.58. The lowest degrees were 0.340 and 0.084 (from the designer's recount).

**Not claimed** (the full list is in PREREG §5): that consistency with rules shows reliability; that S-13 is more than a simple method (in these worlds it counts violated arrangements of three fixed kinds); that all claims together are ordered better; that degrees are probabilities; that either estimator works when sources copy from each other; anything about real sources, natural language or finance.

## 5. Descriptive results

None of these numbers carries a verdict. All tables are in `run/v08/` as `REPORT.txt` (Turkish) and `RESULT.json`.

| Quantity, mean over the pairs | S-13 | S-14 | S-12 | Report count alone | Equal degrees | r |
|---|---|---|---|---|---|---|
| G | 0.0822 | 0.0898 | 0.0730 | 0.0018 | 0 | 0.1498 |
| Δ | 0.0656 | 0.0717 | 0.0584 | 0.0016 | 0 | 0.1204 |
| M | 0.6341 | 0.6402 | 0.6268 | 0.5701 | 0.5596 | 0.6888 |
| AUC of OR | 0.6208 | 0.6302 | 0.6091 | 0.5212 | 0.5000 | 0.7060 |
| AUC of D | 0.6473 | 0.6502 | 0.6446 | 0.6189 | 0.6192 | 0.6716 |

- **D starts high.** With equal degrees its AUC is already 0.6192. Most of the distance from 0.5 therefore does not come from learning about sources.
- **Report count alone:** both 95% intervals include zero, G [−0.0020; 0.0056] and Δ [−0.0015; 0.0047].
- **S-14 met its stopping rule in every pair.** The median number of steps was 400.5, the largest 6,323.

## 6. How the run was protected

Times are UTC on 2026-12-28.

| Step | Record |
|---|---|
| Before the freeze | exploration with rules written beforehand; gate passed; two ways of computing and two generators; one review by GPT-6.3 Astra; rehearsal of the whole run and its repetition ([freeze record](prereg/v08/FREEZE_RECORD.md)) |
| Freeze | commit `744daae`, public at 15:17:30; core hash `cd9ff259…5fba1b70`; all twelve jobs of its public tests green by 16:36:29 |
| Salt | one draw by the Independent session, 16:42:44, after it had read the public tests itself; digest public in `15b74b5`, 16:43:08; released to the designer after the session had read the digest in the public repository, 16:43:44 |
| Plan | `PLAN.json`, 16:44:07; digest public in `7316c5b`, 16:44:18. The 1,000 seeds agree with a separate computation from the salt |
| Run | 16:44:45 to 16:58:51, eight processes, no interruption, all exit statuses 0 |
| Repetition | 16:58:51 to 17:13:15, from the same plan into a second folder. All 1,000 records, `RESULT.json`, `REPORT.txt` and `PLAN.json` are the same byte for byte; only `LISTING.json` differs, which also lists the files with the running times |
| First look at a result | 17:14:35, after both runs and after the recomputing agent had started (17:14:23) |
| Recount by the designer | the four tests from the raw records with a program that uses no code of the study: the same means, variances, t values and decisions |
| Independent recomputation | §7 |

## 7. The independent recomputation

A fresh agent (Claude Opus 5.6), started by the Independent session, received the pre-registration, the estimators, the world specification with its first draft, the critical values, the tables of the 20 pairs 0, 50, …, 950 and all 1,000 records. It received no program, no result file and no word about the outcome; the pre-registration itself says what had been expected. It wrote its own programs, finished and hashed the 20 pairs before it opened a record, and then computed the four tests. Its files were compared with the run by a program and by criteria written before the run.

| Compared | Result |
|---|---|
| The four tests from all 1,000 records: n, means and variances as exact fractions, t, p, levels, decisions, both claims | the same |
| 20 pairs from their tables: eligibility, degrees of S-13 and S-14, number of steps, accuracies, G, M and Δ of S-13, S-14 and r, C2, C4, D2, D4 | the same in all 20 |

- **S-14.** Its degrees agree exactly, although 10⁻⁸ was allowed. A second implementation of the agent gave degrees that differ by at most 10⁻⁹, with the same steps and test inputs.
- **M agrees, but this is fragile.** The agent computed the class fit a second time with exactly rounded sums. M then changes in 14 of the 20 pairs, because the last digit of two memberships decides ties among derived claims that rest on a weak class fact. G, Δ and the four pair values stay the same. This is the difference described in PREREG §8 and seen in v0.7. It can touch the printed M and the AUC of D, and no test.
- **The same difference in the public tests.** After the run one unit test of `v08/` failed on some of GitHub's machines and passed on others: it compares M exactly. OpenBLAS chooses its kernel by the processor; the machine of the run has AVX-512 (kernel `SkylakeX`). With the AVX2 kernel forced there, the test failed in the same way, and of 100 pairs of the study 95 records were the same byte for byte. In the other five M, the AUC of D and their means over the assignments changed, by the same amount for all six sets of degrees; everything else, G, Δ and the four pair values included, stayed the same. The workflow now accepts exactly this difference and no other; the frozen test itself still fails on such a machine.
- **Its conduct.** The Independent session searched its transcript and the designer looked through its calls: no read outside its folder, no network, no git, no other agent. No record was opened before the 20 pairs were finished; one count of files is reported in §8.

**Not covered:** for the other 980 pairs the agent had no tables, so their degrees, accuracies and Δ were only checked for consistency; S-12 and the report count were not recomputed; the AUCs of OR and D were compared only through M and Δ; the generator was not examined; the seeds could not be checked, because the salt was not in its folder (the designer checked them, §6).

## 8. Deviations and incidents

1. **A clock that was three hours slow.** From the start of the machine on that day until 16:41 its clock was exactly three hours slow, so the freeze commit carries 12:17:24 UTC, although it was published at 15:17:30. The Independent session noticed this before the draw and did not draw. The author set the clock right, both sessions compared it with several servers, and then the salt was drawn. All times in §6 from the salt on were taken after that; those of the freeze are GitHub's.
2. **The folder of the records.** While the first run was going and before any result had been opened, the designer added to the agent's instructions that this folder must not be listed or searched before the 20 pairs are finished; in v0.7 an agent had listed it. The first command of the agent, sent together with the reading of these instructions, broke this rule: it showed the number of files, 1,000, but no name and no content. The agent finished and hashed the 20 pairs before it read a record.
3. **Two small points on the agent's side,** reported by itself. A check of its own on the critical values did not expect the level 0.025 and was corrected. The tool that ran one check in the background kept the last lines of its log in a temporary folder outside the task folder.

The two slips of v0.7 with the salt did not happen again: no program received it as an argument, and it stands in no transcript of the two sessions.

No incident is known to have affected a record, a test or a decision.

## 9. Limitations

- **One generator, the same as in v0.7.** S-13 was selected because of how it did on worlds of this generator, and the exploration and this run use the same one. Fresh pairs protect against chance, not against a choice that fits only these worlds.
- One setting, sources that err independently, no copying between sources. Transfer to real sources was not tested.
- The system receives the true rules, the class prototypes and the scale of the noise.
- The level of the t-tests is nominal. For D2 and D4 no control was available in which the two estimators are equally good with informative sources (PREREG §6).
- The two ways of computing share the class fit, the labels and the final differences. These were checked with a hand-made example, twenty exploration pairs and the twenty pairs of §7.
- System, evaluation, recomputation and report come from one model family (Claude), the world specification and the review from another (GPT).
- The printed M and the AUC of D depend on the last digit of the class fit (§7). On a processor without AVX-512 or with another numerical library they may differ slightly, and then the files are not the same byte for byte.
- That the salt was drawn once, that nothing was looked at beforehand, that no attempt was left out and that the sessions were separate are statements of the team, supported by records on one machine; an outsider cannot check them.

## 10. Checking it yourself

`run/v08/` holds the salt, the plan, the 1,000 records, the results, the tables of the pairs 0, 50, …, 950, the programs, results and notes of the recomputing agent, its instructions, the comparison with its criteria, and the designer's checks. The SHA-256 of the 64 characters of the salt and of `PLAN.json` must equal the digests that stood in the freeze record before the run.

To compute pairs again, use Python 3.14.2 and NumPy 2.4.1 and write the 64 characters of the salt into a file. Then, in the folder `v08/`:

```
export TESARON_FROZEN="$(cd .. && pwd)" PYTHONDONTWRITEBYTECODE=1
python -B run_study.py prepare --salt SALT.txt --out OWN_RUN
python -B run_study.py part --out OWN_RUN --pairs 0:10
```

`OWN_RUN/PLAN.json` must be the same byte for byte as the published one. On a processor with AVX-512 the records should be, too; elsewhere M and the AUC of D may differ for the reason in §7, while eligibility, G, Δ and the four pair values must agree. In a fresh clone of the public repository, on Windows and on Ubuntu 24.04 of the same machine, the plan and the records of the pairs 0, 50, 500, 501, 998 and 999 were the same. With eight processes side by side the first 50 pairs took about 25 seconds each, the others about 5. In PowerShell the two variables are set with `$env:TESARON_FROZEN = (Resolve-Path ..).Path; $env:PYTHONDONTWRITEBYTECODE = "1"`.
