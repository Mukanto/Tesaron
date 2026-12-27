I do not independently recognise Tesaron. This review relies exclusively on the material you supplied.

**My verdict is that the central experimental idea is sound, but the plan is not ready for adoption.** The transfer design is a substantial improvement over evaluating learned degrees in the world that produced them. The main defects concern what the generator guarantees, what the statistical decisions establish, and whether the null simulations actually validate those decisions.

I distinguish **deductions** from the supplied definitions from **risks** that depend on implementation choices still to be made. All examples below are analytical or hypothetical. I have run nothing.

# Findings

## F01 — Blocking — §2, §4 — Reporting structure can encode reliability despite satisfying the stated independence requirement

**Mechanism.** Independence of the decision to report each individual fact does not imply independence of the complete reporting pattern. S-12 explicitly uses that pattern through \(n_s\).

**Worked example.** Suppose four sources have reliability 0.9 and four have reliability 0.6. Each source has five potential reporting opportunities.

- The more reliable sources always report exactly two randomly selected facts.
- The less reliable sources report one randomly selected fact with probability 0.75 and all five with probability 0.25.

For every individual opportunity, both types report with probability 0.4. Generate errors independently after selecting opportunities. Redraw everything independently in B, conditional on reliability.

With \(c_s=0\), S-12 assigns degrees of \(3/4\) to the better sources and either \(2/3\) or \(6/7\) to the others.

The better source wins a cross-type comparison with probability 0.75. Consequently,

\[
E[G]=\frac{16}{28}(0.75-0.25)(0.9-0.6)
\approx 0.086.
\]

The count-only estimator has learned something predictive without inspecting any reported polarity.

**Consequence.** The literal per-fact requirement permits a generator-induced shortcut. N3 might detect this particular example, but one selected structural estimator cannot establish the absence of all such shortcuts.

**Smallest repair.** Require independence between the **entire joint reporting-opportunity structure** and the reliability vector. This includes counts, topic assignments, overlaps, and source-specific roles. Generate that structure before generating report correctness. Specify and audit this construction directly.

*Status: The counterexample follows from a literal reading. Whether the intended generator would permit it remains unknown.*

## F02 — Blocking — §3 — K can determine the main verdict

**Mechanism.** The proposed Holm procedure contradicts the sentence saying K's outcome does not affect the main verdict.

**Worked example.** Suppose C2 passes and C4 has an unadjusted one-sided \(p=0.040\).

| K's p-value | Holm result for C4 | Main claim |
|---:|---|---|
| 0.010 | Pass | Supported |
| 0.200 | Fail | Unsupported |

In the first case, K clears 0.025 and C4 is compared with 0.05. In the second, C4 is tested first against 0.025.

**Consequence.** Identical evidence for the main claim produces different verdicts solely because of evidence for the separate claim. Moreover, K cannot receive a confirmatory verdict when C2 fails, despite being described as separate.

**Smallest repair.** If both claims belong to one family, allocate fixed error budgets, for example 0.04 to the main claim and 0.01 to K. Test both C2 and C4 at 0.04, requiring both to pass. This is an intersection-union test of the main claim. Test K independently at 0.01.

Alternatively, keep the existing procedure and explicitly accept its dependence. I prefer fixed budgets.

*Status: Deduction.*

## F03 — Blocking — §4 — The null gate can pass even when C4's statistical test is completely broken

**Mechanism.** The plan does not distinguish the rejection probability of the individual statistical test from the probability of receiving a positive verdict through the complete decision procedure.

**Worked example.** Imagine an implementation error that makes C4's p-value identically zero. Under N1, suppose C2 correctly rejects 5% of the time.

If C4 is counted as passing only when it receives a confirmatory verdict, its false-pass rate is approximately 5%. With sufficiently many simulations, the Wilson upper bound will clear 0.10.

The gate accepts a C4 implementation that always rejects whenever allowed to run.

The same masking problem applies to K.

**Consequence.** N1–N3 can give reassuring results without validating the downstream tests. A similar problem arises if the gate tests only complete nulls, while the real danger is a true C2 effect accompanied by a null C4 or K effect.

**Smallest repair.** In every simulated experiment, calculate and record all raw p-values regardless of gatekeeping. Separately evaluate:

1. Each test's unconditional rejection rate under its own null.
2. The complete procedure's false-verdict rate.
3. At least one partial-null configuration where C2 has real power and the downstream claim is null.

Specify precisely which of these quantities must clear the gate.

*Status: Deduction from an unresolved definition.*

## F04 — Blocking — §§3–4, 9 — The proposed K null does not establish zero expected contribution

**Mechanism.** Rules unrelated to the world can change S-12's conflict attribution systematically. Irrelevance of rule content does not imply \(E[G_{\rm rules}-G_{\rm no\ rules}]=0\).

**Worked example.** Consider three reports:

- Source A reports \(+x\).
- Source B reports \(-x\).
- Source C reports \(+z\).

Without rules, removing either report about \(x\) eliminates its conflict. Both A and B are implicated.

Now add \(z\rightarrow x\). Removing A's report leaves \(+x\) derivable, so A is no longer implicated. B remains implicated.

With one report each, A's degree changes from \(1/3\) to \(2/3\), while B's remains \(1/3\).

The added rule can protect a correct or incorrect source. Its effect depends on the prevalence of the relevant polarities, the accuracy of reports, and the structure of derivations. Randomly generating such rules does not supply the symmetry needed for a zero expectation.

**Consequence.** A failed calibration exercise might reflect a genuine effect of the replacement rules. Conversely, systematically harmful replacement rules can make a one-sided false-positive check artificially easy.

**Smallest repair.** Use a null with a mathematical justification for zero expected contrast. I give one below. Retain unrelated rules only as a descriptive stress test if desired.

*Status: The failure of the proposed justification is a deduction. The direction of the actual bias is unknown.*

## F05 — Major — §§1, 3 — C4 can improve while the ranking of all claims deteriorates

**Mechanism.** The equal-weight mean of within-component AUCs excludes every comparison between components. It also assigns a small component the same weight as a large one.

**Worked example.** Consider the following possible score configuration in B.

| Component | True claims | False claims | Scores |
|---|---:|---:|---|
| OC | 11 | 1 | All 0.8 |
| D | 1 | 1 | All 0.8 |
| OR, source H | 3 | 2 | 0.9 |
| OR, seven other sources combined | 7 | 7 | 0.6 |

Each of the seven other sources supplies one true and one false OR claim. Assume these direct claims have no stronger alternative derivations.

Randomly redistribute the one high degree and seven low degrees. The expected OR AUC is 0.5 by symmetry. Its learned-assignment AUC is

\[
0.5+\frac12\left(\frac3{10}-\frac2{9}\right)
\approx 0.539.
\]

C4 therefore improves by approximately 0.013.

Now count the change in correctly ordered true–false pairs across the entire population.

- Within OR, the gain is 3.5 pairs.
- High-scoring true OR claims beat the two false non-OR claims, gaining another 3.5 pairs relative to random assignment.
- High-scoring false OR claims beat twelve true non-OR claims, losing 10.5 pairs relative to random assignment.

The net change is **−3.5 pairs**. Pooled AUC decreases.

This example also gives positive G, since H's accuracy is 0.6 and the others' accuracy is 0.5.

**Consequence.** Both main tests can favor learning while the ordinary pooled ranking gets worse. The unqualified printed phrase “ranked the claims better” is too broad.

**Smallest repair.** Keep the chosen metric if it represents the author's intended notion of ranking. Name it in the claim and printed verdict. Report pooled AUC and all three component contrasts descriptively.

*Status: Deduction from the metric. The example is a possible score configuration, not a prediction about its frequency.*

## F06 — Major — §3 — Eligibility silently changes the population of the claim

**Mechanism.** Requiring at least one correct and one incorrect claim in every B component selects worlds using their realized truth and error outcomes. Degree-independent eligibility ensures fair arm comparisons within a selected world, but does not make the selected worlds representative.

**Worked example.** Suppose half the generated worlds contain no incorrect D claims. They are ineligible. Their mean G is −0.04. The eligible half has mean G of +0.03.

Across all generated worlds, mean G is −0.005. Across eligible worlds, it is +0.03.

Both are legitimate population quantities. They answer different questions.

**Consequence.** C2 may pass or fail because of a restriction imposed solely to calculate C4. If fresh B worlds are drawn until one qualifies while retaining A, the resulting population also differs from one obtained by rejecting complete pairs.

**Smallest repair.** Choose the target population explicitly. My preference is C2 and K on all valid pairs, with C4 on eligible pairs. A simpler defensible alternative is a common eligible-pair population for all three tests, with complete-pair rejection, eligibility rates reported, and the restriction included in every verdict.

*Status: The change of target population is certain. Its size and direction are unknown.*

## F07 — Major — §§1, 3, 8 — K measures an estimator intervention, but §8 attributes a stronger interpretation to it

**Mechanism.** Removing rules changes more than the availability of logically informative constraints. It changes redundancy, which reports are uniquely responsible for conflicts, and therefore the distribution of S-12 degrees.

**Worked example.** Return to F04. Let \(x\) and \(z\) both be false in the world. The rule \(z\rightarrow x\) is valid. A and C are inaccurate, and B is accurate.

The rule protects A's incorrect report because C supplies an alternative derivation. The correct source B remains implicated.

Even a valid rule can therefore protect an incorrect source through another incorrect report.

**Consequence.** A positive K establishes the net predictive benefit of enabling the specified rules in S-12 under this generator. It does not establish a general principle that consistency with rules indicates reliability. The sentence in §8 saying that only K tests that principle grants K too much interpretive authority.

There is also a decision issue. A positive K could mean that G improves from −0.10 to −0.02. This is an improvement, even though the resulting estimator still orders sources in the wrong direction.

**Smallest repair.** Define K as an ablation of S-12 and print its two absolute G means alongside the difference. Delete the suggestion that K establishes the broader consistency principle.

*Status: Deduction.*

## F08 — Major — §§2–3 — The amount of learnable information is essentially unspecified

**Mechanism.** S-12 has large structurally uninformative regimes. Ordinary report overlap is insufficient to characterize them.

**Worked example.** Suppose every reported atom is covered by exactly two sources, all sources have equal report counts, and rules introduce no relevant conflicts.

When the sources agree, neither report is implicated. When they disagree, both reports are implicated. If the same pairs of sources always report together, both members of each pair receive identical degrees regardless of their reliability difference.

At the other extreme, suppose eight sources report one atom, six positively and two negatively. Neither polarity has supply count one. No individual report can be implicated through that conflict.

Thus extensive coverage can coexist with almost no discriminatory information.

**Consequence.** A failed C2 or K could principally diagnose an uninformative experimental environment. A successful result could depend heavily on a narrow choice of overlap multiplicity. The current generator requirements leave enormous freedom to select such environments.

**Smallest repair.** Before generating development results, specify the opportunity process and a small set of truth-free information diagnostics:

- Distribution of reporters per atom.
- Fraction of reports with unique polarity supply.
- Numbers of direct and rule-dependent conflicts.
- Fraction of tied source pairs under each estimator.
- Number of source pairs for which adding rules changes the ordering.

Freeze the main generator parameters using declared structural criteria. Report these diagnostics even on a failed run.

*Status: The degeneracies follow from S-12. Their prevalence in the proposed generator is unknown.*

## F09 — Major — §§2–3 — The treatment of missing sources and the sampling of reliabilities leave G's target incompletely defined

**Mechanism.** Missing B sources contribute zero to G. Sources missing in A receive a degree of \(1/2\). These are consequential and asymmetric choices. The plan also does not explicitly state whether a fresh reliability vector is drawn independently for every pair.

**Worked example.** Suppose all source comparisons with observed B accuracy are perfectly ordered, and their mean accuracy gap is 0.20.

- With eight observed B sources, G is 0.20.
- With four observed B sources, G is \(6/28 \times 0.20\approx0.043\).

Predictive ordering among observed sources is unchanged. The endpoint changes by almost a factor of five.

Separately, drawing eight reliabilities once and reusing them for 200 pairs estimates performance conditional on those eight reliabilities. Drawing 200 independent vectors estimates performance over a population of source sets.

**Consequence.** The magnitude used in power calculations combines coverage and discrimination. The generalization target and the justification for treating pairs as independent remain ambiguous.

**Smallest repair.** Draw a fresh, exchangeable reliability vector for each independent pair. State its distribution, rounding, and assignment to source identifiers. Either guarantee coverage in both worlds by construction or explicitly define G as coverage-weighted discrimination and report the observed-pair version alongside it.

*Status: Deduction about the metric. The sampling choice remains open.*

## F10 — Major — §§3–4 — The statistical and permutation procedures are insufficiently specified

**Mechanism.** Only C2 explicitly names its statistical test. C4 and K give expected-value hypotheses without fully defining their tests. Sixteen random assignments also introduce additional sampling variability.

**Worked example.** Suppose the true difference between learned and permutation-average performance is 0.002, and the within-world standard deviation across assignments is 0.04.

The standard deviation contributed by estimating the permutation mean with 16 independent assignments is

\[
0.04/\sqrt{16}=0.01.
\]

That is five times the expected effect per world. It need not bias the estimate, but it can materially increase the required number of worlds.

Another possible case is K producing an identically zero difference across all pairs. The ordinary t-statistic is then undefined.

**Consequence.** Different reasonable implementations can deliver different power, missing-value behavior, and occasionally different verdicts. Sixteen shuffles have no demonstrated adequacy yet.

**Smallest repair.** Specify one-sided paired-difference tests at the world-pair level for C4 and K, including deterministic handling of all-zero and other zero-variance samples. Define the permutation distribution as uniform over assignments of the eight indexed degrees, including the identity. Use development variance estimates to choose the number of shuffles.

Eight sources give only \(8!=40{,}320\) assignments. Exact enumeration is a useful development reference on a few inexpensive worlds, subject to runtime.

*Status: Missing specifications are certain. The numerical example illustrates a possible variance regime.*

## F11 — Major — §§4, 6, 10 — The validation schedule has a circular dependency

**Mechanism.** The null gate requires the complete implementation and a predetermined experimental N. The work order puts that gate before the power calculation and before implementation of result-affecting code.

**Worked example.** Suppose the gate is validated with 50 pairs per simulated experiment. The subsequent power calculation selects 263 pairs. A rare-event distribution of K differences may have substantially different t-test behavior at those two sample sizes.

Moreover, if the final implementation adds an eligibility filter after the gate, the gate has validated a different experiment.

**Consequence.** The proposed sequence either cannot be followed literally or requires repeated expensive validation. A substantial amount of work could be performed twice.

**Smallest repair.** Reorder the work:

1. Specify the generator, estimands, and decision procedure.
2. Implement the complete experimental pipeline.
3. Conduct truth-restricted development, runtime measurement, and variance estimation.
4. Choose N and the permutation count.
5. Run the null gate through the candidate final pipeline at the intended N.
6. Resolve any permitted redesign, repeat affected validation, then freeze.

Preserve the v0.6 prerequisite before substantive v0.7 development.

*Status: Deduction.*

## F12 — Minor — §§4, 6 — The proposed gate risks consuming most of the research budget while tolerating considerable miscalibration

**Mechanism.** A one-sided 95% Wilson upper bound of 0.10 is a coarse screen for a nominal 0.05 procedure. Its operating characteristics depend materially on the number of simulated experiments.

**Worked example.** With 200 simulated experiments, approximately 13 false rejections still clear this gate. A procedure with a true rejection probability of 0.075 has a material chance of passing.

Meanwhile, three null conditions with 200 experiments, 169 pairs, and 17 B assignments already require

\[
3\times200\times169\times17=1{,}723{,}800
\]

B scoring operations, before any separate K calibration or redesign.

The 812-second figure cannot establish the runtime of this workload.

**Consequence.** The author may pay for an enormous simulation campaign that establishes only the absence of gross inflation. A systematic implementation error could still survive it.

**Smallest repair.** Explicitly describe this as a gross-miscalibration screen. Choose the simulation count through its probability of accepting a correctly calibrated procedure and rejecting materially inflated ones. Combine it with cheap exact small-world checks and mathematical null arguments. Benchmark a complete pair first.

*Status: The arithmetic follows from the proposed design. Actual runtime is unknown.*

# Direct answers

## 1. A K null I would defend

Start with **equal source reliabilities, genuine valid rules, and otherwise normal independent worlds**. Require exchangeable reporting opportunities and errors across source identities, including after eligibility selection.

Conditional on A, both learned orderings are fixed. Under source exchangeability in B, every signed accuracy difference has expectation zero, including the specified treatment of missing sources. Therefore,

\[
E[G_{\rm rules}]=E[G_{\rm no\ rules}]=0,
\qquad
E[\Delta K]=0.
\]

Require the rules to change some orderings so that this is a nondegenerate calibration exercise.

For a stronger partial-null check, mix this regime with a second regime containing unequal reliabilities and valid rules that are inert for A's estimation. The second regime should provide positive C2 performance and identically zero K contrast. Both regimes have zero expected K contrast, while their mixture can have positive C2 performance and nonzero K variance.

This supplies an identifiable null. Unrelated replacement rules do not.

## 2. The five open decisions in §9

| Decision | My recommendation |
|---|---|
| 1. Generator author | Accept independent implementation if inexpensive. Prioritize an explicit probabilistic specification and an independent audit of its implications. An implementer unfamiliar with the old code can still reproduce the same conceptual defects. |
| 2. Seeing development effects | Support hiding the primary means if this is an author commitment. Keep structural diagnostics, variance estimates, runtime, and null results visible. A sealed tool is optional engineering. Fresh confirmatory worlds and a genuine freeze are essential. |
| 3. Smallest meaningful effect | Define separate thresholds in the natural units of G, C4 and K before examining their development means. State whether they affect power only or also determine scientific success. Runtime may establish feasibility. |
| 4. Copying sources | Exclude copying from the main experiment. Defer the descriptive copying arm unless the implementation is nearly free. Independent errors already define a sufficiently substantial first experiment. |
| 5. K null | Reject the unrelated-rule proposal. Use the exchangeability null and, if feasible, the partial-null mixture above. |

## 3. What I would delete

For a single author, I would remove or defer:

- The old-generator comparison.
- The copying arm.
- C3's per-atom source scrambling, unless a precise diagnostic interpretation is supplied.
- The requirement for a separately engineered sealed variance tool.
- The arbitrary limit of one redesign. Preserve an audit trail and the prohibition on relaxing thresholds. A second genuine implementation defect deserves correction.
- The claim in §8 that K tests the broader rule-consistency principle.

I would retain the count-only estimator, a precisely defined simple agreement baseline, the true-reliability reference, component results, and the top-of-ranking diagnostic. The simple agreement baseline is particularly valuable scientifically, even without a formal verdict.

## 4. Ready to adopt?

**No. I would return this for a second draft before author approval.**

The strongest part is the separation of estimation in A from evaluation in B, together with a degree-independent claim population and a same-degrees random-assignment comparator. Those choices address real identification problems.

The next draft should settle four matters before implementation:

1. The complete probabilistic generator contract.
2. The target populations and exact meaning of improved ranking.
3. The relationship between the main and separate statistical decisions.
4. Mathematically justified nulls and an executable validation schedule.

I would also narrow the successful main verdict to something like this:

> In the specified synthetic population, source degrees learned without access to correctness labels positively predicted differences in source accuracy in an independent world. Assigning those degrees to their learned sources improved the equal-weight mean of within-component ranking AUCs relative to random reassignment.

That is a meaningful result if obtained. The proposed experiment can support it after the repairs above.
