1. **Decision 1 — (a), with a small amendment.** Keep informative agreement and discount suspected copying. Unchanged in principle.
2. **Decision 2 — (a).** Count copied reports in true reliability. Unchanged.
3. **Decision 3 — (b).** Require superiority over all three competitors on both measures. Unchanged.
4. **Adopt the four-pair arrangement**, drawing copying probabilities uniformly from zero to one.
5. **Withdraw my earlier recommendation to freeze S-15 immediately.** The share model deserves a place in development.
6. Compare S-15, a share model anchored in rule estimates, and the joint share model.
7. Keep the simpler candidate unless the improvement is both practically worthwhile and statistically convincing.
8. The new results make me more optimistic about selective agreement. They establish nothing yet about Δ.

## 1. The three decisions

| Decision | My choice now | Strongest objection |
|---|---|---|
| 1 | **(a), amended.** Discount agreement to the extent that dependence plausibly explains it. | Joint estimation can mistakenly explain copying through inflated reliability estimates. |
| 2 | **(a), unchanged.** Expected accuracy of all issued reports. | A source can acquire a high degree while possessing little independent competence. |
| 3 | **(b), unchanged.** One comparative claim against three competitors, requiring both measures. | The winner could still deliver disappointingly little absolute value. |

**What follows from the material.** In A3, the share model beats S-15 by 0.027, with a paired t of 3.3, and the common cutoff by 0.036, with a t of 3.7. S-15 itself beats the common cutoff by only 0.009, with a t of 1.2.

That changes my assessment of the estimator substantially. My proposed hard filter has considerably less support than I anticipated.

**My judgment.** The original wording of 1(a) is too restrictive if the joint share model is eligible. It specifies where reliability estimates must come from. I would settle the evidential principle now and leave the estimation method to development.

Decision 2 follows from what B is intended to measure. None of the new numbers changes that interpretation.

## 2. What each verdict would mean

Here, passing a claim requires passing every component belonging to it.

| Option | All pass | Some pass | None pass |
|---|---|---|---|
| **(a)** | The historical standard is met and using agreement improves on ignoring it. | Half alone establishes absolute performance. Superiority alone establishes an improvement over rules only. | Neither achievement is established. |
| **(b)** | The selected method improves on all three alternatives in both measures. | The joint claim fails. The individual results show where the evidence was insufficient. | No required superiority is established. |
| **(c)** | The historical standard is met and both simple competitors are beaten. | Half alone establishes absolute performance. Superiority alone establishes an advantage over both simple methods. | Neither achievement is established. |

Failure to establish superiority does not establish equality or inferiority.

**What follows from the material.** Option (a) can succeed even when the common cutoff performs equally well. Option (c) closes that gap but leaves open whether ordinary S-14 was preferable. That matters because S-14 wins under independence and remains competitive under some partial-copying conditions.

**My judgment.** **Option (a) comes closest to deciding its own answer in advance.** In A3, rules only sits at 0.491. Consequently, its two apparently distinct hurdles on G are quite close together. Both also omit the competitor that challenges the need for pair-specific estimation.

There is a qualification. The single most predictable comparison in the present mixture is probably superiority over S-14. That weakens one component of (b), but does little to settle the whole conjunction.

I retain **(b)**. Publish the six component results alongside the single verdict and report the historical half prominently. The objection that the verdict conceals the difficult competitor is then largely resolved.

One statistical advantage of (b) is that a genuine conjunction permits each component to be tested at the chosen claim-level significance threshold. There is no need to divide that threshold by six when success requires all six.

## 3. Is the arrangement fair?

**What follows from the material.** The crossover is substantial.

| Copying probability, four pairs | Share model | S-15 | Common cutoff |
|---|---:|---:|---:|
| 0.5 | **0.564** | 0.515 | 0.470 |
| 1.0 | 0.515 | 0.545 | **0.551** |

The distribution of copying probabilities is therefore a substantive part of the question being asked.

**My judgment.** Four disjoint pairs, equal overlap, two copying pairs, random direction and persistent habits constitute a fair arrangement. I prefer it to my earlier minimum arrangement because every source now has comparable exposure to same-atom evidence.

I would choose **independent uniform draws over the entire interval from zero to one** for the two copying pairs.

My reasons are straightforward.

- Both endpoints have a natural interpretation.
- No interior boundary needs justification from the toy results.
- Weak, moderate and strong copying all receive representation.
- Ordinary S-14 retains a meaningful opportunity to demonstrate its strengths.

Uniformity is still an assumption. It gives equal weight to equal intervals of copying probability. There is no universally neutral distribution.

I find the disclosure about choosing 0.25 after A1 and A2 entirely credible. Nevertheless, those tables already make that choice consequential. I would retain 0.25 only if the owner independently regards copying below one report in four as outside the intended problem.

**The strongest objection** is that a continuous uniform distribution gives exact full copying zero probability. If habitual complete copying is especially important in the intended application, this experiment underrepresents it.

Keep the matched zero-copy control descriptive. The newly established cost under independence makes that control particularly valuable.

## 4. Which three candidates, and what constitutes clearly better?

I would enter these three, in this order of complexity.

| Candidate | Definition |
|---|---|
| **1. S-15** | The existing hard filter using rule-only reliability estimates. |
| **2. Anchored share model** | Estimate reliabilities from rules alone, hold them fixed when estimating each copying share, then run S-14 with the resulting agreement weights. |
| **3. Joint share model** | The E14 method in Part A, estimating shares and degrees together. |

For candidate 2, retain E14's share update, initialization and numerical conventions. Introduce no additional tuning parameter.

Rules only, ordinary S-14 and the common cutoff remain external competitors. They should be available regardless of which candidate wins.

**What follows from the material.** E14 has earned its place. The toy has also supplied a reason to investigate whether continuous discounting explains its advantage. It has supplied no evidence yet about candidate 2.

**My judgment.** Candidate 2 is the most informative missing candidate. It separates the benefit of gradual discounting from the benefit or danger of allowing agreement to influence the reliability estimates used to discount it.

### My definition of clearly better

On the same 1,000 development pairs, require a more complex candidate to beat every simpler candidate by a convincing amount on **both** measures.

My proposed rule is that the lower one-sided 95% paired confidence bound for the improvement must exceed **0.01 of the corresponding reference performance**, separately for G and Δ, assuming positive reference means.

Use paired differences on the original measurements, accounting for the reference in the comparison.

Select the most complex candidate satisfying those comparisons. If neither qualifies, retain S-15.

The one-percentage-point margin is my judgment about worthwhile complexity. The material does not determine it.

For perspective, A3's reported E14 advantage over S-15 on G would give an approximate lower bound of 0.014 at 1,000 pairs. It would clear my proposed margin on that measure, although fairly narrowly. Δ remains completely open.

**The strongest objection** is that this rule is conservative. A substantial improvement on G with essentially unchanged Δ could be rejected. I accept that cost because the owner's intended scientific claim gives both measures equal standing.

Development selects the candidate. The independent registered comparison supplies the evidence for the claim.

## 5. What else should the owner know?

Two points deserve attention.

**First, the known-copying-pairs column is more informative than its name suggests.**

In A3 it reaches 0.581, while E14 reaches 0.546 and rules only reaches 0.491. The share model recovers about 61% of the observed improvement from rules only to knowing which pairs copy.

That is encouraging. But K14 discards even the independently produced reports of copying pairs. It is not an upper bound on achievable performance. A sufficiently good partial-copying estimator could legitimately surpass it.

**Second, even a successful result under (b) would leave one scientific question unanswered.**

E14 differs from the common cutoff in several respects simultaneously. It uses estimated reliability, continuous weights and joint estimation. Beating the cutoff would establish the added value of the combined method. It would not establish which ingredient produced that value.

My suspicion is that continuous discounting may account for a considerable part of the improvement. That is why I would spend the third candidate slot on the anchored share model.

**My overall conclusion:** the new numbers justify changing the estimator recommendation more than the roadmap. They provide a credible reason to pursue selective agreement, a credible challenger to my original filter, and a stronger reason to retain demanding simple competitors. They have yet to establish that the benefit survives the actual generator or reaches both measures.
