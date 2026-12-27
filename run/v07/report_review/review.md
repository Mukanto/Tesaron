## Findings

I distinguish errors in the interpretation from statements that may be true but are not independently supported by Parts C–E. I found no numerical discrepancy that changes a test or a verdict.

### F1 — Major — §7, lines 140–142, and §9, line 165

> C2, C4, K and the decisions are therefore the same in all 1,000 pairs, whatever the order of the sums.

The cancellation argument is sound under conditions the report does not fully state. The lower bound on degrees establishes only part of the required separation. The argument also needs the near memberships to exceed the degrees, the weak memberships to remain below them, and the change in summation to leave learning in A, eligibility and all other relevant comparisons unchanged. In particular, G uses learned degrees, which themselves depend on the class fit in A.

E establishes the relevant separation for twenty pairs. It does not establish invariance under arbitrary summation orders for all 1,000. The observed agreement of the tests is a separate, stronger empirical fact about the actual recomputation.

**Replace line 141 with**

> **Why the difference cancels:** Provided the class facts used in learning and the other score comparisons stay unchanged, and the weak and near memberships bracket every degree, changing the order of the weak scores changes M by the same amount under every assignment. This cancels in Δ. G uses no scores from B. The agent found identical G and Δ in all 20 pairs.

**Replace the last sentence of line 165 with**

> The observed difference did not affect the three tests.

### F2 — Major — §4, lines 65–67

> The intervals above place the mean of C2 at or just below it; the interval of C4 lies below it entirely.

The intervals are for differences from the half-reference, whose boundary is **zero**. The C2 interval extends above zero. The C4 interval lies entirely below zero. These are two-sided 95% intervals, distinct from the registered one-sided tests at 0.04.

“The claim failed by a little” also confuses the distance of the estimates from half with the distance from passing the tests. Exactly half belongs to the null hypothesis (C §7). “Why the other half is missing” presupposes a population shortfall of an established size.

**Replace line 65 with**

> **Both estimates fell slightly below half.** The two-sided 95% interval for C2 includes zero, allowing a mean on either side of half. The interval for C4 lies wholly below zero. Neither registered test passed. Exactly half belongs to the null hypothesis.

**Replace the first two sentences of line 67 with**

> **The study does not identify the causes of the observed shortfalls.**

### F3 — Major — §1, lines 14–16, and Part B, lines 184, 188, 197

> They gave slightly less than half in both: 0.481 of it in ordering the sources by accuracy, 0.473 of it in ordering the claims.

> learned source reliability gives slightly less than half of the benefit of the true one

These formulations invite three incorrect readings. The ratios are ratios of sample means, the second measures an improvement over reassignment within two relation-claim components, and the experiment did not establish that the population benefit is below half on both measures. “Learned source reliability” also suggests an interpretation of degrees that C explicitly withholds.

“Were expected to give ... at least half” goes beyond C §1, which makes the direction expected and the magnitude the question.

**Replace §1 with**

> **The main claim is not supported.** In 1,000 synthetic world pairs, degrees learned without truth labels reached 0.481 of the true-reliability benchmark for source ranking and 0.473 for the gain in ranking relation claims over reassignment of the degrees (ratios of means). Neither test established half.
>
> **K is supported.** In this estimator, enabling rules and class evidence together during learning increased mean source-ranking performance from 0.019 to 0.072. True reliabilities reached 0.151.

**Replace the v0.7 bullet at line 184 with**

> - v0.7 did not establish at least half of the true-reliability benchmark on both measures. The observed ratios of means were 0.481 for source ranking and 0.473 for the gain in ranking relation claims over reassignment of the degrees. Both gains were positive, as expected from the design (descriptive). See [`REPORT_v0.7`](REPORT_v0.7.md).

**Replace the question at line 188 with**

> Do learned source degrees reach half the true-reliability benchmark for source ranking and for the gain in ranking relation claims over reassignment?

**Replace the final sentence at line 197 with**

> v0.7 did not establish half the true-reliability benchmark on both measures (observed ratios of means 0.481 and 0.473).

### F4 — Major — Status, line 5, and §7, lines 130–144

> The repetition was the same byte for byte. The independent recomputation confirms the three tests, both decisions on the claims and every quantity they rest on; it differs in one descriptive quantity, in the last digit of a rounding (§7).

Three overstatements occur in the most prominent assurance.

- §6 itself reports a different manifest.
- The agent independently reconstructed the inputs to the tests from tables for twenty pairs. For the other 980 it relied on recorded quantities.
- The last-digit difference is in **membership**, not M. E shows appreciable changes in the exact fractions for M. Moreover, §7 identifies several affected descriptive quantities.

E also distinguishes the explanation anticipated before opening records from the alternative summation implementation found afterwards. The report should preserve that distinction.

**Replace the status paragraph with**

> **Status: DRAFT 2, not approved.** All records and both result files repeated byte for byte. Independent recomputation confirmed the tests from all 1,000 records and their inputs from 20 pairs of tables. A last-digit membership difference changed descriptive M values in eight of those pairs (§7).

**Replace the final sentence of line 138 with**

> The agent anticipated this ambiguity before reading records and afterwards reproduced all 20 recorded M results with an alternative summation method.

### F5 — Major — §8, lines 152–156, and §7, line 146

> The digest of the salt was public and the plan with all seeds was written, so nothing could be changed through it.

The stated timeline places the exposure **eleven seconds before publication of the plan digest**. The prior salt commitment and frozen seed derivation constrain the schedule. They do not establish that exposure was harmless in every respect. Disclosure and alteration are different risks.

The early listing of filenames is described in §7 as a departure but disappears from the incident inventory. E confirms the listing, without specifying 100 names. C itself imposes no explicit prohibition on seeing filenames.

The template incident was corrected before launch. Its weight is substantially less than that of an actual disclosure of outcomes.

**Replace the second sentence of item 1 with**

> The salt digest was already public and the seed schedule determined by the frozen procedure. The plan digest became public eleven seconds later. No change to the schedule was observed.

**Replace line 156 with**

> The agent also saw record filenames before completing part 1 (§7), without opening a record. No incident is known to have affected a record, test or decision.

**Replace “100 names of record files” at line 146 with**

> record filenames

### F6 — Major — §5, line 108

> In the gate the same arm showed no drift over 500,000 pairs of the same generator (z = 1.14). I read the value here as chance among nearly fifty printed intervals.

C §6 reports 27 raw G passes and 22 raw Δ passes in 500 experiments under N3. It does not report the pooled z statistic. The number of printed intervals is a poor basis for explaining the observation because many are dependent, repeated or concern quantities expected to differ from zero.

Chance is a plausible interpretation. The material does not establish it as the explanation. The count-arm t statistic is compatible with D, but its introduction here is an additional descriptive calculation outside the printed output.

**Replace the paragraph with**

> **The report count.** The design predicts zero mean G for this arm. Its descriptive 95% interval here excludes zero. In the gate, 27 of 500 experiments passed the raw G test at 0.04 (PREREG §6). The discrepancy remains unexplained and affects no verdict.

### F7 — Minor — §4, line 68, and Part B, line 178

> the class facts add 0.0045 [0.0021; 0.0069]

The arithmetic is correct, and the opening qualification “descriptive” helps. Nevertheless, this wording can present the class evidence as a separately established contribution. The registered K test covers the joint intervention. The two descriptive contrasts are particularly useful here because D supplies both directly.

The README entry should retain the estimator and synthetic-world scope of the approved reading.

**Replace the first two sentences of line 68 with**

> **K concerns rules and class evidence together.** Descriptively, mean G rose by 0.0486 without class facts relative to learning without rules, and by a further 0.0045 [0.0021; 0.0069] with class facts.

**Replace the opening of the README entry through “source degrees” with**

> **K (v0.7), rules during learning:** in this estimator and these synthetic worlds, switching on the rules and class evidence together while the system learns its source degrees

### F8 — Minor — §5, lines 89–92

> with equal degrees the order inside each of its two parts is at chance, so all of it lies between derived claims that rest on a weak class fact in every derivation and the others.

> Class claims, and derived claims that rest on a weak class fact in every derivation, are ordered the same whatever the source degrees are.

The weak component has measured AUC 0.499863, an acknowledged numerical exception. “All” requires the exact-arithmetic qualification. The second sentence generalizes beyond the arms reported and beyond the degree bounds used in §7. Equal aggregate AUCs alone do not establish identical rankings under arbitrary degrees.

**Replace both bullets with**

> - With equal degrees, D already reaches 0.6153. Apart from the rounding effect in §7, its advantage over chance comes from comparisons between its two parts.
> - OC and weak D have identical mean AUCs across the three displayed arms.

### F9 — Minor — §§2–3, lines 24–25, 54–59

> how well the degrees d order the 28 source pairs by the share of correct reports in B

> **The parts of C4:** OR −0.002120, D −0.001075

G orders eight sources and weights each pairwise comparison by the accuracy difference. It is easy to read the current definition as an unweighted ranking statistic. M is subsequently used without an explicit symbolic definition. The two printed contributions to C4 include a factor of one half that the report omits, making them difficult to reconcile with the following component gains.

The second table also leaves its bracketed intervals unlabeled.

**Replace the definition rows with**

> | G(d) | mean signed accuracy advantage across the 28 source pairs in B, positive when d ranks the more accurate source higher, zero for tied degrees |
> | M(d) | equally weighted mean of OR and D AUCs in B |
> | Δ(d) | M(d) minus its mean over all 40,320 assignments of the same degrees |

**Replace the opening of line 59 through “both are negative” with**

> **Contributions to C4:** OR −0.002120, D −0.001075. Each is half the component’s learned gain minus one quarter of its true-reliability gain.

**Replace the two corresponding column headings at line 54 with**

> Learned (L) [95% interval]

> True reliabilities (r) [95% interval]

### F10 — Minor — Provenance throughout A and B

> The verdict and the numbers are those of the run.

Several factual claims cannot be established from C–E. This is an evidence limitation, not a finding that they are false. The report should distinguish the frozen output, independent findings and additional team calculations or records.

The unsupported particulars are as follows.

| Place | Particulars absent from C–E |
|---|---|
| A, lines 7–9 | Report authorship and session arrangements beyond C’s credits, freeze commit identifier, actual publication of commitments and run-directory contents. |
| A, lines 108–110 | Gate z, post hoc pair counts 559, 543, 99 and 108. The relative standard deviations are compatible with the printed intervals but their exact rounding cannot be independently established from them. |
| A, §6 | Rehearsal, all operational times, commit identifiers and hash fragment, ten green jobs, actual salt-handling sequence, seed verification, process count, exit statuses, file-by-file repetition comparison, first-look chronology and designer recount. C specifies the required procedure. |
| A, §7 | Agent launch and briefing details beyond E, prewritten comparison program and criteria, designer’s frozen-fit check, 3.5 × 10⁻¹⁸, 0.00775, observed degree extrema, exact-tie effects of 0.00004 and 0.012, transcript audit and filename count. E independently supports the eight discrepancies and their proposed mechanism. |
| A, §§8–10 | Incident details beyond E’s filename listing and absent salt, recurrence in v0.6, actual package inventory and successful operation of the named reproduction command. |
| B, lines 183, 192–193, 197 | v0.6’s 0.013 matched-swap result and its explanation, earlier clean-clone repetitions and salt commitments, and the broader architectural description including Belnap and two-channel Datalog. C’s v0.6 figure of 0.030 concerns a different comparison. |

The exact reported test statistics are also absent from D and E’s prose, although their values are compatible with the printed means, intervals, p values and registered critical values.

**Smallest collective repair**, insert at the beginning of §6 in place of its existing introductory sentence:

> The following operational history and additional numerical checks are the team’s account. The independent agent’s findings are distinguished in §7. Times are UTC on 2026-12-27.

For B’s historical statements, retain their existing provenance if documented elsewhere in the repository. Otherwise replace line 183 with the supported statement:

> - v0.6’s test also passed with equal, shuffled and inverted degrees, leaving the contribution of learned degrees open.

## Answers to the seven questions

**1. Numerical and factual correspondence.** The primary results, sample sizes, decisions, p values, descriptive bounds, component gains, arm means and intervals agree with D to the stated precision. The Turkish verdict sentences agree with the output. F10 identifies the unsupported particulars. F4 identifies two statements misleading even on A’s own account.

**2. Strength of inference.** F2 and F3 are the principal issues. C2 remains compatible with a small positive margin over half. C4’s ordinary two-sided interval falls wholly below the boundary. Neither test passed, and neither failure establishes absence of learning. K supports the joint intervention on source ranking. F7 addresses the descriptive decomposition.

**3. Fidelity to the pre-registration.** I find no demonstrated change to a registered test, threshold, eligibility decision or verdict. The Turkish output supplies the descriptive results required by C §5, so the English report need not reproduce every row. F9 restores important interpretive details. F6 concerns additional unregistered interpretation. The extra materials reportedly given to the recomputing agent are disclosed, and C §8.7 forbids additional code without expressly forbidding additional specification text.

**4. The difference in M.** The explanation is persuasive. E anticipated the ambiguity, reproduced the recorded values afterwards and confirmed identical Δ for both degree vectors in all twenty pairs. The missing premises for universal invariance are in F1. The evidence supports resolution of the observed discrepancy. It does not prove arbitrary numerical implementations equivalent across the entire study.

**5. Deviations.** F5 distinguishes potential exposure, a corrected briefing issue and a filename listing. I see no demonstrated breach of a registered stopping condition. The available material cannot independently establish that the incident list is exhaustive.

**6. Standalone readers.** F3 addresses the main risk. A reader could infer a demonstrated population ceiling below half, a general claim-ranking result, or calibrated learned reliabilities. A README-only reader could also mistake K for a general demonstration that rules alone improve reasoning. F7 narrows that reading.

**7. Deletions.** Delete the speculative multiplicity explanation in §5, the “failed by a little” rhetoric, the repeated assurance that the threshold remains unchanged, and the redundant restatement of the outcome table at line 61. The post hoc pair-count paragraph can also go without weakening the registered result. These cuts should cover the additions above.

**What I suspect, separately from what follows from the material:** The count-arm observation may indeed be sampling variation, and the designer’s additional checks may fully substantiate the numerical explanation across all 1,000 pairs. Neither inference is established by C–E alone. I find no affirmative evidence of outcome manipulation or an incorrect verdict.

**Ready after the named repairs.**
