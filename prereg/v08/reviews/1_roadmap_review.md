**Recommendation**

Keep the worlds of v0.7 and change the estimator. Keep the threshold of one half.  
Make the plain share of held checks the baseline that a more considered estimator must beat.  
I would test an estimator that gives each checked report one vote, divided among its checks.  
Make superiority to the baseline and attainment of the original threshold one joint claim.  
Use fresh pairs, N = 1,000, and the protections of v0.7.  
Leave copying and correlated errors entirely to the next version.  
The scientific opportunity is to establish whether the way evidence is counted matters.  
A successful repetition of the exploratory 0.61 alone would be useful, but less interesting.

## 1. Is the diagnosis sound?

**What follows from the material.** Part A is a good exploratory diagnosis, with three qualifications.

- **A1** gives a plausible quantitative account of the observed G. The agreement between 0.48 and 0.481 is impressive, although the model was constructed from the observations it explains. The proximity of 0.0495 to 0.0479 does not establish binomial sampling as the source of the residual variation. Implication events share evidence.
- **A2** establishes that implication discriminates between right and wrong reports. The figure of 62% is potentially misleading. About 77% of all reports are right. Among blamed reports the proportion wrong rises from 23% to 38%, and among unblamed reports it falls to 13%. Blame contains considerable information.
- **A3** gives credible grounds for selecting a different estimator for a fresh experiment. The paired differences are particularly helpful. It does not establish superiority of likelihood over the share of held checks. Nor is accuracy in A a mathematical ceiling.

**My suspicion.** The first alternative explanation I would investigate is **unequal opportunity to be implicated**.

S-12 gives the same credit to a report that survives several checks and one that cannot be checked at all. This can introduce noise unrelated to reliability.

Using the 20 published tables, I would calculate for each source the number of reports participating in at least one check, the fraction implicated among those reports, and the fraction of reports unchecked. I would examine their contributions to the within-world residuals of A1 and recompute G and Δ with the untested reports excluded from S-12's denominator, checking first whether any implicated reports fall outside the stated checks.

If this recovers most of the improvement, A3 has discovered an important denominator problem. The case for changing the treatment of blame becomes weaker.

## 2. The one main question

**Can an estimator giving equal total weight to each checked report outperform simple check counting in both G and Δ on fresh worlds, while attaining at least half of the corresponding gains from true reliabilities?**

**What follows from the design.** For an XOR check with independent report errors and correct underlying rules,

\[
P(\text{holds})=\frac{1+\prod_j(2r_j-1)}{2}.
\]

For a source appearing once, the derivative with respect to its reliability is

\[
\frac{\partial P(\text{holds})}{\partial r_s}
=\prod_{j\ne s}(2r_j-1).
\]

This is positive when all its partners are better than chance. A noisy class fact requires the corresponding qualification concerning its accuracy and dependence.

Consequently, a positive association between check success and reliability is expected. The design supplies much of that result in advance. It supplies neither the finite-sample share of the oracle gain nor the ordering of competing estimators.

Indeed, if every checked report participates in exactly one check, equal weighting by report and by report participation coincide.

**My judgement.** A competent sceptic should expect simple counting to work reasonably well after reading A3. I would be surprised by a reproducible improvement over it in both measures from correcting for repeated use of reports. That is a genuine question about the treatment of evidence, with a credible possibility of a negative answer.

## 3. The decisions in Part B

These are my recommendations. The assumptions in the second column are substantive bets, and the last column gives my strongest objection to each.

| Decision | Assumption | What breaks if false | Strongest objection |
|---|---|---|---|
| **B1. Count held checks.** | Compatibility carries information under the error model. | Sources can gain standing by sharing errors or systematically agreeing on falsehoods. | The project may quietly turn a principle about consistency into a theory of truth without adequate justification. |
| **B2. Keep one half.** | The original threshold remains a meaningful standard of performance. | A passing result could be scientifically modest, especially after A3. | The exploratory estimate already exceeds half sufficiently that the threshold alone looks undemanding. |
| **B3. Neither proposed option. Defer copying entirely.** | Establishing how to count evidence under independence is worthwhile on its own. | A further version may be needed to discover that the winning estimator fails under the first realistic departure from independence. | Copying attacks the very assumption that justifies counting agreement. Deferring it postpones the hardest problem. |
| **B4. Keep the worlds, measures, N and procedure, with fresh seeds.** | The existing design contains enough variation in check reuse to distinguish estimators. | The comparison may be nearly vacuous, even with 1,000 pairs. | Another version on the same artificial family increases the danger of designing specifically for that family. |

Two qualifications matter.

First, **“Consistency is not truth” survives B1.** Compatibility is an observation whose evidential value depends on assumptions about the production of reports. A check can hold through two errors.

Second, the case for retaining half depends on adding the simple comparator. Raising the threshold to 0.60 after seeing 0.61 would give the new number an uncomfortable dependence on the exploratory result.

## 4. The estimator I would fix

### Mean check success by report

**Inputs.** Exactly the information available to S-12. Use the same admission rule for observed class facts. Use no validation reports, learned degrees, truth labels or reliabilities.

**Checks.** Enumerate once each of the following.

1. An unordered pair of distinct reports on the same atom.
2. A selection of reported literals filling the positions of one grounded XOR constraint. An admitted class fact may fill its class position.

Distinguish reports by row identity. Enumerate all qualifying selections, including those involving multiple reports from one source. Use no derived literals. Count an admitted class fact once per qualifying selection, without creating a source for it.

A check has value \(h_c=1\) if its statements are compatible and \(0\) otherwise.

**Reports.** For every report \(i\), let \(C_i\) be the set of checks containing it. If \(C_i\) is nonempty, give the report the score

\[
u_i=\frac{\sum_{c\in C_i}h_c}{|C_i|}.
\]

An unchecked report contributes nothing.

**Sources.** Let \(I_s\) be the checked reports of source \(s\), and \(m_s=|I_s|\). Set

\[
\boxed{d_s=\frac{1+\sum_{i\in I_s}u_i}{m_s+2}}.
\]

Use exact fractions up to the existing membership interface.

**Example.** A source has three reports. The first passes two of three checks, the second fails its only check, and the third is unchecked. Its degree is

\[
(1+2/3+0)/(2+2)=5/12.
\]

**Interpretation.** Every checked report has total weight one. A source with few checked reports is pulled toward \(1/2\); a source with none receives \(1/2\). Several checks sharing a report divide its contribution. A shared class fact can still affect many reports.

The degree is a smoothed compatibility score in \((0,1)\). It is not an estimate of the probability that a report is true.

**My reservation.** Equal weight per report is a hypothesis. Several checks against different partners may genuinely tell us more about a report than a single check. This estimator deliberately sacrifices some of that information. It also leaves dependence through shared partners and class facts unresolved.

That is why the comparison below is essential.

## 5. The indispensable baseline

**The plain smoothed share of held checks from A3.**

\[
b_s=\frac{1+H_s}{2+T_s},
\]

where \(T_s\) counts distinct checks involving source \(s\), once each, and \(H_s\) counts those that hold. Both estimators must use the same check enumeration.

**What follows from the material.** This is already a strong, understandable, label-free competitor. Its exploratory performance approaches that of composite likelihood.

There is also a conceptual identity worth making explicit. With \(F_s\) failed checks,

\[
b_s=1-\frac{1+F_s}{2+T_s}.
\]

The held-check estimator is exactly a smoothed violation rate subtracted from one. Consequently, A3 cannot establish that rewarding agreement is itself the innovation. Opportunity, multiplicity and the unit of counting have changed together.

**My judgement.** S-12 remains the historical comparator. The plain share is the scientific comparator. Beating S-12 alone would leave the simplest explanation of the improvement standing.

For the main verdict I would require all four paired mean differences to pass the existing one-sided testing approach:

\[
G(d)-\tfrac12G(r),\quad
\Delta(d)-\tfrac12\Delta(r),\quad
G(d)-G(b),\quad
\Delta(d)-\Delta(b).
\]

This is one conjunctive claim. Requiring all four to pass at 0.04 controls its nominal size at 0.04 without dividing the level by four. Report the magnitudes and intervals regardless of the verdict.

## 6. The smallest publishable v0.8

**What the existing work makes possible.** One fresh experiment with four sets of degrees is sufficient.

| Degrees | Purpose |
|---|---|
| True reliabilities | Original reference |
| S-12 | Historical comparison |
| Plain share of held checks | Simple baseline |
| Mean check success by report | Candidate |

Keep the existing freeze, gate, repetition and independent recomputation. Retain the separate OR and D contributions descriptively. Specify the class-fit summation order that was left ambiguous in v0.7.

**What I would leave out.** Composite likelihood, iterative blame allocation, larger worlds, more reports, copying, additional threshold claims, a repetition of K, and any new application domain.

The most useful negative result would be that plain counting reaches the original standard while the proposed weighting adds no demonstrated advantage. That would give the owner a reason to adopt a simpler estimator and resist additional machinery. Failure to demonstrate superiority would still leave the size of any possible advantage to the intervals.

If the published tables show almost no repeated use of reports, I would simplify further before freezing anything. Make the plain share the sole candidate, compare it with S-12 corrected for check opportunity, and retain the original threshold. The proposed weighting comparison would then have too little substance.

## 7. Before real data

**What follows from v0.7.** The project has demonstrated an ability to measure transfer under a known synthetic production process. The rules, class prototypes, noise scale and persistence of source reliability are unusually favourable. None of these advantages is assured in an application.

**My proposed conditions for proceeding** are these.

- The selected estimator has a demonstrated advantage over a credible simple alternative, or the project has explicitly adopted the simple alternative on the strength of the comparison.
- A subsequent synthetic experiment has established what happens under copying or shared errors, including whether confidently wrong sources can acquire high degrees.
- The intended application has identifiable sources, independently assessable outcomes, enough repeated checks, and a defensible separation between learning and evaluation.
- The rules and class observations can be obtained without using the outcomes being predicted.
- The owner can state what the degree means when the independence assumption fails, and when its use should be withheld.

I would not require victory in every synthetic setting. A well-established boundary of failure can justify a carefully bounded real-data experiment. An unknown boundary is much more troublesome.

## Five risks, most serious first

| Risk | Cheapest early indication |
|---|---|
| **1. Agreement rewards common falsehoods.** | Work through a hand example with two copying sources and one independent correct source. |
| **2. The proposed comparison has little substance.** | Tabulate checks per report and the frequency of multiple reports from one source within a check in the 20 published worlds. |
| **3. The apparent improvement comes mainly from opportunity normalization.** | Recompute the restricted-denominator S-12 comparison in answer 1. |
| **4. A better G produces little independent improvement in reasoning about derived claims.** | Separate the OR and D contributions to the paired Δ difference, as v0.7 already did for C4. |
| **5. The exploratory advantage is overstated by reuse of 20 pairs.** | Inspect the individual paired differences and how much their mean changes when each pair is omitted. |

My central judgement is that **v0.8 should settle how Tesaron counts evidence under its present assumptions**. The following version should challenge those assumptions. Combining both would make a successful result harder to interpret and a failed result considerably harder to diagnose.
