# Tesaron v0.7: report

**Status: final, approved by the author on 2026-12-27** ("Testler temizse son metni, commit'i ve push'u zincir olarak onaylıyorum": if the tests are clean, I approve the final text, the commit and the push). The verdict and the numbers are those of the run. All records and both result files repeated byte for byte. The independent recomputation confirmed the tests from all 1,000 records, and the inputs of the tests from the tables of 20 pairs. A last-digit difference of memberships changed the descriptive M in eight of these pairs (§7).

- **Author:** Hazar Şimşek (theory and decisions). Design, verification and this report: Claude (Opus 5.6, main session). Code: a coding agent (Sonnet 5.6), audited by the designer. World specification and adversarial reviews: GPT-6.3 Astra (OpenAI), which also read a draft of this report once. Salt and start of the recomputing agent: the separate "Independent" session.
- **Pre-registration:** [`prereg/PREREG_v0.7.md`](prereg/PREREG_v0.7.md), frozen in commit `0d02cbd` on 2026-12-27; [freeze record](prereg/v07/FREEZE_RECORD.md) with the digests of the salt and of the plan.
- **Files of the run:** [`run/v07/`](run/v07/).
- **Relation to earlier versions:** v0.2 to v0.6 are closed and their verdicts stand. The system is the one of v0.5 and v0.6.

## 1. The result in short

**The main claim is not supported.** In 1,000 pairs of synthetic worlds, source degrees learned in the first world without truth labels reached in the second world 0.481 of what the true reliabilities reach in ordering the sources by accuracy, and 0.473 of their gain in ordering relation claims over the reassignment of the same degrees (ratios of means). The claim was at least one half in both. Neither test established it.

**The separate claim K is supported.** In this estimator, switching on the rules and the class evidence together during learning raised the mean of the measure for the sources from 0.019 to 0.072. The true reliabilities reach 0.151.

## 2. What was tested

A pair of synthetic worlds (A, B) has the same eight sources with the same reliabilities; everything else is generated independently. The system learns a degree for every source from A, without truth labels and without the reliabilities. In B two things are measured:

| Symbol | Meaning |
|---|---|
| G(d) | mean signed accuracy advantage over the 28 source pairs in B: positive when d ranks the more accurate source higher, zero for equal degrees |
| M(d) | equally weighted mean of two AUCs in B: OR, relation claims reported with that sign, and D, all other derived relation claims |
| Δ(d) | M(d) minus its mean over all 40,320 assignments of the same degrees to the sources |
| L, 0, r | degrees learned with rules; learned without rules; the true reliabilities used as degrees |

| Test | Value of a pair | One-sided level |
|---|---|---|
| C2 | G(L) − ½·G(r) | 0.04 |
| C4 | Δ(L) − ½·Δ(r) | 0.04 |
| K | G(L) − G(0) | 0.05 if the main claim holds, otherwise 0.01 |

The main claim holds only if C2 and C4 both pass. The threshold of one half was fixed on 2026-12-25 and kept after the rough ratio of v0.6 (0.43) and the sensitivity table were known. The definitions are in PREREG §§3–4.

## 3. Verdict

1,000 pairs were scheduled; all were eligible and none was dropped. The printed sentences, in the wording approved before the run:

> Ana iddia desteklenmedi: öğrenilen derecelerin, gerçek güvenilirliklerin sağladığının ortalamada en az yarısını iki ölçüde birden sağladığı bu koşuda gösterilemedi. Bu sonuç, etkinin olmadığını göstermez.
>
> Geçmeyen ana test: C2 ve C4.
>
> Bu kestiricide, öğrenme sırasında kuralların ve onlarla birlikte sınıf kanıtının devreye alınması, kaynakların ikinci dünyadaki doğruluk oranlarını sıralama başarısını ortalamada artırdı.

*Translation:* The main claim is not supported: that the learned degrees give on average at least half of what the true reliabilities give, in both measures, could not be shown in this run. This result does not show that there is no effect. — Main tests that did not pass: C2 and C4. — In this estimator, switching on the rules and with them the class evidence during learning improved on average the ordering of the sources by their accuracy in the second world.

| Test | Mean | Two-sided 95% interval | t(999) | Critical value | p (one-sided, raw) | Passes |
|---|---|---|---|---|---|---|
| C2 | −0.002816 | [−0.005960; 0.000327] | −1.758 | 1.752 (0.04) | 0.9605 | no |
| C4 | −0.003195 | [−0.005829; −0.000561] | −2.380 | 1.752 (0.04) | 0.9913 | no |
| K | 0.053087 | [0.048732; 0.057443] | 23.919 | 2.330 (0.01) | 1.2 · 10⁻¹⁰⁰ | yes |

| | Learned (L) [95% interval] | True reliabilities (r) [95% interval] | Ratio of the means | Lower bound of the ratio (descriptive, α = 0.04) |
|---|---|---|---|---|
| G | 0.072450 [0.069260; 0.075640] | 0.150532 [0.149404; 0.151660] | 0.481 | 0.4626 |
| Δ | 0.056922 [0.054243; 0.059601] | 0.120234 [0.118923; 0.121544] | 0.473 | 0.4538 |

**Contributions to C4:** OR −0.002120, D −0.001075. Each is half of the component's gain with the learned degrees minus a quarter of its gain with the true reliabilities. These gains over the mean of all assignments are 0.0895 (OR) and 0.0243 (D) for the learned degrees, 0.1875 and 0.0530 for the true reliabilities.

## 4. What the result shows and what it does not

- **Both estimates lie slightly below half.** The two-sided 95% interval of C2 includes zero, so its mean may lie on either side of half. That of C4 lies wholly below zero. The registered question was whether at least half is reached; exactly half belongs to the null hypothesis (PREREG §7), and that the benefit is below half was not a registered claim.
- **It does not show that nothing is learned.** The intervals of G(L) and Δ(L) lie well above zero. This is descriptive: "more than zero" was deliberately not the claim, because the design of the worlds makes that direction expected (PREREG §1).
- **It does not identify a cause of the shortfall.** The system never sees which report is wrong: a correct report can be blamed for a conflict, and class evidence can be wrong for four entities at once.
- **K concerns the rules and the class evidence together.** Descriptively, the mean of G rose by 0.0486 [0.0446; 0.0525] when the rules were added without class facts, and by a further 0.0045 [0.0021; 0.0069] with them. K is about ordering the sources, not the claims.
- **The sensitivity table (PREREG §7) is no evidence about a share.** It describes one artificial mixture and, as stated there, excludes no particular share after a failed test. The precision of this run is given by the intervals of §3.

**Not claimed** (PREREG §5, unchanged): that consistency with rules shows reliability; that the system reasons in general; that it learns from contradictions; that it beats simple methods (in these worlds a program that only counts the violated arrangements of three fixed kinds gives the same degrees); that all claims together are ordered better; that degrees are probabilities; anything about real sources, natural language or finance.

## 5. Descriptive results

None of these numbers carries a verdict. All tables are in `run/v07/RAPOR.txt` (Turkish) and `SONUC.json`.

**Mean AUCs in B (chance 0.50)**

| Claims | Learned | Equal degrees | True reliabilities |
|---|---|---|---|
| OR, relation claims reported with that sign | 0.6079 | 0.5000 | 0.7059 |
| OR, reported by one source only | 0.6039 | 0.5000 | 0.7019 |
| D, all other derived relation claims | 0.6388 | 0.6153 | 0.6674 |
| D, derivable without a weak class fact | 0.5528 | 0.5000 | 0.6150 |
| D, a weak class fact in every derivation (997 pairs) | 0.4999 ¹ | 0.4999 ¹ | 0.4999 ¹ |
| OC, class claims | 0.7408 | 0.7408 | 0.7408 |
| All claims of a pair pooled | 0.6846 | 0.5907 | 0.7481 |

¹ These claims are tied in exact arithmetic; the distance from 0.5 is rounding (§7).

- With equal degrees D already reaches 0.6153. Apart from the rounding of §7, this advantage comes from comparisons between its two parts, not from learning about sources.
- OC and the weak part of D have the same mean AUC in the three arms shown.
- OR holds nearly equally for positive (0.6082) and negative claims (0.6076).

**Other arms**

| Quantity | Mean [95% interval] |
|---|---|
| M, learned | 0.6233 [0.6185; 0.6282] |
| M, equal degrees | 0.5577 [0.5545; 0.5608] |
| M, without rules | 0.5815 [0.5767; 0.5863] |
| M, without class facts | 0.6199 [0.6151; 0.6248] |
| M, degrees from the report count alone | 0.5699 [0.5650; 0.5748] |
| G, without rules | 0.0194 [0.0159; 0.0228] |
| G, without class facts | 0.0679 [0.0649; 0.0710] |
| G, degrees from the report count alone | 0.0048 [0.0012; 0.0085] |

**The report count.** By the construction of the worlds the mean of G for this arm should be zero; its interval here excludes zero. In the gate the arm passed the raw G test in 27 of 500 experiments at the nominal 4%, and its mean over 500,000 pairs did not differ from zero (z = 1.14; [`GATE.md`](prereg/v07/evidence/GATE.md)). Whether the value here is chance is not known. It enters no test.

## 6. How the run was protected

The history below and the additional checks of the numbers are the team's own account; the findings of the independent agent stand apart in §7. Times are UTC on 2026-12-27.

| Step | Record |
|---|---|
| Before the freeze | gate passed; two generators and two ways of computing; reviews by GPT-6.3 Astra; rehearsal of the whole run with invented seeds (freeze record) |
| Freeze | commit `0d02cbd`, 14:58:05; core hash `2b37ff4b…c7a9ec51`; all ten jobs of its public tests green by 16:10:00 |
| Salt | one draw by the Independent session, 16:11:43, after it had read the public tests itself; digest public in `b72e5e1`, 16:12:14; released to the designer after the session had read the digest in the public repository, 16:12:45 |
| Plan | `PLAN.json`, 16:13:00; digest public in `71ae720`, 16:13:24; seeds and code hashes checked with a separate computation |
| Run | 16:13:33 to 18:04:41, three processes, no interruption, all exit statuses 0 |
| Repetition | 18:04:57 to 20:19:49, from the same plan into a second folder. All 1,000 records, `SONUC.json`, `RAPOR.txt` and `PLAN.json` are the same byte for byte; only `MANIFEST.json` differs, which also lists the files with the running times |
| First look at a result | 20:23:37, after both runs and after the start of the recomputing agent had been registered (20:23:27) |
| Recount by the designer | the three tests from the raw records with a program that uses no code of the study: the same means, t values and decisions |
| Independent recomputation | §7 |

## 7. The independent recomputation

A fresh agent (Claude Opus 5.6), started by the Independent session, received the pre-registration, the world specification with its first draft, the text of the estimator, the critical values, the tables of the 20 pairs 0, 50, …, 950 and all 1,000 records. It received no program, no result file and no word about an outcome. It wrote its own programs, finished and hashed the 20 pairs before it opened a record, and then computed the three tests. Its files were compared with the run by a program and by criteria written before the run.

| Compared | Result |
|---|---|
| The three tests from all 1,000 records: n, means and variances as exact fractions, t, p, levels, decisions, main claim | the same |
| 20 pairs from their tables: eligibility, all degrees with and without rules, accuracies, G(L), G(0), G(r), Δ(L), Δ(r), C2, C4, K, as exact fractions | the same in all 20 |
| M(L) and M(r) of these 20 pairs | the same in 12, **different in 8** |

**The difference in M and its resolution.** Derived claims that rest on a weak class fact in every derivation get that membership as their score. In exact arithmetic these scores are all equal in these worlds. In binary64 the memberships of the two classes can differ in the last digit, depending on the order in which the class fit adds its numbers, and a tie then becomes a win or a loss. The texts say only that the order of the sums is fixed, not which one it is. The agent wrote this down as an open point before it opened a record. Afterwards it reproduced the recorded order in all 20 pairs with another usual way of summing, which is the one the frozen code uses.

- **Checked by the designer with the frozen class fit:** in the 20 worlds the two memberships differ by at most 3.5 · 10⁻¹⁸ (both 0.00775). Each of the eight differences is a change in the order of these two values, by the same amount for M(L) and M(r).
- **Why it cancels in the tests:** by the specification every world has the same feature values in another order, so the memberships are 0.999999 and 0.00775 in every world, up to the last digits. All learned degrees of the run (0.386 to 0.823) and all true reliabilities (0.58 to 0.97) lie between them. The weak claims therefore stand last under every assignment, the order among them changes M by the same amount for all 40,320 assignments, and this cancels in Δ. Learning admits a class fact from 0.7 on, which the last digit does not touch, and G uses no scores. The agent found G, Δ, C2, C4 and K unchanged in all 20 pairs.
- **What it touches:** the printed M, and the AUCs of D, of its weak part and of all claims pooled. With exact ties the mean of M would be lower by 0.00004 in every arm (largest change in one pair 0.012), and the AUC of the weak part would be exactly 0.5 instead of 0.4999.

Nothing in the records or in a program was changed. The criterion for exactly this case had been written before the run.

**The conduct of the agent.** The Independent session searched its transcript and the designer looked through its calls: no read outside its folder, no network, no git, no other agent. No record was opened before the 20 pairs were finished; a listing of file names is reported in §8.

**Not covered:** for the other 980 pairs the agent had no tables, so their degrees, accuracies and Δ were only checked for consistency; the further descriptive arms and AUCs were not recomputed; the seeds could not be checked, because the salt was not in its folder (the designer checked them, §6).

## 8. Deviations and incidents

1. **The salt as a process argument.** At 16:13:13, twenty seconds before the start, the designer searched the repository for stray copies of the salt and gave it to the search program as an argument, which other programs of this machine could have read. The digest of the salt was public, the frozen procedure determined all seeds from it, and the plan was written; its digest was committed eleven seconds later and pushed before the start. No change of the schedule followed. The search was repeated in the same way after both runs. The same had happened in v0.6 and should not have happened again.
2. **The salt in a local transcript.** At 20:26:10, after both runs, a listing of the structure of `SONUC.json` printed the salt into the designer's local transcript. It is not in the folder of the recomputing agent.
3. **A hint in the task of the recomputing agent, removed before its start.** The template of its result file showed `true` as the example for the two fields that hold the decisions. The Independent session noticed it and did not start; the template was made neutral before any result had been opened.
4. **A listing of file names.** At its start the agent listed its folder and saw names of record files before it had finished the 20 pairs. The names have the form that its instructions give; no record was opened.

No incident is known to have affected a record, a test or a decision.

## 9. Limitations

- One family of synthetic worlds with one setting, sources that err independently, and no copying between sources. Nothing here transfers to real sources.
- The system receives the true rules, the class prototypes and the scale of the noise.
- The level of the t-tests is nominal.
- The two ways of computing share the class fit, the labels and the final differences; only the hand-made example and the recomputation (§7) check those.
- System, evaluation, recomputation and report come from one model family (Claude), the world specification from another (GPT).
- The printed M and the AUCs that contain weak derived claims depend on the last digit of the class fit (§7). On another processor or with another numerical library they may differ slightly, and then the files are not the same byte for byte. Seven pairs repeated under Ubuntu 24.04 on the same machine gave the same values, M included.
- That the salt was drawn once, that nothing was looked at beforehand, that no attempt was left out and that the sessions were separate are statements of the team, supported by records on one machine; an outsider cannot check them.

## 10. Checking it yourself

`run/v07/` holds the salt, the plan, the 1,000 records, the results, the tables of the pairs 0, 50, …, 950, the programs, results and notes of the recomputing agent, its instructions, the comparison with its criteria, and the designer's checks. The SHA-256 of the 64 characters of the salt and of `PLAN.json` must equal the digests that stood in the freeze record before the run.

To compute pairs again, use Python 3.14.2 and NumPy 2.4.1 and write the 64 characters of the salt into a file. Then, in the folder `v07/`:

```
export TESARON_FROZEN="$(cd .. && pwd)" PYTHONDONTWRITEBYTECODE=1
python -B araclar/kosu.py hazirla --manifest ../prereg/v07/FREEZE_v0.7.json --salt SALT.txt --cikti OWN_RUN
python -B araclar/kosu.py parca --cikti OWN_RUN --cift 0:10
```

`OWN_RUN/PLAN.json` differs from the published plan only in the path of the manifest. The records differ only in the field `kosu`, the digest of the plan. This was tried in a copy of the published package, on Windows with three pairs and on Ubuntu with seven. The first 50 pairs take about 25 seconds each, the others about 15. For PowerShell see [`v07/README.md`](v07/README.md).
