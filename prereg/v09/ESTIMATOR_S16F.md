# Tesaron v0.9: the last candidate, S-16F, and the rule that decides (2026-12-29, before its code and before the pairs of the selection)

**Status:** definition and rule. Approved by the author on 2026-12-29 as the last candidate for v0.9. This text adds to `SPEC_v0.9_estimators_taslak1.md`; the estimators defined there do not change.

## 1. What is corrected

A class fact ("entity x is in class c1") stands in several rule checks, in these worlds in 14. S-14 and every estimator built on it count each occurrence as a membership of its own, so the same fact may be wrong in one check and right in the next. That was a stated simplification of v0.8. **F drops it: one class fact is right or wrong in all its checks at once.** Everything else stays: the parameters, their start, +1 and +2, the stopping rule, the weights of agreements.

**Not known to the estimator, on purpose:** in the worlds the class facts of four entities are wrong together. The system is not told, so F treats different facts as independent. It is told nothing about shares of wrong facts or ranges of reliabilities either.

## 2. Definition

**The facts.** A class fact is identified by its entity; the check to which it belongs shows the entity in the first argument of its two reports. F is the number of facts that stand in at least one check; others play no part. An entity with two admitted class facts stops the program with an error.

**The step.** q_s are the parameters of the sources, q_c that of all class facts, all starting at 3/4; t = 2q − 1. For a fact f and its checks k, with the reporters i and j and z = +1 if the check holds, −1 if it is violated:

- p_k = z t_i t_j
- R_f = Π (1 + p_k), W_f = Π (1 − p_k), over the checks of f
- **π_f = (1 − q_c) W_f / ( (1 − q_c) W_f + q_c R_f )**, the probability that the fact is wrong, from all its checks together
- the probability that i is wrong in the check k: **w = (1 − π_f)(1 − q_i)(1 − z t_j)/(1 + p_k) + π_f (1 − q_i)(1 + z t_j)/(1 − p_k)**; for j with i and j exchanged

All other checks (three reports, two reports on one atom) give w as in S-14. All values of a step come from the q of the step before. Then

- new q_s = (Σ v(1 − w) + 1) / (Σ v + 2) over the memberships of s, with v = 1 except for agreements in S-16F
- **new q_c = (Σ_f (1 − π_f) + 1) / (F + 2)**: every fact counts once

**The estimators.**

| Name | Checks | Weights of agreements |
|---|---|---|
| S-14RF | rule checks | – ; its degrees, rounded to 10⁻⁹, are the anchor q^RF |
| S-14F | all | 1 |
| **S-16F** | all | v = min(1, [a/(1 − a)] / [k/(1 − k)]) as in S-16, with a from q^RF |

**Numerics.** As S-14 and S-16: binary64, `math.fsum` for the sums over memberships and over facts, the largest absolute change of all q below 10⁻¹² ends the iteration, at the latest after 50,000 steps, results rounded to 10⁻⁹. R_f and W_f are products taken in the order of the checks, starting from 1.0; p_k = (t_i · t_j) with the sign of z. No logarithm and no exponential is needed. With 14 checks the products stay above 10⁻²².

**Relation to S-14.** If every fact stands in one check only, S-14F is S-14. If no check has a class fact, all F estimators are the old ones.

**Bounds.** A source still stands in 131 checks, so its degree lies between 1/133 and 132/133; q_c lies between 1/(F + 2) and (F + 1)/(F + 2).

## 3. Example by hand

One class fact in two checks, with s0 and s1, and with s0 and s2; no other check. First step, all q = 3/4, so t = 1/2.

| | both checks hold | the second is violated |
|---|---|---|
| R, W | 25/16, 9/16 | 15/16, 15/16 |
| π | 3/28 | 1/4 |
| w of s0 and s1 in the first check | 1/7 | 1/5 |
| w of s0 and s2 in the second check | 1/7 | 2/5 |
| new q of s0, s1, s2, facts (F = 1) | 19/28, 13/21, 13/21, 53/84 | 3/5, 3/5, 8/15, 7/12 |
| the same with S-14 | 2/3, 11/18, 11/18, 2/3 | 13/21, 11/18, 23/42, 13/21 |

Two checks that hold speak together for the fact, so each speaks a little more for its sources. A check that holds and one that is violated say nothing about the fact: π stays at 1/4.

## 4. How it is decided

**Known when this was written.** S-16F was found on development data. Ratios to the true reliabilities (G / Δ), with copying: on the 1,000 pairs of the exploration S-16 0.559 / 0.561 and S-16F 0.634 / 0.633; on 500 further pairs S-16 0.519 / 0.516 and S-16F 0.629 / 0.628. None of these pairs is used again.

**The pairs.** 1,000 new development pairs: seeds 0 to 999, name space `diagnostic`, prefix `v09-select/`. Computed once. No pair is replaced or added.

**The rule,** on the pairs with copying:

1. S-16 holds the place. S-16F takes it if for G and for Δ the mean over the pairs of (S-16F − S-16 − 1/100 of the true reliabilities' value) is above zero in a one-sided t test at 0.05. Both must pass.
2. Whoever holds the place then needs **t ≥ 3** for G − ½G(ρ) and for Δ − ½Δ(ρ) on the same pairs. Otherwise no pre-registration of v0.9 is written, and the finding is published as a descriptive report.
3. **There is no further candidate for v0.9,** whatever comes out, and no definition is changed after the result has been seen.

**When the result may be opened.** The tests of the code pass; the two ways of computing agree on every pair; the designer's own program, which shares no code with it, gives the same degrees (within 10⁻⁸), G and Δ for the pairs 0, 50, …, 950. If a difference appears, its cause is found first; if code changes, all pairs are computed again and that is written down.

**Descriptive,** without any influence on the rule: S-13, S-14, S-14R, S-15C, S-15, S-17, S-14RF, S-14F and the personal reliabilities as degrees; the pairs without copying; the parts of Δ from OR and D; S-16F minus S-14RF, the share that treating agreements adds; the number of pairs with a degree below 1/2; steps and step limits.

## 5. Weak points known beforehand

- It is the third time that an estimator is improved after looking at results. The new pairs protect the selection, not the surprise.
- Most of the gain has nothing to do with copying: the rules-only estimator gains almost as much. The report must show S-14RF and S-14F next to S-16F.
- Facts of the same group are wrong together and F does not know it, so it is too sure about q_c.
- A wrong first estimate can make a right fact look wrong and feed itself. The fixed start makes the result reproducible, not unique.
- Where two reports on one atom both stand in rule checks (not in these worlds), checks of one fact share errors, and the product over checks is an approximation.
