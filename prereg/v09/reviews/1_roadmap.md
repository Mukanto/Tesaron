**My recommendation**

Make v0.9 about whether one can retain the information in independent agreement while resisting copying, without knowing who copies.
Keep the rules, learning task, scoring, G and Δ of v0.8.
Give independent and copying sources indistinguishable opportunities to agree.
Use partial copying, persistent across A and B, and a matched world without copying.
Freeze the toy's excess-agreement estimator, with one important change to the experimental design.
Require it to beat both accepting and discarding all agreement, and a simple filter that ignores source quality.
Keep the historical half threshold descriptive.
A negative result against the simple filter would be a worthwhile finding.

## 1. Is the toy sound?

**What follows from the material.** The mechanism is sound. For two independent sources of reliabilities \(r_i,r_j\), the probability of agreement is

\[
a_{ij}=r_ir_j+(1-r_i)(1-r_j).
\]

If the second copies with probability \(c\), it becomes

\[
c+(1-c)a_{ij}.
\]

S-14 interprets the increase under an independence assumption. Its own updating can reinforce the mistake. The toy gives good reasons to take this seriously.

Three results matter particularly.

- Independent overlap helps S-14.
- Sufficient copying more than destroys that benefit.
- Removing suspicious agreement can recover information that discarding all agreement loses.

The last result is promising, though the table lacks paired uncertainty for that comparison. The toy establishes nothing about Δ, and I cannot verify its implementation from the description.

**The most misleading simplification, in my judgment, is where copying is placed.** Every added same-atom check occurs on an atom already participating in a rule check. The original same-atom checks do not. A remarkably simple estimator could discard same-atom checks on rule-covered atoms and retain the original 40. The table does not tell us how much of the apparent achievement requires noticing excess agreement.

There are three further qualifications.

- Omitting checks between copiers departs from the definition in Part D and suppresses some dependence.
- The nominal 0.01 cutoff is visibly uncalibrated. Independent pairs are flagged as often as 0.08. Estimated \(q\)'s are uncertain.
- In B, a copy with a **higher** learned degree can raise a score. Even an equal-degree copy can affect the permutation comparison. The argument about maximum scores does not dispose of B.

I would trust the toy as a reason to undertake v0.9 and as a warning against S-14. I would give little weight to its predicted effect sizes.

## 2. The one main question

**Can source reliabilities learned through rules help distinguish informative agreement from copying sufficiently to improve both source ordering and relation-claim ordering over simpler ways of treating agreement?**

**What follows.** The design makes agreement informative under independence, since

\[
2a_{ij}-1=(2r_i-1)(2r_j-1).
\]

It also makes perfect copies agree regardless of their accuracy. Neither identity establishes that an estimator with noisy, learned reliabilities can distinguish the two usefully.

Moreover, even successful detection does not guarantee better ranking. A copier's actual reliability changes, and discarding its agreements does not estimate that change.

**My judgment.** A competent sceptic should be unsurprised that S-14 suffers or that ignoring agreement helps under heavy copying. The surprising outcome would be that estimating how much agreement is reasonable for each pair beats a simple common agreement cutoff **on both G and Δ under partial copying**. I am genuinely uncertain that it will.

## 3. The decisions in Part B

The choices below are my recommendations. The assumptions are substantive choices for the owner.

| Decision | Choice | Assumption and what breaks if false | Strongest objection |
|---|---|---|---|
| **B1** | Use agreement selectively, according to reliability estimated through rules. | Rule checks supply sufficiently independent information about quality. If they suffer the same dependence, the filter can excuse the very agreement it should question. | Estimated reliabilities may be too noisy to improve on a common cutoff. |
| **B2** | Expected accuracy of all issued reports, including copies. | The degree concerns what a source supplies in B. If the intended property is independent competence, this measures the wrong property. | A poor source can become genuinely reliable by copying a good one. The measure rewards that behaviour. |
| **B3** | Judge copying alone. | Explicit repetition is a sufficiently important first departure from independence. If shared causes dominate the intended application, the result has limited reach. | The observable evidence cannot generally distinguish copying from common causes. |
| **B4** | One comparative claim against the three competitors in §5, requiring both measures. Historical half and no-copy performance descriptive. | The scientific question concerns the added value of selective treatment. If continuity of the absolute guarantee is paramount, the claim is insufficient. | An estimator could win while all methods perform poorly, or lose appreciably without copying. |
| **B5** | One fixed partial-copying regime judged, with zero copying as a matched descriptive control. | One well-defined challenge is worth resolving first. If performance changes abruptly with the amount, generalisation is narrow. | The chosen amount can favour the proposed estimator, particularly after seeing the toy. |

For B2, the reference should be determined by the generating probabilities, before realised errors are drawn. If source \(j\) issues \(N_j\) reports, of which \(m\) are eligible to copy from \(i\) with probability \(c\), use

\[
\rho_j=r_j+\frac{mc}{N_j}(r_i-r_j).
\]

This preserves the distinction between the reference and realised accuracy in B. It does not imply that \(\rho\) maximises Δ.

## 4. The estimator I would freeze

**S-15 — weighted checks with excess agreement removed**

1. Run S-14 on the rule checks alone, including the checks with class facts. Call its resulting degrees \(q_i\).
2. For each unordered source pair, let \(m\) be the number of common relation atoms and \(h\) the number on which their polarities agree.
3. Calculate
   \[
   a=q_iq_j+(1-q_i)(1-q_j),\qquad
   P=\sum_{k=h}^{m}\binom{m}{k}a^k(1-a)^{m-k}.
   \]
4. If \(P<0.01\), remove every same-atom check of that pair. Otherwise retain them all. Pairs without common atoms require no decision.
5. Run S-14 from its ordinary initial values on all rule checks and the retained same-atom checks. Its resulting degrees are the answer.

Keep the numerical and stopping conventions of S-14. Use its rounded degrees in step 3, so that the comparison with \(1/100\) can be defined exactly. Do not repeat the filtering with the final estimates.

**By hand.** Suppose two sources agree on all 20 common atoms.

| Rule estimates | Expected agreement | Probability of 20 agreements | Decision |
|---|---:|---:|---|
| 0.75, 0.75 | 0.625 | 0.000083 | Remove |
| 0.90, 0.90 | 0.820 | 0.0189 | Retain |

The same observed agreement has different evidential value. For an even smaller complete example, take two sources with seven agreeing common reports each and no rule checks. Both initial estimates are \(1/2\). The tail is \(1/128\), so all seven checks are removed and both final degrees are \(1/2\).

**What follows.** If no pair is flagged, this is exactly S-14. In an independent world it can nevertheless remove useful agreement. The toy already demonstrates that cost.

**My judgment.** Freeze this rule because the designer has already exposed it to exploration and disclosed the result. The cutoff is a decision rule with a probabilistic motivation. It is not a valid 1% test of copying. The estimator neither identifies the direction of copying nor distinguishes copying from every other cause of excess agreement.

## 5. The simple competitor

**Weighted rules only is indispensable.** If refusing all same-atom evidence works just as well, there is little reason to build a filter.

I would also insist on a second simple competitor, absent from the toy.

**Apply the same filter with \(q_i=q_j=3/4\) for every pair.** Run ordinary S-14 after filtering. For 20 common atoms this removes a pair at 18 or more agreements.

This competitor uses the number and proportion of agreements, needs no preliminary fit and inherits the existing initial value. It tests exactly what the proposed estimator adds by considering source quality.

My three comparisons would therefore be against ordinary S-14, weighted rules only, and this common-cutoff filter.

**My suspicion.** The third may be the hardest to beat. If it wins, the lesson could be that the project already has enough machinery to exploit agreement, while estimating the expected agreement separately for every source pair costs too much precision.

## 6. How copying should enter the worlds

**What follows.** The existing 40 same-atom checks already provide enough material for a small experiment if their allocation can change. There is no mathematical necessity to add reports.

**My proposed minimum arrangement**

| Feature | Choice |
|---|---|
| Sources | Eight, with the existing reliability generation |
| Common atoms | Reallocate the 40 existing same-atom checks to two randomly chosen disjoint source pairs, 20 each |
| Placement | Keep those atoms outside rule checks, as in the existing layout |
| Copying | Choose one of the two pairs and its direction at random, independently of reliability |
| Amount | On each of its 20 common atoms, the copier repeats the original's polarity with probability \(1/2\), errors included. Otherwise it reports independently |
| Other pair | All 20 reports generated independently |
| B | Same pairs, direction and copying probability. Fresh atoms, errors and copying decisions |
| Control | Identical arrangement with copying probability zero |

Preserve report counts and the balance of rule-check exposure as closely as the generator permits. The estimator receives no designation of either pair. I cannot establish from the note whether the existing generator permits this reassignment without other changes.

The independent pair is crucial. It makes a policy of distrusting conspicuous overlap sacrifice potentially useful evidence. Both pairs have precisely the same opportunity to copy.

I favour persistence in B because it gives B2 a coherent target. Copying only in A would instead ask whether learning survives contamination before transfer to a clean environment. That is a legitimate different question.

**What would decide too much in advance?** Giving only copiers substantial overlap would make the layout itself informative about copying. Making all their reports exact copies over many atoms would make a unanimity filter formidable without requiring any knowledge of source quality. Giving every overlapping pair the same copying habit would largely remove the reason to discriminate between pairs.

My arrangement deliberately protects rule checks from copying. That limits the claim to copying on directly comparable reports. It is the strongest objection to the arrangement, and a limitation I would accept for this version.

## 7. The smallest publishable v0.9

I would retain the v0.8 machinery and change only the allocation and generation of common reports, add S-15 and the common-cutoff competitor, and use the two regimes above.

Use the existing exploration and fresh-pair distinction. On the fresh copying pairs, judge the six paired mean differences, three competitors times two measures. Require all six to pass their one-sided tests at 0.05 for the single conjunctive claim. This does not require dividing 0.05 by six for that claim, provided no individual victory is separately declared when the conjunction fails.

Report the existing absolute measures, reference ratios and intervals in both regimes, together with the proportions of copying and independent pairs removed. Keep the contributions of OR and D visible.

**What would be publishable?**

- A win would demonstrate useful discrimination beyond simple robust alternatives.
- A loss to rules only would demonstrate the cost of trying to preserve agreement.
- A loss to the common cutoff would question the value of estimating pair-specific expected agreement.
- Inconclusive differences would establish how precisely this experiment could distinguish the approaches.

Leave out shared-error worlds, copying networks, chains, several doses, changing habits between A and B, direction inference, new scoring rules and a repaired estimator after seeing the results.

The historical half still belongs in the report. I would resist making it another verdict.

## Risks, most serious first

| Risk | Cheapest early indication |
|---|---|
| **1. The design reveals copying through report allocation.** | Inspect common-atom counts and rule participation with all polarities hidden. The two designated pairs should be indistinguishable in expectation. |
| **2. The experiment has too little information to separate the filters.** | In exploration, count worlds in which their removal decisions differ and inspect paired standard errors for G and Δ. |
| **3. Rule estimates mistake genuinely good sources for copiers.** | In the independent control, tabulate removal frequency against the true expected agreement available to the evaluator. |
| **4. Learning independent competence misses the reliability of issued reports.** | Compare the rankings of \(r\) and \(\rho\), especially when the original and copier differ greatly in competence. |
| **5. The apparent success is confined to directly reported claims.** | Inspect the existing OR and D contributions separately. |

The central restraint I would urge on the owner is to accept the possibility that **a source-specific theory of excess agreement earns no measurable advantage over a very simple filter**. Finding that out would move Tesaron forward.
