# Author decisions

The author of Tesaron (Hazar Şimşek) makes the theory decisions. The designer, an AI model (Claude, by Anthropic),
presents options and implements the decisions. The full record is in Turkish, in the author's notes. This file
summarizes, in English, the decisions that shaped the published design.

When a specification, pre-registration or report applies one of these decisions, it names it (for example "author
decision A-2").

## Design (2026-11-22)

**Aim.** A scheme that turns semantic information into data, inspired by Turing and Shannon:
- an encoder that selects data stochastically within a context, with fuzzy logic;
- a meaning unit: a purpose-directed interpretation derived from data;
- a decoder that derives information from meaning with deterministic logic;
- a "wisdom" criterion: constrained Pareto;
- Truth_Gate as the methodological audit layer.

| Id | Question | Decision |
|---|---|---|
| K1 | reference | constructed worlds whose meaning is known in advance |
| K2 | interface | (μ⁺, μ⁻) → Belnap's four values |
| K3 | clustering | possibilistic c-means |
| K4 | expansion | shares of new true and new false conclusions |
| K5 | first logic | propositional logic, Datalog, Belnap |
| K6 | location | a new repository; Truth_Gate as a separate dependency |
| A-1 | name | Tesaron |
| A-2 | evidence aggregation | max; repeating the same evidence does not inflate support |
| A-3 | threshold | one α |
| A-4 | abduction | present from the first version; single step, with a cap on the number of candidates |
| A-5 | Datalog engine | an own small evaluator, cross-tested against naive evaluation |
| A-6 | hypotheses | not counted as expansion; kept separate and descriptive only |
| A-7 | thesis | "the least uncertainty and the highest accuracy do not conflict", tested as a hypothesis with a pre-registered threshold (T-1): where the constraints hold, uncertainty falls without new false conclusions rising |
| A-8 | numbers | 10 calibration and 30 test worlds per test; a deterministic test fails on one violation; a quantitative test needs 28 of 30 worlds; a world has 20 entities, 3 classes, 6 rules and 3 sources |

The license is MIT. The repository became public on 2026-11-22.

## v0.2 (2026-11-22)

| Id | Decision |
|---|---|
| D1 | τ is the worst value of each metric at the default setting (α 0.7, k 5) on 10 calibration worlds |
| D2 | T-1 tolerance δ = 0.05; undefined worlds leave the denominator; at least 16 defined worlds and a Wilson lower bound of at least 0.80 |
| D3 | grid: α from 0.95 to 0.50 in steps of 0.05, k ∈ {0, 5, 10}; 30 points |
| D4a | G2b (stability across seeds) is descriptive only |
| D4b | G8 is read on the abduction axis (ε_f = 0.05, ε_d = 0.02); the whole-grid reading is descriptive |
| D5 | a valid world has \|H\| ≥ 10 |
| I-1 | all tests use one common set of 10 + 30 worlds |
| Q-ε_d | ε_d = 0.02 stays; pilot numbers were known, so relaxing it would fit the criterion to the system |
| AQ1 | T-1 stays and is described as what it tests: the effect of admitting the weakest source within reasonable bounds. A graded test with continuous reliabilities is left to v0.3 |
| AQ2 | G7 becomes G7a, a deterministic property of the criterion; G7b (the system's own score) is descriptive |
| AQ3 | 30 test worlds; a power table is printed; HOLDS means "the per-world rate is at least 0.80 with 95% one-sided confidence" |
| AQ4 | G7a's claim is narrowed to the five baselines of SPEC §10 |
| AQ5 | the design stays (D1, N, δ unchanged); the report is strengthened: T-1's sentence is computed from the structure arm, and HOLDS carries a warning |

## v0.3 (2026-11-23)

v0.3 is a new pre-registration; the frozen files of v0.2 are not touched.

| Id | Decision |
|---|---|
| A4 | classes overlap, through single entities: in each world 2 of the 20 entities stop 80% of the way from their class toward another class's prototype (40% in v0.2); the prototype radius stays 3.0 |
| A1 | τ and T-1's feasibility are computed at k = 0: T-1 tests evidence admission only, and abduction is G8's subject |
| G8 | descriptive in v0.3; T-1 is the only primary test |
| A3 | τ rule Q-40: the fourth worst value over 40 calibration worlds at (α₀, k = 0) |
| N | 50 test worlds |
| S-10 | 8 sources per world, reliabilities drawn from U(0.55, 0.97) and rounded to 3 decimals; q_true 0.1875, q_false 0.0075 |
| G7a | narrowed to four baselines (echo, all_false, all_unknown, all_both); all_true becomes a descriptive arm |

## v0.4 (2026-11-29)

1. **Aim:** diagnosis first, as a design study without a verdict, with its criteria written in advance.
2. **"Uncertainty" in A-7:** reading (a), the share of undecided atoms, which is what T-1 measures. Reading (b),
   confidence, is left untested.
3. **Path:** a pre-study of a conflict-aware decoder. This would be a new system's claim and would not rescue the
   current system's result.
4. **Closure:** close the line and report.

## v0.5 (2026-11-29)

1. **Reopen** the line to test reading (b): "confidence and accuracy go together". The verdicts of v0.2–v0.4 stand.
2. **Form:** an ordering, not a calibration. A statement's degree is the highest α at which the unchanged decoder still
   makes it, so degrees are carried by min. There is no calibration arm.
3. **Scope:** the system learns its source degrees from the data instead of receiving them. Test and system therefore
   change together; this was chosen knowingly. The designer added a mitigation: the same test is applied to the given
   degrees as a reference arm.
4. **Estimation principle:** consistency with the rules, not agreement among sources. A source whose reports lead to a
   conflict loses degree. The designer writes the method before code and data, and justifies each choice from the
   principle. (Note, 2026-12-24: the implemented estimator also reacts to direct contradictions between sources and to a report
   that another source confirms; see [`LIMITATIONS.md`](../LIMITATIONS.md) §5.3.)
5. **Worlds:** the report density is chosen blind, by a criterion that uses no truth.
6. **Rigour:** a full pre-registration with a verdict.
7. **T-2's scope:** all statements, observed and derived. Derived statements alone are reported without a verdict.
8. **Meaning of HOLDS:** "The verdict comes from T-2. HOLDS shows that the system's confidence does not conflict with
   accuracy."

## After v0.5 (2026-11-30)

- **Scope statement** in the README and sections 1–4 of [`LIMITATIONS.md`](../LIMITATIONS.md), in the author's words.
- **Claim levels:** three in the README (implemented, demonstrated, open research questions).
- **Principle:** "Implementation is not evidence. Consistency is not truth. Synthetic validation is not real-world
  validation."

## v0.6 (2026-11-30 to 2026-12-24)

A summary of the decisions that shaped v0.6. The full texts, with dates and later revisions, stand in
[`PLAN_v0.6_A7b.md`](../prereg/v06/PLAN_v0.6_A7b.md), §6, and [`PREREG_v0.6.md`](../prereg/PREREG_v0.6.md), §2 and §10.

| Id | Question | Decision |
|---|---|---|
| D1 | primary claim | superiority: the AUC of the learned system's final scores is above 0.50 within components. v0.5's band criterion (T-2) stays, secondary and descriptive |
| D2 | measure and unit | the world is the unit; three components (OC, OR, D) with equal weights; one common set of claims for all arms; a world counts only if each component has a correct and a wrong claim |
| D3 | learning and scoring | cross-fitting by relation atoms: within a pass no report is used both to learn a source's degree and as evidence in the scoring; four folds, the smallest number that met a training rule written beforehand |
| D4 | worlds | the present generator with new seeds and v0.5's report density (m = 4); an independent generator is left to v0.7 |
| D5 | number of worlds | from a simulation that shows no real performance: 30 worlds, planned for a mean AUC of 0.556 |
| D6 | what counts as support | first a sequence H1 → H3; after a diagnostic simulation (2026-12-01) had shown that H3's difference can arise without source-specific information, H1 alone is confirmatory and H3 descriptive |

- **Scope of H1 (2026-12-01):** a supported H1 is not evidence that the ordering comes from the learned source degrees. The sentence was fixed before the freeze and is
  printed with the verdict.
- **No real performance before the freeze:** nobody computed or read a real AUC of v0.6 worlds before the freeze.
- **After the run:** the numbers are recomputed by a separate agent (PRR, §6.1); a verified disagreement withdraws the affected blocks.
- **End of the reviews (2026-12-23):** after the final blind review, its repairs and a narrow check of them the code was left unchanged; the remaining known gaps
  are named in PREREG §9.
- **After the result (2026-12-24):** the final report says that the same test is passed with equal and with inverted degrees. Which test can separate the learned degrees from the
  architecture is the question of v0.7.

## v0.7 (2026-12-22 to 2026-12-27)

A summary; the full texts stand in [`prereg/v07/background/`](../prereg/v07/background/) and [`PREREG_v0.7.md`](../prereg/PREREG_v0.7.md), §10.

- **Question:** do source degrees learned in one world predict how accurate the same sources are in another, and do they help there? This changes decision 4 of v0.5: consistency
  with the rules is no longer taken as the principle, its use is tested.
- **Worlds:** a new generator, specified by a model that did not see the earlier one. The first draft was not used for the study, because its result followed from the design.
- **Criterion:** at least half of what the true reliabilities give, in both measures. The threshold was chosen before the rough ratio of v0.6 (0.43) was known, and kept afterwards,
  also with the sensitivity table in view.
- **Printed sentence:** it names what the system is given (class prototypes, scale of the noise) and says that the direction of the effect was expected from the design.
- **Blindness:** no value of learned degrees against truth is looked at on normal worlds before the freeze.
- **1,000 pairs,** fixed. A failed test is published like a passed one.
- **After the run (2026-12-27):** the main claim is not supported, K is supported. The threshold, the tests and the records stay as they are ([`REPORT_v0.7.md`](../REPORT_v0.7.md)).

## v0.8 (2026-12-28)

A summary; the full texts stand in [`prereg/v08/background/`](../prereg/v08/background/) and [`PREREG_v0.8.md`](../prereg/PREREG_v0.8.md), §10.

- **Checked reports only:** a report that no rule and no second report ever checked does not count for its source. The estimator of v0.5 to v0.7 counted it as clean; the published
  records of v0.7 showed this.
- **Threshold:** it stays at one half, although an exploratory ratio of 0.540 was known. The pre-registration says that a pass is expected.
- **Two separate claims:** the plain count reaches the half; a weighted count does better than the plain count. The external reviewer had proposed one joint claim.
- **Copying sources** are left to v0.9.
- **Repairs:** once the salt is drawn, the frozen code cannot be changed any more. This is stricter than v0.7 and follows the external review.
- **After the run (2026-12-28):** both claims are supported. The threshold, the tests and the records stay as they are ([`REPORT_v0.8.md`](../REPORT_v0.8.md)).

## v0.9 (2026-12-28 to 2026-12-30)

A summary; the full texts stand in [`prereg/v09/background/`](../prereg/v09/background/) and [`PREREG_v0.9.md`](../prereg/PREREG_v0.9.md), §10.

- **Agreement as evidence:** that two sources say the same is evidence, but the part of it that copying can explain does not count.
- **Reliability of a source that copies:** the share of correct reports among all its reports, copies included.
- **One claim:** at least half of the reference, as in v0.7 and v0.8. A second claim, better than three simpler ways, was dropped by the rule written before the exploration (one t of 2.993, limit 3).
- **Last candidate:** after a search for remedies S-16F took the place of S-16, by one selection run with a rule written before it. No further candidate for v0.9.
- **Threshold, level and number of pairs** are unchanged. The pre-registration says that a pass is expected.
- **Copies inside the rule checks** are left to v0.10.
- **After the run (2026-12-30):** the claim is supported. The threshold, the tests and the records stay as they are ([`REPORT_v0.9.md`](../REPORT_v0.9.md)).
