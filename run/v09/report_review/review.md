## Findings

I find no discrepancy in the verdict, the frozen Turkish sentence, its English translation, or the reported primary estimates and intervals. The principal problems concern what readers will understand the verdict to establish.

### F1 — Major — A §1, B §§1 and 6

**At issue:** “Without truth labels, true reliabilities or any word about copying” and “even when some sources copy.”

The first expression is literally consistent with the information supplied at execution. It obscures how much knowledge of copying went into the estimator's design. The repository description loses even the restriction that copies cannot enter rule checks. Also, it is the expected performance of the degrees that exceeds half the reference performance. The degrees themselves have no such interpretation.

C §§1–3 explicitly distinguish these points.

**Replace A §1's opening and claim bullet with**

> **S-16F passed both tests in 1,000 new pairs of synthetic worlds.**
>
> Designed for copying within fixed source pairs, S-16F received the rules, class prototypes and noise scale, but no truth labels, reliabilities or information identifying copying. Copies could never enter rule checks. In the second world both expected measures exceeded half their true-reliability references (one-sided tests, nominal level 0.04). The observed ratios of means were **0.627** for ordering sources by accuracy and **0.624** for the gain in mean relation-claim AUC over all assignments of the degrees.

Use the same wording in B §1, retaining its statement about selection on the same generator.

**Replace the final sentence of B §6 with**

> In v0.9, degrees learned without truth labels exceeded half the reference performance on two measures under one copying model with copy-free rule checks.

### F2 — Major — A §§1 and 4, B §§1 and 5

**At issue:** “It exceeds one half as well (t = 8.95 and 8.05, the designer's recount, descriptive).” “The largest single step is not about copying either.” “Counting every agreement in full then gave 0.487 and 0.484.”

Three related problems:

- The S-14RF t values are additional calculations absent from C–F. Calling them descriptive helps, but placing a second pair of threshold statistics in the summary effectively gives a second estimator a parallel verdict. C §1 expressly abandoned comparative confirmation.
- The largest-step assertion is false for Δ. Counting class facts once adds 0.088409 to the rules-only ratio. Discounting instead of counting agreements fully adds 0.086311. But counting class facts once with discounted agreements adds 0.071340, and the ordering depends on the comparison chosen. More importantly, the report never defines the set of steps being ranked.
- S-14 and S-16F differ in **two** respects. The proper comparison for discounting alone is S-14F, which also exceeds half descriptively. B §5 conceals that important fact.

**Replace A §1's second bullet with**

> **Descriptive comparisons.** The rules alone (S-14RF) gave 0.587 and 0.582. With the same treatment of class facts and full agreement weights (S-14F), the ratios were 0.538 and 0.538. Only S-16F received a verdict.

**Replace A §4's third bullet with**

> Counting each class fact once raised the rules-only ratios from 0.497 and 0.494 to 0.587 and 0.582.

**Replace the corresponding comparisons in B §§1 and 5 with**

> Descriptively, the rules alone gave 0.587 and 0.582, full agreement weights with the same treatment of class facts gave 0.538 and 0.538, and the older S-14 gave 0.487 and 0.484.

Retain the paired intervals in A §3. They are unusually informative and correctly placed.

### F3 — Major — A §3

**At issue:** “Does Δ reward knowing the pairs?” followed by the near-identical alternative contrast and the equal-reliability result.

The omissions change the likely answer to the question. A reader could reasonably infer that the diagnostics have established that this contribution is negligible. C §4 explicitly explains why neither diagnostic establishes its size. The restricted permutations still exchange degrees between pairs with and without copiers. The gate result comes from a different population.

**Replace the bullet with**

> **Δ can reward persistent source pairing.** Keeping partners together in the 384 assignments gives Δ of 0.073133 for S-16F and 0.117077 for ρ, and a half-reference contrast of 0.014595 [0.012318; 0.016872]. Degrees still move between pairs with and without copiers. With equal reliabilities the gate found Δ = 0.00088 ± 0.00003 (standard error). Neither diagnostic measures or bounds the contribution of pairing here.

### F4 — Major — B §§2, 3 and 5, A §§1 and 9

**At issue:** “Copies inside the rule checks are not tested.” Their inclusion under “Not yet tested.”

C §2.10 says precisely that transformed worlds containing copies in rule checks **were evaluated during development**, with S-16F reaching 0.664 / 0.663. The limitation concerns the confirmatory study. The README's historical statement is false as written.

**Replace the sentence in B §2 with**

> Copies inside rule checks were explored during development and excluded from the confirmatory study.

**Replace the relevant list item in B §3 with**

> - confirmatory testing of copying inside rule checks, and other forms of dependence such as copying chains, groups and shared errors without copying;

Retain the separate reference to aggregation other than max.

**Replace the last sentence of B §5 with**

> This study excluded copies inside rule checks, copying chains and groups, and shared source errors without copying.

**Replace A §1's last bullet with**

> **Scope.** Copies inside rule checks were explored during development and left to v0.10 for confirmation.

The earlier replacement in F1 already states the protection by construction.

### F5 — Major — A §§7–8

**At issue:** “The criteria of the comparison ... were written down after the designer had seen the result.” “Two slips of the recomputing agent.”

The first event has greater relevance to the independence of verification than the second. The report provides the chronology but insufficiently distinguishes the frozen requirements from the later specification of the comparison. The two slips concern instructions given to the agent beyond the frozen protocol. C §8.7 itself imposes no requirement to finish the 20 pairs before opening the records.

There is also a documentary inconsistency. F's heading says the records folder had never been “opened, listed or searched.” A says the first listing traversed it. F acknowledges the `off` exposure but does not acknowledge the traversal.

**Replace §8.1 with**

> **Comparison criteria written after the outcome was known.** The frozen protocol specified the quantities, degree tolerance and permitted discrepancy in M. The designer subsequently specified the exact comparisons. This leaves the comparison procedure partly retrospective. The recomputing agent received no outcome, and its reported values agreed exactly.

**Replace §8.3 with**

> **Two departures from the agent's instructions.** The team's transcript review found an early directory traversal, contrary to the wording of the agent's notes. No record name or content was displayed. After completing the 20 pairs, the agent displayed part of the first record's no-copy section. It reports using none of it. Neither incident exposed record values before the 20 pairs were completed.

Retain §8.2. Identify it explicitly as a **pre-freeze amendment**. Nothing in C–F establishes a violated confirmatory stopping condition.

### F6 — Major — A §4

**At issue:** “Without copying ... it discounts 47% of the independent source pairs as well.”

E 749–755 gives 47.1% for the 2,000 noncopier source pairs **in the copying condition**. The sentence's placement makes it a result for the entire no-copy condition, which contains 4,000 source pairs. That percentage is unsupported.

**Replace the last sentence with**

> In the copying condition it also discounted agreements in 47% of the 2,000 source pairs without a copier.

### F7 — Minor — A §§4–5

**At issue:** “Individual degrees can fall below chance.” “The report count alone tells nothing.” “Most of the distance from 0.5 therefore does not come from learning about sources.”

A learned degree below 0.5 is not an accuracy below chance. An interval containing zero does not establish absence of information. Indeed, the report-count OR AUC is 0.526520 [0.521942; 0.531098], and C §6 reports a small positive Δ for the report-count control. Finally, the equal-degree baseline uses the median learned degree, making the last attribution unnecessarily broad.

**Replace respectively with**

> **Individual degrees can fall below 0.5.**

> **Report count alone.** The 95% intervals for G and Δ both include zero.

> **D starts high.** Its AUC is 0.6169 with equal degrees and 0.6475 with S-16F.

The minimum of 0.057 is absent from C–F. Delete it unless the designer's recount is intended as its separate source.

### F8 — Minor — A §§1, 3 and 9, B §1

**At issue:** “The new pairs confirm that performance within this generator.” “With the observed distance from one half this does not matter for the decision.”

The tests confirm performance **against the threshold**. They do not establish equivalence to the development ratios. The prescribed decision is unambiguous, but the calibration qualification should travel with the tests. C §4 reports boundary rejection rates of 4.5% and 4.4% under its resampling model.

The intervals for the two descriptive comparisons in §3 also lack an explicit confidence level there.

**Replace the first sentence with**

> The new pairs confirm that both measures exceed the threshold in this generator.

**Replace the §9 bullet with**

> The 0.04 level is nominal. Boundary resampling during development gave rejection rates of 4.5% and 4.4% for the individual tests (PREREG §4).

**Replace the sentence above the §3 tables with**

> Intervals are two-sided 95% t intervals, paired for differences, with endpoints rounded outwards.

Use “nominal level 0.04” in the README as well.

### F9 — Minor — A §§2, 5, 6 and 9

**At issue:** “Pairs and habits are the same in A and B; everything else is drawn anew.” “By how much is copied.” “Two ways of computing and two generators.”

C §3 includes another shared quantity, each source's report count. The copying groups use the sum of the two copying **probabilities**, not the realised number or fraction of copies. The two computational paths also share intermediate results, beyond the components already mentioned in §9. C §6 explicitly limits their independence.

**Replace respectively with**

> A and B share sources, personal reliabilities, source pairs, report counts and copying probabilities. Other draws are independent conditional on these.

> **By the sum of the two copying probabilities** (0 to 2), ratios G / Δ:

And replace the §9 computational bullet with

> The two computational paths check successive stages. They share the class fit, labels and final differences, and use the recorded anchor and degrees after comparing them (PREREG §6).

### F10 — Minor — A front matter, §§6–10 and B §6

**At issue:** The operational and provenance assertions, particularly “On a processor with AVX-512 the records should be [the same byte for byte], too.”

C specifies procedures. E gives results. F documents its own recomputation. They do not collectively document every claim that the procedures were followed. The opening attribution to the team is therefore important.

The unsupported particulars are:

- **Front matter and §6:** precise run and publication dates and times, commit identifiers and hashes, fourteen successful jobs, clock accuracy, salt custody, seed recount, process count and exit statuses, repetition and file comparison details, time of first inspection, and the designer's twelve-pair, 1,716-value recount.
- **§7:** agent-launch arrangements, outcome isolation, transcript audit, comparison-program rehearsal and the designer's 14-of-20 rehearsal discrepancy. F supports the twenty-pair agreement and the agent's own procedure. It does not reproduce the final cross-comparison of aggregate test outputs.
- **§8:** the chronology and contents of the later comparison criteria, comparison with v0.8, author-approval amendment and directory incident require the team's additional records.
- **§§9–10:** AVX-512 specifically, package inventory, exact command interface, 48-second average and three-minute maximum. C supports possible processor and library differences generally.
- **B §6:** the broader architectural description of Tesaron is outside the supplied evidence.

These are evidence boundaries, not findings that the events did not happen.

**Replace the opening attribution with**

> The run history, file comparisons, package contents, transcript review and reproduction instructions are the team's account. The recomputing agent's own findings are distinguished in §7.

**Replace the processor-specific assurances in §§9–10 with**

> Processor and numerical-library differences can affect M and the AUC of D. Eligibility, G, Δ, C2 and C4 must agree.

## Answers to the seven questions

**1. Numerical and factual accuracy**

The primary means, intervals, ratios, lower bounds, raw p values at the reported precision, contributions, diagnostic values, comparison intervals, copying strata, descriptive tables and iteration figures agree with E. The development ratios agree with C. The unsupported S-14RF t statistics and minimum degree are identified in F2 and F7. The erroneous population for 47% is F6. The categorical historical error is F4.

The exact primary t statistics are consistent with the supplied results, although F refers to a separate `TESTS.json` without printing their values. Detailed confirmation of the other estimators' implementations would require the omitted estimator texts. The precise class-fit convention and platform claims would require the world specification and earlier numerical documentation. See F10 for the remaining provenance boundaries.

**2. Claims exceeding or understating the evidence**

F1–F3 and F6–F8. The principal overstatement is a general impression of robustness to copying. The principal understatement would be to suggest that the descriptive comparisons tell us nothing. Both registered comparisons have positive paired intervals on both measures. They provide evidence about these particular differences, while the confirmatory verdict concerns the threshold alone.

**3. Departures from the pre-registration**

The frozen verdict and required accompanying quantities are present. Publishing the remaining descriptive tables separately is consistent with C §5. The additional S-14RF threshold statistics are the most conspicuous unregistered reporting choice. The missing qualifications on the Δ diagnostics materially weaken the registered interpretation. See F2, F3 and F5.

**4. Design, selection and copy-free checks**

Clear in the full report, especially §§3 and 9. Less clear in the summary and repository description. The fresh pairs establish threshold performance under the selected design. They cannot establish that discounting was necessary, that copying was identified, or that the method transfers to another dependence structure. See F1–F4.

**5. Deviations**

The three disclosed incidents deserve different weights. The retrospective comparison criteria are the substantive transparency issue. The pre-freeze amendment concerns approval history. The agent's slips appear limited in consequence, with a wording discrepancy requiring acknowledgment. F5 gives the distinction.

**6. Readers seeing only §1 or Part B**

They could infer that copying-aware learning rescued a method that otherwise failed. The full-weight S-14F comparison directly qualifies that reading. They could also infer that the system received no relevant structural information or that copies inside rule checks were never explored. F1, F2 and F4 address these impressions.

**7. Deletions without loss**

Delete the S-14RF t statistics, the largest-step superlative, the unsupported minimum degree, the processor-specific prediction and the duplicated §4 explanations already established by the tables. The long §4 “Not claimed” paragraph can become:

> The verdict concerns these two measures under this design. All exclusions in PREREG §5 apply.

These cuts should accommodate the repairs without increasing the report's length.

## Evidence versus suspicion

The textual discrepancies above follow from the supplied material. I have no evidence of outcome leakage, manipulation, an invalid repetition, a changed decision rule or a failed independent recomputation. Retrospective specification of comparison details creates a limitation in what the verification establishes. Exact agreement on the reported recomputation substantially reduces the practical concern.

**Ready after the named repairs.**