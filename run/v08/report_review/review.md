**Both verdicts are supported by the supplied material.** I found no discrepancy in the reported outcome numbers that can be compared directly with Part E. My main concerns are the scope of the public claims, the account of selection, and the completeness of the account of independent verification.

I distinguish an unsupported statement from a false one. In particular, Parts C–F contain neither the operational records of the run nor the complete output of the independent comparison.

## Findings

### F01 — Major — §1, README “Demonstrated”, LIMITATIONS, repository description

**Sentence at issue**

> Learned source degrees, at least half of the true reliabilities (v0.8)

> v0.8: source degrees learned without truth labels gave at least half the benefit of the true reliabilities (observed 0.55).

The threshold concerns two particular population means. The degrees themselves need bear no numerical relationship to the true reliabilities. G measures a signed accuracy advantage. Δ measures a gain over reassignment within two separately evaluated components, with each estimator having its own reassignment baseline. Neither test establishes the quality of a pooled ranking, the fraction of correct rankings, or a general fraction of the benefit of knowing the reliabilities.

The README also attaches “tested at 0.04” to the observed ratios, whereas the tests concern paired differences. The second claim has a different comparator and level.

**Smallest repair.** Replace the first two paragraphs of §1 and the README “Demonstrated” entry with the following common text.

> **Both claims were supported in 1,000 new pairs of synthetic worlds.** Without truth labels or true reliabilities, S-13 learned source degrees in the first world from the smoothed share of checks that held. In the second world it exceeded half the reference mean on both measures (one-sided tests at 0.04). The observed ratios to the true reliabilities were 0.548 for the signed accuracy advantage in ranking sources and 0.545 for the gain in mean within-component AUC over all reassignments of each method’s own degrees.
>
> S-14 improved both means over S-13 (one-sided tests at 0.05). Its ratios were 0.599 and 0.596. Its performance against the half threshold was not separately tested.
>
> The rules, class prototypes and feature-noise scale were given. Report errors were independent given the reliabilities.

Replace the LIMITATIONS sentence with:

> In v0.8, excluding unchecked reports gave ratios of means of 0.548 for G and 0.545 for Δ in the same synthetic setting, with independent report errors, no copying, and the rules, class prototypes and feature-noise scale given.

Replace the final sentence of About with:

> In v0.8, learned degrees exceeded half the reference mean on two synthetic ranking measures (ratios 0.548 and 0.545).

### F02 — Major — §1, §2, §4, README

**Sentences at issue**

> This run confirms on fresh pairs from the same generator what the exploration had shown.

> A pass was forecast with about 92% when the uncertainty of the exploration is counted (PREREG §2).

The draft discloses the origin of S-13, particularly well in §9. It omits a second selection step. The exploration determined which claims could enter the pre-registration. Its results consequently lean towards success. The 92% forecast is conditional on those selected records, with no adjustment for selection or generator uncertainty. It concerns the main claim alone.

The README conveys expectation without conveying selection. The two occurrences of 0.540 also need distinguishing. One is G on the published v0.7 pairs, the other Δ in the exploration.

**Smallest repair.** Replace §1’s final paragraph and append the same text to the README entry.

> S-13 was selected from published v0.7 results. Only claims favoured by a subsequent exploration entered the pre-registration. The new pairs confirm the registered comparisons within the same generator. Generalisation remains open.

Replace the last two sentences of §2’s final paragraph with:

> The half threshold predates v0.7. The author retained it before the exploration, knowing that S-13 had reached 0.540 for G on the published v0.7 pairs (PREREG §2).

In §4 retain the exploration ratios and delete the two sentences beginning “A pass was forecast” and “The run repeats”. The selection disclosure does more useful work than the forecast.

### F03 — Major — §7, §9

**Sentences at issue**

> S-12, the report count and the separate AUCs were not recomputed.

> The two ways of computing share the class fit, the labels and the final differences; only the hand-made example and the recomputation (§7) check those.

Part F §3 explicitly describes computing AUCs by sorting for all assignments in the twenty pairs. Separate agreement of the component AUCs with the official results is not documented. These are different statements.

Part F also reports a difference of up to 10⁻⁹ in S-14 degrees between the agent’s two implementations. The official comparison was exact, so “No tolerance was needed” is correct for that comparison. The account of the additional implementation is incomplete.

Part C §6 names a further independent program used on twenty exploration pairs. “Only” omits it.

**Smallest repair.** Replace §7’s first bullet with:

> **Official comparison.** S-14 degrees agreed exactly, within the allowed tolerance of 10⁻⁸. In the agent’s additional implementation they differed by at most 10⁻⁹, with identical step counts and test inputs.

Replace the relevant part of “Not covered” with:

> S-12 and the report-count baseline were outside the reported comparison. The agent computed component AUCs for the twenty pairs but reported agreement with the records for M and Δ.

Replace §9’s fifth bullet with:

> The two methods share the class fit, labels and final differences. Additional checks covered a hand-made example, twenty exploration pairs and twenty study pairs.

### F04 — Major — §8

**Sentences at issue**

> One sentence of the agent's instructions was changed during the run.

> A count of files.

The section gives a reasonable account of the count itself, but leaves its procedural status implicit. The tightened instruction was additional to the frozen pre-registration. The count breached that instruction. Part F supports the distinction between seeing a file count and seeing a record.

Two further incidents explicitly disclosed in Part F §7 disappear from the report. One involved correcting the agent’s own test of critical values. The other involved a tool retaining log output outside the designated folder. Neither is evidence of a change to the study computation or premature access to results.

**Smallest repair.** Replace items 2 and 3 with:

> 2. During the run, before results were opened, the designer added a restriction on listing the records folder to the recomputation instructions. The frozen computation and schedule were unchanged. The agent’s first command breached that restriction by displaying the file count (1,000), without names or contents. It finished and hashed the twenty pairs before reading any record.
> 3. The agent corrected its own preliminary check of the critical-value file, which had overlooked the 0.025 level. A background tool also retained the last lines of a check log in its temporary folder outside the agent’s folder. The agent reports no effect on the study results.

Keep the clock account and final assessment. Delete the paragraph about the two v0.7 salt slips unless its underlying evidence is available.

### F05 — Major — §5

**Sentences at issue**

> The report count alone shows no effect here.

> In v0.7 its G had narrowly excluded zero.

> Range of the learned degrees: 0.340 to 0.781 for S-13, 0.084 to 0.969 for S-14.

An interval containing zero allows small effects in either direction. It does not establish absence of effect. The historical interval and all four observed extrema are absent from Parts C–F. The statement that S-14 has a wider range “in both directions” is also ambiguous about the comparison. Its reported upper endpoint is below the design maximum of 0.97.

**Smallest repair.** Replace the report-count bullet with:

> **Report count alone.** Both 95% intervals include zero, G [−0.0020; 0.0056] and Δ [−0.0015; 0.0047].

Delete the range bullet. The documented below-half counts in §4 already establish an important weakness of the learned degrees.

### F06 — Minor — §2, §5

**Sentences at issue**

> Everything else is generated independently.

> This is repeated until nothing changes.

> S-14 always settled.

Independence of the worlds is conditional on the shared reliabilities. S-14 uses nine parameters, including a common parameter for class facts. Its stopping rule permits small continuing changes. Meeting that rule establishes neither exact convergence nor a unique solution.

**Smallest repair.**

> Given the eight shared reliabilities, A and B are generated independently.

Replace the S-14 table entry with:

> Estimates each member’s error probability from the check outcome and current source and class-fact parameters. Stops when every parameter changes by less than 10⁻¹² or after 50,000 steps.

Replace the §5 bullet with:

> **S-14 met its stopping tolerance in every pair.** The median was 400.5 steps and the maximum 6,323.

### F07 — Minor — §3, §4

**Sentences at issue**

> The descriptive lower bounds are 0.531 and 0.527.

> Single pairs vary widely.

The registered bounds are rounded down on a specified grid. Rounding 0.5307 upwards to 0.531 loses that property. The preceding table already supplies the exact reported bounds.

The below-half counts concern individual degrees within pairs. They do not describe the distribution of pair-level ranking performance.

The four precise t statistics are absent from Parts E and F as supplied. Their approximate magnitudes are consistent with the printed means, intervals and p values, but their last digits cannot be independently established from those rounded summaries.

**Smallest repair.** Delete the repeated lower-bound sentence. Replace “Single pairs vary widely” with:

> **Individual degrees can fall below chance.**

Delete the t column if the report must be supported entirely by the supplied outputs. Retain the critical values and raw p values.

### F08 — Minor — §9, §10

**Sentences at issue**

> Nothing here transfers to real sources.

> `OWN_RUN/PLAN.json` and the records must be the same byte for byte as the published ones.

The first sentence claims non-transferability, which was never tested. The second conflicts with the numerical qualification in §9 and the permitted class-fit differences in Part C §8. Exact repetition of the two official runs was mandatory. Cross-platform reproduction has a documented qualification.

**Smallest repair.**

> Transfer to real sources was not tested.

> The plan should match byte for byte. On another numerical platform, records may differ in M and the AUC of D for the reason in §7. Eligibility, G, Δ and the four test inputs should agree, subject to the registered tolerance for S-14 degrees.

### F09 — Minor — Header, §§6–8, §10, README protection history, About

**Sentences at issue**

> All records and both result files repeated byte for byte.

> Each result was repeated byte for byte on the machine of the run.

These are examples of a broader provenance problem. The supplied material establishes the required procedure and gives substantial independent evidence about the recomputation. It does not independently establish the following factual particulars.

| Place | Unsupported by C–F |
|---|---|
| Header, §6 | Freeze commit `744daae`, core hash, twelve public jobs, exact timestamps, commitment commits `15b74b5` and `7316c5b`, actual salt handling, separate seed computation, rehearsal of the entire run, eight processes, exit statuses, absence of interruptions, byte comparisons and `LISTING.json` difference, first inspection time, designer’s study recount |
| §7 | Agent identity and launch arrangements, receipt of the first world-specification draft, absence of other supplied material, advance comparison criteria, exact official agreement of aggregate variances, t and p, transcript and call inspection, absence of network/git/other-agent use, absence of salt from the agent’s folder |
| §8 | Clock fault and correction details, timing and provenance of the instruction amendment, prior v0.7 listing and salt incidents, transcript and filesystem salt searches |
| §10 | Actual contents of the publication directory, tested command sequence, fresh-clone and Ubuntu results for the six named study pairs, timings of 25 and 5 seconds |
| README, About | Historical repetition and commitment practices across v0.5–v0.7, and the architectural description involving Belnap’s four values and two-channel Datalog |

The seven rehearsal pairs in Part C §8 do not substantiate the six study pairs in §10. These are distinct accounts.

**Smallest repair.** Extend the existing attribution at the beginning of §6 to cover the whole report, placing it in the header instead:

> Operational history, publication contents and reproduction trials are reported by the team. The independent agent’s account covers the recomputation described in §7.

Replace the two README protection bullets with:

> For v0.8 the team reports public commitments to the salt and plan before computation and byte-identical repetition of every record and both result files from the same plan.

Delete the historical and architectural claims from the changed passages if they must be substantiated solely by this note. Their absence from the evidence is no reason to regard them as false.

## Answers to the seven questions

**1. Numerical and factual correspondence.** All directly comparable study means, intervals, ratios, component contributions, rounded p values, eligibility counts, iteration summaries and below-half counts agree with E. The Turkish verdicts and translations agree with C. The exceptions and unavailable evidence are listed in F03–F09. The 0.000001 discrepancy when adding the displayed C4 contributions is ordinary rounding.

**2. Strength of the claims.** Both registered conjunctions passed. The evidence supports S-13 exceeding half the reference mean on both measures and S-14 exceeding S-13 on both means. There was no separate registered S-14 threshold test. Neither component of Δ received its own confirmatory verdict. F01, F05, F07 and F08 address the overstatements. I found no material understatement of either verdict.

**3. Departures from pre-registration.** No demonstrated departure affecting the tests, threshold, eligibility or verdict. Appendix A’s required neighbouring results are present. The abbreviated descriptive tables are acceptable because E contains the full output. F02 identifies a material omission from the interpretation, F04 an incomplete incident history, and F06 an inaccurate description of a frozen rule.

**4. Selection.** Clear in §9, partially clear in §1, inadequate in Part B. F02 supplies the missing selection rule and limits the confirmatory interpretation appropriately. Fresh pairs provide evidence against a chance success on the development pairs under this generator. They do not establish robustness to generator choice.

**5. Deviations.** The clock deserves disclosure because commitment chronology matters. On the team's account it was corrected before the draw. The file count was a genuine but limited procedural breach. The amendment, agent-side check correction and temporary log copy deserve proportionate disclosure under F04. Nothing supplied demonstrates interference with the verdict.

**6. Readers of §1 or Part B alone.** The principal risks are interpreting the result as half of actual reliability, half of general ranking performance, a result for pooled claims, or a discovery independent of prior selection. The README also obscures which hypothesis received which level. F01–F02 address these.

**7. Deletions without loss.** Delete the repeated lower bounds, the unqualified forecast, the unsupported range and historical report-count comparison, the retrospective salt paragraph, and the reproduction timings. The long §4 “Not claimed” paragraph can be reduced to a reference to PREREG §5 while retaining the especially important exclusions concerning pooled ranking, calibrated probabilities and real sources. These cuts should more than pay for the repairs.

## Evidence and suspicion

The material establishes a successful registered comparison and substantial independent computational agreement. It does not establish every operational assurance in the draft. I have no affirmative evidence of selective omission of study pairs, outcome-informed changes to the frozen computation, premature disclosure of results, or manipulation of the salt. The missing corroboration in F09 should not be interpreted as an allegation of any of those things.

**Ready after the named repairs.**