# My assessment of F and the future of Tesaron v0.9

**F is the better estimator proposal, by a considerable margin. I would admit S-16F to v0.9 through one final, prospectively specified selection.** I would retain my transformation as a separate experiment and discard my averaged weight.

## 1. Is F right?

Yes. The formulas are correct under their working assumptions.

Let \(C_f=1\) mean that the class fact is wrong. Conditional on its correctness, the likelihood of a check outcome is

\[
P(z_k\mid C_f=0)=\frac{1+z_k t_i t_j}{2},\qquad
P(z_k\mid C_f=1)=\frac{1-z_k t_i t_j}{2}.
\]

Taking the product across checks and applying Bayes' rule gives exactly your \(\Lambda\) and \(\pi_f\). Conditioning the error of source \(i\) on each possible value of \(C_f\), then averaging with those posterior probabilities, gives your second formula. Counting each fact once in the class update is also correct.

**There is no double use of evidence in that calculation.** The local check legitimately contributes both to the posterior of the class fact and to the conditional error probability of its source. This follows directly from the law of total probability. Removing that check from the posterior would generally give the wrong answer.

The important qualifications are these.

- The product assumes independent report errors conditional on the class fact and current parameters. This is defensible in the original class checks. It fails in the transformed arrangement, where alternative checks share reports. There F remains a useful approximation.
- F assumes separate latent errors for separate class facts. The actual groups of four violate this assumption. F consequently misses information available across entities and can overstate the independent evidence for estimating \(q_c\). It nevertheless captures a genuine dependence within each entity. The direction of the correction is sensible.
- There is no generator leak. The identity of a statement across checks is observable. Neither the group size nor its error mechanism enters the formulas.

The enumeration supports the algebra. It cannot establish the adequacy of the independence assumptions or convergence to the best solution. S-16F as a whole remains a weighted estimation procedure with a heuristic copying adjustment.

## 2. Correction or tuning?

The strongest objection is that the project has repeatedly inspected results, identified a weakness and developed another candidate. A mathematically principled improvement can still be the product of adaptive selection. Each successful improvement makes the eventual confirmation less scientifically surprising. Moreover, S-14 is a legitimate approximation under its published definition. There is no obligation to reopen a version every time a better approximation appears.

That objection deserves considerable weight.

Nevertheless, F changes the representation of an observable object in a way justified independently of performance. It introduces no fitted design constant. Its improvement survives fresh pairs, both measures, both arrangements and both copying conditions. The smallest of the eight reported gains is 0.080 of the reference.

**I would change my earlier recommendation and admit F.** The evidence warrants one final amendment before registration. Publish the development history, freeze the selection now and prohibit another candidate round for v0.9.

## 3. What happened to S-16?

The fresh result materially weakens the case for the existing version. The original excess over half fell from roughly six percentage points to less than two. The fresh \(t\) values of 1.1 and 0.9 would fail even the development threshold for proceeding to registration.

Selection optimism is plausible. Ordinary sampling variation is also plausible. These figures alone cannot establish how much each contributed.

I would withdraw the 99% expectation immediately. The reported pooled forecast of 94.4% includes the selection data and inherits their optimism. The fresh-only forecast of 37.5% is more relevant to an independent prediction, although itself uncertain. Neither establishes the actual probability of passage.

The original confirmatory test can remain statistically valid on untouched data. Its anticipated success has become substantially less certain.

## 4. What the transformation established

Both of my stopping conditions survived. S-16 improved by 0.066/0.067 with copying and retained a positive advantage over S-14R.

This is good evidence that protected rule checks are unnecessary for good performance **under this particular intervention**. But the transformation also produces additional comparisons. S-16 improves even more without copying, by approximately 0.107/0.110. The copying penalty actually grows in the transformed arrangement.

Thus useful additional evidence can outweigh the damage from dependence. The experiment does not establish that the damage is small. It also leaves B unchanged and says little about systematic rule errors, chains or shared providers.

## 5. What must change if F enters

I would require the following before registration.

- **Selection.** Freeze the proposed 1,000 fresh pairs, paired 1% margin tests on both measures and fallback to S-16. Apply the existing claim-entry thresholds to the selected estimator on these new pairs. A fallback must also qualify.
- **Definition.** Apply F in both the rounded rule anchor and the final iteration. Specify fact identity, simultaneous updates, numerical evaluation of log odds and sigmoid, stopping, rounding and treatment of facts without checks.
- **Comparators.** Preserve the historical comparisons, but add S-14RF and S-14F prominently. Otherwise improvements attributable to F can be presented misleadingly as benefits of copying mitigation. With copying, S-14RF alone already achieves 0.581/0.575.
- **Independent computation and gate.** Independently derive the fact likelihood using direct products and conditional enumeration on small examples. Verify intermediate posteriors, anchor degrees, weights and final results. Include single-check equivalence to S-14, conflicting evidence, extreme probabilities and convergence-limit cases.
- **Diagnostics.** Repeat the equal-reliability Δ experiment for S-16F. Report convergence, degrees below half and sensitivity to initialization. Recheck membership bounds separately for transformed worlds, where reports can enter multiple checks.

One further risk deserves attention. A mistaken early source estimate can make a correct class fact appear wrong, which then reinforces the source estimate. The shared latent variable increases the reach of such feedback. The fixed start makes the procedure reproducible, but does not ensure a unique solution.

## 6. Which solution is better?

Yours is substantially better at extracting information from the available evidence. I concentrated on uncertainty in the copying weight and missed the more consequential structural approximation. My averaged weight failed its own selection rule. AF's small additional gains provide insufficient reason to revive it.

Mine is better at testing the scientific interpretation of the result. The matched transformation preserves important quantities and exposes a distinction your original toy comparisons could not resolve. Your conclusion that copying inside rules causes no problem is too strong. So is dismissing point 6 on the strength of ratios near one. Those measurements establish small observed differences, while the reference's theoretical limitation remains.

The most revealing result is that F improves the rules-only estimator almost as much as S-16. Tesaron has discovered something important about reasoning from repeated statements. The contribution specifically attributable to copying mitigation is considerably smaller.

**My advice to the owner is to give S-16F one final frozen selection for v0.9, retire the 99% forecast, publish the matched experiment alongside it and make dependence inside rules the central question of v0.10.**
