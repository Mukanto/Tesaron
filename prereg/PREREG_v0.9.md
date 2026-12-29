# Pre-registration: Tesaron v0.9

**Status: FROZEN**, with the code in `v09/`, by the manifest `prereg/v09/FREEZE_v0.9.json`; see `prereg/v09/FREEZE_RECORD.md`. Approved by the author on 2026-12-29. No world of the name space `study` exists, except those of the two excluded development seeds (§2).

- **Author:** Hazar Şimşek (theory and decisions). Design and text: Claude (Opus 5.6). Code: coding agents (Sonnet 5.6), audited by the designer. World supplement: GPT-6.3 Astra (OpenAI), audited by the designer.
- **Relation to earlier versions:** v0.2 to v0.8 are closed; their files, verdicts and readings stand. The measures, the test, the threshold and the level are those of v0.7 and v0.8. New are sources that copy, a schedule of reports in which copying can be seen, one estimator, the pairs and the salt.
- **Governing texts,** in this order: this file; the estimator S-16F and its two parts in `prereg/v09/ESTIMATOR_S16F.md`; the other estimators in `prereg/v09/ESTIMATORS.md`; the worlds in `prereg/v09/WORLD_SUPPLEMENT.md`; S-13 and S-14 in `prereg/v08/ESTIMATORS.md`; the class fit, the closure, the scores in B and the ties in `prereg/v07/WORLD_SPEC.md` (§§2–6). With them the frozen files for the critical values (`v07/evaluation/critical.py`), the printed results (`v09/finding/tables.py`, `v09/finding/texts.json`) and the schedule (`v09/course/schedule.py`). The manifest gives the hash of each. The texts on estimators and worlds are published as they were written: the earlier estimator text before the exploration, the text on S-16F before the code of the selection run and its 1,000 pairs. S-16F itself had been found and tried on 1,500 earlier development pairs (§2). Appendix B lists where this file departs from them.

## 1. Question and claim

In v0.7 and v0.8 the sources made their reporting errors independently, so their agreement was evidence. A report that is copied agrees by necessity and confirms nothing. v0.8 left open what happens then.

**Claim.** In worlds in which some sources copy others, source degrees that are learned without truth labels, and without being told who copies, predict how accurate the same sources are in a second world, and help to order the claims there, on average over the eligible pairs **more than half as well as the true reliabilities do**. In the terms of §4: the expected G and the expected Δ each exceed one half of the expected value that the true reliabilities give.

The degrees come from the estimator S-16F. It lets an agreement of two sources count less, the more often they agree beyond what the rule checks let us expect of them. And it treats a class fact as right or wrong in all its rule checks at once.

**There is one claim.** A second one, that the estimator beats three simpler ways of treating agreement, was planned. It was dropped after the exploration by the rule written for it (§2), and it was not taken up again when S-16F replaced S-16. The comparisons are descriptive.

**What the claim does not test.** S-14RF, the same method without any check on atoms that two sources report, reached a ratio of 0.60 on the development pairs (§2). It is expected to pass the same threshold. A supported claim therefore does not show that comparing such reports, or discounting their agreements, adds anything. Both parts are reported next to the verdict, with their intervals and without a verdict of their own (§5), and the printed sentence says so.

**What is built in.** S-16F was designed for the way of copying that the generator uses: one of two sources repeats the other in some share of the cases. The rule checks from which it starts are protected from copying, and every class fact stands in 14 of them. It sees which sources report the same atoms, and pairs and habits stay the same in the second world. It is not told that copying occurs, which sources do it, in which direction or how often. It is not told either that the class facts of four entities are wrong together. The study tests how well this works with limited data under these conditions.

**A pass is expected** (§2). The study tests a method found and selected on development pairs, on fresh pairs drawn under a design fixed beforehand. A pass would confirm its performance against the threshold in this generator, not more.

The exact sentences that are printed are in Appendix A (Turkish, with a translation).

## 2. What is known before the run

**How often results were looked at.** S-16F is the third improvement of an estimator after results had been seen. The exploration, the contest and the selection run used 1,000, 500 and 1,000 different development pairs; a small toy outside the generator came before them. “Computed once” below means that the pairs were made and evaluated once under a rule written before. The stored records were read again several times, for the search for remedies, the diagnostics and the forecasts. The number of such readings was not recorded. None of these pairs belongs to the study.

1. **v0.8**, without copying and with fewer common atoms: the main claim held for S-13, with ratios 0.548 (G) and 0.545 (Δ). S-14 had 0.599 and 0.596.
2. **The exploration (2026-12-29):** 1,000 development pairs, computed once, with rules written before. Of three candidates it selected S-16 (0.559 / 0.561). A second claim needed t ≥ 3 in six comparisons and had 2.993 in one; it was dropped.
3. **A search for remedies** followed a review of the weak points. On the same 1,000 pairs it was found that all estimators so far count one class fact as a new statement in each of its 14 checks. S-16F drops this simplification; there it had 0.634 / 0.633. The simplification was stated in v0.8, whose verdict is not changed by this.
4. **A contest on 500 further pairs,** with rules written before: S-16 0.519 / 0.516, S-16F 0.629 / 0.628 (t against one half 10.0 and 9.8). A different weight for agreements, proposed by the external model, failed its rule.
5. **The selection run (2026-12-29):** 1,000 new pairs, computed once. Definition, rule and limits were written before the code of this run. S-16F had to exceed S-16 by 1/100 of the reference in both measures at the one-sided level 0.05 (t = 6.88 and 6.94), and then one half with t ≥ 3 (t = 13.82 and 13.61). S-16 would have met the second condition too (4.94 and 4.67). The rule excludes any further candidate for v0.9. Ratios of means to the true reliabilities, G / Δ:

| Estimator | Agreements | Class fact | With copying | Without copying, same pairs |
|---|---|---|---|---|
| S-13 | always, plain count | – | 0.494 / 0.473 | 0.620 / 0.580 |
| S-14 | always | per check | 0.496 / 0.489 | 0.676 / 0.664 |
| S-14R | never | per check | 0.512 / 0.510 | 0.514 / 0.509 |
| S-15C | not above one common cutoff | per check | 0.539 / 0.543 | 0.617 / 0.614 |
| S-15 | not above a cutoff from the rules | per check | 0.540 / 0.537 | 0.596 / 0.592 |
| S-16 | at a discount taken from the rules | per check | 0.556 / 0.554 | 0.585 / 0.583 |
| S-17 | at a discount without the rules as anchor | per check | 0.577 / 0.570 | 0.640 / 0.631 |
| S-14F | always | once | 0.546 / 0.539 | 0.716 / 0.705 |
| S-14RF | never | once | 0.603 / 0.603 | 0.605 / 0.601 |
| **S-16F** | at a discount taken from the rules | once | **0.633 / 0.635** | 0.660 / 0.659 |

6. **Where the gain comes from** (same pairs, with copying, in shares of the reference, G / Δ): counting a class fact once adds 0.090 / 0.093 to the rule checks alone. Adding the checks on common atoms, with discounted agreements and full disagreements, adds 0.031 / 0.032 to that (t = 6.8 and 6.8). The discount alone, S-16F minus S-14F, is worth 0.088 / 0.097 (t = 8.4 and 9.4).
7. **What we expect:** the claim passed in all of 200,000 studies of 1,000 pairs drawn with replacement from the selection records. This is conditional on these records and on the generator.
8. **What S-16F costs.** Without copying it was below S-14F (0.660 against 0.716 in G). With copying, the weight of an agreement, averaged over source pairs, was 0.49 where one copies and 0.86 where none does: 45% of the independent pairs were discounted as well. Copying still harms it: with copying its G was lower by 0.0079 and its Δ by 0.0045 than without (t = −11.9 and −8.4).
9. **Weak spots.** With copying, S-16F gave at least one source a degree below 1/2 in 329 of the 1,000 pairs, although every true reliability is at least 0.58. And its degrees can depend on the values from which the iteration starts, with the same data and the same stopping rule: with 0.55 instead of 3/4 for all parameters they were different in 49 of 160 pairs, with 0.95 in one. In the 1,000 pairs of the gate it was 332 and 7, and 49 and 33 with two random starts; the means of G and Δ became lower by at most 0.0014. The start 3/4 is part of the definition and is not changed; the claim is about this algorithm, not about a unique solution.
10. **Copies inside the rule checks.** In the contest the pairs were also computed in transformed worlds in which copied reports stand in rule checks. Every estimator did better there (S-16F 0.664 / 0.663), and copying did more harm. This is published as background and left to v0.10.
11. **The threshold** of one half was fixed before v0.7 and has not changed.
12. No world of the name space `study` has been made, except from the two development seeds 990000001 and 990000002, which are used to try the path of the run; they and the 2,000 study seeds of v0.7 and v0.8 are excluded.

## 3. Worlds and system

**Unit: a pair of worlds (A, B).** Eight sources, 20 entities, two classes, five relations, eight rules with two premises each, 1,080 reports per world. The setting is g = 2, J = 40.

- **Personal reliabilities** are drawn anew for every pair, one from each of eight strata between 0.58 and 0.97, and assigned to the source names at random.
- **Source pairs.** The eight sources form four pairs at random. The two members of a pair report the same 40 relation atoms in each world. No other atom is reported twice.
- **Copying.** Two of the four pairs, chosen at random, contain a copier; which member copies is a fair draw. Each copier has its own share c, uniform between 0 and 1. On every common atom it repeats with probability c the sign of the other source, mistakes included; otherwise it reports on its own.
- **A and B** share the sources, their reliabilities, the pairs, the number of reports of every source (131 to 139) and the copying habits. Everything else is drawn anew. Given what they share, they are independent.
- **Copies are in no rule check.** The common atoms stand where no rule applies. In A copying therefore affects the learning only through the outcomes of the checks on common atoms. In B it changes directly reported claims, and derived claims only through the scores that the learned degrees give them.
- The whole structure of the reports is made before reliabilities, copying habits and truth, and does not depend on them. Given the reliabilities, personal errors are independent. The class evidence can be wrong for whole groups of four entities at once.

**The matched version without copying.** For every pair the same random numbers also give a version in which no copy is made. It is descriptive and adds no pairs.

**What the system receives:** the reports, the feature rows, the rules, the class prototypes and the scale of the feature noise. It never receives truth labels, reliabilities or anything about copying. The prototypes are information about the world, and the printed sentence says so.

A second generator, written by the designer from the same texts, must give the same tables byte for byte for every pair of the study, in both versions.

## 4. Quantities and tests

**Checks.** As in v0.8, a check is a pair of reports on the same relation atom, which holds if they agree (a *same-atom check*), or one statement for each atom of a grounded exclusive-or rule, which holds if the three can be true together (a *rule check*). An admitted class fact is a statement as well. Every source stands in 131 checks: 91 rule checks and 40 same-atom checks.

**S-14** (v0.8) computes for every check how likely each member is wrong, from the outcome of the check and its current degrees for all members, takes new means with +1 and +2, and repeats this until nothing changes.

**S-14F** is S-14 with one change. A class fact f, identified by its entity, is right or wrong in all its checks at once:

- For every check k of f with the reporters i and j, z = +1 if it holds and −1 if not, p_k = z(2q_i − 1)(2q_j − 1). From all checks of f together the probability that f is wrong is π_f = (1 − q_c)W / ((1 − q_c)W + q_c R) with R = Π(1 + p_k) and W = Π(1 − p_k).
- The probability that i is wrong in the check k is taken given f right and given f wrong, and the two are averaged with 1 − π_f and π_f.
- The parameter q_c of the class facts counts every fact once: new q_c = (Σ(1 − π_f) + 1)/(F + 2), F the number of facts that stand in a check.

**S-14RF** is S-14F on the rule checks alone.

**S-16F** is S-14F with weights on agreements:

1. The anchor q^RF: the degrees of S-14RF, rounded to 10⁻⁹.
2. For two sources with m common atoms, h ≥ 1 of them in agreement: a = q^RF_s q^RF_t + (1 − q^RF_s)(1 − q^RF_t), the agreement expected of independent sources, and k = h / (m + 2).
3. Every agreement of the two gets the weight v = min(1, [a/(1 − a)] / [k/(1 − k)]). Disagreements and rule checks have weight 1. With h = 0 there is no agreement to weigh.
4. S-14F with these weights, from its usual start 3/4: new q = (Σ v(1 − w) + 1) / (Σ v + 2), with w the probability that the source is wrong in the check. It stops after the first step in which nothing changes by 10⁻¹² or more, at the latest after 50,000 steps. The result is rounded to 10⁻⁹.

Under the copying model of these worlds v is the estimated probability that an agreement arose without copying (derivation in `ESTIMATORS.md`). It is an estimate: two independent sources that happen to agree very often are discounted too. Formulas, numerics and a worked example: `ESTIMATOR_S16F.md`.

**Order of the checks.** The products R and W are taken in the order of the checks: a statement is (row id of the report, source, value), a class fact has the empty row id; the statements of a check are sorted, and then the checks, row ids compared as strings. This is the order of `v08/counting/checks.py`, which the selection run used. In 12 pairs the reversed order changed no parameter by more than 2·10⁻¹⁶.

**The degrees of S-16F are the eight rounded values learned from A.**

| Symbol | Definition |
|---|---|
| ρ(s) | true reliability of source s: the expected share of correct reports among **all** its reports, copies included. For a copier with n reports, personal reliability r_s and original o: r_s + (40c/n)(r_o − r_s). For every other source: r_s. An exact fraction |
| a(s) | share of correct reports among all reports of source s in B; every report counts, also two on the same atom |
| G(d) | mean over the 28 pairs of sources of sign(d_i − d_j)·(a_i − a_j); equal degrees contribute 0 |
| M(d) | mean of two AUCs in B, ties one half: OR (relation claims reported directly with that sign) and D (all other relation claims that are derived) |
| Δ(d) | M(d) minus the mean of M over all 8! = 40,320 assignments of the eight degrees to the eight sources, the actual one included |

The AUCs count distinct signed claims of B's closure, correct ones as positive. In B every degree is converted to the nearest binary64 number; the score of a signed claim is the maximum over all its direct and derived supports of the minimum over the premises of each. G compares the degrees in the same form. Apart from the class fit, the steps of the estimators, this conversion and these scores, all arithmetic of the tests is in exact fractions. An unusable class fit in either world stops the study.

| Test | Value of a pair, with copying | One-sided level |
|---|---|---|
| **C2** recognition | G(S-16F) − ½·G(ρ) | 0.04 |
| **C4** contribution | Δ(S-16F) − ½·Δ(ρ) | 0.04 |

- **N = 1,000 scheduled pairs, fixed.** Both tests use the same n eligible pairs, the mean m and the sample variance s² with divisor n − 1. A test passes if and only if s² > 0, m > 0 and n·m² ≥ c²·s², in exact fractions; c is the pinned one-sided critical value of Student's t for n − 1 = 989 … 999 degrees of freedom (at 999, rounded: 1.7525).
- **The claim holds only if C2 and C4 both pass.** Both raw p values are printed with the verdict; with zero variance p is undefined.
- **The level** 0.04 is that of the main claims of v0.7 and v0.8. The claim needs both rejections, so the level is not divided. It is nominal: in 200,000 studies resampled from the selection run and moved to exactly one half, C2 passed in 4.5%, C4 in 4.4% and both in 3.3%. In this model, if one measure is at its boundary and the other passes almost certainly, the probability of both approaches that of the first. The excess over 4% comes from the skewness of the pair values (about −1.4 and −1.3). These are results of a resampling model; they do not establish the level for every situation in which the claim is false.
- **Eligibility:** B has at least one correct and one wrong claim in OR and in D. Copying cannot change it. An ineligible pair is dropped without replacement and counted. None of the 2,000 pairs of the exploration and the selection run was ineligible. With more than ten dropped pairs there is no verdict.

**Δ can reward more than reliability.** Pairs and copying habits are the same in both worlds. Degrees that recognise them can change the order of the common claims even if all sources are equally reliable. Two diagnostics look at this; neither changes the verdict.

- **N1 in the gate** (§6) gives the mean of Δ when all sources are equally reliable. It is neither an estimate nor a bound of this contribution in the study.
- **Δ_P** replaces the 40,320 assignments by the 384 that keep the matched pairs together (the pairs are permuted as blocks, their members may be exchanged). A gain that comes only from giving partners similar degrees disappears in it. It still moves degrees between pairs with and without a copier. It does not say how much of the ordinary Δ comes from the pairs. In the selection run almost nothing changed for S-16F: the ratio was 0.636 instead of 0.635, and the contrast Δ_P(S-16F) − ½·Δ_P(ρ) had t = 13.7 instead of 13.6. For S-14 the ratio rose from 0.489 to 0.505. The external review had proposed this diagnostic.

## 5. What each outcome means

| C2 and C4 | Reading |
|---|---|
| both pass | The claim is supported, in these worlds and with the given information |
| one or both fail | The claim is not supported. This does not show that there is no effect; §7 says how much it tells |

- C2 and C4 test the difference from half of the reference mean. A positive difference implies a positive mean of the estimator if the reference mean is not negative (0.143 for G and 0.119 for Δ in the selection run); both reference means are printed with their intervals.
- C4 is a mean of two components and can pass through one of them alone. The parts of OR and D are printed next to the verdict.
- **Next to the verdict** stand S-16F minus S-14RF (what the checks on common atoms add, with discounted agreements and full disagreements) and S-16F minus S-14F (the change from full to discounted agreements), each in both measures with 95% intervals; the means of Δ_P for S-16F and ρ, the contrast Δ_P(S-16F) − ½·Δ_P(ρ) with its interval, and the mean of Δ in N1.
- Descriptive results never change the verdict. All of them are published:
  - G, M and Δ with intervals, with and without copying, for S-16F, ρ, S-14RF, S-14F, S-13, S-14, S-14R, S-15, S-15C, S-16, S-17, the report count alone, equal degrees and the personal reliabilities; the ratios of means of the learned degrees; the AUCs of OR and D;
  - in the tables: S-16F minus S-14, S-14R, S-15C and S-16 in both measures, with 95% intervals and without a verdict;
  - S-16F with copying minus S-16F without;
  - the ratios for three fixed ranges of the sum of the two copying shares: below 2/3, from 2/3 to 4/3 (both included), above 4/3;
  - the weight of an agreement, every source pair with at least one agreement counted once, for pairs with and without a copier, and the share of these pairs with a weight below 1;
  - for S-16F with copying: steps and step limits of the anchor and of the last iteration, the number of pairs with a degree below 1/2, and of degrees below a low class membership.
- **Definitions.** Intervals are two-sided 95% t intervals over the eligible pairs; comparisons use the differences within pairs. A ratio is a ratio of means over the same pairs in the same version, with the reference of that version, and is undefined if the reference mean is not positive. The gains of OR and D enter C4 with one half each. Degrees from the report count n are n/(n + 1); equal degrees are one common value, the median of the degrees of S-16F (`v07/evaluation/arms.py`). A degree lies below a low class membership if it is smaller than at least one of the low class memberships fitted in B (`v07/evaluation/forms.py`). Everything else as in `v08/claims/tables.py`.

**Not claimed, whatever the outcome:** that S-16F is better than any other estimator; that comparing common atoms or discounting agreements is what makes it pass (§1); that it is the right choice when nobody copies (in the selection run S-14F was better); that it finds out who copies from whom; that it works when copies enter the rule checks, when copying forms chains or groups, when habits change, or when sources share mistakes without copying; that consistency with rules shows reliability; that the system reasons in general; that degrees are probabilities; anything about real sources, natural language or finance.

## 6. Controls

**The gate (2026-12-29, passed; `prereg/v09/evidence/GATE.md`).** 500 experiments of 1,000 pairs per condition unless stated, with seeds and shared samples fixed in the gate's code before the first run. At most 38 false passes in 500 are allowed (one-sided 95% Wilson upper limit below 0.10), and the mean over all 500,000 pairs has to lie within four standard errors of zero, which is the exact expected value in each case.

**How the limits are applied.** They hold for each statistic separately, in N7 for C2 and for C4; how often both pass together is reported. The standard error is the standard deviation of all pair values of the 500 experiments divided by the square root of their number; if it is zero, the mean has to be zero. Raw G in N1 and N3 uses every proposed pair. An N7 experiment with fewer than 990 eligible pairs fails the condition; no experiment is replaced. A Δ or an AUC exists only in eligible pairs; wherever one is used, their number is given. The gate learns by the second way of the table below, which is faster; the first two pairs of every pool are computed by both ways and must give the same values.

| Binding condition | Tested |
|---|---|
| **N1:** all personal reliabilities 0.775, copying on | raw G of S-16F, level 0.04, over all proposed pairs |
| **N3:** degrees from the report count alone, normal pairs | raw G, level 0.04, over all proposed pairs |
| **N7:** for every pair a fair coin gives ρ, or ρ assigned by a uniform permutation of the sources (the identity included), in the place of S-16F | C2 and C4, level 0.04, over the eligible pairs |

| Binding, in one experiment of normal pairs | Required |
|---|---|
| **T:** ρ in the place of S-16F | C2 and C4 pass |
| **N6:** ρ with the order of its distinct values reversed: the best source gets the lowest value, and so on; sources with equal ρ get equal values | G is exactly −G(ρ) in every pair; C2 and C4 fail |
| **Identities,** in every pair | equal degrees give G = Δ = 0. For fixed degrees the versions with and without copying have the same claims, labels and scores in D, and the same AUC where it exists. S-14RF has the same degrees in both versions. S-16F with all weights set to 1 is S-14F |
| **Examples made by hand** | if every class fact stands in one check only, S-14F is S-14 (10⁻¹²). **The weights work:** the two holding checks of `ESTIMATOR_S16F.md` §3, with six agreements and one disagreement of s0 and s1 on seven other atoms, the anchors 3/4 and 1/2 handed in and all parameters started at 3/4: v = 1/2, and the first new values of s0, s1, s2 and the class facts are 207/280, 177/245, 13/21 and 53/84 (10⁻¹⁴) |

| Reported, not binding | |
|---|---|
| **N1:** raw Δ of S-16F; **N3:** raw Δ | mean over all pairs. Beyond ±0.0012, about 1/100 of the reference in the selection run, the author sees it before the freeze |
| S-16F minus S-14RF and minus S-14F; S-14F without copying minus S-14F with copying | G and Δ in the one experiment |
| The start of S-16F, in the one experiment: 0.55 for all nine parameters, 0.95 for all, and twice nine independent uniform draws from [0.55, 0.95], each time for the anchor and for the last iteration | pairs in which a rounded degree moves by more than 10⁻⁶; the mean change of G and Δ; runs that end at the step limit |
| Runs of S-16F and S-14RF that end at the step limit | number, in N1 and in the one experiment |

**What the gate found.**

| Condition | False passes in 500 (at most 38) | Mean over 500,000 pairs in standard errors (at most 4) |
|---|---|---|
| N1, raw G of S-16F | 23 | +0.80 |
| N3, raw G of the report count | 28 | +1.51 |
| N7, C2 | 18 | −1.26 |
| N7, C4 | 18 | −1.24 |

T, N6, the identities, the examples made by hand, the pairs computed both ways and the large tests of the generator held as required. No pair was ineligible. C2 and C4 passed together in 16 experiments of N7.

**Not binding, but to be known: Δ is not exactly zero when there is nothing to find.** With equal sources (N1) the raw Δ of S-16F had the mean +0.00088 (standard error 0.00003), with the report count alone (N3) +0.00039 (0.00007). Both lie inside the ±0.0012 written before. The first is about 1/135 of the reference Δ of the selection run and about 1/18 of the mean of C4 there. It is not subtracted anywhere; the report prints it next to the verdict. One of 500,000 runs of S-16F and three of S-14RF ended at the step limit; such a pair stays in the study and is counted.

- **A failed binding condition prevents the freeze of this design.** The failure is published. A changed design needs a changed text and a complete new gate.
- N1 and N3 take all proposed pairs, because eligibility depends on errors in B that also enter the accuracies. For N7 the mean is exactly zero within every pair.
- In N3 the expected value is zero because, given the numbers of reports, all sources have the same expected true reliability.
- N1 is the case in which copying could fool the estimator most plainly. N7 tests the level where the claim is just false, with vectors that carry real information, not with the degrees of S-16F themselves.
- The comparisons of S-16F with other estimators are not binding: an error that favours S-16F would help them pass.
- The first run of the large tests failed one condition that the supplement does not contain: that changing a random stream must change at least one report. In 1 of 256 cases the changed draws led to the same reports. This condition was removed; seeds, sizes and limits stayed, and the whole set was run again and passed.
- The large tests of the generator (supplement, §10.3) belong to the gate and are binding with the limits written there: independence of structure, reliabilities, habits and truth in 4,096 worlds, interventions on single streams, and generators broken on purpose that have to be caught.
- The evaluation calls the frozen `worldgen/` and `evaluation/` of v0.7 and `counting/` of v0.8 unchanged. For that code the controls N2 (shuffled degrees), N5, B1 (a leaking generator) and P1 (a simple world) of v0.7 carry over (`prereg/v07/evidence/GATE.md`).
- The designer counts all decisions again from the raw records with a program that uses no code of the project.

**The computation.** Every pair of the study is computed in two ways, which must agree:

| | First way (recorded) | Second way | Agreement |
|---|---|---|---|
| Worlds | the generator | the second generator | of A and B with and without copying: reports, features, true atoms, reliabilities; the six private tables; the reference vectors: byte for byte. The remaining public tables are the same constants in every world (prototypes, noise scale, rules) or bookkeeping of the generator, which the admission check reads |
| Checks, m and h | from the rules, by a truth table | by a direct search over the reports | exact |
| Weights of S-16F | the ratio of odds | from the estimated copied share c | exact fractions |
| Anchor and degrees | the formula, with products over the checks of a fact | sums over the patterns of errors, the evidence of a fact added as logarithms | 10⁻⁸ |
| Scores, G, Δ | the two ways of v0.7 | | exact |

- **The recorded anchor and degrees are those of the first way.** The second way computes both itself; each value may differ from the recorded one by at most 10⁻⁸. After each comparison the recorded values go on: the second way continues with the recorded anchor, and both ways of scoring use the recorded degrees. On these the scores, G, Δ, C2 and C4 must agree exactly. The tolerance applies to the comparison of learned values alone; a change of order or a tie within it is reported and is not a stop under §9. Exact reference fractions have no tolerance. The two ways therefore test the stages one by one, not two complete computations. The smallest distance between two degrees of S-16F in the selection run was 7.0·10⁻⁶.
- Learning is repeated in a separate process that receives A's system input alone.
- A hand-made example with an atom reported twice in agreement, a disagreement, a class fact in two checks, two equal degrees and a derived claim, calculated by a program that imports nothing of the project, gives the same weights, degrees, C2 and C4.
- Before the selection run was opened, a program of the designer agreed with the records of 20 of its pairs in all 1,800 comparisons, 45 for each pair with and each without copying: one for eligibility and accuracies, 12 for the degrees of the ten estimators, the personal reliabilities and ρ, 24 for their G and Δ, and 8 for the weights of S-16 and S-16F. It has its own checks and estimators and uses the designer's generator and the scoring of the agent that recomputed v0.7. The final code has to give all 1,000 pairs of the selection run again.

**Known limits of the controls.** The two ways share the class fit, the labels and the final differences; these are checked by the hand-made example and by the second program. The gate is a coarse filter and does not prove the level.

## 7. How much a failed test tells: an illustration

For each measure a constant, calculated once from the selection records, was added to the values of C2 and C4 so that their mean is (h − ½) times the reference mean, with h the ratio in the table. Then 200,000 experiments of 1,000 pairs were drawn with replacement, C2 and C4 of a pair together.

| Assumed ratio in both measures | C2 passes | C4 passes | both pass (the claim) |
|---|---|---|---|
| 0.50 | 4.5% | 4.4% | 3.3% |
| 0.51 | 25% | 24% | 20% |
| 0.52 | 62% | 60% | 57% |
| 0.53 | 90% | 89% | 87% |
| 0.54 | 99% | 99% | 98% |
| 0.55 | >99% | >99% | >99% |

**A system that reaches exactly one half belongs to the null hypothesis and normally fails.** Under these assumptions the claim failed in about 43%, 13% and 2% of the experiments at ratios of 0.52, 0.53 and 0.54. Another system with such a ratio can have another spread. These are not confidence limits after a failed study. All percentages are rounded.

## 8. The run

1. **Freeze.** The code goes into the repository under `v09/`, with this file, the estimator texts, the supplement and a manifest: SHA-256 of every file of `v09/` and of all frozen code of v0.7 and v0.8 that it loads. The core hash is taken over all of these. The files that the gate loaded are unchanged since the gate. The freeze is a public commit with green tests. Before it, the instruction for repeating the run is tried from another copy of the repository, on Windows and on Ubuntu 24.04, with an invented salt.
2. **Salt.** Only after that commit is public, an independent session draws `secrets.token_hex(32)` once. No second draw for any reason.
3. **Schedule.** Pair seed i = the first 16 bytes, big-endian, of SHA-256 of `TESARON-V09-STUDY|{core}|{salt}|pair|{i}`, i = 0 … 999 in decimal without padding, core and salt as 64 lower-case hexadecimal characters, all in UTF-8. The driver refuses a doubled seed and the 2,002 excluded seeds (§2); then there is no run.
4. **Commitment.** Before the first pair is computed, the freeze record publishes the SHA-256 of the salt (of its 64 characters, without a line end) and of `PLAN.json`, which holds the salt, all seeds and all code hashes. The salt is never given to a program as an argument. The clock of the computer is compared with public servers before the draw and before the run.
5. **Run.** Python 3.14.2, NumPy 2.4.1, no byte code in the code folders. No value is shown while it runs.
6. **Repetition.** The whole run is computed a second time from the same plan, into a second folder; both are kept. **The verdict counts only if every record and both result files are the same byte for byte.** Any difference stops the study.
7. **Independent recomputation, before publication.** A fresh agent receives this file, the three estimator texts (the two of v0.9 and that of v0.8), the two world texts, the critical values, the records and the tables, but no other code, no list of other folders and no word about the outcome. It writes its own program and recomputes C2 and C4 and the claim from the records of all pairs, and ρ, the degrees of S-14RF and S-16F, C2 and C4 of the pairs 0, 50, …, 950 from their tables (for an ineligible pair only the eligibility). Its degrees may differ from the published ones by at most 10⁻⁸; if that changes an order or a tie, this is reported. After this comparison G, the scores, Δ, C2 and C4 are computed with the published degrees. Its program, its findings and the resolution of every difference are published.
8. **Publication** of the salt, the plan, the records, the tables, the checks and the report, whatever the outcome, within seven days of the first computed pair. This holds for an unfinished run as well. If no run follows the freeze, that is stated publicly.

**A difference that is expected in step 7.** The sums of the class fit can differ in their last digit between libraries and processors; in v0.7 and v0.8 this changed the descriptive M of some pairs. Such a difference is accepted and reported only in the independent recomputation, and only if it is confined to M and its components while the eligibility, G, Δ, C2, C4 and the verdict are identical. It can reach Δ only if a degree lies among the low or the high class memberships. The high ones are above 0.9992, and every degree of S-16F is at most 132/133. The low ones are about 0.0078; the general lower bound of the degrees, 1/133, does not exclude them. The lowest degree of S-16F in the selection run was 0.089. The program compares the degrees with these memberships in every pair and counts the cases. The two official runs must be the same byte for byte in any case.

**What an outsider cannot check:** the published files allow the computation and the commitments to be verified. That the salt was drawn once, that nothing was looked at beforehand, that no attempt was left out and that the sessions were separate remain statements of the team.

## 9. Stops and deviations

- **The run stops without a verdict** if a class fit is unusable, two ways of computing or the two generators differ, a pair is refused by the admission check of the generator, or a record is doubled or inconsistent in itself. A record is written completely or not at all. The reason is published. An estimate that ends at the step limit is not a stop.
- **A technical interruption is not a stop.** This covers a power cut, a closed session, a lack of memory and a process that could not be started. Only missing pairs are computed, from the same seeds; finished records stay as they are. The interruption is reported.
- **Repairs.** Before the salt is drawn, a correction of the code needs a new public freeze, and a new passed gate if a file that the gate loads has changed. **From the draw onward the frozen computation and the schedule cannot be changed.** A stop takes precedence over the rule on interruptions. If the frozen computation would have to be corrected, or if a check of §8 stays unresolved, there is no confirmatory verdict; what was computed is published, and the question needs a new version with its own pre-registration and salt. An error confined to the independent recomputation may be corrected and is documented.
- Every deviation from this file is listed in the report with its effect.

## 10. Decisions of the author

| Date | Decision |
|---|---|
| 2026-12-28 | That two sources say the same is evidence, but the part of it that copying can explain does not count |
| 2026-12-28 | The true reliability of a source that copies is the share of correct reports among all its reports, copies included |
| 2026-12-28 | Two claims if the exploration supports them: at least half, and better than three simpler ways |
| 2026-12-28 | The world supplement is written by the external model, the estimators by the designer |
| 2026-12-29 | The code and one exploration of 1,000 pairs, with the rules written before |
| 2026-12-29 | The rule is applied as written: S-16, and the first claim only |
| 2026-12-29 | S-16F is the last candidate of v0.9; one selection run with a rule written before; the design follows its result |
| 2026-12-29 | After the external review: draft 4 with the printed texts; the code; the gate, if the code is clean |
| 2026-12-29 | This file with the results of the gate; the freeze and its publication |

The external review and the answer to each of its findings are published in `prereg/v09/reviews/`.

## Appendix A. Printed texts

**If the claim holds:**
> İddia desteklendi. Tanımlanan sentetik dünyalarda sekiz kaynak dört çift oluşturuyordu; iki çiftte bir kaynak, ötekiyle ortak bildirdiği her ifadede, kendine özgü sabit bir olasılıkla onun bildirimini kopyalıyordu. Kopyalar kural denetimlerine girmiyordu; çiftler ve kopyalama alışkanlıkları iki dünyada da aynıydı. Kaynak dereceleri birinci dünyada, sınıf prototipleri ve özellik gürültüsünün ölçeği verilmiş olarak, doğruluk etiketi ve gerçek güvenilirlik kullanılmadan S-16F ile öğrenildi. Yöntem bu kopyalama biçimi düşünülerek tasarlandı; kimin, hangi yönde ve ne sıklıkla kopyaladığı ona verilmedi. İki kaynağın küçük örnek için düzeltilmiş uyuşma oranı, kural denetimlerinden kestirilen beklentiyi aştığında uyuşmaları daha az, uyuşmazlıkları tam sayıldı; bir sınıf olgusu, girdiği bütün kural denetimlerinde birlikte doğru ya da yanlış kabul edildi. Değerlendirmeye uygun çiftlerde iki ölçünün de beklenen değerinin, gerçek güvenilirliklerle (kopyalar dahil bütün raporların beklenen doğruluk payıyla) elde edilenin yarısını aştığı desteklendi. Birinci ölçü, derecelerin aynı kaynakları ikinci dünyadaki doğruluk oranlarına göre sıralama başarısıdır: 28 kaynak ikilisinde, yüksek dereceli kaynağın doğruluk oranından düşük dereceli olanınkinin farkının ortalaması. İkinci ölçü, dereceleri öğrenildikleri kaynaklara vermenin ikinci dünyadaki ifade sıralamasına katkısıdır: doğrudan bildirilen ve yalnız çıkarımla elde edilen ilişki ifadelerinin AUC ortalamasının, aynı derecelerin kaynaklara bütün olası dağıtımlarındaki ortalamasından farkı. Bu sonuç önceki geliştirme çiftlerinden bekleniyordu. Yalnız kural denetimlerini kullanan S-14RF de o çiftlerde iki ölçüde yarıyı aşmıştı; bu hüküm, ortak bildirilen ifadeleri karşılaştırmanın ya da uyuşmaları hafifletmenin ayrıca katkı sağladığını göstermez.

*Translation:* The claim is supported. In the defined synthetic worlds eight sources formed four pairs; in two of them one source copied the other's report, with a fixed probability of its own, on every statement that both report. Copies did not enter the rule checks; pairs and copying habits were the same in both worlds. Source degrees were learned in the first world with S-16F, with the class prototypes and the scale of the feature noise given, without truth labels or true reliabilities. The method was designed with this way of copying in mind; it was not told who copies, in which direction or how often. Where the rate of agreement of two sources, corrected for small samples, exceeded the expectation estimated from the rule checks, their agreements counted less and their disagreements fully; a class fact was taken to be right or wrong in all the rule checks it enters. In the eligible pairs it is supported that the expected value of both measures exceeds one half of what is obtained with the true reliabilities (the expected share of correct reports among all reports, copies included). The first measure is how well the degrees order the same sources by their accuracy in the second world: over the 28 pairs of sources, the mean of the accuracy of the source with the higher degree minus that of the source with the lower one. The second is what giving the degrees to the sources they were learned for contributes to the ordering of statements in the second world: the mean AUC of directly reported relation claims and of those obtained by inference only, minus its mean over all possible assignments of the same degrees to the sources. This result was expected from earlier development pairs. S-14RF, which uses the rule checks alone, had also exceeded one half in both measures on those pairs; this verdict does not show that comparing commonly reported statements, or discounting agreements, adds anything.

**If the claim does not hold:**
> İddia desteklenmedi: bir bölümü ötekini kopyalayan kaynaklarla kurulan bu dünyalarda, S-16F ile öğrenilen derecelerin beklenen başarısının iki ölçüde birden gerçek güvenilirliklerle elde edilenin yarısını aştığı bu koşuda gösterilemedi. Ölçüler, kaynakları ikinci dünyadaki doğruluk oranlarına göre sıralama başarısı ile oradaki ifade sıralamasına katkıdır. Bu sonuç, etkinin olmadığını ya da ölçülerden herhangi birinde yarının altında kalındığını göstermez.

*Translation:* The claim is not supported: this run did not show that, in these worlds in which some sources copy others, the expected performance of the degrees learned with S-16F exceeds, on both measures at once, one half of what is obtained with the true reliabilities. The measures are how well the sources are ordered by their accuracy in the second world, and the contribution to the ordering of statements there. This result does not show that there is no effect, or that either measure is below one half.

**If there is no verdict:**
> Doğrulayıcı hüküm verilmedi: ön kayıtta yazılı hüküm koşullarından en az biri sağlanmadı. Nedeni ve tamamlanan hesaplar aşağıdadır. Bu durum, iddianın desteklenmemesinden ayrıdır.

*Translation:* No confirmatory verdict: at least one condition for a verdict written in the pre-registration was not met. The reason and the finished computations follow. This is different from a claim that is not supported.

**Next to the verdict** stand, besides what §5 names, the tests that did not pass, both raw p values, the level, the numbers of eligible and dropped pairs, the means of G and Δ for S-16F and ρ and of C2 and C4 with two-sided 95% intervals, the shares of OR and D in C4, the two diagnostics of Δ (§4), and the descriptive lower bounds of the ratios of means for S-16F (α = 0.04, searched from −10 to 10 in steps of 0.0001, rounded down; `ratio_bound` in `v07/evaluation/verdict.py`). If a bound does not exist or lies outside the range, the reason is printed instead. The labels are frozen with the code.

## Appendix B. Where this file departs from the supplement and the estimator texts

| Text | Says | Here |
|---|---|---|
| Supplement, introduction | the study seed schedule remains | §8 of this file, with the prefix `TESARON-V09-STUDY` |
| Supplement, §9 | nothing about the table `provenance` | it keeps the four rows of v0.7: `version`, `mode`, `g`, `J` |
| Supplement, §10.1 | with equal sources a gain of zero is not guaranteed for every measure | §6: raw G is tested as zero over all proposed pairs, raw Δ is only reported |
| Supplement, §10.2 | the earlier control with the report count keeps its old version | §6 repeats it in the new worlds |
| Supplement, §12 | two claims | one claim |
| Estimators, §1 and §5 | three candidates and the rule that chooses | S-16 was chosen and then replaced by S-16F (§2). All others are descriptive |
| S-16F, §4 | S-16 holds the place, and the rule | the rule has been applied: S-16F |
| S-16F, §2 | the order of the checks | §4 of this file writes it out |
| Estimators, §2 and S-16F, §2 | the weight of an agreement, without the case h = 0 | §4 of this file |
| Estimators, §2 | v is the probability that an agreement was not copied | an estimate of it (§4) |
| Estimators, §2 (bounds) | a degree below the low memberships only if all 131 checks are violated | that condition does not follow; only the bounds 1/133 and 132/133 hold |
| Estimators, §6 | the unearned part of Δ for S-14 as +0.0022 | with 2,400 further simplified worlds: about +0.0015; S-16, not measured there: +0.0003 ± 0.0004; S-16F, measured by the gate in the real worlds (N1): +0.00088 ± 0.00003. With unequal sources the effect is different (§4) |
