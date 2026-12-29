# My proposal for Tesaron v0.9

**Finish v0.9 with S-16 and the existing claim. Then change the worlds before investing substantially in another estimator.** My first priority is to discover how much the protected rule checks matter. My second is to recover the information that S-16 discards when independent sources agree.

The distinction matters because a better estimator in the present generator could leave the most important scientific question unanswered.

## 1. First choice — Move the copies into the rules

**When:** Development experiment beside v0.9. If informative, the main design of v0.10.

I propose a matched transformation of the existing worlds. It preserves the sources, reliabilities, report counts, copying decisions, individual report correctness and the number of common atoms. It changes where those common atoms occur.

### Construction

Start with a generated v0.9 world. Call the matched partner of source \(s\) its partner.

Select exactly 20 existing premise reports per source as follows.

- **12 from R.** Consider every unordered triple of sources belonging to three different matched pairs. The schedule contains three arrangements for this triple, one for each possible head reporter. Put the three sources in cyclic order by source ID. In each arrangement select the premise reporter immediately following the head reporter in that order. Each source is selected once per such triple, hence \(\binom32 2^2=12\) times.
- **8 from C.** For each source, among its `r0` reports whose `r1` reporter is not its partner, select four uniformly in each active group. Six are available per group.

Each matched pair now has 40 selected premises between its members. Match them bijectively, by an independent shuffle, to its 40 common E topics.

For each match, suppose \(s\) supplied the selected premise and \(t\) is its partner.

1. Move the two E reports of \(s,t\) onto the selected premise atom.
2. Move the displaced premise report of \(s\) onto the vacated E atom as a singleton.
3. Preserve each report's correctness bit when moving it. Its new sign is the new atom's truth XOR its old error bit.

Do this after the copying decisions. The transformation belongs entirely to the generator. The learner receives the ordinary reports.

Every common atom now participates in a rule. The two alternative reports produce two rule checks under the existing definition. No rule check contains the same source twice.

**What follows exactly:** Each source retains its realized accuracy, \(n_s\), \(r_s\) and \(\rho_s\). Each pair retains \(m,h\), including every copied agreement. For a fixed degree vector, G is identical before and after the transformation. S-14R now receives evidence affected by copying.

This last property makes the experiment particularly useful. We can change the vulnerability of the anchor without changing the underlying source-ranking problem.

### What I expect

The toy already gives a reason for restraint. Its S-16 result rises from 0.541 to 0.563 when copies enter rules. Protected checks might be less important than they appear.

My suspicion is that duplicated checks introduce two opposing effects. They repeat evidence, including mistakes, but they also let other sources and rules provide information about a common atom. Which dominates is an empirical question.

**Cost:** One generator transformation and tests of its invariants. The existing estimators need no conceptual change. For the first experiment, transform A only and retain the original B. This isolates learning and avoids changes to scoring. For a subsequent full study, transform both worlds and recompute closure and eligibility from the resulting reports. The existing special counting formulas for B would need revision.

This addresses point 1 directly and point 3 through prospective testing under a substantially changed design. It leaves groups and chains open.

## 2. Second choice — Average over the possibility of independence

**When:** A candidate for v0.10, subject to fresh development selection. Keep it out of the v0.9 verdict.

S-16 estimates one copying share from noisy observations and acts on that estimate. I would retain its anchor and final iteration but replace its weight with an average over possible numbers of copied reports.

Give independence prior probability \(1/2\). Give the remaining probability to a copying share uniformly distributed on \([0,1]\). These are fixed modeling choices.

For a source pair, compute \(a,m,h\) exactly as for S-16. For \(j=0,\ldots,h\), define

\[
u_j=\binom hj a^{h-j}
\left[
\mathbf 1_{\{j=0\}}+
\frac{1}{(m+1)\binom mj}
\right].
\]

For \(h>0\), use the agreement weight

\[
\boxed{
v=1-\frac{\sum_{j=0}^{h}j u_j}
              {h\sum_{j=0}^{h}u_j}
}
\]

Disagreements and rule checks retain weight 1. Otherwise use S-16 unchanged.

The formula follows by integrating the likelihood of exactly \(j\) copying decisions over the uniform copying share. The \(u_j\) are proportional to the posterior probabilities of those counts, conditional on treating the anchor as correct.

The intended benefit is that a modest excess of agreement can leave substantial probability on independence. Strong evidence can still justify a large discount. The computation requires at most 41 terms per pair in v0.9.

**Important limitation:** Almost every agreement will technically receive some discount. The relevant diagnostic becomes the *amount* of independent agreement lost and the resulting G and Δ, rather than the fraction receiving any discount.

**Conjecture:** This could improve the compromise between copying and independence. Part C gives some reason to pursue that compromise. Correctly informed weights reach approximately 0.65, leaving considerable room above S-16. It does not establish that my estimator can recover that room.

The prior also resembles the current generator. This proposal addresses points 4 and 5, while retaining much of point 2.

## 3. One development experiment and my stopping numbers

Write the following decision rule before generating **500 fresh development pairs**. Use a separate development namespace.

For each pair evaluate four conditions, always using its original corresponding B.

| A arrangement | Copying |
|---|---|
| Original | On |
| Original | Off |
| Transformed | On |
| Transformed | Off |

Compute S-14R, S-14, S-16 and the proposed estimator. Use both G and Δ, paired differences, and the corresponding reference mean for each ratio.

**Decision about the new estimator.** For each measure, calculate the candidate's improvement over S-16 in units of the reference mean. Require all of the following, separately in both arrangements.

- With copying, improvement greater than −0.01.
- Without copying, improvement greater than +0.01.

Use the observed means as development screening criteria, with paired intervals reported alongside them. **One failed requirement eliminates the candidate.** No adjustment of the prior or second attempt on these pairs.

**Decision about the next study.** If S-16 loses at least 0.05 of the reference in either measure when A is transformed with copying, I would abandon the working assumption that protected checks are a minor convenience. If its incremental gain over S-14R becomes zero or negative in either measure, I would abandon S-16 as the presumptive lead estimator for that extension.

A negative result remains worth publishing. These are engineering decisions for subsequent work, without confirmatory significance claims.

## 4. Assessment of all seven points

| Point | Real? | Importance for the stated v0.9 claim | Best answer |
|---|---|---|---|
| 1. Protected checks | Yes | Low for validity, very high for generalization | Matched transformation above |
| 2. Copying model tailored to S-16 | Yes | Low internally, high externally | Test different dependence structures subsequently. Accept the present scope |
| 3. Expected result and selection | Yes | Low for a genuinely fresh confirmation, moderate for scientific novelty | Finish the independent confirmation. Make the next experiment a transfer test |
| 4. Honest agreement discounted | Yes | Moderate. Important for practical estimator choice | Test averaging over independence. Publish the no-copy cost |
| 5. Rules already reach half | Yes | High for interpreting the contribution of agreement | Give the paired S-16 minus S-14R results prominence alongside the main result |
| 6. Reference suboptimal for D | Yes | Low for the defined comparison | Retain the reference and describe it as performance under the fixed scoring rule |
| 7. Real application open | Yes | None internally, decisive for application | Later study with independently adjudicated evaluation claims and naturally occurring dependence |

For point 2, there is also a fundamental identification limit. A hidden provider can generate a report with the original's reliability and supply it to both sources on the copying trials. This produces the same joint report distribution as the present copying mechanism. No estimator using these observations can generally distinguish those explanations. Learning useful degrees under dependence is a more defensible objective than identifying its cause.

For point 6, consider an R derivation contradicting its head report. Write \(b=r_i r_j+(1-r_i)(1-r_j)\). Under independent errors, its conditional probability of being correct is

\[
\frac{b(1-r_h)}{b(1-r_h)+(1-b)r_h}.
\]

The head's reliability matters, although the current minimum-premise score ignores it. I would leave this separate scoring question for a later version.

## 5. Published work

**Confident recollection**

- Dawid and Skene (1979), *Maximum Likelihood Estimation of Observer Error-Rates Using the EM Algorithm*. Foundational estimation of observer reliability without directly observed truth.
- Dong, Berti-Équille and Srivastava (2009), *Integrating Conflicting Data: The Role of Source Dependence*. Directly relevant to copying, correlated answers and truth discovery.
- Bach, He, Ratner and Ré (2017), *Learning the Structure of Generative Models without Labeled Data*. Relevant to learning dependencies among weak supervision sources.
- Cawley and Talbot (2010), *On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation*. Relevant to separating estimator selection from performance assessment.

I also recall the truth-discovery literature on source groups and common errors, particularly work by Pochampally and colleagues on correlations between sources. I would verify the bibliographic details before citing it formally.

These are conceptual precedents. I do not know a published result establishing the proposed estimator's performance in Tesaron.

## 6. Strongest objection to my proposal

The transformed world increases the number of rule checks while making those checks dependent. It may accidentally make learning easier by giving the estimator more useful comparisons. A successful result would establish robustness to this particular intervention, while leaving open what happens when the rules themselves generate systematically misleading evidence.

That is why I rank the inexpensive matched experiment first. It can establish whether the most conspicuous protection deserves a larger investigation.

**If the owner has patience for only one additional piece of work, I would spend it on that experiment.** The existing v0.9 design already answers its narrow question. The greater uncertainty concerns which features of its world make the answer possible.
